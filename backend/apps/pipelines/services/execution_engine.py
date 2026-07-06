from __future__ import annotations

import logging
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from apps.pipelines.models import Pipeline, PipelineExecution, Task, TaskExecution
from apps.pipelines.realtime import publish_pipeline_update, publish_task_update
from apps.pipelines.services import utils
from apps.pipelines.services.executor import SimulatedTaskExecutor, TaskExecutionResult
from apps.pipelines.services.scheduler import PipelineScheduler

logger = logging.getLogger(__name__)


class PipelineExecutionEngine:
    def __init__(
        self,
        task_executor: SimulatedTaskExecutor | None = None,
        max_parallel_workers: int | None = None,
    ) -> None:
        self.task_executor = task_executor or SimulatedTaskExecutor()
        self.max_parallel_workers = (
            max_parallel_workers
            if max_parallel_workers is not None
            else utils.get_int_setting("MAX_PARALLEL_WORKERS", 4)
        )

    def execute(self, pipeline: Pipeline) -> PipelineExecution:
        pipeline_execution = self.create_execution(pipeline)
        return self.run(pipeline_execution.id)

    def create_execution(self, pipeline: Pipeline) -> PipelineExecution:
        tasks = list(
            pipeline.tasks.all()
            .only("id", "pipeline_id", "name", "execution_order", "created_at")
            .order_by("execution_order", "name", "created_at")
        )
        PipelineScheduler.from_pipeline(pipeline)
        return self._initialize_execution(pipeline, tasks)

    def run(self, pipeline_execution_id: UUID) -> PipelineExecution:
        pipeline_execution = PipelineExecution.objects.select_related("pipeline").get(
            id=pipeline_execution_id
        )
        pipeline = pipeline_execution.pipeline
        tasks = list(
            pipeline.tasks.all()
            .only("id", "pipeline_id", "name", "execution_order", "created_at")
            .order_by("execution_order", "name", "created_at")
        )
        scheduler = PipelineScheduler.from_pipeline(pipeline)

        try:
            self._mark_pipeline_running(pipeline_execution)
            logger.info(
                "Pipeline started",
                extra={
                    "pipeline_id": str(pipeline.id),
                    "pipeline_execution_id": str(pipeline_execution.id),
                },
            )

            task_execution_ids = self._task_execution_ids_by_task(pipeline_execution)
            successful_task_ids: set[UUID] = set()
            unsuccessful_task_ids: set[UUID] = set()
            pending_task_ids = {task.id for task in tasks}

            with ThreadPoolExecutor(max_workers=self.max_parallel_workers) as thread_pool:
                running_futures: dict[Future[TaskExecutionResult], UUID] = {}

                while pending_task_ids or running_futures:
                    self._skip_blocked_tasks(
                        scheduler=scheduler,
                        pipeline_execution=pipeline_execution,
                        pending_task_ids=pending_task_ids,
                        unsuccessful_task_ids=unsuccessful_task_ids,
                    )

                    ready_task_ids = scheduler.get_ready_task_ids(
                        pending_task_ids=pending_task_ids,
                        successful_task_ids=successful_task_ids,
                    )
                    for task_id in ready_task_ids:
                        future = thread_pool.submit(
                            self.task_executor.execute,
                            task_execution_ids[task_id],
                        )
                        running_futures[future] = task_id
                        pending_task_ids.remove(task_id)

                    if not running_futures:
                        break

                    completed_futures, _ = wait(
                        running_futures.keys(),
                        return_when=FIRST_COMPLETED,
                    )

                    for future in completed_futures:
                        task_id = running_futures.pop(future)
                        result = future.result()
                        if result.status == TaskExecution.Status.SUCCESS:
                            successful_task_ids.add(task_id)
                        else:
                            unsuccessful_task_ids.add(task_id)

            final_status = (
                PipelineExecution.Status.SUCCESS
                if len(successful_task_ids) == len(tasks)
                else PipelineExecution.Status.FAILED
            )
            self._complete_pipeline_execution(pipeline_execution, final_status)
            return pipeline_execution
        except Exception:
            logger.exception(
                "Pipeline failed unexpectedly",
                extra={"pipeline_execution_id": str(pipeline_execution.id)},
            )
            self._fail_pipeline_execution(pipeline_execution)
            raise

    def _initialize_execution(self, pipeline: Pipeline, tasks: list[Task]) -> PipelineExecution:
        with transaction.atomic():
            pipeline_execution = PipelineExecution.objects.create(
                pipeline=pipeline,
                status=PipelineExecution.Status.PENDING,
            )
            TaskExecution.objects.bulk_create(
                [
                    TaskExecution(
                        pipeline_execution=pipeline_execution,
                        task=task,
                        status=TaskExecution.Status.PENDING,
                    )
                    for task in tasks
                ]
            )
            return pipeline_execution

    def _mark_pipeline_running(self, pipeline_execution: PipelineExecution) -> None:
        with transaction.atomic():
            pipeline_execution.status = PipelineExecution.Status.RUNNING
            pipeline_execution.started_at = timezone.now()
            pipeline_execution.completed_at = None
            pipeline_execution.total_duration = None
            pipeline_execution.save(
                update_fields=["status", "started_at", "completed_at", "total_duration"]
            )
        publish_pipeline_update("pipeline_start", pipeline_execution)

    def _complete_pipeline_execution(self, pipeline_execution: PipelineExecution, status: str) -> None:
        with transaction.atomic():
            completed_at = timezone.now()
            pipeline_execution.status = status
            pipeline_execution.completed_at = completed_at
            pipeline_execution.total_duration = utils.elapsed_time(
                pipeline_execution.started_at,
                completed_at,
            )
            pipeline_execution.save(update_fields=["status", "completed_at", "total_duration"])

        event_type = (
            "pipeline_complete"
            if status == PipelineExecution.Status.SUCCESS
            else "pipeline_failed"
        )
        publish_pipeline_update(event_type, pipeline_execution)
        logger.info(
            "Pipeline completed",
            extra={
                "pipeline_execution_id": str(pipeline_execution.id),
                "status": status,
                "duration": str(pipeline_execution.total_duration),
            },
        )

    def _fail_pipeline_execution(self, pipeline_execution: PipelineExecution) -> None:
        with transaction.atomic():
            completed_at = timezone.now()
            pipeline_execution.status = PipelineExecution.Status.FAILED
            pipeline_execution.completed_at = completed_at
            pipeline_execution.total_duration = (
                utils.elapsed_time(pipeline_execution.started_at, completed_at)
                if pipeline_execution.started_at
                else None
            )
            pipeline_execution.save(update_fields=["status", "completed_at", "total_duration"])

            TaskExecution.objects.filter(
                pipeline_execution=pipeline_execution,
                status=TaskExecution.Status.PENDING,
            ).update(
                status=TaskExecution.Status.SKIPPED,
                completed_at=completed_at,
                error_message="Pipeline failed before this task could run.",
            )
        publish_pipeline_update("pipeline_failed", pipeline_execution)

        skipped_task_executions = TaskExecution.objects.filter(
            pipeline_execution=pipeline_execution,
            status=TaskExecution.Status.SKIPPED,
            error_message="Pipeline failed before this task could run.",
        ).select_related("task")
        for task_execution in skipped_task_executions:
            publish_task_update(task_execution)

    def _task_execution_ids_by_task(self, pipeline_execution: PipelineExecution) -> dict[UUID, UUID]:
        return {
            task_execution.task_id: task_execution.id
            for task_execution in TaskExecution.objects.filter(pipeline_execution=pipeline_execution)
            .only("id", "task_id")
        }

    def _skip_blocked_tasks(
        self,
        scheduler: PipelineScheduler,
        pipeline_execution: PipelineExecution,
        pending_task_ids: set[UUID],
        unsuccessful_task_ids: set[UUID],
    ) -> None:
        while True:
            skippable_task_ids = scheduler.get_skippable_task_ids(
                pending_task_ids=pending_task_ids,
                unsuccessful_task_ids=unsuccessful_task_ids,
            )
            if not skippable_task_ids:
                return

            completed_at = timezone.now()
            with transaction.atomic():
                task_executions = TaskExecution.objects.filter(
                    pipeline_execution=pipeline_execution,
                    task_id__in=skippable_task_ids,
                    status=TaskExecution.Status.PENDING,
                )
                task_executions.update(
                    status=TaskExecution.Status.SKIPPED,
                    completed_at=completed_at,
                    duration=None,
                    error_message="Skipped because one or more dependencies failed.",
                )

            skipped_task_executions = TaskExecution.objects.filter(
                pipeline_execution=pipeline_execution,
                task_id__in=skippable_task_ids,
            ).select_related("task")
            for task_id in skippable_task_ids:
                pending_task_ids.remove(task_id)
                unsuccessful_task_ids.add(task_id)
                logger.info(
                    "Task skipped",
                    extra={
                        "pipeline_execution_id": str(pipeline_execution.id),
                        "task_id": str(task_id),
                    },
                )
            for task_execution in skipped_task_executions:
                publish_task_update(task_execution)

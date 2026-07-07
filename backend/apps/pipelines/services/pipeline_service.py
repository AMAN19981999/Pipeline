from __future__ import annotations

import logging
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID

from django.db import transaction
from django.db.models import Count, Prefetch

from apps.pipelines.models import Pipeline, PipelineExecution, Task, TaskDependency, TaskExecution
from apps.pipelines.services import utils
from apps.pipelines.tasks import run_pipeline_execution_task
from apps.pipelines.services.exceptions import (
    CycleDetectedException,
    DuplicateDependencyException,
    DuplicateTaskExecutionOrderException,
    DuplicateTaskNameException,
    UnknownTaskReferenceException,
)
from apps.pipelines.services.execution_engine import PipelineExecutionEngine

logger = logging.getLogger(__name__)

_background_executor = ThreadPoolExecutor(max_workers=utils.get_int_setting("PIPELINE_RUN_WORKERS", 2))


@dataclass(frozen=True)
class TaskDefinition:
    name: str
    description: str = ""
    estimated_duration: int | None = None
    execution_order: int | None = None


@dataclass(frozen=True)
class DependencyDefinition:
    task: str
    depends_on: str


class PipelineService:
    def list_pipelines(self):
        return Pipeline.objects.annotate(task_count=Count("tasks")).order_by("-created_at")

    def create_pipeline(
        self,
        *,
        name: str,
        description: str = "",
        tasks: list[dict[str, Any]],
        dependencies: list[dict[str, str]],
    ) -> Pipeline:
        task_definitions = self._build_task_definitions(tasks)
        dependency_definitions = self._build_dependency_definitions(dependencies)
        self._validate_pipeline_definition(task_definitions, dependency_definitions)

        with transaction.atomic():
            pipeline = Pipeline.objects.create(name=name, description=description)
            task_by_name = self._create_tasks(pipeline, task_definitions)
            self._create_dependencies(task_by_name, dependency_definitions)

        return self.get_pipeline_detail(pipeline.id)

    def get_pipeline_detail(self, pipeline_id: UUID) -> Pipeline:
        return (
            Pipeline.objects.prefetch_related(
                Prefetch("tasks", queryset=Task.objects.order_by("execution_order", "name")),
                "tasks__dependencies__depends_on",
            )
            .get(id=pipeline_id)
        )

    def get_pipeline(self, pipeline_id: UUID) -> Pipeline:
        return Pipeline.objects.get(id=pipeline_id)

    def start_execution(self, pipeline: Pipeline) -> PipelineExecution:
        engine = PipelineExecutionEngine()
        pipeline_execution = engine.create_execution(pipeline)
        run_pipeline_execution_task.delay(str(pipeline.id), str(pipeline_execution.id))
        return pipeline_execution

    def list_executions(
        self,
        *,
        pipeline_id: str | None = None,
        status: str | None = None,
        execution_date=None,
    ):
        queryset = PipelineExecution.objects.select_related("pipeline").order_by("-started_at", "-completed_at")

        if pipeline_id:
            queryset = queryset.filter(pipeline_id=pipeline_id)
        if status:
            queryset = queryset.filter(status=status)
        if execution_date:
            queryset = queryset.filter(started_at__date=execution_date)

        return queryset

    def get_execution_detail(self, execution_id: UUID) -> PipelineExecution:
        return (
            PipelineExecution.objects.select_related("pipeline")
            .prefetch_related(
                Prefetch(
                    "task_executions",
                    queryset=TaskExecution.objects.select_related("task").order_by(
                        "task__execution_order",
                        "task__name",
                    ),
                )
            )
            .get(id=execution_id)
        )

    def _run_execution(self, pipeline_execution_id: UUID) -> None:
        try:
            PipelineExecutionEngine().run(pipeline_execution_id)
        except Exception:
            logger.exception(
                "Asynchronous pipeline execution failed",
                extra={"pipeline_execution_id": str(pipeline_execution_id)},
            )

    def _build_task_definitions(self, tasks: list[dict[str, Any]]) -> list[TaskDefinition]:
        return [
            TaskDefinition(
                name=task["name"],
                description=task.get("description", ""),
                estimated_duration=task.get("estimated_duration"),
                execution_order=task.get("execution_order", index + 1),
            )
            for index, task in enumerate(tasks)
        ]

    def _build_dependency_definitions(
        self,
        dependencies: list[dict[str, str]],
    ) -> list[DependencyDefinition]:
        return [
            DependencyDefinition(
                task=dependency["task"],
                depends_on=dependency["depends_on"],
            )
            for dependency in dependencies
        ]

    def _validate_pipeline_definition(
        self,
        tasks: list[TaskDefinition],
        dependencies: list[DependencyDefinition],
    ) -> None:
        task_names = [task.name for task in tasks]
        duplicate_task_names = [name for name, count in Counter(task_names).items() if count > 1]
        if duplicate_task_names:
            raise DuplicateTaskNameException(
                f"Duplicate task names are not allowed: {', '.join(duplicate_task_names)}."
            )

        execution_orders = [
            task.execution_order
            for task in tasks
            if task.execution_order is not None
        ]
        duplicate_execution_orders = [
            str(execution_order)
            for execution_order, count in Counter(execution_orders).items()
            if count > 1
        ]
        if duplicate_execution_orders:
            raise DuplicateTaskExecutionOrderException(
                "Duplicate execution orders are not allowed: "
                f"{', '.join(duplicate_execution_orders)}."
            )

        known_task_names = set(task_names)
        unknown_names = sorted(
            {
                name
                for dependency in dependencies
                for name in (dependency.task, dependency.depends_on)
                if name not in known_task_names
            }
        )
        if unknown_names:
            raise UnknownTaskReferenceException(
                f"Unknown task references: {', '.join(unknown_names)}."
            )

        dependency_pairs = [(dependency.task, dependency.depends_on) for dependency in dependencies]
        duplicate_dependencies = [
            f"{task} depends on {depends_on}"
            for (task, depends_on), count in Counter(dependency_pairs).items()
            if count > 1
        ]
        if duplicate_dependencies:
            raise DuplicateDependencyException(
                f"Duplicate dependencies are not allowed: {', '.join(duplicate_dependencies)}."
            )

        self._validate_acyclic(task_names, dependency_pairs)

    def _validate_acyclic(self, task_names: list[str], dependency_pairs: list[tuple[str, str]]) -> None:
        dependencies_by_task = {task_name: set() for task_name in task_names}
        dependents_by_task = {task_name: set() for task_name in task_names}

        for task_name, depends_on_name in dependency_pairs:
            dependencies_by_task[task_name].add(depends_on_name)
            dependents_by_task[depends_on_name].add(task_name)

        in_degree = {
            task_name: len(dependencies_by_task[task_name])
            for task_name in task_names
        }
        ready_queue = deque(task_name for task_name in task_names if in_degree[task_name] == 0)
        visited_count = 0

        while ready_queue:
            task_name = ready_queue.popleft()
            visited_count += 1

            for dependent_name in dependents_by_task[task_name]:
                in_degree[dependent_name] -= 1
                if in_degree[dependent_name] == 0:
                    ready_queue.append(dependent_name)

        if visited_count != len(task_names):
            raise CycleDetectedException("Pipeline dependencies contain a cycle.")

    def _create_tasks(
        self,
        pipeline: Pipeline,
        task_definitions: list[TaskDefinition],
    ) -> dict[str, Task]:
        tasks = [
            Task(
                pipeline=pipeline,
                name=task_definition.name,
                description=task_definition.description,
                estimated_duration=(
                    timedelta(seconds=task_definition.estimated_duration)
                    if task_definition.estimated_duration is not None
                    else None
                ),
                execution_order=task_definition.execution_order,
            )
            for task_definition in task_definitions
        ]
        created_tasks = Task.objects.bulk_create(tasks)
        return {task.name: task for task in created_tasks}

    def _create_dependencies(
        self,
        task_by_name: dict[str, Task],
        dependency_definitions: list[DependencyDefinition],
    ) -> None:
        TaskDependency.objects.bulk_create(
            [
                TaskDependency(
                    task=task_by_name[dependency.task],
                    depends_on=task_by_name[dependency.depends_on],
                )
                for dependency in dependency_definitions
            ]
        )

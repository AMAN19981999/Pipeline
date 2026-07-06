from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from typing import Callable
from uuid import UUID

from django.db import close_old_connections
from django.db import transaction
from django.utils import timezone

from apps.pipelines.models import TaskExecution
from apps.pipelines.realtime import publish_task_update
from apps.pipelines.services import utils

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TaskExecutionResult:
    task_execution_id: UUID
    task_id: UUID
    status: str
    error_message: str = ""


class SimulatedTaskExecutor:
    def __init__(
        self,
        failure_probability: float | None = None,
        default_duration_seconds: int | None = None,
        sleep_func: Callable[[float], None] = time.sleep,
        random_func: Callable[[], float] = random.random,
    ) -> None:
        self.failure_probability = (
            failure_probability
            if failure_probability is not None
            else utils.get_float_setting("TASK_FAILURE_PROBABILITY", 0.0)
        )
        self.default_duration_seconds = (
            default_duration_seconds
            if default_duration_seconds is not None
            else utils.get_int_setting("DEFAULT_TASK_DURATION", 2)
        )
        self.sleep_func = sleep_func
        self.random_func = random_func

    def execute(self, task_execution_id: UUID) -> TaskExecutionResult:
        close_old_connections()

        try:
            task_execution = self._mark_running(task_execution_id)
            duration_seconds = utils.duration_to_seconds(
                task_execution.task.estimated_duration,
                self.default_duration_seconds,
            )

            logger.info(
                "Task started",
                extra={
                    "task_id": str(task_execution.task_id),
                    "task_execution_id": str(task_execution.id),
                    "duration_seconds": duration_seconds,
                },
            )

            self.sleep_func(duration_seconds)

            if self.random_func() < self.failure_probability:
                raise RuntimeError("Simulated task failure.")

            return self._mark_success(task_execution_id)
        except Exception as exc:
            logger.exception(
                "Task failed",
                extra={"task_execution_id": str(task_execution_id)},
            )
            return self._mark_failed(task_execution_id, str(exc))
        finally:
            close_old_connections()

    def _mark_running(self, task_execution_id: UUID) -> TaskExecution:
        with transaction.atomic():
            task_execution = (
                TaskExecution.objects.select_for_update()
                .select_related("task")
                .get(id=task_execution_id)
            )
            task_execution.status = TaskExecution.Status.RUNNING
            task_execution.started_at = timezone.now()
            task_execution.completed_at = None
            task_execution.duration = None
            task_execution.error_message = ""
            task_execution.save(
                update_fields=[
                    "status",
                    "started_at",
                    "completed_at",
                    "duration",
                    "error_message",
                ]
            )
        publish_task_update(task_execution)
        return task_execution

    def _mark_success(self, task_execution_id: UUID) -> TaskExecutionResult:
        with transaction.atomic():
            task_execution = (
                TaskExecution.objects.select_for_update()
                .select_related("task")
                .get(id=task_execution_id)
            )
            completed_at = timezone.now()
            task_execution.status = TaskExecution.Status.SUCCESS
            task_execution.completed_at = completed_at
            task_execution.duration = utils.elapsed_time(task_execution.started_at, completed_at)
            task_execution.error_message = ""
            task_execution.save(
                update_fields=["status", "completed_at", "duration", "error_message"]
            )

        publish_task_update(task_execution)
        logger.info(
            "Task completed",
            extra={
                "task_id": str(task_execution.task_id),
                "task_execution_id": str(task_execution.id),
                "duration": str(task_execution.duration),
            },
        )

        return TaskExecutionResult(
            task_execution_id=task_execution.id,
            task_id=task_execution.task_id,
            status=task_execution.status,
        )

    def _mark_failed(self, task_execution_id: UUID, error_message: str) -> TaskExecutionResult:
        with transaction.atomic():
            task_execution = (
                TaskExecution.objects.select_for_update()
                .select_related("task")
                .get(id=task_execution_id)
            )
            completed_at = timezone.now()
            task_execution.status = TaskExecution.Status.FAILED
            task_execution.completed_at = completed_at
            task_execution.duration = (
                utils.elapsed_time(task_execution.started_at, completed_at)
                if task_execution.started_at
                else None
            )
            task_execution.error_message = error_message
            task_execution.save(
                update_fields=["status", "completed_at", "duration", "error_message"]
            )

        publish_task_update(task_execution)
        return TaskExecutionResult(
            task_execution_id=task_execution.id,
            task_id=task_execution.task_id,
            status=task_execution.status,
            error_message=task_execution.error_message,
        )

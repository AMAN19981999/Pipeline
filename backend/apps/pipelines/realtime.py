from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any
from uuid import UUID

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from apps.pipelines.models import PipelineExecution, TaskExecution

logger = logging.getLogger(__name__)


def execution_group_name(execution_id: UUID | str) -> str:
    return f"execution_{execution_id}"


def serialize_datetime(value) -> str | None:
    return value.isoformat() if value else None


def serialize_duration(value: timedelta | None) -> float | None:
    return value.total_seconds() if value else None


def publish_execution_event(execution_id: UUID | str, payload: dict[str, Any]) -> None:
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return

    try:
        async_to_sync(channel_layer.group_send)(
            execution_group_name(execution_id),
            {
                "type": "execution.event",
                "payload": payload,
            },
        )
    except Exception:
        logger.exception(
            "Failed to publish execution event",
            extra={
                "execution_id": str(execution_id),
                "event_type": payload.get("type"),
            },
        )


def publish_pipeline_update(event_type: str, pipeline_execution: PipelineExecution) -> None:
    publish_execution_event(
        pipeline_execution.id,
        {
            "type": event_type,
            "execution_id": str(pipeline_execution.id),
            "pipeline_id": str(pipeline_execution.pipeline_id),
            "status": pipeline_execution.status,
            "started_at": serialize_datetime(pipeline_execution.started_at),
            "completed_at": serialize_datetime(pipeline_execution.completed_at),
            "total_duration": serialize_duration(pipeline_execution.total_duration),
        },
    )


def publish_task_update(task_execution: TaskExecution) -> None:
    publish_execution_event(
        task_execution.pipeline_execution_id,
        {
            "type": "task_update",
            "execution_id": str(task_execution.pipeline_execution_id),
            "task_execution_id": str(task_execution.id),
            "task_id": str(task_execution.task_id),
            "task_name": task_execution.task.name,
            "status": task_execution.status,
            "started_at": serialize_datetime(task_execution.started_at),
            "completed_at": serialize_datetime(task_execution.completed_at),
            "duration": serialize_duration(task_execution.duration),
            "error_message": task_execution.error_message or None,
        },
    )

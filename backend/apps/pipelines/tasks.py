from __future__ import annotations

from celery import shared_task

from apps.pipelines.models import Pipeline
from apps.pipelines.services.execution_engine import PipelineExecutionEngine


@shared_task(bind=True, max_retries=3)
def run_pipeline_execution_task(self, pipeline_id: str, execution_id: str) -> None:
    pipeline = Pipeline.objects.get(id=pipeline_id)
    engine = PipelineExecutionEngine()
    engine.run(execution_id)

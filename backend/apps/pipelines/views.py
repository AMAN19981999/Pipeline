from __future__ import annotations

import logging
from uuid import UUID

from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.pipelines.models import Pipeline, PipelineExecution
from apps.pipelines.serializers import (
    ExecutionDetailSerializer,
    ExecutionListSerializer,
    PipelineCreateSerializer,
    PipelineDetailSerializer,
    PipelineListSerializer,
    PipelineRunSerializer,
)
from apps.pipelines.services.exceptions import (
    CycleDetectedException,
    DuplicateDependencyException,
    DuplicateTaskNameException,
    DuplicateTaskExecutionOrderException,
    PipelineValidationException,
    UnknownTaskReferenceException,
)
from apps.pipelines.services.pipeline_service import PipelineService

logger = logging.getLogger(__name__)


def success_response(message: str, data=None, status_code: int = status.HTTP_200_OK) -> Response:
    return Response(
        {
            "success": True,
            "message": message,
            "data": data,
        },
        status=status_code,
    )


def error_response(message: str, errors=None, status_code: int = status.HTTP_400_BAD_REQUEST) -> Response:
    return Response(
        {
            "success": False,
            "message": message,
            "errors": errors or {},
        },
        status=status_code,
    )


class PipelineViewSet(viewsets.ViewSet):
    service_class = PipelineService
    serializer_class = PipelineDetailSerializer

    def get_serializer_class(self):
        if self.action == "create":
            return PipelineCreateSerializer
        if self.action == "list":
            return PipelineListSerializer
        if self.action == "run":
            return PipelineRunSerializer
        return PipelineDetailSerializer

    def list(self, request: Request) -> Response:
        pipelines = self.service_class().list_pipelines()
        serializer = PipelineListSerializer(pipelines, many=True)
        return success_response("Pipelines retrieved successfully.", serializer.data)

    def create(self, request: Request) -> Response:
        serializer = PipelineCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "Invalid pipeline payload.",
                serializer.errors,
                status.HTTP_400_BAD_REQUEST,
            )

        service = self.service_class()
        try:
            pipeline = service.create_pipeline(**serializer.validated_data)
        except CycleDetectedException as exc:
            return error_response(str(exc), status_code=status.HTTP_409_CONFLICT)
        except (
            DuplicateTaskNameException,
            DuplicateTaskExecutionOrderException,
            DuplicateDependencyException,
            UnknownTaskReferenceException,
            PipelineValidationException,
        ) as exc:
            return error_response(str(exc), status_code=status.HTTP_400_BAD_REQUEST)
        except Exception:
            logger.exception("Unexpected error while creating pipeline")
            return error_response(
                "An unexpected error occurred while creating the pipeline.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        response_serializer = PipelineDetailSerializer(pipeline)
        return success_response(
            "Pipeline created successfully.",
            response_serializer.data,
            status.HTTP_201_CREATED,
        )

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        try:
            pipeline = self.service_class().get_pipeline_detail(pk)
        except (Pipeline.DoesNotExist, ValidationError, ValueError):
            return error_response(
                "Pipeline not found.",
                {"pipeline_id": pk},
                status.HTTP_404_NOT_FOUND,
            )

        serializer = PipelineDetailSerializer(pipeline)
        return success_response("Pipeline retrieved successfully.", serializer.data)

    @action(detail=True, methods=["post"], url_path="run")
    def run(self, request: Request, pk: str | None = None) -> Response:
        try:
            pipeline = self.service_class().get_pipeline(pk)
        except (Pipeline.DoesNotExist, ValidationError, ValueError):
            return error_response(
                "Pipeline not found.",
                {"pipeline_id": pk},
                status.HTTP_404_NOT_FOUND,
            )

        service = self.service_class()

        try:
            execution = service.start_execution(pipeline)
        except CycleDetectedException as exc:
            return error_response(str(exc), status_code=status.HTTP_409_CONFLICT)
        except Exception:
            logger.exception("Unexpected error while starting pipeline execution")
            return error_response(
                "An unexpected error occurred while starting the pipeline execution.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        serializer = PipelineRunSerializer(execution)
        return success_response(
            "Pipeline execution started.",
            serializer.data,
            status.HTTP_202_ACCEPTED,
        )


class ExecutionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ExecutionListSerializer
    lookup_url_kwarg = "pk"

    def get_queryset(self):
        pipeline_id = self.request.query_params.get("pipeline")
        execution_status = self.request.query_params.get("status")
        execution_date = self.request.query_params.get("date")
        parsed_date = parse_date(execution_date) if execution_date else None

        return PipelineService().list_executions(
            pipeline_id=pipeline_id,
            status=execution_status,
            execution_date=parsed_date,
        )

    def list(self, request: Request, *args, **kwargs) -> Response:
        pipeline_id = request.query_params.get("pipeline")
        execution_status = request.query_params.get("status")
        execution_date = request.query_params.get("date")

        if pipeline_id:
            try:
                UUID(pipeline_id)
            except ValueError:
                return error_response(
                    "Invalid pipeline filter.",
                    {"pipeline": "Use a valid UUID."},
                    status.HTTP_400_BAD_REQUEST,
                )

        if execution_status and execution_status not in PipelineExecution.Status.values:
            return error_response(
                "Invalid execution status filter.",
                {"status": f"Allowed values: {', '.join(str(value) for value in PipelineExecution.Status.values)}"},
                status.HTTP_400_BAD_REQUEST,
            )

        if execution_date and parse_date(execution_date) is None:
            return error_response(
                "Invalid date filter.",
                {"date": "Use ISO date format: YYYY-MM-DD."},
                status.HTTP_400_BAD_REQUEST,
            )

        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return success_response("Executions retrieved successfully.", serializer.data)

    def retrieve(self, request: Request, *args, **kwargs) -> Response:
        execution_id = kwargs.get(self.lookup_url_kwarg)
        try:
            execution = PipelineService().get_execution_detail(execution_id)
        except (PipelineExecution.DoesNotExist, ValidationError, ValueError):
            return error_response(
                "Execution not found.",
                {"execution_id": execution_id},
                status.HTTP_404_NOT_FOUND,
            )

        serializer = ExecutionDetailSerializer(execution)
        return success_response("Execution retrieved successfully.", serializer.data)

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ExecutionDetailSerializer
        return ExecutionListSerializer

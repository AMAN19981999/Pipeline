from __future__ import annotations

from rest_framework import serializers

from apps.pipelines.models import Pipeline, PipelineExecution, Task, TaskDependency, TaskExecution


class TaskCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    estimated_duration = serializers.IntegerField(required=False, min_value=0)
    execution_order = serializers.IntegerField(required=False, min_value=1)


class TaskDependencyCreateSerializer(serializers.Serializer):
    task = serializers.CharField(max_length=255)
    depends_on = serializers.CharField(max_length=255)


class PipelineCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    tasks = TaskCreateSerializer(many=True, allow_empty=False)
    dependencies = TaskDependencyCreateSerializer(many=True, required=False, default=list)


class TaskReadSerializer(serializers.ModelSerializer):
    estimated_duration = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "name",
            "description",
            "execution_order",
            "estimated_duration",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_estimated_duration(self, obj: Task) -> int | None:
        if obj.estimated_duration is None:
            return None
        return int(obj.estimated_duration.total_seconds())


class TaskDependencyReadSerializer(serializers.ModelSerializer):
    task = serializers.CharField(source="task.name", read_only=True)
    depends_on = serializers.CharField(source="depends_on.name", read_only=True)

    class Meta:
        model = TaskDependency
        fields = ["id", "task", "depends_on"]
        read_only_fields = fields


class PipelineListSerializer(serializers.ModelSerializer):
    task_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Pipeline
        fields = ["id", "name", "description", "task_count", "created_at", "updated_at"]
        read_only_fields = fields


class PipelineDetailSerializer(serializers.ModelSerializer):
    tasks = TaskReadSerializer(many=True, read_only=True)
    dependencies = serializers.SerializerMethodField()

    class Meta:
        model = Pipeline
        fields = ["id", "name", "description", "tasks", "dependencies", "created_at", "updated_at"]
        read_only_fields = fields

    def get_dependencies(self, obj: Pipeline) -> list[dict]:
        dependencies = TaskDependency.objects.filter(task__pipeline=obj).select_related(
            "task",
            "depends_on",
        )
        return TaskDependencyReadSerializer(dependencies, many=True).data


class PipelineRunSerializer(serializers.Serializer):
    execution_id = serializers.UUIDField(source="id")
    status = serializers.CharField()


class TaskExecutionReadSerializer(serializers.ModelSerializer):
    task_id = serializers.UUIDField(source="task.id", read_only=True)
    task_name = serializers.CharField(source="task.name", read_only=True)
    duration = serializers.SerializerMethodField()

    class Meta:
        model = TaskExecution
        fields = [
            "id",
            "task_id",
            "task_name",
            "status",
            "started_at",
            "completed_at",
            "duration",
            "error_message",
        ]
        read_only_fields = fields

    def get_duration(self, obj: TaskExecution) -> float | None:
        if obj.duration is None:
            return None
        return obj.duration.total_seconds()


class ExecutionDetailSerializer(serializers.ModelSerializer):
    pipeline_id = serializers.UUIDField(source="pipeline.id", read_only=True)
    pipeline_name = serializers.CharField(source="pipeline.name", read_only=True)
    total_duration = serializers.SerializerMethodField()
    tasks = serializers.SerializerMethodField()

    class Meta:
        model = PipelineExecution
        fields = [
            "id",
            "pipeline_id",
            "pipeline_name",
            "status",
            "started_at",
            "completed_at",
            "total_duration",
            "tasks",
        ]
        read_only_fields = fields

    def get_total_duration(self, obj: PipelineExecution) -> float | None:
        if obj.total_duration is None:
            return None
        return obj.total_duration.total_seconds()

    def get_tasks(self, obj: PipelineExecution) -> list[dict]:
        task_executions = obj.task_executions.select_related("task").order_by(
            "task__execution_order",
            "task__name",
        )
        return TaskExecutionReadSerializer(task_executions, many=True).data


class ExecutionListSerializer(serializers.ModelSerializer):
    pipeline_id = serializers.UUIDField(source="pipeline.id", read_only=True)
    pipeline_name = serializers.CharField(source="pipeline.name", read_only=True)
    total_duration = serializers.SerializerMethodField()

    class Meta:
        model = PipelineExecution
        fields = [
            "id",
            "pipeline_id",
            "pipeline_name",
            "status",
            "started_at",
            "completed_at",
            "total_duration",
        ]
        read_only_fields = fields

    def get_total_duration(self, obj: PipelineExecution) -> float | None:
        if obj.total_duration is None:
            return None
        return obj.total_duration.total_seconds()

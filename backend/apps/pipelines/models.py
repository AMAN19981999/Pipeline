import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Pipeline(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "-created_at"]
        indexes = [
            models.Index(fields=["name"], name="pipeline_name_idx"),
            models.Index(fields=["created_at"], name="pipeline_created_at_idx"),
        ]

    def __str__(self):
        return self.name


class Task(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline = models.ForeignKey(
        Pipeline,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    execution_order = models.PositiveIntegerField(blank=True, null=True)
    estimated_duration = models.DurationField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["pipeline", "execution_order", "name", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["pipeline", "name"],
                name="unique_task_name_per_pipeline",
            ),
            models.UniqueConstraint(
                fields=["pipeline", "execution_order"],
                condition=Q(execution_order__isnull=False),
                name="unique_task_execution_order_per_pipeline",
            ),
        ]
        indexes = [
            models.Index(fields=["pipeline", "execution_order"], name="task_pipeline_order_idx"),
            models.Index(fields=["pipeline", "name"], name="task_pipeline_name_idx"),
            models.Index(fields=["created_at"], name="task_created_at_idx"),
        ]

    def __str__(self):
        return f"{self.pipeline.name} - {self.name}"


class TaskDependency(models.Model):
    id = models.BigAutoField(primary_key=True)
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="dependencies",
    )
    depends_on = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="dependents",
    )

    class Meta:
        ordering = ["task__pipeline", "task__execution_order", "task__name", "depends_on__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["task", "depends_on"],
                name="unique_task_dependency",
            ),
            models.CheckConstraint(
                check=~Q(task=F("depends_on")),
                name="task_cannot_depend_on_self",
            ),
        ]
        indexes = [
            models.Index(fields=["task"], name="task_dependency_task_idx"),
            models.Index(fields=["depends_on"], name="task_dependency_depends_idx"),
        ]

    def clean(self):
        super().clean()
        if self.task_id and self.depends_on_id:
            if self.task_id == self.depends_on_id:
                raise ValidationError("A task cannot depend on itself.")
            if self.task.pipeline_id != self.depends_on.pipeline_id:
                raise ValidationError("Task dependencies must belong to the same pipeline.")
            if self._creates_cycle():
                raise ValidationError("This dependency would create a cycle in the pipeline DAG.")

    def _creates_cycle(self):
        visited = set()
        stack = [self.depends_on_id]

        while stack:
            current_task_id = stack.pop()
            if current_task_id == self.task_id:
                return True
            if current_task_id in visited:
                continue

            visited.add(current_task_id)
            parent_task_ids = TaskDependency.objects.filter(task_id=current_task_id).values_list(
                "depends_on_id",
                flat=True,
            )
            stack.extend(parent_task_ids)

        return False

    def __str__(self):
        return f"{self.task.name} depends on {self.depends_on.name}"


class PipelineExecution(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline = models.ForeignKey(
        Pipeline,
        on_delete=models.CASCADE,
        related_name="executions",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    total_duration = models.DurationField(blank=True, null=True)

    class Meta:
        ordering = ["-started_at", "-completed_at"]
        indexes = [
            models.Index(fields=["pipeline", "status"], name="pipeline_exec_status_idx"),
            models.Index(fields=["status"], name="pipeline_exec_status_only_idx"),
            models.Index(fields=["started_at"], name="pipeline_exec_started_idx"),
            models.Index(fields=["completed_at"], name="pipeline_exec_done_idx"),
        ]

    def __str__(self):
        return f"{self.pipeline.name} execution {self.id} ({self.status})"


class TaskExecution(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"
        SKIPPED = "SKIPPED", "Skipped"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline_execution = models.ForeignKey(
        PipelineExecution,
        on_delete=models.CASCADE,
        related_name="task_executions",
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name="executions",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    duration = models.DurationField(blank=True, null=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ["pipeline_execution", "task__execution_order", "task__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["pipeline_execution", "task"],
                name="unique_task_execution_per_pipeline_execution",
            ),
        ]
        indexes = [
            models.Index(fields=["pipeline_execution", "status"], name="task_exec_pipeline_status_idx"),
            models.Index(fields=["task", "status"], name="task_exec_task_status_idx"),
            models.Index(fields=["status"], name="task_exec_status_idx"),
            models.Index(fields=["started_at"], name="task_exec_started_idx"),
            models.Index(fields=["completed_at"], name="task_exec_done_idx"),
        ]

    def clean(self):
        super().clean()
        if self.pipeline_execution_id and self.task_id:
            if self.pipeline_execution.pipeline_id != self.task.pipeline_id:
                raise ValidationError("Task execution must reference a task from the same pipeline.")

    def __str__(self):
        return f"{self.task.name} in execution {self.pipeline_execution_id} ({self.status})"

# Generated for the initial workflow pipeline data model.

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Pipeline",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=255)),
                ("description", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "ordering": ["name", "-created_at"],
            },
        ),
        migrations.CreateModel(
            name="PipelineExecution",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("PENDING", "Pending"),
                            ("RUNNING", "Running"),
                            ("SUCCESS", "Success"),
                            ("FAILED", "Failed"),
                        ],
                        default="PENDING",
                        max_length=20,
                    ),
                ),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("total_duration", models.DurationField(blank=True, null=True)),
                (
                    "pipeline",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="executions",
                        to="pipelines.pipeline",
                    ),
                ),
            ],
            options={
                "ordering": ["-started_at", "-completed_at"],
            },
        ),
        migrations.CreateModel(
            name="Task",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=255)),
                ("description", models.TextField(blank=True)),
                ("execution_order", models.PositiveIntegerField(blank=True, null=True)),
                ("estimated_duration", models.DurationField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "pipeline",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="tasks",
                        to="pipelines.pipeline",
                    ),
                ),
            ],
            options={
                "ordering": ["pipeline", "execution_order", "name", "-created_at"],
            },
        ),
        migrations.CreateModel(
            name="TaskExecution",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("PENDING", "Pending"),
                            ("RUNNING", "Running"),
                            ("SUCCESS", "Success"),
                            ("FAILED", "Failed"),
                            ("SKIPPED", "Skipped"),
                        ],
                        default="PENDING",
                        max_length=20,
                    ),
                ),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("duration", models.DurationField(blank=True, null=True)),
                ("error_message", models.TextField(blank=True)),
                (
                    "pipeline_execution",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="task_executions",
                        to="pipelines.pipelineexecution",
                    ),
                ),
                (
                    "task",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="executions",
                        to="pipelines.task",
                    ),
                ),
            ],
            options={
                "ordering": ["pipeline_execution", "task__execution_order", "task__name"],
            },
        ),
        migrations.CreateModel(
            name="TaskDependency",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                (
                    "depends_on",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="dependents",
                        to="pipelines.task",
                    ),
                ),
                (
                    "task",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="dependencies",
                        to="pipelines.task",
                    ),
                ),
            ],
            options={
                "ordering": ["task__pipeline", "task__execution_order", "task__name", "depends_on__name"],
            },
        ),
        migrations.AddIndex(
            model_name="pipeline",
            index=models.Index(fields=["name"], name="pipeline_name_idx"),
        ),
        migrations.AddIndex(
            model_name="pipeline",
            index=models.Index(fields=["created_at"], name="pipeline_created_at_idx"),
        ),
        migrations.AddIndex(
            model_name="pipelineexecution",
            index=models.Index(fields=["pipeline", "status"], name="pipeline_exec_status_idx"),
        ),
        migrations.AddIndex(
            model_name="pipelineexecution",
            index=models.Index(fields=["status"], name="pipeline_exec_status_only_idx"),
        ),
        migrations.AddIndex(
            model_name="pipelineexecution",
            index=models.Index(fields=["started_at"], name="pipeline_exec_started_idx"),
        ),
        migrations.AddIndex(
            model_name="pipelineexecution",
            index=models.Index(fields=["completed_at"], name="pipeline_exec_done_idx"),
        ),
        migrations.AddIndex(
            model_name="task",
            index=models.Index(fields=["pipeline", "execution_order"], name="task_pipeline_order_idx"),
        ),
        migrations.AddIndex(
            model_name="task",
            index=models.Index(fields=["pipeline", "name"], name="task_pipeline_name_idx"),
        ),
        migrations.AddIndex(
            model_name="task",
            index=models.Index(fields=["created_at"], name="task_created_at_idx"),
        ),
        migrations.AddIndex(
            model_name="taskexecution",
            index=models.Index(fields=["pipeline_execution", "status"], name="task_exec_pipeline_status_idx"),
        ),
        migrations.AddIndex(
            model_name="taskexecution",
            index=models.Index(fields=["task", "status"], name="task_exec_task_status_idx"),
        ),
        migrations.AddIndex(
            model_name="taskexecution",
            index=models.Index(fields=["status"], name="task_exec_status_idx"),
        ),
        migrations.AddIndex(
            model_name="taskexecution",
            index=models.Index(fields=["started_at"], name="task_exec_started_idx"),
        ),
        migrations.AddIndex(
            model_name="taskexecution",
            index=models.Index(fields=["completed_at"], name="task_exec_done_idx"),
        ),
        migrations.AddIndex(
            model_name="taskdependency",
            index=models.Index(fields=["task"], name="task_dependency_task_idx"),
        ),
        migrations.AddIndex(
            model_name="taskdependency",
            index=models.Index(fields=["depends_on"], name="task_dependency_depends_idx"),
        ),
        migrations.AddConstraint(
            model_name="task",
            constraint=models.UniqueConstraint(fields=("pipeline", "name"), name="unique_task_name_per_pipeline"),
        ),
        migrations.AddConstraint(
            model_name="task",
            constraint=models.UniqueConstraint(
                condition=models.Q(("execution_order__isnull", False)),
                fields=("pipeline", "execution_order"),
                name="unique_task_execution_order_per_pipeline",
            ),
        ),
        migrations.AddConstraint(
            model_name="taskexecution",
            constraint=models.UniqueConstraint(
                fields=("pipeline_execution", "task"),
                name="unique_task_execution_per_pipeline_execution",
            ),
        ),
        migrations.AddConstraint(
            model_name="taskdependency",
            constraint=models.UniqueConstraint(fields=("task", "depends_on"), name="unique_task_dependency"),
        ),
        migrations.AddConstraint(
            model_name="taskdependency",
            constraint=models.CheckConstraint(
                check=models.Q(("task", models.F("depends_on")), _negated=True),
                name="task_cannot_depend_on_self",
            ),
        ),
    ]

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Iterable
from uuid import UUID

from apps.pipelines.models import Pipeline, Task, TaskDependency
from apps.pipelines.services.exceptions import CycleDetectedException


@dataclass(frozen=True)
class PipelineGraph:
    task_ids: tuple[UUID, ...]
    dependencies_by_task: dict[UUID, set[UUID]]
    dependents_by_task: dict[UUID, set[UUID]]


class PipelineScheduler:
    def __init__(self, graph: PipelineGraph) -> None:
        self.graph = graph

    @classmethod
    def from_pipeline(cls, pipeline: Pipeline) -> "PipelineScheduler":
        tasks = list(
            pipeline.tasks.all()
            .only("id", "pipeline_id", "name", "execution_order", "created_at")
            .order_by("execution_order", "name", "created_at")
        )
        dependencies = list(
            TaskDependency.objects.filter(task__pipeline=pipeline)
            .select_related("task", "depends_on")
            .only("task_id", "depends_on_id", "task__pipeline_id", "depends_on__pipeline_id")
        )
        graph = cls.build_graph(tasks=tasks, dependencies=dependencies)
        scheduler = cls(graph=graph)
        scheduler.topological_sort()
        return scheduler

    @staticmethod
    def build_graph(tasks: Iterable[Task], dependencies: Iterable[TaskDependency]) -> PipelineGraph:
        task_ids = tuple(task.id for task in tasks)
        task_id_set = set(task_ids)
        dependencies_by_task: dict[UUID, set[UUID]] = {task_id: set() for task_id in task_ids}
        dependents_by_task: dict[UUID, set[UUID]] = {task_id: set() for task_id in task_ids}

        for dependency in dependencies:
            task_id = dependency.task_id
            depends_on_id = dependency.depends_on_id
            if task_id not in task_id_set or depends_on_id not in task_id_set:
                continue

            dependencies_by_task[task_id].add(depends_on_id)
            dependents_by_task[depends_on_id].add(task_id)

        return PipelineGraph(
            task_ids=task_ids,
            dependencies_by_task=dependencies_by_task,
            dependents_by_task=dependents_by_task,
        )

    def topological_sort(self) -> list[UUID]:
        in_degree = {
            task_id: len(self.graph.dependencies_by_task[task_id])
            for task_id in self.graph.task_ids
        }
        ready_queue = deque(task_id for task_id in self.graph.task_ids if in_degree[task_id] == 0)
        sorted_task_ids: list[UUID] = []

        while ready_queue:
            task_id = ready_queue.popleft()
            sorted_task_ids.append(task_id)

            for dependent_id in self.graph.dependents_by_task[task_id]:
                in_degree[dependent_id] -= 1
                if in_degree[dependent_id] == 0:
                    ready_queue.append(dependent_id)

        if len(sorted_task_ids) != len(self.graph.task_ids):
            raise CycleDetectedException("Pipeline dependency graph contains a cycle.")

        return sorted_task_ids

    def get_ready_task_ids(self, pending_task_ids: set[UUID], successful_task_ids: set[UUID]) -> set[UUID]:
        return {
            task_id
            for task_id in pending_task_ids
            if self.graph.dependencies_by_task[task_id].issubset(successful_task_ids)
        }

    def get_skippable_task_ids(self, pending_task_ids: set[UUID], unsuccessful_task_ids: set[UUID]) -> set[UUID]:
        return {
            task_id
            for task_id in pending_task_ids
            if self.graph.dependencies_by_task[task_id].intersection(unsuccessful_task_ids)
        }

class PipelineExecutionException(Exception):
    """Base exception for pipeline execution service failures."""


class PipelineValidationException(PipelineExecutionException):
    """Raised when a pipeline definition is invalid."""


class DuplicateTaskNameException(PipelineValidationException):
    """Raised when a pipeline contains duplicate task names."""


class DuplicateDependencyException(PipelineValidationException):
    """Raised when a pipeline contains duplicate dependencies."""


class DuplicateTaskExecutionOrderException(PipelineValidationException):
    """Raised when a pipeline contains duplicate task execution orders."""


class UnknownTaskReferenceException(PipelineValidationException):
    """Raised when a dependency references a task that does not exist."""


class CycleDetectedException(PipelineExecutionException):
    """Raised when a pipeline dependency graph contains a cycle."""


class TaskExecutionException(PipelineExecutionException):
    """Raised when a task execution fails unexpectedly."""

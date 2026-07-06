import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ErrorState, Loader } from "../components/DataState";
import PageHeader from "../components/PageHeader";
import StatusBadge from "../components/StatusBadge";
import { useExecution } from "../hooks/useExecutions";
import { useExecutionSocket } from "../hooks/useExecutionSocket";
import { formatDateTime, formatDuration } from "../utils/formatters";

function ExecutionDetailsPage() {
  const { executionId } = useParams();
  const { data, loading, error } = useExecution(executionId);
  const [execution, setExecution] = useState(null);

  useEffect(() => {
    if (data) {
      setExecution(data);
    }
  }, [data]);

  const handleRealtimeMessage = useCallback((payload) => {
    setExecution((currentExecution) => {
      if (!currentExecution) {
        return currentExecution;
      }

      if (payload.type === "task_update") {
        return {
          ...currentExecution,
          tasks: currentExecution.tasks.map((task) =>
            task.task_id === payload.task_id
              ? {
                  ...task,
                  status: payload.status,
                  started_at: payload.started_at,
                  completed_at: payload.completed_at,
                  duration: payload.duration,
                  error_message: payload.error_message || "",
                }
              : task,
          ),
        };
      }

      if (["pipeline_start", "pipeline_complete", "pipeline_failed"].includes(payload.type)) {
        return {
          ...currentExecution,
          status: payload.status,
          started_at: payload.started_at ?? currentExecution.started_at,
          completed_at: payload.completed_at,
          total_duration: payload.total_duration,
        };
      }

      return currentExecution;
    });
  }, []);

  const { connectionState, error: socketError } = useExecutionSocket(executionId, {
    enabled: Boolean(execution),
    onMessage: handleRealtimeMessage,
  });

  if (loading) {
    return <Loader label="Loading execution" />;
  }

  if (error || !execution) {
    return <ErrorState message={error?.message || "Execution data is unavailable."} />;
  }

  const totalTasks = execution.tasks.length;
  const finishedTasks = execution.tasks.filter((task) =>
    ["SUCCESS", "FAILED", "SKIPPED"].includes(task.status),
  ).length;
  const progress = totalTasks === 0 ? 0 : Math.round((finishedTasks / totalTasks) * 100);

  return (
    <div className="page-stack">
      <PageHeader
        title="Execution Details"
        description={execution.pipeline_name}
        action={<span className={`socket-state socket-${connectionState}`}>{connectionState}</span>}
      />

      {socketError ? (
        <div className="socket-alert">
          {socketError}
        </div>
      ) : null}

      <section className="panel execution-summary">
        <div>
          <span className="eyebrow">Status</span>
          <StatusBadge status={execution.status} />
        </div>
        <div>
          <span className="eyebrow">Started</span>
          <strong>{formatDateTime(execution.started_at)}</strong>
        </div>
        <div>
          <span className="eyebrow">Completed</span>
          <strong>{formatDateTime(execution.completed_at)}</strong>
        </div>
        <div>
          <span className="eyebrow">Duration</span>
          <strong>{formatDuration(execution.total_duration)}</strong>
        </div>
      </section>

      <section className="panel">
        <div className="progress-header">
          <h2>Progress</h2>
          <span>{progress}%</span>
        </div>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${progress}%` }}></div>
        </div>
      </section>

      <section className="task-card-grid">
        {execution.tasks.map((task) => (
          <article className={`task-card task-card-${task.status.toLowerCase()}`} key={task.id}>
            <div className="task-card-header">
              <h3>{task.task_name}</h3>
              <StatusBadge status={task.status} />
            </div>
            <dl className="definition-list compact">
              <div><dt>Started</dt><dd>{formatDateTime(task.started_at)}</dd></div>
              <div><dt>Completed</dt><dd>{formatDateTime(task.completed_at)}</dd></div>
              <div><dt>Duration</dt><dd>{formatDuration(task.duration)}</dd></div>
            </dl>
            {task.error_message ? <p className="task-error">{task.error_message}</p> : null}
          </article>
        ))}
      </section>

      <Link className="link-button" to={`/pipelines/${execution.pipeline_id}`}>Back to Pipeline</Link>
    </div>
  );
}

export default ExecutionDetailsPage;

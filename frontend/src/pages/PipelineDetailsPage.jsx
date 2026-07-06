import { Link, useNavigate, useParams } from "react-router-dom";

import { EmptyState, ErrorState, Loader } from "../components/DataState";
import ExecutionTable from "../components/ExecutionTable";
import PageHeader from "../components/PageHeader";
import { useExecutions } from "../hooks/useExecutions";
import { usePipelineActions } from "../hooks/usePipelineActions";
import { usePipeline } from "../hooks/usePipelines";
import { useToast } from "../hooks/useToast";
import { formatDateTime, formatDuration } from "../utils/formatters";

function PipelineDetailsPage() {
  const { pipelineId } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const { startPipelineRun } = usePipelineActions();
  const { data: pipeline, loading, error } = usePipeline(pipelineId);
  const { data: executions, loading: executionsLoading } = useExecutions({ pipeline: pipelineId });

  const handleRun = async () => {
    try {
      const execution = await startPipelineRun(pipelineId);
      showToast({ type: "success", message: "Pipeline execution started." });
      navigate(`/executions/${execution.execution_id}`);
    } catch (requestError) {
      showToast({ type: "error", message: requestError.message });
    }
  };

  if (loading) {
    return <Loader label="Loading pipeline" />;
  }

  if (error) {
    return <ErrorState message={error.message} />;
  }

  return (
    <div className="page-stack">
      <PageHeader
        title={pipeline.name}
        description={pipeline.description || "Pipeline definition and execution history."}
        action={<button type="button" className="primary-button" onClick={handleRun}>Run Pipeline</button>}
      />

      <section className="detail-grid">
        <div className="panel">
          <h2>Pipeline Information</h2>
          <dl className="definition-list">
            <div><dt>Created</dt><dd>{formatDateTime(pipeline.created_at)}</dd></div>
            <div><dt>Updated</dt><dd>{formatDateTime(pipeline.updated_at)}</dd></div>
            <div><dt>Tasks</dt><dd>{pipeline.tasks.length}</dd></div>
            <div><dt>Dependencies</dt><dd>{pipeline.dependencies.length}</dd></div>
          </dl>
        </div>

        <div className="panel">
          <h2>Dependency Graph</h2>
          {!pipeline.dependencies.length ? (
            <EmptyState title="No dependencies" message="Tasks can run independently." />
          ) : (
            <ul className="dependency-graph">
              {pipeline.dependencies.map((dependency) => (
                <li key={dependency.id}>
                  <span>{dependency.depends_on}</span>
                  <strong>-&gt;</strong>
                  <span>{dependency.task}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      <section className="panel">
        <h2>Task List</h2>
        <div className="task-card-grid">
          {pipeline.tasks.map((task) => (
            <article className="task-card" key={task.id}>
              <h3>{task.name}</h3>
              <p>{task.description || "No description provided."}</p>
              <span>Order {task.execution_order || "N/A"}</span>
              <span>{formatDuration(task.estimated_duration)}</span>
            </article>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Execution History</h2>
          <Link to="/pipelines">Back to Pipelines</Link>
        </div>
        {executionsLoading ? <Loader label="Loading executions" /> : <ExecutionTable executions={executions || []} />}
      </section>
    </div>
  );
}

export default PipelineDetailsPage;

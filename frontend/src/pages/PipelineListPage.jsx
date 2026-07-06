import { Link, useNavigate } from "react-router-dom";

import { EmptyState, ErrorState, Loader } from "../components/DataState";
import PageHeader from "../components/PageHeader";
import StatusBadge from "../components/StatusBadge";
import { useExecutions } from "../hooks/useExecutions";
import { usePipelineActions } from "../hooks/usePipelineActions";
import { usePipelines } from "../hooks/usePipelines";
import { useToast } from "../hooks/useToast";
import { formatDateTime } from "../utils/formatters";

function PipelineListPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const { startPipelineRun } = usePipelineActions();
  const { data: pipelines, loading: pipelinesLoading, error: pipelinesError } = usePipelines();
  const { data: executions, loading: executionsLoading } = useExecutions();

  const handleRun = async (pipelineId) => {
    try {
      const execution = await startPipelineRun(pipelineId);
      showToast({ type: "success", message: "Pipeline execution started." });
      navigate(`/executions/${execution.execution_id}`);
    } catch (error) {
      showToast({ type: "error", message: error.message });
    }
  };

  if (pipelinesLoading || executionsLoading) {
    return <Loader label="Loading pipelines" />;
  }

  if (pipelinesError) {
    return <ErrorState message={pipelinesError.message} />;
  }

  const latestStatusByPipeline = new Map();
  executions?.forEach((execution) => {
    if (!latestStatusByPipeline.has(execution.pipeline_id)) {
      latestStatusByPipeline.set(execution.pipeline_id, execution.status);
    }
  });

  return (
    <div className="page-stack">
      <PageHeader
        title="Pipelines"
        description="Review workflow definitions and start executions."
        action={<Link className="primary-button" to="/pipelines/new">Create Pipeline</Link>}
      />

      <section className="panel">
        {!pipelines?.length ? (
          <EmptyState title="No pipelines yet" message="Create your first pipeline to begin." />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Number of Tasks</th>
                  <th>Status</th>
                  <th>Created Date</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {pipelines.map((pipeline) => (
                  <tr key={pipeline.id}>
                    <td>{pipeline.name}</td>
                    <td>{pipeline.task_count}</td>
                    <td>
                      <StatusBadge status={latestStatusByPipeline.get(pipeline.id) || "PENDING"} />
                    </td>
                    <td>{formatDateTime(pipeline.created_at)}</td>
                    <td>
                      <div className="row-actions">
                        <Link className="link-button" to={`/pipelines/${pipeline.id}`}>View</Link>
                        <button type="button" className="secondary-button" onClick={() => handleRun(pipeline.id)}>
                          Run Pipeline
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default PipelineListPage;

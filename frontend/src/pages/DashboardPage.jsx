import { Link } from "react-router-dom";

import { Loader, ErrorState } from "../components/DataState";
import ExecutionTable from "../components/ExecutionTable";
import PageHeader from "../components/PageHeader";
import StatCard from "../components/StatCard";
import { useExecutions } from "../hooks/useExecutions";
import { usePipelines } from "../hooks/usePipelines";

function DashboardPage() {
  const { data: pipelines, loading: pipelinesLoading, error: pipelinesError } = usePipelines();
  const { data: executions, loading: executionsLoading, error: executionsError } = useExecutions();

  if (pipelinesLoading || executionsLoading) {
    return <Loader label="Loading dashboard" />;
  }

  if (pipelinesError || executionsError) {
    return <ErrorState message={pipelinesError?.message || executionsError?.message} />;
  }

  const recentExecutions = [...(executions || [])].slice(0, 8);
  const latestStatusByPipeline = new Map();
  executions?.forEach((execution) => {
    if (!latestStatusByPipeline.has(execution.pipeline_id)) {
      latestStatusByPipeline.set(execution.pipeline_id, execution.status);
    }
  });
  const latestStatuses = [...latestStatusByPipeline.values()];
  const running = latestStatuses.filter((status) => status === "RUNNING").length;
  const completed = latestStatuses.filter((status) => status === "SUCCESS").length;
  const failed = latestStatuses.filter((status) => status === "FAILED").length;

  return (
    <div className="page-stack">
      <PageHeader
        title="Dashboard"
        description="Monitor pipeline inventory, active runs, and recent execution outcomes."
        action={<Link className="primary-button" to="/pipelines/new">Create Pipeline</Link>}
      />

      <section className="stats-grid">
        <StatCard label="Total Pipelines" value={pipelines?.length || 0} tone="neutral" />
        <StatCard label="Running Pipelines" value={running} tone="info" />
        <StatCard label="Completed Pipelines" value={completed} tone="success" />
        <StatCard label="Failed Pipelines" value={failed} tone="danger" />
      </section>

      <section className="panel">
        <div className="panel-header">
          <h2>Recent Executions</h2>
          <Link to="/pipelines">View Pipelines</Link>
        </div>
        <ExecutionTable executions={recentExecutions} />
      </section>
    </div>
  );
}

export default DashboardPage;

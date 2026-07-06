import { Link } from "react-router-dom";

import StatusBadge from "./StatusBadge";
import { EmptyState } from "./DataState";
import { formatDateTime, formatDuration } from "../utils/formatters";

function ExecutionTable({ executions }) {
  if (!executions?.length) {
    return <EmptyState title="No executions yet" message="Run a pipeline to see execution history here." />;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Pipeline</th>
            <th>Status</th>
            <th>Started</th>
            <th>Completed</th>
            <th>Duration</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          {executions.map((execution) => (
            <tr key={execution.id}>
              <td>{execution.pipeline_name}</td>
              <td><StatusBadge status={execution.status} /></td>
              <td>{formatDateTime(execution.started_at)}</td>
              <td>{formatDateTime(execution.completed_at)}</td>
              <td>{formatDuration(execution.total_duration)}</td>
              <td><Link className="link-button" to={`/executions/${execution.id}`}>View</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default ExecutionTable;

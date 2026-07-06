import { titleCase } from "../utils/formatters";

function StatusBadge({ status = "PENDING" }) {
  return <span className={`status-badge status-${status.toLowerCase()}`}>{titleCase(status)}</span>;
}

export default StatusBadge;

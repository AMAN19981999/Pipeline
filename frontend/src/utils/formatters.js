export function formatDateTime(value) {
  if (!value) {
    return "Not started";
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) {
    return "N/A";
  }
  if (seconds < 60) {
    return `${seconds.toFixed(1)}s`;
  }
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = Math.round(seconds % 60);
  return `${minutes}m ${remainingSeconds}s`;
}

export function titleCase(value) {
  if (!value) {
    return "";
  }
  return value.toLowerCase().replace(/(^|_|\s)\w/g, (match) => match.toUpperCase());
}

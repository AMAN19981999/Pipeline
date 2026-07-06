export function Loader({ label = "Loading" }) {
  return (
    <div className="data-state">
      <div className="loader" aria-hidden="true"></div>
      <p>{label}</p>
    </div>
  );
}

export function EmptyState({ title, message }) {
  return (
    <div className="data-state data-state-empty">
      <h3>{title}</h3>
      <p>{message}</p>
    </div>
  );
}

export function ErrorState({ title = "Something went wrong", message }) {
  return (
    <div className="data-state data-state-error">
      <h3>{title}</h3>
      <p>{message}</p>
    </div>
  );
}

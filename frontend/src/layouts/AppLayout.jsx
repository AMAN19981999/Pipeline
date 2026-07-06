import { NavLink, Outlet } from "react-router-dom";

function AppLayout() {
  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">PG</span>
          <div>
            <strong>Pipeline Generation</strong>
            <small>Workflow Execution</small>
          </div>
        </div>
        <nav>
          <NavLink to="/" end>Dashboard</NavLink>
          <NavLink to="/pipelines">Pipelines</NavLink>
          <NavLink to="/pipelines/new">Create Pipeline</NavLink>
        </nav>
      </aside>

      <div className="main-region">
        <header className="topbar">
          <div>
            <span>Execution Console</span>
            <strong>Production Control Plane</strong>
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default AppLayout;

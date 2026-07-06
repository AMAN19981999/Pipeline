import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import AppLayout from "./layouts/AppLayout";
import DashboardPage from "./pages/DashboardPage";
import PipelineListPage from "./pages/PipelineListPage";
import CreatePipelinePage from "./pages/CreatePipelinePage";
import PipelineDetailsPage from "./pages/PipelineDetailsPage";
import ExecutionDetailsPage from "./pages/ExecutionDetailsPage";

function App() {
  return React.createElement(
    BrowserRouter,
    null,
    React.createElement(
      Routes,
      null,
      React.createElement(
        Route,
        { element: React.createElement(AppLayout) },
        React.createElement(Route, { index: true, element: React.createElement(DashboardPage) }),
        React.createElement(Route, { path: "pipelines", element: React.createElement(PipelineListPage) }),
        React.createElement(Route, { path: "pipelines/new", element: React.createElement(CreatePipelinePage) }),
        React.createElement(Route, { path: "pipelines/:pipelineId", element: React.createElement(PipelineDetailsPage) }),
        React.createElement(Route, { path: "executions/:executionId", element: React.createElement(ExecutionDetailsPage) }),
        React.createElement(Route, { path: "*", element: React.createElement(Navigate, { to: "/", replace: true }) }),
      ),
    ),
  );
}

export default App;

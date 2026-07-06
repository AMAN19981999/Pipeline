import apiClient from "../api/client";

export async function getExecutions(filters = {}) {
  const response = await apiClient.get("/api/executions/", {
    params: filters,
  });
  return response.data.data;
}

export async function getExecution(executionId) {
  const response = await apiClient.get(`/api/executions/${executionId}/`);
  return response.data.data;
}

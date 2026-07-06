import apiClient from "../api/client";

export async function getPipelines() {
  const response = await apiClient.get("/api/pipelines/");
  return response.data.data;
}

export async function getPipeline(pipelineId) {
  const response = await apiClient.get(`/api/pipelines/${pipelineId}/`);
  return response.data.data;
}

export async function createPipeline(payload) {
  const response = await apiClient.post("/api/pipelines/", payload);
  return response.data.data;
}

export async function runPipeline(pipelineId) {
  const response = await apiClient.post(`/api/pipelines/${pipelineId}/run/`);
  return response.data.data;
}

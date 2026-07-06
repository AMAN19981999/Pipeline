import { useAsync } from "./useAsync";
import { getPipeline, getPipelines } from "../services/pipelineService";

export function usePipelines() {
  return useAsync(getPipelines, []);
}

export function usePipeline(pipelineId) {
  return useAsync(() => getPipeline(pipelineId), [pipelineId], {
    immediate: Boolean(pipelineId),
  });
}

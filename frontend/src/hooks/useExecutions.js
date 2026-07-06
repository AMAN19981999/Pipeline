import { useAsync } from "./useAsync";
import { getExecution, getExecutions } from "../services/executionService";

export function useExecutions(filters = {}) {
  return useAsync(() => getExecutions(filters), [JSON.stringify(filters)]);
}

export function useExecution(executionId) {
  return useAsync(() => getExecution(executionId), [executionId], {
    immediate: Boolean(executionId),
  });
}

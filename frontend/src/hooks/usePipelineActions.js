import { useState } from "react";

import { createPipeline, runPipeline } from "../services/pipelineService";

export function usePipelineActions() {
  const [loading, setLoading] = useState(false);

  const createPipelineDraft = async (payload) => {
    setLoading(true);
    try {
      return await createPipeline(payload);
    } finally {
      setLoading(false);
    }
  };

  const startPipelineRun = async (pipelineId) => {
    setLoading(true);
    try {
      return await runPipeline(pipelineId);
    } finally {
      setLoading(false);
    }
  };

  return {
    loading,
    createPipelineDraft,
    startPipelineRun,
  };
}

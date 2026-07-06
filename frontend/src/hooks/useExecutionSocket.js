import { useEffect, useRef, useState } from "react";

function buildWebSocketUrl(executionId) {
  const configuredUrl = import.meta.env.REACT_APP_WS_URL || import.meta.env.VITE_WS_BASE_URL;
  if (configuredUrl) {
    return `${configuredUrl.replace(/\/$/, "")}/ws/executions/${executionId}/`;
  }

  const apiUrl = new URL(
    import.meta.env.REACT_APP_API_BASE_URL ||
      import.meta.env.VITE_API_BASE_URL ||
      "http://localhost:8000",
  );
  apiUrl.protocol = apiUrl.protocol === "https:" ? "wss:" : "ws:";
  apiUrl.pathname = `/ws/executions/${executionId}/`;
  apiUrl.search = "";
  return apiUrl.toString();
}

export function useExecutionSocket(executionId, { enabled = true, onMessage } = {}) {
  const [connectionState, setConnectionState] = useState("idle");
  const [error, setError] = useState(null);
  const socketRef = useRef(null);
  const reconnectTimerRef = useRef(null);
  const reconnectAttemptRef = useRef(0);
  const shouldReconnectRef = useRef(true);
  const onMessageRef = useRef(onMessage);

  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    if (!enabled || !executionId) {
      return undefined;
    }

    shouldReconnectRef.current = true;

    const connect = () => {
      const url = buildWebSocketUrl(executionId);
      const socket = new WebSocket(url);
      socketRef.current = socket;
      setConnectionState(reconnectAttemptRef.current > 0 ? "reconnecting" : "connecting");
      setError(null);

      socket.onopen = () => {
        reconnectAttemptRef.current = 0;
        setConnectionState("connected");
      };

      socket.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          if (payload.type === "connection_error") {
            setError(payload.message);
            setConnectionState("error");
            shouldReconnectRef.current = false;
            socket.close();
            return;
          }
          onMessageRef.current?.(payload);
        } catch {
          setError("Received an invalid realtime update.");
        }
      };

      socket.onerror = () => {
        setError("Realtime connection is unavailable.");
      };

      socket.onclose = () => {
        if (!shouldReconnectRef.current) {
          return;
        }

        reconnectAttemptRef.current += 1;
        setConnectionState("reconnecting");
        const delay = Math.min(1000 * 2 ** (reconnectAttemptRef.current - 1), 10000);
        reconnectTimerRef.current = window.setTimeout(connect, delay);
      };
    };

    connect();

    return () => {
      shouldReconnectRef.current = false;
      window.clearTimeout(reconnectTimerRef.current);
      socketRef.current?.close();
    };
  }, [enabled, executionId]);

  return {
    connectionState,
    error,
  };
}

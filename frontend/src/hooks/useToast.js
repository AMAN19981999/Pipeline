import React, { createContext, useCallback, useContext, useMemo, useState } from "react";

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const removeToast = useCallback((id) => {
    setToasts((currentToasts) => currentToasts.filter((toast) => toast.id !== id));
  }, []);

  const showToast = useCallback(
    ({ type = "info", message }) => {
      const id = crypto.randomUUID();
      setToasts((currentToasts) => [...currentToasts, { id, type, message }]);
      window.setTimeout(() => removeToast(id), 4200);
    },
    [removeToast],
  );

  const value = useMemo(() => ({ showToast }), [showToast]);

  return React.createElement(
    ToastContext.Provider,
    { value },
    children,
    React.createElement(
      "div",
      { className: "toast-region", "aria-live": "polite" },
      toasts.map((toast) =>
        React.createElement(
          "div",
          { className: `toast toast-${toast.type}`, key: toast.id },
          toast.message,
          React.createElement(
            "button",
            {
              type: "button",
              onClick: () => removeToast(toast.id),
              "aria-label": "Dismiss toast",
            },
            "x",
          ),
        ),
      ),
    ),
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error("useToast must be used within ToastProvider.");
  }
  return context;
}

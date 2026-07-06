import axios from "axios";

const apiClient = axios.create({
  baseURL:
    import.meta.env.REACT_APP_API_BASE_URL ||
    import.meta.env.VITE_API_BASE_URL ||
    "http://localhost:8000",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const payload = error.response?.data;
    const normalizedError = {
      status: error.response?.status,
      message: payload?.message || error.message || "Something went wrong.",
      errors: payload?.errors || {},
    };
    return Promise.reject(normalizedError);
  },
);

export default apiClient;

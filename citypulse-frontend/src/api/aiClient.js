import axios from "axios";

// The AI service (citypulse-ai) is a separate FastAPI process from the
// Node backend, on its own port -- ADR-005. It reuses the SAME JWT the
// citizen/officer/admin already has, so it never has elevated access of
// its own; the AI service just forwards that token to the Node backend
// when a tool needs to look up an issue or stats.
const AI_BASE_URL = import.meta.env.VITE_AI_API_URL || "http://localhost:8000/api/v1";

export const aiClient = axios.create({
  baseURL: AI_BASE_URL,
});

aiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("citypulse_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

aiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // The AI service can fail in ways the Node backend doesn't -- e.g.
    // it's simply not running, or a Groq/embedding call timed out -- so
    // give a readable message even when there's no structured error body.
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      "The assistant is unavailable right now";
    const normalized = new Error(message);
    normalized.status = error.response?.status;
    return Promise.reject(normalized);
  }
);

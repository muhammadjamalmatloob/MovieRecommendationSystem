/** Base URL for FastAPI — override with VITE_API_BASE_URL in .env when needed */
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

import { API_BASE_URL } from "../config/api";

/**
 * Profile API contract for the backend team.
 * Wire these routes in FastAPI; the frontend already calls them.
 *
 * GET    /users/me
 *   Response: { id, username, email, avatar_url?: string | null }
 *
 * PATCH  /users/me
 *   Body (JSON): { username?: string, email?: string, first_name?: string, last_name?: string }
 *   Response: same as GET
 *
 * PATCH  /users/me/password
 *   Body (JSON): { current_password: string, new_password: string }
 *   Response: { message: string }
 *
 * POST   /users/me/avatar
 *   Body (multipart): field name `avatar` (image file)
 *   Response: { avatar_url: string }
 */

function getAuthHeaders(json = true) {
  const token = localStorage.getItem("access_token");
  const headers = {};
  if (json) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

async function parseError(response) {
  try {
    const data = await response.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
      return data.detail.map((item) => item.msg || item).join(", ");
    }
    return data.message || "Request failed.";
  } catch {
    return response.statusText || "Request failed.";
  }
}

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      ...getAuthHeaders(!options.body || !(options.body instanceof FormData)),
      ...options.headers,
    },
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  if (response.status === 204) return null;
  return response.json();
}

export function fetchCurrentUser() {
  return request("/users/me", { method: "GET" });
}

export function updateUserProfile(payload) {
  return request("/users/me", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function updateUserPassword(payload) {
  return request("/users/me/password", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function uploadUserAvatar(file) {
  const formData = new FormData();
  formData.append("avatar", file);
  return request("/users/me/avatar", {
    method: "POST",
    body: formData,
  });
}

import api from "./api";

export async function signup({ first_name, second_name, username, email, password, confirm_password }) {
  const res = await api.post("/auth/", {
    first_name,
    second_name,
    username,
    email,
    password,
    confirm_password,
  });
  return res.data;
}

export async function login(username, password) {
  const formData = new FormData();
  formData.append("username", username);
  formData.append("password", password);
  const res = await api.post("/auth/token", formData, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return res.data;
}

export async function getCurrentUser() {
  const res = await api.get("/users/me");
  return res.data;
}

export async function uploadAvatar(file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await api.post("/users/me/avatar", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function fetchCurrentUser() {
  return getCurrentUser();
}

export async function updateUserProfile(payload) {
  const res = await api.patch("/users/me", payload);
  return res.data;
}

export async function updateUserPassword(payload) {
  const res = await api.patch("/users/me/password", payload);
  return res.data;
}

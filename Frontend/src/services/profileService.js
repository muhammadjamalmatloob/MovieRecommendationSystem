import * as auth from "./authService";

export function fetchCurrentUser() {
  return auth.getCurrentUser();
}

export function updateUserProfile(payload) {
  return auth.updateUserProfile(payload);
}

export function updateUserPassword(payload) {
  return auth.updateUserPassword(payload);
}

export function uploadUserAvatar(file) {
  return auth.uploadAvatar(file);
}

import api from "./api";

export async function sendFriendRequest(targetUserId) {
  const res = await api.post(`/users/${targetUserId}/friend-request`);
  return res.data;
}

export async function acceptFriendRequest(requesterUserId) {
  const res = await api.post(`/users/${requesterUserId}/friend-accept`);
  return res.data;
}

export async function rejectFriendRequest(requesterUserId) {
  const res = await api.post(`/users/${requesterUserId}/friend-reject`);
  return res.data;
}

export async function getMyFriends() {
  const res = await api.get("/users/me/friends");
  return res.data || { friends: [] };
}

export async function getIncomingRequests() {
  const res = await api.get("/users/me/friend-requests/incoming");
  return res.data || { incoming_requests: [] };
}

export async function getOutgoingRequests() {
  const res = await api.get("/users/me/friend-requests/outgoing");
  return res.data || { outgoing_requests: [] };
}

export async function unfriend(friendUserId) {
  const res = await api.delete(`/users/me/friends/${friendUserId}`);
  return res.data;
}

export async function getFriendSuggestions() {
  const res = await api.get("/users/suggestions");
  return res.data || [];
}

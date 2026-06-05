import api from "./api";

export async function recommendMovieToFriend(recipientUserId, movieId, note = null) {
  const res = await api.post(`/users/${recipientUserId}/recommend/${movieId}`, null, {
    params: note ? { note } : {},
  });
  return res.data;
}

export async function getMyRecommendations() {
  const res = await api.get("/users/me/recommendations");
  return res.data || { recommendations_received: [] };
}

export async function getMySentRecommendations() {
  const res = await api.get("/users/me/recommendations/sent");
  return res.data || { recommendations_sent: [] };
}

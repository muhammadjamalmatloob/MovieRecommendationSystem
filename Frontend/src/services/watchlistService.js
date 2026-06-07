import api from "./api";

export async function getWatchlist() {
  const res = await api.get("/users/me/watchlist/");
  return res.data;
}

export async function addToWatchlist(movieId) {
  const res = await api.post("/users/me/watchlist/", null, {
    params: { movie_id: movieId },
  });
  return res.data;
}

export async function removeFromWatchlist(movieId) {
  const res = await api.delete(`/users/me/watchlist/${movieId}`);
  return res.data;
}

export async function checkWatchlist(movieId) {
  const res = await api.get(`/users/me/watchlist/check/${movieId}`);
  return res.data;
}

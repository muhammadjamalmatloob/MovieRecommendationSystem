import api from "./api";

function mapMovieFromApi(m) {
  if (!m) return null;
  return {
    id: m.id,
    title: m.title || "Untitled",
    year: m.release_date ? new Date(m.release_date).getFullYear() : 2024,
    duration: m.runtime_minutes ? `${Math.floor(m.runtime_minutes / 60)}h ${m.runtime_minutes % 60}m` : "—",
    rating: m.language || "PG-13",
    genres: [],
    backdrop: m.poster_url || "https://images.unsplash.com/photo-1536440136628-849c177e76a1?w=1600",
    poster: m.poster_url || "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    stars: m.avg_rating ? Math.round(m.avg_rating * 5 * 10) / 10 : 0,
    trailer: m.trailer_url || "",
    summary: m.overview || "",
    reviewSummary: "",
    tagline: m.tagline || "",
    director: m.director || "",
    writers: m.writers || "",
    language: m.language || "English",
    overview: m.overview || "",
    review_count: m.review_count || 0,
    avg_rating: m.avg_rating || 0,
    poster_url: m.poster_url || null,
    trailer_url: m.trailer_url || null,
  };
}

export async function getForYouFeed(limit = 20) {
  const res = await api.get("/movies/feed/foryou", { params: { limit } });
  return (res.data || []).map(mapMovieFromApi);
}

export async function getFriendsFeed(limit = 20) {
  const res = await api.get("/movies/feed/friends", { params: { limit } });
  return (res.data || []).map(mapMovieFromApi);
}

export async function getTrendingFeed(limit = 20) {
  const res = await api.get("/movies/feed/trending", { params: { limit } });
  return (res.data || []).map(mapMovieFromApi);
}

export async function getBecauseYouWatched(movieId, limit = 10) {
  const res = await api.get(`/movies/feed/because/${movieId}`, { params: { limit } });
  return (res.data || []).map(mapMovieFromApi);
}

export async function getMovieByTitle(title) {
  const res = await api.get(`/get_movie/${encodeURIComponent(title)}`);
  return mapMovieFromApi(res.data);
}

export async function getMoviesByGenre(genreName) {
  const res = await api.get(`/movies/genre/${encodeURIComponent(genreName)}`);
  return (res.data || []).map(mapMovieFromApi);
}

export async function rateMovie(movieId, stars) {
  const res = await api.post(`/movies/${movieId}/rate`, { stars });
  return res.data;
}

import api from "./api";

function getEmbedUrl(url) {
  if (!url) return "";
  let videoId = "";
  if (url.includes("youtube.com/watch")) {
    const match = url.match(/[?&]v=([^&]+)/);
    if (match) videoId = match[1];
  } else if (url.includes("youtu.be/")) {
    const match = url.match(/youtu\.be\/([^?]+)/);
    if (match) videoId = match[1];
  }
  return videoId ? `https://www.youtube.com/embed/${videoId}` : url;
}

/**
 * Map a raw movie object from the backend into the shape the UI expects.
 * Handles both flat objects and the {movie, score, ...} envelope
 * returned by hydrate_movies().
 */
function mapMovieFromApi(raw) {
  if (!raw) return null;
  // Unwrap the hydrate_movies() envelope: {movie: {...}, score, ...}
  const m = raw.movie || raw;
  if (!m || !m.id) return null;
  return {
    id: m.id,
    title: m.title || "Untitled",
    year: m.release_date ? new Date(m.release_date).getFullYear() : 2024,
    duration: m.runtime_minutes ? `${Math.floor(m.runtime_minutes / 60)}h ${m.runtime_minutes % 60}m` : "—",
    rating: m.language || "PG-13",
    genres: Array.isArray(m.genres) ? m.genres : [],
    backdrop: m.poster_url || "https://images.unsplash.com/photo-1536440136628-849c177e76a1?w=1600",
    poster: m.poster_url || "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    stars: m.avg_rating ? Math.round(m.avg_rating * 5 * 10) / 10 : 0,
    trailer: getEmbedUrl(m.trailer_url),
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
    // Preserve extra metadata from the envelope for potential UI use
    score: raw.score ?? raw.recent_ratings ?? null,
    friend_username: raw.friend_username || null,
  };
}

export async function getForYouFeed(limit = 20) {
  const res = await api.get("/movies/feed/foryou", { params: { limit } });
  return (res.data || []).map(mapMovieFromApi).filter(Boolean);
}

export async function getFriendsFeed(limit = 20) {
  const res = await api.get("/movies/feed/friends", { params: { limit } });
  return (res.data || []).map(mapMovieFromApi).filter(Boolean);
}

export async function getTrendingFeed(limit = 20) {
  const res = await api.get("/movies/feed/trending", { params: { limit } });
  return (res.data || []).map(mapMovieFromApi).filter(Boolean);
}

export async function getBecauseYouWatched(movieId, limit = 10) {
  const res = await api.get(`/movies/feed/because/${movieId}`, { params: { limit } });
  return (res.data || []).map(mapMovieFromApi).filter(Boolean);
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

/**
 * Search the full movie catalog using the backend pipeline:
 *   Neo4j text match (title / genre / keyword)  ->
 *   PostgreSQL relational filter (year range, genre membership).
 *
 * @param {object}  opts
 * @param {string=} opts.query   Free-text query (title, genre, or keyword).
 * @param {string[]=} opts.genres Genre names to include (e.g. ["Drama", "Sci-Fi"]).
 * @param {string=}  opts.era    One of "All Time" | "2020s" | "2010s".
 * @param {number=}  opts.limit  Max results (default 40).
 */
export async function searchMovies({ query = "", genres = [], era = "All Time", limit = 40 } = {}) {
  const params = { limit };
  if (query && query.trim())   params.query = query.trim();
  if (Array.isArray(genres) && genres.length) params.genres = genres.join(",");
  if (era && era !== "All Time") {
    if (era === "2020s") { params.year_from = 2020; params.year_to = 2029; }
    else if (era === "2010s") { params.year_from = 2010; params.year_to = 2019; }
  }
  const res = await api.get("/movies/search", { params });
  return (res.data || []).map(mapMovieFromApi).filter(Boolean);
}

/**
 * Catalog endpoint: returns the full alphabetical list of genre names
 * from the `genres` table. No auth required.
 */
export async function getAllGenres() {
  const res = await api.get("/movies/genres");
  return Array.isArray(res.data) ? res.data : [];
}

/**
 * Direct movie lookup by id. Returns the same hydrate_movies envelope as
 * the feed endpoints, unwrapped to a single mapped movie (or null if missing).
 */
export async function getMovieById(id) {
  const res = await api.get(`/movies/${id}`);
  const arr = Array.isArray(res.data) ? res.data : [];
  return arr.length ? mapMovieFromApi(arr[0]) : null;
}

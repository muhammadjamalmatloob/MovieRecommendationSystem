import { useCallback, useEffect, useState } from "react";
import { getWatchlist, addToWatchlist, removeFromWatchlist, checkWatchlist } from "../services/watchlistService";
import { movies as fallbackMovies } from "../data/movies";

const OLD_STORAGE_KEY = "sentix_watchlist";

function clearOldStorage() {
  try { localStorage.removeItem(OLD_STORAGE_KEY); } catch { /* noop */ }
}

export function useWatchlist() {
  const [ids, setIds] = useState([]);
  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    clearOldStorage();
  }, []);

  const refresh = useCallback(async () => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      setIds([]);
      setMovies([]);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await getWatchlist();
      const fetchedIds = [...new Set((data || []).map((m) => m.id))];
      setIds(fetchedIds);

      const seen = new Set();
      const mapped = (data || [])
        .filter((m) => {
          if (seen.has(m.id)) return false;
          seen.add(m.id);
          return true;
        })
        .map((m) => ({
          id: m.id,
          title: m.title || "Untitled",
          year: m.release_date ? new Date(m.release_date).getFullYear() : 2024,
          duration: m.runtime_minutes ? `${Math.floor(m.runtime_minutes / 60)}h ${m.runtime_minutes % 60}m` : "—",
          genres: [],
          poster: m.poster_url || "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
          stars: m.avg_rating ? Math.round(m.avg_rating * 5 * 10) / 10 : 0,
          summary: m.overview || "",
          reviewSummary: "",
        }));
      setMovies(mapped.length > 0 ? mapped : fallbackMovies.filter((fm) => fetchedIds.includes(fm.id)));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const add = useCallback(async (movieId) => {
    setError(null);
    try {
      await addToWatchlist(movieId);
      setIds((prev) => (prev.includes(movieId) ? prev : [...prev, movieId]));
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }, [refresh]);

  const remove = useCallback(async (movieId) => {
    setError(null);
    try {
      await removeFromWatchlist(movieId);
      setIds((prev) => prev.filter((id) => id !== movieId));
    } catch (err) {
      setError(err.message);
    }
  }, []);

  const toggle = useCallback(async (movieId) => {
    if (ids.includes(movieId)) {
      await remove(movieId);
    } else {
      await add(movieId);
    }
  }, [ids, add, remove]);

  const isInWatchlist = useCallback((movieId) => ids.includes(movieId), [ids]);

  const watchlistMovies = movies.filter((m) => ids.includes(m.id));

  return { ids, movies: watchlistMovies, loading, error, refresh, add, remove, toggle, isInWatchlist, watchlistMovies };
}

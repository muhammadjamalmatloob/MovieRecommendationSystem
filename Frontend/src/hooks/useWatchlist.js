import { useCallback, useEffect, useState } from "react";
import { movies } from "../data/movies";

const STORAGE_KEY = "sentix_watchlist";

function readStoredIds() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((id) => typeof id === "number") : [];
  } catch {
    return [];
  }
}

export function useWatchlist() {
  const [ids, setIds] = useState(readStoredIds);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(ids));
  }, [ids]);

  const add = useCallback((id) => {
    setIds((prev) => (prev.includes(id) ? prev : [...prev, id]));
  }, []);

  const remove = useCallback((id) => {
    setIds((prev) => prev.filter((item) => item !== id));
  }, []);

  const toggle = useCallback((id) => {
    setIds((prev) => (prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]));
  }, []);

  const isInWatchlist = useCallback((id) => ids.includes(id), [ids]);

  const watchlistMovies = movies.filter((movie) => ids.includes(movie.id));

  return { ids, add, remove, toggle, isInWatchlist, watchlistMovies };
}

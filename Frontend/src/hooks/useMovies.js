import { useCallback, useEffect, useState } from "react";
import { getForYouFeed, getFriendsFeed, getTrendingFeed, getBecauseYouWatched } from "../services/movieService";
import { movies as fallbackMovies } from "../data/movies";

export function useMovies() {
  const [forYou, setForYou] = useState([]);
  const [trending, setTrending] = useState([]);
  const [friends, setFriends] = useState([]);
  const [because, setBecause] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [forYouData, trendingData, friendsData] = await Promise.all([
        getForYouFeed(20).catch(() => fallbackMovies),
        getTrendingFeed(20).catch(() => [...fallbackMovies].reverse()),
        getFriendsFeed(20).catch(() => [...fallbackMovies.slice(4), ...fallbackMovies.slice(0, 4)]),
      ]);
      setForYou(forYouData.length > 0 ? forYouData : fallbackMovies);
      setTrending(trendingData.length > 0 ? trendingData : [...fallbackMovies].reverse());
      setFriends(friendsData.length > 0 ? friendsData : [...fallbackMovies.slice(4), ...fallbackMovies.slice(0, 4)]);
    } catch (err) {
      setError(err.message);
      setForYou(fallbackMovies);
      setTrending([...fallbackMovies].reverse());
      setFriends([...fallbackMovies.slice(4), ...fallbackMovies.slice(0, 4)]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const loadBecause = useCallback(async (movieId) => {
    try {
      const data = await getBecauseYouWatched(movieId, 10);
      setBecause(data.length > 0 ? data : []);
    } catch {
      setBecause([]);
    }
  }, []);

  return { forYou, trending, friends, because, loading, error, refresh, loadBecause };
}

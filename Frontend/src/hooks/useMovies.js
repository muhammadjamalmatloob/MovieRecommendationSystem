import { useCallback, useEffect, useState } from "react";
import { getForYouFeed, getFriendsFeed, getTrendingFeed, getBecauseYouWatched } from "../services/movieService";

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
        getForYouFeed(20).catch(() => []),
        getTrendingFeed(20).catch(() => []),
        getFriendsFeed(20).catch(() => []),
      ]);
      setForYou(forYouData);
      setTrending(trendingData);
      setFriends(friendsData);
    } catch (err) {
      setError(err.message);
      setForYou([]);
      setTrending([]);
      setFriends([]);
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

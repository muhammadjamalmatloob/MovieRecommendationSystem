import { useMemo, useState } from "react";
import Footer from "./Footer";
import Header from "./Header";
import FriendsPage from "../../pages/FriendsPage";
import HomePage from "../../pages/HomePage";
import MovieDetailPage from "../../pages/MovieDetailPage";
import ProfilePage from "../../pages/ProfilePage";
import WatchlistPage from "../../pages/Watchlist";
import { useMovies } from "../../hooks/useMovies";
import { useWatchlist } from "../../hooks/useWatchlist";
import { useUserProfile } from "../../hooks/useUserProfile";

export default function SentixApp() {
  const [page, setPage] = useState("home");
  const [selectedMovieId, setSelectedMovieId] = useState(null);
  const moviesData = useMovies();
  const watchlist = useWatchlist();
  const userProfile = useUserProfile();

  const allMovies = useMemo(() => {
    const seen = new Set();
    return [...moviesData.forYou, ...moviesData.trending, ...moviesData.friends].filter((m) => {
      if (!m || seen.has(m.id)) return false;
      seen.add(m.id);
      return true;
    });
  }, [moviesData.forYou, moviesData.trending, moviesData.friends]);

  const selectMovie = (id) => {
    setSelectedMovieId(id);
    setPage("movie");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const watchlistProps = {
    isInWatchlist: watchlist.isInWatchlist,
    onToggleWatchlist: watchlist.toggle,
  };

  return (
    <div className="sentix-app">
      <Header
        page={page}
        setPage={setPage}
        profile={userProfile.profile}
      />
      {page === "home" && (
        <HomePage
          onSelect={selectMovie}
          forYouMovies={moviesData.forYou}
          trendingMovies={moviesData.trending}
          friendsMovies={moviesData.friends}
          loading={moviesData.loading}
          {...watchlistProps}
        />
      )}
      {page === "friends" && <FriendsPage onSelect={selectMovie} />}
      {page === "watchlist" && (
        <WatchlistPage
          onSelect={selectMovie}
          watchlistMovies={watchlist.watchlistMovies}
          {...watchlistProps}
        />
      )}
      {page === "profile" && <ProfilePage {...userProfile} />}
      {page === "movie" && (
        <MovieDetailPage
          movieId={selectedMovieId}
          allMovies={allMovies}
          onBack={() => setPage("home")}
          onSelect={selectMovie}
          {...watchlistProps}
        />
      )}
      <Footer />
    </div>
  );
}

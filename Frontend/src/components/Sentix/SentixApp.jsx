import { useState } from "react";
import Footer from "./Footer";
import Header from "./Header";
import FriendsPage from "../../pages/FriendsPage";
import HomePage from "../../pages/HomePage";
import MovieDetailPage from "../../pages/MovieDetailPage";
import ProfilePage from "../../pages/ProfilePage";
import WatchlistPage from "../../pages/Watchlist";
import { useUserProfile } from "../../hooks/useUserProfile";
import { useWatchlist } from "../../hooks/useWatchlist";

export default function SentixApp() {
  const [page, setPage] = useState("home");
  const [selectedMovieId, setSelectedMovieId] = useState(1);
  const watchlist = useWatchlist();
  const userProfile = useUserProfile();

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
      <Header page={page} setPage={setPage} profile={userProfile.profile} />
      {page === "home" && (
        <HomePage onSelect={selectMovie} {...watchlistProps} />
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
          onBack={() => setPage("home")}
          {...watchlistProps}
        />
      )}
      <Footer />
    </div>
  );
}

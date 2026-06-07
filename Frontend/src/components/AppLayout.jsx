import { useMemo, useCallback } from "react";
import { Outlet, useNavigate } from "react-router-dom";
import Header from "./Sentix/Header";
import Footer from "./Sentix/Footer";
import { useMovies } from "../hooks/useMovies";
import { useWatchlist } from "../hooks/useWatchlist";
import { useUserProfile } from "../hooks/useUserProfile";
import { useAuth } from "../hooks/useAuth";

export default function AppLayout() {
  const navigate = useNavigate();
  const moviesData = useMovies();
  const watchlist = useWatchlist();
  const userProfile = useUserProfile();
  const { logout } = useAuth();

  const allMovies = useMemo(() => {
    const seen = new Set();
    return [...moviesData.forYou, ...moviesData.trending, ...moviesData.friends].filter((m) => {
      if (!m || seen.has(m.id)) return false;
      seen.add(m.id);
      return true;
    });
  }, [moviesData.forYou, moviesData.trending, moviesData.friends]);

  const onSelect = useCallback(
    (id) => {
      navigate(`/movie/${id}`);
      window.scrollTo({ top: 0, behavior: "smooth" });
    },
    [navigate]
  );

  const outletContext = {
    moviesData,
    watchlist,
    userProfile,
    allMovies,
    onSelect,
    logout,
  };

  return (
    <div className="sentix-app">
      <Header profile={userProfile.profile} />
      <Outlet context={outletContext} />
      <Footer />
    </div>
  );
}

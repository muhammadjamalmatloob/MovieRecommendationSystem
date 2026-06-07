import { Navigate, Route, Routes } from "react-router-dom";
import SignupPage from "./components/Signup/SignupPage.jsx";
import SigninPage from "./components/Signup/SigninPage.jsx";
import ProtectedRoute from "./components/ProtectedRoute";
import AppLayout from "./components/AppLayout";
import HomePage from "./pages/HomePage";
import MovieDetailPage from "./pages/MovieDetailPage";
import ProfilePage from "./pages/ProfilePage";
import FriendsPage from "./pages/FriendsPage";
import WatchlistPage from "./pages/Watchlist";
import "./App.css";

/**
 * Auth-aware root redirect. Visiting "/" (e.g. localhost:5173) sends
 * an authenticated user to /home and an unauthenticated user to /login.
 * This replaces the previous behaviour where the wildcard route caught
 * "/" and dumped the user on /home (causing a flash-of-/home for
 * unauthenticated users).
 */
function RootRedirect() {
  return localStorage.getItem("access_token")
    ? <Navigate to="/home" replace />
    : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/signup" element={<SignupPage />} />
      <Route path="/login" element={<SigninPage />} />
      <Route path="/" element={<RootRedirect />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/home" element={<HomePage />} />
          <Route path="/movie/:id" element={<MovieDetailPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/friends" element={<FriendsPage />} />
          <Route path="/watchlist" element={<WatchlistPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

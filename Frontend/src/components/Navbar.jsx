import { Link, useLocation } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/home", label: "Home" },
  { to: "/friends", label: "Friends" },
  { to: "/watchlist", label: "My Watchlist" },
];

export default function Navbar() {
  const { pathname } = useLocation();

  const isActive = (path) =>
    pathname === path || (path === "/home" && pathname.startsWith("/movie"));

  return (
    <nav className="main-nav" aria-label="Primary navigation">
      {NAV_ITEMS.map(({ to, label }) => (
        <Link key={to} to={to} className={isActive(to) ? "active" : ""}>
          {label}
        </Link>
      ))}
    </nav>
  );
}

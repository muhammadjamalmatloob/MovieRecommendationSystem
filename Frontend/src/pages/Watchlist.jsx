import { useState, useMemo } from "react";
import { useOutletContext } from "react-router-dom";
import { FiSearch, FiX, FiArrowUp, FiArrowDown } from "react-icons/fi";
import MovieRail from "../components/Sentix/MovieRail";
import "./Watchlist.css";

export default function WatchlistPage() {
  const { onSelect, watchlist } = useOutletContext();
  const { watchlistMovies, isInWatchlist, toggle: onToggleWatchlist } = watchlist;
  const [query, setQuery] = useState("");
  const [sortNewest, setSortNewest] = useState(true);

  const filtered = useMemo(() => {
    let list = watchlistMovies;
    if (query.trim()) {
      const q = query.toLowerCase();
      list = list.filter(
        (m) =>
          (m.title || "").toLowerCase().includes(q) ||
          (m.summary || "").toLowerCase().includes(q)
      );
    }
    // Reverse the array for "oldest first" since backend returns newest-first by default
    return sortNewest ? list : [...list].reverse();
  }, [query, watchlistMovies, sortNewest]);

  return (
    <main className="page-shell watchlist-page">
      <div className="view-tabs">
        <div>
          <h1>My Watchlist</h1>
          <p className="page-subtitle watchlist-page__subtitle">
            Movies you saved with the + button on any card.
          </p>
        </div>
      </div>

      {watchlistMovies.length > 0 && (
        <div className="watchlist-toolbar">
          <div className="watchlist-search-bar">
            <FiSearch size={18} className="watchlist-search-icon" />
            <input
              type="text"
              placeholder="Search your watchlist..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            {query && (
              <button
                type="button"
                className="watchlist-search-clear"
                onClick={() => setQuery("")}
                aria-label="Clear search"
              >
                <FiX size={16} />
              </button>
            )}
          </div>

          <button
            type="button"
            className="watchlist-sort-toggle"
            onClick={() => setSortNewest((prev) => !prev)}
            aria-label={sortNewest ? "Show oldest first" : "Show newest first"}
          >
            {sortNewest ? <FiArrowDown size={15} /> : <FiArrowUp size={15} />}
            <span>{sortNewest ? "Latest added" : "Oldest added"}</span>
          </button>
        </div>
      )}

      {watchlistMovies.length === 0 ? (
        <section className="watchlist-page__section">
          <div className="section-heading">
            <h2>Your Watchlist</h2>
          </div>
          <div className="watchlist-empty">
            <p>
              No movies yet. Tap <strong>+</strong> on a movie card from Home to add titles here.
            </p>
          </div>
        </section>
      ) : filtered.length === 0 ? (
        <div className="watchlist-no-results">
          <p>No movies match "<strong>{query}</strong>". Try a different search.</p>
        </div>
      ) : (
        <MovieRail
          title={query.trim() ? `Results for "${query}"` : "Your Watchlist"}
          movies={filtered}
          onSelect={onSelect}
          isInWatchlist={isInWatchlist}
          onToggleWatchlist={onToggleWatchlist}
          infiniteLoop={false}
        />
      )}
    </main>
  );
}

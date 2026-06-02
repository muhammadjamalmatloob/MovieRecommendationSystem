import MovieRail from "../components/Sentix/MovieRail";
import "./Watchlist.css";

export default function WatchlistPage({
  onSelect,
  watchlistMovies,
  isInWatchlist,
  onToggleWatchlist,
}) {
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
      ) : (
        <MovieRail
          title="Your Watchlist"
          movies={watchlistMovies}
          onSelect={onSelect}
          isInWatchlist={isInWatchlist}
          onToggleWatchlist={onToggleWatchlist}
        />
      )}
    </main>
  );
}

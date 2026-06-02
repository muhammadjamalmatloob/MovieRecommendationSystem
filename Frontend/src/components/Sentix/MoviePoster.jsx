import { FiCheck, FiPlus } from "react-icons/fi";
import Stars from "./Stars";
import "../../pages/Watchlist.css";

export default function MoviePoster({
  movie,
  onSelect,
  compact = false,
  inWatchlist = false,
  onToggleWatchlist,
}) {
  const handleWatchlistClick = (event) => {
    event.stopPropagation();
    onToggleWatchlist?.(movie.id);
  };

  return (
    <div className={`movie-poster-wrap ${compact ? "movie-poster-wrap--compact" : ""}`}>
      <button
        type="button"
        className={`movie-poster ${compact ? "movie-poster--compact" : ""}`}
        onClick={() => onSelect(movie.id)}
      >
        <span className="poster-art" style={{ background: movie.poster }} />
        <span className="poster-shade" />
        <span className="poster-content">
          <span className="movie-chip">{movie.genres[0]}</span>
          <strong>{movie.title}</strong>
          <span>{movie.year}</span>
          <Stars value={movie.stars} size={12} />
        </span>
      </button>
      {onToggleWatchlist && (
        <button
          type="button"
          className={`poster-watchlist-add ${inWatchlist ? "is-added" : ""}`}
          onClick={handleWatchlistClick}
          aria-label={inWatchlist ? `Remove ${movie.title} from watchlist` : `Add ${movie.title} to watchlist`}
        >
          {inWatchlist ? <FiCheck size={16} /> : <FiPlus size={16} />}
        </button>
      )}
    </div>
  );
}

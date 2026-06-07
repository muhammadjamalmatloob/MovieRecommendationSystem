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

  // Ensure raw URLs are wrapped in url() for CSS background, while leaving linear-gradients alone.
  const bgStyle = movie.poster && (movie.poster.startsWith("http") || movie.poster.startsWith("/"))
    ? `url(${movie.poster})`
    : movie.poster;

  return (
    <div className={`movie-poster-wrap ${compact ? "movie-poster-wrap--compact" : ""}`}>
      <button
        type="button"
        className={`movie-poster ${compact ? "movie-poster--compact" : ""}`}
        onClick={() => onSelect(movie.id)}
      >
        <span className="poster-art" style={{ background: bgStyle, backgroundSize: "cover", backgroundPosition: "center" }} />
        <span className="poster-shade" />
        <span className="poster-content">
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

import { FiX as X } from "react-icons/fi";

export default function TrailerModal({ movie, onClose }) {
  return (
    <div className="trailer-modal" role="dialog" aria-modal="true" aria-label={`${movie.title} trailer`}>
      <div className="trailer-card">
        <button type="button" onClick={onClose} aria-label="Close trailer">
          <X size={18} />
        </button>
        <iframe src={movie.trailer} title={`${movie.title} trailer`} allow="autoplay; encrypted-media" allowFullScreen />
      </div>
    </div>
  );
}

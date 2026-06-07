import { useState } from "react";
import { FiStar as Star } from "react-icons/fi";

export default function Stars({ value, size = 14, interactive = false, onChange }) {
  const [hovered, setHovered] = useState(0);
  const active = hovered || value;

  return (
    <div className="stars" aria-label={`${value} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((star) => {
        const filled = star <= active;

        if (!interactive) {
          return <Star key={star} size={size} fill={filled ? "currentColor" : "none"} strokeWidth={2} />;
        }

        return (
          <button
            key={star}
            className="star-button"
            type="button"
            onClick={() => onChange(star)}
            onMouseEnter={() => setHovered(star)}
            onMouseLeave={() => setHovered(0)}
            aria-label={`Rate ${star} stars`}
          >
            <Star size={size} fill={filled ? "currentColor" : "none"} strokeWidth={2} />
          </button>
        );
      })}
    </div>
  );
}

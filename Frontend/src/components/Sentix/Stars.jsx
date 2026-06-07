import { useState } from "react";
import { FiStar as Star } from "react-icons/fi";

export default function Stars({ value, size = 14, interactive = false, onChange }) {
  const [hovered, setHovered] = useState(0);
  const active = hovered || value;

  return (
    <div className="stars" aria-label={`${value} out of 5 stars`} style={{ display: "inline-flex", gap: "2px" }}>
      {[1, 2, 3, 4, 5].map((star) => {
        const filled = star <= active;
        const starColor = filled ? "#fbbf24" : "currentColor";

        if (!interactive) {
          return <Star key={star} size={size} fill={filled ? starColor : "none"} color={starColor} strokeWidth={2} />;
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
            style={{ background: "transparent", border: "none", cursor: "pointer", padding: 0 }}
          >
            <Star size={size} fill={filled ? starColor : "none"} color={starColor} strokeWidth={2} />
          </button>
        );
      })}
    </div>
  );
}

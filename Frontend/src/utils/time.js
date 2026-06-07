/**
 * Smart relative + absolute timestamp formatter for review comments.
 *
 *   < 60s in the past   -> "Just now"
 *   < 60m in the past   -> "5m ago"
 *   < 24h in the past   -> "3h ago"
 *   >= 24h (past OR future, or otherwise outside 24h window) ->
 *                        "May 28, 2026"  (en-US short month, day, year)
 *   null / NaN          -> ""  (defensive fallback)
 *
 * The backfill script (`Backend/scripts/mongo_backfill_created_at.py`)
 * stamps legacy reviews with random 1-2 year FUTURE timestamps; those
 * are intentionally rendered as a formatted date (not "Just now") so
 * the display is honest about the timestamp's actual magnitude.
 */
export function formatReviewDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";

  const diffMs = Date.now() - d.getTime();
  const seconds = diffMs / 1000;

  // Future dates (and very-old dates) render as a formatted calendar date.
  // We only apply the relative-time shortcuts to dates within the last 24h.
  if (seconds < 0 || seconds >= 86400) {
    return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
  }
  if (seconds < 60)  return "Just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  return `${Math.floor(seconds / 3600)}h ago`;
}

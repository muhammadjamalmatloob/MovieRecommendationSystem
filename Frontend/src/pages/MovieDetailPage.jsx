import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams, useOutletContext } from "react-router-dom";
import { FiCheck as Check, FiChevronLeft as ChevronLeft, FiFilm as Film, FiPlay as Play, FiPlus as Plus, FiSearch as Search, FiSend as Send } from "react-icons/fi";
import Stars from "../components/Sentix/Stars";
import TrailerModal from "../components/Sentix/TrailerModal";
import { createReview, getMovieReviews, likeReview } from "../services/reviewService";
import { getBecauseYouWatched } from "../services/movieService";
import MovieRail from "../components/Sentix/MovieRail";

const initialFriends = [
  { id: "f1", name: "Hassan Raza", avatar: "https://i.pravatar.cc/150?img=33" },
  { id: "f2", name: "Alex Chen", avatar: "https://i.pravatar.cc/150?img=11" },
  { id: "f3", name: "Sarah Mitchell", avatar: "https://i.pravatar.cc/150?img=47" },
];

const FALLBACK_BACKDROP = "https://images.unsplash.com/photo-1536440136628-849c177e76a1?w=1600";
const FALLBACK_POSTER = "linear-gradient(135deg, #9b5de5, #f72585)";

export default function MovieDetailPage() {
  const { id } = useParams();
  const movieId = Number(id);
  const navigate = useNavigate();
  const { allMovies = [], onSelect, watchlist } = useOutletContext();
  const { isInWatchlist, toggle: onToggleWatchlist } = watchlist;
  const movie = useMemo(
    () => allMovies.find((item) => item.id === movieId) || null,
    [allMovies, movieId]
  );

  const [reviewsList, setReviewsList] = useState([]);
  const [userInteractions, setUserInteractions] = useState({});
  const [showTrailer, setShowTrailer] = useState(false);
  const [reviewText, setReviewText] = useState("");
  const [rating, setRating] = useState(0);
  const [posted, setPosted] = useState(false);
  const [postError, setPostError] = useState(null);
  const [filter, setFilter] = useState("all");
  const [loadingReviews, setLoadingReviews] = useState(false);
  const [becauseMovies, setBecauseMovies] = useState([]);

  const added = isInWatchlist?.(movie?.id) ?? false;
  const [searchQuery, setSearchQuery] = useState("");
  const [recommendedIds, setRecommendedIds] = useState([]);

  useEffect(() => {
    if (!movieId) return;
    setLoadingReviews(true);
    Promise.all([
      getMovieReviews(movieId).catch(() => ({ reviews: [] })),
      getBecauseYouWatched(movieId, 10).catch(() => []),
    ])
      .then(([reviewsData, becauseData]) => {
        const fetched = reviewsData?.reviews || [];
        setReviewsList(fetched.map((r) => ({
          mongo_id: r.mongo_id,
          id: r.mongo_id,
          user_id: r.user_id,
          name: `User #${r.user_id}`,
          avatar: `https://i.pravatar.cc/80?img=${r.user_id % 70}`,
          rating: r.sentiment_result === 1 ? 5 : 1,
          tone: r.sentiment_result === 1 ? "positive" : "negative",
          date: new Date().toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }),
          text: r.review_text,
          sentiment_result: r.sentiment_result,
          likes_count: r.likes_count || 0,
          likes: r.likes_count || 0,
          dislikes: 0,
        })));
        setBecauseMovies(becauseData);
      })
      .catch(() => {})
      .finally(() => setLoadingReviews(false));
  }, [movieId]);

  const counts = useMemo(
    () => ({
      all: reviewsList.length,
      positive: reviewsList.filter((r) => r.tone === "positive").length,
      negative: reviewsList.filter((r) => r.tone === "negative").length,
    }),
    [reviewsList]
  );

  const visibleReviews = reviewsList.filter(
    (r) => filter === "all" || r.tone === filter
  );

  const filteredFriends = useMemo(() => {
    if (!searchQuery.trim()) return initialFriends;
    return initialFriends.filter((f) =>
      f.name.toLowerCase().includes(searchQuery.toLowerCase())
    );
  }, [searchQuery]);

  const handleRecommend = (friendId) => {
    if (recommendedIds.includes(friendId)) return;
    setRecommendedIds([...recommendedIds, friendId]);
  };

  const handleVote = (reviewMongoId, voteType) => {
    const current = userInteractions[reviewMongoId];
    setUserInteractions((prev) => ({
      ...prev,
      [reviewMongoId]: current === voteType ? null : voteType,
    }));
    setReviewsList((prev) =>
      prev.map((review) => {
        if (review.mongo_id !== reviewMongoId) return review;
        const likes = review.likes ?? 0;
        const dislikes = review.dislikes ?? 0;
        let nl = likes, nd = dislikes;
        if (voteType === "like") {
          if (current === "like") nl -= 1;
          else { nl += 1; if (current === "dislike") nd -= 1; }
        } else if (voteType === "dislike") {
          if (current === "dislike") nd -= 1;
          else { nd += 1; if (current === "like") nl -= 1; }
        }
        return { ...review, likes: nl, dislikes: nd };
      })
    );
    likeReview(reviewMongoId).catch(() => {});
  };

  const submitReview = useCallback(async () => {
    if (!reviewText.trim() || !rating || !movieId) return;
    setPosted(true);
    setPostError(null);
    try {
      const result = await createReview(movieId, reviewText);
      const newReview = {
        mongo_id: result.review.mongo_id,
        id: result.review.mongo_id,
        user_id: result.review.user_id,
        name: "You",
        avatar: `https://i.pravatar.cc/80?img=${(result.review.user_id || 0) % 70}`,
        rating: result.review.sentiment_result === 1 ? 5 : 1,
        tone: result.review.sentiment_result === 1 ? "positive" : "negative",
        date: "Just now",
        text: result.review.review_text,
        likes: 0,
        dislikes: 0,
      };
      setReviewsList((prev) => [newReview, ...prev]);
      setReviewText("");
      setRating(0);
      window.setTimeout(() => setPosted(false), 1800);
    } catch (err) {
      setPostError(err.message);
      setPosted(false);
    }
  }, [reviewText, rating, movieId]);

  return (
    <main className="movie-detail-container">
      <div className="back-navigation-wrapper">
        <button className="back-button" type="button" onClick={() => navigate("/home")}>
          <ChevronLeft size={17} />
          Back to home
        </button>
      </div>

      <section className="detail-hero full-width-hero">
        <img src={movie?.backdrop || FALLBACK_BACKDROP} alt={movie?.title || "Movie"} />
        <div className="detail-overlay" />
        <div className="detail-content">
          <div className="detail-poster" style={{ background: movie?.poster || FALLBACK_POSTER }}>
            <Film size={54} />
          </div>
          <div className="hero-text-block">
            <div className="genre-line">
              {movie?.genres?.length > 0
                ? movie.genres.map((g) => <span key={g}>{g}</span>)
                : <span>Movie</span>}
            </div>
            <h1>{movie?.title || "Untitled"}</h1>
            <div className="meta-row">
              <div className="stars-row-fix">
                <Stars value={movie?.stars || 0} />
              </div>
              <span>{movie?.year || ""}</span>
              <span>{movie?.duration || ""}</span>
            </div>
            <p className="hero-synopsis-snippet">{movie?.summary || movie?.overview || ""}</p>
            <div className="hero-actions">
              {movie?.trailer && (
                <button className="primary-action" type="button" onClick={() => setShowTrailer(true)}>
                  <Play size={17} fill="currentColor" />
                  Watch trailer
                </button>
              )}
              <button
                className="secondary-action"
                type="button"
                onClick={() => onToggleWatchlist?.(movie?.id)}
              >
                {added ? <Check size={17} /> : <Plus size={17} />}
                {added ? "On your watchlist" : "Add to watchlist"}
              </button>
            </div>
          </div>
        </div>
      </section>

      {showTrailer && movie && <TrailerModal movie={movie} onClose={() => setShowTrailer(false)} />}

      <section className="detail-grid content-grid-layout">
        <div className="summary-column">
          <article className="surface-panel detailed-info-card">
            <div className="panel-section-group">
              <h2>Synopsis</h2>
              <p>{movie?.overview || movie?.summary || "No synopsis available."}</p>
            </div>

            <div className="movie-specs-subgrid">
              <div><span className="spec-label">DIRECTOR</span><span className="spec-value">{movie?.director || "—"}</span></div>
              <div><span className="spec-label">LANGUAGE</span><span className="spec-value">{movie?.language || "English"}</span></div>
              <div><span className="spec-label">WRITERS</span><span className="spec-value">{movie?.writers || "—"}</span></div>
              <div><span className="spec-label">DURATION</span><span className="spec-value">{movie?.duration || "—"}</span></div>
              <div><span className="spec-label">REVIEWS</span><span className="spec-value">{movie?.review_count || 0}</span></div>
              <div><span className="spec-label">RATING</span><span className="spec-value">{(movie?.stars || 0).toFixed(1)} / 5</span></div>
            </div>
          </article>

          <article className="surface-panel write-review-panel">
            <h2>Write a review</h2>
            <textarea
              value={reviewText}
              onChange={(e) => setReviewText(e.target.value)}
              placeholder="Write a public review of this movie…"
            />
            {postError && (
              <p style={{ color: "var(--danger, #ef4444)", fontSize: "0.85rem", marginTop: "0.25rem" }}>
                {postError}
              </p>
            )}
            <div className="review-form-row">
              <div className="stars-interactive-wrapper">
                <Stars value={rating} size={24} interactive onChange={setRating} />
              </div>
              <button type="button" onClick={submitReview} disabled={!reviewText.trim() || !rating || posted}>
                {posted ? "Posted ✓" : "Post review"}
              </button>
            </div>
          </article>

          {becauseMovies.length > 0 && (
            <MovieRail
              title="Because you watched this"
              movies={becauseMovies}
              onSelect={(id) => { window.scrollTo({ top: 0, behavior: "smooth" }); onSelect?.(id); }}
              isInWatchlist={isInWatchlist}
              onToggleWatchlist={onToggleWatchlist}
            />
          )}
        </div>

        <aside className="surface-panel recommend-sidebar-panel">
          <h2>Recommend to your friend</h2>
          <div className="sidebar-search-container">
            <Search size={16} className="search-icon-inside" />
            <input
              type="text"
              placeholder="Search your friend..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <div className="sidebar-friends-list">
            {filteredFriends.length > 0 ? (
              filteredFriends.map((friend) => {
                const isRecommended = recommendedIds.includes(friend.id);
                return (
                  <div key={friend.id} className="sidebar-friend-row">
                    <div className="friend-profile-info">
                      <img src={friend.avatar} alt={friend.name} />
                      <span>{friend.name}</span>
                    </div>
                    <button
                      type="button"
                      className={`recommend-btn ${isRecommended ? "sent" : ""}`}
                      onClick={() => handleRecommend(friend.id)}
                    >
                      {isRecommended ? (
                        <><Check size={14} /><span>Sent</span></>
                      ) : (
                        <><Send size={13} /><span>Recommend</span></>
                      )}
                    </button>
                  </div>
                );
              })
            ) : (
              <p className="no-friends-text">No friends found</p>
            )}
          </div>
        </aside>
      </section>

      <section className="reviews-section">
        <div className="section-heading">
          <h2>Reviews</h2>
          {!loadingReviews && (
            <div className="review-filters">
              {[
                ["all", "All", counts.all],
                ["positive", "Positive", counts.positive],
                ["negative", "Negative", counts.negative],
              ].map(([id, label, count]) => (
                <button
                  key={id}
                  type="button"
                  className={filter === id ? "active" : ""}
                  onClick={() => setFilter(id)}
                >
                  {label}
                  <span>{count}</span>
                </button>
              ))}
            </div>
          )}
        </div>
        {loadingReviews ? (
          <p style={{ padding: "1rem", color: "var(--text-muted)" }}>Loading reviews…</p>
        ) : visibleReviews.length === 0 ? (
          <p style={{ padding: "1rem", color: "var(--text-muted)" }}>No reviews yet. Be the first!</p>
        ) : (
          <div className="review-list">
            {visibleReviews.map((review) => {
              const currentStatus = userInteractions[review.mongo_id || review.id];
              const isLiked = currentStatus === "like";
              const isDisliked = currentStatus === "dislike";
              return (
                <article className="review-card" key={review.mongo_id || review.id}>
                  <div className="review-author-header">
                    <div className="author-details">
                      <img src={review.avatar} alt={review.name} />
                      <div>
                        <strong>{review.name}</strong>
                        <span>{review.date}</span>
                      </div>
                    </div>
                    <div className="stars-row-fix text-right-stars">
                      <Stars value={review.rating} size={14} />
                    </div>
                  </div>
                  <p className="review-comment-text">{review.text}</p>
                  <div className="review-actions">
                    <button
                      type="button"
                      className={`action-btn like-btn ${isLiked ? "active" : ""}`}
                      aria-label="Like review"
                      onClick={() => handleVote(review.mongo_id || review.id, "like")}
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill={isLiked ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2">
                        <path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3" />
                      </svg>
                      <span className="count">{review.likes ?? review.likes_count ?? 0}</span>
                    </button>
                    <button
                      type="button"
                      className={`action-btn dislike-btn ${isDisliked ? "active" : ""}`}
                      aria-label="Dislike review"
                      onClick={() => handleVote(review.mongo_id || review.id, "dislike")}
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill={isDisliked ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2">
                        <path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h3a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-3" />
                      </svg>
                      <span className="count">{review.dislikes ?? 0}</span>
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}

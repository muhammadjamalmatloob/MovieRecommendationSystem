import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams, useOutletContext } from "react-router-dom";
import { FiCheck as Check, FiChevronLeft as ChevronLeft, FiFilm as Film, FiPlay as Play, FiPlus as Plus, FiSearch as Search, FiSend as Send } from "react-icons/fi";
import Stars from "../components/Sentix/Stars";
import TrailerModal from "../components/Sentix/TrailerModal";
import { createReview, getMovieReviews, likeReview } from "../services/reviewService";
import { getBecauseYouWatched, getMovieById, rateMovie } from "../services/movieService";
import { getMyFriends } from "../services/friendsService";
import { recommendMovieToFriend } from "../services/recommendationService";
import MovieRail from "../components/Sentix/MovieRail";
import { avatarUrlFromName } from "../components/Sentix/AvatarPickerGrid";
import { formatReviewDate } from "../utils/time";

const FALLBACK_BACKDROP = "https://images.unsplash.com/photo-1536440136628-849c177e76a1?w=1600";
const FALLBACK_POSTER = "linear-gradient(135deg, #9b5de5, #f72585)";
const FALLBACK_AVATAR = (uid) => `https://i.pravatar.cc/80?img=${(uid || 0) % 70}`;

export default function MovieDetailPage() {
  const { id } = useParams();
  const movieId = Number(id);
  const navigate = useNavigate();
  const { allMovies = [], onSelect, watchlist, userProfile } = useOutletContext();
  const { isInWatchlist, toggle: onToggleWatchlist } = watchlist;

  // Movie lookup: try the cached rails first; if the movie isn't there
  // (deep-link from a notification, refresh on a movie never seen in a rail)
  // fall back to GET /movies/{id} so the page always has a real movie.
  const [movie, setMovie] = useState(() => {
    const cached = allMovies.find((m) => m.id === movieId);
    return cached || null;
  });
  useEffect(() => {
    const cached = allMovies.find((m) => m.id === movieId);
    if (cached) { setMovie(cached); return; }
    let cancelled = false;
    getMovieById(movieId)
      .then((m) => { if (!cancelled) setMovie(m); })
      .catch(() => { if (!cancelled) setMovie(null); });
    return () => { cancelled = true; };
    // allMovies is intentionally a fallback; we only want to refetch when
    // the route id changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [movieId]);

  const [reviewsList, setReviewsList] = useState([]);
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
  const [friendsList, setFriendsList] = useState([]);
  const [friendsLoading, setFriendsLoading] = useState(false);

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
          review_id: r.review_id,
          id: r.review_id,
          user_id: r.user_id,
          name: r.username || `User #${r.user_id}`,
          avatar: r.user_avatar
            ? (r.user_avatar.startsWith("/") || r.user_avatar.startsWith("http")
                ? r.user_avatar
                : avatarUrlFromName(r.user_avatar))
            : FALLBACK_AVATAR(r.user_id),
          rating: r.user_rating || (r.sentiment_result === 1 ? 5 : 1),
          tone: r.sentiment_result === 1 ? "positive" : "negative",
          date: formatReviewDate(r.created_at),
          text: r.review_text,
          sentiment_result: r.sentiment_result,
          likes_count: r.likes_count || 0,
          likes: r.likes_count || 0,
          created_at: r.created_at || null,
          user_has_liked: r.user_has_liked || false,
        })));
        setBecauseMovies(becauseData);
      })
      .catch(() => { })
      .finally(() => setLoadingReviews(false));
  }, [movieId]);

  useEffect(() => {
    setFriendsLoading(true);
    getMyFriends()
      .then((data) => {
        const list = (data && data.friends) || [];
        setFriendsList(list.map((f) => ({
          id: f.id,
          name: f.name || f.username || `User #${f.id}`,
          username: f.username,
          avatar: avatarUrlFromName(f.profile) || FALLBACK_AVATAR(f.id),
          mutual_friends_count: f.mutual_friends_count || 0,
        })));
      })
      .catch(() => setFriendsList([]))
      .finally(() => setFriendsLoading(false));
  }, []);

  const counts = useMemo(
    () => ({
      all: reviewsList.length,
      positive: reviewsList.filter((r) => r.tone === "positive").length,
      negative: reviewsList.filter((r) => r.tone === "negative").length,
    }),
    [reviewsList]
  );

  const visibleReviews = useMemo(
    () => [...reviewsList]
      .filter((r) => filter === "all" || r.tone === filter)
      .sort((a, b) => (b.review_id ?? 0) - (a.review_id ?? 0)),
    [reviewsList, filter]
  );

  const filteredFriends = useMemo(() => {
    if (!searchQuery.trim()) return friendsList;
    const q = searchQuery.toLowerCase();
    return friendsList.filter(
      (f) =>
        (f.name || "").toLowerCase().includes(q) ||
        (f.username || "").toLowerCase().includes(q)
    );
  }, [searchQuery, friendsList]);

  const handleStarRate = useCallback(
    async (stars) => {
      setRating(stars);
      try {
        const result = await rateMovie(movieId, stars);
        setMovie((prev) => prev
          ? { ...prev, avg_rating: result.avg_rating, ratings_count: result.ratings_count }
          : prev
        );
      } catch (err) {
        setPostError(err.message);
      }
    },
    [movieId]
  );

  const handleRecommend = useCallback(
    async (friendId) => {
      if (recommendedIds.includes(friendId)) return;
      try {
        await recommendMovieToFriend(friendId, movieId);
        setRecommendedIds((prev) => [...prev, friendId]);
      } catch (err) {
        setPostError(err.message);
      }
    },
    [recommendedIds, movieId]
  );

  const handleVote = async (reviewId) => {
    // Optimistic UI toggle
    setReviewsList((prev) =>
      prev.map((review) => {
        if (review.review_id !== reviewId) return review;
        const isLiked = review.user_has_liked;
        return { 
          ...review, 
          likes: isLiked ? Math.max(0, (review.likes ?? 0) - 1) : (review.likes ?? 0) + 1,
          user_has_liked: !isLiked
        };
      })
    );

    try {
      await likeReview(reviewId);
    } catch (err) {
      // Revert if API fails
      setReviewsList((prev) =>
        prev.map((review) => {
          if (review.review_id !== reviewId) return review;
          const wasLiked = !review.user_has_liked; // it was flipped above
          return {
            ...review,
            likes: wasLiked ? (review.likes ?? 0) + 1 : Math.max(0, (review.likes ?? 0) - 1),
            user_has_liked: wasLiked
          };
        })
      );
    }
  };

  const submitReview = useCallback(async () => {
    if (!reviewText.trim() || !rating || !movieId) return;
    setPosted(true);
    setPostError(null);
    try {
      const result = await createReview(movieId, reviewText);
      const profile = userProfile?.profile;
      const apiReview = result.review || {};
      const resolvedAvatar = apiReview.user_avatar
        ? avatarUrlFromName(apiReview.user_avatar)
        : (profile?.avatarUrl
            || avatarUrlFromName(profile?.profile)
            || FALLBACK_AVATAR(apiReview.user_id));
      const newReview = {
        review_id: apiReview.review_id,
        id: apiReview.review_id,
        user_id: apiReview.user_id,
        name: apiReview.username || profile?.username || "You",
        avatar: resolvedAvatar,
        rating: apiReview.user_rating || rating || (apiReview.sentiment_result === 1 ? 5 : 1),
        tone: apiReview.sentiment_result === 1 ? "positive" : "negative",
        date: formatReviewDate(apiReview.created_at),
        text: apiReview.review_text,
        likes: 0,
        created_at: apiReview.created_at || null,
      };
      setReviewsList((prev) => [newReview, ...prev]);
      setReviewText("");
      setRating(0);
      window.setTimeout(() => setPosted(false), 1800);
    } catch (err) {
      setPostError(err.message);
      setPosted(false);
    }
  }, [reviewText, rating, movieId, userProfile]);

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
          <div 
            className="detail-poster" 
            style={{ 
              background: movie?.poster ? "transparent" : FALLBACK_POSTER,
              overflow: "hidden",
              position: "relative"
            }}
          >
            {movie?.poster ? (
              <img 
                src={movie.poster} 
                alt={movie.title || "Poster"} 
                style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} 
              />
            ) : (
              <div style={{ padding: "20px", textAlign: "center", color: "#fff", display: "flex", flexDirection: "column", alignItems: "center", gap: "12px" }}>
                <Film size={36} style={{ opacity: 0.6 }} />
                <strong style={{ fontSize: "1.2rem", lineHeight: 1.3 }}>{movie?.title || "Unknown Title"}</strong>
                {movie?.year && <span style={{ opacity: 0.8, fontSize: "0.9rem" }}>{movie.year}</span>}
              </div>
            )}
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
              <div><span className="spec-label">REVIEWS</span><span className="spec-value">{loadingReviews ? "..." : counts.all}</span></div>
              <div><span className="spec-label">RATING</span><span className="spec-value">{(movie?.stars || 0).toFixed(1)} / 5</span></div>
            </div>
          </article>

          {becauseMovies.length > 0 && (
            <MovieRail
              title="Because you watched this"
              movies={becauseMovies}
              onSelect={(id) => { window.scrollTo({ top: 0, behavior: "smooth" }); onSelect?.(id); }}
              isInWatchlist={isInWatchlist}
              onToggleWatchlist={onToggleWatchlist}
              infiniteLoop={false}
            />
          )}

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
                <Stars value={rating} size={24} interactive onChange={handleStarRate} />
              </div>
              <button type="button" onClick={submitReview} disabled={!reviewText.trim() || !rating || posted}>
                {posted ? "Posted ✓" : "Post review"}
              </button>
            </div>
          </article>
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
            {friendsLoading ? (
              <p className="no-friends-text">Loading friends…</p>
            ) : filteredFriends.length > 0 ? (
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
              <p className="no-friends-text">No friends yet. Add some from the Friends page.</p>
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
            {visibleReviews.map((review) => (
                <article className="review-card" key={review.review_id}>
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
                  <p className="review-comment-text" style={{ whiteSpace: "pre-wrap" }}>
                    {(review.text || "").replace(/<br\s*\/?>/gi, "\n")}
                  </p>
                  <div className="review-actions">
                    <button
                      type="button"
                      className={`action-btn like-btn ${review.user_has_liked ? 'liked' : ''}`}
                      aria-label={review.user_has_liked ? "Unlike review" : "Like review"}
                      onClick={() => handleVote(review.review_id)}
                      style={review.user_has_liked ? { color: "var(--accent-bright, #c77dff)" } : {}}
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill={review.user_has_liked ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2">
                        <path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3" />
                      </svg>
                      <span className="count">{review.likes ?? review.likes_count ?? 0}</span>
                    </button>
                  </div>
                </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}

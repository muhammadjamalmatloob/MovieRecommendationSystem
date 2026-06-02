import { useMemo, useState } from "react";
import {
  FiCheck as Check,
  FiChevronLeft as ChevronLeft,
  FiFilm as Film,
  FiPlay as Play,
  FiPlus as Plus,
  FiSearch as Search,
  FiSend as Send
} from "react-icons/fi";
import Stars from "../components/Sentix/Stars";
import TrailerModal from "../components/Sentix/TrailerModal";
import { movies } from "../data/movies";
import { reviews as initialDbReviews } from "../data/reviews";

const initialFriends = [
  { id: "f1", name: "Hassan Raza", avatar: "https://i.pravatar.cc/150?img=33" },
  { id: "f2", name: "Alex Chen", avatar: "https://i.pravatar.cc/150?img=11" },
  { id: "f3", name: "Sarah Mitchell", avatar: "https://i.pravatar.cc/150?img=47" },
];

export default function MovieDetailPage({ movieId, onBack, isInWatchlist, onToggleWatchlist }) {
  const movie = movies.find((item) => item.id === movieId) || movies[0];
  
  const [reviewsList, setReviewsList] = useState(initialDbReviews);
  const [userInteractions, setUserInteractions] = useState({});

  const [showTrailer, setShowTrailer] = useState(false);
  const [reviewText, setReviewText] = useState("");
  const [rating, setRating] = useState(0);
  const [posted, setPosted] = useState(false);
  const [filter, setFilter] = useState("all");
  const added = isInWatchlist?.(movie.id) ?? false;
  const [searchQuery, setSearchQuery] = useState("");
  const [recommendedIds, setRecommendedIds] = useState([]);

  const counts = useMemo(
    () => ({
      all: reviewsList.length,
      positive: reviewsList.filter((review) => review.tone === "positive").length,
      negative: reviewsList.filter((review) => review.tone === "negative").length,
    }),
    [reviewsList]
  );

  const visibleReviews = reviewsList.filter((review) => filter === "all" || review.tone === filter);

  const filteredFriends = useMemo(() => {
    if (!searchQuery.trim()) return initialFriends;
    return initialFriends.filter(friend => 
      friend.name.toLowerCase().includes(searchQuery.toLowerCase())
    );
  }, [searchQuery]);

  const handleRecommend = (friendId) => {
    if (recommendedIds.includes(friendId)) return;
    setRecommendedIds([...recommendedIds, friendId]);
  };

  const handleVote = (reviewId, voteType) => {
    const currentInteraction = userInteractions[reviewId];

    setUserInteractions((prev) => ({
      ...prev,
      [reviewId]: currentInteraction === voteType ? null : voteType,
    }));

    setReviewsList((prevReviews) =>
      prevReviews.map((review) => {
        if (review.id !== reviewId) return review;

        const likes = review.likes ?? 12; 
        const dislikes = review.dislikes ?? 2;

        let newLikes = likes;
        let newDislikes = dislikes;

        if (voteType === "like") {
          if (currentInteraction === "like") {
            newLikes -= 1;
          } else {
            newLikes += 1;
            if (currentInteraction === "dislike") newDislikes -= 1;
          }
        } else if (voteType === "dislike") {
          if (currentInteraction === "dislike") {
            newDislikes -= 1;
          } else {
            newDislikes += 1;
            if (currentInteraction === "like") newLikes -= 1;
          }
        }

        return { ...review, likes: newLikes, dislikes: newDislikes };
      })
    );
  };

  const submitReview = () => {
    if (!reviewText.trim() || !rating) return;
    setPosted(true);
    window.setTimeout(() => {
      setPosted(false);
      setReviewText("");
      setRating(0);
    }, 1800);
  };

  return (
    <main className="movie-detail-container">
      <div className="back-navigation-wrapper">
        <button className="back-button" type="button" onClick={onBack}>
          <ChevronLeft size={17} />
          Back to home
        </button>
      </div>

      <section className="detail-hero full-width-hero">
        <img src={movie.backdrop || "https://images.unsplash.com/photo-1536440136628-849c177e76a1?w=1600"} alt={movie.title} />
        <div className="detail-overlay" />
        <div className="detail-content">
          <div className="detail-poster" style={{ background: movie.poster || 'linear-gradient(135deg, #9b5de5, #f72585)' }}>
            <Film size={54} />
          </div>
          <div className="hero-text-block">
            <div className="genre-line">
              {movie.genres?.map((genre) => (
                <span key={genre}>{genre}</span>
              ))}
            </div>
            <h1>{movie.title}</h1>
            <div className="meta-row">
              <div className="stars-row-fix">
                <Stars value={movie.stars || 4} />
              </div>
              <span>{movie.year || "2026"}</span>
              <span>{movie.duration || "2h 28m"}</span>
              <span>{movie.rating || "PG-13"}</span>
            </div>
            <p className="hero-synopsis-snippet">{movie.summary}</p>
            <div className="hero-actions">
              <button className="primary-action" type="button" onClick={() => setShowTrailer(true)}>
                <Play size={17} fill="currentColor" />
                Watch trailer
              </button>
              <button
                className="secondary-action"
                type="button"
                onClick={() => onToggleWatchlist?.(movie.id)}
              >
                {added ? <Check size={17} /> : <Plus size={17} />}
                {added ? "On your watchlist" : "Add to watchlist"}
              </button>
            </div>
          </div>
        </div>
      </section>

      {showTrailer && <TrailerModal movie={movie} onClose={() => setShowTrailer(false)} />}

      <section className="detail-grid content-grid-layout">
        <div className="summary-column">
          <article className="surface-panel detailed-info-card">
            <div className="panel-section-group">
              <h2>Synopsis</h2>
              <p>{movie.summary}</p>
            </div>

            <div className="movie-specs-subgrid">
              <div><span className="spec-label">DIRECTOR</span><span className="spec-value">{movie.director || "Sofia Rentz"}</span></div>
              <div><span className="spec-label">STUDIO</span><span className="spec-value">{movie.studio || "Quantum Pictures"}</span></div>
              <div><span className="spec-label">WRITERS</span><span className="spec-value">{movie.writers || "Marcus Diaz, Elara Voss"}</span></div>
              <div><span className="spec-label">LANGUAGE</span><span className="spec-value">{movie.language || "English"}</span></div>
              <div><span className="spec-label">DURATION</span><span className="spec-value">{movie.duration || "2h 28m"}</span></div>
              <div><span className="spec-label">RATING</span><span className="spec-value">{movie.rating || "PG-13"}</span></div>
            </div>
          </article>

          <article className="surface-panel compact-content-panel">
            <h2>Review summary</h2>
            <p>{movie.reviewSummary || "Viewers praise the tense isolation, slow-burn mystery, and strong central performance."}</p>
          </article>

          <article className="surface-panel write-review-panel">
            <h2>Write a review</h2>
            <textarea
              value={reviewText}
              onChange={(event) => setReviewText(event.target.value)}
              placeholder="Write a public review..."
            />
            <div className="review-form-row">
              <div className="stars-interactive-wrapper">
                <Stars value={rating} size={24} interactive onChange={setRating} />
              </div>
              <button type="button" onClick={submitReview} disabled={!reviewText.trim() || !rating}>
                {posted ? "Posted" : "Post review"}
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
                      className={`recommend-btn ${isRecommended ? 'sent' : ''}`}
                      onClick={() => handleRecommend(friend.id)}
                    >
                      {isRecommended ? (
                        <>
                          <Check size={14} />
                          <span>Sent</span>
                        </>
                      ) : (
                        <>
                          <Send size={13} />
                          <span>Recommend</span>
                        </>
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
          <div className="review-filters">
            {[
              ["all", "All", counts.all],
              ["positive", "Positive", counts.positive],
              ["negative", "Negative", counts.negative],
            ].map(([id, label, count]) => (
              <button key={id} type="button" className={filter === id ? "active" : ""} onClick={() => setFilter(id)}>
                {label}
                <span>{count}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="review-list">
          {visibleReviews.map((review) => {
            const currentStatus = userInteractions[review.id];
            const isLiked = currentStatus === "like";
            const isDisliked = currentStatus === "dislike";

            return (
              <article className="review-card" key={review.id}>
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
                    className={`action-btn like-btn ${isLiked ? 'active' : ''}`} 
                    aria-label="Like review"
                    onClick={() => handleVote(review.id, "like")}
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill={isLiked ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2">
                      <path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3" />
                    </svg>
                    <span className="count">{review.likes ?? 12}</span>
                  </button>
                  
                  <button 
                    type="button"
                    className={`action-btn dislike-btn ${isDisliked ? 'active' : ''}`} 
                    aria-label="Dislike review"
                    onClick={() => handleVote(review.id, "dislike")}
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill={isDisliked ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2">
                      <path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h3a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-3" />
                    </svg>
                    <span className="count">{review.dislikes ?? 2}</span>
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      </section>
    </main>
  );
}
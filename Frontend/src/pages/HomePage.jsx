import { useState } from "react";
import { FiSearch, FiX, FiClock, FiPlay, FiPlus } from "react-icons/fi";
import { movies } from "../data/movies";
import MoviePoster from "../components/Sentix/MoviePoster";
import MovieRail from "../components/Sentix/MovieRail";
import Stars from "../components/Sentix/Stars";

export default function HomePage({ onSelect, isInWatchlist, onToggleWatchlist }) {
  const [view, setView] = useState("feed");
  const [query, setQuery] = useState("");
  const [selectedGenres, setSelectedGenres] = useState([]);
  const [releaseEra, setReleaseEra] = useState("All Time");

  const topMovie = movies[0];

  // All unique genres from data
  const allGenres = ["All", ...new Set(movies.flatMap((m) => m.genres))];

  // Filter movies for search
  const filteredMovies = movies.filter((movie) => {
    const matchesQuery =
      !query ||
      movie.title.toLowerCase().includes(query.toLowerCase()) ||
      movie.genres.some((g) => g.toLowerCase().includes(query.toLowerCase()));

    const matchesGenres =
      selectedGenres.length === 0 ||
      selectedGenres.every((g) => movie.genres.includes(g));

    const matchesEra =
      releaseEra === "All Time" ||
      (releaseEra === "2020s" && movie.year >= 2020) ||
      (releaseEra === "2010s" && movie.year >= 2010 && movie.year < 2020);

    return matchesQuery && matchesGenres && matchesEra;
  });

  const toggleGenre = (genre) => {
    if (genre === "All") {
      setSelectedGenres([]);
      return;
    }
    if (selectedGenres.includes(genre)) {
      setSelectedGenres(selectedGenres.filter((g) => g !== genre));
    } else {
      setSelectedGenres([...selectedGenres, genre]);
    }
  };

  const popularSearches = [
    "Christopher Nolan",
    "Time Travel",
    "Psychological Thriller",
    "Space Opera",
    "Neo-Noir",
    "Japanese Cinema",
    "Dystopia",
    "Mind-bending",
    "A24 Films",
  ];

  const recentSearches = [
    "Psychological Thriller 2024",
    "Nolan films ranked",
    "Best sci-fi this year",
  ];

  return (
    <main className="page-shell">
      <div className="view-tabs">
        <h1>{view === "feed" ? "Home" : "Search movies"}</h1>
        <div className="segmented">
          <button
            className={view === "feed" ? "active" : ""}
            onClick={() => setView("feed")}
          >
            Home
          </button>
          <button
            className={view === "search" ? "active" : ""}
            onClick={() => setView("search")}
          >
            Search
          </button>
        </div>
      </div>

      {view === "feed" ? (
        <>
          <section className="hero-feature">
            <img src={topMovie.backdrop} alt={topMovie.title} />
            <div className="hero-overlay" />
            <div className="hero-copy">
              <span className="eyebrow">Perfectly vibed with you</span>
              <h2>{topMovie.title}</h2>
              <div className="meta-row">
                <Stars value={topMovie.stars} />
                <span>{topMovie.year}</span>
                <span>{topMovie.duration}</span>
                <span>{topMovie.rating}</span>
              </div>
              <p>{topMovie.summary}</p>
              <div className="hero-actions">
                <button className="primary-action" onClick={() => onSelect(topMovie.id)}>
                  <FiPlay size={17} fill="currentColor" /> Watch trailer
                </button>
                <button
                  type="button"
                  className="secondary-action"
                  onClick={() => onToggleWatchlist?.(topMovie.id)}
                >
                  <FiPlus size={17} />
                  {isInWatchlist?.(topMovie.id) ? "On your watchlist" : "Add to watchlist"}
                </button>
              </div>
            </div>
          </section>

          <MovieRail
            title="For you"
            movies={movies}
            onSelect={onSelect}
            isInWatchlist={isInWatchlist}
            onToggleWatchlist={onToggleWatchlist}
          />
          <MovieRail
            title="Trending among friends"
            movies={[...movies].reverse()}
            onSelect={onSelect}
            isInWatchlist={isInWatchlist}
            onToggleWatchlist={onToggleWatchlist}
          />
          <MovieRail
            title="Based on your history"
            movies={[...movies.slice(4), ...movies.slice(0, 4)]}
            onSelect={onSelect}
            isInWatchlist={isInWatchlist}
            onToggleWatchlist={onToggleWatchlist}
          />
        </>
      ) : (
        /* ==================== SEARCH VIEW (Prototype Style) ==================== */
        <section className="search-layout">
          {/* Search Bar */}
          <div className="search-bar">
            <FiSearch size={19} />
            <input
              autoFocus
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search movies, genres, directors, themes..."
            />
            {query && (
              <button onClick={() => setQuery("")} aria-label="Clear">
                <FiX size={17} />
              </button>
            )}
          </div>

          <div className="search-content">
            {/* Sidebar Filters */}
            <div className="filters-sidebar">
              <div className="filter-group">
                <h3>Genres</h3>
                <div className="genre-filters">
                  {allGenres.map((genre) => (
                    <button
                      key={genre}
                      className={`genre-btn ${selectedGenres.includes(genre) || (genre === "All" && selectedGenres.length === 0) ? "active" : ""}`}
                      onClick={() => toggleGenre(genre)}
                    >
                      {genre}
                    </button>
                  ))}
                </div>
              </div>

              <div className="filter-group">
                <h3>Release Era</h3>
                {["All Time", "2020s", "2010s"].map((era) => (
                  <button
                    key={era}
                    className={`era-btn ${releaseEra === era ? "active" : ""}`}
                    onClick={() => setReleaseEra(era)}
                  >
                    {era}
                  </button>
                ))}
              </div>
            </div>

            {/* Main Search Area */}
            <div className="search-main">
              {!query && selectedGenres.length === 0 ? (
                <>
                  {/* Popular Searches */}
                  <div className="popular-searches">
                    <h3>Popular Searches</h3>
                    <div className="chips">
                      {popularSearches.map((term) => (
                        <button
                          key={term}
                          className="chip"
                          onClick={() => setQuery(term)}
                        >
                          {term}
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Recent Searches */}
                  <div className="recent-searches">
                    <h3>Recent Searches</h3>
                    {recentSearches.map((item, i) => (
                      <div key={i} className="recent-item" onClick={() => setQuery(item)}>
                        <FiClock size={16} />
                        <span>{item}</span>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                <>
                  <p className="results-count">
                    {filteredMovies.length} results for <strong>"{query || "your filters"}</strong>
                  </p>
                  <div className="search-results">
                    {filteredMovies.map((movie) => (
                      <MoviePoster
                        key={movie.id}
                        movie={movie}
                        onSelect={onSelect}
                        compact
                        inWatchlist={isInWatchlist?.(movie.id)}
                        onToggleWatchlist={onToggleWatchlist}
                      />
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>
        </section>
      )}
    </main>
  );
}
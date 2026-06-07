import { useEffect, useMemo, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { FiSearch, FiX, FiClock, FiPlay, FiPlus } from "react-icons/fi";
import MoviePoster from "../components/Sentix/MoviePoster";
import MovieRail from "../components/Sentix/MovieRail";
import Stars from "../components/Sentix/Stars";
import { getAllGenres, getYearRange, searchMovies } from "../services/movieService";

export default function HomePage() {
  const { onSelect, watchlist, moviesData } = useOutletContext();
  const { isInWatchlist, toggle: onToggleWatchlist } = watchlist;
  const { forYou = [], trending = [], friends = [], loading = false } = moviesData;
  const [view, setView] = useState("feed");
  const [query, setQuery] = useState("");
  const [selectedGenres, setSelectedGenres] = useState([]);
  const [releaseEra, setReleaseEra] = useState("All Time");

  // Genres catalog: hydrated once on mount from /movies/genres.
  const [allGenres, setAllGenres] = useState(["All"]);
  useEffect(() => {
    let cancelled = false;
    getAllGenres()
      .then((list) => {
        if (cancelled || !Array.isArray(list) || list.length === 0) return;
        setAllGenres(["All", ...list]);
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);

  // Decades catalog: hydrated once on mount from /movies/year-range.
  // Defaults to a sensible fallback so the UI is usable before the API
  // responds (or if the API is unreachable).
  const [eraOptions, setEraOptions] = useState(["All Time"]);
  useEffect(() => {
    let cancelled = false;
    getYearRange()
      .then((data) => {
        if (cancelled || !data || !Array.isArray(data.decades)) return;
        setEraOptions(["All Time", ...data.decades]);
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);

  // Search results: debounced fetch from /movies/search.
  // Only fires when the Search tab is active AND at least one filter is non-empty.
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const hasActiveFilter =
    (query && query.trim().length > 0) ||
    selectedGenres.length > 0 ||
    releaseEra !== "All Time";

  useEffect(() => {
    if (view !== "search") return;
    if (!hasActiveFilter) {
      setSearchResults([]);
      return;
    }
    setSearching(true);
    const handle = setTimeout(() => {
      searchMovies({
        query,
        genres: selectedGenres,
        era: releaseEra,
      })
        .then((list) => setSearchResults(list))
        .catch(() => setSearchResults([]))
        .finally(() => setSearching(false));
    }, 350);
    return () => clearTimeout(handle);
  }, [view, query, selectedGenres, releaseEra, hasActiveFilter]);

  const allMovies = useMemo(() => {
    const seen = new Set();
    return [...forYou, ...trending, ...friends].filter((m) => {
      if (!m || seen.has(m.id)) return false;
      seen.add(m.id);
      return true;
    });
  }, [forYou, trending, friends]);

  const topMovie = allMovies.length > 0 ? allMovies[0] : null;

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
        loading ? (
          <div className="feed-loading" style={{ padding: "2rem", textAlign: "center", color: "var(--text-muted)" }}>
            Loading movies…
          </div>
        ) : (
          <>
            {topMovie && (
              <section className="hero-feature">
                <img src={topMovie.backdrop} alt={topMovie.title} />
                <div className="hero-overlay" />
                <div className="hero-copy">
                  <span className="eyebrow">Perfectly vibed with you</span>
                  <h2>{topMovie.title}</h2>
                  <div className="meta-row">
                    <Stars value={topMovie.stars || 0} />
                    <span>{topMovie.year}</span>
                    <span>{topMovie.duration}</span>
                  </div>
                  <p>{topMovie.summary}</p>
                  <div className="hero-actions">
                    <button className="primary-action" onClick={() => onSelect(topMovie.id)}>
                      <FiPlay size={17} fill="currentColor" /> View details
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
            )}

            {forYou.length > 0 && (
              <MovieRail
                title="For you"
                movies={forYou}
                onSelect={onSelect}
                isInWatchlist={isInWatchlist}
                onToggleWatchlist={onToggleWatchlist}
              />
            )}
            {friends.length > 0 && (
              <MovieRail
                title="Trending among friends"
                movies={friends}
                onSelect={onSelect}
                isInWatchlist={isInWatchlist}
                onToggleWatchlist={onToggleWatchlist}
              />
            )}
            {trending.length > 0 && (
              <MovieRail
                title="Trending"
                movies={trending}
                onSelect={onSelect}
                isInWatchlist={isInWatchlist}
                onToggleWatchlist={onToggleWatchlist}
              />
            )}
          </>
        )
      ) : (
        <section className="search-layout">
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
                {eraOptions.map((era) => (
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

            <div className="search-main">
              {!hasActiveFilter ? (
                <>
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
              ) : searching ? (
                <p className="results-count" style={{ color: "var(--text-muted)" }}>
                  Searching…
                </p>
              ) : (
                <>
                  <p className="results-count">
                    {searchResults.length} result{searchResults.length === 1 ? "" : "s"} for <strong>"{query || "your filters"}"</strong>
                  </p>
                  {searchResults.length === 0 ? (
                    <p style={{ padding: "1rem 0", color: "var(--text-muted)" }}>
                      No movies match. Try a different search.
                    </p>
                  ) : (
                    <div className="search-results">
                      {searchResults.map((movie) => (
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
                  )}
                </>
              )}
            </div>
          </div>
        </section>
      )}
    </main>
  );
}

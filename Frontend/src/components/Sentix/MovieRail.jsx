import { useRef, useEffect } from "react";
import { FiChevronLeft as ChevronLeft, FiChevronRight as ChevronRight } from "react-icons/fi";
import MoviePoster from "./MoviePoster";

export default function MovieRail({
  title,
  movies,
  onSelect,
  isInWatchlist,
  onToggleWatchlist,
  infiniteLoop = true,
}) {
  const railRef = useRef(null);
  
  // Create a tripled array for seamless infinite scroll if enabled
  const loopMovies = infiniteLoop ? [...movies, ...movies, ...movies] : movies;

  const scroll = (direction) => {
    const container = railRef.current;
    if (!container) return;
    
    const scrollAmount = 420;
    const currentScroll = container.scrollLeft;
    const maxScroll = container.scrollWidth - container.clientWidth;
    
    let newScroll = currentScroll + (direction * scrollAmount);
    
    if (infiniteLoop) {
      // Handle infinite scroll boundaries
      if (newScroll <= 0) {
        // Jump to the middle third when reaching the start
        const middleSection = (movies.length * 178 + (movies.length - 1) * 16) * 2;
        container.scrollLeft = middleSection;
        newScroll = middleSection + (direction * scrollAmount);
      } else if (newScroll >= maxScroll) {
        // Jump to the middle third when reaching the end
        const middleSection = (movies.length * 178 + (movies.length - 1) * 16);
        container.scrollLeft = middleSection;
        newScroll = middleSection + (direction * scrollAmount);
      }
    } else {
      // Standard bounded scroll
      if (newScroll < 0) newScroll = 0;
      if (newScroll > maxScroll) newScroll = maxScroll;
    }
    
    container.scrollTo({ left: newScroll, behavior: "smooth" });
  };

  // Reset scroll position
  useEffect(() => {
    if (railRef.current && movies.length > 0) {
      if (infiniteLoop) {
        const middleSection = (movies.length * 178 + (movies.length - 1) * 16);
        railRef.current.scrollLeft = middleSection;
      } else {
        railRef.current.scrollLeft = 0;
      }
    }
  }, [movies, infiniteLoop]);

  return (
    <section className="movie-section">
      <div className="section-heading">
        <h2>{title}</h2>
        {movies.length > 0 && (
          <div className="rail-controls">
            <button type="button" onClick={() => scroll(-1)} aria-label={`Scroll ${title} left`}>
              <ChevronLeft size={18} />
            </button>
            <button type="button" onClick={() => scroll(1)} aria-label={`Scroll ${title} right`}>
              <ChevronRight size={18} />
            </button>
          </div>
        )}
      </div>
      <div className="rail-viewport" ref={railRef}>
        <div className="rail-track">
          {loopMovies.map((movie, index) => (
            <MoviePoster
              key={`${movie.id}-${index}`}
              movie={movie}
              onSelect={onSelect}
              inWatchlist={isInWatchlist?.(movie.id)}
              onToggleWatchlist={onToggleWatchlist}
            />
          ))}
        </div>
      </div>
    </section>
  );
}
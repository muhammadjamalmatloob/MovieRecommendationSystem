import { useState } from "react";

const POPULAR_MOVIES = [
  { id: 1,  title: "Minions",                          year: 2015, genre: "Animation" },
  { id: 2,  title: "Wonder Woman",                     year: 2017, genre: "Action"    },
  { id: 3,  title: "Beauty and the Beast",             year: 2017, genre: "Fantasy"   },
  { id: 4,  title: "Baby Driver",                      year: 2017, genre: "Crime"     },
  { id: 5,  title: "Big Hero 6",                       year: 2014, genre: "Animation" },
  { id: 6,  title: "Deadpool",                         year: 2016, genre: "Action"    },
  { id: 7,  title: "Guardians of the Galaxy Vol. 2",  year: 2017, genre: "Sci-Fi"    },
  { id: 8,  title: "Avatar",                           year: 2009, genre: "Sci-Fi"    },
  { id: 9,  title: "John Wick",                        year: 2014, genre: "Thriller"  },
  { id: 10, title: "Gone Girl",                        year: 2014, genre: "Mystery"   },
  { id: 11, title: "Inception",                        year: 2010, genre: "Sci-Fi"    },
  { id: 12, title: "The Dark Knight",                  year: 2008, genre: "Crime"     },
  { id: 13, title: "Interstellar",                     year: 2014, genre: "Sci-Fi"    },
  { id: 14, title: "Parasite",                         year: 2019, genre: "Drama"     },
  { id: 15, title: "La La Land",                       year: 2016, genre: "Romance"   },
  { id: 16, title: "Get Out",                          year: 2017, genre: "Horror"    },
];

export default function StepThree({ data, update, onSubmit, onBack }) {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const toggleMovie = (id) => {
    const current = data.likedMovies;
    if (current.includes(id)) {
      update({ likedMovies: current.filter((m) => m !== id) });
    } else {
      update({ likedMovies: [...current, id] });
    }
  };

  const handleSubmit = async () => {
    if (data.likedMovies.length < 3) {
      setError("Pick at least 3 movies so we can learn your taste.");
      return;
    }
    setError("");
    setLoading(true);
    await new Promise((r) => setTimeout(r, 1200));
    setLoading(false);
    onSubmit();
  };

  return (
    <div className="step-content">
      <div className="step-header">
        <h2>
          <span className="accent-word">Mark movies you've enjoyed</span>
        </h2>
        <p>
          Pick at least 3 — the more you select, the sharper your recommendations.
        </p>
      </div>

      <div className="section-label">
        Your picks{" "}
        <span className="count-badge">{data.likedMovies.length} selected</span>
      </div>

      <div className="movie-grid">
        {POPULAR_MOVIES.map((movie) => {
          const selected = data.likedMovies.includes(movie.id);
          return (
            <button
              key={movie.id}
              type="button"
              className={`movie-card ${selected ? "selected" : ""}`}
              onClick={() => toggleMovie(movie.id)}
            >
              <div className="movie-info">
                <span className="movie-title">{movie.title}</span>
                <span className="movie-meta">
                  {movie.year} · {movie.genre}
                </span>
              </div>
              <div className="movie-check">{selected ? "✓" : ""}</div>
            </button>
          );
        })}
      </div>

      {error && <p className="error-msg inline-error">{error}</p>}

      <div className="btn-row">
        <button className="btn-secondary" onClick={onBack} disabled={loading}>
          Back
        </button>
        <button
          className={`btn-primary ${loading ? "loading" : ""}`}
          onClick={handleSubmit}
          disabled={loading}
        >
          {loading ? (
            <span className="spinner-wrap">
              <span className="spinner" /> Building your profile…
            </span>
          ) : (
            "Launch My Feed"
          )}
        </button>
      </div>
    </div>
  );
}

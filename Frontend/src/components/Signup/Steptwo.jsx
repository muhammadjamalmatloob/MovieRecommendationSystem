import { useState, useRef, useEffect } from "react";

const GENRES = [
  { id: "Action" },
  { id: "Adventure" },
  { id: "Animation" },
  { id: "Comedy" },
  { id: "Crime" },
  { id: "Documentary" },
  { id: "Drama" },
  { id: "Family" },
  { id: "Fantasy" },
  { id: "History" },
  { id: "Horror" },
  { id: "Music" },
  { id: "Mystery" },
  { id: "Romance" },
  { id: "Science Fiction" },
  { id: "Thriller" },
  { id: "War" },
  { id: "Western" },
];

const LANGUAGES = [
  { code: "en",    label: "English" },
  { code: "multi", label: "Open to Foreign Films" },
  { code: "ko",    label: "Korean (한국어)" },
  { code: "es",    label: "Spanish (Español)" },
  { code: "fr",    label: "French (Français)" },
];

const ERAS = [
  { id: "classic", label: "Classics",   sub: "Pre-1990" },
  { id: "90s",     label: "90s–2000s",  sub: "Nostalgia era" },
  { id: "modern",  label: "Modern",     sub: "2010s–Now" },
  { id: "any",     label: "Any Era",    sub: "Surprise me" },
];

export default function StepTwo({ data, update, onNext, onBack }) {
  const [error, setError] = useState("");
  const langSectionRef = useRef(null);

  // ✅ FIX: Auto-scroll down to language / era section when 5 genres selected
  useEffect(() => {
    if (data.genres.length === 5 && langSectionRef.current) {
      // Small delay so the "hint" banner renders first
      setTimeout(() => {
        langSectionRef.current.scrollIntoView({
          behavior: "smooth",
          block: "start",
        });
      }, 150);
    }
  }, [data.genres.length]);

  const toggleGenre = (genre) => {
    const current = data.genres;
    if (current.includes(genre)) {
      update({ genres: current.filter((g) => g !== genre) });
    } else if (current.length < 5) {
      update({ genres: [...current, genre] });
    }
  };

  const handleNext = () => {
    if (data.genres.length < 2) {
      setError("Please select at least 2 genres to continue.");
      return;
    }
    if (!data.era) {
      setError("Please pick a preferred era before continuing.");
      return;
    }
    setError("");
    onNext();
  };

  const maxGenresReached = data.genres.length >= 5;

  return (
    <div className="step-content">
      <div className="step-header">
        <h2>
          <span className="accent-word">What do you love watching?</span>
        </h2>
        <p>Pick 2–5 genres. This seeds your recommendations instantly.</p>
      </div>

      {/* Genre section */}
      <div className="section-label">
        Genres{" "}
        <span className="count-badge">{data.genres.length} / 5</span>
      </div>

      <div className="genre-grid">
        {GENRES.map(({ id }) => (
          <button
            key={id}
            type="button"
            className={`genre-chip ${
              data.genres.includes(id) ? "selected" : ""
            } ${maxGenresReached && !data.genres.includes(id) ? "disabled" : ""}`}
            onClick={() => toggleGenre(id)}
          >
            {id}
          </button>
        ))}
      </div>

      {/* ✅ Hint banner when 5 genres picked — triggers auto-scroll */}
      {maxGenresReached && (
        <div className="genre-hint">
          Nice picks! Now choose your language &amp; era below.
        </div>
      )}

      <div className="step-divider" />

      {/* ── Language ── scrolls into view after 5 genres */}
      <div ref={langSectionRef}>
        <div className="section-label" style={{ marginBottom: "12px" }}>
          Language Preference
        </div>
        <div className="language-grid">
          {LANGUAGES.map(({ code, label }) => (
            <button
              key={code}
              type="button"
              className={`lang-chip ${
                data.language === code ? "selected" : ""
              }`}
              onClick={() => update({ language: code })}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* ── Era ── */}
      <div>
        <div className="section-label" style={{ marginBottom: "12px" }}>
          Preferred Era
        </div>
        <div className="era-grid">
          {ERAS.map(({ id, label, sub }) => (
            <button
              key={id}
              type="button"
              className={`era-card ${data.era === id ? "selected" : ""}`}
              onClick={() => update({ era: id })}
            >
              <span className="era-label">{label}</span>
              <span className="era-sub">{sub}</span>
            </button>
          ))}
        </div>
      </div>

      {error && <p className="error-msg inline-error">{error}</p>}

      <div className="btn-row">
        <button className="btn-secondary" onClick={onBack}>
          ← Back
        </button>
        <button className="btn-primary" onClick={handleNext}>
          Continue →
        </button>
      </div>
    </div>
  );
}

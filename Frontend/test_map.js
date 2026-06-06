const raw = [{movie: {id: 253, imdb_id: null, tmdb_id: 628, title: 'Interview with the Vampire', release_date: '1994-11-11', poster_url: 'abc'}, score: 3}];
function mapMovieFromApi(raw) {
  if (!raw) return null;
  const m = raw.movie || raw;
  if (!m || !m.id) return null;
  return { id: m.id, title: m.title };
}
console.log(raw.map(mapMovieFromApi).filter(Boolean));

import api from "./api";

export async function createReview(movieId, reviewText) {
  const res = await api.post("/reviews/create", {
    movie_id: movieId,
    review_text: reviewText,
  });
  return res.data;
}

export async function editReview(mongoId, reviewText) {
  const res = await api.put(`/reviews/edit/${mongoId}`, {
    review_text: reviewText,
  });
  return res.data;
}

export async function deleteReview(mongoId) {
  const res = await api.delete(`/reviews/${mongoId}`);
  return res.data;
}

export async function likeReview(mongoId) {
  const res = await api.post(`/reviews/like/${mongoId}`);
  return res.data;
}

export async function getMovieReviews(movieId, filterType = "all") {
  const res = await api.get(`/reviews/movie/${movieId}`, {
    params: { filter_type: filterType },
  });
  return res.data;
}

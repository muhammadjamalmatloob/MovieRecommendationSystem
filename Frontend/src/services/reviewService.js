import api from "./api";

export async function createReview(movieId, reviewText) {
  const res = await api.post("/reviews/create", {
    movie_id: movieId,
    review_text: reviewText,
  });
  return res.data;
}

export async function editReview(reviewId, reviewText) {
  const res = await api.put(`/reviews/edit/${reviewId}`, {
    review_text: reviewText,
  });
  return res.data;
}

export async function deleteReview(reviewId) {
  const res = await api.delete(`/reviews/${reviewId}`);
  return res.data;
}

export async function likeReview(reviewId) {
  const res = await api.post(`/reviews/like/${reviewId}`);
  return res.data;
}

export async function getMovieReviews(movieId, filterType = "all") {
  const res = await api.get(`/reviews/movie/${movieId}`, {
    params: { filter_type: filterType },
  });
  return res.data;
}

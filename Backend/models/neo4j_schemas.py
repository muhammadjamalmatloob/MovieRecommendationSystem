from pydantic import BaseModel, Field
from typing import List, Optional

class SignupPreferences(BaseModel):
    keywords: List[str] = Field(..., description="List of keyword/genre strings the user selects on signup")

class RateMovieRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="Movie rating scale must be between 1 and 5 stars")

class MovieRecommendationResponse(BaseModel):
    movie_id: int
    title: str
    similarity_score: Optional[float] = Field(None, description="Calculated Vector Cosine / Content Similarity Metric")
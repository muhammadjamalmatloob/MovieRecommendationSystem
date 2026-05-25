from pydantic import BaseModel, Field
from typing import Optional

class ReviewCreate(BaseModel):
    movie_id: int = Field(..., description="The ID of the movie being reviewed")
    review_text: str = Field(..., min_length=5, description="The raw textual content of the review")

class ReviewUpdate(BaseModel):
    review_text: str = Field(..., min_length=5, description="The updated text content of the review")

class ReviewResponse(BaseModel):
    review_id: int = Field(..., description="The unique integer identifier of the review")
    userId: int
    movieId: int
    review_text: str
    sentiment_result: int = Field(..., description="0 for Negative, 1 for Positive")
    likes_count: int = Field(0, description="The total number of endorsements/likes this review has captured")

    class Config:
        from_attributes = True
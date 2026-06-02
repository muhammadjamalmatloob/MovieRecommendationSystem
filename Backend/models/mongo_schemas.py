from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    movie_id: int = Field(..., description="The ID of the movie being reviewed")
    review_text: str = Field(..., min_length=5, description="The raw textual content of the review")


class ReviewUpdate(BaseModel):
    review_text: str = Field(..., min_length=5, description="The updated text content of the review")


class ReviewResponse(BaseModel):
    mongo_id: str = Field(..., description="The MongoDB ObjectId as a 24-char hex string")
    user_id: int = Field(..., description="The ID of the user who wrote the review")
    review_text: str
    sentiment_result: int = Field(..., description="0 for Negative, 1 for Positive")
    likes_count: int = Field(0, description="Total number of likes this review has captured")

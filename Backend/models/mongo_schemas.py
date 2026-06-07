from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    review_id: int | None = Field(None, description="Server-assigned cross-DB bridge ID; ignored by client")
    movie_id: int = Field(..., description="The PGSQL ID of the movie being reviewed")
    review_text: str = Field(..., min_length=5, description="The raw textual content of the review")


class ReviewUpdate(BaseModel):
    review_text: str = Field(..., min_length=5, description="The updated text content of the review")


class ReviewResponse(BaseModel):
    review_id: int = Field(..., description="The shared cross-DB bridge ID (integer)")
    mongo_id: str | None = Field(None, description="MongoDB ObjectId hex string (deprecated bridge; nullable)")
    user_id: int = Field(..., description="The ID of the user who wrote the review")
    review_text: str
    sentiment_result: int = Field(..., description="0 for Negative, 1 for Positive")
    likes_count: int = Field(0, description="Total number of likes this review has captured")

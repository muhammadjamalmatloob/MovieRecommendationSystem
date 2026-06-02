from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection
from neo4j import Session as Neo4jSession
from typing import Annotated, Optional
import random


from routers.auth import get_current_user
from database.mongodb_database import get_mongo_reviews
from database.neo4j_database import get_neo4j_session
from models.mongo_schemas import ReviewCreate, ReviewUpdate


from services import sentiment_service

router = APIRouter(
    prefix="/reviews",
    tags=["reviews"]
)

# Shared Dependencies
mongo_dependency = Annotated[Collection, Depends(get_mongo_reviews)]
neo4j_dependency = Annotated[Neo4jSession, Depends(get_neo4j_session)]
user_dependency = Annotated[dict, Depends(get_current_user)]


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_movie_review(
    review_in: ReviewCreate,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency
):
    
    sentiment_flag = sentiment_service.analyze_text_sentiment(review_in.review_text)

    
    generated_review_id = random.randint(1000000, 9999999)

    
    mongo_document = {
        "review_id": generated_review_id,
        "userId": user["id"],
        "movieId": review_in.movie_id,
        "review_text": review_in.review_text,
        "sentiment_result": sentiment_flag,
        "likes_count": 0
    }
    mongo_coll.insert_one(mongo_document)

    
    sentiment_label = "Positive" if sentiment_flag == 1 else "Negative"
    neo4j_sync_query = """
    MERGE (u:User {id: $user_id})
    MERGE (m:Movie {id: $movie_id})
    MERGE (rev:Review {id: $review_id})
    SET rev.sentiment = $sentiment
    MERGE (rev)-[:ABOUT_MOVIE]->(m)
    MERGE (u)-[:WROTE]->(rev)
    """
    neo4j_db.run(
        neo4j_sync_query,
        user_id=user["id"],
        movie_id=review_in.movie_id,
        review_id=generated_review_id,
        sentiment=sentiment_label
    )

    mongo_document.pop("_id", None)
    return {"message": "Review recorded successfully", "review": mongo_document}


@router.put("/edit/{review_id}", status_code=status.HTTP_200_OK)
async def edit_movie_review(
    review_id: int,
    review_edit: ReviewUpdate,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency
):
    
    existing_review = mongo_coll.find_one({"review_id": review_id, "userId": user["id"]})
    if not existing_review:
        raise HTTPException(status_code=404, detail="Review not found or edit permission denied.")

    
    new_sentiment_flag = sentiment_service.analyze_text_sentiment(review_edit.review_text)

    
    mongo_coll.update_one(
        {"review_id": review_id},
        {"$set": {
            "review_text": review_edit.review_text,
            "sentiment_result": new_sentiment_flag
        }}
    )

    new_label = "Positive" if new_sentiment_flag == 1 else "Negative"
    neo4j_update_query = """
    MATCH (rev:Review {id: $review_id})
    SET rev.sentiment = $sentiment
    """
    neo4j_db.run(neo4j_update_query, review_id=review_id, sentiment=new_label)

    return {"message": "Review modified successfully", "new_sentiment": new_label}


@router.post("/like/{review_id}", status_code=status.HTTP_200_OK)
async def like_movie_review(
    review_id: int,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency
):
    """
    Links a [:LIKED] node relationship map edge in Neo4j and performs an 
    atomic increment ($inc) operation on the like counter in MongoDB.
    """

    neo4j_like_query = """
    MATCH (u:User {id: $user_id})
    MATCH (r:Review {id: $review_id})
    MERGE (u)-[l:LIKED]->(r)
    ON CREATE SET l.timestamp = timestamp()
    RETURN count(l) AS link_created
    """
    graph_res = neo4j_db.run(neo4j_like_query, user_id=user["id"], review_id=review_id).single()
    
    # 2. If the relationship already existed, return an error or notice
    if not graph_res or graph_res["link_created"] == 0:
        return {"message": "You have already liked this review resource."}

    # 3. Increment the denormalized likes counter in MongoDB atomically
    mongo_coll.update_one(
        {"review_id": review_id},
        {"$inc": {"likes_count": 1}}
    )

    return {"message": "Review liked successfully"}


@router.get("/movie/{movie_id}", status_code=status.HTTP_200_OK)
async def get_movie_reviews(
    movie_id: int,
    mongo_coll: mongo_dependency,
    filter_type: Optional[str] = "all"  
):
    """
    Fetches movie reviews from MongoDB, applying sentiment analysis 
    filters based on the 'filter_type' parameter.
    """
    query = {"movieId": movie_id}

    if filter_type == "positive":
        query["sentiment_result"] = 1
    elif filter_type == "negative":
        query["sentiment_result"] = 0

    
    cursor = mongo_coll.find(query).sort("likes_count", -1)
    
    reviews_list = []
    for doc in cursor:
        doc.pop("_id", None)  
        reviews_list.append(doc)

    return {"movie_id": movie_id, "filter_applied": filter_type, "reviews": reviews_list}
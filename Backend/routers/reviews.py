from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection
from neo4j import Session as Neo4jSession
from typing import Annotated, Optional
from sqlalchemy.orm import Session
from bson.objectid import ObjectId
import asyncio


from routers.auth import get_current_user
from database.mongodb_database import get_mongo_reviews
from database.neo4j_database import get_neo4j_session
from database.pgsql_database import SessionLocal
from models.mongo_schemas import ReviewCreate, ReviewUpdate
from models.pgsql_models import Movies


from services import sentiment_service

router = APIRouter(
    prefix="/reviews",
    tags=["reviews"]
)

# Shared Dependencies
mongo_dependency = Annotated[Collection, Depends(get_mongo_reviews)]
neo4j_dependency = Annotated[Neo4jSession, Depends(get_neo4j_session)]
user_dependency = Annotated[dict, Depends(get_current_user)]


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


def _update_movie_stats_sync(movie_id: int, mongo_ids: list[str], mongo_coll: Collection):
    if not mongo_ids:
        db = SessionLocal()
        try:
            db.query(Movies).filter(Movies.id == movie_id).update({
                Movies.review_count: 0,
                Movies.avg_rating: 0.0
            })
            db.commit()
        finally:
            db.close()
        return

    oids = [ObjectId(mid) for mid in mongo_ids]
    pipeline = [
        {"$match": {"_id": {"$in": oids}}},
        {"$group": {
            "_id": None,
            "count": {"$sum": 1},
            "avg": {"$avg": "$sentiment_result"}
        }}
    ]
    result = list(mongo_coll.aggregate(pipeline))

    db = SessionLocal()
    try:
        if result:
            stats = result[0]
            db.query(Movies).filter(Movies.id == movie_id).update({
                Movies.review_count: stats["count"],
                Movies.avg_rating: round(stats["avg"], 2)
            })
        else:
            db.query(Movies).filter(Movies.id == movie_id).update({
                Movies.review_count: 0,
                Movies.avg_rating: 0.0
            })
        db.commit()
    finally:
        db.close()


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_movie_review(
    review_in: ReviewCreate,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    sentiment_flag = sentiment_service.analyze_text_sentiment(review_in.review_text)

    insert_result = mongo_coll.insert_one({
        "review_text": review_in.review_text,
        "sentiment_result": sentiment_flag,
        "likes_count": 0
    })

    mongo_id_str = str(insert_result.inserted_id)

    sentiment_label = "Positive" if sentiment_flag == 1 else "Negative"
    neo4j_db.run(
        """
        MERGE (u:User {id: $user_id})
        MERGE (m:Movie {id: $movie_id})
        MERGE (rev:Review {mongo_id: $mongo_id})
        SET rev.sentiment = $sentiment
        MERGE (rev)-[:ABOUT_MOVIE]->(m)
        MERGE (u)-[:WROTE]->(rev)
        """,
        user_id=user["id"],
        movie_id=review_in.movie_id,
        mongo_id=mongo_id_str,
        sentiment=sentiment_label
    )

    # Fire AFTER neo4j MERGE so the new Review node exists when the task runs
    asyncio.create_task(update_movie_stats_bg(review_in.movie_id, mongo_coll, neo4j_db))

    return {
        "message": "Review recorded successfully",
        "review": {
            "mongo_id": mongo_id_str,
            "user_id": user["id"],
            "review_text": review_in.review_text,
            "sentiment_result": sentiment_flag,
            "likes_count": 0
        }
    }


@router.put("/edit/{mongo_id}", status_code=status.HTTP_200_OK)
async def edit_movie_review(
    mongo_id: str,
    review_edit: ReviewUpdate,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    ownership = neo4j_db.run(
        "MATCH (u:User {id: $user_id})-[:WROTE]->(rev:Review {mongo_id: $mongo_id}) "
        "OPTIONAL MATCH (rev)-[:ABOUT_MOVIE]->(m:Movie) "
        "RETURN rev.mongo_id AS found, m.id AS movie_id",
        user_id=user["id"],
        mongo_id=mongo_id
    ).single()

    if not ownership or not ownership.get("found"):
        raise HTTPException(status_code=404, detail="Review not found or edit permission denied.")

    movie_id = ownership.get("movie_id")
    new_sentiment_flag = sentiment_service.analyze_text_sentiment(review_edit.review_text)

    mongo_coll.update_one(
        {"_id": ObjectId(mongo_id)},
        {"$set": {
            "review_text": review_edit.review_text,
            "sentiment_result": new_sentiment_flag
        }}
    )

    if movie_id:
        asyncio.create_task(update_movie_stats_bg(movie_id, mongo_coll, neo4j_db))

    new_label = "Positive" if new_sentiment_flag == 1 else "Negative"
    neo4j_db.run(
        "MATCH (rev:Review {mongo_id: $mongo_id}) SET rev.sentiment = $sentiment",
        mongo_id=mongo_id,
        sentiment=new_label
    )

    return {"message": "Review modified successfully", "new_sentiment": new_label}


@router.post("/like/{mongo_id}", status_code=status.HTTP_200_OK)
async def like_movie_review(
    mongo_id: str,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency
):
    # Step 1: Check if the user already liked this review
    existing = neo4j_db.run(
        "MATCH (u:User {id: $user_id})-[l:LIKED]->(r:Review {mongo_id: $mongo_id}) "
        "RETURN count(l) AS cnt",
        user_id=user["id"],
        mongo_id=mongo_id
    ).single()

    if existing and existing["cnt"] > 0:
        return {"message": "You have already liked this review resource."}

    # Step 2: Create the LIKED relationship (user hasn't liked yet)
    neo4j_db.run(
        "MATCH (u:User {id: $user_id}), (r:Review {mongo_id: $mongo_id}) "
        "CREATE (u)-[:LIKED {timestamp: timestamp()}]->(r)",
        user_id=user["id"],
        mongo_id=mongo_id
    )

    # Step 3: Atomically increment the likes counter in MongoDB
    mongo_coll.update_one(
        {"_id": ObjectId(mongo_id)},
        {"$inc": {"likes_count": 1}}
    )

    return {"message": "Review liked successfully"}


@router.get("/movie/{movie_id}", status_code=status.HTTP_200_OK)
async def get_movie_reviews(
    movie_id: int,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    filter_type: Optional[str] = "all"
):
    records = neo4j_db.run(
        """
        MATCH (m:Movie {id: $movie_id})<-[:ABOUT_MOVIE]-(rev:Review)<-[:WROTE]-(u:User)
        RETURN rev.mongo_id AS mongo_id, u.id AS user_id, rev.sentiment AS sentiment
        ORDER BY rev.mongo_id
        """,
        movie_id=movie_id
    ).data()

    if not records:
        return {"movie_id": movie_id, "filter_applied": filter_type, "reviews": []}

    reviews = []
    for rec in records:
        mid = rec.get("mongo_id")
        uid = rec.get("user_id")
        sentiment_label = rec.get("sentiment")

        if not mid:
            continue

        doc = mongo_coll.find_one({"_id": ObjectId(mid)})
        if not doc:
            continue

        sent_val = doc.get("sentiment_result", 0)
        if filter_type == "positive" and sent_val != 1:
            continue
        if filter_type == "negative" and sent_val != 0:
            continue

        reviews.append({
            "mongo_id": mid,
            "user_id": uid,
            "review_text": doc.get("review_text", ""),
            "sentiment_result": sent_val,
            "likes_count": doc.get("likes_count", 0),
            "sentiment_label": sentiment_label
        })

    return {"movie_id": movie_id, "filter_applied": filter_type, "reviews": reviews}


@router.delete("/{mongo_id}", status_code=status.HTTP_200_OK)
async def delete_movie_review(
    mongo_id: str,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    ownership = neo4j_db.run(
        "MATCH (u:User {id: $user_id})-[:WROTE]->(rev:Review {mongo_id: $mongo_id}) "
        "OPTIONAL MATCH (rev)-[:ABOUT_MOVIE]->(m:Movie) "
        "RETURN rev.mongo_id AS found, m.id AS movie_id",
        user_id=user["id"],
        mongo_id=mongo_id
    ).single()

    if not ownership or not ownership.get("found"):
        raise HTTPException(status_code=404, detail="Review not found or delete permission denied.")

    movie_id = ownership.get("movie_id")

    mongo_coll.delete_one({"_id": ObjectId(mongo_id)})

    neo4j_db.run(
        "MATCH (rev:Review {mongo_id: $mongo_id}) DETACH DELETE rev",
        mongo_id=mongo_id
    )

    if movie_id:
        asyncio.create_task(update_movie_stats_bg(movie_id, mongo_coll, neo4j_db))

    return {"message": "Review deleted successfully"}


async def update_movie_stats_bg(
    movie_id: int,
    mongo_coll: Collection,
    neo4j_db: Neo4jSession
):
    result = neo4j_db.run(
        "MATCH (m:Movie {id: $movie_id})<-[:ABOUT_MOVIE]-(rev:Review) "
        "RETURN collect(rev.mongo_id) AS mongo_ids",
        movie_id=movie_id
    ).single()

    mongo_ids = result["mongo_ids"] if result else []
    await asyncio.to_thread(_update_movie_stats_sync, movie_id, mongo_ids, mongo_coll)

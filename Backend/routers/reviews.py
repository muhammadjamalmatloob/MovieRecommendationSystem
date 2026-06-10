from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.collection import Collection
from neo4j import Session as Neo4jSession
from typing import Annotated, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import asyncio

from routers.auth import get_current_user, get_current_user_optional
from database.mongodb_database import get_mongo_reviews
from database.neo4j_database import get_neo4j_session
from database.pgsql_database import SessionLocal
from models.mongo_schemas import ReviewCreate, ReviewUpdate
from models.pgsql_models import Movies, Users
from services import sentiment_service


router = APIRouter(
    prefix="/reviews",
    tags=["reviews"]
)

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


async def _neo4j(fn, timeout: float = 3.0):
    loop = asyncio.get_event_loop()
    return await asyncio.wait_for(loop.run_in_executor(None, fn), timeout=timeout)


def _update_movie_review_count_sync(movie_id: int, mongo_coll: Collection) -> None:
    """Refresh Movies.review_count from Mongo (does NOT touch avg_rating;
    avg_rating is stars-based and updated by the rate endpoint, per Phase 6 Task 6.2)."""
    db = SessionLocal()
    try:
        count = mongo_coll.count_documents({"movie_id": movie_id})
        db.query(Movies).filter(Movies.id == movie_id).update({
            Movies.review_count: count
        })
        db.commit()
    finally:
        db.close()


async def update_movie_review_count_bg(movie_id: int, mongo_coll: Collection):
    await asyncio.to_thread(_update_movie_review_count_sync, movie_id, mongo_coll)


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_movie_review(
    review_in: ReviewCreate,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    movie = db.query(Movies).filter(Movies.id == review_in.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found.")

    sentiment_flag = sentiment_service.analyze_text_sentiment(review_in.review_text)
    now = datetime.now(timezone.utc)

    def _next_review_id_sync() -> int:
        latest = mongo_coll.find_one(
            filter={"review_id": {"$type": "number"}},
            sort=[("review_id", -1)],
            projection={"review_id": 1, "_id": 0}
        )
        return int(latest["review_id"]) + 1 if latest and "review_id" in latest else 1

    next_review_id = await asyncio.to_thread(_next_review_id_sync)

    mongo_coll.insert_one({
        "review_id": next_review_id,
        "user_id": user["id"],
        "movie_id": review_in.movie_id,
        "tmdb_id": movie.tmdb_id,
        "review_text": review_in.review_text,
        "sentiment_result": sentiment_flag,
        "likes_count": 0,
        "created_at": now
    })

    sentiment_label = "Positive" if sentiment_flag == 1 else "Negative"

    try:
        await _neo4j(lambda: neo4j_db.run(
            """
            MERGE (u:User {id: $user_id})
            MERGE (m:Movie {id: $movie_id})
            MERGE (rev:Review {review_id: $review_id})
            SET rev.sentiment  = $sentiment,
                rev.tmdb_id    = $tmdb_id,
                rev.created_at = coalesce(rev.created_at, $created_at)
            MERGE (rev)-[:ABOUT_MOVIE]->(m)
            MERGE (u)-[:WROTE]->(rev)
            """,
            user_id=user["id"],
            movie_id=review_in.movie_id,
            review_id=next_review_id,
            tmdb_id=movie.tmdb_id,
            sentiment=sentiment_label,
            created_at=now.isoformat()
        ).consume())
    except Exception:
        pass

    asyncio.create_task(update_movie_review_count_bg(review_in.movie_id, mongo_coll))

    # Pull the reviewer's display fields so the new comment can render
    # immediately in the UI without a second round-trip.
    def _load_reviewer() -> Optional[Users]:
        return db.query(Users).filter(Users.id == user["id"]).first()

    reviewer = await asyncio.to_thread(_load_reviewer)

    try:
        user_rating_record = await _neo4j(lambda: neo4j_db.run(
            "MATCH (u:User {id: $user_id})-[r:RATED]->(m:Movie {id: $movie_id}) RETURN r.stars AS stars",
            user_id=user["id"], movie_id=review_in.movie_id
        ).single())
        user_rating = user_rating_record["stars"] if user_rating_record else None
    except Exception:
        user_rating = None

    return {
        "message": "Review recorded successfully",
        "review": {
            "review_id": next_review_id,
            "user_id": user["id"],
            "username": reviewer.username if reviewer else None,
            "user_avatar": reviewer.profile if reviewer else None,
            "movie_id": review_in.movie_id,
            "review_text": review_in.review_text,
            "sentiment_result": sentiment_flag,
            "user_rating": user_rating,
            "likes_count": 0,
            "created_at": now.isoformat()
        }
    }


@router.put("/edit/{review_id}", status_code=status.HTTP_200_OK)
async def edit_movie_review(
    review_id: int,
    review_edit: ReviewUpdate,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    try:
        ownership = await _neo4j(lambda: neo4j_db.run(
            "MATCH (u:User {id: $user_id})-[:WROTE]->(rev:Review {review_id: $review_id}) "
            "OPTIONAL MATCH (rev)-[:ABOUT_MOVIE]->(m:Movie) "
            "RETURN rev.review_id AS found, m.id AS movie_id",
            user_id=user["id"],
            review_id=review_id
        ).single())
    except Exception:
        ownership = None

    if not ownership or ownership.get("found") is None:
        raise HTTPException(status_code=404, detail="Review not found or edit permission denied.")

    movie_id = ownership.get("movie_id")
    new_sentiment_flag = sentiment_service.analyze_text_sentiment(review_edit.review_text)

    mongo_coll.update_one(
        {"review_id": review_id},
        {"$set": {
            "review_text": review_edit.review_text,
            "sentiment_result": new_sentiment_flag
        }}
    )

    new_label = "Positive" if new_sentiment_flag == 1 else "Negative"

    try:
        await _neo4j(lambda: neo4j_db.run(
            "MATCH (rev:Review {review_id: $review_id}) SET rev.sentiment = $sentiment",
            review_id=review_id,
            sentiment=new_label
        ).consume())
    except Exception:
        pass

    if movie_id:
        asyncio.create_task(update_movie_review_count_bg(movie_id, mongo_coll))

    return {"message": "Review modified successfully", "new_sentiment": new_label}


@router.post("/like/{review_id}", status_code=status.HTTP_200_OK)
async def like_movie_review(
    review_id: int,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        existing = await _neo4j(lambda: neo4j_db.run(
            "MATCH (u:User {id: $user_id})-[l:LIKED]->(r:Review {review_id: $review_id}) "
            "RETURN count(l) AS cnt",
            user_id=user["id"],
            review_id=review_id
        ).single())
    except Exception:
        existing = None

    if existing and existing["cnt"] > 0:
        # User already liked, so UNLIKE
        try:
            await _neo4j(lambda: neo4j_db.run(
                "MATCH (u:User {id: $user_id})-[l:LIKED]->(r:Review {review_id: $review_id}) "
                "DELETE l",
                user_id=user["id"],
                review_id=review_id
            ).consume())
        except Exception:
            pass

        mongo_coll.update_one(
            {"review_id": review_id},
            {"$inc": {"likes_count": -1}}
        )
        return {"message": "Review unliked successfully", "action": "unliked"}

    # User has not liked, so LIKE
    try:
        await _neo4j(lambda: neo4j_db.run(
            "MATCH (u:User {id: $user_id}), (r:Review {review_id: $review_id}) "
            "MERGE (u)-[l:LIKED]->(r) ON CREATE SET l.timestamp = timestamp()",
            user_id=user["id"],
            review_id=review_id
        ).consume())
    except Exception:
        pass

    mongo_coll.update_one(
        {"review_id": review_id},
        {"$inc": {"likes_count": 1}}
    )

    return {"message": "Review liked successfully", "action": "liked"}


@router.get("/movie/{movie_id}", status_code=status.HTTP_200_OK)
async def get_movie_reviews(
    movie_id: int,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    filter_type: Optional[str] = "all",
    current_user: Annotated[Optional[dict], Depends(get_current_user_optional)] = None
):
    if filter_type not in ("all", "positive", "negative"):
        raise HTTPException(status_code=400, detail="Invalid filter_type. Must be 'all', 'positive', or 'negative'.")

    query = {"movie_id": movie_id}
    if filter_type == "positive":
        query["sentiment_result"] = 1
    elif filter_type == "negative":
        query["sentiment_result"] = 0

    # Sort by review_id descending so the newest review is first.
    # review_id is monotonically increasing (assigned by the create endpoint)
    # so this gives deterministic, monotonic ordering without relying on
    # MongoDB's natural insertion order.
    docs = list(mongo_coll.find(query).sort("review_id", -1))

    if not docs:
        return {"movie_id": movie_id, "filter_applied": filter_type, "reviews": []}

    user_ids = list({doc["user_id"] for doc in docs if "user_id" in doc})
    db = SessionLocal()
    try:
        user_rows = db.query(Users).filter(Users.id.in_(user_ids)).all() if user_ids else []
    finally:
        db.close()

    user_map = {u.id: {"username": u.username, "user_avatar": u.profile or "Avatar1.svg"} for u in user_rows}

    liked_review_ids = set()
    if current_user:
        review_ids = [doc.get("review_id") for doc in docs if doc.get("review_id")]
        try:
            liked_records = await _neo4j(lambda: list(neo4j_db.run(
                "MATCH (u:User {id: $user_id})-[l:LIKED]->(r:Review) "
                "WHERE r.review_id IN $review_ids "
                "RETURN r.review_id AS review_id",
                user_id=current_user["id"],
                review_ids=review_ids
            )))
            liked_review_ids = {rec["review_id"] for rec in liked_records}
        except Exception:
            pass

    user_ratings = {}
    if user_ids:
        try:
            rating_records = await _neo4j(lambda: list(neo4j_db.run(
                "MATCH (u:User)-[r:RATED]->(m:Movie {id: $movie_id}) "
                "WHERE u.id IN $user_ids "
                "RETURN u.id AS user_id, r.stars AS stars",
                movie_id=movie_id,
                user_ids=user_ids
            )))
            user_ratings = {rec["user_id"]: rec["stars"] for rec in rating_records}
        except Exception:
            pass

    reviews = []
    for doc in docs:
        uid = doc.get("user_id", 0)
        review_id = doc.get("review_id")
        user_info = user_map.get(uid, {"username": "unknown", "user_avatar": "Avatar1.svg"})
        sent_val = doc.get("sentiment_result", 0)
        raw_created = doc.get("created_at")
        created_iso = raw_created.isoformat() if raw_created else None

        reviews.append({
            "review_id": review_id,
            "user_id": uid,
            "username": user_info["username"],
            "user_avatar": user_info["user_avatar"],
            "review_text": doc.get("review_text", ""),
            "sentiment_result": sent_val,
            "user_rating": user_ratings.get(uid),
            "likes_count": doc.get("likes_count", 0),
            "sentiment_label": "Positive" if sent_val == 1 else "Negative",
            "created_at": created_iso,
            "user_has_liked": review_id in liked_review_ids
        })

    return {"movie_id": movie_id, "filter_applied": filter_type, "reviews": reviews}


@router.delete("/{review_id}", status_code=status.HTTP_200_OK)
async def delete_movie_review(
    review_id: int,
    user: user_dependency,
    mongo_coll: mongo_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    try:
        ownership = await _neo4j(lambda: neo4j_db.run(
            "MATCH (u:User {id: $user_id})-[:WROTE]->(rev:Review {review_id: $review_id}) "
            "OPTIONAL MATCH (rev)-[:ABOUT_MOVIE]->(m:Movie) "
            "RETURN rev.review_id AS found, m.id AS movie_id",
            user_id=user["id"],
            review_id=review_id
        ).single())
    except Exception:
        ownership = None

    if not ownership or ownership.get("found") is None:
        raise HTTPException(status_code=404, detail="Review not found or delete permission denied.")

    movie_id = ownership.get("movie_id")

    mongo_coll.delete_one({"review_id": review_id})

    try:
        await _neo4j(lambda: neo4j_db.run(
            "MATCH (rev:Review {review_id: $review_id}) DETACH DELETE rev",
            review_id=review_id
        ).consume())
    except Exception:
        pass

    if movie_id:
        asyncio.create_task(update_movie_review_count_bg(movie_id, mongo_coll))

    return {"message": "Review deleted successfully"}

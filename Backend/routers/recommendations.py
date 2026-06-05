from fastapi import APIRouter, Depends, HTTPException, status
from neo4j import Session as Neo4jSession
from typing import Annotated
from pydantic import BaseModel
import asyncio

from routers.auth import get_current_user
from database.neo4j_database import get_neo4j_session
from models.pgsql_schemas import RecommendRequest


router = APIRouter(
    prefix="/users",
    tags=["recommendations"]
)

neo4j_dependency = Annotated[Neo4jSession, Depends(get_neo4j_session)]
user_dependency = Annotated[dict, Depends(get_current_user)]


async def _neo4j(fn, timeout: float = 3.0):
    loop = asyncio.get_event_loop()
    return await asyncio.wait_for(loop.run_in_executor(None, fn), timeout=timeout)


@router.post("/{user_id}/recommend/{movie_id}", status_code=status.HTTP_200_OK)
async def recommend_movie_to_friend(
    user_id: int,
    movie_id: int,
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    note: str | None = None
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot recommend a movie to yourself.")
    if user_id <= 0 or movie_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid user_id or movie_id.")

    try:
        result = await _neo4j(lambda: neo4j_db.run(
            """
            MATCH (sender:User {id: $sender})
            MATCH (recipient:User {id: $recipient})
            MATCH (m:Movie {id: $movie_id})
            MERGE (sender)-[r:RECOMMENDED {movie_id: $movie_id}]->(recipient)
            SET r.timestamp = datetime(),
                r.note     = $note
            RETURN r.timestamp AS ts
            """,
            sender=current_user["id"],
            recipient=user_id,
            movie_id=movie_id,
            note=note
        ).single())
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    if not result:
        raise HTTPException(status_code=404, detail="Sender, recipient, or movie not found in graph.")

    return {
        "message": "Movie recommended.",
        "sender_id": current_user["id"],
        "recipient_id": user_id,
        "movie_id": movie_id,
        "note": note
    }


@router.get("/me/recommendations", status_code=status.HTTP_200_OK)
async def list_recommendations_received(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (sender:User)-[r:RECOMMENDED]->(me:User {id: $me})
            MATCH (m:Movie {id: r.movie_id})
            RETURN m.id AS movie_id,
                   m.title AS title,
                   m.poster_url AS poster_url,
                   sender.id AS sender_id,
                   sender.username AS sender_username,
                   sender.name AS sender_name,
                   r.note AS note,
                   r.timestamp AS recommended_at
            ORDER BY r.timestamp DESC
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    return {
        "user_id": current_user["id"],
        "recommendations_received": [
            {
                "movie": {
                    "id": r["movie_id"],
                    "title": r["title"],
                    "poster_url": r["poster_url"]
                },
                "sender": {
                    "id": r["sender_id"],
                    "username": r["sender_username"],
                    "name": r["sender_name"]
                },
                "note": r["note"],
                "recommended_at": str(r["recommended_at"]) if r["recommended_at"] else None
            }
            for r in records
        ]
    }


@router.get("/me/recommendations/sent", status_code=status.HTTP_200_OK)
async def list_recommendations_sent(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (me:User {id: $me})-[r:RECOMMENDED]->(recipient:User)
            MATCH (m:Movie {id: r.movie_id})
            RETURN m.id AS movie_id,
                   m.title AS title,
                   m.poster_url AS poster_url,
                   recipient.id AS recipient_id,
                   recipient.username AS recipient_username,
                   recipient.name AS recipient_name,
                   r.note AS note,
                   r.timestamp AS recommended_at
            ORDER BY r.timestamp DESC
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    return {
        "user_id": current_user["id"],
        "recommendations_sent": [
            {
                "movie": {
                    "id": r["movie_id"],
                    "title": r["title"],
                    "poster_url": r["poster_url"]
                },
                "recipient": {
                    "id": r["recipient_id"],
                    "username": r["recipient_username"],
                    "name": r["recipient_name"]
                },
                "note": r["note"],
                "recommended_at": str(r["recommended_at"]) if r["recommended_at"] else None
            }
            for r in records
        ]
    }

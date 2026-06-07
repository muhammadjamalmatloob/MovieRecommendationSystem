from fastapi import APIRouter, Depends, HTTPException, status, Query
from neo4j import Session as Neo4jSession
from typing import Annotated, List, Dict, Any
from sqlalchemy.orm import Session
import asyncio
from datetime import datetime
import re

from models.pgsql_models import Users
from routers.auth import get_current_user
from database.neo4j_database import get_neo4j_session
from services.recommendation import hydrate_users, get_friend_recommendations
from database.pgsql_database import SessionLocal


router = APIRouter(
    prefix="/users",
    tags=["friends"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
neo4j_dependency = Annotated[Neo4jSession, Depends(get_neo4j_session)]
user_dependency = Annotated[dict, Depends(get_current_user)]


async def _neo4j(fn, timeout: float = 3.0):
    loop = asyncio.get_event_loop()
    return await asyncio.wait_for(loop.run_in_executor(None, fn), timeout=timeout)


@router.post("/{user_id}/friend-request", status_code=status.HTTP_200_OK)
async def send_friend_request(
    user_id: int,
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot send a friend request to yourself.")
    if user_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid target user_id.")

    try:
        result = await _neo4j(lambda: neo4j_db.run(
            """
            MATCH (me:User {id: $requester})
            MATCH (target:User {id: $target})
            WHERE NOT (me)-[:FRIENDS_WITH]->(target)
              AND NOT (me)-[:FRIEND_REQUESTED]->(target)
            OPTIONAL MATCH (target)-[incoming:FRIEND_REQUESTED]->(me)
            MERGE (me)-[r:FRIEND_REQUESTED]->(target)
            ON CREATE SET r.timestamp = datetime()
            RETURN r.timestamp AS created, incoming IS NOT NULL AS they_already_requested
            """,
            requester=current_user["id"],
            target=user_id
        ).single())
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    if not result:
        raise HTTPException(status_code=404, detail="Target user not found or already friends/requested.")

    return {
        "message": "Friend request sent.",
        "requester_id": current_user["id"],
        "target_id": user_id,
        "they_already_requested": bool(result.get("they_already_requested"))
    }


@router.post("/{user_id}/friend-accept", status_code=status.HTTP_200_OK)
async def accept_friend_request(
    user_id: int,
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        result = await _neo4j(lambda: neo4j_db.run(
            """
            MATCH (requester:User {id: $requester})-[r:FRIEND_REQUESTED]->(me:User {id: $current})
            DELETE r
            MERGE (me)-[:FRIENDS_WITH]->(requester)
            MERGE (requester)-[:FRIENDS_WITH]->(me)
            RETURN requester.id AS requester_id
            """,
            requester=user_id,
            current=current_user["id"]
        ).single())
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    if not result:
        raise HTTPException(status_code=404, detail="No pending friend request from that user.")

    return {
        "message": "Friend request accepted.",
        "friend_id": user_id
    }


@router.post("/{user_id}/friend-reject", status_code=status.HTTP_200_OK)
async def reject_friend_request(
    user_id: int,
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        result = await _neo4j(lambda: neo4j_db.run(
            """
            MATCH (requester:User {id: $requester})-[r:FRIEND_REQUESTED]->(me:User {id: $current})
            DELETE r
            RETURN requester.id AS requester_id
            """,
            requester=user_id,
            current=current_user["id"]
        ).single())
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    if not result:
        raise HTTPException(status_code=404, detail="No pending friend request from that user.")

    return {
        "message": "Friend request rejected.",
        "requester_id": user_id
    }


def _get_postgres_user_meta(db: Session, user_ids: List[int]) -> Dict[int, Dict[str, Any]]:
    if not user_ids:
        return {}
    rows = db.query(Users.id, Users.first_name, Users.second_name, Users.profile).filter(Users.id.in_(user_ids)).all()
    
    # Map out metadata by ID for O(1) correlation
    return {
        row.id: {
            "name": f"{row.first_name or ''} {row.second_name or ''}".strip(),
            "profile": row.profile
        }
        for row in rows
    }


@router.get("/me/friends", status_code=status.HTTP_200_OK)
async def list_my_friends(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency 
):
    try:
        # Cypher matches friends and counts their mutual connections dynamically
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (me:User {id: $me})-[:FRIENDS_WITH]-(friend:User)
            OPTIONAL MATCH (friend)-[:FRIENDS_WITH]-(mutual:User)-[:FRIENDS_WITH]-(me)
            WITH friend, COUNT(DISTINCT mutual) AS mutual_count
            RETURN friend.id      AS id,
                   friend.username AS username,
                   mutual_count
            ORDER BY friend.username
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    # Gather target friend IDs for a single collective query to PostgreSQL
    target_friend_ids = [r["id"] for r in records]
    user_meta_map = _get_postgres_user_meta(db, target_friend_ids)

    friends_list = []
    for r in records:
        friend_id = r["id"]
        friend_meta = user_meta_map.get(friend_id, {"name": None, "profile": None})
        
        friends_list.append({
            "id": friend_id,
            "username": r["username"],
            "name": friend_meta["name"],
            "profile": friend_meta["profile"],
            "mutual_friends_count": int(r["mutual_count"] or 0)
        })

    return {
        "user_id": current_user["id"],
        "friends": friends_list
    }


@router.get("/me/friend-requests/incoming", status_code=status.HTTP_200_OK)
async def list_incoming_friend_requests(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    try:
        # Matches incoming requests and computes mutual friends counts
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (requester:User)-[r:FRIEND_REQUESTED]->(me:User {id: $me})
            OPTIONAL MATCH (requester)-[:FRIENDS_WITH]-(mutual:User)-[:FRIENDS_WITH]-(me)
            WITH requester, r, COUNT(DISTINCT mutual) AS mutual_count
            RETURN requester.id       AS requester_id,
                   requester.username AS username,
                   r.timestamp        AS timestamp,
                   mutual_count
            ORDER BY r.timestamp DESC
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    requester_ids = [r["requester_id"] for r in records]
    user_meta_map = _get_postgres_user_meta(db, requester_ids)

    incoming_requests = []
    for r in records:
        req_id = r["requester_id"]
        req_meta = user_meta_map.get(req_id, {"name": None, "profile": None})

        incoming_requests.append({
            "requester_id": req_id,
            "username": r["username"],
            "name": req_meta["name"],
            "profile": req_meta["profile"],
            "timestamp": str(r["timestamp"]) if r["timestamp"] else None,
            "mutual_friends_count": int(r["mutual_count"] or 0)
        })

    return {
        "user_id": current_user["id"],
        "incoming_requests": incoming_requests
    }


@router.get("/me/friend-requests/outgoing", status_code=status.HTTP_200_OK)
async def list_outgoing_friend_requests(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    db: db_dependency
):
    try:
        # Matches outgoing pending targets along with tracking mutual counts
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (me:User {id: $me})-[r:FRIEND_REQUESTED]->(target:User)
            OPTIONAL MATCH (me)-[:FRIENDS_WITH]-(mutual:User)-[:FRIENDS_WITH]-(target)
            WITH target, r, COUNT(DISTINCT mutual) AS mutual_count
            RETURN target.id       AS target_id,
                   target.username AS username,
                   r.timestamp     AS timestamp,
                   mutual_count
            ORDER BY r.timestamp DESC
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    target_ids = [r["target_id"] for r in records]
    user_meta_map = _get_postgres_user_meta(db, target_ids)

    outgoing_requests = []
    for r in records:
        tgt_id = r["target_id"]
        tgt_meta = user_meta_map.get(tgt_id, {"name": None, "profile": None})

        outgoing_requests.append({
            "target_id": tgt_id,
            "username": r["username"],
            "name": tgt_meta["name"],
            "profile": tgt_meta["profile"],
            "timestamp": str(r["timestamp"]) if r["timestamp"] else None,
            "mutual_friends_count": int(r["mutual_count"] or 0)
        })

    return {
        "user_id": current_user["id"],
        "outgoing_requests": outgoing_requests
    }


@router.delete("/me/friends/{friend_user_id}", status_code=status.HTTP_200_OK)
async def unfriend(
    friend_user_id: int,
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    if friend_user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot unfriend yourself.")

    try:
        result = await _neo4j(lambda: neo4j_db.run(
            """
            MATCH (me:User {id: $me})-[r1:FRIENDS_WITH]->(target:User {id: $friend})
            MATCH (target)-[r2:FRIENDS_WITH]->(me)
            DELETE r1, r2
            RETURN target.id AS friend_id
            """,
            me=current_user["id"],
            friend=friend_user_id
        ).single())
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    if not result:
        raise HTTPException(status_code=404, detail="Not currently friends with that user.")

    return {
        "message": "Unfriended successfully.",
        "friend_id": friend_user_id
    }

@router.get("/suggestions", response_model=List[dict], status_code=status.HTTP_200_OK)
async def get_people_you_may_know(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency,
    limit: int = 20
):
    
    raw_suggestions = await get_friend_recommendations(
        user_id=current_user["id"], 
        neo4j_db=neo4j_db, 
        limit=limit
    )
    return await hydrate_users(raw_suggestions)


async def _neo4j(fn, timeout: float = 3.0):
    loop = asyncio.get_event_loop()
    return await asyncio.wait_for(loop.run_in_executor(None, fn), timeout=timeout)

@router.get("/search", response_model=List[dict], status_code=status.HTTP_200_OK)
async def search_users(
    query: str = Query(..., min_length=1, description="Search term for username or name"),
    current_user: user_dependency = None,
    neo4j_db: neo4j_dependency = None
):
    """
    Search for users based on partial, case-insensitive matches against 
    usernames or display names within Neo4j, returning fully hydrated profile data
    including mutual friends count relative to the current user.
    """
    cleaned_query = query.strip()
    if not cleaned_query:
        return []

    # Safe Neo4j case-insensitive regex pattern matching format
    regex_pattern = f"(?i).*{re.escape(cleaned_query)}.*"

    current_user_id = current_user["id"] if current_user else -1

    # Search users AND compute mutual friends with the current user in one query
    cypher_query = """
    MATCH (u:User)
    WHERE u.username =~ $regex 
       OR u.name =~ $regex
    WITH DISTINCT u
    LIMIT 30
    OPTIONAL MATCH (me:User {id: $me})-[:FRIENDS_WITH]-(mutual:User)-[:FRIENDS_WITH]-(u)
    WHERE me <> u
    WITH u, COLLECT(DISTINCT {id: mutual.id, username: mutual.username}) AS mutual_friends
    RETURN u.id AS user_id, mutual_friends
    """

    try:
        records = await _neo4j(lambda: list(neo4j_db.run(cypher_query, regex=regex_pattern, me=current_user_id)))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j user search unavailable: {e}")

    # Include mutual_friends so hydrate_users passes them through to the response
    raw_user_results = [
        {
            "user_id": r["user_id"],
            "mutual_friends": r.get("mutual_friends", []),
            "score": 0.0
        }
        for r in records if r["user_id"] is not None
    ]

    if not raw_user_results:
        return []

    hydrated_users = await hydrate_users(raw_user_results)
    return hydrated_users
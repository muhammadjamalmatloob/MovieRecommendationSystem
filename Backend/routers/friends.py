from fastapi import APIRouter, Depends, HTTPException, status
from neo4j import Session as Neo4jSession
from typing import Annotated, List
import asyncio
from datetime import datetime

from routers.auth import get_current_user
from database.neo4j_database import get_neo4j_session
from services.recommendation import hydrate_users, get_friend_recommendations


router = APIRouter(
    prefix="/users",
    tags=["friends"]
)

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


@router.get("/me/friends", status_code=status.HTTP_200_OK)
async def list_my_friends(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (me:User {id: $me})-[:FRIENDS_WITH]->(friend:User)
            OPTIONAL MATCH (friend)-[:FRIENDS_WITH]->(mutual:User)<-[:FRIENDS_WITH]-(me)
            WHERE mutual <> friend
            WITH friend, count(DISTINCT mutual) AS mutual_count
            RETURN friend.id    AS id,
                   friend.username AS username,
                   friend.name   AS name,
                   mutual_count
            ORDER BY friend.username
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    return {
        "user_id": current_user["id"],
        "friends": [
            {
                "id": r["id"],
                "username": r["username"],
                "name": r["name"],
                "mutual_friends_count": int(r["mutual_count"] or 0)
            }
            for r in records
        ]
    }


@router.get("/me/friend-requests/incoming", status_code=status.HTTP_200_OK)
async def list_incoming_friend_requests(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (requester:User)-[r:FRIEND_REQUESTED]->(me:User {id: $me})
            RETURN requester.id AS requester_id,
                   requester.username AS username,
                   requester.name AS name,
                   r.timestamp AS timestamp
            ORDER BY r.timestamp DESC
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    return {
        "user_id": current_user["id"],
        "incoming_requests": [
            {
                "requester_id": r["requester_id"],
                "username": r["username"],
                "name": r["name"],
                "timestamp": str(r["timestamp"]) if r["timestamp"] else None
            }
            for r in records
        ]
    }


@router.get("/me/friend-requests/outgoing", status_code=status.HTTP_200_OK)
async def list_outgoing_friend_requests(
    current_user: user_dependency,
    neo4j_db: neo4j_dependency
):
    try:
        records = await _neo4j(lambda: list(neo4j_db.run(
            """
            MATCH (me:User {id: $me})-[r:FRIEND_REQUESTED]->(target:User)
            RETURN target.id AS target_id,
                   target.username AS username,
                   target.name AS name,
                   r.timestamp AS timestamp
            ORDER BY r.timestamp DESC
            """,
            me=current_user["id"]
        )))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {e}")

    return {
        "user_id": current_user["id"],
        "outgoing_requests": [
            {
                "target_id": r["target_id"],
                "username": r["username"],
                "name": r["name"],
                "timestamp": str(r["timestamp"]) if r["timestamp"] else None
            }
            for r in records
        ]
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

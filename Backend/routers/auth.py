from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from typing import Annotated
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession
from starlette import status
from datetime import timedelta
from pathlib import Path
import asyncio
import uuid
import random
import re

from models.schemas import CreateUserRequest, Token, UserResponse, UserUpdateRequest, PasswordUpdateRequest
from database.pgsql_database import SessionLocal
from database.neo4j_database import get_neo4j_session
from models.pgsql_models import Users
from services.auth_service import hash_password, verify_password, create_access_token, decode_access_token

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)

users_router = APIRouter(
    prefix="/users",
    tags=["users"]
)

oauth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/token")
oauth2_bearer_optional = OAuth2PasswordBearer(tokenUrl="auth/token", auto_error=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
neo4j_dependency = Annotated[Neo4jSession, Depends(get_neo4j_session)]

async def get_current_user(token: Annotated[str, Depends(oauth2_bearer)]):
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not authorize user.")
    return payload

async def get_current_user_optional(token: Annotated[str | None, Depends(oauth2_bearer_optional)]):
    if not token:
        return None
    return decode_access_token(token)

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_user(db: db_dependency, create_user_request: CreateUserRequest):
    if not create_user_request.username or not create_user_request.password or not create_user_request.confirm_password or not create_user_request.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incomplete input."
        )
    if create_user_request.password != create_user_request.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password and confirmation must match."
        )
    if "@" not in create_user_request.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email address."
        )
    existing_user = db.query(Users).filter(
        (Users.username == create_user_request.username) | 
        (Users.email == create_user_request.email)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or Email already registered."
        )

    avatar_link = create_user_request.profile.strip() if create_user_request.profile else f"Avatar{random.randint(1, 56)}.svg"

    new_user = Users(
        first_name=create_user_request.first_name.strip(),
        second_name=create_user_request.second_name.strip(),
        username=create_user_request.username.strip(),
        password_hash=hash_password(create_user_request.password),
        email=create_user_request.email,
        profile=avatar_link  
    )

    db.add(new_user)
    db.commit()
    return new_user

@router.post("/token", response_model=Token)
async def login_for_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: db_dependency):
    user = db.query(Users).filter(Users.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not verify user.")
    
    token = create_access_token(user.username, user.id, timedelta(minutes=20))
    return {
        "access_token": token,
        "token_type": "bearer",
        "profile": user.profile
    }

@users_router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: db_dependency,
    neo4j_db: neo4j_dependency
):
    user = db.query(Users).filter(Users.id == current_user["id"]).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    def _get_friend_count():
        result = neo4j_db.run(
            "MATCH (u:User {id: $user_id})-[:FRIENDS_WITH]->(f:User) RETURN count(f) AS cnt",
            user_id=current_user["id"]
        ).single()
        return result["cnt"] if result else 0

    try:
        loop = asyncio.get_event_loop()
        cnt = await asyncio.wait_for(
            loop.run_in_executor(None, _get_friend_count),
            timeout=3.0
        )
        if cnt:
            user.friends = cnt
            db.commit()
            db.refresh(user)
    except Exception:
        pass

    return user

@users_router.patch("/me", response_model=UserResponse)
async def update_user_profile(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: db_dependency,
    update_request: UserUpdateRequest
):
    """
    Updates user profile information in PostgreSQL.
    Validates name lengths, email schemas, and verifies avatar strings against a strict whitelist.
    """
    user = db.query(Users).filter(Users.id == current_user["id"]).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User record not found in PostgreSQL.")

    # Validate and patch fields if provided
    if update_request.first_name is not None:
        first_name_stripped = update_request.first_name.strip()
        if not first_name_stripped or len(first_name_stripped) > 50:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="First name cannot be empty or exceed 50 characters.")
        user.first_name = first_name_stripped

    if update_request.second_name is not None:
        second_name_stripped = update_request.second_name.strip()
        if not second_name_stripped or len(second_name_stripped) > 50:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Second name cannot be empty or exceed 50 characters.")
        user.second_name = second_name_stripped

    if update_request.username is not None:
        username_stripped = update_request.username.strip()
        if not username_stripped or len(username_stripped) > 30:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Username cannot be empty or exceed 30 characters."
            )
        if username_stripped != user.username:
            username_exists = db.query(Users).filter(Users.username == username_stripped).first()        
            if username_exists:
                raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST, 
                        detail="Username is already taken by another user."
                    )
            user.username = username_stripped
            
    if update_request.email is not None:
        email_stripped = update_request.email.strip()
        email_regex = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
        if not re.match(email_regex, email_stripped):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email format provided.")
        user.email = email_stripped

    if update_request.profile is not None:
        profile_stripped = update_request.profile.strip()
        # Whitelist verification pattern for Avatar1.svg through Avatar56.svg
        avatar_regex = r"^Avatar([1-9]|[1-4][0-9]|5[0-6])\.svg$"
        if not re.match(avatar_regex, profile_stripped):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid avatar selection. Must be one of Avatar1.svg through Avatar56.svg."
            )
        user.profile = profile_stripped

    db.commit()
    db.refresh(user)
    return user

@users_router.patch("/me/password", status_code=status.HTTP_200_OK)
async def update_user_password(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: db_dependency,
    password_request: PasswordUpdateRequest
):
    """
    Securely checks existing password using bcrypt and assigns a fresh, hashed credential to PostgreSQL.
    """
    user = db.query(Users).filter(Users.id == current_user["id"]).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User record not found.")

    if not password_request.current_password or not password_request.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password and new password are required fields.")

    # 1. Verify credentials against current database bcrypt hash
    if not verify_password(password_request.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect.")

    # 2. Check length boundaries for fresh password input
    if len(password_request.new_password) < 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must be at least 8 characters long.")

    # 3. Securely update using system's default hashing rules
    user.password_hash = hash_password(password_request.new_password)
    db.commit()

    return {"message": "Password updated successfully"}
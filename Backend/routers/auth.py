from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from typing import Annotated
from sqlalchemy.orm import Session
from neo4j import Session as Neo4jSession
from starlette import status
from datetime import timedelta
from pathlib import Path
import uuid
import random

from models.schemas import CreateUserRequest, Token, UserResponse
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

    avatar_link = create_user_request.profile.strip() if create_user_request.profile else f"/avatars/Avatar{random.randint(1, 56)}.svg"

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

    # Neo4j friend count — non-fatal: degrade to 0 if graph DB is unavailable
    try:
        friend_count = neo4j_db.run(
            "MATCH (u:User {id: $user_id})-[:FRIENDS_WITH]->(f:User) RETURN count(f) AS cnt",
            user_id=current_user["id"]
        ).single()
        if friend_count:
            user.friends = friend_count["cnt"]
            db.commit()
            db.refresh(user)
    except Exception:
        # Neo4j offline or node missing — return user with friends=0
        pass

    return user


UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "Frontend" / "public" / "avatars"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@users_router.post("/me/avatar", status_code=200)
async def upload_avatar(
    current_user: Annotated[dict, Depends(get_current_user)],
    db: db_dependency,
    file: UploadFile = File(...),
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(400, "Only image files are allowed.")
    contents = await file.read()
    if len(contents) > 1_000_000:
        raise HTTPException(400, "File too large. Max 1MB.")

    ext = Path(file.filename).suffix or ".png"
    filename = f"user_{current_user['id']}_{uuid.uuid4().hex}{ext}"
    filepath = UPLOAD_DIR / filename
    filepath.write_bytes(contents)

    avatar_url = f"/avatars/{filename}"
    db.query(Users).filter(Users.id == current_user['id']).update({"profile": avatar_url})
    db.commit()
    return {"avatar_url": avatar_url}

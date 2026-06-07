from pydantic import BaseModel

from datetime import datetime
from typing import Optional

class CreateUserRequest(BaseModel):
    first_name: str
    second_name: str
    username: str
    email: str
    password: str
    confirm_password: str
    profile: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str
    profile: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    first_name: str
    second_name: str
    username: str
    email: str
    friends: int = 0
    profile: Optional[str] = None
    created_at: Optional[datetime] = None


class UserUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    second_name: Optional[str] = None
    username: Optional[str] = None
    email: Optional[str] = None
    profile: Optional[str] = None


class PasswordUpdateRequest(BaseModel):
    current_password: str
    new_password: str


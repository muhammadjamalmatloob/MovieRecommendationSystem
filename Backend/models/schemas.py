from pydantic import BaseModel, EmailStr

from datetime import datetime
from typing import Optional

class CreateUserRequest(BaseModel):
    first_name: str
    second_name: str
    username: str
    email: EmailStr
    password: str
    confirm_password: str
    profile: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str


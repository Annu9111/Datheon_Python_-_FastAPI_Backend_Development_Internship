from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Role(str, Enum):
    user = "user"
    admin = "admin"


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$", examples=["annu"])
    password: str = Field(..., min_length=8, max_length=72, examples=["Annu@12345"])
    full_name: Optional[str] = Field(None, max_length=100, examples=["Annu Soni"])


class UserPublic(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    role: Role


class RoleUpdate(BaseModel):
    role: Role


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
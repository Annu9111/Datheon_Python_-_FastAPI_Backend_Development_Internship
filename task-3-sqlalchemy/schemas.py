from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class Role(str, Enum):
    user = "user"
    admin = "admin"


# ---------- Users ----------
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$", examples=["annu"])
    password: str = Field(..., min_length=8, max_length=72, examples=["Annu@12345"])
    full_name: Optional[str] = Field(None, max_length=100, examples=["Annu Soni"])


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: Optional[str] = None
    role: Role


class UserWithStats(UserPublic):
    notes_count: int


class RoleUpdate(BaseModel):
    role: Role


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Notes ----------
class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, examples=["Learn SQLAlchemy"])
    content: str = Field("", max_length=10000, examples=["Models, sessions and joins"])


class NoteUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = Field(None, max_length=10000)


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    owner_id: int
    created_at: datetime
    updated_at: datetime


class NoteWithOwner(NoteOut):
    owner: UserPublic
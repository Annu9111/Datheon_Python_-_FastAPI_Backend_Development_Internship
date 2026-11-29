import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

import auth
from database import Base, SessionLocal, engine, get_db
from models import Note, User
from schemas import (
    NoteCreate,
    NoteUpdate,
    NoteWithOwner,
    Role,
    RoleUpdate,
    Token,
    UserCreate,
    UserPublic,
    UserWithStats,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup (only if they don't exist yet)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Seed a default admin once
    async with SessionLocal() as db:
        if await auth.get_user_by_username(db, "admin") is None:
            db.add(
                User(
                    username="admin",
                    full_name="Default Admin",
                    hashed_password=auth.hash_password(os.getenv("ADMIN_PASSWORD", "Admin@12345")),
                    role=Role.admin.value,
                )
            )
            await db.commit()
    yield
    await engine.dispose()


app = FastAPI(
    title="Notes API with SQLAlchemy",
    description="Persistent REST API: JWT auth, RBAC and a Users to Notes relationship using async SQLAlchemy and SQLite.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/", tags=["Health"])
async def root():
    return {"message": "Notes API is running"}


# ---------- Auth ----------
@app.post("/auth/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED, tags=["Auth"])
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db)):
    if await auth.get_user_by_username(db, payload.username):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")
    user = User(
        username=payload.username.lower(),
        full_name=payload.full_name,
        hashed_password=auth.hash_password(payload.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")
    return user


@app.post("/auth/login", response_model=Token, tags=["Auth"])
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    user = await auth.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=auth.create_access_token(user.username, user.role))


@app.get("/users/me", response_model=UserPublic, tags=["Users"])
async def read_me(current_user: User = Depends(auth.get_current_user)):
    return current_user


# ---------- Notes helpers ----------
async def _load_note(db: AsyncSession, note_id: int) -> Optional[Note]:
    """Fetch a note together with its owner in ONE query (JOIN)."""
    stmt = (
        select(Note)
        .options(joinedload(Note.owner))
        .where(Note.id == note_id)
        .execution_options(populate_existing=True)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def _get_note_for_user(db: AsyncSession, note_id: int, user: User) -> Note:
    note = await _load_note(db, note_id)
    if note is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Note {note_id} not found")
    if note.owner_id != user.id and user.role != Role.admin.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only access your own notes")
    return note


# ---------- Notes ----------
@app.post("/notes", response_model=NoteWithOwner, status_code=status.HTTP_201_CREATED, tags=["Notes"])
async def create_note(
    payload: NoteCreate,
    current_user: User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db),
):
    note = Note(title=payload.title, content=payload.content, owner_id=current_user.id)
    db.add(note)
    await db.commit()
    return await _load_note(db, note.id)


@app.get("/notes", response_model=list[NoteWithOwner], tags=["Notes"])
async def list_notes(
    search: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Note).options(joinedload(Note.owner)).order_by(Note.id)
    if current_user.role != Role.admin.value:  # normal users only see their own notes
        stmt = stmt.where(Note.owner_id == current_user.id)
    if search:
        stmt = stmt.where(Note.title.ilike(f"%{search}%"))
    result = await db.execute(stmt.offset(skip).limit(limit))
    return result.scalars().all()


@app.get("/notes/{note_id}", response_model=NoteWithOwner, tags=["Notes"])
async def get_note(
    note_id: int,
    current_user: User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await _get_note_for_user(db, note_id, current_user)


@app.patch("/notes/{note_id}", response_model=NoteWithOwner, tags=["Notes"])
async def update_note(
    note_id: int,
    payload: NoteUpdate,
    current_user: User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db),
):
    note = await _get_note_for_user(db, note_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, field, value)
    await db.commit()
    return await _load_note(db, note_id)


@app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Notes"])
async def delete_note(
    note_id: int,
    current_user: User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db),
):
    note = await _get_note_for_user(db, note_id, current_user)
    await db.delete(note)
    await db.commit()


# ---------- Admin only ----------
@app.get("/admin/users", response_model=list[UserWithStats], tags=["Admin"])
async def list_users(
    _: User = Depends(auth.require_roles(Role.admin)),
    db: AsyncSession = Depends(get_db),
):
    # LEFT JOIN users -> notes, grouped to count notes per user
    stmt = (
        select(User, func.count(Note.id).label("notes_count"))
        .outerjoin(Note, Note.owner_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
    )
    rows = (await db.execute(stmt)).all()
    return [
        UserWithStats(**UserPublic.model_validate(user).model_dump(), notes_count=count)
        for user, count in rows
    ]


@app.patch("/admin/users/{user_id}/role", response_model=UserPublic, tags=["Admin"])
async def change_role(
    user_id: int,
    payload: RoleUpdate,
    _: User = Depends(auth.require_roles(Role.admin)),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"User {user_id} not found")
    user.role = payload.role.value
    await db.commit()
    return user
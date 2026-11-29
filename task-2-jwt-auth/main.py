import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

import auth
from schemas import Role, RoleUpdate, Token, UserCreate, UserPublic


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Seed a default admin so the RBAC routes can be tested
    if auth.get_user("admin") is None:
        auth.create_user("admin", os.getenv("ADMIN_PASSWORD", "Admin@12345"), "Default Admin", Role.admin)
    yield


app = FastAPI(
    title="Auth & RBAC API",
    description="User registration, login with JWT, password hashing (bcrypt) and role-based access control.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/", tags=["Health"])
async def root():
    return {"message": "Auth & RBAC API is running"}


# ---------- Auth ----------
@app.post("/auth/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED, tags=["Auth"])
async def register(payload: UserCreate):
    if auth.get_user(payload.username):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already taken")
    return auth.create_user(payload.username, payload.password, payload.full_name)


@app.post("/auth/login", response_model=Token, tags=["Auth"])
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = auth.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = auth.create_access_token(subject=user["username"], role=user["role"].value)
    return Token(access_token=token)


# ---------- Protected (any logged-in user) ----------
@app.get("/users/me", response_model=UserPublic, tags=["Users"])
async def read_me(current_user: dict = Depends(auth.get_current_user)):
    return current_user


@app.get("/protected", tags=["Users"])
async def protected(current_user: dict = Depends(auth.get_current_user)):
    return {"message": f"Hello {current_user['username']}, this is protected data", "role": current_user["role"]}


# ---------- Admin only (RBAC) ----------
@app.get("/admin/users", response_model=list[UserPublic], tags=["Admin"])
async def list_users(_: dict = Depends(auth.require_roles(Role.admin))):
    return list(auth.users_db.values())


@app.patch("/admin/users/{user_id}/role", response_model=UserPublic, tags=["Admin"])
async def change_role(user_id: int, payload: RoleUpdate, _: dict = Depends(auth.require_roles(Role.admin))):
    for user in auth.users_db.values():
        if user["id"] == user_id:
            user["role"] = payload.role
            return user
    raise HTTPException(status.HTTP_404_NOT_FOUND, f"User {user_id} not found")
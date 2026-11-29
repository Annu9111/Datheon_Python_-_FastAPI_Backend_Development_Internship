# Task 2: User Authentication & RBAC with JWT

FastAPI service with user registration, login, JWT access tokens, bcrypt password hashing and role-based access control.

## Features
- Register / login with `OAuth2PasswordBearer` and signed JWT (HS256, 30 min expiry)
- Passwords hashed with bcrypt (passlib), never stored in plain text
- Protected routes via `Depends(get_current_user)`
- RBAC with `require_roles(...)`: `user` and `admin` roles
- Admin-only endpoints: list users, change a user's role
- 401 for missing/invalid token, 403 for insufficient role, 409 for duplicate user, 422 for invalid input

## Tech Stack
FastAPI, Uvicorn, Pydantic, python-jose, passlib[bcrypt]

## Setup
```bash
cd task-2-jwt-auth
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY=$(openssl rand -hex 32)   # optional, a dev default is used otherwise
uvicorn main:app --reload
```
Open http://127.0.0.1:8000/docs and use the **Authorize** button.

A demo admin is created at startup: `admin` / `Admin@12345` (override with the `ADMIN_PASSWORD` env var).

## Endpoints
| Method | Path | Access | Status codes |
|---|---|---|---|
| POST | `/auth/register` | public | 201, 409, 422 |
| POST | `/auth/login` | public | 200, 401 |
| GET | `/users/me` | logged-in user | 200, 401 |
| GET | `/protected` | logged-in user | 200, 401 |
| GET | `/admin/users` | admin | 200, 401, 403 |
| PATCH | `/admin/users/{id}/role` | admin | 200, 401, 403, 404 |

## Note
Users are stored in memory and reset on restart. Database persistence comes in Task 3.
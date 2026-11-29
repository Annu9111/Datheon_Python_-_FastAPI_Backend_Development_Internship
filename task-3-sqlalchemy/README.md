# Task 3: Database Persistence with SQLAlchemy & SQLite

Persistent FastAPI service using async SQLAlchemy 2.0. Builds on Task 2 (JWT auth, RBAC) and adds a Users → Notes relational model.

## Features
- Async SQLAlchemy ORM with SQLite (`aiosqlite`); switch to PostgreSQL by setting `DATABASE_URL`
- Declarative models (`models.py`), session factory (`database.py`), Pydantic DTOs (`schemas.py`)
- Dependency-injected DB session per request (`Depends(get_db)`)
- One-to-many relationship: a User has many Notes (foreign key, indexed)
- Relational joins: notes are returned with their owner (`joinedload`); admin user list includes a notes count (`LEFT JOIN` + `GROUP BY`)
- Data survives server restarts
- Ownership rules: users see and edit only their own notes, admins see all

## Tech Stack
FastAPI, Uvicorn, SQLAlchemy 2.0 (asyncio), aiosqlite, Pydantic, python-jose, passlib[bcrypt]

## Setup
```bash
cd task-3-sqlalchemy
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Open http://127.0.0.1:8000/docs. The SQLite file `app.db` is created on first start.
A demo admin is seeded: `admin` / `Admin@12345` (override with `ADMIN_PASSWORD`).

## Endpoints
| Method | Path | Access | Status codes |
|---|---|---|---|
| POST | `/auth/register` | public | 201, 409, 422 |
| POST | `/auth/login` | public | 200, 401 |
| GET | `/users/me` | user | 200, 401 |
| POST | `/notes` | user | 201, 401, 422 |
| GET | `/notes` | user (own) / admin (all) | 200, 401 |
| GET | `/notes/{id}` | owner / admin | 200, 403, 404 |
| PATCH | `/notes/{id}` | owner / admin | 200, 403, 404 |
| DELETE | `/notes/{id}` | owner / admin | 204, 403, 404 |
| GET | `/admin/users` | admin | 200, 403 |
| PATCH | `/admin/users/{id}/role` | admin | 200, 403, 404 |
# Task 1: BookStore REST API with Pydantic Validation

Async CRUD REST API built with **FastAPI** and **Pydantic**, with automatic Swagger/OpenAPI docs.

## Features
- Full CRUD (GET, POST, PUT, PATCH, DELETE)
- Pydantic validation (title, author, price > 0, year range)
- Query filtering (author, genre, in_stock, price range) and pagination
- Proper HTTP status codes: 201, 204, 404, 409, 422
- Swagger UI at `/docs`

## Tech Stack
Python 3, FastAPI, Uvicorn, Pydantic

## Setup
```bash
git clone https://github.com/Annu9111/Datheon_Python_-_FastAPI_Backend_Development_Internship.git
cd Datheon_Python_-_FastAPI_Backend_Development_Internship/task-1-bookstore-api
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Open http://127.0.0.1:8000/docs

## Endpoints
| Method | Path | Description | Status codes |
|---|---|---|---|
| GET | `/` | Health check | 200 |
| POST | `/books` | Create a book | 201, 409, 422 |
| GET | `/books` | List books (filters + pagination) | 200, 422 |
| GET | `/books/{id}` | Get one book | 200, 404 |
| PUT | `/books/{id}` | Replace a book | 200, 404, 422 |
| PATCH | `/books/{id}` | Partially update a book | 200, 404, 422 |
| DELETE | `/books/{id}` | Delete a book | 204, 404 |

## Note
Data is stored in memory and resets on restart. Database persistence is added in Task 3.
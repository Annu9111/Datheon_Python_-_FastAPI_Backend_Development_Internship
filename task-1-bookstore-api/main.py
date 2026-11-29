from typing import Optional
from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="BookStore API",
    description="Async CRUD REST API for managing books, built with FastAPI and Pydantic.",
    version="1.0.0",
)

# ---------- Schemas ----------
class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, examples=["Clean Code"])
    author: str = Field(..., min_length=1, max_length=100, examples=["Robert C. Martin"])
    price: float = Field(..., gt=0, examples=[499.0])
    year: int = Field(..., ge=1000, le=2100, examples=[2008])
    genre: Optional[str] = Field(None, max_length=50, examples=["Programming"])
    in_stock: bool = True


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):  # all optional, used for PATCH
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    author: Optional[str] = Field(None, min_length=1, max_length=100)
    price: Optional[float] = Field(None, gt=0)
    year: Optional[int] = Field(None, ge=1000, le=2100)
    genre: Optional[str] = Field(None, max_length=50)
    in_stock: Optional[bool] = None


class Book(BookBase):
    id: int


# ---------- In-memory store ----------
books: dict[int, Book] = {}
next_id = 1


# ---------- Endpoints ----------
@app.get("/", tags=["Health"])
async def root():
    return {"message": "BookStore API is running"}


@app.post("/books", response_model=Book, status_code=status.HTTP_201_CREATED, tags=["Books"])
async def create_book(payload: BookCreate):
    global next_id
    for b in books.values():
        if b.title.lower() == payload.title.lower() and b.author.lower() == payload.author.lower():
            raise HTTPException(status.HTTP_409_CONFLICT, "This book already exists")
    book = Book(id=next_id, **payload.model_dump())
    books[next_id] = book
    next_id += 1
    return book


@app.get("/books", response_model=list[Book], tags=["Books"])
async def list_books(
    author: Optional[str] = None,
    genre: Optional[str] = None,
    in_stock: Optional[bool] = None,
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    result = list(books.values())
    if author:
        result = [b for b in result if author.lower() in b.author.lower()]
    if genre:
        result = [b for b in result if b.genre and genre.lower() == b.genre.lower()]
    if in_stock is not None:
        result = [b for b in result if b.in_stock == in_stock]
    if min_price is not None:
        result = [b for b in result if b.price >= min_price]
    if max_price is not None:
        result = [b for b in result if b.price <= max_price]
    return result[skip : skip + limit]


@app.get("/books/{book_id}", response_model=Book, tags=["Books"])
async def get_book(book_id: int):
    if book_id not in books:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Book {book_id} not found")
    return books[book_id]


@app.put("/books/{book_id}", response_model=Book, tags=["Books"])
async def replace_book(book_id: int, payload: BookCreate):
    if book_id not in books:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Book {book_id} not found")
    books[book_id] = Book(id=book_id, **payload.model_dump())
    return books[book_id]


@app.patch("/books/{book_id}", response_model=Book, tags=["Books"])
async def update_book(book_id: int, payload: BookUpdate):
    if book_id not in books:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Book {book_id} not found")
    updated = books[book_id].model_copy(update=payload.model_dump(exclude_unset=True))
    books[book_id] = updated
    return updated


@app.delete("/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Books"])
async def delete_book(book_id: int):
    if book_id not in books:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Book {book_id} not found")
    del books[book_id]
"""Каталог книг: совместимая модель и простая реализация в памяти."""
from dataclasses import dataclass

@dataclass
class Book:
    isbn: str
    title: str
    author: str
    year: int
    total_copies: int = 1
    available_copies: int = 1

class BookCatalog:
    def __init__(self):
        self._books: dict[str, Book] = {}
    def add_book(self, book: Book) -> None:
        if book.isbn in self._books:
            raise ValueError(f"Книга с ISBN {book.isbn} уже есть в каталоге")
        if book.total_copies < 0 or not 0 <= book.available_copies <= book.total_copies:
            raise ValueError("Некорректное количество экземпляров")
        self._books[book.isbn] = book
    def find_by_isbn(self, isbn: str) -> Book | None:
        return self._books.get(isbn)
    def find_by_title(self, query: str) -> list[Book]:
        query=query.lower()
        return [b for b in self._books.values() if query in b.title.lower()]
    def remove_book(self, isbn: str) -> None:
        if isbn not in self._books:
            raise ValueError(f"Книга с ISBN {isbn} не найдена")
        del self._books[isbn]

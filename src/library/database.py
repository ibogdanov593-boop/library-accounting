"""SQLite-хранилище системы учёта библиотеки."""
from pathlib import Path
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta

DEFAULT_DB = Path(__file__).resolve().parents[2] / "data" / "library.db"

class Database:
    def __init__(self, path=None):
        self.path = Path(path or DEFAULT_DB)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def initialize(self):
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS authors(
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS genres(
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS books(
                isbn TEXT PRIMARY KEY, title TEXT NOT NULL, author_id INTEGER NOT NULL,
                year INTEGER NOT NULL, genre_id INTEGER, total_copies INTEGER NOT NULL DEFAULT 1,
                available_copies INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY(author_id) REFERENCES authors(id),
                FOREIGN KEY(genre_id) REFERENCES genres(id),
                CHECK(total_copies >= 0), CHECK(available_copies >= 0),
                CHECK(available_copies <= total_copies));
            CREATE TABLE IF NOT EXISTS readers(
                reader_id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL,
                phone TEXT NOT NULL DEFAULT '', is_blocked INTEGER NOT NULL DEFAULT 0,
                registered_at TEXT NOT NULL DEFAULT CURRENT_DATE);
            CREATE TABLE IF NOT EXISTS loans(
                loan_id INTEGER PRIMARY KEY AUTOINCREMENT, isbn TEXT NOT NULL,
                reader_id INTEGER NOT NULL, issued_at TEXT NOT NULL, due_date TEXT NOT NULL,
                returned_at TEXT, renewals INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(isbn) REFERENCES books(isbn),
                FOREIGN KEY(reader_id) REFERENCES readers(reader_id));
            CREATE INDEX IF NOT EXISTS idx_loans_active ON loans(returned_at, due_date);
            """)
            # Начальные жанры для удобного старта
            for genre in ("Роман", "Фантастика", "Детектив", "История", "Научная литература", "Другое"):
                c.execute("INSERT OR IGNORE INTO genres(name) VALUES(?)", (genre,))

    def stats(self):
        with self.connect() as c:
            return {
                "books": c.execute("SELECT COUNT(*) FROM books").fetchone()[0],
                "copies": c.execute("SELECT COALESCE(SUM(total_copies),0) FROM books").fetchone()[0],
                "available": c.execute("SELECT COALESCE(SUM(available_copies),0) FROM books").fetchone()[0],
                "readers": c.execute("SELECT COUNT(*) FROM readers").fetchone()[0],
                "loans": c.execute("SELECT COUNT(*) FROM loans WHERE returned_at IS NULL").fetchone()[0],
                "overdue": c.execute("SELECT COUNT(*) FROM loans WHERE returned_at IS NULL AND due_date < ?", (date.today().isoformat(),)).fetchone()[0],
            }

    def list_authors(self):
        with self.connect() as c: return c.execute("SELECT * FROM authors ORDER BY name").fetchall()
    def add_author(self, name):
        with self.connect() as c: c.execute("INSERT INTO authors(name) VALUES(?)", (name.strip(),))
    def list_genres(self):
        with self.connect() as c: return c.execute("SELECT * FROM genres ORDER BY name").fetchall()
    def add_genre(self, name):
        with self.connect() as c: c.execute("INSERT INTO genres(name) VALUES(?)", (name.strip(),))
    def list_books(self, query=""):
        with self.connect() as c:
            return c.execute("""SELECT b.*, a.name author, COALESCE(g.name,'—') genre
                FROM books b JOIN authors a ON a.id=b.author_id
                LEFT JOIN genres g ON g.id=b.genre_id
                WHERE b.title LIKE ? OR a.name LIKE ? OR b.isbn LIKE ?
                ORDER BY b.title""", (f"%{query}%",)*3).fetchall()
    def save_book(self, isbn, title, author, year, genre, total, editing=False):
        with self.connect() as c:
            a=c.execute("SELECT id FROM authors WHERE name=?", (author.strip(),)).fetchone()
            if not a:
                c.execute("INSERT INTO authors(name) VALUES(?)", (author.strip(),))
                aid=c.execute("SELECT last_insert_rowid()").fetchone()[0]
            else: aid=a["id"]
            gid=None
            if genre and genre.strip():
                g=c.execute("SELECT id FROM genres WHERE name=?", (genre.strip(),)).fetchone()
                if not g:
                    c.execute("INSERT INTO genres(name) VALUES(?)", (genre.strip(),))
                    gid=c.execute("SELECT last_insert_rowid()").fetchone()[0]
                else: gid=g["id"]
            if editing:
                old=c.execute("SELECT total_copies,available_copies FROM books WHERE isbn=?", (isbn,)).fetchone()
                if not old: raise ValueError("Книга не найдена")
                new_available=old["available_copies"]+(int(total)-old["total_copies"])
                if new_available < 0: raise ValueError("Нельзя уменьшить количество ниже числа выданных экземпляров")
                c.execute("""UPDATE books SET title=?,author_id=?,year=?,genre_id=?,total_copies=?,available_copies=? WHERE isbn=?""",
                          (title,aid,int(year),gid,int(total),new_available,isbn))
            else:
                c.execute("""INSERT INTO books(isbn,title,author_id,year,genre_id,total_copies,available_copies)
                    VALUES(?,?,?,?,?,?,?)""", (isbn,title,aid,int(year),gid,int(total),int(total)))
    def delete_book(self, isbn):
        with self.connect() as c:
            if c.execute("SELECT 1 FROM loans WHERE isbn=? AND returned_at IS NULL", (isbn,)).fetchone():
                raise ValueError("Нельзя удалить книгу, пока есть активные выдачи")
            c.execute("DELETE FROM books WHERE isbn=?", (isbn,))
    def list_readers(self, query=""):
        with self.connect() as c:
            return c.execute("""SELECT * FROM readers WHERE full_name LIKE ? OR phone LIKE ? ORDER BY full_name""",
                             (f"%{query}%",f"%{query}%")).fetchall()
    def add_reader(self, name, phone):
        with self.connect() as c:
            cur=c.execute("INSERT INTO readers(full_name,phone) VALUES(?,?)",(name.strip(),phone.strip()))
            return cur.lastrowid
    def toggle_reader(self, reader_id):
        with self.connect() as c:
            c.execute("UPDATE readers SET is_blocked=1-is_blocked WHERE reader_id=?",(reader_id,))
    def issue(self, reader_id, isbn):
        today=date.today()
        with self.connect() as c:
            reader=c.execute("SELECT * FROM readers WHERE reader_id=?",(reader_id,)).fetchone()
            book=c.execute("SELECT * FROM books WHERE isbn=?",(isbn,)).fetchone()
            if not reader: raise ValueError("Читатель не найден")
            if reader["is_blocked"]: raise ValueError("Читатель заблокирован")
            if not book: raise ValueError("Книга не найдена")
            if book["available_copies"] < 1: raise ValueError("Нет свободных экземпляров")
            active=c.execute("SELECT COUNT(*) FROM loans WHERE reader_id=? AND returned_at IS NULL",(reader_id,)).fetchone()[0]
            if active >= 5: raise ValueError("Лимит читателя — 5 книг одновременно")
            overdue=c.execute("SELECT COUNT(*) FROM loans WHERE reader_id=? AND returned_at IS NULL AND due_date < ?",(reader_id,today.isoformat())).fetchone()[0]
            if overdue: raise ValueError("У читателя есть просроченная книга")
            due=today+timedelta(days=14)
            cur=c.execute("INSERT INTO loans(isbn,reader_id,issued_at,due_date) VALUES(?,?,?,?)",
                          (isbn,reader_id,today.isoformat(),due.isoformat()))
            c.execute("UPDATE books SET available_copies=available_copies-1 WHERE isbn=?",(isbn,))
            return cur.lastrowid
    def return_loan(self, loan_id):
        with self.connect() as c:
            loan=c.execute("SELECT * FROM loans WHERE loan_id=?",(loan_id,)).fetchone()
            if not loan: raise ValueError("Выдача не найдена")
            if loan["returned_at"]: raise ValueError("Книга уже возвращена")
            c.execute("UPDATE loans SET returned_at=? WHERE loan_id=?",(date.today().isoformat(),loan_id))
            c.execute("UPDATE books SET available_copies=available_copies+1 WHERE isbn=?",(loan["isbn"],))
    def renew(self, loan_id):
        with self.connect() as c:
            loan=c.execute("SELECT * FROM loans WHERE loan_id=?",(loan_id,)).fetchone()
            if not loan or loan["returned_at"]: raise ValueError("Активная выдача не найдена")
            if loan["renewals"] >= 1: raise ValueError("Продлить можно только один раз")
            if loan["due_date"] < date.today().isoformat(): raise ValueError("Просроченную выдачу продлить нельзя")
            due=date.fromisoformat(loan["due_date"])+timedelta(days=7)
            c.execute("UPDATE loans SET due_date=?,renewals=1 WHERE loan_id=?",(due.isoformat(),loan_id))
    def reader_loans(self, reader_id):
        with self.connect() as c:
            return c.execute("""SELECT l.*, b.title, b.isbn, r.full_name
                FROM loans l JOIN books b ON b.isbn=l.isbn
                JOIN readers r ON r.reader_id=l.reader_id
                WHERE l.reader_id=? AND l.returned_at IS NULL
                ORDER BY l.due_date""", (reader_id,)).fetchall()

    def list_loans(self, query="all"):
        sql="""SELECT l.*,b.title,b.isbn,r.full_name FROM loans l
               JOIN books b ON b.isbn=l.isbn JOIN readers r ON r.reader_id=l.reader_id"""
        with self.connect() as c:
            if query=="active": sql+=" WHERE l.returned_at IS NULL"
            elif query=="overdue": sql+=" WHERE l.returned_at IS NULL AND l.due_date < date('now')"
            elif query=="returned": sql+=" WHERE l.returned_at IS NOT NULL"
            return c.execute(sql+" ORDER BY l.issued_at DESC").fetchall()

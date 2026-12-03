import sqlite3
from pathlib import Path

# Define where the database file will be stored (in the same folder as this script)
DB_PATH = Path(__file__).parent / "library.db"


def get_connection() -> sqlite3.Connection:
    """
    Creates and returns a connection to the SQLite database.
    - Sets row_factory to sqlite3.Row so query results can be accessed like dictionaries.
    - Enables foreign key support so ON DELETE CASCADE works properly.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """
    Initializes the database by creating the 5 necessary tables if they don't exist.
    """
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            year INTEGER,
            quantity INTEGER NOT NULL DEFAULT 1,
            available INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            address TEXT,
            joined TEXT DEFAULT (date('now'))
        );

        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
            member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
            loan_date TEXT NOT NULL,
            due_date TEXT NOT NULL,
            return_date TEXT,
            penalty REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
            member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
            reserved_on TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'  -- pending | fulfilled | cancelled
        );

        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            op_type TEXT NOT NULL,          -- loan | return | reservation | cancel | book_add | etc.
            book_id INTEGER,
            member_id INTEGER,
            detail TEXT,
            ts TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,        -- salt$pbkdf2-sha256 (never the plain password)
            role TEXT NOT NULL,                 -- admin | librarian | member
            member_id INTEGER REFERENCES members(id) ON DELETE SET NULL
        );
        """)
        conn.commit()
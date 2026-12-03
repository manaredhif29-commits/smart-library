import hashlib
import hmac
import secrets
import sqlite3
from datetime import date, timedelta
from database import get_connection
from models import Book, Member

# --- Constants ---
LOAN_DAYS = 14
PENALTY_PER_DAY = 0.50


ROLES = ("admin", "librarian", "member")
DEFAULT_USERS = [("admin", "admin123", "admin"),
                 ("biblio", "biblio123", "librarian"),
                 ("membre", "membre123", "member")]


def hash_password(password: str, salt: str = None) -> str:
    """PBKDF2-SHA256 with a random salt. Stored as 'salt$hash'."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt).split("$")[1], digest)


class LibraryService:
    # ==========================================
    # --- Books ---
    # ==========================================
    def list_books(self) -> list[Book]:
        with get_connection() as c:
            rows = c.execute("SELECT * FROM books ORDER BY title").fetchall()
            return [Book(**dict(r)) for r in rows]

    def add_book(self, b: Book) -> None:
        with get_connection() as c:
            c.execute(
                """INSERT INTO books(title, author, isbn, category, year, quantity, available)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (b.title, b.author, b.isbn, b.category, b.year, b.quantity, b.quantity),
            )
            self._log(c, "book_add", None, None, f"Added '{b.title}'")

    def update_book(self, b: Book) -> None:
        with get_connection() as c:
            # Recompute available based on current borrowed count to prevent user error
            borrowed = c.execute(
                "SELECT quantity - available FROM books WHERE id=?", (b.id,)
            ).fetchone()[0]
            new_available = max(b.quantity - borrowed, 0)
            
            c.execute(
                """UPDATE books SET title=?, author=?, isbn=?, category=?, year=?,
                   quantity=?, available=? WHERE id=?""",
                (b.title, b.author, b.isbn, b.category, b.year,
                 b.quantity, new_available, b.id),
            )
            self._log(c, "book_update", b.id, None, f"Updated '{b.title}'")

    def delete_book(self, book_id: int) -> None:
        with get_connection() as c:
            c.execute("DELETE FROM books WHERE id=?", (book_id,))
            self._log(c, "book_delete", book_id, None, "Deleted book")

    # ==========================================
    # --- Members ---
    # ==========================================
    def list_members(self) -> list[Member]:
        with get_connection() as c:
            rows = c.execute("SELECT * FROM members ORDER BY name").fetchall()
            return [Member(**dict(r)) for r in rows]

    def search_members(self, query: str) -> list[Member]:
        """Members whose name contains the text, or whose identifier matches
        (the number '12', or the form 'ADH-0012')."""
        q = (query or "").strip().lower()
        members = self.list_members()
        if not q:
            return members
        return [m for m in members
                if q in m.name.lower() or q == str(m.id) or q == f"adh-{m.id:04d}"]

    def add_member(self, m: Member) -> None:
        with get_connection() as c:
            c.execute(
                "INSERT INTO members(name, email, phone, address, joined) VALUES (?, ?, ?, ?, ?)",
                (m.name, m.email, m.phone, m.address, m.joined),
            )
            self._log(c, "member_add", None, None, f"Added member '{m.name}'")

    def update_member(self, m: Member) -> None:
        with get_connection() as c:
            c.execute(
                "UPDATE members SET name=?, email=?, phone=?, address=? WHERE id=?",
                (m.name, m.email, m.phone, m.address, m.id),
            )

    def delete_member(self, member_id: int) -> None:
        with get_connection() as c:
            c.execute("DELETE FROM members WHERE id=?", (member_id,))
            self._log(c, "member_delete", None, member_id, "Deleted member")

    # ==========================================
    # --- Loans ---
    # ==========================================
    def create_loan(self, book_id: int, member_id: int, days: int = LOAN_DAYS) -> str:
        today = date.today()
        due = today + timedelta(days=days)
        
        with get_connection() as c:
            # 1. Check availability
            book_row = c.execute("SELECT available, title FROM books WHERE id=?", (book_id,)).fetchone()
            if not book_row or book_row["available"] <= 0:
                raise ValueError("Book is not available for loan.")
            
            # 2. Create loan
            c.execute(
                "INSERT INTO loans(book_id, member_id, loan_date, due_date) VALUES (?, ?, ?, ?)",
                (book_id, member_id, str(today), str(due)),
            )
            
            # 3. Decrement available copies
            c.execute("UPDATE books SET available=available-1 WHERE id=?", (book_id,))
            
            # 4. Auto-fulfill pending reservation if this member had one
            c.execute(
                """UPDATE reservations SET status='fulfilled'
                   WHERE book_id=? AND member_id=? AND status IN ('pending', 'available')""",
                (book_id, member_id),
            )
            
            self._log(c, "loan", book_id, member_id, f"Loaned '{book_row['title']}' until {due}")
        return str(due)

    def return_loan(self, loan_id: int) -> float:
        with get_connection() as c:
            row = c.execute("SELECT * FROM loans WHERE id=?", (loan_id,)).fetchone()
            if not row or row["return_date"]:
                raise ValueError("Invalid loan or book already returned.")
            
            today = date.today()
            due = date.fromisoformat(row["due_date"])
            
            # Calculate penalty
            penalty = 0.0
            if today > due:
                penalty = (today - due).days * PENALTY_PER_DAY
                
            # Update loan record
            c.execute(
                "UPDATE loans SET return_date=?, penalty=? WHERE id=?",
                (str(today), penalty, loan_id),
            )
            
            # Restore available copy
            c.execute("UPDATE books SET available=available+1 WHERE id=?", (row["book_id"],))
            
            self._log(c, "return", row["book_id"], row["member_id"], f"Returned. Penalty: {penalty:.2f}")

            # Reservation queue: the oldest pending request for this book is now available
            nxt = c.execute(
                """SELECT id, member_id FROM reservations
                   WHERE book_id=? AND status='pending'
                   ORDER BY reserved_on, id LIMIT 1""",
                (row["book_id"],),
            ).fetchone()
            if nxt:
                c.execute("UPDATE reservations SET status='available' WHERE id=?", (nxt["id"],))
                self._log(c, "reservation", row["book_id"], nxt["member_id"],
                          f"Reservation #{nxt['id']} is now available")
        return penalty

    def active_loans(self) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT l.*, b.title, m.name AS member_name
                FROM loans l 
                JOIN books b ON b.id=l.book_id
                JOIN members m ON m.id=l.member_id
                WHERE l.return_date IS NULL 
                ORDER BY l.due_date
            """).fetchall()
            return [dict(r) for r in rows]

    def late_loans(self) -> list[dict]:
        today = str(date.today())
        with get_connection() as c:
            rows = c.execute("""
                SELECT l.*, b.title, m.name AS member_name
                FROM loans l 
                JOIN books b ON b.id=l.book_id
                JOIN members m ON m.id=l.member_id
                WHERE l.return_date IS NULL AND l.due_date < ?
                ORDER BY l.due_date
            """, (today,)).fetchall()
            return [dict(r) for r in rows]

    def member_loans(self, member_id: int) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT l.*, b.title FROM loans l 
                JOIN books b ON b.id=l.book_id
                WHERE l.member_id=? 
                ORDER BY l.loan_date DESC
            """, (member_id,)).fetchall()
            return [dict(r) for r in rows]

    # ==========================================
    # --- Reservations ---
    # ==========================================
    def reserve(self, book_id: int, member_id: int) -> None:
        with get_connection() as c:
            # Reject if the book is available
            book = c.execute("SELECT available, title FROM books WHERE id=?", (book_id,)).fetchone()
            if book and book["available"] > 0:
                raise ValueError("Book is available — borrow it instead of reserving.")
                
            c.execute(
                "INSERT INTO reservations(book_id, member_id, reserved_on) VALUES (?, ?, ?)",
                (book_id, member_id, str(date.today())),
            )
            self._log(c, "reservation", book_id, member_id, f"Reserved '{book['title']}'")

    def list_reservations(self) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT r.*, b.title, m.name AS member_name
                FROM reservations r 
                JOIN books b ON b.id=r.book_id
                JOIN members m ON m.id=r.member_id
                ORDER BY r.reserved_on DESC
            """).fetchall()
            return [dict(r) for r in rows]

    def cancel_reservation(self, res_id: int) -> None:
        with get_connection() as c:
            c.execute("UPDATE reservations SET status='cancelled' WHERE id=?", (res_id,))
            self._log(c, "cancel", None, None, f"Cancelled reservation #{res_id}")

    def member_reservations(self, member_id: int) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT r.*, b.title
                FROM reservations r JOIN books b ON b.id=r.book_id
                WHERE r.member_id=?
                ORDER BY r.reserved_on DESC, r.id DESC
            """, (member_id,)).fetchall()
            return [dict(r) for r in rows]

    # ==========================================
    # --- Users / login ---
    # ==========================================
    def ensure_default_users(self) -> None:
        """Create the three demo accounts the first time (empty users table)."""
        with get_connection() as c:
            if c.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
                return
            for username, password, role in DEFAULT_USERS:
                c.execute("INSERT INTO users(username, password_hash, role) VALUES (?, ?, ?)",
                          (username, hash_password(password), role))

    def authenticate(self, username: str, password: str):
        """Return the user (a dict without the password) or None if login fails."""
        with get_connection() as c:
            row = c.execute("SELECT * FROM users WHERE username=?",
                            ((username or "").strip().lower(),)).fetchone()
            if not row or not verify_password(password or "", row["password_hash"]):
                return None
            user = dict(row)
            user.pop("password_hash")
            if user["role"] == "member" and not user["member_id"]:
                # demo member account: link it to the first member of the library
                m = c.execute("SELECT id FROM members ORDER BY id LIMIT 1").fetchone()
                if m:
                    c.execute("UPDATE users SET member_id=? WHERE id=?", (m["id"], user["id"]))
                    user["member_id"] = m["id"]
            user["member_name"] = None
            if user["member_id"]:
                mr = c.execute("SELECT name FROM members WHERE id=?", (user["member_id"],)).fetchone()
                user["member_name"] = mr["name"] if mr else None
            return user

    def list_users(self) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT u.id, u.username, u.role, u.member_id, m.name AS member_name
                FROM users u LEFT JOIN members m ON m.id = u.member_id
                ORDER BY u.username""").fetchall()
            return [dict(r) for r in rows]

    def add_user(self, username: str, password: str, role: str, member_id: int = None) -> None:
        username = (username or "").strip().lower()
        if not username:
            raise ValueError("Username is required.")
        if len(password or "") < 4:
            raise ValueError("Password must have at least 4 characters.")
        if role not in ROLES:
            raise ValueError("Role must be admin, librarian or member.")
        try:
            with get_connection() as c:
                c.execute("INSERT INTO users(username, password_hash, role, member_id) VALUES (?, ?, ?, ?)",
                          (username, hash_password(password), role,
                           member_id if role == "member" else None))
        except sqlite3.IntegrityError:
            raise ValueError("This username already exists.")

    def set_password(self, user_id: int, new_password: str) -> None:
        if len(new_password or "") < 4:
            raise ValueError("Password must have at least 4 characters.")
        with get_connection() as c:
            c.execute("UPDATE users SET password_hash=? WHERE id=?",
                      (hash_password(new_password), user_id))

    def delete_user(self, user_id: int, current_user_id: int = None) -> None:
        if user_id == current_user_id:
            raise ValueError("You cannot delete your own account.")
        with get_connection() as c:
            row = c.execute("SELECT role FROM users WHERE id=?", (user_id,)).fetchone()
            if not row:
                return
            admins = c.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
            if row["role"] == "admin" and admins <= 1:
                raise ValueError("You cannot delete the last administrator.")
            c.execute("DELETE FROM users WHERE id=?", (user_id,))

    # ==========================================
    # --- History ---
    # ==========================================
    def history(self, op_type: str = None, start: str = None, end: str = None,
                member_id: int = None, book_id: int = None) -> list[dict]:
        query = """SELECT h.*, b.title AS book_title, m.name AS member_name
                   FROM history h
                   LEFT JOIN books b ON b.id = h.book_id
                   LEFT JOIN members m ON m.id = h.member_id
                   WHERE 1=1"""
        args = []

        if op_type and op_type != "All":
            query += " AND h.op_type=?"
            args.append(op_type)
        if start:
            query += " AND date(h.ts)>=?"
            args.append(start)
        if end:
            query += " AND date(h.ts)<=?"
            args.append(end)
        if member_id:
            query += " AND h.member_id=?"
            args.append(member_id)
        if book_id:
            query += " AND h.book_id=?"
            args.append(book_id)

        query += " ORDER BY h.ts DESC, h.id DESC"
        
        with get_connection() as c:
            return [dict(r) for r in c.execute(query, args).fetchall()]

    def _log(self, conn, op_type: str, book_id: int | None, member_id: int | None, detail: str) -> None:
        conn.execute(
            "INSERT INTO history(op_type, book_id, member_id, detail) VALUES (?, ?, ?, ?)",
            (op_type, book_id, member_id, detail),
        )

    # ==========================================
    # --- Statistics ---
    # ==========================================
    def stats(self) -> dict:
        with get_connection() as c:
            total_books = c.execute("SELECT COALESCE(SUM(quantity), 0) FROM books").fetchone()[0]
            available = c.execute("SELECT COALESCE(SUM(available), 0) FROM books").fetchone()[0]
            members = c.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            active = c.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL").fetchone()[0]
            late = c.execute(
                "SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < date('now')"
            ).fetchone()[0]
            
            return {
                "total_books": total_books,
                "available": available,
                "borrowed": total_books - available,
                "members": members,
                "active_loans": active,
                "late_loans": late,
            }

    def top_books(self, limit: int = 5) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT b.title, COUNT(l.id) AS times
                FROM loans l 
                JOIN books b ON b.id=l.book_id
                GROUP BY b.id 
                ORDER BY times DESC 
                LIMIT ?
            """, (limit,)).fetchall()
            return [dict(r) for r in rows]

    def loans_by_month(self) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT strftime('%Y-%m', loan_date) AS month, COUNT(*) AS count
                FROM loans 
                GROUP BY month 
                ORDER BY month
            """).fetchall()
            return [dict(r) for r in rows]

    def loans_by_category(self) -> list[dict]:
        with get_connection() as c:
            rows = c.execute("""
                SELECT b.category, COUNT(l.id) AS count
                FROM loans l 
                JOIN books b ON b.id=l.book_id
                GROUP BY b.category 
                ORDER BY count DESC
            """).fetchall()
            return [dict(r) for r in rows]
"""Fill library.db with sample data (books, members, loans, reservations).

Run from the smart-library folder:   python seed_data.py
Safe to run twice: it does nothing if the books table is not empty.
Use   python seed_data.py --force   to add the data anyway (ISBN duplicates are skipped).
"""
import random
import sys
from datetime import date, timedelta

from database import get_connection, init_db

BOOKS = [
    # title, author, isbn, category, year, quantity
    ("Dune", "Frank Herbert", "9780441013593", "SciFi", 1965, 2),
    ("Foundation", "Isaac Asimov", "9780553293357", "SciFi", 1951, 3),
    ("Neuromancer", "William Gibson", "9780441569595", "SciFi", 1984, 1),
    ("The Martian", "Andy Weir", "9780553418026", "SciFi", 2011, 2),
    ("Ender's Game", "Orson Scott Card", "9780812550702", "SciFi", 1985, 2),
    ("1984", "George Orwell", "9780451524935", "SciFi", 1949, 3),
    ("Brave New World", "Aldous Huxley", "9780060850524", "SciFi", 1932, 2),
    ("Sapiens", "Yuval Noah Harari", "9780062316097", "History", 2011, 2),
    ("SPQR", "Mary Beard", "9781631492228", "History", 2015, 1),
    ("The Silk Roads", "Peter Frankopan", "9781101912379", "History", 2015, 1),
    ("Guns, Germs, and Steel", "Jared Diamond", "9780393317558", "History", 1997, 2),
    ("A People's History of the United States", "Howard Zinn", "9780062397348", "History", 1980, 1),
    ("Pride and Prejudice", "Jane Austen", "9780141439518", "Romance", 1813, 2),
    ("Emma", "Jane Austen", "9780141439587", "Romance", 1815, 1),
    ("Jane Eyre", "Charlotte Bronte", "9780141441146", "Romance", 1847, 2),
    ("Outlander", "Diana Gabaldon", "9780440212560", "Romance", 1991, 1),
    ("Murder on the Orient Express", "Agatha Christie", "9780062693662", "Mystery", 1934, 2),
    ("And Then There Were None", "Agatha Christie", "9780062073488", "Mystery", 1939, 2),
    ("The Hound of the Baskervilles", "Arthur Conan Doyle", "9780141439136", "Mystery", 1902, 1),
    ("Gone Girl", "Gillian Flynn", "9780307588371", "Mystery", 2012, 1),
    ("The Hobbit", "J.R.R. Tolkien", "9780547928227", "Fantasy", 1937, 3),
    ("Harry Potter and the Philosopher's Stone", "J.K. Rowling", "9780747532699", "Fantasy", 1997, 3),
    ("A Game of Thrones", "George R.R. Martin", "9780553593716", "Fantasy", 1996, 2),
    ("The Name of the Wind", "Patrick Rothfuss", "9780756404741", "Fantasy", 2007, 1),
    ("Clean Code", "Robert C. Martin", "9780132350884", "Programming", 2008, 2),
    ("Python Crash Course", "Eric Matthes", "9781593279288", "Programming", 2015, 3),
    ("Fluent Python", "Luciano Ramalho", "9781492056355", "Programming", 2015, 1),
    ("The Pragmatic Programmer", "Andrew Hunt", "9780135957059", "Programming", 1999, 2),
    ("The Little Prince", "Antoine de Saint-Exupery", "9780156012195", "Fiction", 1943, 2),
    ("The Alchemist", "Paulo Coelho", "9780062315007", "Fiction", 1988, 2),
]

MEMBERS = [
    ("Amina Benali", "amina@example.com", "20 111 222", "Tunis"),
    ("Youssef Trabelsi", "youssef@example.com", "21 333 444", "Sfax"),
    ("Salma Gharbi", "salma@example.com", "22 555 666", "Sousse"),
    ("Karim Jebali", "karim@example.com", "23 777 888", "Tunis"),
    ("Ines Mansour", "ines@example.com", "24 999 000", "Bizerte"),
    ("Omar Khelifi", "omar@example.com", "25 123 456", "Nabeul"),
]


def main():
    force = "--force" in sys.argv
    init_db()
    random.seed(42)
    today = date.today()

    with get_connection() as c:
        if c.execute("SELECT COUNT(*) FROM books").fetchone()[0] and not force:
            print("Books table is not empty - nothing added. Use --force to add anyway.")
            return

        for title, author, isbn, cat, year, qty in BOOKS:
            c.execute(
                "INSERT OR IGNORE INTO books(title,author,isbn,category,year,quantity,available) "
                "VALUES (?,?,?,?,?,?,?)", (title, author, isbn, cat, year, qty, qty))
        for name, email, phone, addr in MEMBERS:
            c.execute("INSERT INTO members(name,email,phone,address) VALUES (?,?,?,?)",
                      (name, email, phone, addr))

        book_ids = [r[0] for r in c.execute("SELECT id FROM books")]
        member_ids = [r[0] for r in c.execute("SELECT id FROM members")]

        # ~6 months of returned loans; SciFi/Fantasy get more loans in recent months
        cats = {r[0]: r[1] for r in c.execute("SELECT id, category FROM books")}
        popular = [b for b in book_ids if cats[b] in ("SciFi", "Fantasy")]
        for months_ago in range(6, 0, -1):
            n = 4 + (6 - months_ago) * 2
            for _ in range(n):
                b = random.choice(popular if random.random() < 0.5 else book_ids)
                m = random.choice(member_ids)
                loan = today - timedelta(days=months_ago * 30 - random.randint(0, 25))
                due = loan + timedelta(days=14)
                ret = loan + timedelta(days=random.randint(5, 18))
                late_days = max(0, (ret - due).days)
                c.execute(
                    "INSERT INTO loans(book_id,member_id,loan_date,due_date,return_date,penalty) "
                    "VALUES (?,?,?,?,?,?)",
                    (b, m, str(loan), str(due), str(ret), late_days * 0.5))

        # a few loans still out: 2 late, 2 due soon, 2 fine
        out = [(-20, -6), (-18, -4), (-12, 2), (-13, 1), (-3, 11), (-1, 13)]
        for loan_off, due_off in out:
            b = random.choice(book_ids)
            m = random.choice(member_ids)
            avail = c.execute("SELECT available FROM books WHERE id=?", (b,)).fetchone()[0]
            if avail <= 0:
                continue
            c.execute("INSERT INTO loans(book_id,member_id,loan_date,due_date) VALUES (?,?,?,?)",
                      (b, m, str(today + timedelta(days=loan_off)), str(today + timedelta(days=due_off))))
            c.execute("UPDATE books SET available=available-1 WHERE id=?", (b,))

        # a reservation on a book that is out of stock, and one on a book that is in stock
        # (the second one triggers the "newly available" alert)
        out_of_stock = c.execute("SELECT id FROM books WHERE available=0 LIMIT 1").fetchone()
        in_stock = c.execute("SELECT id FROM books WHERE available>0 LIMIT 1").fetchone()
        for row in (out_of_stock, in_stock):
            if row:
                c.execute("INSERT INTO reservations(book_id,member_id,reserved_on,status) "
                          "VALUES (?,?,?, 'pending')", (row[0], random.choice(member_ids), str(today)))

        c.commit()
        print("Books:", c.execute("SELECT COUNT(*) FROM books").fetchone()[0],
              "| Members:", c.execute("SELECT COUNT(*) FROM members").fetchone()[0],
              "| Loans:", c.execute("SELECT COUNT(*) FROM loans").fetchone()[0],
              "| Reservations:", c.execute("SELECT COUNT(*) FROM reservations").fetchone()[0])


if __name__ == "__main__":
    main()

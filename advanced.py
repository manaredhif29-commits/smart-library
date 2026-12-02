"""Advanced features for the Smart Library Management System (Student B).

Public API (called by the UI):
    fuzzy_search_books(query, threshold=0.55) -> list[Book]
    recommend_for_member(member_id, limit=5)  -> list[Book]
    get_alerts()                              -> list[str]
    predict_demand(months=6)                  -> list[dict]
"""
import inspect
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher

from database import get_connection
from models import Book


# ----------------------------------------------------------------- helpers
def _rows(sql, params=()):
    """Run a SELECT and return a list of dicts."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _to_book(row: dict) -> Book:
    """Build a Book from a DB row, whatever the constructor looks like."""
    try:
        params = inspect.signature(Book).parameters
        accepts_kwargs = any(p.kind == p.VAR_KEYWORD for p in params.values())
        kwargs = dict(row) if accepts_kwargs else {k: v for k, v in row.items() if k in params}
        return Book(**kwargs)
    except Exception:
        # Fallback: positional order of the books table
        return Book(*row.values())


def _norm(s) -> str:
    return str(s or "").strip().lower()


def _score(query: str, text: str) -> float:
    """Similarity in [0, 1]; substring matches are boosted to rank first."""
    text = _norm(text)
    if not text or not query:
        return 0.0
    if query in text:
        # exact substring: 0.9 .. 1.0 (shorter text = closer match = higher)
        return 0.9 + 0.1 * (len(query) / len(text))
    best = SequenceMatcher(None, query, text).ratio()
    # also compare against each word (handles "dunn" vs "dune messiah")
    for word in text.replace("-", " ").split():
        best = max(best, SequenceMatcher(None, query, word).ratio())
    return best


# ------------------------------------------------- 1. Smart search (fuzzy)
def fuzzy_search_books(query: str, threshold: float = 0.55) -> list:
    query = _norm(query)
    if not query:
        return []
    scored = []
    for row in _rows("SELECT * FROM books"):
        s = max(_score(query, row.get(f)) for f in ("title", "author", "isbn", "category"))
        if s >= threshold:
            scored.append((s, row))
    scored.sort(key=lambda t: (-t[0], _norm(t[1].get("title"))))
    return [_to_book(r) for _, r in scored]


# ------------------------------------------------- 2. Recommendation system
def recommend_for_member(member_id: int, limit: int = 5) -> list:
    history = _rows(
        "SELECT l.book_id, b.category FROM loans l "
        "JOIN books b ON b.id = l.book_id WHERE l.member_id = ?",
        (member_id,),
    )
    if not history:
        return []
    borrowed = {h["book_id"] for h in history}
    prefs = Counter(h["category"] for h in history if h["category"])
    total = sum(prefs.values()) or 1

    # popularity of each book (tie-breaker)
    pop = Counter(r["book_id"] for r in _rows("SELECT book_id FROM loans"))

    candidates = []
    for b in _rows("SELECT * FROM books WHERE available > 0"):
        if b["id"] in borrowed or b.get("category") not in prefs:
            continue
        preference_score = prefs[b["category"]] / total
        candidates.append((preference_score, pop[b["id"]], b))
    candidates.sort(key=lambda t: (-t[0], -t[1], _norm(t[2].get("title"))))
    return [_to_book(b) for _, _, b in candidates[:limit]]


# ------------------------------------------------------ 3. Automatic alerts
def get_alerts() -> list:
    today = date.today()
    soon = today + timedelta(days=2)
    t, s = today.isoformat(), soon.isoformat()
    alerts = []

    base = (
        "SELECT l.due_date, b.title, m.name AS member FROM loans l "
        "JOIN books b ON b.id = l.book_id "
        "JOIN members m ON m.id = l.member_id "
        "WHERE l.return_date IS NULL AND "
    )
    for r in _rows(base + "l.due_date < ? ORDER BY l.due_date", (t,)):
        alerts.append(f"⚠ LATE: '{r['title']}' by {r['member']} (due {r['due_date']})")
    for r in _rows(base + "l.due_date >= ? AND l.due_date <= ? ORDER BY l.due_date", (t, s)):
        alerts.append(f"⏰ DUE SOON: '{r['title']}' by {r['member']} (due {r['due_date']})")
    for r in _rows(
        "SELECT b.title, m.name AS member FROM reservations r "
        "JOIN books b ON b.id = r.book_id "
        "JOIN members m ON m.id = r.member_id "
        "WHERE r.status = 'pending' AND b.available > 0"
    ):
        alerts.append(f"✅ AVAILABLE: '{r['title']}' is back in stock for {r['member']}")
    return alerts


# ------------------------------------------------ 4. Predictive analysis
def predict_demand(months: int = 6) -> list:
    rows = _rows(
        "SELECT b.category AS category, strftime('%Y-%m', l.loan_date) AS month, "
        "COUNT(*) AS n FROM loans l JOIN books b ON b.id = l.book_id "
        "GROUP BY b.category, month"
    )
    if not rows:
        return []

    # the last `months` calendar months, ending with the current one
    y, m = date.today().year, date.today().month
    window = []
    for _ in range(max(months, 2)):
        window.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    window.reverse()
    this_month, last_month = window[-1], window[-2]

    data = defaultdict(dict)
    for r in rows:
        data[r["category"]][r["month"]] = r["n"]

    result = []
    for cat, per_month in data.items():
        series = [per_month.get(mo, 0) for mo in window]
        recent, previous = series[-1], series[-2]
        history = series[:-1]
        moving_avg = sum(history) / len(history) if history else 0.0
        result.append({
            "category": cat,
            "recent": recent,
            "growth": recent - previous,
            "moving_avg": round(moving_avg, 2),
            # simple forecast: average of this month and the past average
            "forecast": round((recent + moving_avg) / 2, 2),
        })
    result.sort(key=lambda d: (-d["forecast"], -d["growth"], d["category"]))
    return result
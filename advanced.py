"""Advanced features for the Smart Library Management System (Student B).

Public API (called by the UI):
    fuzzy_search_books(query, threshold=0.55) -> list[Book]
    recommend_for_member(member_id, limit=5)  -> list[Book]
    get_alerts()                              -> list[str]
    predict_demand(months=6)                  -> list[dict]
"""
import inspect
import unicodedata
from datetime import date, timedelta
from difflib import SequenceMatcher, get_close_matches

import numpy as np
import pandas as pd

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
        return Book(*row.values())


def _norm(s) -> str:
    """Lower-case, strip accents and punctuation: 'Éric  Matthes!' -> 'eric matthes'."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in s.lower()).split())


# ------------------------------------------------- 1. Smart search (fuzzy)
WORD_MIN = 0.70  # a word-to-word similarity below this is treated as a non-match


def _word_score(token: str, word: str) -> float:
    """How well one query word matches one word of the book (0..1)."""
    if token == word:
        return 1.0
    if word.startswith(token):                       # "dun" -> "dune"
        return 0.9 + 0.1 * len(token) / len(word)
    if token in word:                                # "ython" in "python"
        return 0.8
    r = SequenceMatcher(None, token, word).ratio()
    return r if r >= WORD_MIN else r * 0.7           # weak matches are damped


def _score(query: str, words: list, field_text: str) -> float:
    """Score a query against one field of a book."""
    if not field_text:
        return 0.0
    if query in field_text:                          # whole query appears as-is
        return 0.9 + 0.1 * (len(query) / len(field_text))
    tokens = query.split()
    fwords = field_text.split()
    if not fwords:
        return 0.0
    per_token = [max(_word_score(t, w) for w in fwords) for t in tokens]
    return sum(per_token) / len(per_token)


def fuzzy_search_books(query: str, threshold: float = 0.55) -> list:
    """Typo-tolerant, accent- and case-insensitive search over title, author,
    ISBN and category. Multi-word queries match word by word
    ('herbert dune' finds Dune). Best matches first."""
    query = _norm(query)
    if not query:
        return []
    scored = []
    for row in _rows("SELECT * FROM books"):
        fields = {f: _norm(row.get(f)) for f in ("title", "author", "isbn", "category")}
        best = max(_score(query, query.split(), t) for t in fields.values())
        # a query spread over several fields ("herbert dune") also counts
        combined = " ".join(fields.values())
        tokens = query.split()
        if len(tokens) > 1:
            cwords = combined.split()
            per_token = [max(_word_score(t, w) for w in cwords) for t in tokens]
            combo = sum(per_token) / len(per_token)
            if min(per_token) < WORD_MIN:        # every word must match reasonably
                combo *= 0.7
            best = max(best, combo)
        if best >= threshold:
            scored.append((best, row))
    scored.sort(key=lambda t: (-t[0], _norm(t[1].get("title"))))
    return [_to_book(r) for _, r in scored]


def did_you_mean(query: str):
    """Closest title or author to a query that found nothing, or None.
    Example: 'dunee' -> 'Dune'."""
    q = _norm(query)
    if not q:
        return None
    options = {}
    for row in _rows("SELECT title, author FROM books"):
        for value in (row["title"], row["author"]):
            options.setdefault(_norm(value), value)
        for word in _norm(row["title"]).split():          # single title words too
            if len(word) >= 4:
                options.setdefault(word, row["title"])
    match = get_close_matches(q, list(options), n=1, cutoff=0.6)
    return options[match[0]] if match else None


# ------------------------------------------------- 2. Recommendation system
RECENCY_HALF_LIFE_DAYS = 90   # a loan from 90 days ago counts half as much
W_CATEGORY, W_AUTHOR, W_COLLAB, W_POPULAR = 0.55, 0.25, 0.15, 0.05


def recommend_for_member(member_id: int, limit: int = 5) -> list:
    """Recommend available books the member has not borrowed yet.

    score = 0.55 * category preference (recency-weighted share of the member's loans)
          + 0.25 * author affinity    (same weighting, per author)
          + 0.15 * collaborative      (readers who share books with you also borrowed it)
          + 0.05 * popularity         (tie-breaker)
    """
    loans = pd.DataFrame(_rows(
        "SELECT l.book_id, l.member_id, l.loan_date, b.category, b.author "
        "FROM loans l JOIN books b ON b.id = l.book_id"
    ))
    if loans.empty:
        return []
    mine = loans[loans["member_id"] == member_id].copy()
    if mine.empty:
        return []

    # recency weight: exponential decay with the age of each loan
    dates = pd.to_datetime(mine["loan_date"], errors="coerce")
    age = (pd.Timestamp(date.today()) - dates).dt.days.fillna(0).clip(lower=0)
    mine["weight"] = 0.5 ** (age / RECENCY_HALF_LIFE_DAYS)
    cat_pref = mine.groupby("category")["weight"].sum()
    cat_pref = cat_pref / cat_pref.sum()
    auth_pref = mine.groupby("author")["weight"].sum()
    auth_pref = auth_pref / auth_pref.sum()

    borrowed = set(mine["book_id"])

    # collaborative filtering: members who borrowed at least one of my books
    sims = loans[loans["book_id"].isin(borrowed) & (loans["member_id"] != member_id)]["member_id"].unique()
    collab = pd.Series(dtype=float)
    if len(sims):
        theirs = loans[loans["member_id"].isin(sims)].drop_duplicates(["member_id", "book_id"])
        collab = theirs.groupby("book_id").size() / len(sims)

    popularity = loans.groupby("book_id").size()
    popularity = popularity / popularity.max()

    books = pd.DataFrame(_rows("SELECT * FROM books WHERE available > 0"))
    if books.empty:
        return []
    books = books[~books["id"].isin(borrowed)].copy()
    books["score"] = (
        W_CATEGORY * books["category"].map(cat_pref).fillna(0)
        + W_AUTHOR * books["author"].map(auth_pref).fillna(0)
        + W_COLLAB * books["id"].map(collab).fillna(0)
        + W_POPULAR * books["id"].map(popularity).fillna(0)
    )
    # only suggest books that have a real link with the member's history
    books = books[(books["category"].isin(cat_pref.index))
                  | (books["author"].isin(auth_pref.index))
                  | (books["id"].isin(collab.index))]
    books = books.sort_values(["score", "title"], ascending=[False, True]).head(limit)
    return [_to_book(row) for row in books.drop(columns="score").to_dict("records")]


# ------------------------------------------------------ 3. Automatic alerts
def get_alerts(member_id: int = None) -> list:
    """Late loans, loans due within 2 days, and reserved books back in stock.
    The first line is a summary when there is at least one alert.
    With member_id, only that member's alerts (used in the member's own space)."""
    today = date.today()
    t, s = today.isoformat(), (today + timedelta(days=2)).isoformat()
    late_msgs, soon_msgs, avail_msgs = [], [], []
    who_loan = " AND l.member_id = ?" if member_id else ""
    who_res = " AND r.member_id = ?" if member_id else ""
    extra = (member_id,) if member_id else ()

    base = (
        "SELECT l.due_date, b.title, m.name AS member FROM loans l "
        "JOIN books b ON b.id = l.book_id "
        "JOIN members m ON m.id = l.member_id "
        "WHERE l.return_date IS NULL AND "
    )
    for r in _rows(base + "l.due_date < ?" + who_loan + " ORDER BY l.due_date", (t,) + extra):
        days = (today - date.fromisoformat(r["due_date"])).days
        late_msgs.append(f"⚠ LATE: '{r['title']}' by {r['member']} "
                         f"(due {r['due_date']}, {days} day{'s' if days != 1 else ''} late)")
    for r in _rows(base + "l.due_date >= ? AND l.due_date <= ?" + who_loan + " ORDER BY l.due_date",
                   (t, s) + extra):
        left = (date.fromisoformat(r["due_date"]) - today).days
        when = "today" if left == 0 else f"in {left} day{'s' if left != 1 else ''}"
        soon_msgs.append(f"⏰ DUE SOON: '{r['title']}' by {r['member']} (due {r['due_date']}, {when})")
    for r in _rows(
        "SELECT b.title, m.name AS member FROM reservations r "
        "JOIN books b ON b.id = r.book_id "
        "JOIN members m ON m.id = r.member_id "
        "WHERE r.status IN ('pending', 'available') AND b.available > 0" + who_res,
        extra,
    ):
        avail_msgs.append(f"✅ AVAILABLE: '{r['title']}' is back in stock for {r['member']}")

    alerts = late_msgs + soon_msgs + avail_msgs
    if not alerts:
        return []
    summary = (f"📋 {len(late_msgs)} late, {len(soon_msgs)} due soon, "
               f"{len(avail_msgs)} reservation(s) available")
    return [summary] + alerts


# ------------------------------------------------ 4. Predictive analysis
def predict_demand(months: int = 6) -> list:
    """Per category: loans this month (`recent`), change vs last month
    (`growth`), 3-month weighted moving average (`moving_avg`) and a forecast
    for next month (`forecast`) = average of a linear trend (numpy.polyfit)
    and the weighted moving average. Sorted by highest forecast."""
    loans = pd.DataFrame(_rows(
        "SELECT b.category AS category, strftime('%Y-%m', l.loan_date) AS month "
        "FROM loans l JOIN books b ON b.id = l.book_id"
    ))
    if loans.empty:
        return []

    n_months = max(months, 3)
    window = [str(p) for p in pd.period_range(end=pd.Period(date.today(), "M"),
                                              periods=n_months, freq="M")]
    table = (
        loans.groupby(["month", "category"]).size().unstack(fill_value=0)
        .reindex(window, fill_value=0)
    )

    x = np.arange(len(window))
    weights = np.array([1, 2, 3])                      # newest month counts most
    result = []
    for cat in table.columns:
        s = table[cat].to_numpy(dtype=float)
        recent, previous = int(s[-1]), int(s[-2])
        wma = float(np.dot(s[-3:], weights) / weights.sum())
        slope, intercept = np.polyfit(x, s, 1)
        trend_next = float(slope * len(window) + intercept)
        forecast = max(0.0, (trend_next + wma) / 2)
        result.append({
            "category": cat,
            "recent": recent,
            "growth": recent - previous,
            "moving_avg": round(wma, 2),
            "forecast": round(forecast, 2),
        })
    result.sort(key=lambda d: (-d["forecast"], -d["growth"], d["category"]))
    return result
"""
Temporary integration test file.
When Student B delivers their final code, replace this file entirely.
"""
from difflib import SequenceMatcher
from collections import Counter
from database import get_connection


def fuzzy_search_books(query: str, threshold: float = 0.55) -> list:
    """Simplified fuzzy search returning Book objects."""
    from models import Book
    q = query.lower().strip()
    if not q:
        return []
    with get_connection() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM books")]
    
    scored = []
    for r in rows:
        haystacks = [r["title"].lower(), r["author"].lower(), r["isbn"].lower(), r["category"].lower()]
        best = max(SequenceMatcher(None, q, h).ratio() for h in haystacks)
        if any(q in h for h in haystacks):
            best = max(best, 0.9)
        if best >= threshold:
            scored.append((best, Book(**r)))
            
    scored.sort(key=lambda t: t[0], reverse=True)
    return [b for _, b in scored]


def recommend_for_member(member_id: int, limit: int = 5) -> list:
    """Simplified recommendation engine based on past categories."""
    from models import Book
    with get_connection() as c:
        history = c.execute("""
            SELECT b.category FROM loans l 
            JOIN books b ON b.id=l.book_id
            WHERE l.member_id=?""", (member_id,)).fetchall()
        if not history:
            return []
        
        prefs = Counter(r["category"] for r in history)
        borrowed_ids = {r[0] for r in c.execute("SELECT book_id FROM loans WHERE member_id=?", (member_id,))}
        candidates = [dict(r) for r in c.execute("SELECT * FROM books")]
        
    ranked = []
    for b in candidates:
        if b["id"] in borrowed_ids or b["available"] <= 0:
            continue
        score = prefs.get(b["category"], 0)
        if score > 0:
            ranked.append((score, Book(**b)))
            
    ranked.sort(key=lambda t: t[0], reverse=True)
    return [b for _, b in ranked[:limit]]


def get_alerts() -> list:
    """Simplified alerts for late loans and newly available reserved books."""
    alerts = []
    with get_connection() as c:
        # Late returns
        for r in c.execute("""
            SELECT b.title, m.name, l.due_date FROM loans l
            JOIN books b ON b.id=l.book_id JOIN members m ON m.id=l.member_id
            WHERE l.return_date IS NULL AND l.due_date < date('now')"""):
            alerts.append(f"⚠ LATE: '{r['title']}' by {r['name']} (due {r['due_date']})")
            
        # Due soon
        for r in c.execute("""
            SELECT b.title, m.name, l.due_date FROM loans l
            JOIN books b ON b.id=l.book_id JOIN members m ON m.id=l.member_id
            WHERE l.return_date IS NULL
              AND l.due_date >= date('now')
              AND l.due_date <= date('now','+2 day')"""):
            alerts.append(f"⏰ DUE SOON: '{r['title']}' for {r['name']} (due {r['due_date']})")
            
        # Reserved books now available
        for r in c.execute("""
            SELECT DISTINCT b.title, m.name FROM reservations r
            JOIN books b ON b.id=r.book_id JOIN members m ON m.id=r.member_id
            WHERE r.status='pending' AND b.available > 0"""):
            alerts.append(f"✅ AVAILABLE: '{r['title']}' reserved by {r['name']} is now in stock")
    return alerts


def predict_demand(months: int = 6) -> list:
    """Simplified predictive analysis."""
    with get_connection() as c:
        rows = [dict(r) for r in c.execute("""
            SELECT b.category, strftime('%Y-%m', l.loan_date) AS month, COUNT(*) AS n
            FROM loans l JOIN books b ON b.id=l.book_id
            GROUP BY b.category, month ORDER BY month""")]
    if not rows:
        return []
    months_seen = sorted({r["month"] for r in rows})
    recent, previous = months_seen[-1], months_seen[0]
    by_cat = {}
    for r in rows:
        by_cat.setdefault(r["category"], {"recent": 0, "previous": 0})
        if r["month"] == recent: by_cat[r["category"]]["recent"] += r["n"]
        if r["month"] == previous: by_cat[r["category"]]["previous"] += r["n"]
        
    result = [{"category": k, "recent": v["recent"], "growth": v["recent"] - v["previous"]} for k, v in by_cat.items()]
    result.sort(key=lambda x: (x["recent"], x["growth"]), reverse=True)
    return result
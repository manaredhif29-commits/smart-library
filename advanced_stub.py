"""
STUDENT B IMPLEMENTATION BOUNDARY.
DO NOT IMPLEMENT THESE FUNCTIONS IN STUDENT A'S SCOPE.

Student A calls these functions from the UI. 
Student B will replace this file with the real implementations.
"""


def fuzzy_search_books(query: str, threshold: float = 0.55) -> list:
    """
    Return a list of Book objects matching `query` approximately.
    Student B will implement this using fuzzy matching (e.g., difflib).
    Until then: return empty list.
    """
    return []


def recommend_for_member(member_id: int, limit: int = 5) -> list:
    """
    Return a list of recommended Book objects for a specific member.
    Student B will implement this based on loan history and categories.
    Until then: return empty list.
    """
    return []


def get_alerts() -> list[str]:
    """
    Return a list of alert strings (e.g., "Late return: Dune by Ali").
    Student B will implement this by checking overdue loans and available reservations.
    Until then: return empty list.
    """
    return []


def predict_demand(months: int = 6) -> list[dict]:
    """
    Return category demand predictions.
    Student B will implement this using simple trend analysis.
    Until then: return empty list.
    """
    return []
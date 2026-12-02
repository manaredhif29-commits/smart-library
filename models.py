from __future__ import annotations
from dataclasses import dataclass
from datetime import date


@dataclass
class Book:
    id: int | None
    title: str
    author: str
    isbn: str
    category: str
    year: int
    quantity: int
    available: int

    @property
    def borrowed(self) -> int:
        """Calculate how many copies are currently out on loan."""
        return self.quantity - self.available

    def is_available(self) -> bool:
        """Check if at least one copy is available to borrow."""
        return self.available > 0


@dataclass
class Member:
    id: int | None
    name: str
    email: str
    phone: str
    address: str
    joined: str = str(date.today())  # Defaults to today's date


@dataclass
class Loan:
    id: int | None
    book_id: int
    member_id: int
    loan_date: str
    due_date: str
    return_date: str | None = None
    penalty: float = 0.0

    def is_late(self) -> bool:
        """Check if the loan is currently overdue (not returned and past due date)."""
        if self.return_date is not None:
            return False  # Already returned, so it can't be late
        return self.due_date < str(date.today())


@dataclass
class Reservation:
    id: int | None
    book_id: int
    member_id: int
    reserved_on: str
    status: str = "pending"
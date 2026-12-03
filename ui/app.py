import tkinter as tk
from tkinter import ttk
from services import LibraryService
from ui import (books_tab, members_tab, loans_tab, reservations_tab, history_tab,
                dashboard_tab, users_tab, member_space_tab)

# Which tabs each role can see
ROLE_TABS = {
    "admin": ["Dashboard", "Books", "Members", "Loans", "Reservations", "History", "Users"],
    "librarian": ["Dashboard", "Books", "Members", "Loans", "Reservations", "History"],
    "member": ["Catalogue", "My Space"],
}


class App(tk.Tk):
    def __init__(self, user, service=None):
        super().__init__()
        self.user = user
        self.service = service or LibraryService()
        self.logged_out = False
        role = user["role"]

        self.title(f"Smart Library Management System - {user['username']} ({role})")
        self.geometry("1150x750")

        # Top bar: who is signed in + log out
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(8, 0))
        ttk.Label(bar, text=f"Signed in as {user['username']}   |   role: {role.title()}",
                  font=("Arial", 10, "bold")).pack(side="left")
        ttk.Button(bar, text="Log out", command=self.logout).pack(side="right")

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tabs = {}

        nb, svc = self.nb, self.service
        # Only the administrator can edit books and members; the others just consult them.
        can_edit = role == "admin"
        builders = {
            "Dashboard": lambda: dashboard_tab.build(nb, svc),
            "Books": lambda: books_tab.build(nb, svc, readonly=not can_edit),
            "Members": lambda: members_tab.build(nb, svc, readonly=not can_edit),
            "Loans": lambda: loans_tab.build(nb, svc),
            "Reservations": lambda: reservations_tab.build(nb, svc),
            "History": lambda: history_tab.build(nb, svc),
            "Users": lambda: users_tab.build(nb, svc, user),
            "Catalogue": lambda: books_tab.build(nb, svc, readonly=True),
            "My Space": lambda: member_space_tab.build(nb, svc, user),
        }
        for name in ROLE_TABS[role]:
            frame = builders[name]()
            self.tabs[name] = frame
            self.nb.add(frame, text=f" {name} ")

        self.nb.bind("<<NotebookTabChanged>>", self._on_tab_change)

    def _on_tab_change(self, event):
        """When user clicks a tab, call its refresh() method to load latest DB data."""
        tab_id = self.nb.select()
        text = self.nb.tab(tab_id, "text").strip()
        frame = self.tabs.get(text)
        if frame is not None and hasattr(frame, "refresh"):
            frame.refresh()

    def logout(self):
        self.logged_out = True
        self.destroy()
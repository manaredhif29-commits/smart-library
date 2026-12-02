from ui import books_tab, members_tab, loans_tab, reservations_tab, history_tab, dashboard_tab
import tkinter as tk
from tkinter import ttk
from services import LibraryService

# We will create these tab files in the upcoming steps.
# For now, we use simple placeholder frames so the app runs.
class PlaceholderFrame(ttk.Frame):
    def __init__(self, parent, title):
        super().__init__(parent)
        ttk.Label(self, text=f"{title} Tab (Coming Soon)", font=("Arial", 16)).pack(pady=50)
    def refresh(self):
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Library Management System")
        self.geometry("1150x750")
        self.service = LibraryService()

        # Create the Notebook (Tab container)
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)

        # Dictionary to hold our tabs
        self.tabs = {}

        # Create tabs
        # We will replace these Placeholders with real imports in the next steps
        tab_names = ["Dashboard", "Books", "Members", "Loans", "Reservations", "History"]
        
        for name in tab_names:
            # Using placeholder for now
            frame = PlaceholderFrame(self.nb, name)
            self.tabs[name] = frame
            self.nb.add(frame, text=f" {name} ")

        # Bind tab change event to trigger refresh
        self.nb.bind("<<NotebookTabChanged>>", self._on_tab_change)

    def _on_tab_change(self, event):
        """When user clicks a tab, call its refresh() method to load latest DB data."""
        selected_tab_id = self.nb.select()
        selected_tab_text = self.nb.tab(selected_tab_id, "text").strip()
        
        if selected_tab_text in self.tabs:
            frame = self.tabs[selected_tab_text]
            if hasattr(frame, "refresh"):
                frame.refresh()

if __name__ == "__main__":
    # If someone runs ui/app.py directly, start the app
    app = App()
    app.mainloop()
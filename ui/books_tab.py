from advanced import fuzzy_search_books
import tkinter as tk
from tkinter import ttk, messagebox
from models import Book
from advanced_stub import fuzzy_search_books  # Student B's boundary


def build(nb, service):
    """Builds the Books tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. SEARCH ROW
    # ==========================================
    top = ttk.Frame(frame)
    top.pack(fill="x", padx=6, pady=6)
    
    ttk.Label(top, text="Search:").pack(side="left", padx=4)
    q_var = tk.StringVar()
    ttk.Entry(top, textvariable=q_var, width=35).pack(side="left", padx=4)
    
    smart_var = tk.BooleanVar(value=True)
    ttk.Checkbutton(top, text="Smart (fuzzy)", variable=smart_var).pack(side="left", padx=4)
    
    ttk.Button(top, text="Search", command=lambda: refresh()).pack(side="left", padx=4)
    ttk.Button(top, text="Clear", command=lambda: (q_var.set(""), refresh())).pack(side="left")

    # ==========================================
    # 2. TREEVIEW (Table)
    # ==========================================
    cols = ("id", "title", "author", "isbn", "category", "year", "qty", "avail")
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=12)
    
    widths = (40, 200, 150, 120, 120, 60, 60, 60)
    for c, w in zip(cols, widths):
        tree.heading(c, text=c.title())
        tree.column(c, width=w, anchor="center" if c in ["id", "year", "qty", "avail"] else "w")
    
    tree.pack(fill="both", expand=True, padx=6, pady=4)

    # ==========================================
    # 3. FORM (Add / Edit)
    # ==========================================
    form = ttk.LabelFrame(frame, text="Book Details")
    form.pack(fill="x", padx=6, pady=6)
    
    fields = ["title", "author", "isbn", "category", "year", "quantity"]
    vars_ = {f: tk.StringVar() for f in fields}
    
    for i, f in enumerate(fields):
        ttk.Label(form, text=f.title()).grid(row=i // 3, column=(i % 3) * 2, padx=6, pady=6, sticky="e")
        ttk.Entry(form, textvariable=vars_[f], width=25).grid(row=i // 3, column=(i % 3) * 2 + 1, padx=6, pady=6)

    selected = {"id": None}

    def load_selected(event=None):
        sel = tree.selection()
        if not sel:
            return
        row = tree.item(sel[0], "values")
        selected["id"] = int(row[0])
        for i, f in enumerate(fields):
            vars_[f].set(row[i + 1])

    tree.bind("<<TreeviewSelect>>", load_selected)

    def clear_form():
        selected["id"] = None
        for v in vars_.values():
            v.set("")
        tree.selection_remove(tree.selection())

    def save_book():
        try:
            b = Book(
                id=selected["id"],
                title=vars_["title"].get().strip(),
                author=vars_["author"].get().strip(),
                isbn=vars_["isbn"].get().strip(),
                category=vars_["category"].get().strip(),
                year=int(vars_["year"].get() or 0),
                quantity=int(vars_["quantity"].get() or 0),
                available=0, # Will be recomputed by service
            )
            if not (b.title and b.author and b.isbn and b.category):
                raise ValueError("Title, Author, ISBN, and Category are required.")
            if b.quantity < 1:
                raise ValueError("Quantity must be at least 1.")
                
            if b.id:
                service.update_book(b)
            else:
                service.add_book(b)
                
            clear_form()
            refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_book():
        if not selected["id"]:
            messagebox.showwarning("Warning", "Please select a book to delete.")
            return
            
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this book?\nThis will also delete its loans and reservations."):
            service.delete_book(selected["id"])
            clear_form()
            refresh()

    # Buttons
    btns = ttk.Frame(form)
    btns.grid(row=3, column=0, columnspan=6, pady=8)
    ttk.Button(btns, text="Save / Update", command=save_book).pack(side="left", padx=4)
    ttk.Button(btns, text="Delete", command=delete_book).pack(side="left", padx=4)
    ttk.Button(btns, text="Clear Form", command=clear_form).pack(side="left", padx=4)

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        tree.delete(*tree.get_children())
        query = q_var.get().strip()
        
        if query and smart_var.get():
            # Call Student B's fuzzy search
            results = fuzzy_search_books(query)
            books = results
        else:
            # Standard list or simple filter
            books = service.list_books()
            if query:
                # Simple exact match filter as fallback
                query_lower = query.lower()
                books = [b for b in books if 
                         query_lower in b.title.lower() or 
                         query_lower in b.author.lower() or 
                         query_lower in b.isbn.lower() or 
                         query_lower in b.category.lower()]

        for b in books:
            tree.insert("", "end", values=(
                b.id, b.title, b.author, b.isbn, b.category, b.year, b.quantity, b.available
            ))

    frame.refresh = refresh
    refresh()
    return frame
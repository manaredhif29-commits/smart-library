import tkinter as tk
from tkinter import ttk, messagebox
from models import Book
from advanced import fuzzy_search_books, did_you_mean  # Student B's smart search
import covers  # colors + generated cover pictures


def build(nb, service, readonly=False):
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
    def clear_all():
        q_var.set("")
        cat_cb.set("All"); avail_cb.set("All"); sort_cb.set("Default"); desc_var.set(False)
        refresh()

    ttk.Button(top, text="Clear", command=clear_all).pack(side="left")

    # Filters and sorting
    filt = ttk.Frame(frame)
    filt.pack(fill="x", padx=6, pady=(0, 4))
    ttk.Label(filt, text="Category:").pack(side="left", padx=4)
    cat_cb = ttk.Combobox(filt, width=16, state="readonly", values=["All"])
    cat_cb.set("All")
    cat_cb.pack(side="left", padx=4)
    ttk.Label(filt, text="Availability:").pack(side="left", padx=4)
    avail_cb = ttk.Combobox(filt, width=14, state="readonly",
                            values=["All", "Available", "Unavailable"])
    avail_cb.set("All")
    avail_cb.pack(side="left", padx=4)
    ttk.Label(filt, text="Sort by:").pack(side="left", padx=4)
    SORTS = {"Title": "title", "Author": "author", "Category": "category",
             "Year": "year", "Availability": "available", "Quantity": "quantity"}
    sort_cb = ttk.Combobox(filt, width=14, state="readonly", values=["Default"] + list(SORTS))
    sort_cb.set("Default")
    sort_cb.pack(side="left", padx=4)
    desc_var = tk.BooleanVar(value=False)
    ttk.Checkbutton(filt, text="Descending", variable=desc_var,
                    command=lambda: refresh()).pack(side="left", padx=4)
    for cb in (cat_cb, avail_cb, sort_cb):
        cb.bind("<<ComboboxSelected>>", lambda e: refresh())

    # "Did you mean ...?" hint, clickable
    suggestion = {"text": None}
    hint = ttk.Label(top, text="", foreground="#1565C0", cursor="hand2")
    hint.pack(side="left", padx=10)

    def apply_suggestion(event=None):
        if suggestion["text"]:
            q_var.set(suggestion["text"])
            refresh()

    hint.bind("<Button-1>", apply_suggestion)

    # ==========================================
    # 2. TABLE (left) + COVER PREVIEW (right)
    # ==========================================
    mid = ttk.Frame(frame)
    mid.pack(fill="both", expand=True, padx=6, pady=4)

    cols = ("id", "title", "author", "isbn", "category", "year", "qty", "avail")
    tree = ttk.Treeview(mid, columns=cols, show="headings", height=12)

    widths = (40, 200, 150, 120, 120, 60, 60, 60)
    HEADER_SORT = {"title": "Title", "author": "Author", "category": "Category",
                   "year": "Year", "qty": "Quantity", "avail": "Availability"}

    def sort_by_header(col):
        name = HEADER_SORT.get(col)
        if not name:
            return
        if sort_cb.get() == name:
            desc_var.set(not desc_var.get())       # same column again: reverse
        else:
            sort_cb.set(name); desc_var.set(False)
        refresh()

    for c, w in zip(cols, widths):
        tree.heading(c, text=c.title(), command=lambda col=c: sort_by_header(col))
        tree.column(c, width=w, anchor="center" if c in ["id", "year", "qty", "avail"] else "w")
    tree.pack(side="left", fill="both", expand=True)

    side = ttk.LabelFrame(mid, text="Cover")
    side.pack(side="right", fill="y", padx=(8, 0))
    cover_lbl = ttk.Label(side, text="Select a book", anchor="center", width=22)
    cover_lbl.pack(padx=8, pady=8)

    def show_cover(title=None, author=None, category=None):
        if title is None:
            cover_lbl.configure(image="", text="Select a book")
            cover_lbl.image = None
            return
        photo = covers.cover_photo(title, author, category)
        cover_lbl.configure(image=photo, text="")
        cover_lbl.image = photo  # keep a reference or Tkinter drops the picture

    # Row colors: one soft color per category, bold red text when out of stock
    known = {b.category for b in service.list_books()}
    tag_names = {}

    def tag_for(category):
        if category not in tag_names:
            tag = "cat_" + str(len(tag_names))
            tree.tag_configure(tag, background=covers.color_for(category)[1])
            tag_names[category] = tag
        return tag_names[category]

    for cat in known:
        tag_for(cat)
    tree.tag_configure("out", foreground="#B71C1C")

    # ==========================================
    # 3. FORM (Add / Edit)
    # ==========================================
    form = ttk.LabelFrame(frame, text="Book Details")
    if not readonly:          # only the administrator can edit books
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
        show_cover(row[1], row[2], row[4])

    tree.bind("<<TreeviewSelect>>", load_selected)

    def clear_form():
        selected["id"] = None
        for v in vars_.values():
            v.set("")
        tree.selection_remove(tree.selection())
        show_cover()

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
                available=0,  # Will be recomputed by service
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

        suggestion["text"] = None
        hint.configure(text="")
        if query and smart_var.get():
            books = fuzzy_search_books(query)  # Student B's fuzzy search
            if not books:
                guess = did_you_mean(query)
                if guess:
                    suggestion["text"] = guess
                    hint.configure(text=f'No results. Did you mean "{guess}"?  (click)')
                else:
                    hint.configure(text="No results found.")
        else:
            books = service.list_books()
            if query:
                q = query.lower()
                books = [b for b in books if
                         q in b.title.lower() or q in b.author.lower() or
                         q in b.isbn.lower() or q in b.category.lower()]

        # filters
        cats = sorted({b.category for b in service.list_books()})
        cat_cb["values"] = ["All"] + cats
        if cat_cb.get() not in cat_cb["values"]:
            cat_cb.set("All")
        if cat_cb.get() != "All":
            books = [b for b in books if b.category == cat_cb.get()]
        if avail_cb.get() == "Available":
            books = [b for b in books if b.available > 0]
        elif avail_cb.get() == "Unavailable":
            books = [b for b in books if b.available <= 0]

        # sorting (a smart search keeps its best-match order unless a sort is chosen)
        attr = SORTS.get(sort_cb.get())
        if attr:
            books = sorted(books, key=lambda b: (str(getattr(b, attr)).lower()
                                                 if attr in ("title", "author", "category")
                                                 else getattr(b, attr)),
                           reverse=desc_var.get())
        elif not (query and smart_var.get()):
            books = sorted(books, key=lambda b: b.title.lower())

        for b in books:
            tags = (tag_for(b.category),)
            if b.available <= 0:
                tags += ("out",)
            tree.insert("", "end", tags=tags, values=(
                b.id, b.title, b.author, b.isbn, b.category, b.year, b.quantity, b.available
            ))

    frame.refresh = refresh
    refresh()
    return frame
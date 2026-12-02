import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date


def build(nb, service):
    """Builds the Loans tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. NEW LOAN FORM (Top)
    # ==========================================
    top = ttk.LabelFrame(frame, text="Create New Loan")
    top.pack(fill="x", padx=6, pady=6)
    
    # Book Selection
    ttk.Label(top, text="Book (Available Only):").grid(row=0, column=0, padx=6, pady=6, sticky="e")
    book_cb = ttk.Combobox(top, width=40, state="readonly")
    book_cb.grid(row=0, column=1, padx=6, pady=6)
    
    # Member Selection
    ttk.Label(top, text="Member:").grid(row=0, column=2, padx=6, pady=6, sticky="e")
    mem_cb = ttk.Combobox(top, width=30, state="readonly")
    mem_cb.grid(row=0, column=3, padx=6, pady=6)
    
    # Days (Default 14)
    ttk.Label(top, text="Days:").grid(row=0, column=4, padx=6, pady=6, sticky="e")
    days_var = tk.StringVar(value="14")
    ttk.Entry(top, textvariable=days_var, width=5).grid(row=0, column=5, padx=6, pady=6)

    # Dictionaries to map Combobox text to Database IDs
    books_map = {}
    members_map = {}

    def reload_choices():
        """Fetches latest available books and members from DB."""
        nonlocal books_map, members_map
        
        # Only show books with available > 0
        books = [b for b in service.list_books() if b.available > 0]
        books_map = {f"{b.title} (Avail: {b.available})": b.id for b in books}
        book_cb["values"] = list(books_map.keys())
        if not books: book_cb.set("")
        
        members = service.list_members()
        members_map = {m.name: m.id for m in members}
        mem_cb["values"] = list(members_map.keys())
        if not members: mem_cb.set("")

    def create_loan():
        try:
            bid = books_map.get(book_cb.get())
            mid = members_map.get(mem_cb.get())
            
            if not bid:
                raise ValueError("Please select an available book.")
            if not mid:
                raise ValueError("Please select a member.")
                
            days = int(days_var.get())
            if days < 1:
                raise ValueError("Days must be greater than 0.")
                
            due_date = service.create_loan(bid, mid, days)
            messagebox.showinfo("Success", f"Loan created successfully!\nDue date: {due_date}")
            
            # Refresh table and choices
            reload_choices()
            refresh()
            
        except Exception as e:
            messagebox.showerror("Error", str(e))

    ttk.Button(top, text="Create Loan", command=create_loan).grid(row=0, column=6, padx=10, pady=6)

    # ==========================================
    # 2. ACTIVE LOANS TABLE (Bottom)
    # ==========================================
    cols = ("id", "book", "member", "loan_date", "due_date", "late")
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=15)
    
    widths = (40, 250, 180, 100, 100, 80)
    for c, w in zip(cols, widths):
        tree.heading(c, text=c.title())
        tree.column(c, width=w, anchor="center" if c != "book" else "w")
        
    tree.pack(fill="both", expand=True, padx=6, pady=6)

    # ==========================================
    # 3. ACTIONS (Return Button)
    # ==========================================
    bottom = ttk.Frame(frame)
    bottom.pack(fill="x", padx=6, pady=6)
    
    def register_return():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Please select a loan from the table to return.")
            return
            
        loan_id = int(tree.item(sel[0], "values")[0])
        
        if messagebox.askyesno("Confirm", "Are you sure you want to register this return?"):
            try:
                penalty = service.return_loan(loan_id)
                if penalty > 0:
                    messagebox.showwarning("Late Return", f"Book returned late.\nPenalty applied: {penalty:.2f}")
                else:
                    messagebox.showinfo("Success", "Book returned on time. No penalty.")
                
                reload_choices()
                refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    ttk.Button(bottom, text="Register Return (Selected)", command=register_return).pack(side="left", padx=4)
    ttk.Label(bottom, text="* Late loans are highlighted in red", foreground="red").pack(side="right", padx=4)

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        # Reload choices every time the tab is opened (crucial for availability)
        reload_choices()
        
        tree.delete(*tree.get_children())
        today = str(date.today())
        
        loans = service.active_loans()
        for l in loans:
            is_late = "YES" if l["due_date"] < today else ""
            
            # Insert into tree
            item = tree.insert("", "end", values=(
                l["id"], l["title"], l["member_name"], 
                l["loan_date"], l["due_date"], is_late
            ))
            
            # Highlight late rows with a tag
            if is_late:
                tree.item(item, tags=("late",))
                
        # Configure the tag color
        tree.tag_configure("late", background="#ffcccc")

    frame.refresh = refresh
    refresh()
    return frame
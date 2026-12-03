import tkinter as tk
from tkinter import ttk, messagebox


def build(nb, service):
    """Builds the Reservations tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. NEW RESERVATION FORM (Top)
    # ==========================================
    top = ttk.LabelFrame(frame, text="Reserve an Unavailable Book")
    top.pack(fill="x", padx=6, pady=6)
    
    # Book Selection (Only show books with 0 availability)
    ttk.Label(top, text="Book (Out of Stock):").grid(row=0, column=0, padx=6, pady=6, sticky="e")
    book_cb = ttk.Combobox(top, width=40, state="readonly")
    book_cb.grid(row=0, column=1, padx=6, pady=6)
    
    # Member Selection
    ttk.Label(top, text="Member:").grid(row=0, column=2, padx=6, pady=6, sticky="e")
    mem_cb = ttk.Combobox(top, width=30, state="readonly")
    mem_cb.grid(row=0, column=3, padx=6, pady=6)

    # Dictionaries to map Combobox text to Database IDs
    books_map = {}
    members_map = {}

    def reload_choices():
        """Fetches only unavailable books and all members from DB."""
        nonlocal books_map, members_map
        
        # Only show books with available <= 0
        books = [b for b in service.list_books() if b.available <= 0]
        books_map = {f"{b.title} (by {b.author})": b.id for b in books}
        book_cb["values"] = list(books_map.keys())
        if not books: book_cb.set("")
        
        members = service.list_members()
        members_map = {m.name: m.id for m in members}
        mem_cb["values"] = list(members_map.keys())
        if not members: mem_cb.set("")

    def create_reservation():
        try:
            bid = books_map.get(book_cb.get())
            mid = members_map.get(mem_cb.get())
            
            if not bid:
                raise ValueError("Please select an out-of-stock book.")
            if not mid:
                raise ValueError("Please select a member.")
                
            # service.reserve will raise ValueError if book is actually available
            service.reserve(bid, mid)
            messagebox.showinfo("Success", "Book reserved successfully!")
            
            reload_choices()
            refresh()
            
        except Exception as e:
            messagebox.showerror("Error", str(e))

    ttk.Button(top, text="Reserve Book", command=create_reservation).grid(row=0, column=4, padx=10, pady=6)

    # ==========================================
    # 2. RESERVATIONS TABLE (Bottom)
    # ==========================================
    cols = ("id", "book", "member", "reserved_on", "status")
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=15)
    
    widths = (40, 250, 180, 120, 120)
    for c, w in zip(cols, widths):
        tree.heading(c, text=c.title().replace("_", " "))
        tree.column(c, width=w, anchor="center" if c != "book" else "w")
        
    tree.pack(fill="both", expand=True, padx=6, pady=6)
    
    # Color tags for statuses
    tree.tag_configure("fulfilled", background="#d4edda") # Green
    tree.tag_configure("cancelled", foreground="#999999") # Grey text
    tree.tag_configure("available", background="#FFF9C4") # Yellow: book is ready for pickup

    # ==========================================
    # 3. ACTIONS (Cancel Button)
    # ==========================================
    bottom = ttk.Frame(frame)
    bottom.pack(fill="x", padx=6, pady=6)
    
    def cancel_reservation():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Please select a reservation to cancel.")
            return
            
        values = tree.item(sel[0], "values")
        res_id = int(values[0])
        status = str(values[4]).lower()

        if status not in ("pending", "available"):
            messagebox.showwarning("Warning", "You can only cancel pending or available reservations.")
            return
            
        if messagebox.askyesno("Confirm", "Are you sure you want to cancel this reservation?"):
            try:
                service.cancel_reservation(res_id)
                refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    ttk.Button(bottom, text="Cancel Selected Reservation", command=cancel_reservation).pack(side="left", padx=4)

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        reload_choices()
        tree.delete(*tree.get_children())
        
        reservations = service.list_reservations()
        for r in reservations:
            item = tree.insert("", "end", values=(
                r["id"], r["title"], r["member_name"], 
                r["reserved_on"], r["status"].title()
            ))
            
            # Apply color tags based on status
            if r["status"] == "fulfilled":
                tree.item(item, tags=("fulfilled",))
            elif r["status"] == "cancelled":
                tree.item(item, tags=("cancelled",))
            elif r["status"] == "available":
                tree.item(item, tags=("available",))

    frame.refresh = refresh
    refresh()
    return frame
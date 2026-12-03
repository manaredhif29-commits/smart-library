import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import exports

def build(nb, service):
    """Builds the History tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. FILTER ROW (Top)
    # ==========================================
    top = ttk.LabelFrame(frame, text="Filter Operations")
    top.pack(fill="x", padx=6, pady=6)
    
    # Operation Type
    ttk.Label(top, text="Type:").grid(row=0, column=0, padx=6, pady=6, sticky="e")
    type_var = tk.StringVar(value="All")
    type_cb = ttk.Combobox(top, textvariable=type_var, width=15, state="readonly")
    type_cb["values"] = ["All", "loan", "return", "reservation", "cancel", "book_add", "book_update", "book_delete", "member_add", "member_delete"]
    type_cb.grid(row=0, column=1, padx=6, pady=6)
    
    # Start Date
    ttk.Label(top, text="Start Date (YYYY-MM-DD):").grid(row=0, column=2, padx=6, pady=6, sticky="e")
    start_var = tk.StringVar()
    ttk.Entry(top, textvariable=start_var, width=12).grid(row=0, column=3, padx=6, pady=6)
    
    # End Date
    ttk.Label(top, text="End Date (YYYY-MM-DD):").grid(row=0, column=4, padx=6, pady=6, sticky="e")
    end_var = tk.StringVar()
    ttk.Entry(top, textvariable=end_var, width=12).grid(row=0, column=5, padx=6, pady=6)
    
    # Member and book filters
    ttk.Label(top, text="Member:").grid(row=1, column=0, padx=6, pady=6, sticky="e")
    member_cb = ttk.Combobox(top, width=22, state="readonly")
    member_cb.grid(row=1, column=1, padx=6, pady=6)
    ttk.Label(top, text="Book:").grid(row=1, column=2, padx=6, pady=6, sticky="e")
    book_cb = ttk.Combobox(top, width=30, state="readonly")
    book_cb.grid(row=1, column=3, columnspan=2, padx=6, pady=6, sticky="w")

    members_map, books_map = {}, {}

    def reload_filters():
        """Fill the member/book lists (keeps the current choice if it still exists)."""
        members_map.clear(); books_map.clear()
        members_map.update({m.name: m.id for m in service.list_members()})
        books_map.update({b.title: b.id for b in service.list_books()})
        member_cb["values"] = ["All"] + sorted(members_map)
        book_cb["values"] = ["All"] + sorted(books_map)
        if member_cb.get() not in member_cb["values"]: member_cb.set("All")
        if book_cb.get() not in book_cb["values"]: book_cb.set("All")

    def reset_filters():
        type_var.set("All"); start_var.set(""); end_var.set("")
        member_cb.set("All"); book_cb.set("All")
        refresh()

    # Filter Buttons
    ttk.Button(top, text="Apply Filter", command=lambda: refresh()).grid(row=0, column=6, padx=10, pady=6)
    ttk.Button(top, text="Reset", command=reset_filters).grid(row=1, column=6, padx=10, pady=6)

    # ==========================================
    # 2. TABLE
    # ==========================================
    cols = ("id", "timestamp", "type", "book", "member", "detail")
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=15)

    widths = (40, 130, 100, 180, 130, 330)
    for c, w in zip(cols, widths):
        tree.heading(c, text=c.title().replace("_", " "))
        tree.column(c, width=w, anchor="center" if c != "detail" else "w")
        
    tree.pack(fill="both", expand=True, padx=6, pady=6)

    # ==========================================
    # 3. EXPORT BUTTONS (Bottom)
    # ==========================================
    bottom = ttk.Frame(frame)
    bottom.pack(fill="x", padx=6, pady=6)
    
    # Store current rows for export
    current_data = {"rows": []}

    def do_export_csv():
        if not current_data["rows"]:
            messagebox.showwarning("Warning", "No data to export.")
            return
            
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            title="Save History as CSV"
        )
        if path:
            success = exports.export_csv(current_data["rows"], path)
            if success:
                messagebox.showinfo("Success", f"Exported to {path}")

    def do_export_pdf():
        if not current_data["rows"]:
            messagebox.showwarning("Warning", "No data to export.")
            return
            
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            title="Save History as PDF"
        )
        if path:
            success = exports.export_pdf(current_data["rows"], path, "Library Operations History")
            if success:
                messagebox.showinfo("Success", f"Exported to {path}")

    ttk.Button(bottom, text="Export CSV", command=do_export_csv).pack(side="left", padx=4)
    ttk.Button(bottom, text="Export PDF", command=do_export_pdf).pack(side="left", padx=4)

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        tree.delete(*tree.get_children())
        reload_filters()

        op = type_var.get()
        start = start_var.get().strip() or None
        end = end_var.get().strip() or None
        member_id = members_map.get(member_cb.get())   # None when "All"
        book_id = books_map.get(book_cb.get())

        # Call the service
        rows = service.history(op_type=op, start=start, end=end,
                               member_id=member_id, book_id=book_id)
        current_data["rows"] = rows
        
        for r in rows:
            tree.insert("", "end", values=(
                r["id"], r["ts"], r["op_type"],
                r["book_title"] or "-", r["member_name"] or "-", r["detail"]
            ))

    frame.refresh = refresh
    refresh()
    return frame
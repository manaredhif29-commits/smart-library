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
    
    # Filter Button
    ttk.Button(top, text="Apply Filter", command=lambda: refresh()).grid(row=0, column=6, padx=10, pady=6)

    # ==========================================
    # 2. TABLE
    # ==========================================
    cols = ("id", "timestamp", "type", "book_id", "member_id", "detail")
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=15)
    
    widths = (40, 130, 100, 60, 70, 400)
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
        
        op = type_var.get()
        start = start_var.get().strip() or None
        end = end_var.get().strip() or None
        
        # Call the service
        rows = service.history(op_type=op, start=start, end=end)
        current_data["rows"] = rows
        
        for r in rows:
            tree.insert("", "end", values=(
                r["id"], r["ts"], r["op_type"], 
                r["book_id"] or "-", r["member_id"] or "-", r["detail"]
            ))

    frame.refresh = refresh
    refresh()
    return frame
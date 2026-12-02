import tkinter as tk
from tkinter import ttk, messagebox
from models import Member
from datetime import date


def build(nb, service):
    """Builds the Members tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. SEARCH ROW
    # ==========================================
    top = ttk.Frame(frame)
    top.pack(fill="x", padx=6, pady=6)
    
    ttk.Label(top, text="Search by Name:").pack(side="left", padx=4)
    q_var = tk.StringVar()
    ttk.Entry(top, textvariable=q_var, width=30).pack(side="left", padx=4)
    ttk.Button(top, text="Search", command=lambda: refresh()).pack(side="left", padx=4)
    ttk.Button(top, text="Clear", command=lambda: (q_var.set(""), refresh())).pack(side="left")

    # ==========================================
    # 2. TREEVIEW (Table)
    # ==========================================
    cols = ("id", "name", "email", "phone", "address", "joined")
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=12)
    
    widths = (40, 200, 200, 120, 250, 100)
    for c, w in zip(cols, widths):
        tree.heading(c, text=c.title())
        tree.column(c, width=w, anchor="center" if c in ["id", "joined"] else "w")
    
    tree.pack(fill="both", expand=True, padx=6, pady=4)

    # ==========================================
    # 3. FORM (Add / Edit)
    # ==========================================
    form = ttk.LabelFrame(frame, text="Member Details")
    form.pack(fill="x", padx=6, pady=6)
    
    fields = ["name", "email", "phone", "address"]
    vars_ = {f: tk.StringVar() for f in fields}
    
    for i, f in enumerate(fields):
        ttk.Label(form, text=f.title()).grid(row=i // 2, column=(i % 2) * 2, padx=6, pady=6, sticky="e")
        ttk.Entry(form, textvariable=vars_[f], width=35).grid(row=i // 2, column=(i % 2) * 2 + 1, padx=6, pady=6)

    selected = {"id": None, "joined": None}

    def load_selected(event=None):
        sel = tree.selection()
        if not sel:
            return
        row = tree.item(sel[0], "values")
        selected["id"] = int(row[0])
        selected["joined"] = row[5]
        for i, f in enumerate(fields):
            vars_[f].set(row[i + 1])

    tree.bind("<<TreeviewSelect>>", load_selected)

    def clear_form():
        selected["id"] = None
        selected["joined"] = None
        for v in vars_.values():
            v.set("")
        tree.selection_remove(tree.selection())

    def save_member():
        try:
            m = Member(
                id=selected["id"],
                name=vars_["name"].get().strip(),
                email=vars_["email"].get().strip(),
                phone=vars_["phone"].get().strip(),
                address=vars_["address"].get().strip(),
                joined=selected["joined"] or str(date.today()),
            )
            if not m.name:
                raise ValueError("Name is required.")
                
            if m.id:
                service.update_member(m)
            else:
                service.add_member(m)
                
            clear_form()
            refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_member():
        if not selected["id"]:
            messagebox.showwarning("Warning", "Please select a member to delete.")
            return
            
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this member?\nThis will also delete their loans and reservations."):
            service.delete_member(selected["id"])
            clear_form()
            refresh()

    def show_history():
        if not selected["id"]:
            messagebox.showwarning("Warning", "Please select a member first.")
            return
            
        # Create a popup window
        top = tk.Toplevel(frame)
        top.title(f"Loan History - {vars_['name'].get()}")
        top.geometry("700x400")
        
        cols = ("book", "loan_date", "due_date", "returned", "penalty")
        tv = ttk.Treeview(top, columns=cols, show="headings")
        for c, w in zip(cols, (250, 100, 100, 100, 80)):
            tv.heading(c, text=c.title().replace("_", " "))
            tv.column(c, width=w, anchor="center")
        tv.pack(fill="both", expand=True, padx=10, pady=10)
        
        loans = service.member_loans(selected["id"])
        if not loans:
            ttk.Label(top, text="No loans found for this member.").pack(pady=10)
            
        for l in loans:
            tv.insert("", "end", values=(
                l["title"], 
                l["loan_date"], 
                l["due_date"],
                l["return_date"] or "Still Borrowed", 
                f"{l['penalty']:.2f}"
            ))

    # Buttons
    btns = ttk.Frame(form)
    btns.grid(row=3, column=0, columnspan=4, pady=8)
    ttk.Button(btns, text="Save / Update", command=save_member).pack(side="left", padx=4)
    ttk.Button(btns, text="Delete", command=delete_member).pack(side="left", padx=4)
    ttk.Button(btns, text="View History", command=show_history).pack(side="left", padx=4)
    ttk.Button(btns, text="Clear Form", command=clear_form).pack(side="left", padx=4)

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        tree.delete(*tree.get_children())
        query = q_var.get().strip().lower()
        
        members = service.list_members()
        if query:
            members = [m for m in members if query in m.name.lower()]

        for m in members:
            tree.insert("", "end", values=(
                m.id, m.name, m.email, m.phone, m.address, m.joined
            ))

    frame.refresh = refresh
    refresh()
    return frame
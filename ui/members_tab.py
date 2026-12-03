import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from models import Member
from datetime import date
from advanced import recommend_for_member  # Student B's recommendations
import covers
import exports


def build(nb, service, readonly=False):
    """Builds the Members tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. SEARCH ROW
    # ==========================================
    top = ttk.Frame(frame)
    top.pack(fill="x", padx=6, pady=6)
    
    ttk.Label(top, text="Search by name or ID (e.g. 3 or ADH-0003):").pack(side="left", padx=4)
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
        entry = ttk.Entry(form, textvariable=vars_[f], width=35)
        entry.grid(row=i // 2, column=(i % 2) * 2 + 1, padx=6, pady=6)
        if readonly:          # librarians can look at members but not edit them
            entry.configure(state="readonly")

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

    def export_statement():
        if not selected["id"]:
            messagebox.showwarning("Warning", "Please select a member first.")
            return
        name = vars_["name"].get()
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")],
            initialfile=f"statement_{name.replace(' ', '_')}.pdf",
            title="Save loan statement")
        if not path:
            return
        member = {"id": selected["id"], "name": name,
                  "email": vars_["email"].get()}
        try:
            exports.export_member_statement(member, service.member_loans(selected["id"]), path)
            messagebox.showinfo("Success", f"Statement saved to {path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def show_recommendations():
        if not selected["id"]:
            messagebox.showwarning("Warning", "Please select a member first.")
            return

        recs = recommend_for_member(selected["id"], 6)
        win = tk.Toplevel(frame)
        win.title(f"Recommended for {vars_['name'].get()}")

        if not recs:
            ttk.Label(win, padding=25, justify="center",
                      text="No recommendations yet.\nThis member has no loan history, "
                           "or has already borrowed every available book they might like."
                      ).pack()
            return

        ttk.Label(win, text="Books you may like, based on this member's loan history",
                  font=("Arial", 11, "bold")).pack(padx=12, pady=(12, 0))
        row = ttk.Frame(win)
        row.pack(padx=10, pady=10)
        for b in recs:
            cell = ttk.Frame(row)
            cell.pack(side="left", padx=6, anchor="n")
            photo = covers.cover_photo(b.title, b.author, b.category, (110, 155))
            pic = ttk.Label(cell, image=photo)
            pic.image = photo  # keep a reference or Tkinter drops the picture
            pic.pack()
            ttk.Label(cell, text=b.title, wraplength=110, justify="center",
                      font=("Arial", 9, "bold")).pack()
            ttk.Label(cell, text=f"{b.author}\n{b.category}  |  {b.available} available",
                      wraplength=110, justify="center", foreground="#555555").pack()

    # Buttons
    btns = ttk.Frame(form)
    btns.grid(row=3, column=0, columnspan=4, pady=8)
    if not readonly:
        ttk.Button(btns, text="Save / Update", command=save_member).pack(side="left", padx=4)
        ttk.Button(btns, text="Delete", command=delete_member).pack(side="left", padx=4)
    ttk.Button(btns, text="View History", command=show_history).pack(side="left", padx=4)
    ttk.Button(btns, text="Recommendations", command=show_recommendations).pack(side="left", padx=4)
    ttk.Button(btns, text="Statement (PDF)", command=export_statement).pack(side="left", padx=4)
    if not readonly:
        ttk.Button(btns, text="Clear Form", command=clear_form).pack(side="left", padx=4)

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        tree.delete(*tree.get_children())
        query = q_var.get().strip().lower()
        
        members = service.search_members(query)   # by name or identifier

        for m in members:
            tree.insert("", "end", values=(
                m.id, m.name, m.email, m.phone, m.address, m.joined
            ))

    frame.refresh = refresh
    refresh()
    return frame
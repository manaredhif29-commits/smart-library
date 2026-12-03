import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from advanced import get_alerts, recommend_for_member  # Student B's features
import covers


def build(nb, service, user):
    """The member's own space: alerts, loans, reservations and recommendations."""
    frame = ttk.Frame(nb)
    member_id = user.get("member_id")

    if not member_id:
        ttk.Label(frame, padding=40, justify="center", font=("Arial", 12),
                  text="Your account is not linked to a member profile yet.\n"
                       "Please ask an administrator to link it.").pack()
        frame.refresh = lambda: None
        return frame

    ttk.Label(frame, text=f"Welcome, {user.get('member_name') or user['username']}",
              font=("Arial", 14, "bold")).pack(anchor="w", padx=10, pady=(8, 2))

    # ---- my alerts ----
    alerts_text = tk.Text(frame, height=3, relief="flat", state="disabled", cursor="arrow")
    alerts_text.pack(fill="x", padx=10, pady=2)
    alerts_text.tag_configure("late", foreground="#C62828")
    alerts_text.tag_configure("soon", foreground="#EF6C00")
    alerts_text.tag_configure("avail", foreground="#2E7D32")
    alerts_text.tag_configure("ok", foreground="#2E7D32")

    # ---- my loans ----
    loans_box = ttk.LabelFrame(frame, text="My loans")
    loans_box.pack(fill="x", padx=10, pady=4)
    lcols = ("book", "loan_date", "due_date", "returned", "status", "penalty")
    loans_tree = ttk.Treeview(loans_box, columns=lcols, show="headings", height=4)
    for c, w in zip(lcols, (300, 100, 100, 100, 90, 70)):
        loans_tree.heading(c, text=c.title().replace("_", " "))
        loans_tree.column(c, width=w, anchor="w" if c == "book" else "center")
    loans_tree.pack(fill="x", padx=5, pady=5)
    loans_tree.tag_configure("late", background="#FFCDD2")

    # ---- my reservations ----
    res_box = ttk.LabelFrame(frame, text="My reservations")
    res_box.pack(fill="x", padx=10, pady=4)
    rcols = ("id", "book", "reserved_on", "status")
    res_tree = ttk.Treeview(res_box, columns=rcols, show="headings", height=3)
    for c, w in zip(rcols, (40, 300, 110, 100)):
        res_tree.heading(c, text=c.title().replace("_", " "))
        res_tree.column(c, width=w, anchor="w" if c == "book" else "center")
    res_tree.pack(fill="x", padx=5, pady=5)
    res_tree.tag_configure("available", background="#FFF9C4")
    res_tree.tag_configure("cancelled", foreground="#999999")

    actions = ttk.Frame(res_box)
    actions.pack(fill="x", padx=5, pady=(0, 6))
    ttk.Label(actions, text="Reserve an unavailable book:").pack(side="left", padx=4)
    book_cb = ttk.Combobox(actions, width=40, state="readonly")
    book_cb.pack(side="left", padx=4)
    books_map = {}

    def reserve():
        bid = books_map.get(book_cb.get())
        if not bid:
            messagebox.showwarning("Warning", "Please choose a book.")
            return
        try:
            service.reserve(bid, member_id)
            messagebox.showinfo("Success", "Book reserved.")
            refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def cancel():
        sel = res_tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Please select one of your reservations.")
            return
        values = res_tree.item(sel[0], "values")
        if str(values[3]).lower() not in ("pending", "available"):
            messagebox.showwarning("Warning", "Only pending or available reservations can be cancelled.")
            return
        if messagebox.askyesno("Confirm", "Cancel this reservation?"):
            service.cancel_reservation(int(values[0]))
            refresh()

    ttk.Button(actions, text="Reserve", command=reserve).pack(side="left", padx=4)
    ttk.Button(actions, text="Cancel selected reservation", command=cancel).pack(side="left", padx=4)

    # ---- recommendations ----
    rec_box = ttk.LabelFrame(frame, text="Recommended for me")
    rec_box.pack(fill="both", expand=True, padx=10, pady=4)
    rec_row = ttk.Frame(rec_box)
    rec_row.pack(padx=5, pady=5, anchor="w")

    def show_alerts():
        alerts_text.configure(state="normal")
        alerts_text.delete("1.0", "end")
        alerts = get_alerts(member_id)
        if not alerts:
            alerts_text.insert("end", "No alerts - everything is on time.", "ok")
        for a in alerts[1:]:   # skip the summary line, it is only useful for librarians
            tag = "late" if a.startswith("⚠") else "soon" if a.startswith("⏰") else "avail"
            alerts_text.insert("end", a + "\n", tag)
        alerts_text.configure(state="disabled")

    def show_recommendations():
        for w in rec_row.winfo_children():
            w.destroy()
        recs = recommend_for_member(member_id, 5)
        if not recs:
            ttk.Label(rec_row, foreground="#777777",
                      text="No recommendations yet - borrow a few books first.").pack()
        for b in recs:
            cell = ttk.Frame(rec_row)
            cell.pack(side="left", padx=6, anchor="n")
            photo = covers.cover_photo(b.title, b.author, b.category, (90, 127))
            pic = ttk.Label(cell, image=photo)
            pic.image = photo  # keep a reference or Tkinter drops the picture
            pic.pack()
            ttk.Label(cell, text=b.title, wraplength=100, justify="center",
                      font=("Arial", 8, "bold")).pack()

    def refresh():
        today = str(date.today())
        show_alerts()

        loans_tree.delete(*loans_tree.get_children())
        for l in service.member_loans(member_id):
            if l["return_date"]:
                status, tags = "Returned", ()
            elif l["due_date"] < today:
                status, tags = "LATE", ("late",)
            else:
                status, tags = "On loan", ()
            loans_tree.insert("", "end", tags=tags, values=(
                l["title"], l["loan_date"], l["due_date"], l["return_date"] or "-",
                status, f"{l['penalty']:.2f}"))

        res_tree.delete(*res_tree.get_children())
        for r in service.member_reservations(member_id):
            tags = (r["status"],) if r["status"] in ("available", "cancelled") else ()
            res_tree.insert("", "end", tags=tags, values=(
                r["id"], r["title"], r["reserved_on"], r["status"].title()))

        books_map.clear()
        books_map.update({f"{b.title} (by {b.author})": b.id
                          for b in service.list_books() if b.available <= 0})
        book_cb["values"] = list(books_map)
        if book_cb.get() not in books_map:
            book_cb.set("")

        show_recommendations()

    frame.refresh = refresh
    refresh()
    return frame

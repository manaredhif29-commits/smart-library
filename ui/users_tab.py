import tkinter as tk
from tkinter import ttk, messagebox

ROLES = ["admin", "librarian", "member"]


def build(nb, service, current_user):
    """Administrator only: manage the accounts that can sign in."""
    frame = ttk.Frame(nb)

    # ---- table ----
    cols = ("id", "username", "role", "member")
    tree = ttk.Treeview(frame, columns=cols, show="headings", height=12)
    for c, w in zip(cols, (40, 200, 120, 260)):
        tree.heading(c, text=c.title())
        tree.column(c, width=w, anchor="center" if c in ("id", "role") else "w")
    tree.pack(fill="both", expand=True, padx=6, pady=6)

    # ---- form ----
    form = ttk.LabelFrame(frame, text="Account")
    form.pack(fill="x", padx=6, pady=6)

    user_var, pass_var = tk.StringVar(), tk.StringVar()
    ttk.Label(form, text="Username").grid(row=0, column=0, padx=6, pady=6, sticky="e")
    ttk.Entry(form, textvariable=user_var, width=22).grid(row=0, column=1, padx=6, pady=6)
    ttk.Label(form, text="Password").grid(row=0, column=2, padx=6, pady=6, sticky="e")
    ttk.Entry(form, textvariable=pass_var, show="*", width=22).grid(row=0, column=3, padx=6, pady=6)

    ttk.Label(form, text="Role").grid(row=1, column=0, padx=6, pady=6, sticky="e")
    role_cb = ttk.Combobox(form, values=ROLES, state="readonly", width=19)
    role_cb.set("librarian")
    role_cb.grid(row=1, column=1, padx=6, pady=6)
    ttk.Label(form, text="Member profile").grid(row=1, column=2, padx=6, pady=6, sticky="e")
    member_cb = ttk.Combobox(form, state="readonly", width=19)
    member_cb.grid(row=1, column=3, padx=6, pady=6)
    ttk.Label(form, foreground="#777777",
              text="(Member profile is only used for the 'member' role)").grid(
        row=1, column=4, padx=6, sticky="w")

    members_map = {}

    def reload_members():
        members_map.clear()
        members_map.update({m.name: m.id for m in service.list_members()})
        member_cb["values"] = ["(none)"] + list(members_map)
        if member_cb.get() not in member_cb["values"]:
            member_cb.set("(none)")

    def selected_id():
        sel = tree.selection()
        return int(tree.item(sel[0], "values")[0]) if sel else None

    def add_user():
        try:
            service.add_user(user_var.get(), pass_var.get(), role_cb.get(),
                             members_map.get(member_cb.get()))
            user_var.set(""); pass_var.set("")
            refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def delete_user():
        uid = selected_id()
        if uid is None:
            messagebox.showwarning("Warning", "Please select an account first.")
            return
        if messagebox.askyesno("Confirm", "Delete this account?"):
            try:
                service.delete_user(uid, current_user["id"])
                refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def change_password():
        uid = selected_id()
        if uid is None:
            messagebox.showwarning("Warning", "Please select an account first.")
            return
        try:
            service.set_password(uid, pass_var.get())
            pass_var.set("")
            messagebox.showinfo("Success", "Password changed.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    btns = ttk.Frame(form)
    btns.grid(row=2, column=0, columnspan=5, pady=8)
    ttk.Button(btns, text="Add account", command=add_user).pack(side="left", padx=4)
    ttk.Button(btns, text="Set password for selected", command=change_password).pack(side="left", padx=4)
    ttk.Button(btns, text="Delete selected", command=delete_user).pack(side="left", padx=4)

    def refresh():
        reload_members()
        tree.delete(*tree.get_children())
        for u in service.list_users():
            tree.insert("", "end", values=(u["id"], u["username"], u["role"], u["member_name"] or "-"))

    frame.refresh = refresh
    refresh()
    return frame

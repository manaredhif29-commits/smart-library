import tkinter as tk
from tkinter import ttk


def ask_login(service):
    """Show the login window.
    Returns the user (dict with id, username, role, member_id...) or None if the window is closed."""
    result = {"user": None}

    root = tk.Tk()
    root.title("Smart Library - Sign in")
    root.geometry("400x360")
    root.resizable(False, False)

    ttk.Label(root, text="Smart Library", font=("Arial", 22, "bold")).pack(pady=(28, 2))
    ttk.Label(root, text="Please sign in to continue", foreground="#555555").pack(pady=(0, 16))

    form = ttk.Frame(root)
    form.pack()
    user_var, pass_var = tk.StringVar(), tk.StringVar()

    ttk.Label(form, text="Username").grid(row=0, column=0, sticky="e", padx=6, pady=6)
    user_entry = ttk.Entry(form, textvariable=user_var, width=24)
    user_entry.grid(row=0, column=1, padx=6, pady=6)
    ttk.Label(form, text="Password").grid(row=1, column=0, sticky="e", padx=6, pady=6)
    pass_entry = ttk.Entry(form, textvariable=pass_var, show="*", width=24)
    pass_entry.grid(row=1, column=1, padx=6, pady=6)

    error = ttk.Label(root, text="", foreground="#C62828")
    error.pack(pady=(8, 4))

    def submit(event=None):
        user = service.authenticate(user_var.get(), pass_var.get())
        if user:
            result["user"] = user
            root.destroy()
        else:
            error.configure(text="Wrong username or password.")
            pass_var.set("")
            pass_entry.focus_set()

    ttk.Button(root, text="Sign in", command=submit).pack(pady=6)

    ttk.Label(root, justify="center", foreground="#777777", font=("Arial", 9),
              text="Demo accounts:\nadmin / admin123    biblio / biblio123    membre / membre123"
              ).pack(side="bottom", pady=14)

    root.bind("<Return>", submit)
    user_entry.focus_set()
    root.mainloop()
    return result["user"]

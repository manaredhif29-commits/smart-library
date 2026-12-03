from database import init_db
from services import LibraryService
from ui.login import ask_login
from ui.app import App


def main():
    # 1. Ensure DB tables exist, and the 3 demo accounts
    print("Initializing database...")
    init_db()
    service = LibraryService()
    service.ensure_default_users()

    # 2. Login, then launch the GUI for that role (log out comes back to the login window)
    while True:
        user = ask_login(service)
        if user is None:          # login window closed
            break
        print(f"Launching UI for {user['username']} ({user['role']})...")
        app = App(user, service)
        app.mainloop()
        if not app.logged_out:    # window closed without "Log out"
            break


if __name__ == "__main__":
    main()
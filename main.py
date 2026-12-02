import tkinter as tk
from database import init_db
from ui.app import App

def main():
    # 1. Ensure DB tables exist
    print("Initializing database...")
    init_db()
    
    # 2. Launch GUI
    print("Launching UI...")
    app = App()
    app.mainloop()

if __name__ == "__main__":
    main()
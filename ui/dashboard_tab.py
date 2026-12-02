from advanced import get_alerts
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")  # Ensure Matplotlib works with Tkinter
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


def build(nb, service):
    """Builds the Dashboard tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. KPI CARDS (Top)
    # ==========================================
    kpi_frame = ttk.Frame(frame)
    kpi_frame.pack(fill="x", padx=10, pady=10)

    # Dictionary to hold label variables so we can update them later
    kpis = {
        "total_books": tk.StringVar(value="0"),
        "available": tk.StringVar(value="0"),
        "borrowed": tk.StringVar(value="0"),
        "members": tk.StringVar(value="0"),
        "active_loans": tk.StringVar(value="0"),
        "late_loans": tk.StringVar(value="0"),
    }

    # Helper to create a styled card
    def create_card(parent, title, var, col):
        card = tk.Frame(parent, bg="#f0f0f0", relief="groove", borderwidth=2)
        card.grid(row=0, column=col, padx=5, pady=5, sticky="nsew")
        parent.columnconfigure(col, weight=1)  # Make all columns equal width
        
        tk.Label(card, text=title, bg="#f0f0f0", font=("Arial", 10, "bold"), fg="#333333").pack(pady=(10, 0))
        tk.Label(card, textvariable=var, bg="#f0f0f0", font=("Arial", 24, "bold"), fg="#005a9c").pack(pady=(0, 10))

    create_card(kpi_frame, "Total Books", kpis["total_books"], 0)
    create_card(kpi_frame, "Available", kpis["available"], 1)
    create_card(kpi_frame, "Borrowed", kpis["borrowed"], 2)
    create_card(kpi_frame, "Members", kpis["members"], 3)
    create_card(kpi_frame, "Active Loans", kpis["active_loans"], 4)
    create_card(kpi_frame, "Late Loans", kpis["late_loans"], 5)
    # ==========================================
    # 1.5 ALERTS AREA (Middle-Top)
    # ==========================================
    alerts_container = ttk.LabelFrame(frame, text="System Alerts")
    alerts_container.pack(fill="x", padx=10, pady=5)
    # ==========================================
    # 2. CHARTS AREA (Middle)
    # ==========================================
    charts_frame = ttk.Frame(frame)
    charts_frame.pack(fill="both", expand=True, padx=10, pady=5)

    # We create a dedicated container for the charts so we can easily clear it on refresh
    chart_container = ttk.Frame(charts_frame)
    chart_container.pack(fill="both", expand=True)

    # ==========================================
    # 3. TOP 5 BOOKS (Bottom)
    # ==========================================
    bottom_frame = ttk.LabelFrame(frame, text="Top 5 Most Borrowed Books")
    bottom_frame.pack(fill="x", padx=10, pady=10)

    cols = ("title", "times")
    tree = ttk.Treeview(bottom_frame, columns=cols, show="headings", height=5)
    tree.heading("title", text="Book Title")
    tree.heading("times", text="Times Borrowed")
    tree.column("title", width=400)
    tree.column("times", width=120, anchor="center")
    tree.pack(fill="x", padx=5, pady=5)

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        # 1. Update KPIs
        stats = service.stats()
        for key, var in kpis.items():
            var.set(str(stats.get(key, 0)))

        # 2. Update Top 5 Table
        tree.delete(*tree.get_children())
        top = service.top_books(5)
        for b in top:
            tree.insert("", "end", values=(b["title"], b["times"]))

        # 3. Redraw Charts
        # First, clear the old charts to prevent stacking/memory leaks
        for widget in chart_container.winfo_children():
            widget.destroy()

        fig = Figure(figsize=(10, 3.5), dpi=100)
        
        # --- Chart A: Loans by Month (Bar Chart) ---
        ax1 = fig.add_subplot(121)
        monthly_data = service.loans_by_month()
        if monthly_data:
            months = [r["month"] for r in monthly_data]
            counts = [r["count"] for r in monthly_data]
            ax1.bar(months, counts, color="#4CAF50")
            ax1.set_title("Loans by Month")
            ax1.set_ylabel("Number of Loans")
            # Rotate x-labels so they don't overlap
            ax1.tick_params(axis='x', rotation=45)
        else:
            ax1.text(0.5, 0.5, "No loan data yet", ha='center', va='center')
            ax1.set_title("Loans by Month")

        # --- Chart B: Loans by Category (Pie Chart) ---
        ax2 = fig.add_subplot(122)
        cat_data = service.loans_by_category()
        if cat_data:
            labels = [r["category"] for r in cat_data]
            sizes = [r["count"] for r in cat_data]
            ax2.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
            ax2.set_title("Loans by Category")
        else:
            ax2.text(0.5, 0.5, "No category data yet", ha='center', va='center')
            ax2.set_title("Loans by Category")

        fig.tight_layout()

        # Embed the figure into the Tkinter frame
        canvas = FigureCanvasTkAgg(fig, master=chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        
     # ==========================================
        # 4. ADD ALERTS (Student B's boundary)
        # ==========================================
        for widget in alerts_container.winfo_children():
            widget.destroy()
            
        alerts = get_alerts()
        if alerts:
            alert_text = "\n".join(alerts)
            tk.Label(alerts_container, text=alert_text, fg="red", justify="left").pack()

    frame.refresh = refresh
    refresh()
    return frame
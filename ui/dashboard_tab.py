import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")  # Ensure Matplotlib works with Tkinter
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from advanced import get_alerts, predict_demand  # Student B's features
import covers


def build(nb, service):
    """Builds the Dashboard tab and returns the frame."""
    frame = ttk.Frame(nb)

    # ==========================================
    # 1. KPI CARDS (Top)
    # ==========================================
    kpi_frame = ttk.Frame(frame)
    kpi_frame.pack(fill="x", padx=10, pady=10)

    kpis = {
        "total_books": tk.StringVar(value="0"),
        "available": tk.StringVar(value="0"),
        "borrowed": tk.StringVar(value="0"),
        "members": tk.StringVar(value="0"),
        "active_loans": tk.StringVar(value="0"),
        "late_loans": tk.StringVar(value="0"),
    }

    def create_card(parent, title, var, col, color="#005a9c"):
        card = tk.Frame(parent, bg="#f0f0f0", relief="groove", borderwidth=2)
        card.grid(row=0, column=col, padx=5, pady=5, sticky="nsew")
        parent.columnconfigure(col, weight=1)
        tk.Label(card, text=title, bg="#f0f0f0", font=("Arial", 10, "bold"), fg="#333333").pack(pady=(10, 0))
        tk.Label(card, textvariable=var, bg="#f0f0f0", font=("Arial", 24, "bold"), fg=color).pack(pady=(0, 10))

    create_card(kpi_frame, "Total Books", kpis["total_books"], 0)
    create_card(kpi_frame, "Available", kpis["available"], 1, "#2E7D32")
    create_card(kpi_frame, "Borrowed", kpis["borrowed"], 2, "#EF6C00")
    create_card(kpi_frame, "Members", kpis["members"], 3)
    create_card(kpi_frame, "Active Loans", kpis["active_loans"], 4)
    create_card(kpi_frame, "Late Loans", kpis["late_loans"], 5, "#C62828")

    # ==========================================
    # 2. CHARTS AREA (Middle)
    # ==========================================
    charts_frame = ttk.Frame(frame)
    charts_frame.pack(fill="both", expand=True, padx=10, pady=5)
    chart_container = ttk.Frame(charts_frame)
    chart_container.pack(fill="both", expand=True)

    # ==========================================
    # 3. BOTTOM ROW: Top 5 books (left) + Alerts (right)
    # ==========================================
    bottom_frame = ttk.Frame(frame)
    bottom_frame.pack(fill="x", padx=10, pady=10)

    top_box = ttk.LabelFrame(bottom_frame, text="Top 5 Most Borrowed Books")
    top_box.pack(side="left", fill="both", expand=True, padx=(0, 5))

    cols = ("title", "times")
    tree = ttk.Treeview(top_box, columns=cols, show="headings", height=6)
    tree.heading("title", text="Book Title")
    tree.heading("times", text="Times Borrowed")
    tree.column("title", width=260)
    tree.column("times", width=100, anchor="center")
    tree.pack(fill="x", padx=5, pady=5)

    alert_box = ttk.LabelFrame(bottom_frame, text="Alerts")
    alert_box.pack(side="left", fill="both", expand=True, padx=(5, 0))

    alerts_text = tk.Text(alert_box, height=8, width=70, wrap="word",
                          relief="flat", state="disabled", cursor="arrow")
    alerts_scroll = ttk.Scrollbar(alert_box, command=alerts_text.yview)
    alerts_text.configure(yscrollcommand=alerts_scroll.set)
    alerts_scroll.pack(side="right", fill="y")
    alerts_text.pack(side="left", fill="both", expand=True, padx=5, pady=5)
    alerts_text.tag_configure("summary", font=("Arial", 10, "bold"), spacing3=4)
    alerts_text.tag_configure("late", foreground="#C62828")
    alerts_text.tag_configure("soon", foreground="#EF6C00")
    alerts_text.tag_configure("avail", foreground="#2E7D32")
    alerts_text.tag_configure("ok", foreground="#2E7D32", font=("Arial", 10, "bold"))

    def show_alerts():
        alerts_text.configure(state="normal")
        alerts_text.delete("1.0", "end")
        alerts = get_alerts()
        if not alerts:
            alerts_text.insert("end", "No alerts - everything is on time.", "ok")
        for a in alerts:
            if a.startswith("⚠"):      # late
                tag = "late"
            elif a.startswith("⏰"):    # due soon
                tag = "soon"
            elif a.startswith("✅"):    # reservation available
                tag = "avail"
            else:                           # summary line
                tag = "summary"
            alerts_text.insert("end", a + "\n", tag)
        alerts_text.configure(state="disabled")

    # ==========================================
    # 4. REFRESH LOGIC
    # ==========================================
    def refresh():
        # KPIs
        stats = service.stats()
        for key, var in kpis.items():
            var.set(str(stats.get(key, 0)))

        # Top 5 table
        tree.delete(*tree.get_children())
        for b in service.top_books(5):
            tree.insert("", "end", values=(b["title"], b["times"]))

        # Charts
        for widget in chart_container.winfo_children():
            widget.destroy()

        fig = Figure(figsize=(11, 3.4), dpi=100)

        # Chart A: loans by month
        ax1 = fig.add_subplot(131)
        ax1.set_title("Loans by Month", fontsize=10)
        monthly = service.loans_by_month()
        if monthly:
            ax1.bar([r["month"] for r in monthly], [r["count"] for r in monthly], color="#4CAF50")
            ax1.set_ylabel("Loans")
            ax1.tick_params(axis="x", rotation=60, labelsize=7)
        else:
            ax1.text(0.5, 0.5, "No loan data yet", ha="center", va="center")

        # Chart B: loans by category (same colors as the Books tab)
        ax2 = fig.add_subplot(132)
        ax2.set_title("Loans by Category", fontsize=10)
        cat_data = service.loans_by_category()
        if cat_data:
            labels = [r["category"] for r in cat_data]
            ax2.pie([r["count"] for r in cat_data], labels=labels, autopct="%1.0f%%",
                    startangle=90, textprops={"fontsize": 7},
                    colors=[covers.color_for(c)[0] for c in labels])
        else:
            ax2.text(0.5, 0.5, "No category data yet", ha="center", va="center")

        # Chart C: demand forecast for next month (Student B's predict_demand)
        ax3 = fig.add_subplot(133)
        ax3.set_title("Forecast: next month", fontsize=10)
        forecast = predict_demand()[:6]
        if forecast:
            forecast = forecast[::-1]  # biggest bar on top
            names = [d["category"] for d in forecast]
            ax3.barh(names, [d["forecast"] for d in forecast],
                     color=[covers.color_for(n)[0] for n in names])
            ax3.set_xlabel("Expected loans", fontsize=8)
            ax3.tick_params(axis="y", labelsize=8)
        else:
            ax3.text(0.5, 0.5, "Not enough data", ha="center", va="center")

        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

        # Alerts (Student B)
        show_alerts()

    frame.refresh = refresh
    refresh()
    return frame
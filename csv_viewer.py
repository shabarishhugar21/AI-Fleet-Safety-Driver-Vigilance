import csv
import os
import tkinter as tk
from tkinter import messagebox, ttk


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "driver_alert_history.csv")


class AlertHistoryViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("Driver Safety Alert History")
        self.root.geometry("850x500")
        self.root.configure(bg="#101820")

        tk.Label(
            root,
            text="AI FLEET SAFETY - ALERT HISTORY",
            font=("Segoe UI", 18, "bold"),
            bg="#101820",
            fg="#00D4FF",
        ).pack(pady=15)

        columns = ("Date", "Time", "Alert Type", "Status")
        self.table = ttk.Treeview(root, columns=columns, show="headings", height=15)
        for column in columns:
            self.table.heading(column, text=column)
            self.table.column(column, width=190, anchor="center")
        self.table.pack(fill="both", expand=True, padx=15, pady=10)

        tk.Button(
            root,
            text="REFRESH ALERTS",
            font=("Segoe UI", 12, "bold"),
            bg="#00A86B",
            fg="white",
            relief="flat",
            padx=12,
            pady=8,
            command=self.load_alerts,
        ).pack(pady=12)
        self.load_alerts()

    def load_alerts(self):
        for row in self.table.get_children():
            self.table.delete(row)

        if not os.path.exists(CSV_FILE):
            messagebox.showwarning(
                "File Missing",
                "Start the monitoring system to create the alert history.",
            )
            return

        try:
            with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
                for row in csv.DictReader(file):
                    self.table.insert(
                        "",
                        "end",
                        values=(
                            row.get("Date", ""),
                            row.get("Time", ""),
                            row.get("Alert Type", ""),
                            row.get("Status", ""),
                        ),
                    )
        except (OSError, csv.Error) as error:
            messagebox.showerror("Error", str(error))


if __name__ == "__main__":
    window = tk.Tk()
    AlertHistoryViewer(window)
    window.mainloop()

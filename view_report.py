import csv
import os
from collections import Counter

import matplotlib.pyplot as plt


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "driver_alert_history.csv")


def main():
    alert_types = Counter()
    if not os.path.exists(CSV_FILE):
        print("No alert history found.")
        print("Run the dashboard and start camera monitoring first.")
        return

    with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            event = row.get("Alert Type", "").strip()
            if event:
                alert_types[event] += 1

    if not alert_types:
        print("No alerts recorded yet.")
        return

    labels = list(alert_types.keys())
    values = list(alert_types.values())

    print("\n========== DRIVER SAFETY REPORT ==========")
    print("Total Alerts:", sum(values))
    for label, value in alert_types.items():
        print(f"{label}: {value}")

    plt.figure(figsize=(9, 5))
    plt.bar(labels, values, color=["#ef4444", "#f59e0b", "#3b82f6"])
    plt.title("Driver Alert Statistics")
    plt.xlabel("Alert Type")
    plt.ylabel("Number of Alerts")
    plt.xticks(rotation=20)
    plt.tight_layout()
    bar_file = os.path.join(BASE_DIR, "driver_alert_bar_chart.png")
    plt.savefig(bar_file)

    plt.figure(figsize=(7, 7))
    plt.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)
    plt.title("Driver Alert Distribution")
    pie_file = os.path.join(BASE_DIR, "driver_alert_pie_chart.png")
    plt.savefig(pie_file)
    plt.show()

    print("Charts saved:")
    print(bar_file)
    print(pie_file)


if __name__ == "__main__":
    main()

def generate_pdf_report():
    try:
        result = subprocess.run(
            [sys.executable, "pdf_report.py"],
            capture_output=True,
            text=True
        )

        pdf_path = os.path.abspath("Fleet_Safety_Report.pdf")

        if result.returncode == 0 and os.path.exists(pdf_path):
            webbrowser.open(pdf_path)
            messagebox.showinfo(
                "Success",
                "PDF Safety Report generated successfully!"
            )
        else:
            messagebox.showerror(
                "Error",
                result.stderr or result.stdout or "PDF generation failed."
            )

    except Exception as error:
        messagebox.showerror("Error", str(error))


import csv
import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

# File locations
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_FOLDER, "driver_alert_history.csv")
PDF_FILE = os.path.join(BASE_FOLDER, "Fleet_Safety_Report.pdf")


def generate_report():

    try:
        # Count alerts
        counts = {
            "Drowsiness": 0,
            "Yawning": 0,
            "Driver Distraction": 0
        }

        alerts = []

        # Read CSV file
        if os.path.exists(CSV_FILE):
            with open(CSV_FILE, "r", newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)

                for row in reader:
                    alert_type = row.get("Alert Type", "").strip()

                    alerts.append(row)

                    if alert_type in counts:
                        counts[alert_type] += 1

        # Create PDF
        pdf = SimpleDocTemplate(
            PDF_FILE,
            pagesize=A4
        )

        styles = getSampleStyleSheet()
        content = []

        content.append(
            Paragraph("AI-POWERED FLEET SAFETY REPORT", styles["Title"])
        )

        content.append(Spacer(1, 15))

        content.append(
            Paragraph(
                "Generated: " + datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                styles["Normal"]
            )
        )

        content.append(Spacer(1, 20))

        content.append(
            Paragraph("1. ALERT SUMMARY", styles["Heading2"])
        )

        summary = [
            ["Alert Type", "Total"],
            ["Drowsiness", str(counts["Drowsiness"])],
            ["Yawning", str(counts["Yawning"])],
            ["Driver Distraction", str(counts["Driver Distraction"])],
            ["TOTAL ALERTS", str(len(alerts))]
        ]

        summary_table = Table(summary, colWidths=[250, 120])

        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ("ALIGN", (1, 1), (-1, -1), "CENTER"),
            ("PADDING", (0, 0), (-1, -1), 8)
        ]))

        content.append(summary_table)
        content.append(Spacer(1, 25))

        content.append(
            Paragraph("2. RECENT ALERT HISTORY", styles["Heading2"])
        )

        history = [["Date", "Time", "Alert Type"]]

        for row in alerts[-20:]:
            history.append([
                row.get("Date", ""),
                row.get("Time", ""),
                row.get("Alert Type", "")
            ])

        if not alerts:
            history.append(["No alerts recorded", "-", "-"])

        history_table = Table(
            history,
            colWidths=[120, 100, 180],
            repeatRows=1
        )

        history_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 1, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7)
        ]))

        content.append(history_table)
        content.append(Spacer(1, 20))

        content.append(
            Paragraph(
                "Note: This is a prototype driver vigilance report. "
                "Alerts should be verified by a human.",
                styles["Italic"]
            )
        )

        pdf.build(content)

        print("SUCCESS: PDF report generated!")
        print("Saved at:", PDF_FILE)

    except Exception as error:
        print("ERROR:", error)


if __name__ == "__main__":
    generate_report()

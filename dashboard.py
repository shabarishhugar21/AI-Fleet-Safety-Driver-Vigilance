

import tkinter as tk
from tkinter import messagebox
import subprocess
import sys
import os
import csv
import json
import webbrowser

# ==========================================
# 1. FILE SETTINGS
# ==========================================

BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))

CAMERA_FILE = os.path.join(BASE_FOLDER, "detection.py")
REPORT_FILE = os.path.join(BASE_FOLDER, "view_report.py")
PDF_FILE_SCRIPT = os.path.join(BASE_FOLDER, "pdf_report.py")

CSV_FILE = os.path.join(BASE_FOLDER, "driver_alert_history.csv")
PROFILE_FILE = os.path.join(BASE_FOLDER, "driver_profile.json")
PDF_OUTPUT = os.path.join(BASE_FOLDER, "Fleet_Safety_Report.pdf")

camera_process = None
history_job = None
status_job = None


# ==========================================
# 2. MAIN WINDOW
# ==========================================

root = tk.Tk()
root.title("AI Fleet Safety Dashboard")
root.geometry("850x780")
root.configure(bg="#101820")
root.resizable(False, False)


# ==========================================
# 3. DRIVER PROFILE
# ==========================================

def load_driver_profile():

    default_profile = {
        "name": "Not Registered",
        "id": "Not Registered",
        "vehicle": "Not Registered",
        "model": "Not Registered"
    }

    if os.path.exists(PROFILE_FILE):
        try:
            with open(PROFILE_FILE, "r", encoding="utf-8") as file:
                profile = json.load(file)

            if isinstance(profile, dict):
                default_profile.update(profile)

        except (json.JSONDecodeError, OSError):
            pass

    return default_profile


def update_profile_display():

    profile = load_driver_profile()

    profile_label.config(
        text=(
            f"Driver Name: {profile['name']}\n"
            f"Driver ID: {profile['id']}\n"
            f"Vehicle Number: {profile['vehicle']}\n"
            f"Vehicle Model: {profile['model']}"
        )
    )


def open_registration():

    window = tk.Toplevel(root)
    window.title("Driver Registration")
    window.geometry("400x400")
    window.configure(bg="#202C39")
    window.resizable(False, False)

    profile = load_driver_profile()

    tk.Label(
        window,
        text="DRIVER REGISTRATION",
        font=("Arial", 16, "bold"),
        bg="#202C39",
        fg="white"
    ).pack(pady=15)

    fields = [
        ("Driver Name", "name"),
        ("Driver ID", "id"),
        ("Vehicle Number", "vehicle"),
        ("Vehicle Model", "model")
    ]

    entries = {}

    for label_text, key in fields:

        tk.Label(
            window,
            text=label_text,
            bg="#202C39",
            fg="white",
            font=("Arial", 10)
        ).pack(pady=3)

        entry = tk.Entry(
            window,
            width=30,
            font=("Arial", 11)
        )
        entry.pack(pady=5)

        entry.insert(0, profile[key])
        entries[key] = entry

    def save_profile():

        new_profile = {
            key: entries[key].get().strip()
            for key in entries
        }

        if any(not value for value in new_profile.values()):
            messagebox.showwarning(
                "Missing Information",
                "Please fill in all fields.",
                parent=window
            )
            return

        try:
            with open(PROFILE_FILE, "w", encoding="utf-8") as file:
                json.dump(new_profile, file, indent=4)

            update_profile_display()

            messagebox.showinfo(
                "Success",
                "Driver profile saved successfully!",
                parent=window
            )

            window.destroy()

        except OSError as error:
            messagebox.showerror(
                "Error",
                str(error),
                parent=window
            )

    tk.Button(
        window,
        text="SAVE DRIVER DETAILS",
        command=save_profile,
        bg="#27AE60",
        fg="white",
        font=("Arial", 10, "bold"),
        width=23
    ).pack(pady=20)


# ==========================================
# 4. START CAMERA
# ==========================================

def start_camera():

    global camera_process

    if camera_process is not None and camera_process.poll() is None:
        messagebox.showinfo(
            "Camera",
            "Camera is already running."
        )
        return

    if not os.path.isfile(CAMERA_FILE):
        messagebox.showerror(
            "Camera Error",
            "detection.py was not found in your project folder."
        )
        return

    try:
        camera_process = subprocess.Popen(
            [sys.executable, CAMERA_FILE],
            cwd=BASE_FOLDER
        )

        status_label.config(
            text="Camera Status: RUNNING",
            fg="#2ECC71"
        )

    except Exception as error:
        camera_process = None
        messagebox.showerror(
            "Camera Error",
            str(error)
        )


def check_camera_status():

    global camera_process, status_job

    if camera_process is not None:

        if camera_process.poll() is None:
            status_label.config(
                text="Camera Status: RUNNING",
                fg="#2ECC71"
            )

        else:
            return_code = camera_process.returncode
            camera_process = None

            status_label.config(
                text="Camera Status: STOPPED",
                fg="#E74C3C"
            )

            if return_code not in (0, None):
                print("Camera process ended with code:", return_code)

    status_job = root.after(1000, check_camera_status)


# ==========================================
# 5. VIEW GRAPH REPORT
# ==========================================

def view_report():

    if not os.path.isfile(REPORT_FILE):
        messagebox.showerror(
            "Error",
            "view_report.py was not found."
        )
        return

    try:
        subprocess.Popen(
            [sys.executable, REPORT_FILE],
            cwd=BASE_FOLDER
        )

    except Exception as error:
        messagebox.showerror("Error", str(error))


# ==========================================
# 6. GENERATE PDF REPORT
# ==========================================

def generate_pdf_report():

    if not os.path.isfile(PDF_FILE_SCRIPT):
        messagebox.showerror(
            "Error",
            "pdf_report.py was not found."
        )
        return

    try:
        result = subprocess.run(
            [sys.executable, PDF_FILE_SCRIPT],
            cwd=BASE_FOLDER,
            capture_output=True,
            text=True
        )

        if result.returncode == 0 and os.path.exists(PDF_OUTPUT):

            webbrowser.open(PDF_OUTPUT)

            messagebox.showinfo(
                "Success",
                "PDF Safety Report generated successfully!"
            )

        else:
            messagebox.showerror(
                "PDF Error",
                result.stderr or result.stdout or
                "PDF generation failed."
            )

    except Exception as error:
        messagebox.showerror("Error", str(error))


# ==========================================
# 7. UPDATE ALERT HISTORY
# ==========================================

def update_alert_history():

    global history_job

    counts = {
        "Drowsiness": 0,
        "Yawning": 0,
        "Driver Distraction": 0
    }

    history_box.delete(0, tk.END)

    if os.path.exists(CSV_FILE):

        try:
            with open(
                CSV_FILE,
                "r",
                newline="",
                encoding="utf-8-sig"
            ) as file:

                reader = csv.DictReader(file)

                for row in reader:

                    alert_type = row.get(
                        "Alert Type", ""
                    ).strip()

                    if alert_type in counts:
                        counts[alert_type] += 1

                    history_box.insert(
                        tk.END,
                        f"{row.get('Date', '')} | "
                        f"{row.get('Time', '')} | "
                        f"{alert_type}"
                    )

        except (OSError, csv.Error) as error:
            print("CSV reading error:", error)

    drowsy_label.config(
        text=f"Drowsiness Alerts: {counts['Drowsiness']}"
    )

    yawn_label.config(
        text=f"Yawning Alerts: {counts['Yawning']}"
    )

    distraction_label.config(
        text=f"Distraction Alerts: {counts['Driver Distraction']}"
    )

    total_label.config(
        text=f"Total Alerts: {sum(counts.values())}"
    )

    history_job = root.after(2000, update_alert_history)


# ==========================================
# 8. CLEAR ALERT HISTORY
# ==========================================

def clear_alert_history():

    confirm = messagebox.askyesno(
        "Confirm",
        "Are you sure you want to clear all alert history?"
    )

    if not confirm:
        return

    try:
        with open(
            CSV_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Date",
                "Time",
                "Alert Type"
            ])

        update_alert_history_display_only()

        messagebox.showinfo(
            "Success",
            "Alert history cleared successfully!"
        )

    except OSError as error:
        messagebox.showerror("Error", str(error))


def update_alert_history_display_only():

    history_box.delete(0, tk.END)

    drowsy_label.config(text="Drowsiness Alerts: 0")
    yawn_label.config(text="Yawning Alerts: 0")
    distraction_label.config(text="Distraction Alerts: 0")
    total_label.config(text="Total Alerts: 0")


# ==========================================
# 9. EXIT PROGRAM
# ==========================================

def exit_program():

    global camera_process

    if camera_process is not None and camera_process.poll() is None:

        camera_process.terminate()

        try:
            camera_process.wait(timeout=3)

        except subprocess.TimeoutExpired:
            camera_process.kill()

    root.destroy()


# ==========================================
# 10. DASHBOARD DESIGN
# ==========================================

title_label = tk.Label(
    root,
    text="AI-POWERED FLEET SAFETY SYSTEM",
    font=("Arial", 19, "bold"),
    bg="#101820",
    fg="#00D4FF"
)
title_label.pack(pady=15)


subtitle_label = tk.Label(
    root,
    text="Driver Vigilance Monitoring Dashboard",
    font=("Arial", 11),
    bg="#101820",
    fg="white"
)
subtitle_label.pack(pady=3)


status_label = tk.Label(
    root,
    text="Camera Status: STOPPED",
    font=("Arial", 12, "bold"),
    bg="#101820",
    fg="#E74C3C"
)
status_label.pack(pady=10)


# ==========================================
# 11. DRIVER DETAILS SECTION
# ==========================================

tk.Label(
    root,
    text="DRIVER AND VEHICLE INFORMATION",
    font=("Arial", 13, "bold"),
    bg="#202C39",
    fg="#00D4FF",
    width=55
).pack(pady=8)


profile_label = tk.Label(
    root,
    text="",
    font=("Arial", 10),
    bg="#202C39",
    fg="white",
    justify="left",
    width=55,
    height=5
)
profile_label.pack(pady=3)

update_profile_display()


# ==========================================
# 12. BUTTON SECTION
# ==========================================

button_frame = tk.Frame(
    root,
    bg="#101820"
)
button_frame.pack(pady=10)


def create_button(text, command, color):

    return tk.Button(
        button_frame,
        text=text,
        command=command,
        bg=color,
        fg="white",
        font=("Arial", 10, "bold"),
        width=24,
        height=2,
        cursor="hand2"
    )


create_button(
    "START CAMERA",
    start_camera,
    "#27AE60"
).grid(row=0, column=0, padx=8, pady=6)


create_button(
    "VIEW GRAPH REPORT",
    view_report,
    "#2980B9"
).grid(row=0, column=1, padx=8, pady=6)


create_button(
    "REGISTER DRIVER",
    open_registration,
    "#8E44AD"
).grid(row=1, column=0, padx=8, pady=6)


create_button(
    "GENERATE PDF REPORT",
    generate_pdf_report,
    "#3498DB"
).grid(row=1, column=1, padx=8, pady=6)


create_button(
    "CLEAR ALERT HISTORY",
    clear_alert_history,
    "#E67E22"
).grid(row=2, column=0, padx=8, pady=6)


create_button(
    "EXIT PROGRAM",
    exit_program,
    "#C0392B"
).grid(row=2, column=1, padx=8, pady=6)


# ==========================================
# 13. ALERT SUMMARY SECTION
# ==========================================

tk.Label(
    root,
    text="SAFETY ALERT SUMMARY",
    font=("Arial", 13, "bold"),
    bg="#101820",
    fg="#00D4FF"
).pack(pady=8)


summary_frame = tk.Frame(
    root,
    bg="#202C39",
    width=650
)
summary_frame.pack(pady=5)


drowsy_label = tk.Label(
    summary_frame,
    text="Drowsiness Alerts: 0",
    bg="#202C39",
    fg="white",
    font=("Arial", 10, "bold")
)
drowsy_label.pack(pady=4)


yawn_label = tk.Label(
    summary_frame,
    text="Yawning Alerts: 0",
    bg="#202C39",
    fg="white",
    font=("Arial", 10, "bold")
)
yawn_label.pack(pady=4)


distraction_label = tk.Label(
    summary_frame,
    text="Distraction Alerts: 0",
    bg="#202C39",
    fg="white",
    font=("Arial", 10, "bold")
)
distraction_label.pack(pady=4)


total_label = tk.Label(
    summary_frame,
    text="Total Alerts: 0",
    bg="#202C39",
    fg="#00D4FF",
    font=("Arial", 12, "bold")
)
total_label.pack(pady=6)


# ==========================================
# 14. RECENT ALERT HISTORY
# ==========================================

tk.Label(
    root,
    text="RECENT ALERT HISTORY",
    font=("Arial", 12, "bold"),
    bg="#101820",
    fg="#00D4FF"
).pack(pady=8)


history_frame = tk.Frame(
    root,
    bg="#202C39"
)
history_frame.pack(pady=3)


scrollbar = tk.Scrollbar(history_frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)


history_box = tk.Listbox(
    history_frame,
    width=85,
    height=6,
    bg="#17232D",
    fg="white",
    font=("Consolas", 9),
    yscrollcommand=scrollbar.set
)
history_box.pack(side=tk.LEFT)


scrollbar.config(command=history_box.yview)


# ==========================================
# 15. FOOTER
# ==========================================

footer = tk.Label(
    root,
    text="AI Fleet Safety System | Python Mini Project",
    font=("Arial", 9),
    bg="#101820",
    fg="#95A5A6"
)
footer.pack(pady=10)


# ==========================================
# 16. START DASHBOARD
# ==========================================

update_alert_history()
check_camera_status()

root.protocol("WM_DELETE_WINDOW", exit_program)

root.mainloop()

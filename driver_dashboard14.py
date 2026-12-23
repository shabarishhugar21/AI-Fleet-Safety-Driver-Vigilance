
import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

import cv2
import winsound
from PIL import Image, ImageTk

# -------------------- SETTINGS --------------------
CLOSED_LIMIT = 20
CSV_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "driver_alert_history.csv"
)

# -------------------- DETECTION MODELS --------------------
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_eye.xml"
)

if face_cascade.empty() or eye_cascade.empty():
    raise RuntimeError("OpenCV could not load the face/eye detection models.")

# Create the CSV file and header if it does not exist
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(["Date", "Time", "Alert Type", "Status"])


class DriverDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("AI-Powered Fleet Safety & Driver Vigilance System")
        self.root.geometry("1100x720")
        self.root.minsize(900, 600)
        self.root.configure(bg="#101827")

        self.camera = None
        self.running = False
        self.after_id = None
        self.closed_frames = 0
        self.alert_sent = False
        self.alert_count = 0
        self.photo = None

        self.build_interface()
        self.load_history()
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    def build_interface(self):
        header = tk.Frame(self.root, bg="#172338", padx=20, pady=14)
        header.pack(fill="x")

        tk.Label(
            header, text="FLEET SAFETY DASHBOARD",
            font=("Segoe UI", 20, "bold"),
            fg="white", bg="#172338"
        ).pack(anchor="w")

        tk.Label(
            header, text="Driver monitoring • Possible drowsiness alerts • Event history",
            font=("Segoe UI", 10), fg="#b8c7dc", bg="#172338"
        ).pack(anchor="w", pady=(4, 0))

        main = tk.Frame(self.root, bg="#101827", padx=16, pady=14)
        main.pack(fill="both", expand=True)

        left = tk.Frame(main, bg="#101827")
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        right = tk.Frame(main, bg="#172338", padx=14, pady=14, width=310)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self.video_label = tk.Label(
            left, text="Camera is stopped\n\nPress START MONITORING",
            font=("Segoe UI", 16), fg="#dbeafe", bg="#050b14",
            width=70, height=23
        )
        self.video_label.pack(fill="both", expand=True)

        controls = tk.Frame(left, bg="#101827", pady=12)
        controls.pack(fill="x")

        self.start_button = tk.Button(
            controls, text="START MONITORING", command=self.start_monitoring,
            bg="#16834a", fg="white", activebackground="#116b3c",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=18, pady=10
        )
        self.start_button.pack(side="left", padx=(0, 8))

        self.stop_button = tk.Button(
            controls, text="STOP", command=self.stop_monitoring,
            bg="#b83232", fg="white", activebackground="#922828",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=24, pady=10,
            state="disabled"
        )
        self.stop_button.pack(side="left")

        tk.Label(
            right, text="LIVE DRIVER STATUS", font=("Segoe UI", 12, "bold"),
            fg="white", bg="#172338"
        ).pack(anchor="w")

        self.status_label = tk.Label(
            right, text="NOT STARTED", font=("Segoe UI", 15, "bold"),
            fg="#fbbf24", bg="#172338", pady=12
        )
        self.status_label.pack(anchor="w")

        tk.Label(
            right, text="TOTAL ALERTS", font=("Segoe UI", 10),
            fg="#b8c7dc", bg="#172338"
        ).pack(anchor="w", pady=(12, 2))

        self.count_label = tk.Label(
            right, text="0", font=("Segoe UI", 28, "bold"),
            fg="white", bg="#172338"
        )
        self.count_label.pack(anchor="w")

        tk.Label(
            right, text="EVENT HISTORY", font=("Segoe UI", 12, "bold"),
            fg="white", bg="#172338"
        ).pack(anchor="w", pady=(22, 8))

        columns = ("date", "time", "status")
        self.history = ttk.Treeview(
            right, columns=columns, show="headings", height=12
        )
        self.history.heading("date", text="Date")
        self.history.heading("time", text="Time")
        self.history.heading("status", text="Event")
        self.history.column("date", width=82, anchor="center")
        self.history.column("time", width=75, anchor="center")
        self.history.column("status", width=105, anchor="center")
        self.history.pack(fill="x")

        tk.Label(
            right, text="CSV: driver_alert_history.csv",
            font=("Segoe UI", 8), fg="#9fb0c8", bg="#172338"
        ).pack(anchor="w", pady=(12, 0))

        footer = tk.Label(
            self.root,
            text="Prototype only: missed eye detections can cause false alerts. Not for real vehicle safety use.",
            font=("Segoe UI", 9), fg="#fcd34d", bg="#101827", pady=8
        )
        footer.pack(fill="x")

    def load_history(self):
        try:
            with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
            for row in rows[-12:]:
                self.history.insert(
                    "", "end",
                    values=(row.get("Date", ""), row.get("Time", ""),
                            row.get("Status", "Alert"))
                )
            self.alert_count = len(rows)
            self.count_label.config(text=str(self.alert_count))
        except (OSError, csv.Error):
            pass

    def start_monitoring(self):
        if self.running:
            return

        self.camera = cv2.VideoCapture(0, cv2.cap_MSMF)
        if not self.camera.isOpened():
            self.camera.release()
            self.camera = None
            messagebox.showerror(
                "Camera error",
                "Could not open the camera. Close other camera apps and try again."
            )
            return

        self.running = True
        self.closed_frames = 0
        self.alert_sent = False
        self.status_label.config(text="STARTING...", fg="#fbbf24")
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.update_frame()

    def stop_monitoring(self):
        self.running = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

        if self.camera is not None:
            self.camera.release()
            self.camera = None

        self.video_label.config(
            image="", text="Camera is stopped\n\nPress START MONITORING",
            fg="#dbeafe"
        )
        self.photo = None
        self.status_label.config(text="STOPPED", fg="#fbbf24")
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")

    def record_alert(self):
        now = datetime.now()
        row = [
            now.strftime("%d-%m-%Y"),
            now.strftime("%H:%M:%S"),
            "Possible drowsiness (eyes not detected)",
            "Alert"
        ]

        with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
            csv.writer(file).writerow(row)

        self.alert_count += 1
        self.count_label.config(text=str(self.alert_count))
        self.history.insert(
            "", 0, values=(row[0], row[1], row[3])
        )

        # Short Windows warning beep
        try:
            winsound.Beep(1000, 350)
        except RuntimeError:
            pass

    def update_frame(self):
        if not self.running or self.camera is None:
            return

        success, frame = self.camera.read()
        if not success:
            self.stop_monitoring()
            messagebox.showerror("Camera error", "The camera stopped sending frames.")
            return

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(
            gray, scaleFactor=1.3, minNeighbors=5
        )

        status = "NO DRIVER"
        color = (0, 0, 255)

        if len(faces) > 0:
            x, y, w, h = faces[0]
            face_gray = gray[y:y + h, x:x + w]
            upper_face = face_gray[0:int(h * 0.6), :]

            eyes = eye_cascade.detectMultiScale(
                upper_face, scaleFactor=1.1, minNeighbors=5,
                minSize=(15, 15)
            )

            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(
                    frame, (x + ex, y + ey),
                    (x + ex + ew, y + ey + eh), (255, 0, 0), 2
                )

            if len(eyes) >= 2:
                self.closed_frames = 0
                self.alert_sent = False
                status = "DRIVER AWAKE"
                color = (0, 200, 0)
            else:
                self.closed_frames += 1
                if self.closed_frames >= CLOSED_LIMIT:
                    status = "POSSIBLE DROWSINESS"
                    color = (0, 0, 255)
                    if not self.alert_sent:
                        self.alert_sent = True
                        self.record_alert()
                else:
                    status = "CHECKING EYES"
                    color = (0, 200, 255)

        self.status_label.config(
            text=status,
            fg="#22c55e" if status == "DRIVER AWAKE"
            else "#ef4444" if status == "POSSIBLE DROWSINESS"
            else "#fbbf24"
        )

        cv2.putText(
            frame, status, (20, 35), cv2.FONT_HERSHEY_SIMPLEX,
            0.8, color, 2
        )

        # Convert OpenCV frame to an image Tkinter can display
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        image.thumbnail((760, 500))
        self.photo = ImageTk.PhotoImage(image=image)
        self.video_label.config(image=self.photo, text="")

        self.after_id = self.root.after(30, self.update_frame)

    def close_app(self):
        self.stop_monitoring()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = DriverDashboard(window)
    window.mainloop()
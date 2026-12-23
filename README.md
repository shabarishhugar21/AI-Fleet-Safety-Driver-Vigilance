# AI-Powered Fleet Safety & Driver Vigilance System

A Windows desktop prototype that uses a webcam to monitor driver vigilance and record possible safety events. It combines computer-vision demos with a Tkinter dashboard and local alert reports.

> **Safety notice:** This is an educational prototype, not a certified driver-monitoring or vehicle-safety product. Camera conditions and detection errors can cause missed or false alerts. Do not rely on it while driving or as a substitute for safe driving practices.

## Features

- Webcam-based face and eye monitoring with OpenCV.
- MediaPipe Face Mesh detection for eye closure, yawning, and head-turn alerts.
- Audible warning beeps on Windows.
- Tkinter dashboards for camera control, driver profile entry, and alert history.
- Local CSV event history, charts, and PDF report generation.
- Separate scripts for trying the camera, face, eye, and drowsiness detection examples.

## Technologies

- Python 3.11
- OpenCV, MediaPipe, NumPy
- Tkinter and `winsound` (included with Windows Python)
- Matplotlib, Pillow, and ReportLab

## Setup (Windows PowerShell)

Open PowerShell in the project folder. Create and activate a virtual environment:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell prevents environment activation, run the environment's Python directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

Start the main dashboard:

```powershell
python dashboard.py
```

From the dashboard, start the webcam monitor, view alert charts, register driver details, or generate a PDF report. You can also run the main MediaPipe camera detector directly:

```powershell
python detection.py
```

Press **Q** in the camera window to exit. Allow camera access and close other applications that may be using the camera.

Other entry points include `ai_detection.py` (alternate MediaPipe detector), `view_report.py` (charts), `pdf_report.py` (PDF report), `csv_viewer.py` (alert-history window), and the smaller camera/face/eye demonstration scripts.

## Local data and generated files

The application can create `driver_alert_history.csv`, `driver_profile.json`, chart images, and `Fleet_Safety_Report.pdf` in the project folder. Driver profile details and monitoring history may be sensitive; these runtime files are excluded from Git by `.gitignore`. Keep them local and review them before sharing the project.

## Dependencies

Install the third-party packages listed in [`requirements.txt`](requirements.txt). Tkinter and `winsound` are provided by Windows Python and are not installed with pip.

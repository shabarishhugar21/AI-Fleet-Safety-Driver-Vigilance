import csv
import os
import threading
import time
from datetime import datetime

import cv2
import mediapipe as mp
import numpy as np

try:
    import winsound
except ImportError:
    winsound = None


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "driver_alert_history.csv")

EAR_THRESHOLD = 0.21
CLOSED_TIME_LIMIT = 1.2
HEAD_TURN_THRESHOLD = 0.15
DISTRACTION_TIME_LIMIT = 2.0
YAWN_THRESHOLD = 0.35
YAWN_TIME_LIMIT = 1.5

LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

counts = {"Drowsiness": 0, "Driver Distraction": 0, "Yawning": 0}
timers = {
    "eye_closed": None,
    "head_turned": None,
    "yawning": None,
}
alerted = {
    "drowsiness": False,
    "distraction": False,
    "yawning": False,
}
csv_lock = threading.Lock()
alarm_lock = threading.Lock()
alarm_running = False


def create_csv_file():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerow(["Date", "Time", "Alert Type", "Status"])


def save_alert(event):
    now = datetime.now()
    with csv_lock:
        with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
            csv.writer(file).writerow([
                now.strftime("%Y-%m-%d"),
                now.strftime("%H:%M:%S"),
                event,
                "ACTIVE",
            ])


def play_alarm():
    global alarm_running
    with alarm_lock:
        if alarm_running:
            return
        alarm_running = True

    try:
        if winsound is not None:
            for _ in range(3):
                winsound.Beep(1500, 350)
                time.sleep(0.12)
    finally:
        with alarm_lock:
            alarm_running = False


def trigger_alert(event):
    counts[event] += 1
    save_alert(event)
    print("ALERT:", event)
    threading.Thread(target=play_alarm, daemon=True).start()


def calculate_ear(eye):
    vertical_1 = np.linalg.norm(eye[1] - eye[5])
    vertical_2 = np.linalg.norm(eye[2] - eye[4])
    horizontal = np.linalg.norm(eye[0] - eye[3])
    if horizontal == 0:
        return 0.0
    return float((vertical_1 + vertical_2) / (2.0 * horizontal))


def calculate_mouth_ratio(landmarks):
    top = np.array(landmarks[13])
    bottom = np.array(landmarks[14])
    left = np.array(landmarks[78])
    right = np.array(landmarks[308])
    vertical = np.linalg.norm(top - bottom)
    horizontal = np.linalg.norm(left - right)
    if horizontal == 0:
        return 0.0
    return float(vertical / horizontal)


def detect_head_pose(landmarks):
    nose_x = landmarks[1][0]
    left_x = landmarks[33][0]
    right_x = landmarks[263][0]
    face_width = right_x - left_x
    if face_width <= 0:
        return "UNKNOWN"
    face_center = (left_x + right_x) / 2
    difference = (nose_x - face_center) / face_width
    if difference > HEAD_TURN_THRESHOLD:
        return "RIGHT"
    if difference < -HEAD_TURN_THRESHOLD:
        return "LEFT"
    return "FORWARD"


def detect_drowsiness(ear):
    if ear < EAR_THRESHOLD:
        if timers["eye_closed"] is None:
            timers["eye_closed"] = time.monotonic()
        duration = time.monotonic() - timers["eye_closed"]
        if duration >= CLOSED_TIME_LIMIT:
            if not alerted["drowsiness"]:
                trigger_alert("Drowsiness")
                alerted["drowsiness"] = True
            return "DROWSY"
        return "EYES CLOSING"

    timers["eye_closed"] = None
    alerted["drowsiness"] = False
    return "NORMAL"


def detect_distraction(head_status):
    if head_status not in ("FORWARD", "UNKNOWN"):
        if timers["head_turned"] is None:
            timers["head_turned"] = time.monotonic()
        duration = time.monotonic() - timers["head_turned"]
        if duration >= DISTRACTION_TIME_LIMIT:
            if not alerted["distraction"]:
                trigger_alert("Driver Distraction")
                alerted["distraction"] = True
            return "DISTRACTED"
        return "CHECKING HEAD"

    timers["head_turned"] = None
    alerted["distraction"] = False
    return "FORWARD"


def detect_yawning(mouth_ratio):
    if mouth_ratio > YAWN_THRESHOLD:
        if timers["yawning"] is None:
            timers["yawning"] = time.monotonic()
        duration = time.monotonic() - timers["yawning"]
        if duration >= YAWN_TIME_LIMIT:
            if not alerted["yawning"]:
                trigger_alert("Yawning")
                alerted["yawning"] = True
            return "YAWNING"
        return "MOUTH OPEN"

    timers["yawning"] = None
    alerted["yawning"] = False
    return "NORMAL"


def draw_dashboard(frame, eye_status, head_status, mouth_status):
    cv2.rectangle(frame, (10, 10), (390, 250), (20, 20, 20), -1)
    cv2.putText(frame, "AI FLEET SAFETY SYSTEM", (25, 42),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)

    lines = [
        ("Eyes", eye_status),
        ("Head", head_status),
        ("Mouth", mouth_status),
        ("Drowsiness alerts", str(counts["Drowsiness"])),
        ("Distraction alerts", str(counts["Driver Distraction"])),
        ("Yawning alerts", str(counts["Yawning"])),
        ("Total alerts", str(sum(counts.values()))),
    ]
    y = 78
    for label, value in lines:
        cv2.putText(frame, f"{label}: {value}", (25, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
        y += 24

    cv2.putText(frame, "Press Q to exit", (25, 238),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 180, 180), 1)


def main():
    create_csv_file()

    mp_face_mesh = mp.solutions.face_mesh
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        print("ERROR: Camera not detected or is already in use.")
        return

    print("AI Fleet Safety System started")
    print("Press Q in the camera window to exit")

    with mp_face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    ) as face_mesh:
        while True:
            success, frame = camera.read()
            if not success:
                print("ERROR: Could not read a camera frame")
                break

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_mesh.process(rgb_frame)

            eye_status = "NO FACE"
            head_status = "UNKNOWN"
            mouth_status = "UNKNOWN"

            if results.multi_face_landmarks:
                face_landmarks = results.multi_face_landmarks[0]
                height, width, _ = frame.shape
                landmarks = [
                    (int(point.x * width), int(point.y * height))
                    for point in face_landmarks.landmark
                ]

                left_eye = np.array([landmarks[index] for index in LEFT_EYE])
                right_eye = np.array([landmarks[index] for index in RIGHT_EYE])
                ear = (calculate_ear(left_eye) + calculate_ear(right_eye)) / 2.0
                eye_status = detect_drowsiness(ear)

                head_status = detect_head_pose(landmarks)
                head_status = detect_distraction(head_status)

                mouth_status = detect_yawning(calculate_mouth_ratio(landmarks))

                for point in left_eye:
                    cv2.circle(frame, tuple(point), 2, (0, 255, 0), -1)
                for point in right_eye:
                    cv2.circle(frame, tuple(point), 2, (0, 255, 0), -1)
                for index in (1, 13, 14, 78, 308):
                    cv2.circle(frame, landmarks[index], 3, (255, 0, 255), -1)
            else:
                timers["eye_closed"] = None
                timers["head_turned"] = None
                timers["yawning"] = None

            draw_dashboard(frame, eye_status, head_status, mouth_status)
            cv2.imshow("AI Fleet Safety & Driver Vigilance System", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    camera.release()
    cv2.destroyAllWindows()
    print("AI Fleet Safety System stopped")
    print("CSV log:", CSV_FILE)


if __name__ == "__main__":
    main()

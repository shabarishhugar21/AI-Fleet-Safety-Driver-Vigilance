

import cv2
import mediapipe as mp
import numpy as np
import time
import winsound
import threading
import csv
import os
from datetime import datetime

# ==========================================
# 1. PROJECT SETTINGS
# ==========================================

EAR_THRESHOLD = 0.21
CLOSED_TIME_LIMIT = 1.2

MAR_THRESHOLD = 0.35
YAWN_TIME_LIMIT = 1.5

HEAD_TURN_THRESHOLD = 20.0
DISTRACTION_TIME_LIMIT = 2.0

CSV_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "driver_alert_history.csv"
)

# ==========================================
# 2. MEDIAPIPE FACE MESH
# ==========================================

mp_face_mesh = mp.solutions.face_mesh

face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]

# ==========================================
# 3. ALARM SYSTEM
# ==========================================

alarm_running = threading.Event()


def alarm_loop():

    while alarm_running.is_set():

        try:
            winsound.Beep(1800, 700)

            if alarm_running.is_set():
                winsound.Beep(2200, 700)

        except Exception as error:
            print("Alarm error:", error)
            alarm_running.clear()
            break


def play_alarm():

    if alarm_running.is_set():
        return

    alarm_running.set()

    threading.Thread(
        target=alarm_loop,
        daemon=True
    ).start()

    print("WARNING! DRIVER SAFETY ALERT!")


def stop_alarm():

    alarm_running.clear()


# ==========================================
# 4. CALCULATE EAR
# ==========================================

def calculate_ear(points):

    A = np.linalg.norm(points[1] - points[5])
    B = np.linalg.norm(points[2] - points[4])
    C = np.linalg.norm(points[0] - points[3])

    if C == 0:
        return 0.0

    return (A + B) / (2.0 * C)


# ==========================================
# 5. CALCULATE MAR
# ==========================================

def calculate_mar(face, width, height):

    top = face.landmark[13]
    bottom = face.landmark[14]
    left = face.landmark[78]
    right = face.landmark[308]

    vertical = np.linalg.norm(
        np.array([top.x * width, top.y * height]) -
        np.array([bottom.x * width, bottom.y * height])
    )

    horizontal = np.linalg.norm(
        np.array([left.x * width, left.y * height]) -
        np.array([right.x * width, right.y * height])
    )

    if horizontal == 0:
        return 0.0

    return vertical / horizontal


# ==========================================
# 6. HEAD POSE / DISTRACTION DETECTION
# ==========================================

# Approximate 3D facial reference points
MODEL_POINTS = np.array([
    (0.0, 0.0, 0.0),          # Nose tip
    (0.0, -330.0, -65.0),     # Chin
    (-225.0, 170.0, -135.0),  # Left eye corner
    (225.0, 170.0, -135.0),   # Right eye corner
    (-150.0, -150.0, -125.0), # Left mouth corner
    (150.0, -150.0, -125.0)   # Right mouth corner
], dtype=np.float64)


def calculate_head_pose(face, width, height):

    landmark_ids = [1, 152, 33, 263, 61, 291]

    image_points = np.array([
        (
            face.landmark[i].x * width,
            face.landmark[i].y * height
        )
        for i in landmark_ids
    ], dtype=np.float64)

    focal_length = float(width)

    camera_matrix = np.array([
        [focal_length, 0, width / 2],
        [0, focal_length, height / 2],
        [0, 0, 1]
    ], dtype=np.float64)

    distortion = np.zeros((4, 1), dtype=np.float64)

    success, rotation_vector, translation_vector = cv2.solvePnP(
        MODEL_POINTS,
        image_points,
        camera_matrix,
        distortion,
        flags=cv2.SOLVEPNP_ITERATIVE
    )

    if not success:
        return 0.0, 0.0

    rotation_matrix, _ = cv2.Rodrigues(rotation_vector)

    angles = cv2.RQDecomp3x3(rotation_matrix)[0]

    pitch = float(angles[0])
    yaw = float(angles[1])

    return pitch, yaw


# ==========================================
# 7. SAVE ALERT TO CSV
# ==========================================

def save_alert(alert_type):

    file_exists = os.path.isfile(CSV_FILE)

    try:

        with open(
            CSV_FILE,
            "a",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            if not file_exists or os.path.getsize(CSV_FILE) == 0:

                writer.writerow([
                    "Date",
                    "Time",
                    "Alert Type"
                ])

            now = datetime.now()

            writer.writerow([
                now.strftime("%Y-%m-%d"),
                now.strftime("%H:%M:%S"),
                alert_type
            ])

        print("Saved alert:", alert_type)

    except Exception as error:
        print("CSV Error:", error)


# ==========================================
# 8. START CAMERA
# ==========================================

camera = cv2.VideoCapture(0)

if not camera.isOpened():

    print("Camera not found!")

    face_mesh.close()

    raise SystemExit

print("===================================")
print(" AI FLEET SAFETY SYSTEM STARTED")
print("===================================")
print("Drowsiness Detection: ON")
print("Yawning Detection: ON")
print("Head Distraction Detection: ON")
print("Press Q to exit.")


# ==========================================
# 9. DETECTION VARIABLES
# ==========================================

closed_start_time = None
yawn_start_time = None
distraction_start_time = None

drowsiness_alert_triggered = False
yawn_alert_triggered = False
distraction_alert_triggered = False

total_alerts = 0


# ==========================================
# 10. MAIN CAMERA LOOP
# ==========================================

try:

    while True:

        success, frame = camera.read()

        if not success:
            print("Camera frame error!")
            break

        frame = cv2.flip(frame, 1)

        height, width, _ = frame.shape

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = face_mesh.process(rgb)

        ear = 0.0
        mar = 0.0
        pitch = 0.0
        yaw = 0.0

        drowsiness_detected = False
        yawning_detected = False
        distraction_detected = False

        status = "DRIVER ACTIVE"

        # ==================================
        # 11. FACE DETECTION
        # ==================================

        if results.multi_face_landmarks:

            face = results.multi_face_landmarks[0]

            # Eye coordinates
            left_points = np.array([
                [
                    int(face.landmark[i].x * width),
                    int(face.landmark[i].y * height)
                ]
                for i in LEFT_EYE
            ])

            right_points = np.array([
                [
                    int(face.landmark[i].x * width),
                    int(face.landmark[i].y * height)
                ]
                for i in RIGHT_EYE
            ])

            # Calculate EAR
            left_ear = calculate_ear(left_points)
            right_ear = calculate_ear(right_points)

            ear = (left_ear + right_ear) / 2.0

            # Calculate MAR
            mar = calculate_mar(face, width, height)

            # Calculate head direction
            try:
                pitch, yaw = calculate_head_pose(
                    face,
                    width,
                    height
                )
            except Exception as error:
                print("Head pose error:", error)

            # Draw eye landmarks
            for point in left_points:
                cv2.circle(
                    frame,
                    tuple(point),
                    2,
                    (0, 255, 0),
                    -1
                )

            for point in right_points:
                cv2.circle(
                    frame,
                    tuple(point),
                    2,
                    (0, 255, 0),
                    -1
                )

            # ==================================
            # 12. DROWSINESS DETECTION
            # ==================================

            if ear < EAR_THRESHOLD:

                if closed_start_time is None:
                    closed_start_time = time.time()

                duration = time.time() - closed_start_time

                if duration >= CLOSED_TIME_LIMIT:

                    drowsiness_detected = True

                    if not drowsiness_alert_triggered:

                        save_alert("Drowsiness")

                        total_alerts += 1

                        drowsiness_alert_triggered = True

            else:

                closed_start_time = None
                drowsiness_alert_triggered = False

            # ==================================
            # 13. YAWNING DETECTION
            # ==================================

            if mar > MAR_THRESHOLD:

                if yawn_start_time is None:
                    yawn_start_time = time.time()

                duration = time.time() - yawn_start_time

                if duration >= YAWN_TIME_LIMIT:

                    yawning_detected = True

                    if not yawn_alert_triggered:

                        save_alert("Yawning")

                        total_alerts += 1

                        yawn_alert_triggered = True

            else:

                yawn_start_time = None
                yawn_alert_triggered = False

            # ==================================
            # 14. DISTRACTION DETECTION
            # ==================================

            if abs(yaw) > HEAD_TURN_THRESHOLD:

                if distraction_start_time is None:
                    distraction_start_time = time.time()

                duration = time.time() - distraction_start_time

                if duration >= DISTRACTION_TIME_LIMIT:

                    distraction_detected = True

                    if not distraction_alert_triggered:

                        save_alert("Driver Distraction")

                        total_alerts += 1

                        distraction_alert_triggered = True

            else:

                distraction_start_time = None
                distraction_alert_triggered = False

        else:

            closed_start_time = None
            yawn_start_time = None
            distraction_start_time = None

            drowsiness_alert_triggered = False
            yawn_alert_triggered = False
            distraction_alert_triggered = False

            status = "NO FACE DETECTED"

        # ==================================
        # 15. COMBINED ALARM
        # ==================================

        if (
            drowsiness_detected
            or yawning_detected
            or distraction_detected
        ):

            play_alarm()

            alerts = []

            if drowsiness_detected:
                alerts.append("DROWSINESS")

            if yawning_detected:
                alerts.append("YAWNING")

            if distraction_detected:
                alerts.append("DISTRACTION")

            status = " + ".join(alerts)

        else:

            stop_alarm()

            if results.multi_face_landmarks:
                status = "DRIVER ACTIVE"

        # ==================================
        # 16. DISPLAY INFORMATION
        # ==================================

        cv2.putText(
            frame,
            f"EAR: {ear:.2f}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"MAR: {mar:.2f}",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"HEAD YAW: {yaw:.1f} deg",
            (20, 105),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 0),
            2
        )

        color = (
            (0, 0, 255)
            if (
                drowsiness_detected
                or yawning_detected
                or distraction_detected
            )
            else (0, 255, 0)
        )

        cv2.putText(
            frame,
            status,
            (20, 145),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            color,
            2
        )

        cv2.putText(
            frame,
            f"TOTAL ALERTS: {total_alerts}",
            (20, 185),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            "PRESS Q TO EXIT",
            (20, 225),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.imshow(
            "AI Fleet Safety - Driver Vigilance System",
            frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:

    stop_alarm()

    camera.release()

    face_mesh.close()

    cv2.destroyAllWindows()

    print("===================================")
    print("AI FLEET SAFETY SYSTEM STOPPED")
    print("Total Alerts:", total_alerts)
    print("===================================")

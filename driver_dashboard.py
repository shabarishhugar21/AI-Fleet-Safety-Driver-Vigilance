import cv2
import winsound
import csv
import os
from datetime import datetime

# Load OpenCV face and eye detection models
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_eye.xml"
)

if face_cascade.empty() or eye_cascade.empty():
    raise RuntimeError("Could not load OpenCV Haar Cascade models.")

# Start webcam
camera = cv2.VideoCapture(0)

closed_frames = 0
CLOSED_LIMIT = 20
alert_count = 0
alert_sent = False

# Save CSV beside this Python file
csv_file = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "driver_alert_history.csv"
)

if not os.path.exists(csv_file):
    with open(csv_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Date", "Time", "Alert Type", "Status"])

if not camera.isOpened():
    print("Camera not detected. Check that it is connected and not in use.")
    raise SystemExit

print("Driver Safety Dashboard Started!")
print("Press Q in the camera window to exit.")

while True:
    success, frame = camera.read()
    if not success:
        print("Could not read from camera.")
        break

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
            closed_frames = 0
            alert_sent = False
            status = "DRIVER AWAKE"
            color = (0, 255, 0)
        else:
            closed_frames += 1
            if closed_frames >= CLOSED_LIMIT:
                status = "DROWSINESS ALERT!"
                color = (0, 0, 255)

                if not alert_sent:
                    alert_count += 1
                    now = datetime.now()
                    with open(csv_file, "a", newline="", encoding="utf-8") as file:
                        writer = csv.writer(file)
                        writer.writerow([
                            now.strftime("%d-%m-%Y"),
                            now.strftime("%H:%M:%S"),
                            "Possible drowsiness (eyes not detected)",
                            "Alert"
                        ])

                    winsound.Beep(1000, 500)
                    alert_sent = True
            else:
                status = "CHECKING EYES"
                color = (0, 255, 255)

    # Dashboard panel
    cv2.rectangle(frame, (10, 10), (520, 155), (30, 30, 30), -1)
    cv2.putText(
        frame, "FLEET SAFETY DASHBOARD", (20, 42),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2
    )
    cv2.putText(
        frame, "STATUS: " + status, (20, 82),
        cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2
    )
    cv2.putText(
        frame, "ALERT COUNT: " + str(alert_count), (20, 122),
        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 0), 2
    )

    cv2.imshow("AI Fleet Safety Dashboard", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
print("Monitoring stopped.")
print("Alert history saved to:", csv_file)
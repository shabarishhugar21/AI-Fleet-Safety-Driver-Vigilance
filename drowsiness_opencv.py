import cv2
import winsound

# Load face and eye detection models
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_eye.xml"
)

# Start camera
camera = cv2.VideoCapture(0)

closed_frames = 0
CLOSED_LIMIT = 20
alert_sent = False

if not camera.isOpened():
    print("Camera not detected!")
    exit()

print("Driver vigilance system started!")

while True:

    success, frame = camera.read()

    if not success:
        print("Camera reading failed!")
        break

    gray = cv2.cvtColor(
        frame, cv2.COLOR_BGR2GRAY
    )

    faces = face_cascade.detectMultiScale(
        gray, 1.3, 5
    )

    status = "NO FACE DETECTED"
    color = (0, 0, 255)

    if len(faces) > 0:

        x, y, w, h = faces[0]

        face_gray = gray[y:y+h, x:x+w]
        upper_face = face_gray[0:int(h*0.6), :]

        eyes = eye_cascade.detectMultiScale(
            upper_face,
            1.1,
            5,
            minSize=(15, 15)
        )

        cv2.rectangle(
            frame,
            (x, y),
            (x+w, y+h),
            (0, 255, 0),
            2
        )

        for (ex, ey, ew, eh) in eyes:
            cv2.rectangle(
                frame,
                (x+ex, y+ey),
                (x+ex+ew, y+ey+eh),
                (255, 0, 0),
                2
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
                    winsound.Beep(1000, 500)
                    alert_sent = True

            else:
                status = "CHECKING EYES"
                color = (0, 255, 255)

    cv2.putText(
        frame,
        status,
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        color,
        2
    )

    cv2.imshow(
        "Fleet Safety System",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()


import cv2

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("ERROR: Camera not opening")
else:
    print("SUCCESS: Camera connected")

    while True:
        ret, frame = camera.read()

        if not ret:
            print("Camera frame not received")
            break

        cv2.imshow("LIVE CAMERA TEST", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

camera.release()
cv2.destroyAllWindows()

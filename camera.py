
import cv2

def start_camera():
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Error: Camera not found")
        return

    print("Camera started. Press Q to exit.")

    while True:
        success, frame = camera.read()

        if not success:
            print("Cannot read camera")
            break

        cv2.imshow("Driver Safety System", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    start_camera()

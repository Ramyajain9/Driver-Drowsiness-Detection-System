
import cv2
import mediapipe as mp
import math
import serial
import time

# Arduino connection
SERIAL_PORT = "COM3"  # Change this to your Arduino port
BAUD_RATE = 9600

arduino = None

try:
    arduino = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print("Arduino connected successfully")
except Exception:
    print("Arduino not connected. Camera mode only.")

# Initialize MediaPipe
mp_face_mesh = mp.solutions.face_mesh

face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# Eye landmark points
LEFT_EYE = [362, 385, 387, 263, 373, 380]
RIGHT_EYE = [33, 160, 158, 133, 153, 144]

# Detection thresholds
EYE_THRESHOLD = 0.22
MOUTH_THRESHOLD = 0.06

CLOSED_FRAMES = 20
YAWN_FRAMES = 15
HEAD_FRAMES = 15

eye_counter = 0
yawn_counter = 0
head_counter = 0

head_baseline = None
previous_alert = False


# Calculate distance between two points
def calculate_distance(p1, p2):
    return math.dist(p1, p2)


# Calculate Eye Aspect Ratio
def calculate_eye_ratio(landmarks, points):

    p = [(landmarks[i].x, landmarks[i].y) for i in points]

    vertical1 = calculate_distance(p[1], p[5])
    vertical2 = calculate_distance(p[2], p[4])
    horizontal = calculate_distance(p[0], p[3])

    if horizontal == 0:
        return 0

    return (vertical1 + vertical2) / (2 * horizontal)


# Calculate Mouth Opening Ratio
def calculate_mouth_ratio(landmarks):

    top = landmarks[13]
    bottom = landmarks[14]
    left = landmarks[78]
    right = landmarks[308]

    vertical = calculate_distance(
        (top.x, top.y),
        (bottom.x, bottom.y)
    )

    horizontal = calculate_distance(
        (left.x, left.y),
        (right.x, right.y)
    )

    if horizontal == 0:
        return 0

    return vertical / horizontal


# Start webcam
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not found")
    if arduino:
        arduino.close()
    raise SystemExit

print("Driver Drowsiness Detection Started")

try:

    while True:

        success, frame = camera.read()

        if not success:
            break

        frame = cv2.flip(frame, 1)

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = face_mesh.process(rgb_frame)

        drowsy = False
        status = "DRIVER ALERT"

        if results.multi_face_landmarks:

            for face in results.multi_face_landmarks:

                landmarks = face.landmark

                # Eye detection
                left_ear = calculate_eye_ratio(
                    landmarks, LEFT_EYE
                )

                right_ear = calculate_eye_ratio(
                    landmarks, RIGHT_EYE
                )

                ear = (left_ear + right_ear) / 2

                # Yawning detection
                mar = calculate_mouth_ratio(landmarks)

                # Head movement detection
                nose = landmarks[1]
                left_eye = landmarks[33]
                right_eye = landmarks[263]
                forehead = landmarks[10]
                chin = landmarks[152]

                eye_mid_y = (
                    left_eye.y + right_eye.y
                ) / 2

                face_height = abs(chin.y - forehead.y)

                head_ratio = (
                    (nose.y - eye_mid_y) / face_height
                    if face_height > 0 else 0
                )

                if head_baseline is None:
                    head_baseline = head_ratio

                # Update normal head position
                if ear >= EYE_THRESHOLD and mar < MOUTH_THRESHOLD:
                    head_baseline = (
                        0.98 * head_baseline +
                        0.02 * head_ratio
                    )

                # Eye closure counter
                if ear < EYE_THRESHOLD:
                    eye_counter += 1
                else:
                    eye_counter = 0

                # Yawning counter
                if mar > MOUTH_THRESHOLD:
                    yawn_counter += 1
                else:
                    yawn_counter = 0

                # Head movement counter
                if abs(head_ratio - head_baseline) > 0.12:
                    head_counter += 1
                else:
                    head_counter = 0

                # Drowsiness decision
                if (
                    eye_counter >= CLOSED_FRAMES or
                    yawn_counter >= YAWN_FRAMES or
                    head_counter >= HEAD_FRAMES
                ):
                    drowsy = True
                    status = "DROWSINESS DETECTED!"

                # Display detection values
                cv2.putText(
                    frame,
                    f"Eye Ratio: {ear:.2f}",
                    (20, 90),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Mouth Ratio: {mar:.2f}",
                    (20, 120),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

        else:
            status = "FACE NOT DETECTED"

        # Send commands to Arduino
        if drowsy != previous_alert:

            if arduino:
                if drowsy:
                    arduino.write(b'D')
                else:
                    arduino.write(b'A')

            previous_alert = drowsy

        # Display status
        color = (0, 0, 255) if drowsy else (0, 255, 0)

        cv2.putText(
            frame,
            status,
            (20, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            color,
            2
        )

        cv2.imshow(
            "Driver Drowsiness Detection",
            frame
        )

        # Press Q to exit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:

    if arduino:
        arduino.write(b'A')
        arduino.close()

    camera.release()
    face_mesh.close()
    cv2.destroyAllWindows()

    print("System stopped")

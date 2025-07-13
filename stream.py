# Installation:
# sudo apt update
# pip install flask-socketio mediapipe flask-socketio flask

from flask import Flask, render_template, Response
from flask_socketio import SocketIO
import cv2
import mediapipe as mp

app = Flask(__name__, template_folder='templates', static_folder='static')
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize MediaPipe Hands
mp_hands = mp.solutions.hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.5
)

# Initialize webcam capture
cap = cv2.VideoCapture(1)
if not cap.isOpened():
    raise RuntimeError("Could not open webcam")

# MJPEG generator for webcam stream with hand bounding box overlay
def gen():
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        height, width, _ = frame.shape

        # Convert to RGB for hand detection
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = mp_hands.process(rgb)

        # If a hand is detected, draw a bounding box
        if results.multi_hand_landmarks:
            landmarks = results.multi_hand_landmarks[0].landmark
            xs = [int(lm.x * width) for lm in landmarks]
            ys = [int(lm.y * height) for lm in landmarks]
            x_min, x_max = min(xs), max(xs)
            y_min, y_max = min(ys), max(ys)
            # Draw rectangle around hand (green, 2px thick)
            cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), (0, 255, 0), 2)

        # Encode frame as JPEG
        ret2, jpeg = cv2.imencode('.jpg', frame)
        if not ret2:
            continue

        # Yield multipart HTTP response
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n'
        )

# Background task: hand-tracking loop for WebSocket coords
def hand_tracking_loop():
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = mp_hands.process(rgb)
        if results.multi_hand_landmarks:
            lm = results.multi_hand_landmarks[0].landmark[9]  # palm center
            height, width, _ = frame.shape
            landmarks = results.multi_hand_landmarks[0].landmark
            xs = [int(lm.x * width) for lm in landmarks]
            ys = [int(lm.y * height) for lm in landmarks]
            x_min, x_max = min(xs), max(xs)
            y_min, y_max = min(ys), max(ys)
            y_height = y_max - y_min
            socketio.emit('hand', {'x': lm.x, 'y': lm.y, 'size': y_height, 'max': height})
        socketio.sleep(0.03)  # ~30 FPS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Start hand-tracker WebSocket emitter in the background
    socketio.start_background_task(hand_tracking_loop)
    # Run Flask+SocketIO server
    socketio.run(app, host='0.0.0.0', port=5020)

# Installation:
# sudo apt update
# pip install flask-socketio mediapipe flask

from flask import Flask, render_template, Response
from flask_socketio import SocketIO
import cv2
import threading, time
import mediapipe as mp

app = Flask(__name__, template_folder='templates', static_folder='static')
socketio = SocketIO(app, cors_allowed_origins="*")

# ---- Camera init (single owner) ----
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Could not open webcam")
# Reduce buffering if backend supports it (best-effort, safe if ignored)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

# ---- Shared state ----
frame_lock = threading.Lock()
latest_frame = None  # BGR frame

bbox_lock = threading.Lock()
latest_bbox = None   # (x_min, y_min, x_max, y_max) or None

def capture_loop():
    """Sole reader of the camera. Publishes latest_frame."""
    global latest_frame
    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.01)
            continue
        with frame_lock:
            # copy so downstream mutations never touch the camera buffer
            latest_frame = frame.copy()

def hand_tracking_loop():
    """Reads copies of latest_frame, runs MediaPipe, publishes bbox + emits coords."""
    global latest_bbox
    with mp.solutions.hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.5
    ) as hands:
        while True:
            # get a snapshot
            with frame_lock:
                frame = None if latest_frame is None else latest_frame.copy()

            if frame is None:
                socketio.sleep(0.01)
                continue

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            bbox = None
            if results.multi_hand_landmarks:
                lms = results.multi_hand_landmarks[0].landmark
                h, w, _ = frame.shape
                xs = [int(p.x * w) for p in lms]
                ys = [int(p.y * h) for p in lms]
                x_min, x_max = max(min(xs), 0), min(max(xs), w - 1)
                y_min, y_max = max(min(ys), 0), min(max(ys), h - 1)
                bbox = (x_min, y_min, x_max, y_max)

                # choose a stable landmark (9 ~ mid palm-ish) for coords
                c = lms[9]
                size = y_max - y_min
                socketio.emit('hand', {'x': c.x, 'y': c.y, 'size': size, 'max': h})

            with bbox_lock:
                latest_bbox = bbox

            socketio.sleep(0.03)  # ~33 Hz

# MJPEG generator uses shared latest_frame + latest_bbox (no camera access, no mediapipe)
def gen():
    import numpy as np
    while True:
        with frame_lock:
            frame = None if latest_frame is None else latest_frame.copy()
        if frame is None:
            time.sleep(0.01)
            continue

        with bbox_lock:
            bbox = latest_bbox

        if bbox:
            x_min, y_min, x_max, y_max = bbox
            cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), (0, 255, 0), 2)

        ok, jpeg = cv2.imencode('.jpg', frame)
        if not ok:
            continue

        chunk = (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n'
        )
        yield chunk

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Start the single capture thread
    t = threading.Thread(target=capture_loop, daemon=True)
    t.start()

    # Start MediaPipe background task (separate from capture thread)
    socketio.start_background_task(hand_tracking_loop)

    try:
        socketio.run(app, host='0.0.0.0', port=5020)
    finally:
        # Cleanup on shutdown
        try:
            cap.release()
        except Exception:
            pass

"""YOLO11n + Picamera2 + PCA9685 + Flask + TCP Unity integration."""
import socket, threading, time
import cv2, board
from flask import Flask, Response
from picamera2 import Picamera2
from ultralytics import YOLO
from servo_control import PanTiltController

# Recorded project configuration
WIDTH, HEIGHT = 640, 480
MODEL_PATH = "yolo11n.pt"
TARGET_NAME = "bottle"
CONFIDENCE = 0.45
PAN_CHANNEL, TILT_CHANNEL = 0, 1
MIN_PULSE, MAX_PULSE, CENTER_PULSE = 1000, 2000, 1500
DEADBAND_X, DEADBAND_Y = 18, 18
GAIN, MAX_STEP, MIN_STEP = 0.12, 20, 2
PAN_DIRECTION, TILT_DIRECTION = -1, 1
ROTATE_CAMERA = True
DELL_IP, TCP_PORT = "10.42.0.1", 5005

app = Flask(__name__)
frame_lock = threading.Lock()
stream_state = {"jpeg": None}
tcp_lock = threading.Lock()
tcp_socket = None
tcp_connected = False
tcp_running = True
tracking_enabled = False
target_lock = threading.Lock()


def get_target():
    with target_lock:
        return TARGET_NAME


def set_target(name):
    global TARGET_NAME
    with target_lock:
        TARGET_NAME = name


@app.route("/")
def index():
    return '<html><body><h3>Raspberry Pi Camera</h3><img src="/video"></body></html>'


@app.route("/video")
def video():
    def generate():
        while True:
            with frame_lock:
                jpeg = stream_state["jpeg"]
            if jpeg:
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
            time.sleep(0.03)
    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/snapshot")
def snapshot():
    with frame_lock:
        jpeg = stream_state["jpeg"]
    return Response(jpeg, mimetype="image/jpeg") if jpeg else ("Camera not ready", 503)


def run_flask():
    app.run(host="0.0.0.0", port=5000, threaded=True, use_reloader=False)


def handle_command(line):
    global tracking_enabled
    line = line.strip()
    if line == "START":
        tracking_enabled = True
        print("Unity command: START")
    elif line == "STOP":
        tracking_enabled = False
        print("Unity command: STOP - hold position")
    elif line.startswith("TARGET,"):
        name = line.split(",", 1)[1].strip().lower()
        if name:
            set_target(name)
            print("New target:", name)


def tcp_client():
    global tcp_socket, tcp_connected
    while tcp_running:
        sock = None
        try:
            print(f"Connecting to Unity {DELL_IP}:{TCP_PORT}")
            sock = socket.create_connection((DELL_IP, TCP_PORT), timeout=5)
            sock.settimeout(0.5)
            with tcp_lock:
                tcp_socket, tcp_connected = sock, True
            print("TCP connected to Unity!")
            buffer = ""
            while tcp_running:
                try:
                    data = sock.recv(1024)
                    if not data:
                        break
                    buffer += data.decode("utf-8", errors="ignore")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        if line.strip():
                            handle_command(line)
                except socket.timeout:
                    continue
        except Exception as exc:
            if tcp_running:
                print("TCP connection error:", exc)
        finally:
            with tcp_lock:
                tcp_connected = False
                if tcp_socket is sock:
                    tcp_socket = None
            if sock:
                try: sock.close()
                except OSError: pass
        if tcp_running:
            time.sleep(2)


def send_telemetry(detected, servos):
    with tcp_lock:
        sock = tcp_socket if tcp_connected else None
    if sock is None:
        return
    pan, tilt = servos.get_estimated_angles()
    try:
        sock.sendall(f"1,{int(detected)},{pan:.1f},{tilt:.1f}\n".encode())
    except OSError as exc:
        print("Telemetry error:", exc)


def calculate_step(error):
    return max(MIN_STEP, min(MAX_STEP, int(abs(error) * GAIN)))


def select_target(result, model, wanted):
    if result.boxes is None:
        return None
    candidates = []
    for box in result.boxes:
        class_id = int(box.cls[0].item())
        if str(model.names[class_id]).lower() != wanted.lower():
            continue
        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        confidence = float(box.conf[0].item())
        area = max(0, x2-x1) * max(0, y2-y1)
        candidates.append((area, x1, y1, x2, y2, confidence))
    if not candidates:
        return None
    _, x1, y1, x2, y2, conf = max(candidates, key=lambda item: item[0])
    return x1, y1, x2, y2, conf


def move_camera(cx, cy, servos):
    ex, ey = cx - WIDTH//2, cy - HEIGHT//2
    pan_step = 0
    tilt_step = 0
    if abs(ex) > DEADBAND_X:
        pan_step = calculate_step(ex) * PAN_DIRECTION * (1 if ex > 0 else -1)
    if abs(ey) > DEADBAND_Y:
        tilt_step = calculate_step(ey) * TILT_DIRECTION * (1 if ey > 0 else -1)
    servos.move_by(pan_step, tilt_step)
    return ex, ey


def main():
    global tcp_running
    camera = servos = None
    try:
        servos = PanTiltController(board.I2C(), PAN_CHANNEL, TILT_CHANNEL,
                                   min_pulse_us=MIN_PULSE, max_pulse_us=MAX_PULSE,
                                   center_pulse_us=CENTER_PULSE)
        camera = Picamera2()
        camera.configure(camera.create_video_configuration(
            main={"size": (WIDTH, HEIGHT), "format": "RGB888"}))
        camera.start()
        time.sleep(2)
        model = YOLO(MODEL_PATH)
        threading.Thread(target=run_flask, daemon=True).start()
        threading.Thread(target=tcp_client, daemon=True).start()
        print(f"Ready. Video: http://<PI_IP>:5000/  Unity TCP: {DELL_IP}:{TCP_PORT}")
        last_time = time.time()

        while True:
            frame = camera.capture_array()
            if ROTATE_CAMERA:
                frame = cv2.rotate(frame, cv2.ROTATE_180)
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            result = model.predict(frame, imgsz=640, conf=CONFIDENCE, verbose=False)[0]
            output = frame.copy()
            target = select_target(result, model, get_target())
            detected = target is not None

            if detected:
                x1, y1, x2, y2, conf = target
                cx, cy = (x1+x2)//2, (y1+y2)//2
                cv2.rectangle(output, (x1,y1), (x2,y2), (0,255,0), 2)
                cv2.circle(output, (cx,cy), 5, (0,0,255), -1)
                cv2.circle(output, (WIDTH//2,HEIGHT//2), 5, (255,0,0), -1)
                if tracking_enabled:
                    ex, ey = move_camera(cx, cy, servos)
                    status = f"{get_target().upper()} | Error: ({ex},{ey}) | Conf: {conf:.2f}"
                else:
                    status = f"{get_target().upper()} DETECTED - TRACKING STOPPED"
                cv2.putText(output, status, (10,30), cv2.FONT_HERSHEY_SIMPLEX, .55, (0,255,0), 2)
            else:
                status = f"{get_target().upper()} LOST - HOLD POSITION"
                cv2.putText(output, status, (10,30), cv2.FONT_HERSHEY_SIMPLEX, .6, (0,0,255), 2)

            pan_us, tilt_us = servos.get_pulses()
            now = time.time()
            fps = 1.0 / max(now-last_time, 1e-6)
            last_time = now
            cv2.putText(output, f"FPS: {fps:.2f} | PAN: {pan_us}us | TILT: {tilt_us}us",
                        (10, HEIGHT-12), cv2.FONT_HERSHEY_SIMPLEX, .45, (255,255,255), 1)
            send_telemetry(detected, servos)
            ok, encoded = cv2.imencode(".jpg", output, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            if ok:
                with frame_lock:
                    stream_state["jpeg"] = encoded.tobytes()
            print(status)
            print(f"FPS: {fps:.2f} | PAN: {pan_us}us | TILT: {tilt_us}us")

    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        tcp_running = False
        if camera is not None:
            try: camera.stop()
            except Exception: pass
        if servos is not None:
            try:
                servos.center()
                time.sleep(.3)
                servos.deinit()
            except Exception as exc:
                print("Servo cleanup:", exc)
        print("System stopped.")


if __name__ == "__main__":
    main()

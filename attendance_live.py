# attendance_live.py
# Robust live attendance with phone camera (URL) + OpenCV fallback + MJPEG fallback
# Ensures contiguous arrays for dlib face_encodings to avoid TypeError.

import os
import time
import cv2
import numpy as np
import requests
import face_recognition
from datetime import datetime, date
from sqlalchemy import text
from models import get_session, Encoding
from utils import unpickle_encoding
from config import CAMERA_URL, CAMERA_INDEX, CAMERA_ID, TOLERANCE, FRAME_RESIZE

# Camera helpers
def try_capture(source, backend=None, retries=3, delay=0.1):
    try:
        cap = cv2.VideoCapture(source) if backend is None else cv2.VideoCapture(source, backend)
    except Exception:
        return None
    if not cap.isOpened():
        return None
    for _ in range(retries):
        ret, frame = cap.read()
        if ret and frame is not None:
            return cap
        time.sleep(delay)
    try:
        cap.release()
    except Exception:
        pass
    return None

def get_capture():
    if CAMERA_URL:
        print("Trying phone URL:", CAMERA_URL)
        for backend in (None, cv2.CAP_FFMPEG, cv2.CAP_DSHOW):
            cap = try_capture(CAMERA_URL, backend=backend, retries=4, delay=0.12)
            print(f"  backend {backend} ->", "OK" if cap else "failed")
            if cap:
                return cap
        print("OpenCV URL attempts failed to yield frames")
    print("Trying webcam index:", CAMERA_INDEX)
    cap = try_capture(CAMERA_INDEX, backend=cv2.CAP_DSHOW, retries=4, delay=0.12)
    if cap:
        return cap
    print("No OpenCV capture available; will use MJPEG HTTP fallback")
    return None

def mjpeg_frame_generator(url, timeout=5):
    try:
        r = requests.get(url, stream=True, timeout=timeout)
    except Exception as e:
        print("MJPEG connect failed:", e)
        return
    bytes_buf = b""
    try:
        for chunk in r.iter_content(chunk_size=1024):
            if not chunk:
                continue
            bytes_buf += chunk
            a = bytes_buf.find(b'\xff\xd8')
            b = bytes_buf.find(b'\xff\xd9')
            if a != -1 and b != -1 and b > a:
                jpg = bytes_buf[a:b+2]
                bytes_buf = bytes_buf[b+2:]
                img = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
                if img is None:
                    continue
                yield True, img
    finally:
        try:
            r.close()
        except Exception:
            pass

# DB helpers
def load_known_faces(session):
    rows = session.query(Encoding).all()
    encodings = []
    ids = []
    names = []
    rolls = []
    for r in rows:
        try:
            enc = unpickle_encoding(r.encoding)
        except Exception:
            continue
        encodings.append(enc)
        ids.append(r.student_id)
        try:
            names.append(r.student.name)
            rolls.append(r.student.roll)
        except Exception:
            names.append("Unknown")
            rolls.append("Unknown")
    if len(encodings) == 0:
        return np.array([]), [], [], []
    return np.array(encodings), ids, names, rolls

def mark_attendance(session, student_id, confidence):
    today = date.today().isoformat()
    now = datetime.now().strftime("%H:%M:%S")

    existing = session.execute(
        text("SELECT id FROM attendance WHERE student_id=:sid AND date=:d"),
        {"sid": student_id, "d": today}
    ).first()
    if existing:
        return False

    session.execute(
        text("INSERT INTO attendance (student_id, date, time, camera_id, confidence) "
             "VALUES (:sid, :d, :t, :cam, :conf)"),
        {"sid": student_id, "d": today, "t": now, "cam": CAMERA_ID, "conf": float(confidence)}
    )
    session.commit()
    return True

# Main loop
def main():
    session = get_session()
    known_encs, ids, names, rolls = load_known_faces(session)

    print(f"\nLoaded {len(known_encs)} face encodings from database.")
    if len(known_encs) == 0:
        print("❌ No encodings found in DB. Please run enroll_student.py and add at least one student.")
        session.close()
        return

    print("Starting camera feed... Press 'q' to exit.\n")
    cap = get_capture()
    recognized_today = set()

    win_name = "Live Attendance - Press 'q' to Quit"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, 960, 540)
    cv2.moveWindow(win_name, 100, 100)
    try:
        cv2.setWindowProperty(win_name, cv2.WND_PROP_TOPMOST, 1)
    except Exception:
        pass

    try:
        if cap is None and CAMERA_URL:
            gen = mjpeg_frame_generator(CAMERA_URL)
            for ok, frame in gen:
                if not ok:
                    continue
                frame = np.ascontiguousarray(frame, dtype=np.uint8)
                small = cv2.resize(frame, (0, 0), fx=FRAME_RESIZE, fy=FRAME_RESIZE)
                rgb_small = small[:, :, ::-1]
                rgb_small = np.ascontiguousarray(rgb_small, dtype=np.uint8)

                boxes = face_recognition.face_locations(rgb_small)
                boxes = [tuple(int(x) for x in b) for b in boxes]
                encs = face_recognition.face_encodings(rgb_small, known_face_locations=boxes)

                for (top, right, bottom, left), enc in zip(boxes, encs):
                    label = "Unknown"
                    if known_encs.size > 0:
                        distances = face_recognition.face_distance(known_encs, enc)
                        best_index = np.argmin(distances)
                        best_distance = float(distances[best_index])
                        confidence = 1.0 - best_distance

                        if best_distance <= TOLERANCE:
                            sid = ids[best_index]
                            name = names[best_index]
                            roll = rolls[best_index]
                            label = f"{name} ({roll}) {confidence:.2f}"

                            if sid not in recognized_today:
                                if confidence < 0.6:
                                    os.makedirs("low_confidence", exist_ok=True)
                                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                                    cv2.imwrite(f"low_confidence/{name}_{ts}.jpg", frame)
                                if mark_attendance(session, sid, confidence):
                                    print(f"✔ Marked {name} ({roll}) at {datetime.now().strftime('%H:%M:%S')} conf={confidence:.2f}")
                                recognized_today.add(sid)
                        else:
                            label = f"Unknown {best_distance:.2f}"

                    scale = 1.0 / FRAME_RESIZE
                    top = int(top * scale)
                    right = int(right * scale)
                    bottom = int(bottom * scale)
                    left = int(left * scale)

                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    cv2.putText(frame, label, (left, max(20, top - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

                cv2.imshow(win_name, frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        else:
            while True:
                ret, frame = cap.read()
                if not ret:
                    time.sleep(0.05)
                    continue

                frame = np.ascontiguousarray(frame, dtype=np.uint8)
                small = cv2.resize(frame, (0, 0), fx=FRAME_RESIZE, fy=FRAME_RESIZE)
                rgb_small = small[:, :, ::-1]
                rgb_small = np.ascontiguousarray(rgb_small, dtype=np.uint8)

                boxes = face_recognition.face_locations(rgb_small)
                boxes = [tuple(int(x) for x in b) for b in boxes]
                encs = face_recognition.face_encodings(rgb_small, known_face_locations=boxes)

                for (top, right, bottom, left), enc in zip(boxes, encs):
                    label = "Unknown"
                    if known_encs.size > 0:
                        distances = face_recognition.face_distance(known_encs, enc)
                        best_index = np.argmin(distances)
                        best_distance = float(distances[best_index])
                        confidence = 1.0 - best_distance

                        if best_distance <= TOLERANCE:
                            sid = ids[best_index]
                            name = names[best_index]
                            roll = rolls[best_index]
                            label = f"{name} ({roll}) {confidence:.2f}"

                            if sid not in recognized_today:
                                if confidence < 0.6:
                                    os.makedirs("low_confidence", exist_ok=True)
                                    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                                    cv2.imwrite(f"low_confidence/{name}_{ts}.jpg", frame)
                                if mark_attendance(session, sid, confidence):
                                    print(f"✔ Marked {name} ({roll}) at {datetime.now().strftime('%H:%M:%S')} conf={confidence:.2f}")
                                recognized_today.add(sid)
                        else:
                            label = f"Unknown {best_distance:.2f}"

                    scale = 1.0 / FRAME_RESIZE
                    top = int(top * scale)
                    right = int(right * scale)
                    bottom = int(bottom * scale)
                    left = int(left * scale)

                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    cv2.putText(frame, label, (left, max(20, top - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

                cv2.imshow(win_name, frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

    finally:
        try:
            if cap is not None:
                cap.release()
        except Exception:
            pass
        cv2.destroyAllWindows()
        session.close()

if __name__ == "__main__":
    main()

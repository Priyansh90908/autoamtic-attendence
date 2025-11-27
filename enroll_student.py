import os
import cv2
import pickle
import time
import requests
import numpy as np
import face_recognition
from datetime import datetime
from models import Student, Encoding, get_session
from config import CAMERA_URL, CAMERA_INDEX, IMAGES_DIR, FRAME_RESIZE

# ==================================================================================
# ADVANCED CAMERA HANDLING
# ==================================================================================

def try_capture(source, backend=None):
    try:
        cap = cv2.VideoCapture(source) if backend is None else cv2.VideoCapture(source, backend)
    except Exception:
        return None

    if not cap.isOpened():
        return None

    # Try reading a few frames
    for _ in range(4):
        ret, frame = cap.read()
        if ret and frame is not None:
            return cap
        time.sleep(0.12)

    try:
        cap.release()
    except Exception:
        pass
    return None


def mjpeg_fallback(url):
    print("▶ Using MJPEG fallback...")
    try:
        r = requests.get(url, stream=True, timeout=5)
    except Exception as e:
        print("MJPEG connect failed:", e)
        return

    buffer = b""
    try:
        for chunk in r.iter_content(chunk_size=1024):
            if not chunk:
                continue
            buffer += chunk
            a = buffer.find(b'\xff\xd8')
            b = buffer.find(b'\xff\xd9')
            if a != -1 and b != -1 and b > a:
                jpg = buffer[a:b+2]
                buffer = buffer[b+2:]
                frame = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), 1)
                if frame is not None:
                    yield frame
    finally:
        try:
            r.close()
        except Exception:
            pass


def get_capture():
    if CAMERA_URL:
        print("▶ Trying phone camera:", CAMERA_URL)
        for backend in (None, cv2.CAP_FFMPEG, cv2.CAP_DSHOW):
            cap = try_capture(CAMERA_URL, backend)
            print(f"  backend {backend} ->", "OK" if cap else "failed")
            if cap:
                print("✔ Phone camera connected")
                return cap
        print("⚠ Phone camera failed via OpenCV. Switching to MJPEG fallback...")
        return None

    print("▶ Using webcam index:", CAMERA_INDEX)
    return try_capture(CAMERA_INDEX, cv2.CAP_DSHOW)


# ==================================================================================
# ENROLLMENT LOGIC
# ==================================================================================

def ensure_student(session, roll, name, notes=""):
    student = session.query(Student).filter_by(roll=roll).first()
    if student:
        print("ℹ Student already exists → using existing entry")
        return student
    student = Student(roll=roll, name=name, notes=notes)
    session.add(student)
    session.commit()
    print("✔ Student created in DB")
    return student


def save_encoding(session, sid, enc):
    data = pickle.dumps(enc)
    e = Encoding(student_id=sid, encoding=data)
    session.add(e)
    session.commit()


def enroll_from_camera(student, session, samples=3):
    os.makedirs(IMAGES_DIR, exist_ok=True)

    cap = get_capture()
    collected = 0

    print("\n━━━━━━━━ ENROLLMENT STARTED ━━━━━━━━")
    print("Look at the camera...")

    if cap:
        # Normal OpenCV capture mode
        try:
            while collected < samples:
                ret, frame = cap.read()
                if not ret or frame is None:
                    time.sleep(0.05)
                    continue

                frame = np.ascontiguousarray(frame, dtype=np.uint8)
                small = cv2.resize(frame, (0, 0), fx=FRAME_RESIZE, fy=FRAME_RESIZE)
                rgb = small[:, :, ::-1]
                rgb = np.ascontiguousarray(rgb, dtype=np.uint8)

                boxes = face_recognition.face_locations(rgb)
                boxes = [tuple(int(x) for x in b) for b in boxes]
                encs = face_recognition.face_encodings(rgb, known_face_locations=boxes)

                if encs:
                    enc = encs[0]
                    save_encoding(session, student.id, enc)

                    name = f"{student.roll}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                    path = os.path.join(IMAGES_DIR, name)
                    cv2.imwrite(path, frame)

                    collected += 1
                    print(f"✔ Sample {collected}/{samples} saved → {path}")

                cv2.imshow("Enrollment", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        finally:
            cap.release()
            cv2.destroyAllWindows()

        print("✔ Enrollment done!")
        return

    # MJPEG fallback mode
    for frame in mjpeg_fallback(CAMERA_URL):
        frame = np.ascontiguousarray(frame, dtype=np.uint8)
        small = cv2.resize(frame, (0, 0), fx=FRAME_RESIZE, fy=FRAME_RESIZE)
        rgb = small[:, :, ::-1]
        rgb = np.ascontiguousarray(rgb, dtype=np.uint8)

        boxes = face_recognition.face_locations(rgb)
        boxes = [tuple(int(x) for x in b) for b in boxes]
        encs = face_recognition.face_encodings(rgb, known_face_locations=boxes)

        if encs:
            enc = encs[0]
            save_encoding(session, student.id, enc)

            name = f"{student.roll}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            path = os.path.join(IMAGES_DIR, name)
            cv2.imwrite(path, frame)

            collected += 1
            print(f"✔ Sample {collected}/{samples} saved → {path}")

        cv2.imshow("Enrollment", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        if collected >= samples:
            break

    cv2.destroyAllWindows()
    print("✔ Enrollment completed (MJPEG fallback)!")


if __name__ == "__main__":
    session = get_session()

    roll = input("Enter roll: ")
    name = input("Enter name: ")
    notes = input("Notes: ")

    student = ensure_student(session, roll, name, notes)
    enroll_from_camera(student, session)

    session.close()

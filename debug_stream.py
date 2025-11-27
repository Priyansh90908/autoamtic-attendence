# debug_stream.py
import cv2, time, requests, numpy as np
from config import CAMERA_URL, CAMERA_INDEX

print("CAMERA_URL:", CAMERA_URL)
print("CAMERA_INDEX:", CAMERA_INDEX)

def try_cv(url_or_index):
    print("Trying OpenCV VideoCapture with:", url_or_index)
    if isinstance(url_or_index, str):
        cap = cv2.VideoCapture(url_or_index)
    else:
        cap = cv2.VideoCapture(url_or_index, cv2.CAP_DSHOW)
    print("cap.isOpened():", cap.isOpened())
    if not cap.isOpened():
        return False
    ret, frame = cap.read()
    print("read returned:", ret)
    if ret and frame is not None:
        cv2.namedWindow("DEBUG", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("DEBUG", 960, 540)
        cv2.imshow("DEBUG", frame)
        print("Showing window - press any key in the window to close")
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    cap.release()
    return ret

# 1) try cv with URL
if CAMERA_URL:
    ok = try_cv(CAMERA_URL)
    if ok:
        print("SUCCESS: OpenCV read URL")
    else:
        print("OpenCV could not read URL")

# 2) try cv with index
ok2 = try_cv(CAMERA_INDEX)
if ok2:
    print("SUCCESS: OpenCV read index")
else:
    print("OpenCV could not read index")

# 3) try raw MJPEG fetch (requests)
if CAMERA_URL:
    print("Trying MJPEG fetch via requests...")
    try:
        r = requests.get(CAMERA_URL, stream=True, timeout=5)
        data = r.raw.read(1024)
        print("connected requests, read bytes:", len(data))
        r.close()
    except Exception as e:
        print("requests fetch failed:", e)
print("Debug complete")

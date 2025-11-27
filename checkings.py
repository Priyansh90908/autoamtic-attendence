import cv2
URL = "http://192.168.1.4:4747/video"   # <-- replace if your phone shows different IP
print("Testing URL:", URL)
cap = cv2.VideoCapture(URL)
print("cap.isOpened():", cap.isOpened())
if cap.isOpened():
    ret, frame = cap.read()
    print("read:", ret, "frame is None?:", frame is None)
cap.release()
import cv2
url = "http://192.168.1.4:4747/video"
print("Opening URL:", url)
cap = cv2.VideoCapture(url)
print("opened:", cap.isOpened())
ret, frame = cap.read()
print("read:", ret)
if ret:
    cv2.imshow("phone stream test", frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
cap.release()

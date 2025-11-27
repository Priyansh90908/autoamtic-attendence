# config.py
import os
from dotenv import load_dotenv

load_dotenv()

# -----------------------
# Database Config
# -----------------------
DB_USER = os.getenv("DB_USER", "")
DB_PASS = os.getenv("DB_PASS", "")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "")

DATABASE_URL = (
    f"mysql+mysqlconnector://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# -----------------------
# Camera Config
# -----------------------
CAMERA_URL = os.getenv("CAMERA_URL", "")     # phone camera URL (e.g. http://192.168.1.4:4747/video)
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
CAMERA_ID = os.getenv("CAMERA_ID", "cam0")   # a short id stored in attendance records
FRAME_RESIZE = float(os.getenv("FRAME_RESIZE", "0.5"))
TOLERANCE = float(os.getenv("TOLERANCE", "0.50"))

# -----------------------
# Dir for storing images
# -----------------------
IMAGES_DIR = os.getenv("IMAGES_DIR", "student_images")

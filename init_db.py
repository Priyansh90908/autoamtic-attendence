# init_db.py
import os
from models import Base, get_engine
from config import IMAGES_DIR

def main():
    # Create images directory if not exists
    if not os.path.exists(IMAGES_DIR):
        os.makedirs(IMAGES_DIR)
        print(f"Created directory: {IMAGES_DIR}")

    engine = get_engine()

    # Create all MySQL tables (students, encodings, attendance)
    Base.metadata.create_all(engine)
    print("✔ Database tables created successfully in MySQL!")

if __name__ == "__main__":
    main()

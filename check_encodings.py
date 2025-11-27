# check_encodings.py
from sqlalchemy import create_engine, text
from config import DATABASE_URL

engine = create_engine(DATABASE_URL)
with engine.connect() as conn:
    c = conn.execute(text("SELECT COUNT(*) AS c FROM encodings")).scalar()
    print("encodings count:", c)
    rows = conn.execute(text(
        "SELECT e.id, e.student_id, s.roll, s.name, LENGTH(e.encoding) AS bytes "
        "FROM encodings e JOIN students s ON s.id=e.student_id LIMIT 5"
    )).fetchall()
    print("sample rows:", rows)

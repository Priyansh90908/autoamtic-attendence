# utils.py
import pickle
import numpy as np
from models import Encoding, Student, get_session

# Convert numpy encoding → binary for database
def pickle_encoding(enc):
    return pickle.dumps(enc)

# Convert stored binary → numpy encoding
def unpickle_encoding(b):
    return pickle.loads(b)

# Load *all* face encodings + student info from DB
def load_all_known_encodings(session):
    rows = session.query(Encoding).join(Student).all()

    encodings = []
    student_ids = []
    student_names = []
    student_rolls = []

    for r in rows:
        try:
            enc = unpickle_encoding(r.encoding)
        except Exception:
            continue
        
        encodings.append(enc)
        student_ids.append(r.student_id)
        student_names.append(r.student.name)
        student_rolls.append(r.student.roll)

    return np.array(encodings), student_ids, student_names, student_rolls

# Convenience — get session quickly
def get_session_local():
    return get_session()

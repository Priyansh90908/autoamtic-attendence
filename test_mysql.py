import mysql.connector

try:
    conn = mysql.connector.connect(
        host="127.0.0.1",
        user="attend_user",
        password="priyansh",
        database="attendance_db"
    )
    print("MySQL Connected Successfully!")
except Exception as e:
    print("Error:", e)

import cv2
from pyzbar.pyzbar import decode
import sqlite3

def mark_attendance(student_id):
    conn = sqlite3.connect('attendance.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO attendance (student_id) VALUES (?)", (student_id,))
    conn.commit()
    conn.close()

def scan_qr():
    cap = cv2.VideoCapture(0)
    while True:
        ret, frame = cap.read()
        for code in decode(frame):
            student_id = code.data.decode('utf-8')
            mark_attendance(student_id)
            print("Attendance marked for:", student_id)
        cv2.imshow('QR Scanner', frame)
        if cv2.waitKey(1) == 27:  # Press ESC to exit
            break
    cap.release()
    cv2.destroyAllWindows()

scan_qr()

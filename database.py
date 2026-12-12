import sqlite3
import os

# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FOLDER = os.path.join(BASE_DIR, "database")

os.makedirs(DB_FOLDER, exist_ok=True)

DB_PATH = os.path.join(DB_FOLDER, "brain_tumor.db")


def create_table():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Patient information
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            patient_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # MRI prediction records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT,
            image_name TEXT,
            predicted_class TEXT,
            confidence REAL,
            prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            owner_username TEXT
        )
    """)

    # Add owner_username to an existing predictions table
    columns = [
        row[1] for row in
        cursor.execute("PRAGMA table_info(predictions)").fetchall()
    ]

    if "owner_username" not in columns:
        cursor.execute("""
            ALTER TABLE predictions
            ADD COLUMN owner_username TEXT
        """)

    # Doctor consultation records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS consultations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_username TEXT NOT NULL,
            doctor_username TEXT NOT NULL,
            appointment_id INTEGER,
            consultation_date TEXT,
            consultation_notes TEXT,
            follow_up_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Notifications
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'Unread',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def register_patient(username, patient_name):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO patients
        (username, patient_name)
        VALUES (?, ?)
    """, (username, patient_name))

    conn.commit()
    conn.close()


def save_prediction(name, image, result, confidence, owner_username=None):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO predictions
        (patient_name, image_name, predicted_class,
         confidence, owner_username)
        VALUES (?, ?, ?, ?, ?)
    """, (name, image, result, confidence, owner_username))

    conn.commit()
    conn.close()


def get_predictions(username=None, is_admin=False):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if is_admin:
        cursor.execute("""
            SELECT * FROM predictions
            ORDER BY id DESC
        """)

    elif username:
        cursor.execute("""
            SELECT * FROM predictions
            WHERE owner_username = ?
            ORDER BY id DESC
        """, (username,))

    else:
        # Do not expose all patient records by default
        conn.close()
        return []

    data = cursor.fetchall()
    conn.close()

    return data


def get_patient_details(username):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM patients
        WHERE username = ?
    """, (username,))

    data = cursor.fetchone()
    conn.close()

    return data
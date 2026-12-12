import streamlit as st
import sqlite3
import pandas as pd
import os
from datetime import date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "brain_tumor.db")


# --------------------------------
# CREATE TABLES
# --------------------------------

def create_appointment_table():

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT,
            doctor_specialty TEXT,
            appointment_date TEXT,
            appointment_time TEXT,
            contact_number TEXT,
            booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            doctor_name TEXT DEFAULT 'Not specified',
            status TEXT DEFAULT 'Pending',
            patient_username TEXT,
            slot_id INTEGER
        )
    """)

    columns = [
        row[1] for row in
        conn.execute("PRAGMA table_info(appointments)").fetchall()
    ]

    if "doctor_name" not in columns:
        conn.execute("""
            ALTER TABLE appointments
            ADD COLUMN doctor_name TEXT DEFAULT 'Not specified'
        """)

    if "status" not in columns:
        conn.execute("""
            ALTER TABLE appointments
            ADD COLUMN status TEXT DEFAULT 'Pending'
        """)

    if "patient_username" not in columns:
        conn.execute("""
            ALTER TABLE appointments
            ADD COLUMN patient_username TEXT
        """)

    if "slot_id" not in columns:
        conn.execute("""
            ALTER TABLE appointments
            ADD COLUMN slot_id INTEGER
        """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS doctor_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_name TEXT,
            available_date TEXT,
            available_time TEXT,
            status TEXT DEFAULT 'Available'
        )
    """)

    conn.execute("""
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


# --------------------------------
# LOAD DOCTORS
# --------------------------------

def load_doctors():

    doctors_path = os.path.join(BASE_DIR, "doctors.csv")

    df = pd.read_csv(
        doctors_path,
        encoding="utf-8-sig"
    )

    df.columns = (
        df.columns.str.strip()
        .str.replace(" ", "_")
        .str.lower()
    )

    required = ["doctor", "specialty", "hospital", "city"]

    for col in required:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    return df


# --------------------------------
# PATIENT APPOINTMENT BOOKING
# --------------------------------

def appointment_page():

    create_appointment_table()

    username = st.session_state.get("username")
    role = st.session_state.get("role")

    if not username or role != "Patient":
        st.error("Please log in using a patient account.")
        return

    st.title("📅 Doctor Recommendation & Appointment Booking")

    st.subheader("Patient Details")

    patient_name = st.text_input("Patient Name")

    patient_location = st.text_input(
        "Patient Location",
        placeholder="Example: Bengaluru"
    )

    try:

        doctors = load_doctors()

        if st.button("Search Doctors"):

            if not patient_name.strip() or not patient_location.strip():

                st.warning("Enter patient name and location.")

                st.session_state["booking_doctors"] = []

            else:

                matches = doctors[
                    doctors["city"].astype(str).str.strip().str.lower()
                    == patient_location.strip().lower()
                ]

                st.session_state["booking_doctors"] = (
                    matches.to_dict(orient="records")
                )

                st.session_state["booking_patient"] = patient_name.strip()

                if matches.empty:
                    st.warning("No doctors found in this location.")

        doctors_found = st.session_state.get(
            "booking_doctors", []
        )

        if doctors_found:

            st.subheader("Doctors in Your Location")

            for index, doctor_info in enumerate(doctors_found):

                with st.container(border=True):

                    st.write(f"### Doctor {index + 1}")

                    st.write("**Doctor Name:**", doctor_info["doctor"])
                    st.write("**Specialty:**", doctor_info["specialty"])
                    st.write("**Hospital:**", doctor_info["hospital"])
                    st.write("**City:**", doctor_info["city"])

                    if "contact" in doctor_info and pd.notna(doctor_info["contact"]):
                        st.write("**Contact:**", doctor_info["contact"])

            st.divider()

            st.subheader("Select Your Doctor")

            selected_index = st.radio(
                "Choose a doctor",
                options=range(len(doctors_found)),
                format_func=lambda i: (
                    f"{doctors_found[i]['doctor']} - "
                    f"{doctors_found[i]['specialty']}"
                ),
                key="selected_doctor_index"
            )

            doctor = doctors_found[selected_index]
            selected_doctor = doctor["doctor"]

            st.success(f"Selected Doctor: {selected_doctor}")

            # Get available slots
            conn = sqlite3.connect(DB_PATH)

            slots = pd.read_sql_query("""
                SELECT id, available_date, available_time
                FROM doctor_slots
                WHERE LOWER(TRIM(doctor_name)) = LOWER(TRIM(?))
                AND status = 'Available'
                ORDER BY available_date, available_time
            """, conn, params=(selected_doctor,))

            conn.close()

            slots = slots[
                slots["available_date"] >= str(date.today())
            ]

            if slots.empty:

                st.warning(
                    "No available slots currently. "
                    "Please check again later."
                )

            else:

                st.subheader("Available Appointment Slots")

                slot_options = [
                    (
                        row["id"],
                        row["available_date"],
                        row["available_time"]
                    )
                    for _, row in slots.iterrows()
                ]

                selected_slot = st.selectbox(
                    "Select Date and Time",
                    slot_options,
                    format_func=lambda slot:
                        f"{slot[1]} - {slot[2]}"
                )

                contact = st.text_input(
                    "Patient Contact Number"
                )

                if st.button("Submit Appointment Request"):

                    if not contact.strip():

                        st.warning("Enter contact number.")

                    else:

                        conn = sqlite3.connect(DB_PATH)
                        cursor = conn.cursor()

                        try:

                            # Reserve slot while request is pending
                            cursor.execute("""
                                UPDATE doctor_slots
                                SET status = 'Booked'
                                WHERE id = ?
                                AND status = 'Available'
                            """, (selected_slot[0],))

                            if cursor.rowcount == 1:

                                cursor.execute("""
                                    INSERT INTO appointments (
                                        patient_name,
                                        doctor_specialty,
                                        appointment_date,
                                        appointment_time,
                                        contact_number,
                                        doctor_name,
                                        status,
                                        patient_username,
                                        slot_id
                                    )
                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """, (
                                    st.session_state["booking_patient"],
                                    doctor["specialty"],
                                    selected_slot[1],
                                    selected_slot[2],
                                    contact.strip(),
                                    selected_doctor,
                                    "Pending",
                                    username,
                                    selected_slot[0]
                                ))

                                cursor.execute("""
                                    INSERT INTO notifications
                                    (username, message)
                                    VALUES (?, ?)
                                """, (
                                    "admin",
                                    f"New appointment request from "
                                    f"{st.session_state['booking_patient']} "
                                    f"for Dr. {selected_doctor}."
                                ))

                                conn.commit()

                                st.success(
                                    "Appointment request submitted successfully!"
                                )

                                st.info(
                                    "Your request is waiting for admin approval."
                                )

                                st.session_state.pop(
                                    "booking_doctors", None
                                )

                                st.rerun()

                            else:

                                conn.rollback()

                                st.error(
                                    "This slot is no longer available. "
                                    "Please select another slot."
                                )

                        except Exception as e:

                            conn.rollback()
                            st.error(f"Booking error: {e}")

                        finally:

                            conn.close()

    except Exception as e:

        st.error(f"Error: {e}")


# --------------------------------
# PATIENT APPOINTMENT HISTORY
# --------------------------------

def appointment_history():

    create_appointment_table()

    username = st.session_state.get("username")
    role = st.session_state.get("role")

    if not username or role != "Patient":
        st.error("Please log in using a patient account.")
        return

    st.title("📋 My Appointment History")

    conn = sqlite3.connect(DB_PATH)

    try:

        df = pd.read_sql_query("""
            SELECT
                id,
                doctor_name,
                doctor_specialty,
                appointment_date,
                appointment_time,
                status
            FROM appointments
            WHERE patient_username = ?
            ORDER BY id DESC
        """, conn, params=(username,))

    except Exception as e:

        st.error(f"Unable to load appointments: {e}")
        conn.close()
        return

    conn.close()

    if df.empty:

        st.info("You have not submitted any appointment requests.")
        return

    st.subheader("Your Appointment Records")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.write("Total Appointments:", len(df))

    st.divider()

    # Patient notifications
    st.subheader("🔔 Appointment Notifications")

    conn = sqlite3.connect(DB_PATH)

    notifications = pd.read_sql_query("""
        SELECT id, message, status, created_at
        FROM notifications
        WHERE username = ?
        ORDER BY id DESC
    """, conn, params=(username,))

    conn.close()

    if notifications.empty:

        st.info("No notifications available.")

    else:

        st.dataframe(
            notifications,
            use_container_width=True,
            hide_index=True
        )
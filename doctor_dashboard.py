import streamlit as st
import sqlite3
import pandas as pd
import os
from datetime import date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "brain_tumor.db")


# --------------------------------
# DATABASE SETUP
# --------------------------------

def create_availability_table():

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = sqlite3.connect(DB_PATH)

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

    conn.commit()
    conn.close()


# --------------------------------
# GET DOCTOR APPOINTMENTS
# --------------------------------

def get_appointments(doctor_name):

    conn = sqlite3.connect(DB_PATH)

    df = pd.read_sql_query("""
        SELECT *
        FROM appointments
        WHERE TRIM(LOWER(doctor_name)) = TRIM(LOWER(?))
        ORDER BY id DESC
    """, conn, params=(doctor_name,))

    conn.close()

    return df


# --------------------------------
# ADD AVAILABLE SLOT
# --------------------------------

def add_doctor_slot(doctor_name, available_date, available_time):

    conn = sqlite3.connect(DB_PATH)

    existing = conn.execute("""
        SELECT id FROM doctor_slots
        WHERE LOWER(TRIM(doctor_name)) = LOWER(TRIM(?))
        AND available_date = ?
        AND available_time = ?
    """, (
        doctor_name,
        str(available_date),
        available_time
    )).fetchone()

    if existing:
        conn.close()
        return False

    conn.execute("""
        INSERT INTO doctor_slots
        (doctor_name, available_date, available_time)
        VALUES (?, ?, ?)
    """, (
        doctor_name,
        str(available_date),
        available_time
    ))

    conn.commit()
    conn.close()

    return True


# --------------------------------
# SAVE CONSULTATION
# --------------------------------

def save_consultation(
    patient_username,
    doctor_username,
    appointment_id,
    notes,
    follow_up_date
):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:

        existing = cursor.execute("""
            SELECT id
            FROM consultations
            WHERE appointment_id = ?
            AND doctor_username = ?
        """, (
            appointment_id,
            doctor_username
        )).fetchone()

        if existing:

            cursor.execute("""
                UPDATE consultations
                SET consultation_date = ?,
                    consultation_notes = ?,
                    follow_up_date = ?
                WHERE id = ?
            """, (
                str(date.today()),
                notes,
                follow_up_date,
                existing[0]
            ))

        else:

            cursor.execute("""
                INSERT INTO consultations (
                    patient_username,
                    doctor_username,
                    appointment_id,
                    consultation_date,
                    consultation_notes,
                    follow_up_date
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                patient_username,
                doctor_username,
                appointment_id,
                str(date.today()),
                notes,
                follow_up_date
            ))

        conn.commit()
        return True

    except Exception as e:

        conn.rollback()
        st.error(f"Unable to save consultation: {e}")
        return False

    finally:

        conn.close()


# --------------------------------
# DOCTOR DASHBOARD
# --------------------------------

def doctor_dashboard():

    create_availability_table()

    if st.session_state.get("role") != "Doctor":
        st.error("Doctor access required.")
        return

    st.title("🩺 Doctor Dashboard")

    doctor_name = st.text_input(
        "Doctor Name",
        key="dashboard_doctor_name"
    )

    if not doctor_name.strip():

        st.info("Enter your doctor name to continue.")
        return

    df = get_appointments(doctor_name.strip())

    approved = df[
        df["status"].astype(str).str.strip().str.lower()
        == "approved"
    ]

    menu = st.sidebar.radio(
        "Doctor Menu",
        [
            "Dashboard",
            "Approved Appointments",
            "Manage Available Slots",
            "Consultation Records",
            "Appointment History"
        ]
    )

    # --------------------------------
    # DASHBOARD OVERVIEW
    # --------------------------------

    if menu == "Dashboard":

        st.subheader("Doctor Overview")

        col1, col2 = st.columns(2)

        col1.metric(
            "Total Appointments",
            len(df)
        )

        col2.metric(
            "Approved Appointments",
            len(approved)
        )

        st.info(
            "The Admin Dashboard manages appointment approval "
            "and rejection."
        )

    # --------------------------------
    # APPROVED APPOINTMENTS
    # --------------------------------

    elif menu == "Approved Appointments":

        st.subheader("📅 Approved Patient Appointments")

        if approved.empty:

            st.info("No approved appointments available.")

        else:

            for _, row in approved.iterrows():

                with st.container(border=True):

                    st.write(f"### Appointment ID: {row['id']}")

                    st.write(
                        "**Patient Name:**",
                        row["patient_name"]
                    )

                    st.write(
                        "**Specialty:**",
                        row["doctor_specialty"]
                    )

                    st.write(
                        "**Appointment Date:**",
                        row["appointment_date"]
                    )

                    st.write(
                        "**Appointment Time:**",
                        row["appointment_time"]
                    )

                    st.write(
                        "**Status:**",
                        row["status"]
                    )

    # --------------------------------
    # MANAGE AVAILABLE SLOTS
    # --------------------------------

    elif menu == "Manage Available Slots":

        st.subheader("Manage Available Slots")

        st.write(
            "Add dates and times when you are available."
        )

        available_date = st.date_input(
            "Available Date",
            min_value=date.today()
        )

        available_time = st.selectbox(
            "Available Time",
            [
                "10:00 AM",
                "11:00 AM",
                "12:00 PM",
                "02:00 PM",
                "03:00 PM",
                "04:00 PM"
            ]
        )

        if st.button("Add Available Slot"):

            added = add_doctor_slot(
                doctor_name.strip(),
                available_date,
                available_time
            )

            if added:

                st.success("Available slot added!")

                st.rerun()

            else:

                st.warning("This slot already exists.")

        st.divider()

        st.subheader("Your Available Slots")

        conn = sqlite3.connect(DB_PATH)

        slots = pd.read_sql_query("""
            SELECT
                id,
                available_date,
                available_time,
                status
            FROM doctor_slots
            WHERE LOWER(TRIM(doctor_name)) =
                  LOWER(TRIM(?))
            ORDER BY available_date
        """, conn, params=(doctor_name.strip(),))

        conn.close()

        if slots.empty:

            st.info("No available slots added yet.")

        else:

            st.dataframe(
                slots,
                use_container_width=True,
                hide_index=True
            )

    # --------------------------------
    # CONSULTATION RECORDS
    # --------------------------------

    elif menu == "Consultation Records":

        st.subheader("📝 Patient Consultation Records")

        if approved.empty:

            st.info(
                "No approved appointments available "
                "for consultation."
            )

        else:

            appointment_options = approved.to_dict(
                orient="records"
            )

            selected_appointment = st.selectbox(
                "Select Patient Appointment",
                appointment_options,
                format_func=lambda a: (
                    f"{a['patient_name']} - "
                    f"{a['appointment_date']} "
                    f"{a['appointment_time']}"
                )
            )

            st.write(
                "**Patient Name:**",
                selected_appointment["patient_name"]
            )

            st.write(
                "**Appointment Date:**",
                selected_appointment["appointment_date"]
            )

            st.write(
                "**Doctor:**",
                selected_appointment["doctor_name"]
            )

            notes = st.text_area(
                "Consultation Notes",
                placeholder="Enter consultation notes..."
            )

            add_follow_up = st.checkbox(
                "Add Follow-up Date"
            )

            follow_up_date = None

            if add_follow_up:

                follow_up_date = st.date_input(
                    "Follow-up Date",
                    min_value=date.today()
                )

            if st.button("Save Consultation"):

                patient_username = selected_appointment.get(
                    "patient_username"
                )

                if not patient_username:

                    st.error(
                        "Patient account information is missing "
                        "for this appointment."
                    )

                elif not notes.strip():

                    st.warning(
                        "Please enter consultation notes."
                    )

                else:

                    saved = save_consultation(
                        patient_username,
                        st.session_state.get("username"),
                        int(selected_appointment["id"]),
                        notes.strip(),
                        str(follow_up_date)
                        if follow_up_date else None
                    )

                    if saved:

                        st.success(
                            "Consultation record saved successfully!"
                        )

                        st.rerun()

        st.divider()

        st.subheader("Previous Consultation Records")

        doctor_username = st.session_state.get("username")

        conn = sqlite3.connect(DB_PATH)

        records = pd.read_sql_query("""
            SELECT
                id,
                appointment_id,
                consultation_date,
                consultation_notes,
                follow_up_date
            FROM consultations
            WHERE doctor_username = ?
            ORDER BY id DESC
        """, conn, params=(doctor_username,))

        conn.close()

        if records.empty:

            st.info("No consultation records found.")

        else:

            st.dataframe(
                records,
                use_container_width=True,
                hide_index=True
            )

    # --------------------------------
    # APPOINTMENT HISTORY
    # --------------------------------

    elif menu == "Appointment History":

        st.subheader("📋 Appointment History")

        if df.empty:

            st.info("No appointment history found.")

        else:

            st.dataframe(
                df[
                    [
                        "id",
                        "patient_name",
                        "doctor_specialty",
                        "appointment_date",
                        "appointment_time",
                        "status"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

            st.write("Total Appointments:", len(df))
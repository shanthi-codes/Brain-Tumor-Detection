
import streamlit as st
import sqlite3
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(
    BASE_DIR, "database", "brain_tumor.db"
)

# --------------------------------
# DATABASE HELPERS
# --------------------------------

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)

def table_exists(cursor, table_name):

    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name = ?
    """, (table_name,))

    return cursor.fetchone() is not None

# --------------------------------
# DATABASE SETUP
# --------------------------------

def prepare_admin_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'Unread',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Add missing appointment columns
    if table_exists(cursor, "appointments"):

        columns = [
            row[1] for row in
            cursor.execute(
                "PRAGMA table_info(appointments)"
            ).fetchall()
        ]

        if "patient_username" not in columns:
            cursor.execute("""
                ALTER TABLE appointments
                ADD COLUMN patient_username TEXT
            """)

        if "slot_id" not in columns:
            cursor.execute("""
                ALTER TABLE appointments
                ADD COLUMN slot_id INTEGER
            """)

    conn.commit()
    conn.close()

# --------------------------------
# APPROVE APPOINTMENT
# --------------------------------

def approve_appointment(appointment_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        appointment = cursor.execute("""
            SELECT patient_name, doctor_name,
                   appointment_date, appointment_time,
                   patient_username, slot_id, status
            FROM appointments
            WHERE id = ?
        """, (appointment_id,)).fetchone()

        if not appointment:
            st.error("Appointment not found.")
            return

        (
            patient_name,
            doctor_name,
            appt_date,
            appt_time,
            username,
            slot_id,
            status
        ) = appointment

        if status != "Pending":
            st.warning(
                "This appointment has already been processed."
            )
            return

        if not slot_id:
            st.error(
                "Doctor availability could not be verified."
            )
            return

        slot = cursor.execute("""
            SELECT doctor_name, available_date,
                   available_time, status
            FROM doctor_slots
            WHERE id = ?
        """, (slot_id,)).fetchone()

        if not slot:
            st.error("The selected doctor slot was not found.")
            return

        (
            slot_doctor,
            slot_date,
            slot_time,
            slot_status
        ) = slot

        if (
            slot_status != "Booked"
            or slot_doctor.strip().lower()
            != doctor_name.strip().lower()
            or slot_date != appt_date
            or slot_time != appt_time
        ):
            st.error(
                "Doctor availability verification failed."
            )
            return

        cursor.execute("""
            UPDATE appointments
            SET status = 'Approved'
            WHERE id = ?
            AND status = 'Pending'
        """, (appointment_id,))

        if cursor.rowcount != 1:
            st.warning("Appointment could not be updated.")
            return

        if username:

            cursor.execute("""
                INSERT INTO notifications (username, message)
                VALUES (?, ?)
            """, (
                username,
                f"Your appointment with Dr. {doctor_name} "
                f"on {appt_date} at {appt_time} has been approved."
            ))

        conn.commit()

        st.success("Appointment approved successfully!")

    except Exception as e:

        conn.rollback()
        st.error(f"Approval error: {e}")

    finally:
        conn.close()

# --------------------------------
# REJECT APPOINTMENT
# --------------------------------

def reject_appointment(appointment_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        appointment = cursor.execute("""
            SELECT patient_name, doctor_name,
                   appointment_date, appointment_time,
                   patient_username, slot_id, status
            FROM appointments
            WHERE id = ?
        """, (appointment_id,)).fetchone()

        if not appointment:
            st.error("Appointment not found.")
            return

        (
            patient_name,
            doctor_name,
            appt_date,
            appt_time,
            username,
            slot_id,
            status
        ) = appointment

        if status != "Pending":
            st.warning(
                "This appointment has already been processed."
            )
            return

        cursor.execute("""
            UPDATE appointments
            SET status = 'Rejected'
            WHERE id = ?
            AND status = 'Pending'
        """, (appointment_id,))

        if cursor.rowcount != 1:
            st.warning("Appointment could not be updated.")
            return

        # Release the reserved doctor slot
        if slot_id and table_exists(cursor, "doctor_slots"):

            cursor.execute("""
                UPDATE doctor_slots
                SET status = 'Available'
                WHERE id = ?
                AND status = 'Booked'
            """, (slot_id,))

        if username:

            cursor.execute("""
                INSERT INTO notifications (username, message)
                VALUES (?, ?)
            """, (
                username,
                f"Your appointment request with Dr. {doctor_name} "
                f"on {appt_date} at {appt_time} has been rejected. "
                f"Please submit another request."
            ))

        conn.commit()

        st.success(
            "Appointment rejected. The slot has been released."
        )

    except Exception as e:

        conn.rollback()
        st.error(f"Rejection error: {e}")

    finally:
        conn.close()

# --------------------------------
# APPOINTMENT MANAGEMENT
# --------------------------------

def appointment_management():

    st.subheader("📅 Appointment Management")

    conn = get_connection()

    try:

        if not table_exists(conn.cursor(), "appointments"):
            st.info("Appointment table is not available.")
            return

        appointments = pd.read_sql_query("""
            SELECT
                id AS "ID",
                patient_name AS "Patient Name",
                doctor_name AS "Doctor Name",
                doctor_specialty AS "Specialty",
                appointment_date AS "Date",
                appointment_time AS "Time",
                contact_number AS "Contact Number",
                status AS "Status"
            FROM appointments
            ORDER BY id DESC
        """, conn)

        pending = pd.read_sql_query("""
            SELECT
                id,
                patient_name,
                doctor_name,
                doctor_specialty,
                appointment_date,
                appointment_time,
                patient_username,
                slot_id
            FROM appointments
            WHERE status = 'Pending'
            ORDER BY id DESC
        """, conn)

    except Exception as e:

        st.error(f"Could not load appointments: {e}")
        return

    finally:
        conn.close()

    st.subheader("All Appointment Records")

    if appointments.empty:
        st.info("No appointments found.")
    else:
        st.dataframe(
            appointments,
            use_container_width=True,
            hide_index=True
        )

    st.write("Total Appointments:", len(appointments))

    st.divider()

    st.subheader("⏳ Pending Appointment Requests")

    if pending.empty:

        st.success("No pending appointment requests.")

    else:

        for _, row in pending.iterrows():

            with st.container(border=True):

                st.write(f"### Appointment ID: {row['id']}")

                st.write("**Patient:**", row["patient_name"])
                st.write("**Doctor:**", row["doctor_name"])
                st.write("**Specialty:**", row["doctor_specialty"])
                st.write("**Date:**", row["appointment_date"])
                st.write("**Time:**", row["appointment_time"])

                st.info("Status: Pending Admin Approval")

                col1, col2 = st.columns(2)

                with col1:

                    if st.button(
                        "✅ Approve",
                        key=f"approve_{row['id']}"
                    ):
                        approve_appointment(int(row["id"]))
                        st.rerun()

                with col2:

                    if st.button(
                        "❌ Reject",
                        key=f"reject_{row['id']}"
                    ):
                        reject_appointment(int(row["id"]))
                        st.rerun()

# --------------------------------
# CLEAR RECORDS WITH CONFIRMATION
# --------------------------------

def clear_records_button(record_type):

    confirm_key = f"confirm_clear_{record_type}"

    if st.button(
        f"🗑️ Clear {record_type.title()} Records",
        key=f"clear_{record_type}"
    ):
        st.session_state[confirm_key] = True

    if st.session_state.get(confirm_key):

        st.warning(
            f"Are you sure you want to permanently "
            f"delete all {record_type} records?"
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "Yes, Clear Records",
                key=f"yes_{record_type}"
            ):

                conn = get_connection()
                cursor = conn.cursor()

                try:

                    if record_type == "patients":

                        if table_exists(cursor, "patient_accounts"):
                            cursor.execute(
                                "DELETE FROM patient_accounts"
                            )

                        if table_exists(cursor, "patients"):
                            cursor.execute(
                                "DELETE FROM patients"
                            )

                    
                    elif record_type == "appointments":

                        # Release booked appointment slots
                        if (
                            table_exists(cursor, "appointments")
                            and table_exists(cursor, "doctor_slots")
                        ):

                            cursor.execute("""
                                UPDATE doctor_slots
                                SET status = 'Available'
                                WHERE status = 'Booked'
                                AND id IN (
                                    SELECT slot_id
                                    FROM appointments
                                    WHERE slot_id IS NOT NULL
                                )
                            """)

                        if table_exists(cursor, "appointments"):
                            cursor.execute(
                                "DELETE FROM appointments"
                            )

                    elif record_type == "predictions":

                        if table_exists(cursor, "predictions"):
                            cursor.execute(
                                "DELETE FROM predictions"
                            )

                    conn.commit()

                    st.session_state[confirm_key] = False

                    st.success(
                        f"{record_type.title()} records cleared successfully!"
                    )

                    st.rerun()

                except Exception as e:

                    conn.rollback()
                    st.error(f"Error clearing records: {e}")

                finally:
                    conn.close()

        with col2:

            if st.button(
                "Cancel",
                key=f"cancel_{record_type}"
            ):
                st.session_state[confirm_key] = False
                st.rerun()

# --------------------------------
# PATIENT RECORDS
# --------------------------------

def patient_records():

    st.subheader("👥 Patient Records")

    conn = get_connection()
    cursor = conn.cursor()

    if table_exists(cursor, "patient_accounts"):

        patients = pd.read_sql_query("""
            SELECT
                username AS "Username",
                patient_name AS "Patient Name"
            FROM patient_accounts
            ORDER BY username
        """, conn)

    elif table_exists(cursor, "patients"):

        patients = pd.read_sql_query("""
            SELECT
                username AS "Username",
                patient_name AS "Patient Name"
            FROM patients
            ORDER BY username
        """, conn)

    else:
        patients = pd.DataFrame()

    conn.close()

    if patients.empty:

        st.info("No registered patient records found.")

    else:

        st.dataframe(
            patients,
            use_container_width=True,
            hide_index=True
        )

        st.write("Total Patients:", len(patients))

    clear_records_button("patients")

# --------------------------------
# DOCTOR RECORDS
# --------------------------------

def doctor_records():

    st.subheader("🩺 Doctor Records")

    doctors_path = os.path.join(BASE_DIR, "doctors.csv")

    if os.path.exists(doctors_path):

        doctors = pd.read_csv(doctors_path)

        if doctors.empty:
            st.info("No doctor records found.")

        else:

            st.dataframe(
                doctors,
                use_container_width=True,
                hide_index=True
            )

            st.write("Total Doctors:", len(doctors))

    else:
        st.error("doctors.csv file not found.")

# --------------------------------
# APPOINTMENT RECORDS
# --------------------------------

def appointment_records():

    st.subheader("📅 Appointment Records")

    conn = get_connection()

    if not table_exists(conn.cursor(), "appointments"):

        conn.close()
        st.info("No appointment records found.")
        clear_records_button("appointments")
        return

    try:

        appointments = pd.read_sql_query("""
            SELECT
                id AS "ID",
                patient_name AS "Patient Name",
                doctor_name AS "Doctor Name",
                doctor_specialty AS "Specialty",
                appointment_date AS "Date",
                appointment_time AS "Time",
                contact_number AS "Contact Number",
                status AS "Status"
            FROM appointments
            ORDER BY id DESC
        """, conn)

    except Exception as e:

        conn.close()
        st.error(f"Could not load appointment records: {e}")
        return

    conn.close()

    if appointments.empty:

        st.info("No appointment records found.")

    else:

        st.dataframe(
            appointments,
            use_container_width=True,
            hide_index=True
        )

        st.write("Total Appointments:", len(appointments))

    clear_records_button("appointments")

# --------------------------------
# PREDICTION RECORDS
# --------------------------------

def prediction_records():

    st.subheader("🧠 MRI Prediction Records")

    conn = get_connection()

    if not table_exists(conn.cursor(), "predictions"):

        conn.close()
        st.info("No prediction records found.")
        clear_records_button("predictions")
        return

    predictions = pd.read_sql_query("""
        SELECT
            id AS "ID",
            patient_name AS "Patient Name",
            image_name AS "MRI Image",
            predicted_class AS "Predicted Class",
            confidence AS "Confidence",
            prediction_date AS "Prediction Date"
        FROM predictions
        ORDER BY id DESC
    """, conn)

    conn.close()

    if predictions.empty:

        st.info("No prediction records found.")

    else:

        st.dataframe(
            predictions,
            use_container_width=True,
            hide_index=True
        )

        st.write("Total Predictions:", len(predictions))

    clear_records_button("predictions")

# --------------------------------
# MAIN ADMIN DASHBOARD
# --------------------------------

def admin_dashboard():

    if st.session_state.get("role") != "Admin":

        st.error("Admin access required.")
        return

    prepare_admin_database()

    st.title("🛡️ Admin Dashboard")

    st.subheader("System Overview")

    conn = get_connection()
    cursor = conn.cursor()

    # Total predictions
    if table_exists(cursor, "predictions"):
        total_predictions = cursor.execute(
            "SELECT COUNT(*) FROM predictions"
        ).fetchone()[0]
    else:
        total_predictions = 0

    # Total appointments
    if table_exists(cursor, "appointments"):
        total_appointments = cursor.execute(
            "SELECT COUNT(*) FROM appointments"
        ).fetchone()[0]
    else:
        total_appointments = 0

    # Total patients
    if table_exists(cursor, "patient_accounts"):
        total_patients = cursor.execute(
            "SELECT COUNT(*) FROM patient_accounts"
        ).fetchone()[0]

    elif table_exists(cursor, "patients"):
        total_patients = cursor.execute(
            "SELECT COUNT(*) FROM patients"
        ).fetchone()[0]

    else:
        total_patients = 0

    conn.close()

    doctors_path = os.path.join(BASE_DIR, "doctors.csv")

    if os.path.exists(doctors_path):
        total_doctors = len(pd.read_csv(doctors_path))
    else:
        total_doctors = 0

    col1, col2 = st.columns(2)
    col3, col4 = st.columns(2)

    col1.metric("Total Patients", total_patients)
    col2.metric("Total Doctors", total_doctors)
    col3.metric("Total Predictions", total_predictions)
    col4.metric("Total Appointments", total_appointments)

    st.divider()

    st.subheader("Admin Management")

    menu = st.sidebar.radio(
        "Admin Menu",
        [
            "Dashboard",
            "Patient Records",
            "Doctor Records",
            "Appointment Management",
            "Appointment Records",
            "Prediction Records"
        ]
    )

    if menu == "Dashboard":

        st.info("Select a record section from the Admin Menu.")

    elif menu == "Patient Records":

        patient_records()

    elif menu == "Doctor Records":

        doctor_records()

    elif menu == "Appointment Management":

        appointment_management()

    elif menu == "Appointment Records":

        appointment_records()

    elif menu == "Prediction Records":

        prediction_records()
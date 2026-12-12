import streamlit as st
import sqlite3
import os

from appointment import appointment_page, appointment_history
from prediction import prediction_page
from history import history_page
from login import login_page, logout
from doctor_dashboard import doctor_dashboard
from admin_dashboard import admin_dashboard


# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="MRI Brain Tumor Detection",
    page_icon="🧠",
    layout="wide"
)

st.markdown("""
<h1 style="
    text-align:center;
    color:white;
    font-weight:bold;
">
    🧠 MRI Brain Tumor Detection System
</h1>
""", unsafe_allow_html=True)


# --------------------------------
# PATIENT CONSULTATION HISTORY
# --------------------------------

def patient_consultation_history():

    st.title("📝 My Consultation History")

    username = st.session_state.get("username")
    role = st.session_state.get("role")

    if not username or role != "Patient":

        st.error("Patient login required.")
        return

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    DB_PATH = os.path.join(
        BASE_DIR,
        "database",
        "brain_tumor.db"
    )

    if not os.path.exists(DB_PATH):

        st.info("No consultation records found.")
        return

    conn = sqlite3.connect(DB_PATH)

    try:

        records = conn.execute("""
            SELECT
                c.id,
                a.doctor_name,
                c.consultation_date,
                c.consultation_notes,
                c.follow_up_date
            FROM consultations c
            INNER JOIN appointments a
                ON c.appointment_id = a.id
            WHERE c.patient_username = ?
            ORDER BY c.id DESC
        """, (username,)).fetchall()

    except Exception as e:

        st.error(f"Unable to load consultation history: {e}")
        return

    finally:

        conn.close()

    if not records:

        st.info("No consultation records available yet.")
        return

    st.subheader("Your Consultation Records")

    for record in records:

        record_id, doctor, consultation_date, notes, follow_up = record

        with st.container(border=True):

            st.write(f"### Consultation ID: {record_id}")

            st.write("**Doctor:**", doctor)

            st.write(
                "**Consultation Date:**",
                consultation_date
            )

            st.write("**Consultation Notes:**")

            st.write(notes)

            st.write(
                "**Follow-up Date:**",
                follow_up if follow_up else "Not scheduled"
            )


# --------------------------------
# INITIALIZE LOGIN SESSION
# --------------------------------

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if "username" not in st.session_state:
    st.session_state["username"] = ""

if "role" not in st.session_state:
    st.session_state["role"] = ""


# --------------------------------
# LOGIN PAGE
# --------------------------------

if not st.session_state["logged_in"]:

    login_page()

else:

    st.sidebar.success(
        f"Logged in as: {st.session_state['role']}"
    )

    if st.sidebar.button("Logout"):

        logout()
        st.rerun()

    role = st.session_state["role"]


    # --------------------------------
    # PATIENT DASHBOARD
    # --------------------------------

    if role == "Patient":

        page = st.sidebar.radio(
            "Patient Dashboard",
            [
                "MRI Prediction",
                "Doctor Recommendation & Booking",
                "Prediction History",
                "Appointment History",
                "Consultation History"
            ]
        )

        if page == "MRI Prediction":

            prediction_page()

        elif page == "Doctor Recommendation & Booking":

            appointment_page()

        elif page == "Prediction History":

            history_page()

        elif page == "Appointment History":

            appointment_history()

        elif page == "Consultation History":

            patient_consultation_history()


    # --------------------------------
    # DOCTOR DASHBOARD
    # --------------------------------

    elif role == "Doctor":

        doctor_dashboard()


    # --------------------------------
    # ADMIN DASHBOARD
    # --------------------------------

    elif role == "Admin":

        admin_dashboard()
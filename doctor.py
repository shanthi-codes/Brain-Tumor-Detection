
import streamlit as st
import pandas as pd
import sqlite3
import math
import os
from datetime import date, time

# --------------------------------
# 1. DATABASE SETTINGS
# --------------------------------

DB_PATH = "database/brain_tumor.db"

os.makedirs("database", exist_ok=True)

def create_doctor_appointment_table():

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS doctor_appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT,
            patient_location TEXT,
            doctor_name TEXT,
            specialty TEXT,
            hospital TEXT,
            appointment_date TEXT,
            appointment_time TEXT,
            booking_date TEXT
        )
    """)

    conn.commit()
    conn.close()

# --------------------------------
# 2. LOAD DOCTOR DATASET
# --------------------------------

@st.cache_data
def load_doctors():

    df = pd.read_csv(
        "doctors.csv",
        encoding="utf-8-sig"
    )

    df.columns = (
        df.columns.str.strip()
        .str.replace(" ", "_")
        .str.lower()
    )

    df = df.rename(columns={
        "doctor": "Doctor",
        "specialty": "Specialty",
        "recommended_for": "Recommended for",
        "hospital": "Hospital",
        "city": "City",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "contact": "Contact"
    })

    required_columns = [
        "Doctor",
        "Specialty",
        "Recommended for",
        "Hospital",
        "City",
        "Latitude",
        "Longitude",
        "Contact"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in doctors.csv: {missing}"
        )

    return df.to_dict(orient="records")

# --------------------------------
# 3. DISTANCE CALCULATION
# --------------------------------

def calculate_distance(lat1, lon1, lat2, lon2):

    R = 6371

    lat1, lon1, lat2, lon2 = map(
        math.radians,
        [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return R * c

# --------------------------------
# 4. CITY COORDINATES
# --------------------------------

CITY_COORDINATES = {
    "bengaluru": (12.9716, 77.5946),
    "mysuru": (12.2958, 76.6394),
    "mangaluru": (12.9141, 74.8560),
    "hassan": (13.0033, 76.1004),
    "tumakuru": (13.3379, 77.1173),
    "shivamogga": (13.9299, 75.5681),
    "udupi": (13.3409, 74.7421),
    "belagavi": (15.8497, 74.4977)
}

# --------------------------------
# 5. SPECIALIZATION MAPPING
# --------------------------------

SPECIALTIES = {
    "glioma": "Neuro-oncologist",
    "meningioma": "Neurosurgeon",
    "pituitary": "Endocrinologist",
    "notumor": "General physician"
}

# --------------------------------
# 6. SAVE APPOINTMENT
# --------------------------------

def save_appointment(
    patient_name,
    patient_location,
    doctor_name,
    specialty,
    hospital,
    appointment_date,
    appointment_time
):

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        INSERT INTO doctor_appointments (
            patient_name,
            patient_location,
            doctor_name,
            specialty,
            hospital,
            appointment_date,
            appointment_time,
            booking_date
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        patient_name,
        patient_location,
        doctor_name,
        specialty,
        hospital,
        str(appointment_date),
        str(appointment_time),
        str(date.today())
    ))

    conn.commit()
    conn.close()

# --------------------------------
# 7. DOCTOR RECOMMENDATION
# --------------------------------

def doctor_recommendation():

    st.title("Doctor Recommendation & Appointment")

    st.info(
        "This application uses fictional sample doctor records "
        "for educational demonstration. They are not real doctors "
        "or verified medical referrals."
    )

    create_doctor_appointment_table()

    st.subheader("Patient Details")

    patient_name = st.text_input("Patient Name")

    patient_location = st.text_input(
        "Patient Location (City, State)",
        placeholder="e.g. Bengaluru, Karnataka"
    )

    prediction = st.session_state.get("last_prediction")

    if prediction:

        default_specialty = SPECIALTIES.get(
            prediction.lower(),
            "General physician"
        )

        st.info(
            f"Latest predicted category: {prediction}"
        )

    else:

        default_specialty = "General physician"

        st.warning(
            "Complete an MRI prediction first. "
            "You can still search using the selected specialization."
        )

    specialties = [
        "Neuro-oncologist",
        "Neurosurgeon",
        "Endocrinologist",
        "General physician"
    ]

    selected_specialty = st.selectbox(
        "Doctor Specialization",
        specialties,
        index=specialties.index(default_specialty)
    )

    # --------------------------------
    # SEARCH DOCTOR
    # --------------------------------

    if st.button("Search Doctor"):

        if not patient_name.strip():

            st.warning("Please enter patient name.")

        elif not patient_location.strip():

            st.warning("Please enter patient location.")

        else:

            try:

                doctors = pd.DataFrame(load_doctors())

                patient_city = (
                    patient_location.split(",")[0].strip().lower()
                )

                results = doctors[
                    (
                        doctors["Specialty"].str.strip().str.lower()
                        == selected_specialty.lower()
                    )
                    &
                    (
                        doctors["City"].str.strip().str.lower()
                        == patient_city
                    )
                ].copy()

                if results.empty:

                    st.warning(
                        "No matching sample doctors found "
                        "for this city and specialization."
                    )

                else:

                    st.session_state["doctor_results"] = (
                        results.to_dict(orient="records")
                    )

                    st.session_state["doctor_patient"] = patient_name

                    st.session_state["doctor_location"] = patient_location

                    st.success(
                        f"{len(results)} matching sample doctor(s) found."
                    )

            except Exception as e:

                st.error(f"Doctor search error: {e}")

    # --------------------------------
    # DISPLAY DOCTOR DETAILS
    # --------------------------------

    results = st.session_state.get(
        "doctor_results", []
    )

    if results:

        st.subheader("Available Sample Doctors")

        for index, doctor in enumerate(results):

            with st.container(border=True):

                st.write(
                    f"### {doctor['Doctor']}"
                )

                st.write(
                    f"**Specialty:** {doctor['Specialty']}"
                )

                st.write(
                    f"**Hospital:** {doctor['Hospital']}"
                )

                st.write(
                    f"**City:** {doctor['City']}"
                )

                st.write(
                    f"**Contact:** {doctor['Contact']}"
                )

                # Approximate city-centre distance
                city_key = (
                    st.session_state["doctor_location"]
                    .split(",")[0].strip().lower()
                )

                if city_key in CITY_COORDINATES:

                    patient_coords = CITY_COORDINATES[city_key]

                    try:

                        doctor_lat = float(doctor["Latitude"])
                        doctor_lon = float(doctor["Longitude"])

                        distance = calculate_distance(
                            patient_coords[0],
                            patient_coords[1],
                            doctor_lat,
                            doctor_lon
                        )

                        st.write(
                            f"**Approximate distance:** "
                            f"{distance:.2f} km"
                        )

                    except (ValueError, TypeError):

                        st.caption(
                            "Distance unavailable."
                        )

                st.divider()

                st.write("**Book Appointment**")

                appointment_date = st.date_input(
                    "Appointment Date",
                    min_value=date.today(),
                    key=f"date_{index}"
                )

                appointment_time = st.time_input(
                    "Appointment Time",
                    value=time(10, 0),
                    key=f"time_{index}"
                )

                if st.button(
                    "Book Appointment",
                    key=f"book_{index}"
                ):

                    save_appointment(
                        st.session_state["doctor_patient"],
                        st.session_state["doctor_location"],
                        doctor["Doctor"],
                        doctor["Specialty"],
                        doctor["Hospital"],
                        appointment_date,
                        appointment_time
                    )

                    st.success(
                        "Appointment saved successfully!"
                    )

                    st.info(
                        "This is a demonstration booking. "
                        "The selected time has not been confirmed "
                        "by a real doctor or hospital."
                    )

    # --------------------------------
    # APPOINTMENT HISTORY
    # --------------------------------

    st.divider()

    st.subheader("Doctor Appointment History")

    conn = sqlite3.connect(DB_PATH)

    history = pd.read_sql_query(
        """
        SELECT * FROM doctor_appointments
        ORDER BY id DESC
        """,
        conn
    )

    conn.close()

    if not history.empty:

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No doctor appointments booked yet.")
import streamlit as st
import sqlite3
import os
import hashlib
import secrets
import hmac

from database import create_table, register_patient

# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(
    BASE_DIR, "database", "brain_tumor.db"
)

# Admin and Doctor demo credentials
USERS = {
    "admin": {
        "password": "admin123",
        "role": "Admin"
    },
    "doctor": {
        "password": "doctor123",
        "role": "Doctor"
    }
}


# --------------------------------
# CREATE PATIENT ACCOUNT TABLE
# --------------------------------

def create_patient_account_table():

    create_table()

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS patient_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            patient_name TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# --------------------------------
# PASSWORD HASHING
# --------------------------------

def hash_password(password, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        200000
    ).hex()


# --------------------------------
# REGISTER PATIENT
# --------------------------------

def register_new_patient(username, name, password):

    create_patient_account_table()

    salt = secrets.token_hex(16)

    password_hash = hash_password(password, salt)

    try:

        conn = sqlite3.connect(DB_PATH)

        conn.execute("""
            INSERT INTO patient_accounts
            (username, password_hash, salt, patient_name)
            VALUES (?, ?, ?, ?)
        """, (username, password_hash, salt, name))

        conn.commit()
        conn.close()

        register_patient(username, name)

        return True

    except sqlite3.IntegrityError:

        return False


# --------------------------------
# VERIFY PATIENT LOGIN
# --------------------------------

def verify_patient(username, password):

    create_patient_account_table()

    conn = sqlite3.connect(DB_PATH)

    cursor = conn.cursor()

    cursor.execute("""
        SELECT password_hash, salt
        FROM patient_accounts
        WHERE username = ?
    """, (username,))

    account = cursor.fetchone()

    conn.close()

    if account is None:
        return False

    stored_hash, salt = account

    entered_hash = hash_password(password, salt)

    return hmac.compare_digest(
        stored_hash,
        entered_hash
    )


# --------------------------------
# LOGIN PAGE
# --------------------------------

def login_page():

    create_patient_account_table()

    st.markdown("""
    <style>

    .stApp {
        background: linear-gradient(
            135deg,
            #061b3a,
            #123f70,
            #071a35
        );
    }

    .login-heading {
        text-align: center;
        color: white;
        font-size: 28px;
        font-weight: bold;
        margin-bottom: 25px;
    }

    .stTextInput label {
        color: white !important;
        font-weight: bold;
    }

    div.stButton > button {
        width: 100%;
        height: 110px;
        border-radius: 15px;
        color: white;
        font-size: 20px;
        font-weight: bold;
        border: 2px solid white;
    }

    div.st-key-patient_card button {
        background-color: #2563EB;
    }

    div.st-key-admin_card button {
        background-color: #15803D;
    }

    div.st-key-doctor_card button {
        background-color: #7C3AED;
    }

    div.stFormSubmitButton button {
        background-color: #087bff;
        color: white;
        border-radius: 8px;
        height: 45px;
        font-weight: bold;
    }

    .footer {
        text-align: center;
        color: #c8e5ff;
        font-size: 15px;
        font-weight: bold;
        margin-top: 50px;
    }

    </style>
    """, unsafe_allow_html=True)

    if "login_role" not in st.session_state:
        st.session_state["login_role"] = None

    if "patient_mode" not in st.session_state:
        st.session_state["patient_mode"] = "login"

    
    left, center, right = st.columns([0.5, 3, 0.5])

    with center:

        role = st.session_state["login_role"]

        # LOGIN SELECTION
        if role is None:

            st.markdown(
                '<div class="login-heading">Select Your Login</div>',
                unsafe_allow_html=True
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                if st.button(
                    "👤\nPatient Login",
                    key="patient_card",
                    use_container_width=True
                ):
                    st.session_state["login_role"] = "Patient"
                    st.session_state["patient_mode"] = "login"
                    st.rerun()

            with col2:
                if st.button(
                    "🛠️\nAdmin Login",
                    key="admin_card",
                    use_container_width=True
                ):
                    st.session_state["login_role"] = "Admin"
                    st.rerun()

            with col3:
                if st.button(
                    "🩺\nDoctor Login",
                    key="doctor_card",
                    use_container_width=True
                ):
                    st.session_state["login_role"] = "Doctor"
                    st.rerun()

        # PATIENT LOGIN AND REGISTRATION
        elif role == "Patient":

            mode = st.session_state["patient_mode"]

            if mode == "login":

                st.markdown(
                    '<div class="login-heading">Patient Login</div>',
                    unsafe_allow_html=True
                )

                with st.form("patient_login_form"):

                    username = st.text_input("Username")

                    password = st.text_input(
                        "Password",
                        type="password"
                    )

                    submitted = st.form_submit_button(
                        "Login",
                        use_container_width=True
                    )

                    if submitted:

                        if verify_patient(username, password):

                            st.session_state["logged_in"] = True
                            st.session_state["username"] = username
                            st.session_state["role"] = "Patient"
                            st.session_state["login_role"] = None

                            st.success("Login successful!")
                            st.rerun()

                        else:
                            st.error(
                                "Invalid patient username or password."
                            )

                if st.button("📝 Create New Patient Account"):

                    st.session_state["patient_mode"] = "register"
                    st.rerun()

            else:

                st.markdown(
                    '<div class="login-heading">Patient Registration</div>',
                    unsafe_allow_html=True
                )

                with st.form("patient_registration_form"):

                    name = st.text_input("Patient Full Name")

                    username = st.text_input("Create Username")

                    password = st.text_input(
                        "Create Password",
                        type="password"
                    )

                    confirm_password = st.text_input(
                        "Confirm Password",
                        type="password"
                    )

                    submitted = st.form_submit_button(
                        "Register",
                        use_container_width=True
                    )

                    if submitted:

                        if not name.strip() or not username.strip():
                            st.error("Please fill in all fields.")

                        elif len(password) < 8:
                            st.error(
                                "Password must contain at least 8 characters."
                            )

                        elif password != confirm_password:
                            st.error("Passwords do not match.")

                        else:

                            success = register_new_patient(
                                username.strip(),
                                name.strip(),
                                password
                            )

                            if success:

                                st.success(
                                    "Registration successful! "
                                    "Please log in."
                                )

                                st.session_state["patient_mode"] = "login"
                                st.rerun()

                            else:
                                st.error(
                                    "Username already exists. "
                                    "Please choose another username."
                                )

                if st.button("⬅ Back to Patient Login"):

                    st.session_state["patient_mode"] = "login"
                    st.rerun()

        # ADMIN AND DOCTOR LOGIN
        else:

            st.markdown(
                f'<div class="login-heading">{role} Login</div>',
                unsafe_allow_html=True
            )

            with st.form("staff_login_form"):

                username = st.text_input("Username")

                password = st.text_input(
                    "Password",
                    type="password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

                if submitted:

                    if username in USERS:

                        if (
                            USERS[username]["password"] == password
                            and USERS[username]["role"] == role
                        ):

                            st.session_state["logged_in"] = True
                            st.session_state["username"] = username
                            st.session_state["role"] = role
                            st.session_state["login_role"] = None

                            st.success("Login successful!")
                            st.rerun()

                        else:
                            st.error("Incorrect username or password.")

                    else:
                        st.error("Username not found.")

        # BACK BUTTON
        if role is not None:

            if st.button("⬅ Back to Login Selection"):

                st.session_state["login_role"] = None
                st.session_state["patient_mode"] = "login"
                st.rerun()

    st.markdown("""
    <div class="footer">
        AI Powered Medical Image Classification
    </div>
    """, unsafe_allow_html=True)


# --------------------------------
# LOGOUT
# --------------------------------

def logout():

    st.session_state["logged_in"] = False
    st.session_state["username"] = ""
    st.session_state["role"] = ""
    st.session_state["login_role"] = None
    st.session_state["patient_mode"] = "login"

    st.rerun()
import streamlit as st
import pandas as pd
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(
    BASE_DIR, "database", "brain_tumor.db"
)


def history_page():

    st.title("Prediction History")

    # Get logged-in username
    username = st.session_state.get("username")

    role = st.session_state.get("role")

    if not username or role != "Patient":
        st.error("Patient login required.")
        return

    if not os.path.exists(DB_PATH):
        st.warning("No prediction history found.")
        return

    conn = sqlite3.connect(DB_PATH)

    try:

        # Retrieve only logged-in patient's records
        df = pd.read_sql_query(
            """
            SELECT id, patient_name, image_name,
                   predicted_class, confidence,
                   prediction_date
            FROM predictions
            WHERE owner_username = ?
            ORDER BY id DESC
            """,
            conn,
            params=(username,)
        )

    except Exception as e:

        st.error(f"Unable to load history: {e}")
        conn.close()
        return

    conn.close()

    if df.empty:

        st.info("No prediction history available for your account.")
        return

    st.subheader("Your Previous Predictions")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.write(f"Total Records: {len(df)}")

    # Clear own prediction history
    st.subheader("Clear Your Prediction History")

    confirm = st.checkbox(
        "I confirm that I want to clear my prediction history."
    )

    if st.button("Clear My History"):

        if confirm:

            conn = sqlite3.connect(DB_PATH)

            conn.execute(
                """
                DELETE FROM predictions
                WHERE owner_username = ?
                """,
                (username,)
            )

            conn.commit()
            conn.close()

            st.success("Your prediction history has been cleared!")

            st.rerun()

        else:

            st.warning(
                "Please confirm before clearing your history."
            )
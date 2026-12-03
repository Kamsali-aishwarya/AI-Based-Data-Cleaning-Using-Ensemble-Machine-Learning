import streamlit as st
import sqlite3
import requests
import os
import re
from datetime import datetime


# ============================================================
# DATABASE
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DB_FILE = os.path.join(
    BASE_DIR,
    "users.db"
)


def get_connection():

    return sqlite3.connect(
        DB_FILE,
        check_same_thread=False
    )


def init_database():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    connection.commit()
    connection.close()


def email_exists(email):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT email
        FROM users
        WHERE LOWER(email) = LOWER(?)
        """,
        (email,)
    )

    result = cursor.fetchone()

    connection.close()

    return result is not None


def create_user(name, email):

    connection = get_connection()

    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            INSERT INTO users
            (
                name,
                email,
                created_at
            )
            VALUES (?, ?, ?)
            """,
            (
                name,
                email,
                datetime.now().isoformat()
            )
        )

        connection.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    finally:

        connection.close()


init_database()


# ============================================================
# SENDOTP CONFIGURATION
# ============================================================

API_KEY = st.secrets.get(
    "OTP_API_KEY",
    ""
)

SEND_URL = (
    "https://api.sendotp.email/v1/send"
)

VERIFY_URL = (
    "https://api.sendotp.email/v1/verify"
)

PURPOSE = "signup"


# ============================================================
# SEND OTP
# ============================================================

def send_otp(email):

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "email": email,
        "purpose": PURPOSE,
        "language": "en"
    }

    response = requests.post(
        SEND_URL,
        headers=headers,
        json=data,
        timeout=15
    )

    return response


# ============================================================
# VERIFY OTP
# ============================================================

def verify_otp(
    email,
    challenge_id,
    code
):

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "email": email,
        "purpose": PURPOSE,
        "id": challenge_id,
        "code": code
    }

    response = requests.post(
        VERIFY_URL,
        headers=headers,
        json=data,
        timeout=15
    )

    return response


# ============================================================
# EMAIL VALIDATION
# ============================================================

def valid_gmail(email):

    pattern = (
        r"^[a-zA-Z0-9._%+-]+@gmail\.com$"
    )

    return re.match(
        pattern,
        email
    ) is not None


# ============================================================
# REGISTER PAGE
# ============================================================

def show(go):

    st.title("📝 Create Account")

    st.markdown(
        """
        ### AI-Based Data Cleaning System

        Create your account using your Gmail.
        """
    )

    st.divider()

    # ========================================================
    # CHECK API KEY
    # ========================================================

    if API_KEY == "":

        st.error(
            "❌ OTP API key is missing."
        )

        st.info(
            """
            Add OTP_API_KEY to:

            .streamlit/secrets.toml
            """
        )

        return

    # ========================================================
    # SESSION STATE
    # ========================================================

    if "register_otp_sent" not in st.session_state:

        st.session_state.register_otp_sent = False

    if "register_challenge_id" not in st.session_state:

        st.session_state.register_challenge_id = None

    if "register_email_value" not in st.session_state:

        st.session_state.register_email_value = ""

    if "register_name_value" not in st.session_state:

        st.session_state.register_name_value = ""

    # ========================================================
    # BEFORE OTP
    # ========================================================

    if not st.session_state.register_otp_sent:

        name = st.text_input(
            "👤 Full Name",
            placeholder="Enter your full name",
            key="register_name_input"
        )

        email = st.text_input(
            "📧 Gmail Address",
            placeholder="example@gmail.com",
            key="register_email_input"
        )

        st.write("")

        if st.button(
            "📧 Send OTP",
            type="primary",
            use_container_width=True
        ):

            name = name.strip()

            email = (
                email
                .strip()
                .lower()
            )

            # ------------------------------------------------
            # VALIDATION
            # ------------------------------------------------

            if name == "":

                st.error(
                    "❌ Please enter your name."
                )

                return

            if email == "":

                st.error(
                    "❌ Please enter your Gmail address."
                )

                return

            if not valid_gmail(email):

                st.error(
                    "❌ Please enter a valid Gmail address."
                )

                return

            # ------------------------------------------------
            # CHECK EXISTING ACCOUNT
            # ------------------------------------------------

            if email_exists(email):

                st.error(
                    "❌ This Gmail is already registered."
                )

                st.info(
                    "Please go to Login instead."
                )

                return

            # ------------------------------------------------
            # SEND OTP
            # ------------------------------------------------

            try:

                response = send_otp(email)

                result = response.json()

                if response.status_code == 200:

                    challenge_id = result.get(
                        "id"
                    )

                    if not challenge_id:

                        st.error(
                            "❌ OTP service did not return a challenge ID."
                        )

                        return

                    st.session_state.register_name_value = name

                    st.session_state.register_email_value = email

                    st.session_state.register_challenge_id = challenge_id

                    st.session_state.register_otp_sent = True

                    st.success(
                        "📧 OTP sent successfully!"
                    )

                    st.rerun()

                else:

                    error = result.get(
                        "error",
                        "unknown_error"
                    )

                    if error == "resend_cooldown":

                        st.warning(
                            "⏳ Please wait before requesting another OTP."
                        )

                    elif error == "rate_limited":

                        st.error(
                            "❌ Too many OTP requests. Please try again later."
                        )

                    elif error == "temporary_email_not_allowed":

                        st.error(
                            "❌ Temporary/disposable emails are not allowed."
                        )

                    else:

                        st.error(
                            f"❌ OTP service error: {error}"
                        )

            except requests.RequestException:

                st.error(
                    "❌ Could not connect to OTP service."
                )

            except Exception as error:

                st.error(
                    "❌ Something went wrong."
                )

                st.exception(error)

    # ========================================================
    # OTP VERIFICATION
    # ========================================================

    else:

        email = (
            st.session_state.register_email_value
        )

        name = (
            st.session_state.register_name_value
        )

        challenge_id = (
            st.session_state.register_challenge_id
        )

        st.success(
            f"📧 OTP sent to {email}"
        )

        st.write(
            "Enter the 6-digit code received in your Gmail."
        )

        otp = st.text_input(
            "🔢 Enter 6-digit OTP",
            max_chars=6,
            placeholder="123456",
            key="register_otp_input"
        )

        st.write("")

        if st.button(
            "✅ Verify OTP & Create Account",
            type="primary",
            use_container_width=True
        ):

            otp = otp.strip()

            if len(otp) != 6:

                st.error(
                    "❌ OTP must contain 6 digits."
                )

                return

            if not otp.isdigit():

                st.error(
                    "❌ OTP must contain numbers only."
                )

                return

            try:

                response = verify_otp(
                    email,
                    challenge_id,
                    otp
                )

                result = response.json()

                if response.status_code == 200:

                    if result.get("valid") is True:

                        success = create_user(
                            name,
                            email
                        )

                        if success:

                            st.success(
                                "🎉 Account created successfully!"
                            )

                            st.session_state.register_otp_sent = False

                            st.session_state.register_challenge_id = None

                            st.session_state.register_email_value = ""

                            st.session_state.register_name_value = ""

                            st.session_state.page = "login"

                            st.rerun()

                        else:

                            st.error(
                                "❌ This Gmail is already registered."
                            )

                    else:

                        reason = result.get(
                            "reason",
                            "invalid_otp"
                        )

                        if reason == "wrong_code":

                            st.error(
                                "❌ Incorrect OTP."
                            )

                        elif reason == "expired":

                            st.error(
                                "❌ OTP expired. Please request a new one."
                            )

                        elif reason == "locked":

                            st.error(
                                "❌ Too many attempts. Please request a new OTP."
                            )

                        else:

                            st.error(
                                f"❌ OTP verification failed: {reason}"
                            )

                else:

                    st.error(
                        "❌ Unable to verify OTP."
                    )

            except requests.RequestException:

                st.error(
                    "❌ Could not connect to OTP service."
                )

            except Exception as error:

                st.error(
                    "❌ Something went wrong."
                )

                st.exception(error)

        # ====================================================
        # RESEND
        # ====================================================

        st.write("")

        if st.button(
            "🔄 Resend OTP",
            use_container_width=True
        ):

            try:

                response = send_otp(email)

                result = response.json()

                if response.status_code == 200:

                    st.session_state.register_challenge_id = (
                        result.get("id")
                    )

                    st.success(
                        "📧 OTP sent again!"
                    )

                    st.rerun()

                else:

                    error = result.get(
                        "error",
                        "unknown_error"
                    )

                    if error == "resend_cooldown":

                        st.warning(
                            "⏳ Please wait 30 seconds before resending."
                        )

                    else:

                        st.error(
                            f"❌ {error}"
                        )

            except Exception as error:

                st.error(
                    "❌ Unable to resend OTP."
                )

                st.exception(error)

    # ========================================================
    # BACK TO LOGIN
    # ========================================================

    st.write("")

    if st.button(
        "⬅ Back to Login",
        use_container_width=True
    ):

        st.session_state.register_otp_sent = False

        st.session_state.register_challenge_id = None

        st.session_state.register_email_value = ""

        st.session_state.register_name_value = ""

        st.session_state.page = "login"

        st.rerun()
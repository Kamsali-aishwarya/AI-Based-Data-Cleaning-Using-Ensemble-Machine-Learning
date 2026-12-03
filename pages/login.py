import streamlit as st
import sqlite3
import requests
import os
import re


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


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():

    return sqlite3.connect(
        DB_FILE,
        check_same_thread=False
    )


# ============================================================
# INITIALIZE DATABASE
# ============================================================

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


# ============================================================
# GET USER
# ============================================================

def get_user(email):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            id,
            name,
            email,
            created_at

        FROM users

        WHERE LOWER(email) = LOWER(?)
        """,
        (email,)
    )

    user = cursor.fetchone()

    connection.close()

    return user


# ============================================================
# INITIALIZE DATABASE
# ============================================================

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

PURPOSE = "login"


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
# GMAIL VALIDATION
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
# DEVELOPMENT LOGIN
# ============================================================

def development_login(go):

    st.warning(
        "⚠️ Development Login — OTP verification "
        "is temporarily bypassed for testing."
    )

    dev_email = st.text_input(
        "📧 Development Gmail",
        value="",
        placeholder="Enter registered Gmail"
    )

    if st.button(
        "🚀 Development Login",
        type="secondary",
        use_container_width=True,
        key="development_login"
    ):

        dev_email = (
            dev_email
            .strip()
            .lower()
        )

        if dev_email == "":

            st.error(
                "❌ Enter your registered Gmail."
            )

            return

        if not valid_gmail(dev_email):

            st.error(
                "❌ Please enter a valid Gmail address."
            )

            return

        user = get_user(
            dev_email
        )

        if user is None:

            st.error(
                "❌ No account found with this Gmail."
            )

            st.info(
                "Please register the user first."
            )

            return

        # ====================================================
        # DEVELOPMENT LOGIN SUCCESS
        # ====================================================

        st.session_state.logged_in = True

        st.session_state.username = user[1]

        st.session_state.user_email = user[2]

        st.session_state.login_otp_sent = False

        st.session_state.login_challenge_id = None

        st.session_state.login_email_value = ""

        st.session_state.page = "upload"

        st.success(
            "✅ Development login successful!"
        )

        st.rerun()


# ============================================================
# LOGIN PAGE
# ============================================================

def show(go):

    st.title(
        "🔐 Login"
    )

    st.markdown(
        """
        ### AI-Based Data Cleaning System

        *Improves the Quality of the Data*
        """
    )

    st.divider()

    # ========================================================
    # DEVELOPMENT LOGIN
    # ========================================================

    with st.expander(
        "🛠️ Development Login"
    ):

        development_login(go)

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

            `.streamlit/secrets.toml`
            """
        )

        st.info(
            "You can use Development Login above "
            "while testing the project."
        )

        return

    # ========================================================
    # SESSION STATE
    # ========================================================

    if "login_otp_sent" not in st.session_state:

        st.session_state.login_otp_sent = False

    if "login_challenge_id" not in st.session_state:

        st.session_state.login_challenge_id = None

    if "login_email_value" not in st.session_state:

        st.session_state.login_email_value = ""

    # ========================================================
    # EMAIL SCREEN
    # ========================================================

    if not st.session_state.login_otp_sent:

        st.subheader(
            "📧 OTP Login"
        )

        email = st.text_input(
            "Gmail Address",
            placeholder="example@gmail.com",
            key="login_email_input"
        )

        st.write("")

        if st.button(
            "📧 Send Login OTP",
            type="primary",
            use_container_width=True,
            key="send_login_otp"
        ):

            email = (
                email
                .strip()
                .lower()
            )

            # ------------------------------------------------
            # VALIDATION
            # ------------------------------------------------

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
            # CHECK ACCOUNT
            # ------------------------------------------------

            user = get_user(
                email
            )

            if user is None:

                st.error(
                    "❌ No account found with this Gmail."
                )

                st.info(
                    "Please register first."
                )

                return

            # ------------------------------------------------
            # SEND OTP
            # ------------------------------------------------

            try:

                response = send_otp(
                    email
                )

                try:
                    result = response.json()
                except Exception:
                    result = {}

                if response.status_code == 200:

                    challenge_id = result.get(
                        "id"
                    )

                    if not challenge_id:

                        st.error(
                            "❌ OTP service did not "
                            "return a challenge ID."
                        )

                        return

                    st.session_state.login_email_value = email

                    st.session_state.login_challenge_id = (
                        challenge_id
                    )

                    st.session_state.login_otp_sent = True

                    st.success(
                        "📧 Login OTP sent!"
                    )

                    st.rerun()

                else:

                    error = result.get(
                        "error",
                        "unknown_error"
                    )

                    if error == "resend_cooldown":

                        st.warning(
                            "⏳ Please wait before "
                            "requesting another OTP."
                        )

                    elif error == "rate_limited":

                        st.error(
                            "❌ Too many OTP requests. "
                            "Please wait for the OTP "
                            "service limit to reset."
                        )

                        st.info(
                            "💡 You can use Development "
                            "Login above to continue "
                            "testing the project."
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
    # OTP SCREEN
    # ========================================================

    else:

        email = (
            st.session_state.login_email_value
        )

        challenge_id = (
            st.session_state.login_challenge_id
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
            key="login_otp_input"
        )

        st.write("")

        if st.button(
            "✅ Verify & Login",
            type="primary",
            use_container_width=True,
            key="verify_login_otp"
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

                try:
                    result = response.json()
                except Exception:
                    result = {}

                if response.status_code == 200:

                    if result.get("valid") is True:

                        user = get_user(
                            email
                        )

                        if user is None:

                            st.error(
                                "❌ User account no longer exists."
                            )

                            return

                        # ------------------------------------
                        # LOGIN SUCCESS
                        # ------------------------------------

                        st.session_state.logged_in = True

                        st.session_state.username = user[1]

                        st.session_state.user_email = user[2]

                        st.session_state.login_otp_sent = False

                        st.session_state.login_challenge_id = None

                        st.session_state.login_email_value = ""

                        st.session_state.page = "upload"

                        st.rerun()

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
                                "❌ OTP expired. "
                                "Please request a new OTP."
                            )

                        elif reason == "locked":

                            st.error(
                                "❌ Too many attempts. "
                                "Please request a new OTP."
                            )

                        else:

                            st.error(
                                f"❌ Verification failed: {reason}"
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
            use_container_width=True,
            key="resend_login_otp"
        ):

            try:

                response = send_otp(
                    email
                )

                try:
                    result = response.json()
                except Exception:
                    result = {}

                if response.status_code == 200:

                    new_challenge_id = result.get(
                        "id"
                    )

                    if new_challenge_id:

                        st.session_state.login_challenge_id = (
                            new_challenge_id
                        )

                        st.success(
                            "📧 OTP sent again!"
                        )

                        st.rerun()

                    else:

                        st.error(
                            "❌ OTP service did not "
                            "return a challenge ID."
                        )

                else:

                    error = result.get(
                        "error",
                        "unknown_error"
                    )

                    if error == "resend_cooldown":

                        st.warning(
                            "⏳ Please wait before resending."
                        )

                    elif error == "rate_limited":

                        st.error(
                            "❌ Too many OTP requests. "
                            "Please wait for the service "
                            "limit to reset."
                        )

                        st.info(
                            "💡 Use Development Login "
                            "above to continue testing."
                        )

                    else:

                        st.error(
                            f"❌ {error}"
                        )

            except requests.RequestException:

                st.error(
                    "❌ Could not connect to OTP service."
                )

            except Exception as error:

                st.error(
                    "❌ Unable to resend OTP."
                )

                st.exception(error)

        # ====================================================
        # CHANGE EMAIL
        # ====================================================

        st.write("")

        if st.button(
            "⬅ Use Another Gmail",
            use_container_width=True,
            key="change_login_email"
        ):

            st.session_state.login_otp_sent = False

            st.session_state.login_challenge_id = None

            st.session_state.login_email_value = ""

            st.rerun()

    # ========================================================
    # REGISTER
    # ========================================================

    st.write("")

    if st.button(
        "📝 Register New User",
        use_container_width=True,
        key="register_new_user"
    ):

        st.session_state.login_otp_sent = False

        st.session_state.login_challenge_id = None

        st.session_state.login_email_value = ""

        st.session_state.page = "register"

        st.rerun()
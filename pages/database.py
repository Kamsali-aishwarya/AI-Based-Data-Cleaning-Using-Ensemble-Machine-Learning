import sqlite3
import hashlib
from datetime import datetime
import os


# ============================================================
# DATABASE PATH
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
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

            password_hash TEXT NOT NULL,

            verified INTEGER DEFAULT 1,

            created_at TEXT NOT NULL

        )
        """
    )

    connection.commit()

    connection.close()


# ============================================================
# PASSWORD HASH
# ============================================================

def hash_password(password):

    return hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()


# ============================================================
# CHECK EMAIL
# ============================================================

def email_exists(email):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id
        FROM users
        WHERE LOWER(email) = LOWER(?)
        """,
        (email,)
    )

    result = cursor.fetchone()

    connection.close()

    return result is not None


# ============================================================
# CREATE USER
# ============================================================

def create_user(
    name,
    email,
    password
):

    connection = get_connection()

    cursor = connection.cursor()

    try:

        password_hash = hash_password(
            password
        )

        cursor.execute(
            """
            INSERT INTO users
            (
                name,
                email,
                password_hash,
                verified,
                created_at
            )

            VALUES (?, ?, ?, ?, ?)
            """,

            (
                name,
                email,
                password_hash,
                1,
                datetime.now().isoformat()
            )
        )

        connection.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    finally:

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
            password_hash,
            verified,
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
# VERIFY USER PASSWORD
# ============================================================

def verify_user(
    email,
    password
):

    user = get_user(
        email
    )

    if user is None:

        return False

    stored_hash = user[3]

    entered_hash = hash_password(
        password
    )

    return stored_hash == entered_hash


# ============================================================
# USER COUNT
# ============================================================

def get_user_count():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM users"
    )

    count = cursor.fetchone()[0]

    connection.close()

    return count


# ============================================================
# INITIALIZE DATABASE AUTOMATICALLY
# ============================================================

init_database()
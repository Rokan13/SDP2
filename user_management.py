import hashlib
import hmac
import secrets
import sqlite3

from database import db_connection

HASH_NAME = "sha256"
HASH_ITERATIONS = 260_000
SALT_LENGTH = 16


def _hash_password(password: str) -> str:
    """Create a salted PBKDF2 password hash."""
    if not isinstance(password, str) or len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    salt = secrets.token_bytes(SALT_LENGTH)
    digest = hashlib.pbkdf2_hmac(
        HASH_NAME, password.encode("utf-8"), salt, HASH_ITERATIONS
    )
    return (
        f"pbkdf2_{HASH_NAME}${HASH_ITERATIONS}"
        f"${salt.hex()}${digest.hex()}"
    )


def _verify_password(password: str, stored_hash: str) -> bool:
    """Check a plain password against a stored PBKDF2 hash."""
    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)

        actual = hashlib.pbkdf2_hmac(
            HASH_NAME,
            password.encode("utf-8"),
            salt,
            int(iterations)
        )

        return hmac.compare_digest(actual, expected)

    except (ValueError, TypeError, AttributeError):
        return False


def register_user(username: str, email: str, password: str) -> bool:
    """
    Register a normal user. Public registration always assigns role='user'.
    Returns True on success and False if the username or email already exists.
    """
    username = username.strip()
    email = email.strip().lower()

    if not username:
        raise ValueError("Username is required.")
    if not email:
        raise ValueError("Email is required.")

    password_hash = _hash_password(password)

    try:
        with db_connection() as conn:
            conn.execute("""
                INSERT INTO users (username, email, password_hash, role)
                VALUES (?, ?, ?, 'user')
            """, (username, email, password_hash))
        return True
    except sqlite3.IntegrityError:
        return False


def login_user(username: str, password: str) -> dict | None:
    """Return user details (without password hash) if login is valid, else None."""
    username = username.strip()

    with db_connection() as conn:
        user = conn.execute("""
            SELECT user_id, username, email, password_hash, role
            FROM users
            WHERE username = ? COLLATE NOCASE
        """, (username,)).fetchone()

    if user is None or not _verify_password(password, user["password_hash"]):
        return None

    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"]
    }
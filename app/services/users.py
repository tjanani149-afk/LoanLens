from werkzeug.security import check_password_hash, generate_password_hash

from ..db import get_db
from ..errors import ApiError
from ..validation import email, invalid, text

# Compared against when the email is unknown, so both failures take similar time.
DUMMY_HASH = generate_password_hash("not-a-real-password")


def password_from(data):
    value = data.get("password")
    if not isinstance(value, str) or not 8 <= len(value) <= 128:
        invalid("password", "Password must be 8 to 128 characters.")
    return value


def register(data):
    name = text(data, "name", 100)
    address = email(data)
    password_hash = generate_password_hash(password_from(data))
    user = get_db().execute(
        """INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)
           ON CONFLICT (email) DO NOTHING RETURNING id, name, email""",
        (name, address, password_hash),
    ).fetchone()
    if not user:
        raise ApiError("An account with this email already exists.", 409)
    return user


def authenticate(data):
    address = email(data)
    password = password_from(data)
    row = get_db().execute("SELECT * FROM users WHERE email = %s", (address,)).fetchone()
    matches = check_password_hash(row["password_hash"] if row else DUMMY_HASH, password)
    if not row or not matches:
        raise ApiError("Invalid email or password.", 401)
    return {key: row[key] for key in ("id", "name", "email")}

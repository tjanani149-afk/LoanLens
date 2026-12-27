"""Customer rules. Every query filters by owner_id (authorisation)."""
import psycopg

from ..db import get_db
from ..errors import ApiError
from ..validation import email, text
from .common import like_pattern

COLUMNS = "id, full_name, email, phone, is_sample, created_at, updated_at"
DUPLICATE = "You already have a customer with this email."


def _fields(data):
    return text(data, "full_name", 100), email(data), text(data, "phone", 20, required=False)


def search(owner_id, query):
    pattern = like_pattern(query)
    return get_db().execute(
        f"""SELECT {COLUMNS} FROM customers
            WHERE owner_id = %s AND (full_name ILIKE %s OR email ILIKE %s OR phone ILIKE %s)
            ORDER BY full_name, id""",
        (owner_id, pattern, pattern, pattern),
    ).fetchall()


def get(owner_id, customer_id):
    row = get_db().execute(
        f"SELECT {COLUMNS} FROM customers WHERE id = %s AND owner_id = %s",
        (customer_id, owner_id),
    ).fetchone()
    if not row:  # 404 (not 403) so other users' IDs are not revealed
        raise ApiError("Customer not found.", 404)
    return row


def create(owner_id, data):
    row = get_db().execute(
        f"""INSERT INTO customers (owner_id, full_name, email, phone) VALUES (%s, %s, %s, %s)
            ON CONFLICT (owner_id, email) DO NOTHING RETURNING {COLUMNS}""",
        (owner_id, *_fields(data)),
    ).fetchone()
    if not row:
        raise ApiError(DUPLICATE, 409)
    return row


def update(owner_id, customer_id, data):
    get(owner_id, customer_id)
    try:
        return get_db().execute(
            f"""UPDATE customers SET full_name = %s, email = %s, phone = %s
                WHERE id = %s AND owner_id = %s RETURNING {COLUMNS}""",
            (*_fields(data), customer_id, owner_id),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        raise ApiError(DUPLICATE, 409) from None


def delete(owner_id, customer_id):
    get(owner_id, customer_id)
    try:
        get_db().execute(
            "DELETE FROM customers WHERE id = %s AND owner_id = %s", (customer_id, owner_id))
    except psycopg.errors.ForeignKeyViolation:
        raise ApiError("Delete this customer's loans first.", 409) from None

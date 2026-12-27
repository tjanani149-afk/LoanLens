"""Server-side validation. Every value from the client passes through here."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import request

from .errors import ApiError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MONEY_RE = re.compile(r"^\d{1,10}(\.\d{1,2})?$")


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Send a JSON object in the request body.")
    return data


def invalid(field, message):
    raise ApiError(message, 422, {field: message})


def text(data, field, max_length, required=True):
    value = data.get(field)
    if value is None:
        value = ""
    if not isinstance(value, str) or "\x00" in value:
        invalid(field, f"{field} must be text.")
    value = value.strip()
    if required and not value:
        invalid(field, f"{field} is required.")
    if len(value) > max_length:
        invalid(field, f"{field} must be at most {max_length} characters.")
    return value


def email(data, field="email"):
    value = text(data, field, 254).lower()
    if not EMAIL_RE.match(value):
        invalid(field, "Enter a valid email address.")
    return value


def money(data, field):
    """Accept '1500', '1500.50' or a JSON number; reject negatives, NaN, 1e9, etc."""
    value = data.get(field)
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        invalid(field, f"{field} is required.")
    value = str(value).strip()
    if not MONEY_RE.match(value):
        invalid(field, f"{field} must be a positive amount with at most 2 decimals.")
    try:
        amount = Decimal(value)
    except InvalidOperation:
        invalid(field, f"{field} is not a number.")
    if amount <= 0:
        invalid(field, f"{field} must be greater than zero.")
    return amount


def iso_date(data, field):
    try:
        return date.fromisoformat(data.get(field))
    except (TypeError, ValueError):
        invalid(field, f"{field} must be a date (YYYY-MM-DD).")


def integer_id(data, field):
    value = data.get(field)
    if isinstance(value, str) and value.isascii() and value.isdigit():
        value = int(value)
    if not isinstance(value, int) or isinstance(value, bool) or not 0 < value < 2**31:
        invalid(field, f"{field} is required.")
    return value

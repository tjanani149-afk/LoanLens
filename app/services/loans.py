"""Loan rules. A loan belongs to a user through its customer."""
from ..db import get_db
from ..errors import ApiError
from ..validation import integer_id, invalid, iso_date, money
from . import customers
from .common import like_pattern

STATUSES = ("pending", "repaid", "defaulted")

SELECT = """
    SELECT l.id, l.customer_id, c.full_name AS customer_name, c.is_sample,
           l.principal, l.total_repayable, l.issued_on, l.due_on, l.status,
           p.paid AS amount_repaid, l.total_repayable - p.paid AS outstanding,
           l.created_at, l.updated_at
    FROM loans l
    JOIN customers c ON c.id = l.customer_id
    CROSS JOIN LATERAL (
        SELECT COALESCE(SUM(amount), 0)::numeric(14,2) AS paid
        FROM repayments WHERE loan_id = l.id
    ) p
"""


def _fields(data):
    principal = money(data, "principal")
    total = money(data, "total_repayable")
    issued_on = iso_date(data, "issued_on")
    due_on = iso_date(data, "due_on")
    if total < principal:
        invalid("total_repayable", "Total repayable cannot be less than the principal.")
    if due_on < issued_on:
        invalid("due_on", "Due date cannot be before the issue date.")
    return principal, total, issued_on, due_on


def search(owner_id, query, status):
    if status and status not in STATUSES:
        invalid("status", "Unknown status.")
    sql = SELECT + " WHERE c.owner_id = %s AND c.full_name ILIKE %s"
    params = [owner_id, like_pattern(query)]
    if status:
        sql += " AND l.status = %s"
        params.append(status)
    return get_db().execute(sql + " ORDER BY l.issued_on DESC, l.id DESC", params).fetchall()


def get(owner_id, loan_id):
    row = get_db().execute(
        SELECT + " WHERE l.id = %s AND c.owner_id = %s", (loan_id, owner_id)).fetchone()
    if not row:
        raise ApiError("Loan not found.", 404)
    return row


def lock(owner_id, loan_id):
    """Lock the loan row until the transaction ends, then read fresh totals.

    Without this, two simultaneous repayments could both pass the balance check.
    """
    locked = get_db().execute(
        """SELECT l.id FROM loans l JOIN customers c ON c.id = l.customer_id
           WHERE l.id = %s AND c.owner_id = %s FOR UPDATE OF l""",
        (loan_id, owner_id),
    ).fetchone()
    if not locked:
        raise ApiError("Loan not found.", 404)
    return get(owner_id, loan_id)


def sync_status(loan_id):
    """'repaid' is derived from repayments; 'defaulted' stays until fully paid."""
    get_db().execute(
        """UPDATE loans l SET status = CASE
               WHEN (SELECT COALESCE(SUM(amount), 0) FROM repayments WHERE loan_id = l.id)
                    >= l.total_repayable THEN 'repaid'
               WHEN l.status = 'defaulted' THEN 'defaulted'
               ELSE 'pending'
           END
           WHERE l.id = %s""",
        (loan_id,),
    )


def create(owner_id, data):
    customer_id = integer_id(data, "customer_id")
    fields = _fields(data)
    with get_db().transaction():
        customers.get(owner_id, customer_id)  # must be your own customer
        row = get_db().execute(
            """INSERT INTO loans (customer_id, principal, total_repayable, issued_on, due_on)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (customer_id, *fields),
        ).fetchone()
    return get(owner_id, row["id"])


def update(owner_id, loan_id, data):
    principal, total, issued_on, due_on = _fields(data)
    with get_db().transaction():
        loan = lock(owner_id, loan_id)
        if total < loan["amount_repaid"]:
            invalid("total_repayable", f"Already repaid {loan['amount_repaid']}; total cannot be lower.")
        first = get_db().execute(
            "SELECT MIN(paid_on) AS first FROM repayments WHERE loan_id = %s", (loan_id,)
        ).fetchone()["first"]
        if first and issued_on > first:
            invalid("issued_on", "Issue date cannot be after the first repayment.")
        get_db().execute(
            """UPDATE loans SET principal = %s, total_repayable = %s, issued_on = %s, due_on = %s
               WHERE id = %s""",
            (principal, total, issued_on, due_on, loan_id),
        )
        sync_status(loan_id)
    return get(owner_id, loan_id)


def set_status(owner_id, loan_id, data):
    status = data.get("status")
    if status not in ("pending", "defaulted"):
        invalid("status", "Status can be set to pending or defaulted. Repaid is automatic.")
    with get_db().transaction():
        if lock(owner_id, loan_id)["status"] == "repaid":
            raise ApiError("This loan is already fully repaid.", 409)
        get_db().execute("UPDATE loans SET status = %s WHERE id = %s", (status, loan_id))
    return get(owner_id, loan_id)


def delete(owner_id, loan_id):
    get(owner_id, loan_id)
    get_db().execute("DELETE FROM loans WHERE id = %s", (loan_id,))  # repayments cascade

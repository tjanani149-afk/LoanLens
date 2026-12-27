from datetime import date

from ..db import get_db
from ..errors import ApiError
from ..validation import invalid, iso_date, money, text
from . import loans

COLUMNS = "id, loan_id, amount, paid_on, note, created_at"


def history(loan_id):
    return get_db().execute(
        f"SELECT {COLUMNS} FROM repayments WHERE loan_id = %s ORDER BY paid_on DESC, id DESC",
        (loan_id,),
    ).fetchall()


def record(owner_id, loan_id, data):
    amount = money(data, "amount")
    paid_on = iso_date(data, "paid_on")
    note = text(data, "note", 200, required=False)
    if paid_on > date.today():
        invalid("paid_on", "Payment date cannot be in the future.")

    with get_db().transaction():  # insert and status change succeed or fail together
        loan = loans.lock(owner_id, loan_id)
        if paid_on < loan["issued_on"]:
            invalid("paid_on", "Payment date cannot be before the loan was issued.")
        if amount > loan["outstanding"]:
            invalid("amount", f"Amount exceeds the outstanding balance of {loan['outstanding']}.")
        repayment = get_db().execute(
            f"""INSERT INTO repayments (loan_id, amount, paid_on, note)
                VALUES (%s, %s, %s, %s) RETURNING {COLUMNS}""",
            (loan_id, amount, paid_on, note),
        ).fetchone()
        loans.sync_status(loan_id)
    return repayment, loans.get(owner_id, loan_id)


def delete(owner_id, repayment_id):
    """Undo a repayment entered by mistake."""
    with get_db().transaction():
        row = get_db().execute(
            "SELECT loan_id FROM repayments WHERE id = %s", (repayment_id,)).fetchone()
        if not row:
            raise ApiError("Repayment not found.", 404)
        loans.lock(owner_id, row["loan_id"])  # 404 if the loan is not yours
        get_db().execute("DELETE FROM repayments WHERE id = %s", (repayment_id,))
        loans.sync_status(row["loan_id"])
    return loans.get(owner_id, row["loan_id"])

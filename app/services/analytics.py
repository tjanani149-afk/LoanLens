"""All dashboard numbers are calculated from database rows."""
from ..db import get_db

TOTALS = """
    WITH mine AS (
        SELECT l.id, l.principal, l.total_repayable, l.status
        FROM loans l JOIN customers c ON c.id = l.customer_id
        WHERE c.owner_id = %s
    ), paid AS (
        SELECT r.loan_id, SUM(r.amount) AS amount
        FROM repayments r JOIN mine m ON m.id = r.loan_id
        GROUP BY r.loan_id
    )
    SELECT
        (SELECT COUNT(*) FROM customers WHERE owner_id = %s) AS total_customers,
        COUNT(m.id) AS total_loans,
        COUNT(*) FILTER (WHERE m.status = 'repaid')    AS repaid_loans,
        COUNT(*) FILTER (WHERE m.status = 'pending')   AS pending_loans,
        COUNT(*) FILTER (WHERE m.status = 'defaulted') AS defaulted_loans,
        COALESCE(SUM(m.principal), 0)::numeric(14,2)       AS total_loan_amount,
        COALESCE(SUM(m.total_repayable), 0)::numeric(14,2) AS total_repayable,
        COALESCE(SUM(p.amount), 0)::numeric(14,2)          AS total_repaid,
        COALESCE(SUM(m.total_repayable - COALESCE(p.amount, 0)), 0)::numeric(14,2)
            AS outstanding_balance
    FROM mine m LEFT JOIN paid p ON p.loan_id = m.id
"""

MONTHLY = """
    SELECT to_char(r.paid_on, 'YYYY-MM') AS month,
           SUM(r.amount)::numeric(14,2) AS total,
           COUNT(*) AS payments
    FROM repayments r
    JOIN loans l ON l.id = r.loan_id
    JOIN customers c ON c.id = l.customer_id
    WHERE c.owner_id = %s
      AND r.paid_on >= date_trunc('month', CURRENT_DATE) - INTERVAL '11 months'
    GROUP BY month ORDER BY month
"""


def dashboard(owner_id):
    totals = get_db().execute(TOTALS, (owner_id, owner_id)).fetchone()
    monthly = get_db().execute(MONTHLY, (owner_id,)).fetchall()
    has_sample = get_db().execute(
        "SELECT EXISTS (SELECT 1 FROM customers WHERE owner_id = %s AND is_sample) AS yes",
        (owner_id,),
    ).fetchone()["yes"]
    return {**totals, "monthly_repayments": monthly, "has_sample_data": has_sample}

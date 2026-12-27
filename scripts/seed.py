"""Load FICTIONAL sample data for a demo account. Never use on real data."""
import os
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.db import connect  # noqa: E402

DEMO_EMAIL = "demo@example.com"

# name, principal, total repayable, issued N days ago, term days, defaulted, payments
SAMPLES = [
    ("Sample Borrower A", "50000", "55000", 180, 365, False,
     [("9000", 150), ("9000", 120), ("9000", 90), ("9000", 60), ("9000", 30)]),
    ("Sample Borrower B", "20000", "21500", 150, 180, False, [("10750", 110), ("10750", 45)]),
    ("Sample Borrower C", "75000", "84000", 210, 180, True, [("14000", 160), ("7000", 100)]),
    ("Sample Borrower D", "30000", "32400", 90, 365, False, [("5400", 55), ("5400", 20)]),
    ("Sample Borrower E", "15000", "15750", 130, 120, False, [("7875", 80), ("7875", 12)]),
    ("Sample Borrower F", "100000", "112000", 25, 730, False, [("4700", 2)]),
]


def seed(url, password):
    db = connect(url)
    try:
        with db.transaction():
            user = db.execute(
                """INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)
                   ON CONFLICT (email) DO NOTHING RETURNING id""",
                ("Demo User", DEMO_EMAIL, generate_password_hash(password)),
            ).fetchone()
            if not user:
                print("Sample data already exists. Nothing changed.")
                return
            today = date.today()
            for number, (name, principal, total, age, term, defaulted, payments) in enumerate(SAMPLES, 1):
                customer = db.execute(
                    """INSERT INTO customers (owner_id, full_name, email, is_sample)
                       VALUES (%s, %s, %s, TRUE) RETURNING id""",
                    (user["id"], name, f"borrower{number}@example.com"),
                ).fetchone()
                issued = today - timedelta(days=age)
                paid = sum(Decimal(amount) for amount, _ in payments)
                status = "repaid" if paid >= Decimal(total) else "defaulted" if defaulted else "pending"
                loan = db.execute(
                    """INSERT INTO loans (customer_id, principal, total_repayable, issued_on, due_on, status)
                       VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
                    (customer["id"], Decimal(principal), Decimal(total), issued,
                     issued + timedelta(days=term), status),
                ).fetchone()
                for amount, days_ago in payments:
                    db.execute(
                        "INSERT INTO repayments (loan_id, amount, paid_on, note) VALUES (%s, %s, %s, %s)",
                        (loan["id"], Decimal(amount), today - timedelta(days=days_ago), "Sample payment"),
                    )
        print(f"Sample data created. Log in as {DEMO_EMAIL}")
    finally:
        db.close()


if __name__ == "__main__":
    load_dotenv()
    demo_password = os.environ.get("DEMO_PASSWORD", "")
    if len(demo_password) < 8:
        sys.exit("Set DEMO_PASSWORD (at least 8 characters) in .env first.")
    seed(os.environ["DATABASE_URL"], demo_password)

from datetime import date


def test_empty_dashboard(api):
    data = api.call("GET", "/api/dashboard").get_json()
    assert data["total_loans"] == 0
    assert data["outstanding_balance"] == "0.00"
    assert data["monthly_repayments"] == []


def test_dashboard_matches_database_records(api):
    customer = api.make_customer()
    first = api.make_loan(customer["id"]).get_json()["loan"]
    api.make_loan(customer["id"], principal="500", total_repayable="550")
    today = date.today().isoformat()
    for amount in ("100", "200"):  # two payments on one loan must not double-count it
        api.call("POST", f"/api/loans/{first['id']}/repayments", {"amount": amount, "paid_on": today})

    data = api.call("GET", "/api/dashboard").get_json()
    assert data["total_customers"] == 1
    assert data["total_loans"] == data["pending_loans"] == 2
    assert data["total_loan_amount"] == "1500.00"
    assert data["total_repaid"] == "300.00"
    assert data["outstanding_balance"] == "1350.00"
    assert data["monthly_repayments"] == [{"month": today[:7], "total": "300.00", "payments": 2}]

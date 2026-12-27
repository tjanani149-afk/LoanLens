from concurrent.futures import ThreadPoolExecutor

import pytest

from .conftest import Api


def pay(api, loan_id, amount, paid_on="2025-02-01"):
    return api.call("POST", f"/api/loans/{loan_id}/repayments",
                    {"amount": amount, "paid_on": paid_on})


def test_customer_create_search_update_delete(api):
    customer = api.make_customer()
    assert customer["full_name"] == "Test Customer"
    assert len(api.call("GET", "/api/customers?q=test").get_json()["customers"]) == 1
    assert api.call("GET", "/api/customers?q=%25").get_json()["customers"] == []
    updated = api.call("PUT", f"/api/customers/{customer['id']}",
                       {"full_name": "Renamed", "email": "new@example.com"})
    assert updated.get_json()["customer"]["full_name"] == "Renamed"
    assert api.call("DELETE", f"/api/customers/{customer['id']}").status_code == 204


def test_duplicate_customer_email(api):
    api.make_customer()
    second = api.make_customer("c2@example.com")
    body = {"full_name": "Again", "email": "c1@example.com"}
    assert api.call("POST", "/api/customers", body).status_code == 409
    assert api.call("PUT", f"/api/customers/{second['id']}", body).status_code == 409


def test_customer_with_loans_cannot_be_deleted(api, loan):
    assert api.call("DELETE", f"/api/customers/{loan['customer_id']}").status_code == 409


def test_loan_creation_and_update(api, loan):
    assert loan["status"] == "pending"
    assert loan["outstanding"] == "1100.00"
    response = api.call("PUT", f"/api/loans/{loan['id']}", {
        "principal": "2000", "total_repayable": "2200",
        "issued_on": "2025-01-01", "due_on": "2026-01-01"})
    assert response.status_code == 200
    assert response.get_json()["loan"]["outstanding"] == "2200.00"


@pytest.mark.parametrize("changes", [
    {"principal": "-5"}, {"principal": "0"}, {"principal": "abc"}, {"principal": "NaN"},
    {"principal": "10.999"}, {"principal": "1e9"}, {"principal": True}, {"principal": "99999999999"},
    {"total_repayable": "500"}, {"due_on": "2024-01-01"}, {"issued_on": "not-a-date"},
])
def test_invalid_loan_input(api, changes):
    assert api.make_loan(api.make_customer()["id"], **changes).status_code == 422


@pytest.mark.parametrize("amount,paid_on", [
    ("0", "2025-02-01"), ("-1", "2025-02-01"), ("1100.01", "2025-02-01"),
    ("10", "2999-01-01"), ("10", "2024-12-31"),
])
def test_invalid_repayment(api, loan, amount, paid_on):
    assert pay(api, loan["id"], amount, paid_on).status_code == 422


def test_repayments_update_status_and_history(api, loan):
    assert pay(api, loan["id"], "100.50").get_json()["loan"]["outstanding"] == "999.50"
    final = pay(api, loan["id"], "999.50").get_json()
    assert final["loan"]["status"] == "repaid"
    detail = api.call("GET", f"/api/loans/{loan['id']}").get_json()["loan"]
    assert len(detail["repayments"]) == 2

    undone = api.call("DELETE", f"/api/repayments/{final['repayment']['id']}").get_json()
    assert undone["loan"]["status"] == "pending"


def test_defaulted_status_and_filter(api, loan):
    path = f"/api/loans/{loan['id']}/status"
    assert api.call("PATCH", path, {"status": "repaid"}).status_code == 422
    assert api.call("PATCH", path, {"status": "defaulted"}).status_code == 200
    assert pay(api, loan["id"], "100").get_json()["loan"]["status"] == "defaulted"
    assert len(api.call("GET", "/api/loans?status=defaulted").get_json()["loans"]) == 1
    assert api.call("GET", "/api/loans?status=repaid").get_json()["loans"] == []


def test_total_cannot_drop_below_amount_repaid(api, loan):
    pay(api, loan["id"], "1050")
    response = api.call("PUT", f"/api/loans/{loan['id']}", {
        "principal": "900", "total_repayable": "1000",
        "issued_on": "2025-01-01", "due_on": "2025-12-31"})
    assert response.status_code == 422


def test_loan_delete_removes_history(api, loan):
    pay(api, loan["id"], "10")
    assert api.call("DELETE", f"/api/loans/{loan['id']}").status_code == 204
    assert api.call("GET", f"/api/loans/{loan['id']}").status_code == 404


def test_simultaneous_repayments_cannot_overpay(app, api, loan):
    clients = []
    for _ in range(5):
        client = Api(app)
        client.call("POST", "/api/auth/login",
                    {"email": "tester@example.com", "password": "test-password-1"})
        clients.append(client)
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda c: pay(c, loan["id"], "1100").status_code, clients))
    assert sorted(codes) == [201, 422, 422, 422, 422]

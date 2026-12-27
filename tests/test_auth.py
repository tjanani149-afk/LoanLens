from app.db import connect

from .conftest import Api


def test_register_stores_a_hash_not_the_password(app, api):
    db = connect(app.config["DATABASE_URL"])
    stored = db.execute("SELECT password_hash FROM users").fetchone()["password_hash"]
    db.close()
    assert "test-password-1" not in stored


def test_duplicate_email_is_rejected(app, api):
    assert Api(app).register().status_code == 409


def test_login_logout(app, api):
    assert api.call("POST", "/api/auth/logout").status_code == 200
    assert api.call("GET", "/api/auth/me").status_code == 401
    response = api.call("POST", "/api/auth/login",
                        {"email": "TESTER@example.com", "password": "test-password-1"})
    assert response.status_code == 200
    assert api.call("GET", "/api/auth/me").status_code == 200


def test_invalid_login_gives_the_same_message(app, api):
    client = Api(app)
    wrong = client.call("POST", "/api/auth/login",
                        {"email": "tester@example.com", "password": "wrong-password"})
    unknown = client.call("POST", "/api/auth/login",
                          {"email": "nobody@example.com", "password": "wrong-password"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json()


def test_protected_routes_need_login(app):
    client = app.test_client()
    for path in ("/api/customers", "/api/loans", "/api/dashboard", "/api/loans/1"):
        assert client.get(path).status_code == 401
    assert client.get("/").status_code == 302


def test_missing_csrf_token_is_rejected(api):
    response = api.client.post("/api/customers", json={"full_name": "X", "email": "x@example.com"})
    assert response.status_code == 403


def test_users_cannot_see_or_change_each_others_data(app, api, loan):
    paid = api.call("POST", f"/api/loans/{loan['id']}/repayments",
                    {"amount": "10", "paid_on": "2025-02-01"}).get_json()["repayment"]
    other = Api(app)
    other.register("other@example.com")

    assert other.call("GET", "/api/loans").get_json()["loans"] == []
    assert other.call("GET", f"/api/loans/{loan['id']}").status_code == 404
    assert other.call("DELETE", f"/api/loans/{loan['id']}").status_code == 404
    assert other.call("DELETE", f"/api/customers/{loan['customer_id']}").status_code == 404
    assert other.call("DELETE", f"/api/repayments/{paid['id']}").status_code == 404
    assert other.make_loan(loan["customer_id"]).status_code == 404

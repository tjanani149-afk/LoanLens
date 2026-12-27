"""Tests run against a separate PostgreSQL database whose name ends in _test."""
import os
from urllib.parse import urlsplit

import pytest
from dotenv import load_dotenv

from app import create_app
from app.db import connect
from scripts.migrate import migrate

load_dotenv()


@pytest.fixture(scope="session")
def database_url():
    url = os.environ.get("TEST_DATABASE_URL", "")
    # Safety guard: the tests erase tables, so refuse any other database.
    if not urlsplit(url).path.endswith("_test"):
        pytest.exit("Set TEST_DATABASE_URL to a database whose name ends with _test", 1)
    migrate(url)
    return url


@pytest.fixture
def app(database_url):
    db = connect(database_url)
    db.execute("TRUNCATE users, customers, loans, repayments RESTART IDENTITY CASCADE")
    db.close()
    return create_app({"TESTING": True, "SECRET_KEY": "test-only-key", "DATABASE_URL": database_url})


class Api:
    """A test client that sends the CSRF token, like the browser does."""

    def __init__(self, app):
        self.client = app.test_client()
        self.token = self.client.get("/api/auth/csrf").get_json()["csrf_token"]

    def call(self, method, path, body=None):
        response = self.client.open(path, method=method, json=body,
                                    headers={"X-CSRFToken": self.token})
        data = response.get_json(silent=True)
        if data and "csrf_token" in data:
            self.token = data["csrf_token"]
        return response

    def register(self, email="tester@example.com", password="test-password-1"):
        return self.call("POST", "/api/auth/register",
                         {"name": "Tester", "email": email, "password": password})

    def make_customer(self, email="c1@example.com"):
        return self.call("POST", "/api/customers",
                         {"full_name": "Test Customer", "email": email}).get_json()["customer"]

    def make_loan(self, customer_id, **changes):
        body = {"customer_id": customer_id, "principal": "1000", "total_repayable": "1100",
                "issued_on": "2025-01-01", "due_on": "2025-12-31", **changes}
        return self.call("POST", "/api/loans", body)


@pytest.fixture
def api(app):
    """A logged-in user."""
    client = Api(app)
    assert client.register().status_code == 201
    return client


@pytest.fixture
def loan(api):
    return api.make_loan(api.make_customer()["id"]).get_json()["loan"]

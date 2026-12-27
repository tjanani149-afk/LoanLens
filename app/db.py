"""Database connection handling: one connection per request.

The connection is in autocommit mode. Multi-step changes are wrapped in
`with get_db().transaction():` so they all succeed or all roll back.
"""
import psycopg
from psycopg.rows import dict_row
from flask import current_app, g


def connect(url):
    return psycopg.connect(url, row_factory=dict_row, autocommit=True)


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_URL"])
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

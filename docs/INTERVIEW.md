# Interview preparation

## How one request travels
Recording a repayment: `app.js` builds the form -> `api.js` sends JSON with the session cookie and
CSRF header -> `security.py` checks the token -> `routes/loans.py` requires login ->
`services/repayments.py` validates, opens a transaction, locks the loan, inserts, updates status ->
JSON comes back -> the page redraws.

## Key ideas
- **REST:** URLs name resources; the HTTP method names the action; status codes report the result.
- **Relationships:** one-to-many at each level; foreign keys stop orphan rows.
- **Authentication vs authorisation:** who you are (session) vs what you may touch (`owner_id`).
- **Sessions:** the cookie is signed, so it cannot be altered, but it is **not encrypted**.
- **Docker:** `web` and `db` are two containers; `web` reaches the database by the host name `db`.
  The volume `pgdata` keeps data when containers are removed.
- **Linux:** the container runs Linux, as a non-root user, with Gunicorn instead of Flask's dev server.
- **Testing:** integration tests through the Flask test client against real PostgreSQL.

## Questions to practise
1. Why `NUMERIC`, not `float`? Binary floats cannot store values like 0.1 exactly.
2. What does `FOR UPDATE` prevent? Two payments reading the same balance and overpaying.
3. How is SQL injection prevented? Values are sent as parameters, apart from the SQL text.
4. Why does the f-string in `customers.py` not allow injection? It inserts only fixed column names.
5. Why 404 instead of 403 for another user's loan? It does not reveal that the record exists.
6. What is CSRF, and why does the token stop it? Another site can make your browser send the
   cookie, but cannot read the token needed for the header.
7. Why is balance not stored? A stored copy can disagree with the repayments.
8. Why `LATERAL` / a `paid` CTE? Joining repayments directly would count a loan once per payment.
9. Why raw SQL instead of an ORM? Visible queries and fewer layers; more hand-written mapping.
10. What would you change at scale? Pagination, connection pooling, rate limiting, server-side
    sessions, a migration tool such as Alembic.

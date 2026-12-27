FROM python:3.13-slim

WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# Apply migrations, then start the production server.
CMD ["sh", "-c", "python scripts/migrate.py && exec gunicorn --bind 0.0.0.0:8000 --workers 2 run:app"]

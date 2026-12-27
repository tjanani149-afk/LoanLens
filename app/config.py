import os
from datetime import timedelta


def load_config(overrides=None):
    """Read settings from environment variables. Secrets have no defaults."""
    config = {
        "SECRET_KEY": os.environ.get("SECRET_KEY"),
        "DATABASE_URL": os.environ.get("DATABASE_URL"),
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        # Set to 1 when the site is served over HTTPS.
        "SESSION_COOKIE_SECURE": os.environ.get("SESSION_COOKIE_SECURE") == "1",
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=8),
        "MAX_CONTENT_LENGTH": 64 * 1024,
    }
    config.update(overrides or {})

    missing = [key for key in ("SECRET_KEY", "DATABASE_URL") if not config[key]]
    if missing:
        raise RuntimeError(f"Missing required settings: {', '.join(missing)}. See .env.example")
    return config

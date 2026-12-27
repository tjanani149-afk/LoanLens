from flask import Flask

from .config import load_config
from .db import close_db
from .errors import register_error_handlers
from .json_provider import AppJSONProvider
from .routes import register_blueprints
from .security import register_security


def create_app(overrides=None):
    """Application factory: tests pass `overrides` to use their own database."""
    app = Flask(__name__)
    app.config.update(load_config(overrides))
    app.json = AppJSONProvider(app)

    app.teardown_appcontext(close_db)
    register_security(app)
    register_error_handlers(app)
    register_blueprints(app)
    return app

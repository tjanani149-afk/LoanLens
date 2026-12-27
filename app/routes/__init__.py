from . import analytics, auth, customers, loans, pages


def register_blueprints(app):
    for module in (auth, customers, loans, analytics, pages):
        app.register_blueprint(module.bp)

from datetime import date

from flask.json.provider import DefaultJSONProvider


class AppJSONProvider(DefaultJSONProvider):
    """Dates as ISO 8601. Decimals are already sent as strings by Flask."""

    @staticmethod
    def default(value):
        if isinstance(value, date):  # also covers datetime
            return value.isoformat()
        return DefaultJSONProvider.default(value)

from __future__ import annotations

from flask import Flask

from config import settings
from .views import bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=settings.app_secret_key,
        JSON_SORT_KEYS=False,
    )
    app.register_blueprint(bp)
    return app

from __future__ import annotations

from flask import Flask

from app import create_app
from config import settings

app: Flask = create_app()


if __name__ == "__main__":
    app.run(host=settings.app_host, port=settings.app_port, debug=settings.app_debug)

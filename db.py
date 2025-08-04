from contextlib import contextmanager
from typing import Iterator

import pymysql

from config import settings


def get_connection(**overrides):
    conn = pymysql.connect(
        host=overrides.get("host", settings.db_host),
        port=overrides.get("port", settings.db_port),
        user=overrides.get("user", settings.db_user),
        password=overrides.get("password", settings.db_password),
        database=overrides.get("database", settings.db_name),
        autocommit=True,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    return conn


@contextmanager
def db_cursor(**overrides) -> Iterator[pymysql.cursors.Cursor]:
    conn = get_connection(**overrides)
    try:
        with conn.cursor() as cursor:
            yield cursor
    finally:
        conn.close()

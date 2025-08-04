#!/usr/bin/env python3
"""Apply the base MariaDB schema for the books archive."""

from pathlib import Path

from config import settings
from db import db_cursor


SCHEMA_PATH = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"


def apply_schema() -> None:
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in sql.split(";" ) if stmt.strip()]
    with db_cursor(database="mysql") as cursor:
        cursor.execute("CREATE DATABASE IF NOT EXISTS %s CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci", (settings.db_name,))
    with db_cursor() as cursor:
        for stmt in statements:
            cursor.execute(stmt)


if __name__ == "__main__":
    apply_schema()

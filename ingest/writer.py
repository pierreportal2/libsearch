from __future__ import annotations

from typing import Iterable

from db import get_connection

from ingest.utils import BookRow


INSERT_SQL = """
INSERT INTO books (
    source,
    source_id,
    title,
    author,
    language,
    extension,
    filesize_bytes,
    md5,
    identifier,
    isbn10,
    isbn13,
    year,
    publisher
) VALUES (
    %(source)s,
    %(source_id)s,
    %(title)s,
    %(author)s,
    %(language)s,
    %(extension)s,
    %(filesize_bytes)s,
    %(md5)s,
    %(identifier)s,
    %(isbn10)s,
    %(isbn13)s,
    %(year)s,
    %(publisher)s
) ON DUPLICATE KEY UPDATE
    title = VALUES(title),
    author = VALUES(author),
    language = VALUES(language),
    extension = VALUES(extension),
    filesize_bytes = VALUES(filesize_bytes),
    md5 = VALUES(md5),
    identifier = VALUES(identifier),
    isbn10 = VALUES(isbn10),
    isbn13 = VALUES(isbn13),
    year = VALUES(year),
    publisher = VALUES(publisher)
"""


def insert_books(rows: Iterable[BookRow]) -> int:
    """Insert a batch of BookRow entries, returning inserted count."""
    rows_list = list(rows)
    if not rows_list:
        return 0
    payload = [row.__dict__ for row in rows_list]
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.executemany(INSERT_SQL, payload)
        conn.commit()
    return len(rows_list)

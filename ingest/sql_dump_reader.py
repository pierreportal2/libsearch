"""Utilities for streaming INSERT rows from MySQL dump files."""

from __future__ import annotations

import gzip
import io
import logging
import os
import re
from typing import Iterable, Iterator, List, Sequence

logger = logging.getLogger(__name__)

INSERT_RE = re.compile(r"INSERT\s+INTO\s+`?(?P<table>[A-Za-z0-9_]+)`?\s+VALUES", re.IGNORECASE)


def open_sql_file(path: str) -> io.TextIOBase:
    """Open a SQL dump as a text stream supporting .gz files."""
    if path.endswith(".gz"):
        return io.TextIOWrapper(gzip.open(path, "rb"), encoding="utf-8", errors="ignore")
    return open(path, "r", encoding="utf-8", errors="ignore")


def iter_insert_chunks(path: str, tables: Sequence[str] | None = None) -> Iterator[tuple[str, str]]:
    """Yield (table, values_sql) pairs for each INSERT statement in *path*.

    Parameters
    ----------
    path:
        File path to the SQL dump.
    tables:
        Optional whitelist of table names to consider.
    """
    tables_set = set(tables) if tables else None
    with open_sql_file(path) as fh:
        buffer: List[str] = []
        current_table: str | None = None
        for line in fh:
            if not buffer:
                match = INSERT_RE.search(line)
                if not match:
                    continue
                current_table = match.group("table")
                if tables_set and current_table not in tables_set:
                    current_table = None
                    continue
                buffer.append(line)
                if line.rstrip().endswith(";"):
                    values_sql = line.split("VALUES", 1)[1].rsplit(";", 1)[0]
                    yield current_table, values_sql
                    buffer.clear()
                    current_table = None
                continue

            if current_table is None:
                # We are skipping this INSERT because it is not whitelisted.
                if line.rstrip().endswith(";"):
                    buffer.clear()
                continue

            buffer.append(line)
            if line.rstrip().endswith(";"):
                sql = "".join(buffer)
                values_sql = sql.split("VALUES", 1)[1].rsplit(";", 1)[0]
                yield current_table, values_sql
                buffer.clear()
                current_table = None


def parse_insert_values(values_sql: str) -> Iterator[List[str | None]]:
    """Parse the VALUES section of an INSERT statement into rows.

    This is a minimal SQL parser that understands MySQL string escaping.
    """
    current_row: List[str | None] = []
    current_token: List[str] = []
    depth = 0
    in_string = False
    escape_next = False

    def flush_token() -> None:
        nonlocal current_token
        token = "".join(current_token).strip()
        if token == "":
            current_row.append("")
        elif token.upper() == "NULL":
            current_row.append(None)
        else:
            current_row.append(token)
        current_token = []

    i = 0
    while i < len(values_sql):
        ch = values_sql[i]
        if in_string:
            if escape_next:
                current_token.append(_translate_escape(ch))
                escape_next = False
            elif ch == "\\":
                escape_next = True
            elif ch == "'":
                in_string = False
            else:
                current_token.append(ch)
            i += 1
            continue

        if ch == "'":
            in_string = True
            i += 1
            continue

        if ch == "(":
            if depth == 0:
                current_row = []
                current_token = []
            else:
                current_token.append(ch)
            depth += 1
            i += 1
            continue

        if ch == ")":
            depth -= 1
            if depth == 0:
                flush_token()
                yield current_row
                current_row = []
                current_token = []
            else:
                current_token.append(ch)
            i += 1
            continue

        if ch == ",":
            if depth == 0:
                # row separator
                i += 1
                continue
            if depth == 1:
                flush_token()
            else:
                current_token.append(ch)
            i += 1
            continue

        if ch in {"\n", "\r", "\t", " "}:
            if depth >= 1:
                current_token.append(ch)
            i += 1
            continue

        current_token.append(ch)
        i += 1

    if current_row:
        yield current_row


def _translate_escape(ch: str) -> str:
    mapping = {
        "0": "\0",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "\\": "\\",
        "'": "'",
        '"': '"',
        "b": "\b",
        "Z": "\x1a",
    }
    return mapping.get(ch, ch)


def iter_rows_from_dump(path: str, table: str) -> Iterator[List[str | None]]:
    for tbl, values_sql in iter_insert_chunks(path, tables=[table]):
        if tbl != table:
            continue
        for row in parse_insert_values(values_sql):
            yield row

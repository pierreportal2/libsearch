#!/usr/bin/env python3
"""Index filtered metadata from MariaDB into Elasticsearch."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Dict, List

import requests

from config import settings
from db import get_connection

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

MAPPING_PATH = Path(__file__).resolve().parent.parent / "sql" / "es_books_mapping.json"
ES_TIMEOUT = 30


def main() -> None:
    parser = argparse.ArgumentParser(description="Index MariaDB rows into Elasticsearch")
    parser.add_argument("--recreate", action="store_true", help="Recreate the Elasticsearch index")
    parser.add_argument("--chunk-size", type=int, default=1000)
    args = parser.parse_args()

    base_url = f"http://{settings.es_host}:{settings.es_port}"
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})

    ensure_index(session, base_url, settings.es_index, recreate=args.recreate)
    total = 0
    for payload in iter_bulk_payloads(args.chunk_size):
        if not payload:
            break
        bulk_index(session, base_url, payload)
        total += len(payload) // 2
    logger.info("Indexed %d documents", total)


def ensure_index(session: requests.Session, base_url: str, index: str, recreate: bool = False) -> None:
    resp = session.get(f"{base_url}/{index}", timeout=ES_TIMEOUT)
    if resp.status_code == 200 and not recreate:
        logger.info("Elasticsearch index '%s' already exists", index)
        return
    if resp.status_code == 200 and recreate:
        logger.info("Deleting existing index '%s'", index)
        del_resp = session.delete(f"{base_url}/{index}", timeout=ES_TIMEOUT)
        del_resp.raise_for_status()
    logger.info("Creating index '%s'", index)
    mapping = json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    create_resp = session.put(f"{base_url}/{index}", json=mapping, timeout=ES_TIMEOUT)
    create_resp.raise_for_status()


def iter_bulk_payloads(chunk_size: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            last_id = 0
            while True:
                cursor.execute(
                    """
                    SELECT id, source, source_id, title, author, language, extension,
                           filesize_bytes, md5, identifier, isbn10, isbn13, year, publisher
                    FROM books
                    WHERE id > %s
                    ORDER BY id
                    LIMIT %s
                    """,
                    (last_id, chunk_size),
                )
                rows = cursor.fetchall()
                if not rows:
                    break
                payload: List[str] = []
                for row in rows:
                    payload.extend(serialize_row(row))
                last_id = rows[-1]["id"]
                yield payload


def serialize_row(row: Dict[str, object]) -> List[str]:
    action = {"index": {"_index": settings.es_index, "_id": row["id"]}}
    document = {
        "title": row.get("title"),
        "author": row.get("author"),
        "title_author": " ".join(filter(None, [row.get("title"), row.get("author")])).strip(),
        "language": row.get("language"),
        "extension": row.get("extension"),
        "filesize_mb": (row.get("filesize_bytes") or 0) / 1048576,
        "filesize_bytes": row.get("filesize_bytes"),
        "md5": row.get("md5"),
        "identifier": row.get("identifier"),
        "isbn10": row.get("isbn10"),
        "isbn13": row.get("isbn13"),
        "year": row.get("year"),
        "publisher": row.get("publisher"),
        "source": row.get("source"),
        "source_id": row.get("source_id"),
    }
    return [json.dumps(action, ensure_ascii=False), json.dumps(document, ensure_ascii=False)]


def bulk_index(session: requests.Session, base_url: str, payload_lines: List[str]) -> None:
    data = "\n".join(payload_lines) + "\n"
    resp = session.post(
        f"{base_url}/_bulk",
        data=data,
        headers={"Content-Type": "application/x-ndjson"},
        timeout=ES_TIMEOUT,
    )
    resp.raise_for_status()
    content = resp.json()
    if content.get("errors"):
        raise RuntimeError(f"Bulk indexing had errors: {content}")


if __name__ == "__main__":
    main()

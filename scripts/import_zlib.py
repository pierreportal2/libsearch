#!/usr/bin/env python3
"""Import Z-Library metadata into MariaDB."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from ingest.writer import insert_books
from ingest.zlib import iter_zlib_books
from scripts.ingest_common import chunked

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "zlib"


def main() -> None:
    parser = argparse.ArgumentParser(description="Import Z-Library SQL dumps")
    parser.add_argument("--book-dump", default=None, help="Path to zlib_book SQL dump")
    parser.add_argument("--isbn-dump", default=None, help="Path to zlib_isbn SQL dump")
    parser.add_argument("--batch-size", type=int, default=500)
    args = parser.parse_args()

    book_path = Path(args.book_dump) if args.book_dump else find_dump(DEFAULT_DATA_DIR, "zlib_book.sql")
    isbn_path = Path(args.isbn_dump) if args.isbn_dump else find_dump(DEFAULT_DATA_DIR, "zlib_isbn.sql")

    if not book_path:
        raise SystemExit("Z-Library book dump not found")

    total = 0
    for chunk in chunked(iter_zlib_books(book_path, isbn_path), args.batch_size):
        total += insert_books(chunk)
    logger.info("Inserted %d Z-Library rows", total)


def find_dump(base: Path, filename: str) -> Path | None:
    candidates = [filename, f"{filename}.gz"]
    for candidate in candidates:
        path = base / candidate
        if path.exists():
            return path
    return None


if __name__ == "__main__":
    main()

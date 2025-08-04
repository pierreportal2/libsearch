#!/usr/bin/env python3
"""Import LibGen (libgenrs + libgenli) metadata into MariaDB."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Iterator

from ingest.libgenli import iter_libgenli_books
from ingest.libgenrs import iter_libgenrs_books, iter_libgenrs_fiction_books
from ingest.utils import BookRow
from ingest.writer import insert_books
from scripts.ingest_common import chunked

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def main() -> None:
    parser = argparse.ArgumentParser(description="Import LibGen dumps into MariaDB")
    parser.add_argument("--libgenrs-updated", default=None, help="Path to libgenrs updated SQL dump")
    parser.add_argument("--libgenrs-fiction", default=None, help="Path to libgenrs fiction SQL dump")
    parser.add_argument("--libgenli-dir", default=None, help="Directory containing libgenli SQL dumps")
    parser.add_argument("--batch-size", type=int, default=500)
    args = parser.parse_args()

    if args.libgenrs_updated is None:
        args.libgenrs_updated = find_dump(DEFAULT_DATA_DIR / "libgen", "libgen.sql")
    if args.libgenrs_fiction is None:
        args.libgenrs_fiction = find_dump(DEFAULT_DATA_DIR / "libgen", "fiction.sql")
    if args.libgenli_dir is None:
        args.libgenli_dir = DEFAULT_DATA_DIR / "libgenli"

    total_inserted = 0
    if args.libgenrs_updated and args.libgenrs_fiction:
        logger.info("Importing LibGen RS (non-fiction + fiction)")
        for chunk in chunked(_iter_libgenrs(args.libgenrs_updated, args.libgenrs_fiction), args.batch_size):
            total_inserted += insert_books(chunk)
        logger.info("Inserted %d LibGen RS rows", total_inserted)
    else:
        logger.warning("LibGen RS dumps not found; skipping")

    libgenli_inserted = 0
    libgenli_dir = Path(args.libgenli_dir)
    if libgenli_dir.exists():
        logger.info("Importing LibGen LI metadata")
        for chunk in chunked(iter_libgenli_books(libgenli_dir), args.batch_size):
            libgenli_inserted += insert_books(chunk)
        logger.info("Inserted %d LibGen LI rows", libgenli_inserted)
    else:
        logger.warning("LibGen LI directory %s not found; skipping", libgenli_dir)

    logger.info("Total inserted rows: %d", total_inserted + libgenli_inserted)


def _iter_libgenrs(updated_path: str | Path, fiction_path: str | Path) -> Iterator[BookRow]:
    updated_iter = iter_libgenrs_books(Path(updated_path))
    fiction_iter = iter_libgenrs_fiction_books(Path(fiction_path))
    for book in updated_iter:
        yield book
    for book in fiction_iter:
        yield book


def find_dump(base: Path, filename: str) -> str | None:
    candidates = [filename, f"{filename}.gz"]
    for candidate in candidates:
        path = base / candidate
        if path.exists():
            return str(path)
    return None


if __name__ == "__main__":
    main()

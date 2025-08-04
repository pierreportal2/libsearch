#!/usr/bin/env python3
"""Run the full metadata import (schema + LibGen + Z-Library)."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from config import settings
from scripts import setup_schema
from scripts.import_libgen import find_dump as find_libgen_dump, _iter_libgenrs
from scripts.import_zlib import find_dump as find_zlib_dump
from scripts.ingest_common import chunked
from ingest.libgenli import iter_libgenli_books
from ingest.utils import BookRow
from ingest.writer import insert_books
from ingest.zlib import iter_zlib_books

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def main() -> None:
    parser = argparse.ArgumentParser(description="Import all supported metadata sources")
    parser.add_argument("--skip-schema", action="store_true", help="Skip schema creation")
    parser.add_argument("--skip-libgen", action="store_true")
    parser.add_argument("--skip-zlib", action="store_true")
    parser.add_argument("--batch-size", type=int, default=settings.batch_size)
    args = parser.parse_args()

    if not args.skip_schema:
        logger.info("Applying database schema")
        setup_schema.apply_schema()

    batch_size = args.batch_size

    if not args.skip_libgen:
        logger.info("Importing LibGen datasets")
        libgenrs_updated = find_libgen_dump(DEFAULT_DATA_DIR / "libgen", "libgen.sql")
        libgenrs_fiction = find_libgen_dump(DEFAULT_DATA_DIR / "libgen", "fiction.sql")
        if libgenrs_updated and libgenrs_fiction:
            inserted = 0
            for chunk in chunked(_iter_libgenrs(libgenrs_updated, libgenrs_fiction), batch_size):
                inserted += insert_books(chunk)
            logger.info("Inserted %d LibGen RS rows", inserted)
        else:
            logger.warning("LibGen RS dumps missing; skipping")

        libgenli_dir = DEFAULT_DATA_DIR / "libgenli"
        if libgenli_dir.exists():
            inserted_li = 0
            for chunk in chunked(iter_libgenli_books(libgenli_dir), batch_size):
                inserted_li += insert_books(chunk)
            logger.info("Inserted %d LibGen LI rows", inserted_li)
        else:
            logger.warning("LibGen LI directory %s missing", libgenli_dir)

    if not args.skip_zlib:
        logger.info("Importing Z-Library metadata")
        zlib_book = find_zlib_dump(DEFAULT_DATA_DIR / "zlib", "zlib_book.sql")
        if not zlib_book:
            logger.warning("Z-Library book dump missing; skipping")
        else:
            zlib_isbn = find_zlib_dump(DEFAULT_DATA_DIR / "zlib", "zlib_isbn.sql")
            inserted_zlib = 0
            for chunk in chunked(iter_zlib_books(zlib_book, zlib_isbn), batch_size):
                inserted_zlib += insert_books(chunk)
            logger.info("Inserted %d Z-Library rows", inserted_zlib)


if __name__ == "__main__":
    main()

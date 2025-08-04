from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, Iterator, Tuple

from ingest.sql_dump_reader import iter_rows_from_dump
from ingest.utils import (
    BookRow,
    extract_isbns,
    normalize_extension,
    normalize_filesize,
    normalize_language,
    passes_filters,
)

logger = logging.getLogger(__name__)

LIBGENRS_UPDATED_TABLE = "libgenrs_updated"
LIBGENRS_FICTION_TABLE = "libgenrs_fiction"


def iter_libgenrs_books(libgen_sql_path: Path) -> Iterator[BookRow]:
    for row in iter_rows_from_dump(str(libgen_sql_path), LIBGENRS_UPDATED_TABLE):
        book = _row_to_book_from_updated(row)
        if book:
            yield book


def iter_libgenrs_fiction_books(fiction_sql_path: Path) -> Iterator[BookRow]:
    for row in iter_rows_from_dump(str(fiction_sql_path), LIBGENRS_FICTION_TABLE):
        book = _row_to_book_from_fiction(row)
        if book:
            yield book


def _row_to_book_from_updated(row: Iterable[str | None]) -> BookRow | None:
    values = list(row)
    try:
        source_id = values[0]
        title = values[1] or ""
        author = values[5] or None
        year = values[6] or None
        publisher = values[8] or None
        language_raw = values[12] or None
        identifier = values[16] or None
        identifier_no_dash = values[46] or None
        filesize_raw = values[35]
        extension_raw = values[36]
        md5_raw = values[37]
    except IndexError:
        logger.warning("Row shorter than expected for libgenrs_updated")
        return None

    language = normalize_language(language_raw)
    extension = normalize_extension(extension_raw)
    filesize = normalize_filesize(filesize_raw)
    md5 = (md5_raw or None)
    if md5:
        md5 = md5.lower()
    isbn10, isbn13 = extract_isbns(identifier, identifier_no_dash)

    if not passes_filters(language, extension, filesize):
        return None

    return BookRow(
        source="libgenrs",
        source_id=str(source_id),
        title=title.strip(),
        author=author.strip() if author else None,
        language=language,
        extension=extension,
        filesize_bytes=filesize or 0,
        md5=md5,
        identifier=identifier or identifier_no_dash,
        isbn10=isbn10,
        isbn13=isbn13,
        year=year.strip() if year else None,
        publisher=publisher.strip() if publisher else None,
    )


def _row_to_book_from_fiction(row: Iterable[str | None]) -> BookRow | None:
    values = list(row)
    try:
        source_id = values[0]
        md5_raw = values[1]
        title = values[2] or ""
        author = values[3] or None
        language_raw = values[6] or None
        year = values[7] or None
        publisher = values[8] or None
        identifier = values[10] or None
        extension_raw = values[14]
        filesize_raw = values[15]
    except IndexError:
        logger.warning("Row shorter than expected for libgenrs_fiction")
        return None

    language = normalize_language(language_raw)
    extension = normalize_extension(extension_raw)
    filesize = normalize_filesize(filesize_raw)
    md5 = (md5_raw or None)
    if md5:
        md5 = md5.lower()
    isbn10, isbn13 = extract_isbns(identifier)

    if not passes_filters(language, extension, filesize):
        return None

    return BookRow(
        source="libgenrs",
        source_id=f"fiction:{source_id}",
        title=title.strip(),
        author=author.strip() if author else None,
        language=language,
        extension=extension,
        filesize_bytes=filesize or 0,
        md5=md5,
        identifier=identifier,
        isbn10=isbn10,
        isbn13=isbn13,
        year=year.strip() if year else None,
        publisher=publisher.strip() if publisher else None,
    )

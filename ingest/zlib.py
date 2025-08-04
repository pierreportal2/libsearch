from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List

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

ZLIB_BOOK_TABLE = "zlib_book"
ZLIB_ISBN_TABLE = "zlib_isbn"


@dataclass
class ZlibBook:
    book_id: str
    title: str
    author: str | None
    publisher: str | None
    language: str | None
    extension: str | None
    filesize: int | None
    md5: str | None
    identifier: str | None
    isbn_values: List[str] = field(default_factory=list)
    year: str | None = None


def iter_zlib_books(book_sql: Path, isbn_sql: Path | None = None) -> Iterator[BookRow]:
    books = _load_books(book_sql)
    if isbn_sql and isbn_sql.exists():
        _apply_isbn(isbn_sql, books)
    for book in books.values():
        language = normalize_language(book.language)
        extension = normalize_extension(book.extension)
        filesize = book.filesize
        if not passes_filters(language, extension, filesize):
            continue
        isbn10, isbn13 = extract_isbns(book.identifier, *book.isbn_values)
        yield BookRow(
            source="zlib",
            source_id=book.book_id,
            title=book.title,
            author=book.author,
            language=language,
            extension=str(extension),
            filesize_bytes=int(filesize or 0),
            md5=book.md5,
            identifier=book.identifier,
            isbn10=isbn10,
            isbn13=isbn13,
            year=book.year,
            publisher=book.publisher,
        )


def _load_books(path: Path) -> Dict[str, ZlibBook]:
    books: Dict[str, ZlibBook] = {}
    for row in iter_rows_from_dump(str(path), ZLIB_BOOK_TABLE):
        values = list(row)
        if len(values) < 22:
            continue
        book_id = str(values[0])
        extension = values[3]
        filesize = normalize_filesize(values[4] or values[5])
        md5 = (values[6] or values[7] or None)
        if md5:
            md5 = md5.lower()
        title = (values[8] or "").strip()
        author = (values[9] or None)
        publisher = (values[10] or None)
        language = (values[11] or None)
        year = (values[15] or None)
        identifier = md5
        books[book_id] = ZlibBook(
            book_id=book_id,
            title=title,
            author=author,
            publisher=publisher,
            language=language,
            extension=extension,
            filesize=filesize,
            md5=md5,
            identifier=identifier,
            year=year,
        )
    logger.info("Loaded %d Z-Library books", len(books))
    return books


def _apply_isbn(path: Path, books: Dict[str, ZlibBook]) -> None:
    for row in iter_rows_from_dump(str(path), ZLIB_ISBN_TABLE):
        if len(row) < 2:
            continue
        book_id = str(row[0])
        isbn = row[1]
        if not isbn:
            continue
        if book_id in books:
            books[book_id].isbn_values.append(isbn)

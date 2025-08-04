from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, Set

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

LIBGENLI_EDITIONS = "libgenli_editions"
LIBGENLI_FILES = "libgenli_files"
LIBGENLI_EDITIONS_TO_FILES = "libgenli_editions_to_files"
LIBGENLI_EDITIONS_ADD_DESCR = "libgenli_editions_add_descr"

LANGUAGE_KEY = "101"
ISBN_KEY = "505"


@dataclass
class Edition:
    title: str
    author: str | None
    publisher: str | None
    year: str | None
    language: str | None = None
    isbn: Set[str] = field(default_factory=set)


@dataclass
class FileEntry:
    md5: str | None
    filesize: int | None
    extension: str | None


class LibgenLIIngestor:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.editions_path = root_dir / "libgenli_editions.sql"
        self.editions_add_descr_path = root_dir / "libgenli_editions_add_descr.sql"
        self.files_path = root_dir / "libgenli_files.sql"
        self.links_path = root_dir / "libgenli_editions_to_files.sql"

    def iter_books(self) -> Iterator[BookRow]:
        editions = self._load_editions()
        self._apply_additional_descriptors(editions)
        files = self._load_files()
        yield from self._combine(editions, files)

    def _load_editions(self) -> Dict[str, Edition]:
        path = self.editions_path
        if not path.exists():
            logger.warning("libgenli editions file %s not found", path)
            return {}
        editions: Dict[str, Edition] = {}
        for row in iter_rows_from_dump(str(path), LIBGENLI_EDITIONS):
            values = list(row)
            if len(values) < 37:
                continue
            e_id = str(values[0])
            editions[e_id] = Edition(
                title=(values[4] or "").strip(),
                author=(values[6].strip() if values[6] else None),
                publisher=(values[7].strip() if values[7] else None),
                year=(values[10].strip() if values[10] else None),
            )
        logger.info("Loaded %d libgenli editions", len(editions))
        return editions

    def _apply_additional_descriptors(self, editions: Dict[str, Edition]) -> None:
        path = self.editions_add_descr_path
        if not path.exists() or not editions:
            return
        for row in iter_rows_from_dump(str(path), LIBGENLI_EDITIONS_ADD_DESCR):
            if len(row) < 4:
                continue
            e_id = str(row[1])
            if e_id not in editions:
                continue
            key = str(row[2]) if row[2] is not None else ""
            value = row[3]
            if not value:
                continue
            if key == LANGUAGE_KEY and not editions[e_id].language:
                editions[e_id].language = value.strip()
            elif key == ISBN_KEY:
                editions[e_id].isbn.add(value.strip())

    def _load_files(self) -> Dict[str, FileEntry]:
        path = self.files_path
        files: Dict[str, FileEntry] = {}
        if not path.exists():
            logger.warning("libgenli files file %s not found", path)
            return files
        for row in iter_rows_from_dump(str(path), LIBGENLI_FILES):
            if len(row) < 21:
                continue
            f_id = str(row[0])
            md5 = (row[1] or "").lower() or None
            filesize = normalize_filesize(row[18])
            extension = normalize_extension(row[19])
            if not extension:
                continue
            files[f_id] = FileEntry(md5=md5, filesize=filesize, extension=extension)
        logger.info("Loaded %d libgenli files", len(files))
        return files

    def _combine(
        self,
        editions: Dict[str, Edition],
        files: Dict[str, FileEntry],
    ) -> Iterator[BookRow]:
        path = self.links_path
        if not path.exists():
            logger.warning("libgenli editions_to_files file %s not found", path)
            return
        emitted = 0
        for row in iter_rows_from_dump(str(path), LIBGENLI_EDITIONS_TO_FILES):
            if len(row) < 3:
                continue
            f_id = str(row[1])
            e_id = str(row[2])
            edition = editions.get(e_id)
            file = files.get(f_id)
            if not edition or not file:
                continue
            language = normalize_language(edition.language)
            extension = file.extension
            filesize = file.filesize
            isbn_candidates = list(edition.isbn)
            isbn10, isbn13 = extract_isbns(*isbn_candidates)

            if not passes_filters(language, extension, filesize):
                continue

            emitted += 1
            identifier = isbn_candidates[0] if isbn_candidates else None
            yield BookRow(
                source="libgenli",
                source_id=f"{e_id}:{f_id}",
                title=edition.title,
                author=edition.author,
                language=language,
                extension=str(extension),
                filesize_bytes=int(filesize or 0),
                md5=file.md5,
                identifier=identifier,
                isbn10=isbn10,
                isbn13=isbn13,
                year=edition.year,
                publisher=edition.publisher,
            )
        logger.info("Emitted %d libgenli records", emitted)
        return


def iter_libgenli_books(root_dir: Path) -> Iterator[BookRow]:
    return LibgenLIIngestor(root_dir).iter_books()

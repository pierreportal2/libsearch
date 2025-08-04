from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Iterable, Optional

logger = logging.getLogger(__name__)

LANGUAGE_ALIASES = {
    "en": "english",
    "eng": "english",
    "english": "english",
    "en-us": "english",
    "en-gb": "english",
    "fr": "french",
    "fra": "french",
    "fre": "french",
    "fr-fr": "french",
    "fr-ca": "french",
    "french": "french",
}

EXTENSION_WHITELIST = {"pdf", "epub"}
MAX_FILESIZE_BYTES = 10 * 1024 * 1024

ISBN10_RE = re.compile(r"(?<![0-9A-Za-z])([0-9]{9}[0-9Xx])(?![0-9A-Za-z])")
ISBN13_RE = re.compile(r"(?<![0-9A-Za-z])(97[89][0-9]{10})(?![0-9A-Za-z])")


@dataclass
class BookRow:
    source: str
    source_id: str
    title: str
    author: str | None
    language: str | None
    extension: str
    filesize_bytes: int
    md5: str | None
    identifier: str | None
    isbn10: str | None
    isbn13: str | None
    year: str | None
    publisher: str | None


def normalize_language(value: str | None) -> Optional[str]:
    if not value:
        return None
    key = value.strip().lower()
    key = key.replace("_", "-")
    key = key.split(";")[0]
    key = key.split(",")[0]
    return LANGUAGE_ALIASES.get(key)


def normalize_extension(value: str | None) -> Optional[str]:
    if not value:
        return None
    ext = value.strip().lower().lstrip('.')
    if ext in EXTENSION_WHITELIST:
        return ext
    return None


def normalize_filesize(value: str | int | None) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    value = value.strip()
    if not value:
        return None
    try:
        return int(float(value))
    except ValueError:
        logger.debug("Unable to parse filesize value %s", value)
        return None


def extract_isbns(*values: str | None) -> tuple[str | None, str | None]:
    isbn10 = None
    isbn13 = None
    for val in values:
        if not val:
            continue
        matches13 = ISBN13_RE.findall(val)
        if matches13 and not isbn13:
            isbn13 = matches13[0]
        matches10 = ISBN10_RE.findall(val)
        if matches10 and not isbn10:
            isbn10 = matches10[0]
        if isbn10 and isbn13:
            break
    return isbn10, isbn13


def passes_filters(language: str | None, extension: str | None, filesize: int | None) -> bool:
    if not extension or extension not in EXTENSION_WHITELIST:
        return False
    if filesize is None or filesize >= MAX_FILESIZE_BYTES:
        return False
    if language not in {"english", "french"}:
        return False
    return True

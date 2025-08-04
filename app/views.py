from __future__ import annotations

import logging
from typing import Any, Dict, List

import requests
from flask import Blueprint, jsonify, render_template, request

from config import settings

logger = logging.getLogger(__name__)

bp = Blueprint("main", __name__)
ES_BASE = f"http://{settings.es_host}:{settings.es_port}".rstrip("/")
SESSION = requests.Session()


@bp.route("/")
def index():
    return render_template("index.html", results=None, query="", isbn="")


@bp.route("/search")
def search():
    query = request.args.get("q", "").strip()
    isbn = request.args.get("isbn", "").strip()
    results = []
    if query or isbn:
        try:
            results = run_search(query=query, isbn=isbn)
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Search failed")
            return jsonify({"error": str(exc)}), 500

    wants_json = request.args.get("format") == "json" or request.accept_mimetypes.best == "application/json"
    payload = {"query": query, "isbn": isbn, "results": results}
    if wants_json:
        return jsonify(payload)
    return render_template("index.html", **payload)


def run_search(query: str, isbn: str, size: int = 20) -> List[Dict[str, Any]]:
    must_clauses: List[Dict[str, Any]] = []
    if query:
        must_clauses.append(
            {
                "multi_match": {
                    "query": query,
                    "fields": ["title^2", "author", "title_author"],
                    "type": "best_fields",
                }
            }
        )
    if isbn:
        isbn = isbn.replace("-", "")
        must_clauses.append(
            {
                "bool": {
                    "should": [
                        {"term": {"isbn10": isbn}},
                        {"term": {"isbn13": isbn}},
                    ],
                    "minimum_should_match": 1,
                }
            }
        )
    body = {
        "size": size,
        "query": {"bool": {"must": must_clauses}} if must_clauses else {"match_all": {}},
        "sort": [{"_score": {"order": "desc"}}, {"filesize_bytes": {"order": "asc"}}],
    }
    response = SESSION.post(
        f"{ES_BASE}/{settings.es_index}/_search",
        json=body,
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()
    hits = payload.get("hits", {}).get("hits", [])
    results: List[Dict[str, Any]] = []
    for hit in hits:
        source = hit.get("_source", {})
        result = {
            "title": source.get("title"),
            "author": source.get("author"),
            "extension": source.get("extension"),
            "filesize_mb": round(float(source.get("filesize_mb", 0)), 3),
            "md5": source.get("md5"),
            "identifier": source.get("identifier"),
            "isbn10": source.get("isbn10"),
            "isbn13": source.get("isbn13"),
            "source": source.get("source"),
        }
        results.append(result)
    return results


@bp.app_template_filter("format_size")
def format_size(value: float) -> str:
    return f"{value:.2f} MB"

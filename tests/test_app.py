from __future__ import annotations

from unittest.mock import patch

import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client


def test_search_json(client):
    mock_results = [
        {
            "title": "Example Book",
            "author": "Jane Doe",
            "extension": "pdf",
            "filesize_mb": 1.23,
            "md5": "abc",
            "identifier": "abc",
            "isbn10": "1234567890",
            "isbn13": "9781234567897",
            "source": "zlib",
        }
    ]
    with patch("app.views.run_search", return_value=mock_results):
        response = client.get("/search?q=example", headers={"Accept": "application/json"})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["results"] == mock_results
    assert payload["query"] == "example"


def test_search_html(client):
    with patch("app.views.run_search", return_value=[]):
        response = client.get("/search?q=missing")
    assert response.status_code == 200
    assert b"No results" in response.data

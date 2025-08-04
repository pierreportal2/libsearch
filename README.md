# libsearch

book search engine. ingests libgen/zlibrary dumps, indexes in elasticsearch, simple flask ui.

## requirements

- docker + docker-compose
- dump files from libgen/zlib (put in `data/raw/`)

## quickstart

```bash
cp .env.example .env
# edit .env

docker-compose up -d

# after placing dumps in data/raw/
docker-compose exec app python -m ingest.run
```

## api

```
GET /api/search?q=python&limit=20
GET /api/book/<md5>
GET /api/health
```

## filtering

only keeps:
- english/french books
- epub/pdf
- under 10mb
- deduped by md5

## architecture

- flask app on :5000
- mariadb for metadata
- elasticsearch for search

## notes

ingestion is slow for large dumps. the filtering helps keep the index manageable.

ui is basic, mostly use the api directly.

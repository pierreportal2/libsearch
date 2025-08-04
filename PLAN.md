# Minimal Anna's Archive (Books-Only) Plan

## Goals
- Reproduce the book-focused portion of Anna's Archive using only LibGen (libgenli + libgenrs) and Z-Library dumps.
- Persist a filtered subset (English/French EPUB/PDF under 10MB) into MariaDB and Elasticsearch.
- Expose a tiny web interface + JSON API for keyword/ISBN search over the indexed metadata.
- Keep solution reproducible via Docker Compose with clear local run instructions.

## References & Constraints
- Source formats follow the upstream `data-imports` scripts in `annas-archive` (SQL dumps for LibGen, SQL dump for Pilimi/Z-Library).
- Only metadata required by the task is handled (no AAC, Sci-Hub, WorldCat, etc.).
- Filters (language = English or French, format = EPUB/PDF, filesize < 10MB) are applied *before* inserting into MariaDB to avoid bloating the DB/ES indices.
- Implementation must remain lightweight, so we avoid full upstream tooling and limit services to MariaDB, Elasticsearch, and a Python app container.

## Phase 1 – Environment & Schema
1. **Project skeleton**: create `minimal-annas/` with subfolders `ingest/`, `app/`, `docker/`, `data/raw/`, `sql/`, `scripts/`.
2. **Configuration**: define `.env.example` for DB/ES credentials reused by scripts and web app.
3. **MariaDB schema**:
   - Author a `sql/schema.sql` creating database `books_archive` and table `books` with columns: `id`, `source`, `source_id`, `title`, `author`, `language`, `extension`, `filesize_bytes`, `filesize_mb`, `md5`, `identifier`, `isbn10`, `isbn13`, `year`, `publisher`, timestamps.
   - Add unique constraints on (`source`,`source_id`) and (`md5`,`source`). Index columns for text search fallback and for ISBN.
4. **Elasticsearch index template**:
   - Write JSON mapping for index `books` with analyzers for title/author, keyword fields for md5/isbn, numeric field for filesize.
   - Provide script to create index with mapping before bulk load.

## Phase 2 – Data Ingestion Pipeline
5. **LibGen parsers**:
   - Add Python module `ingest/libgen_parser.py` leveraging upstream column order (`libgenrs` `updated`, `fiction`) to parse `INSERT` statements produced by the dumps.
   - Use streaming parsing: detect `INSERT INTO` lines, split tuples carefully (respect escaping) inspired by upstream sanitization (`helpers/sanitize_unicode.py`).
   - Extract relevant columns (title, author, language, extension, filesize, md5, identifier, year, publisher).
   - Normalize language to lowercase, filter for English/French (accept `'eng'`, `'english'`, `'en'`, `'fre'`, `'fra'`, `'fr'`, `'french'`).
   - Normalize extension to lowercase, keep only `pdf`, `epub`.
   - Filter filesize `< 10 * 1024 * 1024` bytes.
   - Parse `identifier` field to pull ISBN (regex for 10/13 digits, strip punctuation).
   - Upsert filtered rows into MariaDB via batch INSERT IGNORE.
6. **LibGen entrypoint script**:
   - `scripts/import_libgen.py` orchestrates decompression (expect `libgen.sql.gz`, `fiction.sql.gz`), streams each file through parser, commits in batches.
   - Accept CLI arguments for dump paths, default to `data/raw/libgen/`.
7. **Z-Library parser**:
   - Study upstream `pilimi_zlib_final.sql` to identify table columns; implement `ingest/zlib_parser.py` to read `INSERT` statements (similar approach).
   - Extract metadata columns (title, author, language, extension, size, md5, identifiers). Apply same normalization & filters (English/French language check, EPUB/PDF, < 10MB).
   - Insert into MariaDB with source `zlib`.
8. **Unified import command**:
   - Implement `scripts/import_all.py` to run schema setup (apply `schema.sql`), then call LibGen + Z-Library importers sequentially.
   - Log counts per-source, rejected rows, runtime.
   - Provide dry-run flag to sample first N rows for testing without data.

## Phase 3 – Elasticsearch Indexing
9. **MariaDB → Elasticsearch sync**:
   - Create `scripts/index_elasticsearch.py`: reads from MariaDB in chunks (e.g., 5k rows) using `SELECT` with filters, transforms into ES documents, and uses `_bulk` API.
   - Before bulk insert, ensure ES index exists (create via mapping script if absent or recreate when `--recreate` flag passed).
   - Store fields: `title`, `author`, combined `title_author` for multi_match, `isbn`, `md5`, `source`, `filesize_mb`, `extension`.
10. **Reindex convenience script**:
    - Provide simple shell entrypoint (Makefile or Python CLI) to re-run ingestion + indexing end-to-end for fresh dumps.

## Phase 4 – Web Application
11. **Flask app** (`app/main.py`):
    - Initialize from env config, connect to Elasticsearch using `requests` (avoid heavyweight clients).
    - Single HTML page (`templates/index.html`) with search box (title/author free text) and optional ISBN field.
    - Endpoint `/search` returns JSON when `Accept: application/json`; otherwise render HTML table with columns Title, Author, Extension, Filesize (MB), MD5/Identifier.
    - Query ES via `multi_match` on title/author fields; detect numeric/ISBN query to use `term` query on `isbn.keyword` if provided.
12. **API tests**: add lightweight unit test using pytest to verify search endpoint handles empty query and formatting (can run with sample sqlite/mocked ES data using responses library or simple stub).

## Phase 5 – Docker & Tooling
13. **Dockerfile**:
    - Base image `python:3.11-slim`; install system deps (`default-mysql-client`, `curl`) and Python requirements (Flask, mysqlclient/sqlalchemy, elasticsearch requests helper).
    - Copy project, set entrypoint script capable of running either ingestion commands or launching the web app (controlled via `APP_MODE` env).
14. **docker-compose.yml**:
    - Services: `mariadb`, `elasticsearch`, `app`.
    - Volume mounts: `./data/raw` for dumps, persistent MariaDB data, ES data.
    - Provide healthchecks and expose Flask app on `localhost:8000`.
    - Document manual one-off command: `docker compose run --rm app python scripts/import_all.py` followed by `docker compose run --rm app python scripts/index_elasticsearch.py`.
15. **Bootstrap script**:
    - Optional `make setup`/`./scripts/bootstrap.sh` to create schema, run imports, and index (wrapping the Python commands) for ease of use.

## Phase 6 – Documentation & Instructions
16. **RUN.md / README**:
    - Explain prerequisites, expected dump filenames/locations, and step-by-step commands to ingest and run web app locally.
    - Include troubleshooting tips (e.g., verifying MariaDB credentials, checking ES index size, cleaning volumes).
17. **Validation guidance**:
    - Provide SQL snippets for spot-checking filters (count by extension, max filesize) and ES queries for verifying sample records.

## Phase 7 – Stretch / Nice-to-haves (time permitting)
- Add simple progress logging (tqdm) for import scripts.
- Include optional sample dataset for quick smoke tests (build from truncated inserts).
- Provide GitHub Actions workflow skeleton for lint/test (if time allows).

This plan will be implemented before any code is written. Once approved, we'll follow the steps in order, adjusting if real-world constraints require tweaks.

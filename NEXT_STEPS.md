# Resume Checklist

- Repository root: `minimal-annas` (currently at `/mnt/c/Users/pierr/minimal-annas`).
- Python venv: `.venv/` with requirements installed; tests pass (`./.venv/bin/pytest`).
- Sample metadata staged from Anna's Archive test dumps:
  - `data/raw/libgen/libgen.sql`
  - `data/raw/libgen/fiction.sql`
  - `data/raw/libgenli/libgenli_*.sql`
  - `data/raw/zlib/zlib_book.sql`
  - `data/raw/zlib/zlib_isbn.sql`
- Pending next actions once Docker (Compose v2) is available:
  1. `docker compose up -d mariadb elasticsearch`
  2. `./scripts/bootstrap.sh` (applies schema, imports sample dumps, rebuilds ES index)
  3. `docker compose up app` and visit `http://localhost:8000`.
- Ensure Docker is installed before running the above commands; current environment reports `docker: command not found`.

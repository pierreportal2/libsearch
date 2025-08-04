#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required" >&2
  exit 1
fi

COMPOSE=${COMPOSE:-docker compose}

$COMPOSE up -d mariadb elasticsearch

# Give services a moment to start
sleep 5

$COMPOSE run --rm app python scripts/import_all.py
$COMPOSE run --rm app python scripts/index_elasticsearch.py --recreate

echo "Bootstrap complete. Start the web app with: $COMPOSE up app"

#!/usr/bin/env bash
# Start PostgreSQL with Docker Compose and wait until it is healthy.
# Usage, from any folder:  bash backend/scripts/start_db.sh
set -euo pipefail

# Go to the repository root, where docker-compose.yml lives.
cd "$(dirname "$0")/../.."

docker compose up -d db

echo "Waiting for PostgreSQL to be ready..."
for _ in $(seq 1 30); do
  health=$(docker inspect -f '{{.State.Health.Status}}' pqrs-db)
  echo "  status: $health"
  if [ "$health" = "healthy" ]; then
    docker compose ps db
    exit 0
  fi
  sleep 2
done

echo "PostgreSQL did not become healthy. Check the logs: docker compose logs db" >&2
exit 1

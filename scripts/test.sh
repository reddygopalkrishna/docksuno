#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export GOOGLE_CLOUD_PROJECT=demo-docksuno
export FIRESTORE_EMULATOR_HOST=127.0.0.1:8085
docker compose up -d --wait firestore
uv run --project backend pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build

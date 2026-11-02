#!/usr/bin/env bash
# Build the coordinate-backend Lambda deployment ZIP.
#
# Requirements: uv  https://docs.astral.sh/uv/
#               Docker Desktop (running)
#
# Usage (from any directory):
#   bash server/build_lambda.sh
#
# Output: server/dist/coordinate-backend.zip
#
# The package is built inside a linux/amd64 container so the compiled
# dependencies (psycopg-binary etc.) match the Lambda runtime exactly.
# On Apple Silicon the first run fetches the linux/amd64 image via QEMU;
# subsequent runs use the cached image.
set -euo pipefail
cd "$(dirname "$0")"

DIST="dist"
ZIP="$DIST/coordinate-backend.zip"
REQ="requirements-lambda.txt"

cleanup() { rm -f "$REQ"; }
trap cleanup EXIT

mkdir -p "$DIST"
rm -f "$ZIP"

echo "→ Exporting runtime requirements from uv.lock..."
uv export --no-dev --no-hashes --output-file "$REQ"

echo "→ Building linux/amd64 Lambda package via Docker..."
docker run --rm \
  --platform linux/amd64 \
  -v "$(pwd):/src:ro" \
  -v "$(pwd)/$DIST:/dist" \
  python:3.13-slim \
  bash -c '
    apt-get update -qq && apt-get install -y -qq zip
    pip install --no-cache-dir -q -t /tmp/pkg -r /src/requirements-lambda.txt
    cp /src/lambda_function.py /src/app.py /src/extensions.py /src/migrate_handler.py /src/auth_utils.py /src/permissions.py /tmp/pkg/
    cp -r /src/models /src/migrations /src/routes /src/utils /tmp/pkg/
    find /tmp/pkg -type d -name __pycache__ -exec rm -rf {} + || true
    cd /tmp/pkg && zip -r /dist/coordinate-backend.zip .
  '

echo "→ Done: $ZIP"
ls -lh "$ZIP"

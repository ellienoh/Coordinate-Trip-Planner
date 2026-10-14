#!/bin/sh
set -e

.venv/bin/flask db upgrade

exec .venv/bin/gunicorn --bind 0.0.0.0:5001 "app:create_app()"

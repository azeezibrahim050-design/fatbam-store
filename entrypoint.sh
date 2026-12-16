#!/bin/sh

set -e

echo "Starting Fatbam Store..."

python manage.py migrate --noinput

echo "Starting Gunicorn..."

exec "$@"
#!/bin/sh
set -e

DB_HOST="${DB_HOST:-postgres}"
DB_PORT="${DB_PORT:-5432}"

echo "Waiting for PostgreSQL at ${DB_HOST}:${DB_PORT}..."
until nc -z "$DB_HOST" "$DB_PORT"; do
  sleep 1
done
echo "PostgreSQL is ready."

mkdir -p /app/staticfiles /app/media
chown -R django:django /app/staticfiles /app/media

python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput

python manage.py runserver 0.0.0.0:8000

#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    python manage.py makemigrations --noinput accounts organizations customers leads sales activities tasks integrations
    python manage.py migrate --noinput
fi

if [ "${COLLECT_STATIC:-false}" = "true" ]; then
    python manage.py collectstatic --noinput --clear
fi

exec "$@"

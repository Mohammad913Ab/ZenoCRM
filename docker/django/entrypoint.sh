#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    python manage.py makemigrations --noinput accounts organizations customers leads sales activities tasks integrations
    python manage.py migrate --noinput
fi

if [ "${COLLECT_STATIC:-false}" = "true" ]; then
    python manage.py collectstatic --noinput --clear
fi

if [ "$#" -gt 0 ]; then
    exec "$@"
fi

case "${APP_ROLE:-web}" in
    worker)
        exec celery -A config worker -l "${CELERY_LOG_LEVEL:-info}" --concurrency="${CELERY_CONCURRENCY:-2}"
        ;;
    beat)
        exec celery -A config beat -l "${CELERY_LOG_LEVEL:-info}"
        ;;
    *)
        exec gunicorn config.wsgi:application \
            --bind "0.0.0.0:${PORT:-8000}" \
            --workers "${GUNICORN_WORKERS:-3}" \
            --timeout "${GUNICORN_TIMEOUT:-60}"
        ;;
esac

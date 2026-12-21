FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev gcc gettext \
    && rm -rf /var/lib/apt/lists/*

ARG INSTALL_DEV=false
COPY web/requirements/ /app/requirements/
RUN pip install --upgrade pip \
    && pip install -r /app/requirements/production.txt \
    && if [ "$INSTALL_DEV" = "true" ]; then pip install -r /app/requirements/development.txt; fi

RUN addgroup --system app && adduser --system --ingroup app app

COPY docker/django/entrypoint.sh /entrypoint.sh
RUN sed -i 's/\r$//' /entrypoint.sh && chmod 755 /entrypoint.sh

COPY --chown=app:app web/ /app/
RUN mkdir -p /app/staticfiles /app/media \
    && find /app/locale -name '*.po' -exec sh -c 'msgfmt -o "${1%.po}.mo" "$1"' _ {} \; \
    && chown -R app:app /app

USER app

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60"]

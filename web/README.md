# ZenoCRM Web Application (`web/`)

This directory contains the Django modular monolith powering ZenoCRM.

## Architecture Conventions

- **Configuration**: Split settings live under `config/settings/` (`base.py`, `development.py`, `production.py`).
- **Apps**: Domain modules live under `apps/`.
  - `core`: Abstract base models, tenant-scoped managers/querysets, validators, permissions, exceptions, middleware (`RequestIDMiddleware`, `ClientIPMiddleware`, `RequestLoggingMiddleware`, `ActiveOrganizationMiddleware`), and logging filters.
  - `organizations`: `Organization` and `OrganizationMembership` with `Owner`, `Admin`, `Manager`, and `Member` roles.
  - `accounts`: Custom `User` model, session authentication, registration, and active organization switching.
  - `customers`: Separate `Person`, `Company`, and `PersonCompanyRelation` models.
  - `leads`: Lead management, atomic `convert_lead_to_customer` service, and public rate-limited lead capture API (`/api/v1/leads/capture/`).
  - `sales`: Deal pipeline (`Qualification`, `Proposal`, `Negotiation`, `Won`, `Lost`) with Kanban board and AJAX stage updates.
  - `activities`: Calls, meetings, emails, notes, and interaction timeline.
  - `tasks`: Task tracking with priorities, due dates, overdue filtering, and Celery Beat reminders.
  - `integrations`: Pluggable provider interfaces (`SMSProvider`, `TelephonyProvider`, `EmailProvider`) with mock/console implementations for v1 and `WebhookEvent` log.
  - `dashboard`: Tenant-scoped KPI overview and `/health/` endpoint.
- **Query/Write Separation**:
  - `selectors.py`: Read queries, filters, searches, and aggregations scoped by `organization`.
  - `services.py`: Write operations and multi-step business logic wrapped in `transaction.atomic()` where needed.
  - `views.py`: Thin controllers validating input, delegating to selectors/services, and returning templates or JSON.

## Multi-Tenancy Rules

1. Every business model inherits from `TenantScopedModel` and carries a mandatory `organization` foreign key.
2. Active organization is resolved server-side from validated `OrganizationMembership` records. Client-supplied organization IDs are never trusted directly.
3. Uniqueness constraints are scoped per organization (for example, unique company name or person email within an organization).
4. Celery tasks accept `organization_id` explicitly and re-validate scope at execution time.

## Local Development (Without Docker)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements/development.txt

export DJANGO_SETTINGS_MODULE=config.settings.development
export DJANGO_SECRET_KEY=dev-secret-key

python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Frontend Assets (Tailwind CSS & jQuery)

- Source stylesheet: `static/src/input.css`
- Compiled stylesheet: `static/css/app.css`
- Modular scripts: `static/js/theme.js`, `static/js/app.js`, `static/js/kanban.js`

Rebuild CSS with the Tailwind standalone CLI:

```bash
tailwindcss -i static/src/input.css -o static/css/app.css --minify
```

## API & Documentation

- OpenAPI schema: `/api/schema/`
- Swagger UI: `/api/docs/`
- Public Lead Capture endpoint: `POST /api/v1/leads/capture/` (rate-limited via `LEAD_API_RATE_LIMIT`)

## Testing

```bash
pytest
```

With coverage:

```bash
pytest --cov=apps --cov-report=term-missing
```

Tests cover tenant data isolation, membership roles, `Person`/`Company` linking, atomic lead conversion, race-condition safety, deal transitions, task completion, Celery reminders, and API validation.

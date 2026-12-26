# ZenoCRM Web Application (`web/`)

This directory contains the Django modular monolith powering ZenoCRM.

## Architecture Conventions

- **Configuration**: Split settings live under `config/settings/` (`base.py`, `development.py`, `production.py`).
- **Apps**: Domain modules live under `apps/`.
  - `core`: Abstract base models (`TimeStampedModel`, `TenantScopedModel`), tenant-scoped managers/querysets, validators, permissions, exceptions, middleware (`RequestIDMiddleware`, `ClientIPMiddleware`, `RequestLoggingMiddleware`, `ActiveOrganizationMiddleware`), logging filters, and the `seed_demo` management command.
  - `organizations`: `Organization` and `OrganizationMembership` (`Owner`, `Admin`, `Manager`, `Member`), active workspace switching, and member management views restricted to authorized roles.
  - `accounts`: Custom `User` model (email authentication), session login/registration, theme preference, and safe `next` redirect validation.
  - `customers`: Separate `Person`, `Company`, and `PersonCompanyRelation` models with detail pages displaying linked deals, tasks, and activities.
  - `leads`: Lead lifecycle, detail view with linked activities, atomic `convert_lead_to_customer` service, and public rate-limited lead capture API (`/api/v1/leads/capture/`).
  - `sales`: Deal pipeline (`Qualification`, `Proposal`, `Negotiation`, `Won`, `Lost`) with Kanban board, AJAX stage updates, and deal detail views showing linked activities and tasks.
  - `activities`: Calls, meetings, emails, notes, and interactions with optional foreign keys to `Person`, `Company`, `Lead`, `Deal`, and `Task`, dedicated detail pages, and multi-entity filtering.
  - `tasks`: Task tracking with `Open`, `In Progress`, `Completed`, and overdue states, individual (`assigned_to`) and role-group (`assigned_role`) assignment, inline status updates, detail pages, rich filtering/sorting, and Celery Beat reminders.
  - `integrations`: Pluggable provider interfaces (`SMSProvider`, `TelephonyProvider`, `EmailProvider`) with mock/console implementations and `WebhookEvent` log.
  - `dashboard`: Tenant-scoped KPI overview, localized Chart.js analytics payloads, and the `/health/` database connectivity endpoint.
- **Query/Write Separation**:
  - `selectors.py`: Read queries, filters, searches, and aggregations scoped by `organization`.
  - `services.py`: Write operations and multi-step business logic wrapped in `transaction.atomic()` where needed.
  - `views.py`: Thin controllers validating input, delegating to selectors/services, and returning templates or JSON.

## Multi-Tenancy Rules

1. Every business model inherits from `TenantScopedModel` (UUID primary key) and carries a mandatory `organization` foreign key.
2. Active organization is resolved server-side from validated `OrganizationMembership` records. Client-supplied organization IDs are never trusted directly.
3. Uniqueness constraints are scoped per organization (for example, unique company name or person email within an organization).
4. Celery tasks accept `organization_id` explicitly and re-validate scope at execution time.

## Internationalization (EN / FA)

- Languages configured in `config/settings/base.py`: English (`en`, LTR) and Persian (`fa`, RTL).
- All model `TextChoices` labels, roles, deal stages, lead statuses/sources, activity types, task priorities/statuses, and service errors use `gettext_lazy` / `gettext`.
- Translation catalog: `locale/fa/LC_MESSAGES/django.po` (compiled `.mo` files are gitignored and generated during Docker build or via `compilemessages`).

Validate and compile translations locally:

```bash
msgfmt --check -o /dev/null locale/fa/LC_MESSAGES/django.po
python manage.py compilemessages
```

## Local Development (Without Docker)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements/development.txt

export DJANGO_SETTINGS_MODULE=config.settings.development
export DJANGO_SECRET_KEY=dev-secret-key

python manage.py makemigrations accounts organizations customers leads sales activities tasks integrations
python manage.py migrate
python manage.py compilemessages
python manage.py createsuperuser
python manage.py runserver
```

### Seeding Demo Data

Populate two sample workspaces (`zeno-demo`, `pars-trading`), five users covering all roles, and linked CRM records:

```bash
python manage.py seed_demo
```

Options:
- `--password <PASSWORD>` — customize the password assigned to seeded demo accounts (default: `ZenoDemo@123`).
- `--reset` — remove existing demo organizations before re-seeding.

`seed_demo` is idempotent and safe to run repeatedly. When `DEBUG=False`, it prints a warning reminding you to remove or rotate demo accounts before production use.

## Static & Frontend Assets

- Stylesheet: `static/css/app.css` (CSS variables for light/dark themes, unified spacing/radius scale, sticky desktop sidebar, mobile bottom navigation bar).
- Offline fonts: `static/fonts/` (`DM Sans` and `Vazirmatn` `.woff2`; commented `@font-face` blocks in `app.css` support optional local `dana-3` / `dana-p` fonts).
- Scripts:
  - `static/js/theme.js` — light/dark theme initialization and toggle.
  - `static/js/app.js` — UI interactions and mobile navigation sheet.
  - `static/js/kanban.js` — AJAX deal stage updates with localized fallback messaging.
  - `static/js/vendor/chart.umd.min.js` — offline Chart.js bundle (no CDN required).
  - `static/js/dashboard-charts.js` — theme-aware, RTL-aware interactive dashboard charts with click-to-filter navigation.

Production uses WhiteNoise (`CompressedManifestStaticFilesStorage`) to serve collected static files.

## Production Environment Flags

Key environment variables read by `config/settings/production.py`:

- `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`
- `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- `SECURE_SSL_REDIRECT` (default: `True`)
- `SESSION_COOKIE_SECURE` (default: `True`)
- `CSRF_COOKIE_SECURE` (default: `True`)
- `SECURE_HSTS_SECONDS` (default: `31536000`)

## API & Documentation

- OpenAPI schema: `/api/schema/`
- Swagger UI: `/api/docs/`
- Public Lead Capture endpoint: `POST /api/v1/leads/capture/` (rate-limited via `LEAD_API_RATE_LIMIT`)
- Health check: `GET /health/`

## Testing

```bash
pytest
```

With coverage:

```bash
pytest --cov=apps --cov-report=term-missing
```

Tests cover tenant data isolation, membership roles, member management, organization creation guards, `Person`/`Company` linking, atomic lead conversion, race-condition safety, deal transitions, task statuses (`In Progress`), role-group filtering, activity-to-task/person linking, tenant-scoped detail views, Celery reminders, and API validation.

# ZenoCRM

A multi-tenant Customer Relationship Management (CRM) web platform built with Django, PostgreSQL, Redis, Celery, Tailwind CSS, and Docker.

ZenoCRM is designed as a modular monolith focusing on real business workflows, strict organization-level data isolation, clean service/selector boundaries, server-side rendered views, and production-ready container deployment.

## Key Capabilities

- **Multi-tenant Organizations**: Independent workspaces using logical isolation (`organization_id`) enforced across middleware, managers, selectors, services, views, APIs, and Celery tasks.
- **Users, Memberships & Roles**: Global custom `User` model decoupled from `OrganizationMembership` with `Owner`, `Admin`, `Manager`, and `Member` roles evaluated per organization.
- **Separate Customer Models**: Independent `Person` and `Company` models connected via `PersonCompanyRelation` (with role/title and primary contact tracking) instead of a merged entity.
- **Lead Lifecycle & Atomic Conversion**: Dedicated lead states (`New`, `Contacted`, `Qualified`, `Disqualified`, `Converted`) with transactional conversion (`transaction.atomic()` + `select_for_update()`) to link or create `Person` and/or `Company` records safely.
- **Sales Pipeline (Deals)**: Separate deal stages (`Qualification`, `Proposal`, `Negotiation`, `Won`, `Lost`) with Kanban board updates, closing timestamps, closer attribution, and required lost reasons.
- **Activities Timeline**: Calls, meetings, emails, notes, and interactions linked to persons, companies, leads, and deals.
- **Tasks & Reminders**: Prioritized tasks with due dates, assignees, overdue detection, and scheduled Celery Beat reminders.
- **Targeted REST API**: Rate-limited lead capture endpoint documented with OpenAPI / Swagger (`drf-spectacular`).
- **Light & Dark Themes**: CSS variable-driven interface using `#f9a400`, `#333333`, `#e2e2e2`, `#ffffff`, and `#000000`.
- **Observability**: Request ID tracking, trusted-proxy client IP handling, and structured logging without exposing secrets or sensitive fields.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.12 |
| Backend | Django 5.1 |
| API | Django REST Framework & drf-spectacular |
| UI | Django Templates, HTML5, CSS3, Tailwind CSS, jQuery |
| Database | PostgreSQL 16 |
| Cache & Broker | Redis 7 |
| Async Tasks | Celery & Celery Beat |
| WSGI Server | Gunicorn |
| Reverse Proxy | Nginx |
| Testing | Pytest, pytest-django, Factory Boy, Coverage.py |
| Containers | Docker & Docker Compose |

## Repository Layout

```text
ZenoCRM/
├── .github/workflows/ci.yml
├── docker/
│   ├── django/
│   │   ├── Dockerfile
│   │   └── entrypoint.sh
│   └── nginx/
│       └── default.conf
├── web/                    # Django application root (see web/README.md)
│   ├── apps/
│   │   ├── core/
│   │   ├── organizations/
│   │   ├── accounts/
│   │   ├── customers/
│   │   ├── leads/
│   │   ├── sales/
│   │   ├── activities/
│   │   ├── tasks/
│   │   ├── integrations/
│   │   └── dashboard/
│   ├── config/
│   ├── templates/
│   ├── static/
│   ├── requirements/
│   ├── tests/
│   ├── manage.py
│   ├── pytest.ini
│   └── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Makefile
└── README.md
```

## Quick Start (Docker Compose)

1. Copy environment settings and configure strong secrets:

   ```bash
   cp .env.example .env
   ```

2. Build and start services:

   ```bash
   make build
   make up
   ```

3. Generate and apply migrations, collect static files, and create a platform superuser (generated migration files are gitignored and created locally during setup):

   ```bash
   make migrate
   make collectstatic
   make createsuperuser
   ```

4. Access the application at `http://localhost` and healthcheck at `http://localhost/health/`.

For Django-specific setup, architecture conventions, and test commands without Docker, see [`web/README.md`](web/README.md).

## Running Tests

```bash
make test
```

Or locally inside `web/`:

```bash
cd web
pytest --cov=apps --cov-report=term-missing
```

## Security & Operations

- PostgreSQL and Redis are bound only to the internal Docker network.
- Django runs behind Nginx via Gunicorn as a non-root user.
- Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, explicit `DJANGO_ALLOWED_HOSTS`, and HTTPS/TLS termination in production.
- Back up PostgreSQL and media volumes off-host regularly and verify restores periodically.

## License

License information will be added later.
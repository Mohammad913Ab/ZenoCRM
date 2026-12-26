# ZenoCRM

A bilingual (English / Persian), multi-tenant Customer Relationship Management (CRM) platform built with Django, PostgreSQL, Redis, Celery, Chart.js, and Docker.

ZenoCRM is designed as a modular monolith focused on real sales and customer workflows, strict organization-level data isolation, server-side rendered views, offline-ready fonts and charts, and straightforward deployment with Docker Compose or CapRover.

## Preview

<table>
  <tr>
    <th align="center">English (LTR · Light Theme)</th>
    <th align="center">Persian (RTL · Dark Theme)</th>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/images/dashboard-en-light.png" alt="ZenoCRM Dashboard — English Light Theme" width="100%" />
    </td>
    <td align="center">
      <img src="docs/images/dashboard-fa-dark.png" alt="ZenoCRM Dashboard — Persian RTL Dark Theme" width="100%" />
    </td>
  </tr>
</table>

## Key Capabilities

- **Multi-Tenant Organizations**: Independent workspaces isolated via `organization_id` across middleware, managers, selectors, services, views, APIs, and Celery tasks.
- **Users, Memberships & Roles**: Global custom `User` model decoupled from `OrganizationMembership` (`Owner`, `Admin`, `Manager`, `Member`) with organization switching and in-app member management for authorized roles.
- **Full Bilingual UI (EN / FA) & RTL Support**: Complete English and Persian localization across templates, model choices, roles, deal stages, lead statuses/sources, activity types, task statuses/priorities, and validation errors, toggled from a single circular `EN` / `فا` button.
- **Responsive Navigation**: Sticky desktop sidebar and a dedicated mobile bottom navigation bar with an expandable quick-action sheet.
- **Interactive Analytics (Chart.js)**: Four offline-bundled, theme-aware, RTL-friendly dashboard charts (Pipeline by Stage, Leads by Status, Tasks Overview, Activities by Type) with click-to-filter navigation.
- **Separate Customer Models**: Independent `Person` and `Company` models connected through `PersonCompanyRelation` (with job role and primary contact metadata), each with detail views linking related deals, tasks, and activities.
- **Lead Lifecycle & Atomic Conversion**: `New`, `Contacted`, `Qualified`, `Disqualified`, and `Converted` states with transactional conversion (`transaction.atomic()` + `select_for_update()`) to link or create `Person` and/or `Company` records safely, plus dedicated lead detail pages.
- **Sales Pipeline (Deals)**: `Qualification`, `Proposal`, `Negotiation`, `Won`, and `Lost` stages with a Kanban board, AJAX stage updates, closing metadata, required lost reasons, and dedicated deal detail pages.
- **Tasks with Groups, Statuses & Filters**: Support for `Open`, `In Progress`, `Completed`, and overdue tracking, assignment to an individual **person** or a **role group** (`Owner`, `Admin`, `Manager`, `Member`), inline status updates, detail pages, and multi-criteria filtering/sorting.
- **Activities Timeline & Cross-Linking**: Calls, meetings, emails, notes, and interactions that can be optionally linked to a `Person`, `Company`, `Task`, `Lead`, and/or `Deal`, with detail pages and cross-entity filtering.
- **Targeted REST API**: Rate-limited external lead capture endpoint documented with OpenAPI / Swagger (`drf-spectacular`).
- **Light & Dark Themes & Offline Fonts**: CSS variable-driven palette (`#f9a400`, `#2c2c2c`, `#e4e4e7`, `#ffffff`, `#111111`) with self-hosted `DM Sans` and `Vazirmatn` fonts (and optional local `dana-3` / `dana-p` slots).
- **Observability & Security**: Request ID tracking, trusted-proxy client IP handling, structured JSON logging with sensitive-data scrubbing, and safe redirect validation.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.12 |
| Backend | Django 5.1 |
| API | Django REST Framework & drf-spectacular |
| UI & Charts | Django Templates, HTML5, CSS3, jQuery, Chart.js (offline UMD bundle) |
| Fonts | Self-hosted `DM Sans` & `Vazirmatn` (`.woff2`) |
| i18n | Django `gettext` (`en` / `fa`, LTR / RTL) |
| Database | PostgreSQL 16 |
| Cache & Broker | Redis 7 |
| Async Tasks | Celery & Celery Beat |
| WSGI & Static | Gunicorn & WhiteNoise |
| Reverse Proxy | Nginx (Docker Compose) / CapRover |
| Testing | Pytest, pytest-django, Factory Boy, Coverage.py |
| Containers | Docker, Docker Compose & CapRover (`captain-definition`) |

## Repository Layout

```text
ZenoCRM/
├── .github/workflows/ci.yml
├── docker/
│   ├── django/
│   │   ├── Dockerfile
│   │   └── entrypoint.sh      # Supports APP_ROLE=web|worker|beat
│   └── nginx/
│       └── default.conf
├── docs/
│   └── images/
│       ├── dashboard-en-light.png
│       └── dashboard-fa-dark.png
├── web/                       # Django application root (see web/README.md)
│   ├── apps/
│   │   ├── core/              # Base models, managers, middleware, seed_demo command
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
│   ├── locale/fa/
│   ├── templates/
│   ├── static/
│   ├── requirements/
│   ├── tests/
│   ├── manage.py
│   ├── pytest.ini
│   └── README.md
├── .dockerignore
├── .env.example
├── .gitattributes
├── .gitignore
├── captain-definition         # CapRover build definition
├── CAPROVER.md                # Step-by-step CapRover deployment guide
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

3. Generate and apply migrations, collect static files, and optionally create a superuser or seed demo data (generated migration files are gitignored and created locally):

   ```bash
   make migrate
   make collectstatic
   make createsuperuser
   ```

4. Access the application at `http://localhost` and the health endpoint at `http://localhost/health/`.

> **Note on schema updates:** Because migration files are gitignored and not persisted inside rebuilt Docker images, when pulling model changes against an existing local dev database you may either reset the dev volume (`docker compose down -v && docker compose up -d --build && make migrate`) or apply the new nullable columns manually.

## Demo Seed Data

Populate sample organizations, users covering every role, customers, leads, deals, tasks, and linked activities in one command:

```bash
make seed
```

Or run directly inside Django (supports `--password` and `--reset`):

```bash
python manage.py seed_demo
python manage.py seed_demo --password YourStrongPassword --reset
```

Default seeded accounts (password: `ZenoDemo@123`):

| Email | Access |
| --- | --- |
| `superadmin@zenocrm.local` | Superuser + Owner in `zeno-demo` & `pars-trading` |
| `owner@zenocrm.local` | Owner in `zeno-demo`, Member in `pars-trading` |
| `admin@zenocrm.local` | Admin in `zeno-demo` |
| `manager@zenocrm.local` | Manager in `zeno-demo`, Owner in `pars-trading` |
| `member@zenocrm.local` | Member in `zeno-demo` |

## Deploying on CapRover

ZenoCRM includes a root `captain-definition`, `.dockerignore`, and multi-role `entrypoint.sh` (`APP_ROLE=web`, `worker`, or `beat`). See [`CAPROVER.md`](CAPROVER.md) for the complete setup guide covering PostgreSQL, Redis, environment variables, HTTPS, Celery apps, and seeding.

## Running Tests

```bash
make test
```

Or locally inside `web/`:

```bash
cd web
pytest --cov=apps --cov-report=term-missing
```

For Django-specific architecture, localization, API endpoints, and non-Docker setup, see [`web/README.md`](web/README.md).

## Security & Operations

- PostgreSQL and Redis run on internal networks only and should not be exposed publicly.
- Django runs via Gunicorn behind Nginx/CapRover as a non-root user.
- Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, explicit `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and HTTPS/TLS termination in production.
- Back up PostgreSQL and media volumes regularly and remove or rotate demo accounts before production use.

## License

License information will be added later.
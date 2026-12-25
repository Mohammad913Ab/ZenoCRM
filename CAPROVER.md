# Deploying ZenoCRM on CapRover

ZenoCRM ships with a root-level `captain-definition` that builds `./docker/django/Dockerfile`. The same image runs the Django web server, Celery worker, and Celery beat scheduler depending on the `APP_ROLE` environment variable.

## 1. Create Databases (One-Click Apps)

In the CapRover dashboard go to **Apps -> One-Click Apps/Databases**:

1. **PostgreSQL**
   - App name: `zenocrm-db`
   - Set database name (`zenocrm`), username (`zenocrm`), and a strong password.
   - Internal host: `srv-captain--zenocrm-db`

2. **Redis**
   - App name: `zenocrm-redis`
   - Internal host: `srv-captain--zenocrm-redis`

## 2. Create the Web App (`zenocrm`)

1. Create a new CapRover app named `zenocrm` (do **not** expose databases publicly).
2. In **HTTP Settings**:
   - **Container HTTP Port**: `8000`
   - Enable **HTTPS** (after attaching your domain) and **Force HTTPS**.
3. In **App Configs -> Environmental Variables**, add:

```env
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_SECRET_KEY=<generate-a-long-random-secret>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=crm.example.com
CSRF_TRUSTED_ORIGINS=https://crm.example.com

APP_ROLE=web
RUN_MIGRATIONS=true
COLLECT_STATIC=true
PORT=8000
GUNICORN_WORKERS=3
GUNICORN_TIMEOUT=60

DATABASE_URL=postgres://zenocrm:<DB_PASSWORD>@srv-captain--zenocrm-db:5432/zenocrm
REDIS_URL=redis://srv-captain--zenocrm-redis:6379/0
CELERY_BROKER_URL=redis://srv-captain--zenocrm-redis:6379/1
CELERY_RESULT_BACKEND=redis://srv-captain--zenocrm-redis:6379/2

SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
LEAD_API_RATE_LIMIT=20/min
SMS_PROVIDER=mock
LOG_LEVEL=INFO
```

If Redis requires a password, use `redis://:<REDIS_PASSWORD>@srv-captain--zenocrm-redis:6379/0` (and `/1`, `/2` for Celery).

4. In **App Configs -> Persistent Directories** (optional, for uploaded media):
   - Host path / named volume -> `/app/media`
5. In **Deployment**, deploy either via:
   - **Method from Github/Gitlab/Bitbucket** (recommended): enter your repository URL, branch (`main`), and Git credentials/deploy key.
   - Or **CapRover CLI**:
     ```bash
     npm install -g caprover
     caprover deploy
     ```
6. Health check endpoint: `https://crm.example.com/health/` (returns `{"status": "ok", "database": "ok"}`).

## 3. Optional: Celery Worker & Beat Apps

For background reminders and scheduled tasks, create two additional CapRover apps from the **same repository** (no domain/HTTPS needed, do not enable `RUN_MIGRATIONS` or `COLLECT_STATIC`):

- **App `zenocrm-worker`**: same DB/Redis/Django env vars, plus `APP_ROLE=worker`, `RUN_MIGRATIONS=false`, `COLLECT_STATIC=false`.
- **App `zenocrm-beat`**: same DB/Redis/Django env vars, plus `APP_ROLE=beat`, `RUN_MIGRATIONS=false`, `COLLECT_STATIC=false`.

## 4. Create Superuser or Load Demo Data

Open a shell inside the running `zenocrm` container on your server:

```bash
docker exec -it $(docker ps --filter "name=srv-captain--zenocrm\." -q | head -n 1) sh
```

Then run:

```bash
# Create your real admin account
python manage.py createsuperuser

# Or load sample organizations, users, customers, leads, deals, tasks, and activities
python manage.py seed_demo
```

The `seed_demo` command prints all created emails, roles, organizations, and the password (default `ZenoDemo@123`, customizable via `--password`).

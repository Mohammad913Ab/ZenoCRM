.PHONY: help build up down logs migrate makemigrations collectstatic test shell createsuperuser seed css-build

help:
	@echo "Available targets:"
	@echo "  build           Build container images"
	@echo "  up              Start all services in detached mode"
	@echo "  down            Stop all services"
	@echo "  logs            Tail container logs"
	@echo "  migrate         Generate and apply Django database migrations"
	@echo "  makemigrations  Generate new Django migrations"
	@echo "  collectstatic   Collect static files"
	@echo "  test            Run pytest suite inside web container"
	@echo "  shell           Open Django shell"
	@echo "  createsuperuser Create a platform superuser"
	@echo "  seed            Seed demo organizations, users, and CRM records"
	@echo "  css-build       Build Tailwind CSS stylesheet using standalone CLI"

build:
	docker compose build

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

MODEL_APPS = accounts organizations customers leads sales activities tasks integrations

migrate:
	docker compose exec web python manage.py makemigrations --noinput $(MODEL_APPS)
	docker compose exec web python manage.py migrate --noinput

makemigrations:
	docker compose exec web python manage.py makemigrations $(MODEL_APPS)

collectstatic:
	docker compose exec web python manage.py collectstatic --noinput

test:
	docker compose exec -e DJANGO_SETTINGS_MODULE=config.settings.development web pytest

shell:
	docker compose exec web python manage.py shell

createsuperuser:
	docker compose exec web python manage.py createsuperuser

seed:
	docker compose exec web python manage.py seed_demo

css-build:
	tailwindcss -i web/static/src/input.css -o web/static/css/app.css --minify

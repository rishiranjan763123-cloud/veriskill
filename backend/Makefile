.PHONY: install dev worker beat test lint migrate seed up down openapi

install:
	pip install -e ".[dev]"

dev:
	uvicorn app.main:app --reload --port 8000

worker:
	celery -A app.workers.celery_app worker -l info

beat:
	celery -A app.workers.celery_app beat -l info

test:
	pytest -q

lint:
	ruff check app tests

migrate:
	alembic upgrade head

seed:
	python scripts/seed_demo.py --students 1248

openapi:
	python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=2))" > docs/openapi.json

up:
	docker compose -f docker/docker-compose.yml up --build

down:
	docker compose -f docker/docker-compose.yml down

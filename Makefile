.PHONY: dev prod build rebuild down logs logs-all shell test lint

# ── Dev ───────────────────────────────────────────────────────────────────────
# Starts all services with hot-reload (docker-compose.override.yml is auto-loaded).
# Edit api/app/**/*.py → API reloads in <1s without rebuilding the image.
dev:
	docker compose up

# ── Production ────────────────────────────────────────────────────────────────
# Skips the override file, runs detached. Set NEXT_PUBLIC_API_URL in .env first.
prod:
	docker compose -f docker-compose.yml up -d

# ── Build ─────────────────────────────────────────────────────────────────────
build:
	docker compose build

# Full rebuild — bypasses layer cache. Use after changing requirements.txt.
rebuild:
	docker compose build --no-cache

# ── Lifecycle ─────────────────────────────────────────────────────────────────
down:
	docker compose down

# ── Logs ──────────────────────────────────────────────────────────────────────
# Stream API logs only (most useful during development)
logs:
	docker compose logs -f api

# Stream logs from all services
logs-all:
	docker compose logs -f

# ── Debug ─────────────────────────────────────────────────────────────────────
# Open a bash shell inside the running API container
shell:
	docker compose exec api bash

# ── Quality ───────────────────────────────────────────────────────────────────
test:
	cd api && python -m pytest tests/ -v --tb=short

lint:
	python -m ruff check api/ model/

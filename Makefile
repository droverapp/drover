# Makefile — convenience wrapper for common dev tasks.
# Requires: uv (Python), Docker / Podman (for `make db-*` targets).
#
# DB-dependent targets (migrate, dev, test, shell) list `db-up` as a
# prerequisite. Compose tracks container state itself: `up -d --wait`
# reconciles and blocks until the db healthcheck passes, so depending on
# it is idempotent and a separate lockfile would only be able to drift.

DB        := db
PY_TEST   := uv run --group test
PY        := uv run
DOCKER    := $(shell command -v podman 2>/dev/null || command -v docker 2>/dev/null || echo docker)

.PHONY: help db-up db-down db-reset migrate migrations dev test shell check coverage

# Default target: show available commands.
help:
	@echo "Available targets:"
	@echo "  make help        - Show this help message"
	@echo "  make db-up        - Start Postgres container, wait until healthy"
	@echo "  make db-down      - Stop Postgres container (data volume intact)"
	@echo "  make db-reset     - Wipe and recreate Postgres (destroys all data)"
	@echo "  make migrate      - Apply migrations"
	@echo "  make migrations   - Generate migrations (ARGS='' or ARGS='groups')"
	@echo "  make dev          - Run Django dev server"
	@echo "  make test         - Run the test suite"
	@echo "  make coverage     - Run tests + Python/template coverage + SQL snapshots"
	@echo "  make shell        - Django shell"
	@echo "  make check        - Django system checks"

# Start Postgres, or block until an already-running container reports healthy.
# Data persists in named volume `drover-pgdata`.
db-up:
	$(DOCKER) compose up -d --wait $(DB)

# Stop Postgres container (data volume intact)
db-down:
	$(DOCKER) compose down

# Wipe and recreate Postgres (destroys all data)
db-reset:
	$(DOCKER) compose down -v
	$(DOCKER) compose up -d --wait $(DB)

# Apply migrations
migrate: db-up
	$(PY) python manage.py migrate

# Generate migrations (e.g. make migrations or make migrations ARGS="app")
migrations:
	$(PY) python manage.py makemigrations $(ARGS)

# Run dev server
dev: db-up
	$(PY) python manage.py runserver

# Run tests
test: db-up
	$(PY_TEST) python manage.py test

# Run pytest + Python/template coverage; SQL snapshot drift prints an inline TUI diff.
coverage: db-up
	TEMPLATE_DEBUG=True $(PY_TEST) coverage run -m pytest --inline-snapshot=report
	$(PY_TEST) coverage report
	$(PY_TEST) coverage html

# Interactive shell
shell: db-up
	$(PY) python manage.py shell

# Django system checks
check:
	$(PY) python manage.py check

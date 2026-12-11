# ARIAL make targets. Contract: specs/001-repo-foundation/contracts/make-targets.md
# Works with the GNU make 3.81 that ships with macOS.

-include .env

WEB_PORT ?= 8080
API_PORT ?= 8000
MAILPIT_UI_PORT ?= 8025
DB_PORT ?= 55432
POSTGRES_USER ?= arial
POSTGRES_PASSWORD ?= arial-demo-only
ARIAL_TEST_DATABASE_URL ?= postgresql+psycopg://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@127.0.0.1:$(DB_PORT)/arial_test

COMPOSE ?= docker compose
UID_GID := $(shell id -u):$(shell id -g)

.DEFAULT_GOAL := help
.PHONY: help demo stop reset seed test test-backend test-frontend e2e lint fmt generate \
        sync-seed check-seed check-synthetic docs container-users ci docker-check tool-check

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed -e 's/:.*## /|/' | awk -F'|' '{printf "  make %-16s %s\n", $$1, $$2}'

docker-check:
	@docker info >/dev/null 2>&1 || { \
	  echo ""; \
	  echo "Docker is not running."; \
	  echo "Start Docker Desktop, wait until it says 'Docker Desktop is running', then run the command again."; \
	  echo ""; \
	  exit 1; }

tool-check:
	@command -v uv >/dev/null 2>&1 || { echo "uv is not installed. See CONTRIBUTING.md, 'Tools'."; exit 1; }
	@command -v pnpm >/dev/null 2>&1 || { echo "pnpm is not installed. See CONTRIBUTING.md, 'Tools'."; exit 1; }

demo: docker-check ## Build and start everything, migrate, seed, print the addresses
	@echo "Starting ARIAL. The first run downloads and builds images and takes a few minutes."
	@$(COMPOSE) up -d --build --wait || { \
	  echo ""; echo "Start-up failed. The service log follows:"; echo ""; \
	  $(COMPOSE) logs --tail=40 api; exit 1; }
	@echo ""
	@echo "ARIAL is running."
	@echo "  Web:  http://localhost:$(WEB_PORT)"
	@echo "  Mail: http://localhost:$(MAILPIT_UI_PORT)"
	@echo ""
	@echo "Stop with 'make stop'. Start over from clean data with 'make reset'."

stop: docker-check ## Stop the containers and keep the data
	@$(COMPOSE) stop
	@echo "Stopped. Your data is kept. 'make demo' starts it again."

reset: docker-check ## Wipe all data and documents, then start fresh
	@$(COMPOSE) down --volumes --remove-orphans
	@$(MAKE) --no-print-directory demo

seed: docker-check ## Re-run the seed loader in the running service (safe to repeat)
	@$(COMPOSE) exec -T api python -m arial.seed

test: docker-check tool-check test-backend test-frontend ## Run every test (no live model calls)

test-backend:
	@$(COMPOSE) up -d --wait db
	cd backend && ARIAL_TEST_DATABASE_URL='$(ARIAL_TEST_DATABASE_URL)' uv run pytest --cov
	cd backend && uv run coverage report --include='src/arial/domain/*' --fail-under=95

test-frontend:
	cd frontend && pnpm install --frozen-lockfile --silent && pnpm test

e2e: tool-check ## Browser tests against the running demo (from F1)
	cd frontend && pnpm e2e

lint: tool-check ## ruff, mypy, import-linter, eslint, prettier, tsc
	cd backend && uv run ruff check . ../tools && uv run ruff format --check . ../tools && uv run mypy src tests ../tools && uv run lint-imports
	cd frontend && pnpm lint

fmt: tool-check ## Format backend and frontend code
	cd backend && uv run ruff format . ../tools && uv run ruff check --fix . ../tools
	cd frontend && pnpm fmt

generate: docker-check ## Regenerate the PDFs in seed/pdf/ and self-check every source text
	@$(COMPOSE) build api
	@$(COMPOSE) run --rm --no-deps --user $(UID_GID) --entrypoint python \
	  -v "$(CURDIR)/seed:/app/seed" -v "$(CURDIR)/tools:/app/tools:ro" \
	  api /app/tools/generate_documents.py --seed /app/seed

sync-seed: ## Copy docs/spec-inputs/fixtures into seed/
	python3 tools/sync_seed.py

check-seed: ## Fail if seed/ has drifted from the fixtures
	python3 tools/sync_seed.py --check

check-synthetic: ## Fail if any seed tax ID or email is not synthetic
	python3 tools/check_synthetic.py seed docs/spec-inputs/fixtures

docs: tool-check ## Export docs/openapi.json and regenerate the frontend API types from it
	cd backend && uv run python ../tools/export_openapi.py
	cd frontend && pnpm gen:api

check-docs: tool-check ## Fail if docs/openapi.json or frontend/src/api/schema.d.ts is stale
	cd backend && uv run python ../tools/export_openapi.py --check
	cd frontend && pnpm gen:api && git diff --exit-code -- src/api/schema.d.ts

container-users: docker-check ## Fail if any running service process runs as root
	@fail=0; \
	for svc in $$($(COMPOSE) ps --services --status running); do \
	  uids=$$(docker top $$($(COMPOSE) ps -q $$svc) -eo pid,uid | awk 'NR>1 {print $$2}' | sort -u | tr '\n' ' '); \
	  case " $$uids" in \
	    "  "|" ") echo "  $$svc: could not read process users"; fail=1;; \
	    *" 0 "*) echo "  $$svc: runs as root (UIDs: $$uids)"; fail=1;; \
	    *) echo "  $$svc: non-root (UIDs: $$uids)";; \
	  esac; \
	done; \
	exit $$fail

ci: check-seed check-synthetic check-docs lint test ## What CI runs, locally

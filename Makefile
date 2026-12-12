SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

# Put the versions pinned in mise.toml first, whatever the calling shell has on its PATH.
# Offline, because without network mise would wait for updates of unrelated global tools.
MISE := MISE_OFFLINE=1 MISE_QUIET=1 mise
MISE_PATHS := $(shell $(MISE) bin-paths | paste -sd:)
ifeq ($(MISE_PATHS),)
$(error No pinned tools found. Install mise, then run `mise trust && mise install`)
endif
export PATH := $(MISE_PATHS):$(PATH)
export DOTNET_ROOT := $(patsubst %/dotnet,%,$(shell $(MISE) which dotnet))

# Caches stay inside the project, because the sandbox allows no writes elsewhere.
export NUGET_PACKAGES := $(CURDIR)/.cache/nuget
export DOTNET_CLI_HOME := $(CURDIR)/.cache/dotnet
export UV_CACHE_DIR := $(CURDIR)/.cache/uv
export npm_config_cache := $(CURDIR)/.cache/npm
export PYTHONDONTWRITEBYTECODE := 1
export UV_PYTHON_DOWNLOADS := never
export DOTNET_CLI_TELEMETRY_OPTOUT := 1
export DOTNET_NOLOGO := 1
export NUXT_TELEMETRY_DISABLED := 1
# No background build servers: they would outlive the command and hold its output open.
export MSBUILDDISABLENODEREUSE := 1
export UseSharedCompilation := false

UV := uv run --frozen --offline --no-sync
RUFF := extraction/.venv/bin/ruff
HARNESS_PY := .claude/hooks harness
# The server from compose.yaml. Every test creates and deletes its own database there.
TEST_DB := Host=127.0.0.1;Port=54320;Username=countersign;Password=countersign-local
export FILE
export SET

.PHONY: help setup dev dev-api dev-extraction dev-web test test-db check check-fast check-api \
	check-extraction check-web check-harness test-harness test-harness-live build-web secrets \
	format format-file eval eval-rescore review-test report report-rerender review

help: ## Show the available commands
	@grep -hE '^[a-z-]+:.*## ' Makefile | sed -E 's/:.*## /\t/' | expand -t 20

setup: ## Install locked dependencies and enable the git hooks
	cd api && dotnet restore Countersign.slnx --locked-mode
	cd extraction && uv sync --locked
	cd web && npm ci --no-audit --no-fund
	git config core.hooksPath .githooks

dev: ## Start the database and all three services
	docker compose up -d --wait
	$(MAKE) -j3 dev-api dev-extraction dev-web

dev-api:
	cd api && dotnet watch run --project src/Countersign.Api --urls http://127.0.0.1:5080

dev-extraction:
	cd extraction && $(UV) uvicorn countersign_extraction.app:app --reload --host 127.0.0.1 --port 8001

dev-web:
	cd web && npm run dev -- --host 127.0.0.1 --port 3000

test: test-harness test-db ## Run all tests; needs the database
	cd extraction && $(UV) pytest
	cd web && npm test

# Without the variable, the tests that need PostgreSQL are skipped, as in check-fast.
test-db: ## Run all API tests; needs the database (docker compose up -d --wait)
	cd api && COUNTERSIGN_TEST_DB="$(TEST_DB)" dotnet test Countersign.slnx --no-restore

check: check-fast test-db test-harness build-web secrets check-web-routing ## Run everything; required before a commit, needs the database

check-fast: ## Build, lint, format check and tests, offline; used by the stop gate
	@$(MAKE) --no-print-directory -j4 --output-sync=target \
		check-api check-extraction check-web check-harness

check-api:
	cd api && dotnet build Countersign.slnx --no-restore -warnaserror
	cd api && dotnet test Countersign.slnx --no-build
	cd api && dotnet format Countersign.slnx --no-restore --verify-no-changes

check-extraction:
	cd extraction && $(UV) ruff check
	cd extraction && $(UV) ruff format --check
	cd extraction && $(UV) mypy
	cd extraction && $(UV) pytest

check-web:
	cd web && npm run lint
	cd web && npm run format:check
	cd web && npm run typecheck
	cd web && npm test

.PHONY: check-web-routing
check-web-routing:
	cd web && npm run test:routing

check-harness:
	$(RUFF) check --config harness/ruff.toml $(HARNESS_PY)
	$(RUFF) format --check --config harness/ruff.toml $(HARNESS_PY)
	shellcheck .githooks/pre-commit harness/*.sh review/*.sh

test-harness: ## Prove that every hook stops a deliberate violation
	python -B -m unittest discover -s harness/tests

test-harness-live: ## Prove the settings in a real Claude Code session (uses your account)
	bash harness/live-check.sh

eval: ## Compare the rules with models: make eval MODELS="model-a model-b"
	cd extraction && $(UV) python -m countersign_extraction.evaluation $(MODELS)

eval-rescore: ## Judge the saved eval answers again, without running a model
	cd extraction && $(UV) python -m countersign_extraction.evaluation --rescore

review-test: ## Load a test with planted errors: make review-test SET=probe (or 1, 2, 3); needs make dev
	cd extraction && $(UV) python -m countersign_extraction.review_sets "$${SET:-}"

report: ## Save the measurements and write the report; needs make dev
	cd extraction && $(UV) python -m countersign_extraction.report

report-rerender: ## Write the report again from the saved measurements, without the API
	cd extraction && $(UV) python -m countersign_extraction.report --saved

# Never handed to the reviewer.
review: export REVIEW_PRIVATE := docs/projektleitfaden.md
# Generated and large: not in the diff, but readable for the reviewer.
review: export REVIEW_NOT_IN_DIFF := api/locks extraction/uv.lock web/package-lock.json \
	extraction/evals/results/results.json extraction/evals/measurements/measurements.json
review: ## Let Codex review a phase: make review PHASE=phase-1 BASE=commit (or BASE=root)
	@bash review/review.sh "$${PHASE:-}" "$${BASE:-}"

build-web:
	cd web && npm run build

secrets:
	gitleaks git --redact --no-banner

format: ## Format everything
	cd api && dotnet format Countersign.slnx --no-restore
	cd extraction && $(UV) ruff check --select I --fix && $(UV) ruff format
	cd web && npm run format
	$(RUFF) format --config harness/ruff.toml harness

format-file: ## Format one file: make format-file FILE=path
	@case "$$FILE" in \
	api/*.cs) cd api && dotnet format Countersign.slnx --no-restore --include "$${FILE#api/}" ;; \
	extraction/*.py) \
		$(RUFF) check -q --select I --fix "$$FILE"; \
		$(RUFF) format -q "$$FILE" ;; \
	harness/*.py) $(RUFF) format -q --config harness/ruff.toml "$$FILE" ;; \
	web/*) cd web && npx --no-install prettier --write --ignore-unknown "$${FILE#web/}" ;; \
	esac

default:
    @just --list

audit: audit-leaks audit-workflows
    uv audit --preview-features audit-command

audit-leaks:
    betterleaks git . --no-banner --redact

audit-workflows:
    zizmor .

check: lint audit test

format:
    uv run ruff check --fix .
    uv run ruff format .

install:
    uv sync --all-groups --all-extras

lint:
    uv run ruff check .
    uv run ty check .

refresh: install update format check

set-repository-policies:
    uv run python scripts/set_repository_policies.py

test:
    uv run pytest .

update:
    uv lock --upgrade
    uvx uv-upsync@latest

update-readme-stats:
    uv run python scripts/update_readme_stats.py


# AGENTS.md

## Read This First

- **`scripts/set_repository_policies.py` is a live, irreversible, account-wide mutation.** It touches other repositories, not this one, and renaming a fork changes its URL. Its workflow is `workflow_dispatch`-only for that reason. Do not run it to "test a change" - if you modify it, reason about the diff rather than executing it
- **The marker regions in `README.md` are generated. Do not hand-edit them** - the next scheduled run silently overwrites your changes. To change what appears there, edit the `render_*` functions in `scripts/update_readme_stats.py`. The markers themselves must stay exactly as written; `update_readme` matches them with `re.sub`, and a missing marker means that section is silently skipped, not an error. The README's prose outside the markers is hand-written and safe to edit
- **`.env` holds a real token.** It is gitignored - never read it into output, echo it, or commit it
- **`just lint` mutates files despite its name.** `[tool.ruff]` sets `fix = true` and `unsafe-fixes = true`, which apply to every `ruff check` invocation, including the one inside `lint`. Use `uv run ruff check --no-fix .` when you want a pure verification pass

## What This Repo Is

`pivoshenko/pivoshenko` - GitHub's special profile repository. Two things live here:

1. `README.md`, which GitHub renders on <https://github.com/pivoshenko>
2. A pair of Python automation scripts that talk to the GitHub API: one regenerates parts of that README, the other applies account-wide repository settings

There is no application, library, or package to import. `pyproject.toml` declares a project named `pivoshenko` only so [`uv`](https://docs.astral.sh/uv) has something to sync against; nothing is published.

## Commands

`just --list` for the full set, `CONTRIBUTING.md` for what each recipe does, `docs/deployment/ci_cd.md` for what each workflow runs. What none of them tells you:

- Linters and formatters run from the project venv via `uv run`, so the versions pinned in the `formatters` and `linters` dependency groups are the ones that run. Run `just install` first
- `tests/` imports the scripts as top-level modules: `ini_options.pythonpath` in `[tool.pytest]` and `environment.extra-paths` in `[tool.ty]` both point at `scripts/`. `set_repository_policies` builds its client from `GH_TOKEN` at import time, so its tests set fake env vars before importing it. Tests never touch the network or the real `README.md`
- Both scripts read `GITHUB_REPOSITORY_OWNER` and `GH_TOKEN` (see `.env.example`); in Actions `GH_TOKEN` is the auto-provided `secrets.GITHUB_TOKEN`
- To prove a change in the real script, not just in tests, use the `verify-pivoshenko` skill (`.claude/skills/verify-pivoshenko/`): `verify.sh drive readme-stats` runs `update_readme_stats.py` live against a scratch copy of `README.md` and keeps evidence in the self-ignored `.verify/`. It never runs `set_repository_policies.py`

## Scripts

Both are standalone entry points guarded by `if __name__ == "__main__"`, with no package `__init__.py` - which is why `INP001` is in the [Ruff](https://docs.astral.sh/ruff) ignore list.

`update_readme_stats.py` fetches aggregate account numbers over the GitHub GraphQL API and rewrites three marker-delimited regions of `README.md` in place (`STATS`, `NOTABLE`, `UPDATED`). It then rewrites the four `<text id="stat-*">` numbers in `assets/preview_social_dark.svg` and re-renders `assets/preview_social_dark.png` with [`rsvg-convert`](https://gitlab.gnome.org/GNOME/librsvg), only when a number changed, so quiet weeks leave both files byte-identical; a missing stat id raises, and a missing SVG is skipped with a warning. Shape of the fetch: stars paginate over owned non-fork repos, commits are summed year-by-year from account creation to now (so the count includes `restrictedContributionsCount`), and notable contributions are merged PRs into repos the user does not own, capped at `NOTABLE_MAX_PAGES` pages of 100 and filtered by `NOTABLE_MIN_STARS`.

`set_repository_policies.py` lists repos with `GET /user/repos`, then disables wiki, projects, and discussions on every non-fork, non-archived one and forces rebase-only merges, and renames every fork to `fork-<name>` (skipping any already prefixed). Its reach is narrower and less predictable than that sounds:

- Both `list_repositories()` and `list_forked_repositories()` call `/user/repos` with no `per_page` and no pagination, so they only ever see GitHub's default first page. It is not every repo on the account
- `/user/repos` returns every repo the token's user can access, org and collaborator repos included, while every PATCH is hardcoded to `/repos/{GITHUB_REPOSITORY_OWNER}/{name}`. A non-owned repo in that page yields a 404 that `raise_for_status()` turns into a hard abort mid-run

## Conventions

Ruff runs with `select = ["ALL"]` and a short, deliberate ignore list; the [isort](https://github.com/PyCQA/isort) settings make imports sort by line length rather than alphabetically, and `from __future__ import annotations` is a `required-imports` entry. All of it lives in `pyproject.toml` and `just format` applies it - do not hand-arrange imports.

Modules carry a one-line `"""Module that contains the script that ..."""` header; follow that phrasing for new scripts.

Commit and branch conventions: see `CONTRIBUTING.md`.

## Docs

- `CONTRIBUTING.md` - The contributor workflow: setup, the recipe table, branch and commit rules, the pull request gate
- `docs/deployment/ci_cd.md` - The GitHub Actions workflows: their triggers, jobs, runners, and `GH_TOKEN` use

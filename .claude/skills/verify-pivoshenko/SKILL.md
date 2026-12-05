---
name: verify-pivoshenko
description: Verify the pivoshenko GitHub profile repo's automation scripts by actually running them. Drives scripts/update_readme_stats.py (CLI, live GitHub GraphQL, writes README.md) against a scratch copy of README.md and asserts the STATS, NOTABLE and UPDATED regions, with evidence kept in .verify/. Use when a change touches update_readme_stats.py, the README markers, dependencies or the Python version, and you need proof beyond pytest. Never drives set_repository_policies.py.
---

# Verify Pivoshenko

The repo has no server or UI. The surface is two one-shot Python CLIs that talk to the GitHub API. Only one of them is safe to drive:

- `scripts/update_readme_stats.py` - read-only GraphQL queries, then rewrites three marker regions of `README.md` in the current directory. Driven by this skill, always from a scratch dir so the real `README.md` is never written
- `scripts/set_repository_policies.py` - PATCHes and renames repositories across the whole account. Irreversible. This skill never runs it, and `verify.sh` has no way to. See `features/set-repository-policies.md`
- `.github/workflows/update-readme-stats.yaml` - the scheduled entry point that commits to `main`. Observed read-only, never triggered. See `features/scheduled-readme-refresh.md`

Everything goes through one helper, run from the repo root:

```bash
.claude/skills/verify-pivoshenko/verify.sh <launch|doctor|drive readme-stats|cleanup <run-id>|cleanup --all>
```

Feature recipes live in `features/`. Read `features/README.md` before driving.

## Launch

There is nothing to keep alive. Launch means syncing the venv once:

```bash
.claude/skills/verify-pivoshenko/verify.sh launch   # runs `just install` (uv sync --all-groups --all-extras)
```

Ready means `doctor` prints `DOCTOR OK`. Each `drive` creates its own scratch dir and exits when the script exits, so concurrent runs are isolated by construction. Teardown is `cleanup`.

Credentials: the script needs `GITHUB_REPOSITORY_OWNER` and `GH_TOKEN`. The `justfile` does not load `.env`, so a bare `just update-readme-stats` fails with `KeyError: 'GITHUB_REPOSITORY_OWNER'` (or `'GH_TOKEN'` when only the owner is set) before any network call or write. `verify.sh` sources `$REPO/.env` silently when `GH_TOKEN` is not already in the environment, so a token exported in the shell wins over `.env`. Never echo the token, never `set -x`, never dump the environment. `.env` holds a real secret.

## Doctor

Read-only. Run first, and again whenever anything looks off:

```bash
.claude/skills/verify-pivoshenko/verify.sh doctor
```

Checks, in order: repo revision and dirty count, `.venv/bin/python` exists, venv in sync with `uv.lock` (`uv sync --locked --check`, no writes), both env vars set (prints the token length only), one `GET https://api.github.com/user` returns 200 and its login, all six README markers present exactly once. Ends with `DOCTOR OK` or `DOCTOR FAILED`, exit code to match.

- `FAIL token: ... HTTP 401` means the token is expired or revoked. Do not drive. Ask the user for a fresh token in `.env` or exported in the shell
- `WARN token: token user X differs from GITHUB_REPOSITORY_OWNER` is fine: stats are fetched for the owner regardless
- `FAIL venv` means run `launch`. `FAIL markers` means `README.md` is broken and the script would silently skip that region

## Drive

```bash
.claude/skills/verify-pivoshenko/verify.sh drive readme-stats
```

What it does:

1. Creates `RUN_ID` (`<UTC timestamp>-<pid>`), the evidence dir `.verify/<run-id>/` and a scratch dir `${TMPDIR}/verify-pivoshenko.<run-id>.XXXXXX`
2. Records the repo's `git status --porcelain` and the `README.md` sha256, copies `README.md` into scratch
3. Runs `cd <scratch> && .venv/bin/python scripts/update_readme_stats.py`, the same script and venv `just update-readme-stats` uses (the recipe goes through `uv run`), but with cwd in scratch so its relative `README.md` write lands there
4. Captures stdout, stderr (loguru logs go to stderr), exit code, before and after README, and a unified diff
5. Asserts the result and prints one `PASS`, `FAIL` or `SKIP` line per assertion, then `DRIVE OK` or `DRIVE FAILED`. Content assertions are `SKIP` when the script exits non-zero, since the scratch copy is then unchanged and would pass vacuously

Assertions check shape, not values. A local PAT and the Actions `GITHUB_TOKEN` see different private and restricted counts, so the numbers never have to match the committed README:

- Exit code 0 and `README updated successfully` on stderr
- STATS has `## Stats` and the Stars, Commits, Pull Requests and Issues lines, each `**<n>[.d][k|M]**`
- NOTABLE has `## Notable Contributions` and 1-10 `- [owner/repo](https://github.com/owner/repo) <star> <n>` lines, or `*No notable contributions found.*`
- UPDATED is `*Updated: <today in UTC>*`
- Everything outside the marker regions is byte-identical
- The repo's own `README.md` sha and `git status` are unchanged
- The token string appears nowhere in the evidence dir

Run time is dominated by one GraphQL call per year since account creation plus up to 5 pages of merged PRs. A local drive takes about 7 seconds, the Actions run about 5.

## Evidence

Each run leaves `.verify/<run-id>/` in the repo. `.verify/` holds a `.gitignore` of `*`, so it never shows in `git status` and never gets committed.

| File | Content |
| --- | --- |
| `command.txt` | The exact command and cwd |
| `stdout.txt`, `stderr.txt`, `exit_code.txt` | Raw process output. The loguru progress and counts are in `stderr.txt` |
| `README.before.md`, `README.after.md`, `readme.diff` | The action and the resulting state |
| `git_status_before.txt`, `git_status_after.txt`, `repo_readme_sha_*.txt` | Proof the real repo was not touched |
| `result.txt` | The assertion lines and the verdict |
| `scratch_path.txt` | Where the scratch copy lived, used by `cleanup` |

Proof standards:

- Exercise the real script with real network calls. Never patch `httpx`, never import the module and call `render_*` directly, never present `just test` as a run. Unit tests are mocks over the same functions, which is exactly what this skill exists to go beyond
- Report the action and the result together: `readme.diff` plus the stderr counts, not just `DRIVE OK`
- The side effect is the README write. It is proven by `README.after.md`, and the absence of a side effect on the real repo is proven by the sha and status files
- The drive is not a dry run. It is the full script, made safe only by cwd. Nothing else is skipped

## Cleanup

```bash
.claude/skills/verify-pivoshenko/verify.sh cleanup <run-id>   # one run's scratch dir
.claude/skills/verify-pivoshenko/verify.sh cleanup --all      # every verify-pivoshenko.* scratch dir
```

Removes only directories under `${TMPDIR}` with the `verify-pivoshenko.` prefix. There are no processes to kill: the script exits on its own. `.verify/<run-id>/` is never removed by cleanup. Delete old runs by hand with `rm -rf .verify/<run-id>` when the user no longer needs them.

## Gotchas

- Do not run `just update-readme-stats` or `uv run python scripts/update_readme_stats.py` from the repo root to "check quickly": it rewrites the real `README.md`, and the next scheduled run would then commit whatever it fetched
- Do not run `just lint` as a check. Ruff is configured with `fix = true` and rewrites files. Use `uv run ruff check --no-fix .` and `uv run ty check .`
- A missing marker is not an error in the script: `re.sub` simply matches nothing and that region stays stale with exit code 0. The drive catches it through the region assertions, `doctor` catches it up front
- A GraphQL error raises `RuntimeError: GraphQL errors: ...` on stderr with a non-zero exit. A rate limit shows up the same way. Check `rate remaining` in `doctor` output
- `gh` also honours an exported `GH_TOKEN`, so exporting one for `verify.sh` silently switches every `gh` recipe in `features/` to that token's identity. Run `gh` recipes in a shell without it, or check `gh auth status` first
- The UPDATED assertion uses the UTC date at assertion time. A run straddling UTC midnight can fail it spuriously. Rerun

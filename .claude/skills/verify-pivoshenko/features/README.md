# Pivoshenko Verification Map

This directory is the maintained source for verifying the user-facing behavior of the pivoshenko profile repo: the README GitHub renders on the profile page and the scripts that keep it current. Read this index before driving anything, then use the matching feature file as the recipe.

## Baseline Preconditions

- Run every command from the repo root
- `.claude/skills/verify-pivoshenko/verify.sh launch` has synced `.venv` from `uv.lock`
- `GITHUB_REPOSITORY_OWNER` and a valid `GH_TOKEN` are exported in the shell or present in `.env`
- `.claude/skills/verify-pivoshenko/verify.sh doctor` prints `DOCTOR OK`
- The real `README.md` is never the write target. Every drive writes to a scratch copy

## Driving Conventions

- Run drives through `.claude/skills/verify-pivoshenko/verify.sh`. It is the only sanctioned way to execute a script for verification
- Treat every command as literal. Keep quoted strings and flags unchanged
- Never print `GH_TOKEN`, never `set -x`, never paste `.env` into output
- Read-only GitHub observation uses `gh` with GET-only subcommands (`gh run list`, `gh run view`, `gh api` without `-X`/`-f`)
- Anything that writes to GitHub (a PATCH, a workflow dispatch, a push) needs the user's explicit go-ahead for that specific run

## Proof and Skip Reporting

- Capture the action and the resulting state: `command.txt`, `stderr.txt` and `readme.diff`, not only `result.txt`
- CLI proof includes the command, stdout, stderr and exit code
- Prove the real repo was not touched with the before and after `git status` and `README.md` sha
- Record the feature ID and entry point with every claim
- Report an entry point that was not driven, with the reason. Do not report it as verified through a different entry point
- `just test` passing is test evidence, not a verification run. Say which one you have

## Feature Entry Contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections in this order:

1. `Sub-features` lists short IDs with one line for each behavior
2. `How to get to it (user POV)` lists every user entry point
3. `Driving it with verify.sh` starts with `Preconditions:` and uses labeled bullets that pair each user action with an exact command and observable result
4. `Gotchas` lists traps that can waste or invalidate a verification run

## Features

- [Refresh README stats](./update-readme-stats.md) covers the STATS, NOTABLE and UPDATED regions, prose preservation, and the local entry points
- [Scheduled README refresh](./scheduled-readme-refresh.md) covers the weekly Actions run that commits the refreshed README to `main`, observed read-only
- [Set repository policies](./set-repository-policies.md) covers the account-wide settings script, which is never driven live and is always reported as not verified

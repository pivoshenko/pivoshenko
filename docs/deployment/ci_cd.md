# CI/CD

This file owns the GitHub Actions workflows in `.github/workflows`: their triggers, jobs, runners, and the token they use. Local commands, the [`just`](https://github.com/casey/just) recipes, and the pull request gate live in [`CONTRIBUTING.md`](../../CONTRIBUTING.md).

## Workflows

| Workflow                | File                                             | Trigger                                                 |
| ----------------------- | ------------------------------------------------ | ------------------------------------------------------- |
| CI                      | `.github/workflows/ci.yaml`                      | Push to `main`, pull requests, `workflow_dispatch`      |
| Set Repository Policies | `.github/workflows/set-repository-policies.yaml` | `workflow_dispatch`                                     |
| Update README Stats     | `.github/workflows/update-readme-stats.yaml`     | Weekly cron (Mondays at 10:00 UTC), `workflow_dispatch` |

## CI

CI runs three jobs, all on `ubuntu-26.04-arm`:

- `ci` installs the dependencies with [uv](https://docs.astral.sh/uv) on Python 3.15, lints the project with `just lint`, runs the uv dependency audit, then runs the [pytest](https://github.com/pytest-dev/pytest) suite with `just test`
- `ci-leaks` scans the full git history for leaked secrets with [betterleaks](https://github.com/betterleaks/betterleaks) (`just audit-leaks`)
- `ci-workflows` audits the workflows with [zizmor](https://github.com/zizmorcore/zizmor)

## Set Repository Policies

A single `set-repository-policies` job on `ubuntu-latest` installs the dependencies with uv on Python 3.15, then applies the standard settings across every repository on the account with `just set-repository-policies`. It runs with the Actions `GH_TOKEN`.

## Update README Stats

A single `update-stats` job on `ubuntu-latest` installs the dependencies with uv on Python 3.15, then installs `librsvg2-bin` and the JetBrains Mono Nerd Font from a pinned nerd-fonts release. It refreshes the stats section of `README.md` and the social preview card in `assets/` with `just update-readme-stats`, using the Actions `GH_TOKEN`. When the result changed, the job commits it and pushes the commit.

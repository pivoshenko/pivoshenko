# Contributing

- [Contributing](#contributing)
  - [Reporting Bugs](#reporting-bugs)
    - [How to Submit a Bug Report](#how-to-submit-a-bug-report)
  - [Suggesting Enhancements](#suggesting-enhancements)
    - [How to Submit an Enhancement](#how-to-submit-an-enhancement)
  - [Code Contributions](#code-contributions)
    - [Local Development](#local-development)
    - [CI/CD](#cicd)
    - [Branches](#branches)
    - [Commits](#commits)
    - [Pull Requests](#pull-requests)

Thank you for taking the time to contribute.

These guidelines are intended to make contributions consistent and easy to review across repositories. They are guidance, not hard instructions, and maintainers may adapt them when needed.

## Reporting Bugs

Before creating a bug report, search existing issues to avoid duplicates.

When opening a bug report, include enough context for someone else to reproduce the issue and understand the impact.

> [!NOTE]
> If you find a closed issue that looks similar, open a new issue and link the previous one.

### How to Submit a Bug Report

Open a bug report and provide the following:

- A clear, descriptive title
- Reproduction steps (minimal and reliable if possible)
- Current behavior and expected behavior
- Relevant environment details (for example OS, runtime, browser, framework versions)
- Logs, stack traces, screenshots, or recordings when useful

If the issue is intermittent, describe how often it happens and known triggers.
If the issue appeared after a change, mention the last known working version or commit if available.

## Suggesting Enhancements

Before submitting an enhancement, check whether a similar request already exists.

Enhancement requests can include new features, changes to existing behavior, usability improvements, or performance improvements.

### How to Submit an Enhancement

Open a feature request and provide the following:

- A clear problem statement
- The proposed solution
- Alternatives considered or current workarounds
- Expected impact (who benefits and how)

Concrete examples, API sketches, UI mockups, or references are helpful when relevant.

## Code Contributions

### Local Development

This project is Python (3.15) managed with [`uv`](https://github.com/astral-sh/uv), with [`just`](https://github.com/casey/just) as its task runner. Run `just --list` for the full set; these are the ones you need day to day:

| Command                        | What it does                                                                                                                                                |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `just install`                 | Installs every dependency group and extra into the project environment                                                                                      |
| `just format`                  | Rewrites the Python sources in place: applies Ruff's autofixes, including its pyupgrade rules for Python 3.15+, and formatting                              |
| `just lint`                    | Lints the Python sources with Ruff and type-checks them with ty                                                                                             |
| `just audit`                   | Scans the git history for leaked secrets with betterleaks, audits the workflows with zizmor, then checks the dependencies for known vulnerabilities with uv |
| `just audit-leaks`             | Scans the git history for leaked secrets with betterleaks                                                                                                   |
| `just audit-workflows`         | Audits `.github/workflows` for security issues with zizmor                                                                                                  |
| `just test`                    | Runs the pytest suite in `tests/` with coverage over `scripts/`                                                                                             |
| `just check`                   | Runs `lint`, `audit`, then `test`                                                                                                                           |
| `just refresh`                 | Runs `install`, `update`, `format`, then `check`                                                                                                            |
| `just update`                  | Re-pins the workflow actions, upgrades the lockfile to the newest allowed versions, then re-syncs the pins with uv-upsync                                   |
| `just update-readme-stats`     | Refreshes the stats in `README.md` and the social preview card (SVG and PNG) via `scripts/update_readme_stats.py` (needs `GH_TOKEN`, and `rsvg-convert`)    |
| `just set-repository-policies` | Applies the standard settings across every repository on the account via `scripts/set_repository_policies.py` (needs `GH_TOKEN`)                            |

1. Fork the repository and clone your fork locally
2. Create a branch following the [branch naming convention](#branches)
3. Make your changes, then run `just check` and confirm it passes before opening a pull request

> [!IMPORTANT]
> Behavioral code changes should include or update tests.

### CI/CD

Workflows live in `.github/workflows`:

| Workflow | Trigger | What it does |
| --- | --- | --- |
| CI | Push to `main`, pull requests, `workflow_dispatch` | `ci` runs on `ubuntu-26.04-arm`; installs the dependencies with uv on Python 3.15, then lints the project, runs the uv dependency audit and runs the pytest suite with `just test`; `ci-leaks` runs on `ubuntu-26.04-arm` and scans the full git history for leaked secrets with betterleaks (`just audit-leaks`); `ci-workflows` also runs on `ubuntu-26.04-arm` and audits the workflows with zizmor |
| Set Repository Policies | `workflow_dispatch` | Single `set-repository-policies` job on `ubuntu-latest`; installs the dependencies with uv on Python 3.15, then applies the standard settings across every repository on the account using the Actions `GH_TOKEN` |
| Update README Stats | Weekly cron (Mondays at 10:00 UTC), `workflow_dispatch` | Single `update-stats` job on `ubuntu-latest`; installs the dependencies with uv on Python 3.15, plus `librsvg2-bin` and the JetBrains Mono Nerd Font from a pinned nerd-fonts release, refreshes the stats section of `README.md` and the social preview card in `assets/` using the Actions `GH_TOKEN`, then commits and pushes the result when it changed |

CI must be green before a pull request is merged.

### Branches

Branch names follow the pattern `<type>/<short-description>` using the same type prefixes as commits.
The description should be lowercase kebab-case, brief, and specific enough to identify the change at a glance.

Examples:

```
feat/github-token-refresh
fix/private-repo-archive-auth
docs/update-sync-flow-diagram
refactor/mcps-schema-alignment
```

A branch covering multiple unrelated changes should be split. One concern per branch makes review and bisect much easier.

### Commits

Use clear, focused commits with descriptive messages.

This project follows [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).

**Format**

```
<type>(<scope>): <subject>

[optional body]
```

- **type** - one of the prefixes from the table below
- **scope** - the module, command, or area being changed (e.g. `sync`, `mcps`, `github`, `landing`, `config`); omit when the change is cross-cutting
- **subject** - imperative mood, lowercase, no trailing period, 72 characters or fewer
- **body** - optional; use it to explain *why*, not *what*; wrap at 72 characters

**Type prefixes**

| Prefix     | When to use                                                                                             |
| ---------- | ------------------------------------------------------------------------------------------------------- |
| `feat`     | A new feature or user-facing capability                                                                 |
| `fix`      | A bug fix that corrects incorrect behavior                                                              |
| `docs`     | Changes to documentation only (README, comments, guides)                                                |
| `refactor` | Code restructuring that does not change external behavior (renaming, extracting functions, simplifying) |
| `test`     | Adding, updating, or fixing tests without changing production code                                      |
| `chore`    | Maintenance tasks that don't affect source code or tests (dependency bumps, config tweaks, .gitignore)  |
| `ci`       | Changes to CI/CD configuration and scripts (GitHub Actions, workflows, pipelines)                       |
| `build`    | Changes to the build system or external dependencies (Cargo.toml, build scripts, Makefile)              |
| `perf`     | A code change that improves performance without altering functionality                                  |
| `style`    | Formatting-only changes (whitespace, semicolons, linting) with no logic changes                         |
| `design`   | Changes to visual or UI design assets and layout                                                        |
| `revert`   | Reverts a previous commit (reference the reverted commit hash in the body)                              |

**Examples**

```
feat(sync): support skills source sub-directory selection
fix(github): url-encode git refs in API tarball endpoint
refactor(mcps): align mcps[] schema with skills[]
docs(config): document browser URL auto-rewriting for --config
```

### Pull Requests

- Fill out the pull request template completely
- Keep the pull request focused and scoped to one change set
- Ensure tests and checks pass before requesting review
- Update documentation when behavior or interfaces change
- Respond to review feedback and keep the branch up to date with the target branch

Maintainers may ask for changes, additional tests, or scope adjustments before merging.

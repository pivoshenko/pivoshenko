# Scheduled README Refresh

Every Monday at 10:00 UTC the `Update README Stats` workflow runs `just update-readme-stats` with the Actions `GITHUB_TOKEN` and, when the README changed, pushes a `chore: update README stats` commit to `main` as `github-actions[bot]`. The profile page shows the new numbers once that commit lands.

## Sub-features

- `schedule` runs the workflow from cron `0 10 * * 1`
- `dispatch` runs it on demand through `workflow_dispatch`
- `commit-on-change` commits and pushes `README.md` only when the refresh changed it, and exits 0 without a commit otherwise

## How to get to it (user POV)

- Wait for the Monday 10:00 UTC schedule
- Choose `Run workflow` on the `Update README Stats` page under the repo's Actions tab
- Run `gh workflow run update-readme-stats.yaml`

## Driving it with verify.sh

Preconditions:

- `gh auth status` shows a logged-in account with read access to `pivoshenko/pivoshenko`
- The local `main` is fetched: `git fetch origin main`

`verify.sh` does not drive this feature. Every step below is a read-only observation with `gh` and `git`.

- **Latest runs.** List recent runs. Run `gh run list --workflow update-readme-stats.yaml --limit 5`. The newest scheduled run has status `completed` and conclusion `success`
- **Run detail.** Inspect the newest run. Run `gh run view <run-id> --log | grep -E "Stars:|Commits:|PRs:|notable contributions|README updated successfully"`. The log has the four count lines and the `SUCCESS` line, wrapped in ANSI color codes
- **Commit landed.** Find the bot commit. Run `git log origin/main --author="github-actions\[bot\]" --format="%h %ad %s" --date=short -n 3`. The newest commit is `chore: update README stats` dated the same day as the run, unless the run found nothing to change
- **Rendered state.** Read the generated date on `main`. Run `git show origin/main:README.md | sed -n "/UPDATED:START/,/UPDATED:END/p"`. The date matches the run's date
- **Proof.** Report the run URL from `gh run view <run-id> --json url -q .url`, the log lines and the commit hash. Save them under `.verify/<run-id>-scheduled/` if a durable copy is needed

## Gotchas

- `gh workflow run update-readme-stats.yaml` pushes a commit to `main`. It is outward-facing and needs the user's explicit go-ahead for that run, even when a refresh "would be harmless"
- A run that concludes `success` without a new commit is correct when the numbers and the date were unchanged, which only happens when it reruns on the same UTC day
- The Actions token identity and the commit-and-push step are never exercised by the local drive. Only an observed workflow run proves them
- The workflow pins `actions/checkout`, `setup-just` and `setup-uv` by tag. A failed run after a dependency bump in the repo may be the runner setup, not the script. Read the failing step name before blaming `update_readme_stats.py`
- The cron says 10:00 UTC but GitHub queues scheduled runs: observed Monday runs started between about 20:00 and 23:30 UTC. Judge "missed" only after the Monday UTC day has ended
- `gh run view --log` prints loguru's colored output. Grep for the plain words, never for a full formatted line

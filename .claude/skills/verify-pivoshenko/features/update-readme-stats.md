# Refresh README Stats

Refreshing the README fetches the owner's account numbers from GitHub and rewrites three generated regions of `README.md`: a Stats list, a Notable Contributions list of merged PRs into popular repos the owner does not own, and an Updated date. The hand-written prose around them stays exactly as it was.

## Sub-features

- `stats-region` rewrites `<!-- STATS:START -->...<!-- STATS:END -->` with Stars, Commits, Pull Requests and Issues, formatted as `694`, `18.8k` or `1.2M`
- `notable-region` rewrites `<!-- NOTABLE:START -->...<!-- NOTABLE:END -->` with up to 10 repos of 100+ stars, sorted by stars, or `*No notable contributions found.*`
- `updated-region` rewrites `<!-- UPDATED:START -->...<!-- UPDATED:END -->` with `*Updated: YYYY-MM-DD*` in UTC
- `prose-preserved` leaves every byte outside the three regions unchanged
- `missing-marker` leaves a region stale, with exit code 0, when either of its markers is absent. Not driven, see Gotchas

## How to get to it (user POV)

- Run `just update-readme-stats` from the repo root with `GH_TOKEN` exported. Writes the real `README.md`
- Run `uv run python scripts/update_readme_stats.py` from the repo root. Same command the recipe runs, same write target
- The weekly Actions workflow runs the same recipe and commits the result. See [Scheduled README refresh](./scheduled-readme-refresh.md)

## Driving it with verify.sh

Preconditions:

- `verify.sh doctor` prints `DOCTOR OK`, including `token: HTTP 200`
- All six markers are present once in the repo's `README.md` (doctor checks this)

- **Refresh into scratch.** Run `.claude/skills/verify-pivoshenko/verify.sh drive readme-stats`. It runs the script with cwd set to a scratch dir holding a copy of `README.md`. The final line is `DRIVE OK` and the output names `run-id`, `evidence` and `scratch`
- **Stats region.** Read `.verify/<run-id>/result.txt`. The `STATS heading` and the four `STATS ... line` assertions are `PASS`. `stderr.txt` logs `Stars: <n>`, `Commits: <n>` and `PRs: <n>, Issues: <n>`, and `README.after.md` shows the same values formatted
- **Notable region.** `NOTABLE heading`, `NOTABLE has 1-10 linked repos or the empty line` and `NOTABLE entries are well formed` are `PASS`. `stderr.txt` logs `Found <n> notable contributions` matching the line count in `README.after.md`
- **Updated region.** `UPDATED is today (UTC)` is `PASS`, and `readme.diff` shows the date line changed unless the README was already refreshed today
- **Prose preserved.** `prose outside markers unchanged` is `PASS`, and every hunk in `readme.diff` lies between a `START` and its `END` marker
- **Real repo untouched.** `repo README.md untouched` and `repo git status unchanged` are `PASS`, and `git status --short` in the repo shows nothing new
- **Proof.** Report `command.txt`, `stderr.txt`, `readme.diff` and `result.txt` from `.verify/<run-id>/`. Then run `.claude/skills/verify-pivoshenko/verify.sh cleanup <run-id>` and confirm `.verify/<run-id>/` still exists

## Gotchas

- `just update-readme-stats` and the bare `uv run` command are not driven by `verify.sh` because both write the repo's own `README.md`. They run the same script in the same venv, so the scratch drive covers their behavior, but report them as not driven directly
- The justfile does not load `.env`. Without an exported `GH_TOKEN` both local entry points die with `KeyError: 'GITHUB_REPOSITORY_OWNER'` (or `'GH_TOKEN'` when only the owner is set) before any network call
- Numbers differ by token. A local PAT counts private and restricted contributions differently from the Actions `GITHUB_TOKEN`. Never assert against the committed values
- `missing-marker` is not driven: `verify.sh` asserts all three regions, so it has no fixture without a marker. Report it as not verified. The behavior follows from `re.sub` matching nothing, and `doctor` guards the real README against it. Never delete a marker in the real README to test it
- Notable contributions only scan the 500 most recent merged PRs (`NOTABLE_MAX_PAGES` of 100). An older PR into a popular repo not appearing is expected, not a bug

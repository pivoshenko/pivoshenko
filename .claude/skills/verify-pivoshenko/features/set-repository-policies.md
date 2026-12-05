# Set Repository Policies

Setting repository policies applies account-wide settings: on each non-fork, non-archived repository it disables wiki, projects and discussions and allows only rebase merges, and it renames each fork to `fork-<name>` unless it already has that prefix. The effect is visible in each repository's settings page and in changed fork URLs.

## Sub-features

- `disable-features` sets `has_wiki`, `has_projects` and `has_discussions` to false
- `rebase-only` sets `allow_merge_commit` and `allow_squash_merge` to false and `allow_rebase_merge` to true
- `fork-rename` renames a fork to `fork-<name>` and logs a skip warning for one already prefixed

## How to get to it (user POV)

- Run `just set-repository-policies` with `GH_TOKEN` exported
- Choose `Run workflow` on the `Set Repository Policies` page under the repo's Actions tab (`workflow_dispatch` only)

## Driving it with verify.sh

Preconditions:

- `gh auth status` shows the account that owns the token the script would use, and no `GH_TOKEN` is exported in this shell

`verify.sh` has no command for this feature, on purpose. The live path is never driven by this skill. The feature is always reported as `not verified: live run forbidden by AGENTS.md`, with the read-only previews below as context.

- **Preview scope, read-only.** List what the script would see. Run `gh api /user/repos --jq '.[] | [.full_name, .fork, .archived] | @tsv'`. For the same token identity this is the same first page the script reads, with no pagination. Any `full_name` whose owner is not `GITHUB_REPOSITORY_OWNER` would make the script abort mid-run with a 404
- **Preview current settings, read-only.** For one listed repo, run `gh api /repos/<owner>/<name> --jq '{has_wiki, has_projects, has_discussions, allow_merge_commit, allow_squash_merge, allow_rebase_merge}'`. Record it as the before state

## Gotchas

- `just test` covers the policy functions with a mocked client. It is test evidence, not proof of the live path, and must not be reported as verifying this feature
- `/user/repos` is called without `per_page` or pagination, so only GitHub's default first page of repositories is ever touched. "Applied to every repository" is not a claim the script can support
- A collaborator or org repository in that page is PATCHed at `/repos/<owner>/<name>` and returns 404, which `raise_for_status()` turns into an abort with some repositories already changed
- Importing `set_repository_policies` builds its client from `GH_TOKEN` at import time. Never import it from a verification script with a real token in the environment

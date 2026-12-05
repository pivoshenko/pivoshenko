#!/usr/bin/env bash
# Verification harness for the pivoshenko profile repo
# Drives only scripts/update_readme_stats.py, never scripts/set_repository_policies.py
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
PY="$REPO/.venv/bin/python"
EVIDENCE_ROOT="$REPO/.verify"
SCRATCH_PREFIX="${TMPDIR:-/tmp}"
SCRATCH_PREFIX="${SCRATCH_PREFIX%/}/verify-pivoshenko"

usage() {
  cat <<EOF
Usage: $0 <command>

  launch                 Sync the project venv from uv.lock (just install)
  doctor                 Read-only check: venv, env vars, token, README markers
  drive readme-stats     Run update_readme_stats.py against a scratch README copy and assert the result
  cleanup <run-id>|--all Remove scratch dirs this harness created; evidence in .verify/ is kept
EOF
}

# Exports GITHUB_REPOSITORY_OWNER and GH_TOKEN from .env without ever printing them
load_env() {
  if [[ -z "${GH_TOKEN:-}" && -f "$REPO/.env" ]]; then
    set -a
    # shellcheck disable=SC1091
    . "$REPO/.env"
    set +a
  fi
}

cmd_launch() {
  (cd "$REPO" && just install)
}

cmd_doctor() {
  local fail=0
  echo "repo:     $REPO"
  echo "revision: $(git -C "$REPO" rev-parse --short HEAD) ($(git -C "$REPO" status --porcelain | wc -l | tr -d ' ') dirty paths)"

  if [[ -x "$PY" ]]; then
    echo "python:   $("$PY" --version)"
  else
    echo "FAIL python: $PY missing, run '$0 launch'"
    fail=1
  fi

  if (cd "$REPO" && uv sync --all-groups --all-extras --locked --check >/dev/null 2>&1); then
    echo "venv:     in sync with uv.lock"
  else
    echo "FAIL venv: out of sync with uv.lock, run '$0 launch'"
    fail=1
  fi

  load_env
  local token="${GH_TOKEN:-}"
  echo "env:      GITHUB_REPOSITORY_OWNER=${GITHUB_REPOSITORY_OWNER:-<unset>} GH_TOKEN length=${#token}"
  if [[ -z "${GITHUB_REPOSITORY_OWNER:-}" || -z "${GH_TOKEN:-}" ]]; then
    echo "FAIL env: both vars must be set, in the shell or in $REPO/.env (see .env.example)"
    fail=1
  elif [[ -x "$PY" ]]; then
    # One authenticated GET, same base URL and auth header as the script
    if ! "$PY" - <<'PYEOF'; then
import os, sys, httpx
r = httpx.get(
    "https://api.github.com/user",
    headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}"},
    timeout=15,
)
login = r.json().get("login") if r.status_code == 200 else None
owner = os.environ["GITHUB_REPOSITORY_OWNER"]
print(f"token:    HTTP {r.status_code}, login={login}, rate remaining={r.headers.get('x-ratelimit-remaining')}")
if r.status_code != 200:
    print("FAIL token: GET /user did not return 200")
    sys.exit(1)
if login.lower() != owner.lower():
    print(f"WARN token: token user {login} differs from GITHUB_REPOSITORY_OWNER {owner}; stats are still fetched for {owner}")
PYEOF
      fail=1
    fi
  fi

  local m n
  for m in STATS NOTABLE UPDATED; do
    for edge in START END; do
      n=$(grep -cF "<!-- $m:$edge -->" "$REPO/README.md" || true)
      if [[ "$n" != 1 ]]; then
        echo "FAIL markers: <!-- $m:$edge --> appears $n times in README.md, expected 1"
        fail=1
      fi
    done
  done
  [[ $fail == 0 ]] && echo "markers:  all six present once"

  if [[ $fail == 0 ]]; then echo "DOCTOR OK"; else echo "DOCTOR FAILED"; fi
  return $fail
}

# Prints README.md with every marker region collapsed, so prose outside markers can be compared
strip_regions() {
  perl -0pe 's/<!-- (\w+):START -->.*?<!-- \1:END -->/<!-- $1 -->/sg' "$1"
}

region() {
  perl -0ne "print \$1 if /<!-- $2:START -->\n(.*?)\n<!-- $2:END -->/s" "$1"
}

cmd_drive_readme_stats() {
  load_env
  local run_id evid scratch rc
  run_id="$(date -u +%Y%m%dT%H%M%SZ)-$$"
  evid="$EVIDENCE_ROOT/$run_id"
  mkdir -p "$evid"
  # Self-ignoring evidence root keeps git status of the repo unchanged
  [[ -f "$EVIDENCE_ROOT/.gitignore" ]] || printf '*\n' >"$EVIDENCE_ROOT/.gitignore"
  scratch="$(mktemp -d "$SCRATCH_PREFIX.$run_id.XXXXXX")"
  echo "$scratch" >"$evid/scratch_path.txt"

  git -C "$REPO" status --porcelain >"$evid/git_status_before.txt"
  shasum -a 256 "$REPO/README.md" | cut -d' ' -f1 >"$evid/repo_readme_sha_before.txt"
  cp "$REPO/README.md" "$scratch/README.md"
  cp "$REPO/README.md" "$evid/README.before.md"

  # The script writes README.md relative to cwd, so cwd is the scratch dir
  echo "\$ cd $scratch && $PY $REPO/scripts/update_readme_stats.py" >"$evid/command.txt"
  set +e
  (cd "$scratch" && "$PY" "$REPO/scripts/update_readme_stats.py") >"$evid/stdout.txt" 2>"$evid/stderr.txt"
  rc=$?
  set -e
  echo "$rc" >"$evid/exit_code.txt"

  cp "$scratch/README.md" "$evid/README.after.md"
  diff -u "$evid/README.before.md" "$evid/README.after.md" >"$evid/readme.diff" || true
  git -C "$REPO" status --porcelain >"$evid/git_status_after.txt"
  shasum -a 256 "$REPO/README.md" | cut -d' ' -f1 >"$evid/repo_readme_sha_after.txt"

  local after="$evid/README.after.md" today stats notable n_notable
  today="$(date -u +%F)"
  stats="$(region "$after" STATS)"
  notable="$(region "$after" NOTABLE)"
  n_notable="$(grep -cE '^- \[' <<<"$notable" || true)"

  local results=() fail=0
  # Content checks are meaningless on an unchanged copy, so they are skipped when the script failed
  check() {
    if [[ "${3:-}" == content && $rc != 0 ]]; then results+=("SKIP $1 (script exited $rc)"); return; fi
    if eval "$2"; then results+=("PASS $1"); else results+=("FAIL $1"); fail=1; fi
  }
  check "exit code is 0" '[[ $rc == 0 ]]'
  check "stderr has success line" 'grep -qF "README updated successfully" "$evid/stderr.txt"'
  check "STATS heading" 'grep -qx "## Stats" <<<"$stats"' content
  check "STATS Stars line" 'grep -qE "^- .+ Stars: \*\*[0-9]+(\.[0-9])?[kM]?\*\*$" <<<"$stats"' content
  check "STATS Commits line" 'grep -qE "^- .+ Commits: \*\*[0-9]+(\.[0-9])?[kM]?\*\*$" <<<"$stats"' content
  check "STATS Pull Requests line" 'grep -qE "^- .+ Pull Requests: \*\*[0-9]+(\.[0-9])?[kM]?\*\*$" <<<"$stats"' content
  check "STATS Issues line" 'grep -qE "^- .+ Issues: \*\*[0-9]+(\.[0-9])?[kM]?\*\*$" <<<"$stats"' content
  check "NOTABLE heading" 'grep -qx "## Notable Contributions" <<<"$notable"' content
  check "NOTABLE has 1-10 linked repos or the empty line" \
    '(( n_notable >= 1 && n_notable <= 10 )) || grep -qxF "*No notable contributions found.*" <<<"$notable"' content
  check "NOTABLE entries are well formed" \
    '! grep -E "^- \[" <<<"$notable" | grep -vqE "^- \[[^/]+/[^]]+\]\(https://github\.com/[^)]+\) .+ [0-9]+(\.[0-9])?[kM]?$"' content
  check "UPDATED is today (UTC)" '[[ "$(region "$after" UPDATED)" == "*Updated: $today*" ]]' content
  check "prose outside markers unchanged" 'diff -q <(strip_regions "$evid/README.before.md") <(strip_regions "$after") >/dev/null'
  check "repo README.md untouched" 'diff -q "$evid/repo_readme_sha_before.txt" "$evid/repo_readme_sha_after.txt" >/dev/null'
  check "repo git status unchanged" 'diff -q "$evid/git_status_before.txt" "$evid/git_status_after.txt" >/dev/null'
  # printf is a builtin, so the token never reaches a process argv
  check "token absent from evidence" '[[ -z "${GH_TOKEN:-}" ]] || ! grep -rqF -f <(printf "%s\n" "$GH_TOKEN") "$evid"'

  printf '%s\n' "${results[@]}" | tee "$evid/result.txt"
  echo "run-id:   $run_id"
  echo "evidence: $evid"
  echo "scratch:  $scratch"
  if [[ $fail == 0 ]]; then echo "DRIVE OK" | tee -a "$evid/result.txt"; else echo "DRIVE FAILED" | tee -a "$evid/result.txt"; fi
  return $fail
}

cmd_cleanup() {
  local target="${1:-}" d
  if [[ "$target" == "--all" ]]; then
    for d in "$SCRATCH_PREFIX".*; do
      [[ -d "$d" ]] && rm -rf "$d" && echo "removed $d"
    done
  elif [[ -n "$target" && -f "$EVIDENCE_ROOT/$target/scratch_path.txt" ]]; then
    d="$(cat "$EVIDENCE_ROOT/$target/scratch_path.txt")"
    # Only ever delete a dir carrying this harness's prefix
    [[ "$d" == "$SCRATCH_PREFIX".* && -d "$d" ]] && rm -rf "$d" && echo "removed $d"
  else
    usage
    return 1
  fi
  echo "evidence kept in $EVIDENCE_ROOT"
}

case "${1:-}" in
  launch) cmd_launch ;;
  doctor) cmd_doctor ;;
  drive)
    case "${2:-}" in
      readme-stats) cmd_drive_readme_stats ;;
      *) usage; exit 1 ;;
    esac
    ;;
  cleanup) cmd_cleanup "${2:-}" ;;
  *) usage; exit 1 ;;
esac

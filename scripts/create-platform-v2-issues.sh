#!/usr/bin/env bash
# Create the seven Platform v2 issues (and the milestone) on GitHub.
#
# Reads the body of each issue from docs/platform-v2/0N-*.md and the title
# from the first markdown heading of that same file. Idempotent: re-running
# skips the milestone if it already exists and skips any issue whose title
# is already open on the repo.
#
# Requirements:
#   - gh CLI authenticated (`gh auth login`)
#   - jq
#   - Run from anywhere; the script resolves paths relative to the repo root.
#
# Usage:
#   ./scripts/create-platform-v2-issues.sh [--repo owner/name] [--dry-run]
#
# Defaults to the repo detected by `gh repo view`.

set -euo pipefail

REPO=""
DRY_RUN=0
MILESTONE_TITLE="Platform v2"
MILESTONE_DESC="Seven cross-cutting initiatives that together make up the \"sistema novo\" follow-up to the Phase 1 dashboard work. See docs/platform-v2/README.md."

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)    REPO="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help)
      sed -n '2,18p' "$0"
      exit 0
      ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

command -v gh >/dev/null || { echo "gh CLI is required" >&2; exit 1; }
command -v jq >/dev/null || { echo "jq is required"     >&2; exit 1; }

# Locate repo root + docs.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
DOCS_DIR="$REPO_ROOT/docs/platform-v2"

[[ -d "$DOCS_DIR" ]] || { echo "Missing $DOCS_DIR" >&2; exit 1; }

if [[ -z "$REPO" ]]; then
  REPO="$(gh repo view --json nameWithOwner -q .nameWithOwner)"
fi
echo "Target repo: $REPO"

run() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

# --- Milestone -------------------------------------------------------------
echo
echo "==> Ensuring milestone '$MILESTONE_TITLE' exists"
existing_ms="$(gh api "repos/$REPO/milestones?state=all" \
  --jq ".[] | select(.title == \"$MILESTONE_TITLE\") | .number" || true)"

if [[ -n "$existing_ms" ]]; then
  MILESTONE_NUMBER="$existing_ms"
  echo "    already exists (#$MILESTONE_NUMBER)"
else
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] gh api repos/$REPO/milestones -f title=... -f description=..."
    MILESTONE_NUMBER="DRY"
  else
    MILESTONE_NUMBER="$(gh api "repos/$REPO/milestones" \
      -f title="$MILESTONE_TITLE" \
      -f description="$MILESTONE_DESC" \
      --jq .number)"
    echo "    created (#$MILESTONE_NUMBER)"
  fi
fi

# --- Labels ----------------------------------------------------------------
ensure_label() {
  local name="$1" color="$2" desc="$3"
  local existing
  existing="$(gh label list --repo "$REPO" --limit 200 --json name -q '.[].name' 2>/dev/null || true)"
  if grep -Fxq "$name" <<<"$existing"; then
    return
  fi
  run gh label create "$name" --repo "$REPO" --color "$color" --description "$desc"
}

echo
echo "==> Ensuring labels exist"
ensure_label "platform-v2" "5319e7" "Platform v2 initiative"
ensure_label "backend"     "1d76db" "Backend (FastAPI) work"
ensure_label "frontend"    "0e8a16" "Frontend (dashboard) work"
ensure_label "infra"       "fbca04" "Infra / tooling work"

# --- Issues ----------------------------------------------------------------
# label_for FILE -> echoes extra labels (besides platform-v2)
label_for() {
  case "$(basename "$1")" in
    01-overview-v2.md)            echo "frontend,backend" ;;
    02-async-preaggregation.md)   echo "backend,infra" ;;
    03-ai-cost-instrumentation.md) echo "backend" ;;
    04-theming.md)                echo "frontend" ;;
    05-openapi-typegen.md)        echo "frontend,infra" ;;
    06-mobile-responsive.md)      echo "frontend" ;;
    07-i18n.md)                   echo "frontend,backend" ;;
    *)                            echo "" ;;
  esac
}

echo
echo "==> Creating issues"
shopt -s nullglob
mapfile -t FILES < <(printf '%s\n' "$DOCS_DIR"/0[1-7]-*.md | sort)

if [[ "${#FILES[@]}" -ne 7 ]]; then
  echo "Expected 7 spec files, found ${#FILES[@]}" >&2
  exit 1
fi

# Cache existing open titles once.
existing_titles="$(gh issue list --repo "$REPO" --state open --limit 500 \
  --json title -q '.[].title' 2>/dev/null || true)"

for file in "${FILES[@]}"; do
  raw_title="$(head -n 1 "$file" | sed -E 's/^#\s*//')"
  # Strip the leading "#N — " so the GH title doesn't collide with issue numbers.
  title="$(echo "$raw_title" | sed -E 's/^#?[0-9]+\s*[—-]\s*//')"

  if grep -Fxq "$title" <<<"$existing_titles"; then
    echo "  - skip (already open): $title"
    continue
  fi

  body_file="$file"
  extra_labels="$(label_for "$file")"
  labels="platform-v2"
  [[ -n "$extra_labels" ]] && labels="$labels,$extra_labels"

  echo "  + create: $title  [labels: $labels]"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "    [dry-run] gh issue create --repo $REPO --title '$title' --body-file $body_file --label $labels --milestone '$MILESTONE_TITLE'"
  else
    gh issue create \
      --repo "$REPO" \
      --title "$title" \
      --body-file "$body_file" \
      --label "$labels" \
      --milestone "$MILESTONE_TITLE" >/dev/null
  fi
done

echo
echo "Done."

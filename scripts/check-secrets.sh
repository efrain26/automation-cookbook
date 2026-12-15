#!/usr/bin/env bash
# Blocks commits that contain secrets or private data.
#
#   scripts/check-secrets.sh           check staged changes (used by the pre-commit hook)
#   scripts/check-secrets.sh --all     check every tracked and untracked file
#
# Three layers:
#   1. gitleaks (if installed) with .gitleaks.toml
#   2. extra patterns below (forbidden files, absolute home paths, emails, long numeric IDs)
#   3. private denylist at ~/.config/automation-cookbook/denylist.txt (never committed)
set -uo pipefail

cd "$(git rev-parse --show-toplevel)"
MODE="${1:-staged}"
FAIL=0
DENYLIST="${COOKBOOK_DENYLIST:-$HOME/.config/automation-cookbook/denylist.txt}"

if [[ "$MODE" == "--all" ]]; then
  FILES=$(git ls-files --cached --others --exclude-standard)
else
  FILES=$(git diff --cached --name-only --diff-filter=ACMR)
fi
[[ -z "$FILES" ]] && { echo "check-secrets: nothing to check"; exit 0; }

bad() { echo "✗ $1"; FAIL=1; }

# 1. gitleaks
if command -v gitleaks >/dev/null 2>&1; then
  if [[ "$MODE" == "--all" ]]; then
    gitleaks dir . --config .gitleaks.toml --no-banner --redact -v >/tmp/cookbook-gitleaks.log 2>&1 || { cat /tmp/cookbook-gitleaks.log; bad "gitleaks found something"; }
  else
    gitleaks git --staged --config .gitleaks.toml --no-banner --redact -v >/tmp/cookbook-gitleaks.log 2>&1 || { cat /tmp/cookbook-gitleaks.log; bad "gitleaks found something"; }
  fi
else
  echo "! gitleaks not installed (brew install gitleaks). Running the other checks only."
fi

# 2. extra patterns
while IFS= read -r f; do
  [[ -f "$f" ]] || continue
  base=$(basename "$f")
  case "$base" in
    .env|.env.*) [[ "$base" != ".env.example" ]] && bad "$f: env files must not be committed" ;;
    *.pem|*.key|*.p12|*.pfx) bad "$f: key/certificate file" ;;
  esac
  [[ "$f" == scripts/check-secrets.sh ]] && continue
  # .env.example must have empty values
  if [[ "$base" == ".env.example" ]] && grep -nE '^[A-Z0-9_]+=.+' "$f" >/dev/null; then
    bad "$f: .env.example has values; leave them empty"
  fi
  grep -nE '/(Users|home)/[a-z][a-z0-9_-]+/' "$f" | grep -vE '/(Users|home)/(you|your-?user|username|me)/' | sed "s|^|  $f:|" | grep . && bad "$f: absolute path from a real machine"
  grep -noE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' "$f" | grep -vE '@(example\.(com|org)|users\.noreply\.github\.com)|noreply@' | sed "s|^|  $f:|" | grep . && bad "$f: email address"
  grep -noE '\b[0-9]{12,}\b' "$f" | sed "s|^|  $f:|" | grep . && bad "$f: long numeric ID (account/page/app IDs look like this)"
done <<< "$FILES"

# 3. private denylist
if [[ -f "$DENYLIST" ]]; then
  while IFS= read -r word; do
    word="${word%%#*}"; word="$(echo "$word" | xargs)"
    [[ -z "$word" ]] && continue
    while IFS= read -r f; do
      [[ -f "$f" ]] || continue
      grep -qiF -- "$word" "$f" && bad "$f: contains a private word from your denylist"
    done <<< "$FILES"
  done < "$DENYLIST"
else
  echo "! no private denylist at $DENYLIST"
fi

if [[ $FAIL -ne 0 ]]; then
  echo "check-secrets: BLOCKED. Fix the items above (do not bypass with --no-verify)."
  exit 1
fi
echo "check-secrets: ok"

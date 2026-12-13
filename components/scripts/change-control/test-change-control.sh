#!/usr/bin/env bash
# Scenarios of change-control.py in throwaway repositories (acme, billing-api): each builds a small repository, makes
# one change and checks what the report says and its exit code. Usage: bash test-change-control.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/change-control.py"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
fails=0
passes=0

ok() { passes=$((passes + 1)); }
bad() {
  fails=$((fails + 1))
  echo "FAIL [$CASE] $1"
}
has() { if grep -qF -- "$1" <<<"$OUT"; then ok; else bad "missing: $1"; fi; }
hasnt() { if grep -qF -- "$1" <<<"$OUT"; then bad "unexpected: $1"; else ok; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok; else bad "exit $RC, want $1"; fi; }
run() {
  OUT="$(python3 -I "$TOOL" "$R" "$@" 2>&1)"
  RC=$?
}
g() { git -C "$R" -c user.name=t -c user.email=t@example.com "$@"; }
commit() {
  g add -A
  g commit -qm "$1"
}

# A fresh repository: a shell script with an option, its test, a doc citing a section, a config and its reader.
fresh() {
  R="$WORK/$1"
  git init -q "$R"
  mkdir -p "$R/bin" "$R/tests/fixtures" "$R/docs" "$R/src/billing" "$R/web"
  cat >"$R/bin/deploy.sh" <<'EOF'
#!/usr/bin/env bash
# Deploys billing-api. Usage: bin/deploy.sh [--dry-run] [--region <name>]
set -euo pipefail
dry=""
region=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run)
      dry=1
      shift
      ;;
    --region)
      region="$2"
      shift 2
      ;;
    *) exit 2 ;;
  esac
done
echo "deploy ${region:-us} ${dry:+(dry run)}"
EOF
  cat >"$R/tests/test-deploy.sh" <<'EOF'
#!/usr/bin/env bash
bash bin/deploy.sh --dry-run
EOF
  cat >"$R/tests/test-region.sh" <<'EOF'
#!/usr/bin/env bash
bash bin/deploy.sh --region eu
EOF
  echo '{"name": "acme"}' >"$R/tests/fixtures/case.json"
  cat >"$R/docs/guide.md" <<'EOF'
# Guide

## Deploy

Run `bin/deploy.sh --dry-run` first.

## Rollback

Undo a deploy.
EOF
  cat >"$R/docs/ops.md" <<'EOF'
# Ops

Follow `docs/guide.md` "Deploy" before a release, and `guide.md` "Rollback" after a failure.
See [the deploy](guide.md#deploy).
EOF
  printf '{"region": "us", "retries": 3}\n' >"$R/config.json"
  cat >"$R/src/billing/settings.py" <<'EOF'
"""Reads config.json."""
import json


def load():
    """The settings."""
    with open('config.json') as handle:
        return json.load(handle)['retries']
EOF
  printf '# Changelog\n\n- bin/old.sh was added.\n' >"$R/CHANGELOG.md"
  printf 'export function total(a: number): number {\n  return a\n}\n' >"$R/web/money.ts"
  printf "import { total } from './money'\nexport const t = total(1)\n" >"$R/web/cart.ts"
  commit init
}

CASE=new-untracked-script-no-test
fresh a
printf '#!/usr/bin/env bash\necho hi\n' >"$R/bin/notify.sh"
run
rc_is 0
has "A  bin/notify.sh  [shell]"
has "WRITE A TEST: bin/notify.sh"
has "PASS shell syntax: bin/notify.sh"

CASE=option-scoped-change
fresh b
sed -i.bak 's/region="\$2"/region="${2,,}"/' "$R/bin/deploy.sh" && rm "$R/bin/deploy.sh.bak"
run
rc_is 0
has "changed --region (only through these options)"
has "bash tests/test-region.sh"
hasnt "bash tests/test-deploy.sh"
has "documents that use a changed option (0)"

CASE=general-change
fresh c
sed -i.bak 's/echo "deploy /echo "deploying /' "$R/bin/deploy.sh" && rm "$R/bin/deploy.sh.bak"
run
has "(in code no option scopes: every caller)"
has "bash tests/test-deploy.sh"
has "bash tests/test-region.sh"

CASE=comment-only
fresh d
sed -i.bak 's/^# Deploys billing-api./# Deploys the billing-api service./' "$R/bin/deploy.sh" && rm "$R/bin/deploy.sh.bak"
run
has "NOT RUN: bin/deploy.sh: only comments or help text changed"
hasnt "bash tests/test-deploy.sh"

CASE=removed-option-still-used
fresh e
python3 -I - "$R/bin/deploy.sh" <<'EOF'
import sys
p = sys.argv[1]
s = open(p).read().replace("    --dry-run)\n      dry=1\n      shift\n      ;;\n", "")
open(p, 'w').write(s.replace('[--dry-run] ', ''))
EOF
run
rc_is 1
has "gone --dry-run"
has "tests/test-deploy.sh:2  uses --dry-run, gone from bin/deploy.sh"
has "docs/guide.md:5  uses --dry-run, gone from bin/deploy.sh"

CASE=section-cited-and-step
fresh f
sed -i.bak 's/Run `bin\/deploy.sh --dry-run` first./Run `bin\/deploy.sh --dry-run` first, then check the logs./' "$R/docs/guide.md" && rm "$R/docs/guide.md.bak"
run
rc_is 0
has 'sections changed: "Deploy"'
has 'docs/ops.md:3  "Deploy"'
has "docs/ops.md:4  #deploy"
hasnt '"Rollback"  |'

CASE=section-removed-still-cited
fresh g
python3 -I - "$R/docs/guide.md" <<'EOF'
import sys
p = sys.argv[1]
open(p, 'w').write(open(p).read().replace('## Rollback\n\nUndo a deploy.\n', ''))
EOF
run
rc_is 1
has 'docs/ops.md:3  cites the section "Rollback" of docs/guide.md, now gone'

CASE=rewrap-only
fresh h
printf '# Guide\n\n## Deploy\n\nRun `bin/deploy.sh --dry-run`\nfirst.\n\n## Rollback\n\nUndo a deploy.\n' >"$R/docs/guide.md"
run
has "NOT RUN: docs/guide.md: only its wrapping or spacing changed"

CASE=markdown-broken-link-anchor-pointer
fresh i
printf '\nSee [x](missing.md), [y](guide.md#nowhere).\n@docs/none.md\n' >>"$R/docs/ops.md"
run
rc_is 1
has "link to missing missing.md"
has "no heading #nowhere in docs/guide.md"
has "@docs/none.md names no file"

CASE=deleted-file-still-named
fresh j
g rm -q bin/deploy.sh
run
rc_is 1
has "tests/test-deploy.sh:2  names bin/deploy.sh, gone"
has "docs/guide.md:5  names bin/deploy.sh, gone"

CASE=renamed-file-stale-name
fresh k
g mv bin/deploy.sh bin/ship.sh
run
rc_is 1
has "R  bin/deploy.sh -> bin/ship.sh"
has "names bin/deploy.sh, gone (now bin/ship.sh)"

CASE=history-never-breaks
fresh l
printf '#!/usr/bin/env bash\necho old\n' >"$R/bin/old.sh"
commit add-old
g rm -q bin/old.sh
run
rc_is 0
has "named by 1 line(s) of history"

CASE=invalid-json-python-shell-conflict
fresh m
printf '{"region": "us",}\n' >"$R/config.json"
printf 'def load(:\n' >"$R/src/billing/settings.py"
printf '#!/usr/bin/env bash\nif then\n' >"$R/bin/deploy.sh"
printf '\n<<<<<<< HEAD\n' >>"$R/docs/guide.md"
run
rc_is 1
has "FAIL json: config.json"
has "FAIL python syntax: src/billing/settings.py"
has "FAIL shell syntax: bin/deploy.sh"
has "FAIL conflict: docs/guide.md"

CASE=config-shape-and-values
fresh n
printf '{"region": "eu", "retries": 3, "timeout": 5}\n' >"$R/config.json"
run
has "region (changed)"
has "timeout (added)"
has "src/billing/settings.py: lines"

CASE=config-values-only
fresh n2
printf '{"region": "eu", "retries": 3}\n' >"$R/config.json"
run
has "its shape is the same, only values changed"

CASE=fixture-runs-its-neighbour-tests
fresh o
echo '{"name": "acme corp"}' >"$R/tests/fixtures/case.json"
run
has "because it holds the fixture tests/fixtures/case.json"

CASE=ts-importer
fresh p
printf 'export function total(a: number): number {\n  return a * 2\n}\n' >"$R/web/money.ts"
run
has "web/cart.ts: lines 1"

CASE=base-mode-sees-commits-and-worktree
fresh q
g checkout -q -b feature
printf '#!/usr/bin/env bash\necho a\n' >"$R/bin/a.sh"
commit a
printf '#!/usr/bin/env bash\necho b\n' >"$R/bin/b.sh"
run --base main
if ! grep -q "merge base" <<<"$OUT"; then run --base master; fi
has "A  bin/a.sh"
has "A  bin/b.sh"
run
hasnt "A  bin/a.sh"
has "A  bin/b.sh"

CASE=commit-mode-reads-objects
fresh r
printf '#!/usr/bin/env bash\necho c\n' >"$R/bin/c.sh"
commit c
printf 'dirty\n' >"$R/bin/c.sh"
run --commit HEAD
has "commit "
has "PASS shell syntax: bin/c.sh"

CASE=deterministic
fresh s
sed -i.bak 's/region="\$2"/region="${2,,}"/' "$R/bin/deploy.sh" && rm "$R/bin/deploy.sh.bak"
run --json
first="$OUT"
run --json
if [ "$first" = "$OUT" ]; then ok; else bad "two runs differ"; fi

CASE=usage-errors
R="$WORK/none"
run
rc_is 2
fresh t
run --base x --commit y
rc_is 2
run --commit no-such-ref
rc_is 2
has "change-control: git"

echo "passed: $passes  failed: $fails"
[ "$fails" -eq 0 ]

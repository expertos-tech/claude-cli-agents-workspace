#!/usr/bin/env bash
# Scenarios of change-control.py on one throwaway repository (acme, billing-api): built once and marked by repo-marks
# (../repo-marks/pair.sh), each case starts from it brought back by git, makes one change and checks what the report
# says and its exit code.
# Usage: bash test-change-control.sh --tmp <folder>
# --tmp <folder>: an existing folder outside the components' folder (the folder above ./change-control/), required,
# with no fallback. Everything the run writes stays in a folder of its own made there: its repository, the store of
# its mark, and the temporary folders of git and of the tool, through TMPDIR. It removes that folder when it ends.
# Exit: 0 every case passed; 1 a case failed; 2 a usage error.
# shellcheck disable=SC2016  # the fixtures write literal backticks and $1 into files
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/change-control.py"
usage() {
  echo "usage: test-change-control.sh --tmp <folder>" >&2
  exit 2
}
tmp=""
while [ $# -gt 0 ]; do
  case "$1" in
    --tmp)
      [ $# -ge 2 ] || usage
      tmp="$2"
      shift 2
      ;;
    --help | -h)
      sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) usage ;;
  esac
done
[ -n "$tmp" ] || usage
[ -d "$tmp" ] || {
  echo "test-change-control.sh: --tmp $tmp: not a folder" >&2
  exit 2
}
TMP_ROOT="$(cd "$tmp" && pwd -P)"
case "$TMP_ROOT/" in
  "$(cd "$HERE/.." && pwd -P)"/*)
    echo "test-change-control.sh: --tmp $tmp: inside the components' folder" >&2
    exit 2
    ;;
esac
# shellcheck source-path=SCRIPTDIR
# shellcheck source=../repo-marks/pair.sh
. "$HERE/../repo-marks/pair.sh"
WORK="$(mktemp -d "$TMP_ROOT/test-change-control.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it; no global or system
# configuration is read or written. Absolute and real, as git takes it.
GIT_CEILING_DIRECTORIES="$TMP_ROOT"
export GIT_CEILING_DIRECTORIES GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
# A signal stops the run between two of its commands, and first ends the tests it started in the background (each
# with what it runs): no test still writes when the EXIT trap removes the run's folder.
stop() {
  trap - INT TERM HUP
  local job
  for job in $(jobs -p); do kill -TERM -- "-$job" 2>/dev/null || kill -TERM "$job" 2>/dev/null || true; done
  wait || true
  exit "$1"
}
trap 'stop 130' INT
trap 'stop 143' TERM
trap 'stop 129' HUP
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
  OUT="$(python3 -I -B "$TOOL" "$R" "$@" 2>&1)"
  RC=$?
}
g() { git -C "$R" -c user.name=t -c user.email=t@example.com "$@"; }
commit() {
  g add -A
  g commit -qm "$1"
}

# A fresh repository $R: a shell script with an option, its test, a doc citing a section, a config and its reader.
# Built the first time and marked; every later case gets it back by git, whatever the case did to it. The name each
# case gives is the case's own, read by no one.
fresh() {
  R="$WORK/world/acme"
  pair_case "$WORK/world" fresh build_fresh || bad "the repository is not at its mark"
}

build_fresh() {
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

CASE=writes-only-in-tmp
case "$WORK" in
  "$TMP_ROOT"/*) ok ;;
  *) bad "work folder outside --tmp: $WORK" ;;
esac
fresh u
printf '#!/usr/bin/env bash\necho hi\n' >"$R/bin/notify.sh"
before="$(find "$TMPDIR" -mindepth 1 | wc -l)"
run
after="$(find "$TMPDIR" -mindepth 1 | wc -l)"
if [ "$before" -eq "$after" ]; then ok; else bad "the tool left files in TMPDIR"; fi

CASE=refuses-a-folder-below-the-top
fresh u2
OUT="$(python3 -I -B "$TOOL" "$R/bin" 2>&1)"
RC=$?
rc_is 2
has "$R/bin: not the top of its git work tree"
hasnt "CHANGES"

CASE=dry-run-same-report
fresh v
sed -i.bak 's/echo "deploy /echo "deploying /' "$R/bin/deploy.sh" && rm "$R/bin/deploy.sh.bak"
run
plain="$OUT"
run --dry-run
rc_is 0
if [ "$plain" = "$OUT" ]; then ok; else bad "--dry-run changed the report"; fi
if [ "$(g status --porcelain)" = " M bin/deploy.sh" ]; then ok; else bad "it wrote in the repository"; fi
OUT="$(python3 -I -B "$TOOL" --help)"
has "--dry-run: accepted, and it runs as usual"

CASE=says-when-to-run-it
fresh w
sed -i.bak 's/echo "deploy /echo "deploying /' "$R/bin/deploy.sh" && rm "$R/bin/deploy.sh.bak"
run
has "Each test above runs on its own, in any order: a partial run for the files above, no suite beyond it."
has "Run this before any test of a change, and before the commit if anything changed since the last test."
has "Once its tests and the build pass, commit it at once: the next work starts from a green commit."
OUT="$(python3 -I -B "$TOOL" --help)"
has "before any test of a change"
has "before the commit, when something changed since the last test (a change no test ran on)"
has "commit that change at once: the next work starts from a committed green state"
has "Nothing it says makes a"

# A Python package with its own runner: acme/tests/test-acme.sh runs unittest and takes --only.
package() {
  mkdir -p "$R/acme/tests"
  printf 'def total(a):\n    """The total."""\n    return a\n' >"$R/acme/money.py"
  printf 'def tax(a):\n    """The tax."""\n    return a\n' >"$R/acme/tax.py"
  printf 'import unittest\n\n\nclass MoneyTest(unittest.TestCase):\n    def test_total(self):\n        pass\n' \
    >"$R/acme/tests/test_money.py"
  printf 'import unittest\n\n\nclass TaxTest(unittest.TestCase):\n    def test_tax(self):\n        pass\n' \
    >"$R/acme/tests/test_tax.py"
  cat >"$R/acme/tests/test-acme.sh" <<'RUNNER'
#!/usr/bin/env bash
case "${1:-}" in
  --only) exec python3 -m unittest discover -s "$(dirname "$0")" -p 'test_*.py' -k "$2" ;;
esac
exec python3 -m unittest discover -s "$(dirname "$0")" -p 'test_*.py'
RUNNER
  commit package
}

CASE=package-runner-picks-the-module
fresh w
package
printf 'def total(a):\n    """The total."""\n    return a * 2\n' >"$R/acme/money.py"
run
has "bash acme/tests/test-acme.sh --only test_money."
hasnt "pytest"
hasnt "test_tax."

CASE=package-runner-changed-runs-whole
fresh x
package
printf 'def total(a):\n    """The total."""\n    return a * 2\n' >"$R/acme/money.py"
printf '\necho done\n' >>"$R/acme/tests/test-acme.sh"
run
has "because its test by name: acme/money.py"
hasnt "--only test_money."
has "because it changed: acme/tests/test-acme.sh"

CASE=python-test-no-runner
fresh y
mkdir -p "$R/lib"
printf 'def ok():\n    """Yes."""\n    return 1\n' >"$R/lib/check.py"
printf 'import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n' >"$R/lib/test_check.py"
printf 'def pay():\n    """Pay."""\n    return 1\n' >"$R/lib/pay.py"
printf 'import pytest\n\n\ndef test_pay():\n    assert pytest\n' >"$R/lib/test_pay.py"
commit lib
printf 'def ok():\n    """Yes."""\n    return 2\n' >"$R/lib/check.py"
printf 'def pay():\n    """Pay."""\n    return 2\n' >"$R/lib/pay.py"
run
has "python3 -m unittest lib/test_check.py"
has "python3 -m pytest lib/test_pay.py"

CASE=rule-conflicts
fresh z
printf '# Agents\n\nAlways run `bin/deploy.sh --dry-run` before a release.\n\nKeep `docs/guide.md` short.\n' >"$R/AGENTS.md"
commit rules
printf '# Claude\n\nNever run `bin/deploy.sh` with `--dry-run` on a release day.\n' >"$R/CLAUDE.md"
run
rc_is 0
has "CLAUDE.md (a new rule): other rules on the same subject, read each for a conflict (1):"
has 'AGENTS.md:3  `--dry-run`, `bin/deploy.sh`; one line negates, the other does not'
hasnt "AGENTS.md:5"

CASE=rule-changed-no-conflict
fresh z2
printf '# Agents\n\nAlways run `bin/deploy.sh --dry-run` before a release.\n\nKeep it short.\n' >"$R/AGENTS.md"
printf '# Claude\n\nRun `bin/deploy.sh --dry-run` first.\n' >"$R/CLAUDE.md"
commit rules
printf '# Agents\n\nAlways run `bin/deploy.sh --dry-run` before a release.\n\nKeep it very short.\n' >"$R/AGENTS.md"
run
has "AGENTS.md (a changed rule): other rules on the same subject, read each for a conflict (0):"
hasnt "CLAUDE.md:3"

CASE=script-conflicts
fresh z3
mkdir -p "$R/lib" "$R/ops"
printf '#!/usr/bin/env bash\nnotify() {\n  echo "$1"\n}\n' >"$R/lib/a.sh"
commit lib
printf '#!/usr/bin/env bash\nnotify() {\n  echo "billing-api: $1"\n}\n' >"$R/lib/b.sh"
printf '#!/usr/bin/env bash\necho ops\n' >"$R/ops/deploy.sh"
run
has "lib/b.sh (a new script): other scripts that may hold the same logic, read each for a conflict (1):"
has "lib/a.sh:2  defines notify()"
has "ops/deploy.sh (a new script)"
has "bin/deploy.sh  same name deploy.sh"

CASE=script-changed-no-new-function
fresh z4
sed -i.bak 's/echo "deploy /echo "deploying /' "$R/bin/deploy.sh" && rm "$R/bin/deploy.sh.bak"
run
hasnt "(a changed script)"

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

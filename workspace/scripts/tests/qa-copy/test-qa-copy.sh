#!/usr/bin/env bash
# Scenarios of scripts/qa-copy.py end to end with real git: a throwaway workspace (the script under scripts/), a clone
# of an invented project (billing-api) with a local bare remote, its hooks and ignored files. The clone must stay as it
# was (snapshot and verify, and a fingerprint of the files taken outside the script); nothing reaches the remote.
# Run: bash scripts/tests/qa-copy/test-qa-copy.sh [--only <test_name>]
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
BASE="$(cd "$(mktemp -d "${TMPDIR:-/tmp}/qa-copy-tests.XXXXXX")" && pwd -P)"
trap 'chmod -R u+rwX "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 LC_ALL=C
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE CLAUDECODE
FAILED=0
COUNT=0
OUT=""
RC=0
ERR=""
CURRENT=""
W=""
C=""
COPY=""

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "absent [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }
# Compares two fingerprints, printing only the lines that differ.
same_files() {
  [ "$2" = "$3" ] && return 0
  check "$1 changed: $(diff <(echo "$2") <(echo "$3") | grep '^[<>]' | head -5)" 1
}

# Runs the script from the workspace root.
qa() {
  OUT="$(cd "$W" && timeout 50 python3 -I -B scripts/qa-copy.py "$@" 2>&1)"
  RC=$?
}

# Runs the script from the workspace root with its stdout in OUT and its stderr in ERR.
qa_split() {
  OUT="$(cd "$W" && timeout 50 python3 -I -B scripts/qa-copy.py "$@" 2>"$BASE/$CURRENT/stderr")"
  RC=$?
  ERR="$(cat "$BASE/$CURRENT/stderr")"
}

# Writes a file $1 of the clone with the lines given after it.
put() {
  local file="$C/$1"
  shift
  mkdir -p "$(dirname "$file")"
  printf '%s\n' "$@" >"$file"
}

# Every file of a folder with its mode and content hash, links with their target: a fingerprint taken outside the
# script.
fingerprint() {
  (cd "$1" && find . \( -type f -o -type l \) -print | LC_ALL=C sort | while read -r f; do
    if [ -L "$f" ]; then echo "$f -> $(readlink "$f")"; else echo "$f $(cksum <"$f")"; fi
  done)
}

# A throwaway workspace and a clone of billing-api on a work branch: the base on main (pushed), then a commit and an
# uncommitted change; node_modules/ and target/ ignored, a pre-commit hook that leaves a mark, a link with an absolute
# target inside the clone.
fixture() {
  W="$BASE/$CURRENT/ws"
  C="$BASE/$CURRENT/billing-api"
  mkdir -p "$W/scripts" "$W/tmp"
  cp "$SCRIPTS/qa-copy.py" "$W/scripts/"
  git init -q --bare "$BASE/$CURRENT/remote.git"
  git init -q -b main "$C"
  put .gitignore 'node_modules/' 'target/' 'mutants/'
  put web/cart.ts 'export const a = 1;' 'export const b = 2;' 'export const c = 3;'
  put web/old.ts 'export const gone = 1;'
  put web/cart.test.ts 'test("a", () => {});'
  put src/main/java/com/acme/billing/Invoice.java 'class Invoice {' '}'
  put src/main/kotlin/com/acme/billing/Tax.kt 'class Tax'
  put src/test/java/com/acme/billing/InvoiceTest.java 'class InvoiceTest {}'
  put app/price.py 'def price():' '    return 1'
  put app/test_price.py 'def test_price(): pass'
  put cmd/main.go 'package main'
  put cmd/main_test.go 'package main'
  put crate/src/lib.rs 'pub fn f() {}'
  put crate/tests/it.rs 'fn t() {}'
  put svc/Ledger.cs 'class Ledger {}'
  put README.md '# billing-api'
  git -C "$C" add -A
  git -C "$C" commit -qm base
  git -C "$C" remote add origin "$BASE/$CURRENT/remote.git"
  git -C "$C" push -q origin main
  git -C "$C" checkout -q -b feat/cart
  put web/cart.ts 'export const a = 1;' 'export const b = 20;' 'export const c = 3;' 'export const d = 4;' \
    'export const e = 5;'
  git -C "$C" rm -q web/old.ts
  put web/cart.test.ts 'test("a", () => {});' 'test("b", () => {});'
  put web/__tests__/helper.ts 'export const h = 1;'
  put src/main/java/com/acme/billing/Invoice.java 'class Invoice {' '  int total;' '}'
  put src/main/kotlin/com/acme/billing/Tax.kt 'class Tax(val rate: Int)'
  put src/test/java/com/acme/billing/InvoiceTest.java 'class InvoiceTest { void t() {} }'
  put app/test_price.py 'def test_price(): assert True'
  put cmd/main.go 'package main' 'func main() {}'
  put cmd/main_test.go 'package main' '// more'
  put crate/src/lib.rs 'pub fn f() {}' 'pub fn g() {}'
  put svc/Ledger.cs 'class Ledger { int x; }'
  put README.md '# billing-api' 'More.'
  git -C "$C" add -A
  git -C "$C" commit -qm cart
  put app/price.py 'def price():' '    return 2'
  mkdir -p "$C/node_modules/left-pad" "$C/target/classes"
  put node_modules/left-pad/index.js 'module.exports = 1;'
  put target/classes/Invoice.class 'bytes'
  ln -s "$C/web/cart.ts" "$C/cart-link.ts"
  printf '#!/bin/sh\ntouch "%s/hook-ran"\n' "$BASE/$CURRENT" >"$C/.git/hooks/pre-commit"
  chmod 755 "$C/.git/hooks/pre-commit"
}

# Makes a copy of the clone and sets COPY (relative to the workspace root).
make_copy() {
  qa copy "$C"
  rc_is 0
  COPY="${OUT##*copy: }"
}

test_copy_is_whole_and_leaves_the_clone_unchanged() {
  fixture
  local digest before
  qa snapshot "$C"
  rc_is 0
  digest="$OUT"
  before="$(fingerprint "$C")"
  make_copy
  case "$COPY" in tmp/qa/[0-9]*-billing-api) check "copy path" 0 ;; *) check "copy path [$COPY]" 1 ;; esac
  [ -d "$W/$COPY/.git" ] && [ -f "$W/$COPY/node_modules/left-pad/index.js" ] && [ -f "$W/$COPY/target/classes/Invoice.class" ]
  check ".git and the ignored files copied" $?
  [ -L "$W/$COPY/cart-link.ts" ]; check "the link kept as a link" $?
  eq "the absolute link points into the copy" "$W/$COPY/web/cart.ts" "$(readlink "$W/$COPY/cart-link.ts")"
  eq "the clone's link untouched" "$C/web/cart.ts" "$(readlink "$C/cart-link.ts")"
  eq "same status in the copy" "$(git --no-optional-locks -C "$C" status --porcelain)" "$(git -C "$W/$COPY" status --porcelain)"
  qa verify "$C" "$digest"
  rc_is 0
  has "unchanged"
  same_files "the clone's files" "$before" "$(fingerprint "$C")"
  eq "the clone keeps its remote" "origin" "$(git -C "$C" remote)"
}

test_copy_has_no_remote_and_no_hooks() {
  fixture
  make_copy
  local copy="$W/$COPY" remote_before
  remote_before="$(git -C "$BASE/$CURRENT/remote.git" for-each-ref)"
  eq "no remote" "" "$(git -C "$copy" remote)"
  eq "hooks folder" "$copy/.git/qa-no-hooks" "$(git -C "$copy" config core.hooksPath)"
  eq "hooks folder empty" "" "$(ls -A "$copy/.git/qa-no-hooks")"
  eq "protocols never" "never" "$(git -C "$copy" config protocol.allow)"
  git -C "$copy" rev-parse --verify -q origin/main >/dev/null; check "origin/main kept as a base" $?
  echo change >>"$copy/README.md"
  git -C "$copy" commit -qam "in the copy"
  [ ! -e "$BASE/$CURRENT/hook-ran" ]; check "the clone's pre-commit hook did not run" $?
  ! git -C "$copy" push -q origin HEAD 2>/dev/null; check "push to origin fails" $?
  ! git -C "$copy" push -q "$BASE/$CURRENT/remote.git" HEAD:refs/heads/leak 2>/dev/null
  check "push to the remote's path fails" $?
  eq "the remote unchanged" "$remote_before" "$(git -C "$BASE/$CURRENT/remote.git" for-each-ref)"
  git -C "$C" commit -q --allow-empty -m "in the clone"
  [ -e "$BASE/$CURRENT/hook-ran" ]; check "the hook does run in the clone (the fixture is real)" $?
}

test_copy_isolates_a_submodule() {
  fixture
  git init -q -b main "$BASE/$CURRENT/ledger"
  git -C "$BASE/$CURRENT/ledger" commit -q --allow-empty -m ledger
  git -C "$C" -c protocol.file.allow=always submodule add -q "$BASE/$CURRENT/ledger" ledger
  git -C "$C" commit -qm ledger
  make_copy
  eq "no remote in the submodule" "" "$(git -C "$W/$COPY/ledger" remote)"
  eq "its git folder in the copy" "$W/$COPY/.git/modules/ledger" "$(git -C "$W/$COPY/ledger" rev-parse --absolute-git-dir)"
  eq "its hooks off" "$W/$COPY/.git/qa-no-hooks" "$(git -C "$W/$COPY/ledger" config core.hooksPath)"
  eq "the clone's submodule keeps its remote" "origin" "$(git -C "$C/ledger" remote)"
}

# The time of the name is injected (AIWP_QA_COPY_NOW), so the suffix never depends on the clock.
test_copy_name_takes_a_suffix() {
  fixture
  mkdir -p "$W/tmp/qa/20261202-101500-billing-api" "$W/tmp/qa/20261202-101500-billing-api-2"
  export AIWP_QA_COPY_NOW=20261202-101500
  make_copy
  eq "the next free suffix" "tmp/qa/20261202-101500-billing-api-3" "$COPY"
  export AIWP_QA_COPY_NOW=2026-12-02
  qa copy "$C"
  unset AIWP_QA_COPY_NOW
  rc_is 2
  has "AIWP_QA_COPY_NOW must be <yyyymmdd-hhmmss>"
}

# Builds by hand a tiny pure-Python wheel (acme_tiny 0.1) in folder $1 and prints its path.
tiny_wheel() {
  python3 -I - "$1" <<'PY'
import os, sys, zipfile
out = os.path.join(sys.argv[1], 'acme_tiny-0.1-py3-none-any.whl')
info = 'acme_tiny-0.1.dist-info/'
files = {
    'acme_tiny/__init__.py': 'VALUE = 1\n',
    info + 'METADATA': 'Metadata-Version: 2.1\nName: acme-tiny\nVersion: 0.1\n',
    info + 'WHEEL': 'Wheel-Version: 1.0\nGenerator: hand\nRoot-Is-Purelib: true\nTag: py3-none-any\n',
}
with zipfile.ZipFile(out, 'w') as wheel:
    for name, text in files.items():
        wheel.writestr(name, text)
    wheel.writestr(info + 'RECORD', ''.join(f'{name},,\n' for name in [*files, info + 'RECORD']))
print(out)
PY
}

# Runs the pip of a virtualenv $1 on the wheel $2, offline, with no user configuration or cache.
venv_pip() {
  PIP_CONFIG_FILE=/dev/null PIP_NO_CACHE_DIR=1 "$1/bin/pip" install -q --no-index --no-deps \
    --disable-pip-version-check "$2" >/dev/null 2>&1
}

# A virtualenv in the clone (git-ignored), with an editable install's .pth and direct_url.json naming the clone: in
# the copy nothing names the clone, pip installs into the copy, and verify sees a package added to the clone's venv.
test_copy_points_a_virtualenv_at_the_copy() {
  fixture
  if ! python3 -m venv "$C/.venv" >/dev/null 2>&1 || [ ! -x "$C/.venv/bin/pip" ]; then
    echo "skip $CURRENT: python3 -m venv with pip is not available on this machine"
    return 0
  fi
  echo '.venv/' >>"$C/.git/info/exclude"
  local site copy copy_site digest wheel
  site="$(echo "$C"/.venv/lib/python3*/site-packages)"
  printf '%s\n' "$C/app" >"$site/__editable__.acme_billing-0.1.pth"
  mkdir -p "$site/acme_billing-0.1.dist-info"
  printf '{"url": "file://%s", "dir_info": {"editable": true}}\n' "$C" \
    >"$site/acme_billing-0.1.dist-info/direct_url.json"
  qa snapshot "$C"
  digest="$OUT"
  make_copy
  copy="$W/$COPY"
  copy_site="$copy/.venv${site#"$C/.venv"}"
  eq "no text file of the copy's venv names the clone" "" "$(grep -rIl -F -- "$C" "$copy/.venv")"
  case "$(head -1 "$copy/.venv/bin/pip")" in "#!$copy/.venv/bin/python"*) check "pip's shebang" 0 ;;
    *) check "pip's shebang [$(head -1 "$copy/.venv/bin/pip")]" 1 ;; esac
  grep -q -E "VIRTUAL_ENV=[\"']?$copy/.venv[\"']?\$" "$copy/.venv/bin/activate"; check "activate names the copy" $?
  eq "the editable .pth names the copy" "$copy/app" "$(cat "$copy_site/__editable__.acme_billing-0.1.pth")"
  grep -q -F "file://$copy\"" "$copy_site/acme_billing-0.1.dist-info/direct_url.json"
  check "direct_url.json names the copy" $?
  wheel="$(tiny_wheel "$BASE/$CURRENT")"
  venv_pip "$copy/.venv" "$wheel"
  check "pip install from the copy" $?
  [ -f "$copy_site/acme_tiny/__init__.py" ]; check "the package is in the copy" $?
  [ ! -e "$site/acme_tiny" ]; check "nothing installed in the clone" $?
  qa verify "$C" "$digest"
  rc_is 0
  venv_pip "$C/.venv" "$wheel"
  check "pip install in the clone (the fixture is real)" $?
  qa verify "$C" "$digest"
  rc_is 1
  has "changed: .venv"
}

# A virtualenv made through a symlinked alias of the clone: its files name the alias, not the clone's real path, and
# the copy is made from the real path; in the copy nothing names the alias, and pip installs into the copy only.
test_copy_points_a_virtualenv_made_through_an_alias() {
  fixture
  local alias="$BASE/$CURRENT/alias" copy copy_site site digest wheel
  ln -s "$C" "$alias"
  if ! python3 -m venv "$alias/.venv" >/dev/null 2>&1 || [ ! -x "$C/.venv/bin/pip" ]; then
    echo "skip $CURRENT: python3 -m venv with pip is not available on this machine"
    return 0
  fi
  echo '.venv/' >>"$C/.git/info/exclude"
  grep -q -F -- "$alias/.venv" "$C/.venv/bin/pip"; check "the fixture's pip names the alias" $?
  site="$(echo "$C"/.venv/lib/python3*/site-packages)"
  qa snapshot "$C"
  digest="$OUT"
  make_copy
  copy="$W/$COPY"
  copy_site="$copy/.venv${site#"$C/.venv"}"
  eq "no text file of the copy's venv names the alias" "" "$(grep -rIl -F -- "$alias" "$copy/.venv")"
  case "$(head -1 "$copy/.venv/bin/pip")" in "#!$copy/.venv/bin/python"*) check "pip's shebang" 0 ;;
    *) check "pip's shebang [$(head -1 "$copy/.venv/bin/pip")]" 1 ;; esac
  wheel="$(tiny_wheel "$BASE/$CURRENT")"
  venv_pip "$copy/.venv" "$wheel"
  check "pip install from the copy" $?
  [ -f "$copy_site/acme_tiny/__init__.py" ]; check "the package is in the copy" $?
  [ ! -e "$site/acme_tiny" ]; check "nothing installed in the clone" $?
  qa verify "$C" "$digest"
  rc_is 0
}

# A conda env in the clone (its marks made by hand: conda-meta/, a script naming the env, a binary holding its path):
# the copy's text files name the copy, the binary keeps the clone's path with one note, and verify catches a write
# back into the clone.
test_copy_points_a_conda_env_at_the_copy() {
  fixture
  local env="$C/envs/tools" copy digest
  mkdir -p "$env/conda-meta" "$env/bin" "$env/lib"
  printf '# cmd: conda create -p %s\n' "$env" >"$env/conda-meta/history"
  printf '#!%s/bin/python\n' "$env" >"$env/bin/tool"
  printf 'ELF\000%s/lib\000' "$env" >"$env/lib/libtool.so"
  echo 'envs/' >>"$C/.git/info/exclude"
  qa snapshot "$C"
  digest="$OUT"
  make_copy
  copy="$W/$COPY"
  has "note: $COPY/envs/tools is a conda env: its binary files that hold the clone's path are not rewritten"
  eq "the env's script names the copy" "#!$copy/envs/tools/bin/python" "$(cat "$copy/envs/tools/bin/tool")"
  grep -q -F -- "conda create -p $copy/envs/tools" "$copy/envs/tools/conda-meta/history"
  check "the env's history names the copy" $?
  grep -q -a -F -- "$env/lib" "$copy/envs/tools/lib/libtool.so"; check "the binary is not rewritten" $?
  qa verify "$C" "$digest"
  rc_is 0
  echo x >"$env/lib/written-back"
  qa verify "$C" "$digest"
  rc_is 1
  has "changed: envs"
}

IMPORT_PRICE='import sys; sys.path.insert(0, "."); import app.price as p; print(p.price())'

# Bytecode that never checks its source (unchecked-hash) next to app/price.py: the copy has no __pycache__ outside
# the venv, so a mutant of the source is what runs; the same files copied by hand run the stale bytecode.
test_copy_leaves_out_bytecode() {
  fixture
  local copy probe="$BASE/$CURRENT/probe"
  printf '%s\n' '__pycache__/' '.venv/' >>"$C/.git/info/exclude"
  (cd "$C" && python3 -I -c 'import py_compile as c
c.compile("app/price.py", doraise=True, invalidation_mode=c.PycInvalidationMode.UNCHECKED_HASH)')
  check "the clone's bytecode compiled" $?
  mkdir -p "$C/.venv/lib/__pycache__"
  printf 'home = /usr/bin\n' >"$C/.venv/pyvenv.cfg"
  echo kept >"$C/.venv/lib/__pycache__/m.pyc"
  make_copy
  copy="$W/$COPY"
  eq "no __pycache__ outside the venv" "" "$(find "$copy" -path "$copy/.venv" -prune -o -name __pycache__ -print)"
  [ -f "$copy/.venv/lib/__pycache__/m.pyc" ]; check "the venv's bytecode kept" $?
  [ -d "$C/app/__pycache__" ]; check "the clone keeps its bytecode" $?
  printf '%s\n' 'def price():' '    return 9' >"$copy/app/price.py"
  eq "the copy runs the changed source" 9 "$(cd "$copy" && python3 -I -B -c "$IMPORT_PRICE")"
  mkdir -p "$probe"
  cp -R "$C/app" "$probe/"
  printf '%s\n' 'def price():' '    return 9' >"$probe/app/price.py"
  eq "the fixture is real: copied bytecode shadows the source" 2 "$(cd "$probe" && python3 -I -B -c "$IMPORT_PRICE")"
}

# Commits the copy's work tree as the base of a scope (--base HEAD), so only the edits after it count.
commit_copy() {
  git -C "$W/$COPY" add -A && git -C "$W/$COPY" commit -qm "$1"
}

test_scope_mutmut_functions() {
  fixture
  make_copy
  local copy="$W/$COPY"
  mkdir -p "$copy/src/acme_shop"
  printf '%s\n' '"""Prices."""' 'RATE = 1' '' '' 'def price(amount):' '    def inner(x):' '        return x * RATE' \
    '    return inner(amount)' '' '' 'class Cart:' '    TAX = 2' '' '    def total(self):' '        return 1' '' '' \
    'def untouched():' '    return 4' >"$copy/app/cart.py"
  printf '%s\n' 'def helper():' '    return 1' >"$copy/src/acme_shop/__init__.py"
  printf '%s\n' 'def ok():' '    return 1' >"$copy/app/broken.py"
  commit_copy "python base"
  printf '%s\n' '"""Prices."""' 'RATE = 2' '' '' 'def price(amount):' '    def inner(x):' '        return x * RATE * 2' \
    '    return inner(amount)' '' '' 'class Cart:' '    TAX = 3' '' '    def total(self):' '        return 10' '' '' \
    'def untouched():' '    return 4' >"$copy/app/cart.py"
  printf '%s\n' 'def helper():' '    return 2' >"$copy/src/acme_shop/__init__.py"
  printf '%s\n' 'def ok(:' '    return 1' >"$copy/app/broken.py"
  qa_split scope "$COPY" --base HEAD --tool mutmut
  rc_is 0
  eq mutmut "'*acme_shop.x_helper__mutmut_*' '*app.broken.*' '*app.cart.x_price__mutmut_*' '*app.cart.xǁCartǁtotal__mutmut_*'" "$OUT"
  case "$ERR" in "note: app/broken.py does not parse"*) check "the note" 0 ;; *) check "the note [$ERR]" 1 ;; esac
  eval "set -- $OUT"
  eq "four shell words" 4 "$#"
  eq "a glob kept literal by the shell" '*app.broken.*' "$2"
  qa scope "$COPY" --base HEAD --tool mutmut-modules
  rc_is 0
  eq mutmut-modules "$(printf '%s\n' app/broken.py app/cart.py src/acme_shop/__init__.py)" "$OUT"
  git -C "$copy" checkout -q -- app/broken.py src
  printf '%s\n' '"""Prices."""' 'RATE = 2' '' '' 'def price(amount):' '    def inner(x):' '        return x * RATE' \
    '    return inner(amount)' '' '' 'class Cart:' '    TAX = 3' '' '    def total(self):' '        return 1' '' '' \
    'def untouched():' '    return 4' >"$copy/app/cart.py"
  qa scope "$COPY" --base HEAD --tool mutmut
  rc_is 4
  eq "module level and class body only: nothing" "" "$OUT"
}

test_scope_pit_methods() {
  fixture
  make_copy
  local copy="$W/$COPY" java kotlin
  java="$copy/src/main/java/com/acme/billing/Ledger.java"
  kotlin="$copy/src/main/kotlin/com/acme/billing/Rate.kt"
  ledger() { # the field's value, the body line of add
    printf '%s\n' 'package com.acme.billing;' '' '/** A ledger { with a brace in a comment. */' 'public class Ledger {' \
      "    private int total = $1;" '' '    public Ledger(int total) {' '        this.total = total;' '    }' '' \
      '    @Override' '    public String toString() {' '        return "Ledger{" + total + "}";' '    }' '' \
      '    public int add(int amount) {' "        $2" '        return total;' '    }' '}' >"$java"
  }
  rate() { # the body line of twice
    # shellcheck disable=SC2016  # ${ ... } is Kotlin text, written as it is
    printf '%s\n' 'package com.acme.billing' '' 'class Rate(val base: Int) {' '    constructor() : this(1)' '' \
      '    fun apply(x: Int): Int {' '        val s = "}${ if (x > 0) "{" else "}" }"' '        return x * base + s.length' \
      '    }' '' '    fun twice(x: Int) =' "        $1" '}' >"$kotlin"
  }
  ledger 0 'total += amount;'
  rate 'x * 2 * base'
  commit_copy "jvm base"
  ledger 0 'total += amount * 1;'
  rate 'x * 3 * base'
  qa scope "$COPY" --base HEAD --tool pit
  rc_is 0
  eq pit "-DtargetClasses=com.acme.billing.Ledger,com.acme.billing.Rate '-DexcludedMethods=<init>,apply,toString'" "$OUT"
  eval "set -- $OUT"
  eq "<init> in one shell word" '-DexcludedMethods=<init>,apply,toString' "$2"
  ledger 1 'total += amount * 1;'
  qa scope "$COPY" --base HEAD --tool pit
  rc_is 0
  eq "a changed field keeps every constructor" \
    "-DtargetClasses=com.acme.billing.Ledger,com.acme.billing.Rate -DexcludedMethods=apply,toString" "$OUT"
}

test_copy_refusals() {
  fixture
  mkdir -p "$BASE/$CURRENT/plain"
  qa copy "$BASE/$CURRENT/plain"
  rc_is 2
  has "not a git work tree"
  qa copy "$C/web"
  rc_is 2
  has "not the top folder"
  qa copy "$BASE/$CURRENT/missing"
  rc_is 2
  git -C "$C" worktree add -q "$BASE/$CURRENT/linked" main 2>/dev/null
  qa copy "$BASE/$CURRENT/linked"
  rc_is 2
  has ".git is a file"
  # A clone that holds the workspace: the copy would land inside it.
  mkdir -p "$C/inner/scripts"
  cp "$SCRIPTS/qa-copy.py" "$C/inner/scripts/"
  OUT="$(cd "$C/inner" && python3 -I -B scripts/qa-copy.py copy "$C" 2>&1)"
  RC=$?
  rc_is 2
  has "holds tmp/qa/"
  [ ! -e "$C/inner/tmp" ]; check "nothing created in the clone" $?
  [ -z "$(ls -A "$W/tmp/qa" 2>/dev/null)" ]; check "no copy made" $?
  qa copy
  rc_is 2
}

test_scope_per_tool() {
  fixture
  make_copy
  qa scope "$COPY" --base origin/main --tool stryker
  rc_is 0
  eq stryker "--mutate web/cart.ts:2-2,web/cart.ts:4-5" "$OUT"
  qa scope "$COPY" --base origin/main --tool pit
  rc_is 0
  eq pit "-DtargetClasses=com.acme.billing.Invoice,com.acme.billing.Tax" "$OUT"
  qa scope "$COPY" --base origin/main --tool mutmut
  rc_is 0
  eq mutmut "'*app.price.x_price__mutmut_*'" "$OUT"
  qa scope "$COPY" --base origin/main --tool mutmut-modules
  rc_is 0
  eq mutmut-modules "app/price.py" "$OUT"
  local base
  base="$(git -C "$W/$COPY" merge-base origin/main HEAD)"
  qa scope "$COPY" --base origin/main --tool stryker-net
  rc_is 0
  eq stryker-net "--since:$base" "$OUT"
  qa scope "$COPY" --base origin/main --tool gremlins
  rc_is 0
  eq gremlins "--diff $base" "$OUT"
  qa scope "$COPY" --base origin/main --tool cargo-mutants
  rc_is 0
  eq cargo-mutants "--in-diff .qa-in-diff.patch" "$OUT"
  grep -q '^+++ b/crate/src/lib.rs$' "$W/$COPY/.qa-in-diff.patch"; check "the patch holds lib.rs" $?
  ! grep -q -E 'cart|tests/it.rs' "$W/$COPY/.qa-in-diff.patch"; check "the patch holds only the .rs in scope" $?
  qa scope "$COPY" --base origin/main --tool files
  rc_is 0
  eq files "$(printf '%s\n' app/price.py cmd/main.go crate/src/lib.rs src/main/java/com/acme/billing/Invoice.java \
    src/main/kotlin/com/acme/billing/Tax.kt svc/Ledger.cs web/cart.ts)" "$OUT"
  hasnt "old.ts"
  hasnt "test"
  qa scope "$COPY" --base main --tool mutmut-modules
  rc_is 0
  eq "a local branch as base" "app/price.py" "$OUT"
  [ ! -e "$C/.qa-in-diff.patch" ]; check "nothing written in the clone" $?
}

# A monorepo in the copy: each tool run from its subfolder gets paths and module names relative to it.
test_scope_path_subfolder() {
  fixture
  make_copy
  local copy="$W/$COPY" base
  mkdir -p "$copy/backend/src/acme_api" "$copy/backend/src/main/java/com/acme" "$copy/frontend/src" \
    "$copy/backend/crate/src" "$copy/backend2"
  printf '%s\n' 'def view():' '    return 1' >"$copy/backend/src/acme_api/views.py"
  printf '%s\n' 'class Api {' '  int a() { return 1; }' '  int b() { return 2; }' '}' \
    >"$copy/backend/src/main/java/com/acme/Api.java"
  printf '%s\n' 'export const a = 1;' 'export const b = 2;' >"$copy/frontend/src/a.ts"
  printf '%s\n' 'pub fn f() {}' >"$copy/backend/crate/src/lib.rs"
  printf '%s\n' 'export const z = 1;' >"$copy/backend2/z.ts"
  commit_copy "monorepo base"
  base="$(git -C "$copy" rev-parse HEAD)"
  printf '%s\n' 'def view():' '    return 2' >"$copy/backend/src/acme_api/views.py"
  printf '%s\n' 'class Api {' '  int a() { return 10; }' '  int b() { return 2; }' '}' \
    >"$copy/backend/src/main/java/com/acme/Api.java"
  printf '%s\n' 'export const a = 1;' 'export const b = 20;' >"$copy/frontend/src/a.ts"
  printf '%s\n' 'pub fn f() {}' 'pub fn g() {}' >"$copy/backend/crate/src/lib.rs"
  printf '%s\n' 'export const z = 2;' >"$copy/backend2/z.ts"
  qa scope "$COPY" --base HEAD --tool mutmut --path backend
  rc_is 0
  eq "mutmut from backend/" "'*acme_api.views.x_view__mutmut_*'" "$OUT"
  qa scope "$COPY" --base HEAD --tool mutmut
  eq "mutmut from the top, as before" "'*backend.src.acme_api.views.x_view__mutmut_*'" "$OUT"
  qa scope "$COPY" --base HEAD --tool mutmut-modules --path backend/
  rc_is 0
  eq "mutmut-modules from backend/" "src/acme_api/views.py" "$OUT"
  qa scope "$COPY" --base HEAD --tool stryker --path frontend
  rc_is 0
  eq "stryker from frontend/" "--mutate src/a.ts:2-2" "$OUT"
  qa scope "$COPY" --base HEAD --tool stryker --path ./frontend/../backend2
  rc_is 0
  eq "a sibling with the same prefix stays out" "--mutate z.ts:1-1" "$OUT"
  qa scope "$COPY" --base HEAD --tool files --path backend
  rc_is 0
  eq "files from backend/" "$(printf '%s\n' crate/src/lib.rs src/acme_api/views.py src/main/java/com/acme/Api.java)" \
    "$OUT"
  qa scope "$COPY" --base HEAD --tool pit --path backend
  rc_is 0
  eq "pit class names unchanged, only backend/" "-DtargetClasses=com.acme.Api -DexcludedMethods=b" "$OUT"
  qa scope "$COPY" --base HEAD --tool cargo-mutants --path backend/crate
  rc_is 0
  eq "cargo-mutants from backend/crate/" "--in-diff .qa-in-diff.patch" "$OUT"
  grep -q '^+++ b/src/lib.rs$' "$copy/backend/crate/.qa-in-diff.patch"; check "the patch relative to the crate" $?
  [ ! -e "$copy/.qa-in-diff.patch" ]; check "no patch at the top" $?
  qa scope "$COPY" --base HEAD --tool gremlins --path backend
  rc_is 4
  qa scope "$COPY" --base HEAD --tool stryker --path backend/src
  rc_is 4
  eq "nothing in scope under the folder" "" "$OUT"
  qa scope "$COPY" --base HEAD --tool stryker --path .
  rc_is 0
  eq ". is the top" "--mutate backend2/z.ts:1-1,frontend/src/a.ts:2-2" "$OUT"
  ln -s backend "$copy/be"
  qa scope "$COPY" --base HEAD --tool mutmut-modules --path be
  eq "a link to a folder of the copy" "src/acme_api/views.py" "$OUT"
  eq "the base is the commit" "$base" "$(git -C "$copy" rev-parse HEAD)"
}

test_scope_path_refusals() {
  fixture
  make_copy
  local copy="$W/$COPY"
  ln -s "$C/web" "$copy/out-link"
  for given in "$copy/web" ../ web/../.. missing README.md out-link ""; do
    qa scope "$COPY" --base origin/main --tool files --path "$given"
    rc_is 2
    has "error: --path"
  done
  qa scope "$COPY" --base origin/main --tool files --path
  rc_is 2
}

test_scope_empty_is_exit_4() {
  fixture
  make_copy
  qa scope "$COPY" --base HEAD --tool stryker
  rc_is 4
  eq "prints nothing" "" "$OUT"
  git -C "$W/$COPY" checkout -q -- app/price.py
  qa scope "$COPY" --base HEAD --tool files
  rc_is 4
  eq "prints nothing" "" "$OUT"
  git -C "$W/$COPY" checkout -q main
  printf 'test("c", () => {});\n' >>"$W/$COPY/web/cart.test.ts"
  qa scope "$COPY" --base main --tool stryker
  rc_is 4
  qa scope "$COPY" --base main --tool cargo-mutants
  rc_is 4
  [ ! -e "$W/$COPY/.qa-in-diff.patch" ]; check "no patch for an empty scope" $?
}

test_scope_refusals() {
  fixture
  local before
  before="$(fingerprint "$C")"
  qa scope "$C" --base origin/main --tool files
  rc_is 2
  has "not a copy in tmp/qa/"
  mkdir -p "$W/tmp/qa"
  ln -s "$C" "$W/tmp/qa/20260101-000000-link"
  qa scope tmp/qa/20260101-000000-link --base origin/main --tool files
  rc_is 2
  qa scope tmp/qa --base origin/main --tool files
  rc_is 2
  make_copy
  mkdir -p "$W/$COPY/sub"
  qa scope "$COPY/sub" --base origin/main --tool files
  rc_is 2
  qa scope "$COPY" --base nope --tool files
  rc_is 1
  has "unknown ref"
  qa scope "$COPY" --base --upload-pack=x --tool files
  rc_is 2
  qa scope "$COPY" --base origin/main --tool nope
  rc_is 2
  qa scope "$COPY" --tool files
  rc_is 2
  mkdir -p "$W/tmp/qa/20260101-000000-plain"
  qa scope tmp/qa/20260101-000000-plain --base main --tool files
  rc_is 1
  has "not the top of a git work tree"
  same_files "the clone's files" "$before" "$(fingerprint "$C")"
}

# Takes a snapshot, runs the change $1 (a shell command run in the clone), then verify must fail naming $2.
detects() {
  local digest
  qa snapshot "$C"
  digest="$OUT"
  (cd "$C" && eval "$1") >/dev/null 2>&1
  qa verify "$C" "$digest"
  rc_is 1
  has "changed: $2"
}

test_verify_detects_each_change() {
  fixture
  detects 'echo x >>README.md' README.md
  detects 'echo x >notes.txt' notes.txt
  detects 'mkdir .stryker-tmp' .stryker-tmp
  detects 'mkdir -p mutants/a && touch mutants/a/m' mutants
  detects 'mkdir -p target/pit-reports' target
  detects 'echo x >>web/cart.ts && git add web/cart.ts' web/cart.ts
  detects 'git commit -qm staged' HEAD
  detects 'git tag v9' refs/tags/v9
  detects 'echo y >>node_modules/left-pad/index.js && touch node_modules/new-pkg' node_modules
  detects 'touch node_modules/left-pad/extra.js' node_modules
  detects 'echo yy >node_modules/left-pad/index.js' node_modules
  qa snapshot "$C"
  local digest="$OUT"
  qa verify "$C" "$digest"
  rc_is 0
}

test_verify_without_details_and_usage() {
  fixture
  qa verify "$C" "$(printf '0%.0s' $(seq 1 64))"
  rc_is 1
  has "changed: the clone"
  qa verify "$C" short
  rc_is 2
  qa snapshot "$BASE/$CURRENT"
  rc_is 2
  qa snapshot "$C"
  [ -f "$W/tmp/qa/.snapshots/$OUT.json" ]; check "details kept outside the clone" $?
}

test_remove() {
  fixture
  make_copy
  qa snapshot "$C"
  qa remove "$C"
  rc_is 2
  [ -d "$C/.git" ]; check "the clone is still there" $?
  qa remove tmp/qa
  rc_is 2
  qa remove tmp/qa/.snapshots
  rc_is 2
  [ -d "$W/tmp/qa/.snapshots" ]; check "snapshots kept" $?
  ln -s "$W/$COPY" "$W/tmp/qa/20260101-000000-link"
  qa remove tmp/qa/20260101-000000-link
  rc_is 2
  qa remove "$W/$COPY/web"
  rc_is 2
  [ -d "$W/$COPY/web" ]; check "nothing deleted by a refusal" $?
  chmod 555 "$W/$COPY/web"
  qa remove "$COPY"
  rc_is 0
  has "removed: $COPY"
  [ ! -e "$W/$COPY" ]; check "the copy is gone" $?
  [ -f "$C/web/cart.ts" ]; check "the linked file in the clone is kept" $?
  qa remove "$COPY"
  rc_is 2
}

test_help_and_usage() {
  fixture
  qa --help
  rc_is 0
  has "copy <clone>"
  has "scope <copy> --base <ref> --tool <tool> [--path <folder>]"
  has "--path <folder>: for a tool run from a folder of the copy"
  has "snapshot <clone>"
  has "verify <clone> <digest>"
  has "remove <copy>"
  has "mutmut-modules"
  has "never line level"
  has "4 empty scope"
  qa
  rc_is 2
  qa nope
  rc_is 2
  qa verify "$C"
  rc_is 2
}

only=""
[ "${1:-}" != "--only" ] || only="${2:-}"
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi

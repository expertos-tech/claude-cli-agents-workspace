#!/usr/bin/env bash
# Tests of scripts/custom-repos.sh and scripts/type-repo.py (pocs-tools-type-repos; BR-34, AC-13 of the git flow) in a
# throwaway workspace: a custom/ repo with history holding POCs and tools (one with a merge, one with local ignored
# files and changes not committed, one never committed, one excluded), custom/pocs and custom/tools each made one
# repository; a second run, a failure midway, the refusals, the undo, the tags of a legacy item repository (one an
# older core made), open and the gate of a type repository, the state of its items, adopt and the copy of main.
# Nothing real is touched: every repository is a folder of the test.
# Run: bash scripts/tests/custom-repos/test-custom-repos.sh [--only <test_name>]
# shellcheck disable=SC2319  # check takes the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'chmod -R u+w "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 LC_ALL=C
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE CLAUDECODE
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
R=""
C=""
BEFORE=""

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

# A commit in custom/ at a fixed date, so the history the test compares is stable.
commit_at() { # date (seconds), message
  GIT_AUTHOR_DATE="$1 +0100" GIT_COMMITTER_DATE="$1 +0100" git -C "$C" commit -q -m "$2"
}
put() { # path relative to custom/, content
  mkdir -p "$(dirname "$C/$1")"
  printf '%s\n' "$2" >"$C/$1"
}

# The workspace: the scripts, and custom/ with a history:
#   pocs/cache-test   committed in three commits and a merge; on disk a .env (ignored by *.env), a node_modules/
#                     (ignored by node_modules/), a change not committed and an untracked draft.
#   tools/log-viewer  committed, CHANGELOG.md with [1.0.0]; on disk build/ ignored by the line tools/log-viewer/build/.
#   pocs/fresh-idea   never committed: README.md and a .env.
#   pocs/legacy       excluded by custom/pocs/.gitignore (outside the workspace).
fixture() {
  R="$BASE/ws.$CURRENT"
  C="$R/custom"
  rm -rf "$R"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/migrations"
  cp "$SCRIPTS/custom-repos.sh" "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-project-state.sh" "$SCRIPTS/git-flow.py" \
    "$SCRIPTS/git-flow.json" "$SCRIPTS/type-repo.py" "$R/scripts/"
  cp "$SCRIPTS/lib/projects.sh" "$SCRIPTS/lib/index-driver.sh" "$SCRIPTS/lib/item-history.sh" \
    "$SCRIPTS/lib/type-legacy.sh" "$SCRIPTS/lib/type-journal.sh" "$R/scripts/lib/"
  printf '0.2.0\n' >"$R/VERSION"
  printf '# 0.2.0\n' >"$R/migrations/0.2.0.md"
  git init -q -b main "$C"
  put README.md "# custom"
  printf 'env/\n*.env\n.env\nnode_modules/\ntools/log-viewer/build/\n' >"$C/.gitignore"
  put requests/.gitkeep ""
  git -C "$C" add -A
  commit_at 1700000000 "chore: start the custom layer"
  put pocs/cache-test/README.md "<!-- AI-WORKSPACE-PROJECT 0.1.0 -->"
  put pocs/cache-test/src/app.py "print('v1')"
  git -C "$C" add -A
  commit_at 1700000100 "feat: cache-test"
  put tools/log-viewer/README.md "# log-viewer"
  put tools/log-viewer/main.sh "echo v1"
  printf '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-11-01\n\n- First.\n' >"$C/tools/log-viewer/CHANGELOG.md"
  git -C "$C" add -A
  commit_at 1700000200 "feat: log-viewer"
  put pocs/cache-test/src/app.py "print('v2')"
  put tools/log-viewer/main.sh "echo v2"
  put README.md "# custom layer"
  git -C "$C" add -A
  commit_at 1700000300 "feat: cache v2, log-viewer v2"
  git -C "$C" switch -q -c side
  put pocs/cache-test/notes.md "side notes"
  git -C "$C" add -A
  commit_at 1700000400 "docs: cache-test notes"
  git -C "$C" switch -q main
  put pocs/cache-test/src/util.py "x = 1"
  git -C "$C" add -A
  commit_at 1700000500 "feat: cache-test util"
  GIT_AUTHOR_DATE="1700000600 +0100" GIT_COMMITTER_DATE="1700000600 +0100" git -C "$C" merge -q --no-ff -m "merge side" side
  git -C "$C" branch -q -D side
  # Local files git ignores, changes not committed, and the other items.
  put pocs/cache-test/.env "TOKEN=local"
  put pocs/cache-test/node_modules/dep/index.js "dep"
  put pocs/cache-test/src/app.py "print('v3 wip')"
  put pocs/cache-test/draft.txt "draft"
  put tools/log-viewer/build/out.bin "binary"
  put pocs/fresh-idea/README.md "<!-- AI-WORKSPACE-PROJECT 0.2.0 -->"
  put pocs/fresh-idea/.env "KEY=1"
  put pocs/.gitignore "legacy/"
  git -C "$C" add pocs/.gitignore
  commit_at 1700000700 "chore: legacy POC excluded"
  put pocs/legacy/README.md "# legacy"
  BEFORE="$(git -C "$C" rev-parse HEAD)"
}

# custom-repos.sh from the workspace root; output in OUT, status in RC.
cr() {
  OUT="$(cd "$R" && bash scripts/custom-repos.sh "$@" 2>&1)"
  RC=$?
}
# The content of every file under custom/ (the .git folders and custom/.gitignore out), one "<sha> <path>" per line.
files_digest() {
  (cd "$C" && find . -path '*/.git' -prune -o -type f ! -path ./.gitignore -print | LC_ALL=C sort |
    while IFS= read -r f; do printf '%s %s\n' "$(git hash-object -- "$f")" "$f"; done)
}
# The state of custom/ a failure must leave as it was: HEAD, the index, .gitignore and the status.
custom_state() {
  git -C "$C" rev-parse HEAD
  git -C "$C" ls-files -s
  cat "$C/.gitignore"
  git -C "$C" status --porcelain --untracked-files=all
}
# The status of a repository, untracked files listed one by one.
status_of() { git -C "$1" status --porcelain --untracked-files=all; }
# An item made a repository of its own as an older core did (a legacy item repository): the files of its folder
# committed on main of a new repository (the local files custom/ ignores kept out), the line /<item>/ under the old
# header in custom/.gitignore and the folder out of the index of custom/, committed in custom/.
legacy_repo() { # item (pocs/<name> or tools/<name>)
  local d="$C/$1" header='# POCs and tools that are repositories of their own (scripts/custom-repos.sh)'
  git -C "$C" rm -r -q --cached --ignore-unmatch -- "$1"
  git init -q -b main "$d"
  printf '.env\nnode_modules/\nbuild/\n' >"$d/.git/info/exclude"
  git -C "$d" add -A
  git -C "$d" commit -q -m "feat: $1 of its own"
  grep -qxF "$header" "$C/.gitignore" || printf '\n%s\n' "$header" >>"$C/.gitignore"
  printf '/%s/\n' "$1" >>"$C/.gitignore"
  git -C "$C" add .gitignore
  git -C "$C" commit -q -m "chore(custom): $1 becomes a repository of its own"
}

# The components of the unified command (the record of a work clone): AIWP_COMPONENTS, else the repository's.
COMPONENTS="${AIWP_COMPONENTS:-}"
[ -n "$COMPONENTS" ] || COMPONENTS="$(cd "$SCRIPTS/../../components/scripts" 2>/dev/null && pwd -P)" || COMPONENTS=""

# A light workspace with no permanent branch made: the entry of the command and its renderer in scripts/, custom/ with
# one commit on the branch work holding the POC cache-test.
record_fixture() {
  R="$BASE/ws.$CURRENT"
  C="$R/custom"
  rm -rf "$R"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/.work/clones"
  cp "$SCRIPTS/custom-repos.sh" "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-profile.py" "$SCRIPTS/git-flow.py" \
    "$SCRIPTS/git-flow.json" "$SCRIPTS/type-repo.py" "$R/scripts/"
  cp "$SCRIPTS/lib/projects.sh" "$SCRIPTS/lib/item-history.sh" "$SCRIPTS/lib/type-legacy.sh" \
    "$SCRIPTS/lib/type-journal.sh" "$R/scripts/lib/"
  git init -q -b work "$C"
  put pocs/cache-test/README.md "# cache-test"
  git -C "$C" add -A
  commit_at 1700000000 "feat: cache-test"
}

# record_clone <work>/<clone> <source> <section>: a work clone on feat/x with one commit, origin/developer on it,
# recorded under <section> (branch.feat/x: today's record; aiwp: an older core's, with aiwp.branch).
record_clone() {
  local c="$R/.work/clones/$1"
  git init -q -b feat/x "$c"
  git -C "$c" commit -q --allow-empty -m base
  git -C "$c" update-ref refs/remotes/origin/developer HEAD
  [ "$3" != aiwp ] || git -C "$c" config aiwp.branch feat/x
  git -C "$c" config "$3.source" "$2"
  git -C "$c" config "$3.base" developer
}

# crc <args>: custom-repos.sh with the components; output in OUT, status in RC.
crc() {
  OUT="$(cd "$R" && AIWP_COMPONENTS="$COMPONENTS" bash scripts/custom-repos.sh "$@" 2>&1)"
  RC=$?
}

# BR-8, BR-3: type_stop reads the source and the base of each work clone through scripts/aiwp-cmds.sh record: a clone of
# today's record (branch.<branch>.*) of an item of the type stops it, and so does one an older core opened (aiwp.*),
# read with nothing written in it; a clone of custom/ stops it only once it changes <type>/ beyond its base; a folder
# that is no work branch path is skipped; a record that cannot be read (no components) stops it, naming the clone.
test_type_stop_reads_the_record() {
  if [ ! -f "$COMPONENTS/aiwp-cmds/aiwp-cmds.sh" ]; then
    echo "skip $CURRENT: no components (set AIWP_COMPONENTS)"
    return 0
  fi
  record_fixture
  local c
  crc plan custom/pocs
  rc_is 0
  has "make custom/pocs"
  record_clone 2026-12-05-cache/custom--pocs--cache-test "$C/pocs/cache-test" branch.feat/x
  crc plan custom/pocs
  rc_is 1
  has "stop custom/pocs: the work 2026-12-05-cache has a clone of custom/pocs/cache-test: merge or close it first"
  rm -rf "$R/.work/clones/2026-12-05-cache"
  c="$R/.work/clones/2026-12-05-old/custom--pocs--cache-test"
  record_clone 2026-12-05-old/custom--pocs--cache-test "$C/pocs/cache-test" aiwp
  crc plan custom/pocs
  rc_is 1
  has "stop custom/pocs: the work 2026-12-05-old has a clone of custom/pocs/cache-test: merge or close it first"
  eq "nothing adopted in the clone" "" "$(git -C "$c" config --get branch.feat/x.source)"
  OUT="$(cd "$R" && env -u AIWP_COMPONENTS bash scripts/custom-repos.sh plan custom/pocs 2>&1)"
  RC=$?
  rc_is 1
  has "stop custom/pocs: the record of the clone 2026-12-05-old/custom--pocs--cache-test cannot be read"
  has "AIWP_COMPONENTS"
  rm -rf "$R/.work/clones/2026-12-05-old"
  c="$R/.work/clones/2026-12-05-notes/custom"
  record_clone 2026-12-05-notes/custom "$C" branch.feat/x
  mkdir -p "$R/.work/clones/2026-12-05-plain/folder"
  crc plan custom/pocs
  rc_is 0
  has "make custom/pocs"
  mkdir -p "$c/pocs/cache-test"
  printf 'note\n' >"$c/pocs/cache-test/notes.md"
  git -C "$c" add -A
  git -C "$c" commit -q -m "docs: notes"
  crc plan custom/pocs
  rc_is 1
  has "stop custom/pocs: the work 2026-12-05-notes changes pocs/ in its clone of custom/: merge or close it first"
}

# BR-7, BR-8: init-repo.sh opens the clone of a later POC with today's form, open <branch> custom/pocs --work <work>:
# feat/new-poc-<name> for a new clone, the branch the record of an open clone names (asked of scripts/aiwp-cmds.sh
# record with --dry-run), and feat/new-poc-<name> again when that record cannot be read. scripts/aiwp-cmds.sh is a
# stand-in that logs its arguments, answers record from record.txt and makes the clone on open's branch.
test_init_repo_opens_a_later_item_by_its_branch() {
  record_fixture
  cp "$SCRIPTS/init-repo.sh" "$R/scripts/"
  printf '0.2.0\n' >"$R/VERSION"
  git init -q -b work "$C/pocs"
  cat >"$R/scripts/aiwp-cmds.sh" <<STUB
#!/usr/bin/env bash
printf '%s\\n' "\$*" >>"$R/calls.log"
case "\$1" in
  --dry-run) [ -f "$R/record.txt" ] || exit 1; cat "$R/record.txt" ;;
  open)
    work="\${5:-}"
    [ -d "$R/.work/clones/\$work/custom--pocs/.git" ] || git init -q -b "\$2" "$R/.work/clones/\$work/custom--pocs"
    echo "path: .work/clones/\$work/custom--pocs"
    ;;
esac
STUB
  OUT="$(cd "$R" && bash scripts/init-repo.sh --type poc --name queue-test --work 2026-12-05-queue 2>&1)"
  RC=$?
  rc_is 0
  has "next: /merge takes custom/pocs/queue-test into developer"
  eq "a new clone: open with the default branch" "open feat/new-poc-queue-test custom/pocs --work 2026-12-05-queue" \
    "$(cat "$R/calls.log")"
  eq "committed on that branch" feat/new-poc-queue-test \
    "$(git -C "$R/.work/clones/2026-12-05-queue/custom--pocs" symbolic-ref --short HEAD)"
  : >"$R/calls.log"
  printf 'branch=feat/new-poc-queue-test\nbase=developer\n' >"$R/record.txt"
  OUT="$(cd "$R" && bash scripts/init-repo.sh --type poc --name second-test --work 2026-12-05-queue 2>&1)"
  RC=$?
  rc_is 0
  eq "an open clone: its record's branch" "$(printf '%s\n' '--dry-run record 2026-12-05-queue/custom--pocs' \
    'open feat/new-poc-queue-test custom/pocs --work 2026-12-05-queue')" "$(cat "$R/calls.log")"
  : >"$R/calls.log"
  rm "$R/record.txt"
  OUT="$(cd "$R" && bash scripts/init-repo.sh --type poc --name third-test --work 2026-12-05-queue 2>&1)"
  eq "a record that cannot be read: the default branch" "$(printf '%s\n' '--dry-run record 2026-12-05-queue/custom--pocs' \
    'open feat/new-poc-third-test custom/pocs --work 2026-12-05-queue')" "$(cat "$R/calls.log")"
}

# The unit tests of scripts/type-repo.py (the items, what a range touches, the test command of an item's README).
test_type_repo_units() {
  OUT="$(python3 -I -m unittest discover -s "$SCRIPTS/tests" -p test_type_repo.py 2>&1)"
  RC=$?
  rc_is 0
  has "OK"
}

# plan reads only and names what apply does to each type.
test_plan_reads_only() {
  fixture
  local state digest
  state="$(custom_state)"
  digest="$(files_digest)"
  cr plan
  rc_is 0
  has "make custom/pocs: 2 item(s) (cache-test, fresh-idea), 6 commit(s) of its history from custom/"
  has "make custom/tools: 1 item(s) (log-viewer), 2 commit(s) of its history from custom/"
  hasnt "legacy"
  cr plan custom/pocs/cache-test
  rc_is 0
  has "custom/pocs/cache-test: its type, custom/pocs"
  has "make custom/pocs:"
  hasnt "custom/tools"
  eq "custom/ unchanged" "$state" "$(custom_state)"
  eq "files unchanged" "$digest" "$(files_digest)"
  [ ! -e "$C/pocs/.git" ]; check "no repository made" $?
}

# pocs-tools-type-repos BR-1, BR-2: custom/pocs becomes one repository holding every POC and custom/tools one holding
# every tool, with the history of the type folder; custom/ ignores each one whole; the trees, the local ignored files
# and the changes not committed are intact; the never-committed POC and nothing else untracked go in one commit of
# the disk; the excluded POC stays outside; nothing is lost; no remote.
test_apply_makes_one_repository_per_type() {
  fixture
  local digest t
  digest="$(files_digest)"
  cr apply
  rc_is 0
  has "made: custom/pocs, one repository on main with 7 commit(s) holding cache-test, fresh-idea"
  has "made: custom/tools, one repository on main with 2 commit(s) holding log-viewer"
  has "custom/pocs has no remote: git -C custom/pocs remote add origin <url> && git -C custom/pocs push -u origin main developer --tags"
  has "custom/tools has no remote:"
  eq "nothing lost or changed on disk" "$digest" "$(files_digest)"
  for t in pocs tools; do
    eq "$t is a repository" "$C/$t" "$(git -C "$C/$t" rev-parse --show-toplevel)"
    eq "$t on developer" developer "$(git -C "$C/$t" symbolic-ref --short HEAD)"
    eq "$t born with developer on main" "$(git -C "$C/$t" rev-parse main)" "$(git -C "$C/$t" rev-parse -q --verify developer)"
    eq "$t has no remote" "" "$(git -C "$C/$t" remote)"
    git -C "$C" check-ignore -q -- "$t/"; check "custom/ ignores $t" $?
    grep -qxF "/$t/" "$C/.gitignore"; check "the line of $t" $?
    eq "custom/ no longer tracks $t" "" "$(git -C "$C" ls-files -- "$t")"
  done
  grep -qxF '# The repositories of the POCs and the tools (scripts/custom-repos.sh)' "$C/.gitignore"; check "the header" $?
  # The history of the type folder: the same commits (subject, author, dates), the merge included, and the same tree;
  # the POCs then get the commit of the disk.
  eq "history of pocs" "$(git -C "$C" log --format='%s|%an|%ad|%cd' --date=raw "$BEFORE" -- pocs)" \
    "$(git -C "$C/pocs" log --format='%s|%an|%ad|%cd' --date=raw main~1)"
  eq "history of tools" "$(git -C "$C" log --format='%s|%an|%ad|%cd' --date=raw "$BEFORE" -- tools)" \
    "$(git -C "$C/tools" log --format='%s|%an|%ad|%cd' --date=raw main)"
  eq "tree of pocs" "$(git -C "$C" rev-parse "$BEFORE:pocs")" "$(git -C "$C/pocs" rev-parse 'main~1^{tree}')"
  eq "tree of tools" "$(git -C "$C" rev-parse "$BEFORE:tools")" "$(git -C "$C/tools" rev-parse 'main^{tree}')"
  eq "the merge is a merge" 2 "$(git -C "$C/pocs" log -1 --format=%p --grep='merge side' | wc -w | tr -d ' ')"
  eq "the commit of the disk" "chore: pocs as it was on disk when it became one repository|fresh-idea/README.md" \
    "$(git -C "$C/pocs" log -1 --format='%s|' --name-only main | tr -d '\n')"
  # The changes not committed stay changes; ignored local files stay ignored, on disk.
  eq "status of pocs" "$(printf ' M cache-test/src/app.py\n?? cache-test/draft.txt')" "$(status_of "$C/pocs")"
  git -C "$C/pocs" check-ignore -q cache-test/.env; check "the .env stays ignored" $?
  git -C "$C/pocs" check-ignore -q fresh-idea/.env; check "the .env of the new POC stays ignored" $?
  git -C "$C/pocs" check-ignore -q cache-test/node_modules/dep/index.js; check "node_modules stays ignored" $?
  eq "status of tools" "" "$(status_of "$C/tools")"
  git -C "$C/tools" check-ignore -q log-viewer/build/out.bin; check "build/ of the line with a slash stays ignored" $?
  # BR-1: the excluded POC stays outside, by the .gitignore the type repository carries from custom/.
  git -C "$C/pocs" check-ignore -q legacy/; check "the excluded POC is ignored by the repository of the POCs" $?
  eq "its .gitignore is the type's" "legacy/" "$(git -C "$C/pocs" show HEAD:.gitignore)"
  [ ! -e "$C/pocs/legacy/.git" ]; check "the excluded POC untouched" $?
  # One commit per type in custom/, by path: nothing else of custom/ in them.
  eq "two commits" 2 "$(git -C "$C" rev-list --count "$BEFORE..HEAD")"
  eq "the commit of the POCs" "chore(custom): pocs becomes one repository" "$(git -C "$C" log -1 --format=%s HEAD~1)"
  OUT="$(git -C "$C" log -1 --format=%b HEAD~1)"
  has "Its items: cache-test, fresh-idea."
  has "Undo: bash scripts/custom-repos.sh undo custom/pocs"
  eq "custom/ clean" "" "$(git -C "$C" status --porcelain)"
  eq "the custom history keeps the old folders" "print('v2')" "$(git -C "$C" show "$BEFORE:pocs/cache-test/src/app.py")"
  [ -z "$(find "$R/tmp" -mindepth 1 -maxdepth 1 -name 'custom-repos.*' 2>/dev/null)" ]; check "no work folder left" $?
}

# A second run changes nothing.
test_second_run_changes_nothing() {
  fixture
  local state digest
  cr apply
  rc_is 0
  state="$(custom_state)"
  digest="$(files_digest)"
  cr apply
  rc_is 0
  has "done custom/pocs: one repository, ignored by custom/"
  hasnt "made:"
  eq "custom/ unchanged" "$state" "$(custom_state)"
  eq "files unchanged" "$digest" "$(files_digest)"
  cr plan
  hasnt "make "
}

# A failure midway (the folder cannot take its .git) puts custom/ back as it was; the next run makes it.
test_failure_midway_leaves_the_original() {
  fixture
  local state digest
  state="$(custom_state)"
  digest="$(files_digest)"
  chmod a-w "$C/pocs"
  if [ -w "$C/pocs" ]; then
    chmod u+w "$C/pocs"
    echo "skip $CURRENT: running as root, a folder without write permission is still writable"
    return 0
  fi
  cr apply custom/pocs
  chmod u+w "$C/pocs"
  rc_is 1
  has "failed: custom/pocs: everything was put back as it was"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "files as they were" "$digest" "$(files_digest)"
  [ ! -e "$C/pocs/.git" ]; check "no .git left" $?
  [ ! -e "$R/.work/type-repos/pocs" ]; check "no work folder left" $?
  cr apply pocs
  rc_is 0
  has "made: custom/pocs"
}

# Refused before anything changes: custom/.gitignore with changes not committed; a type ignored by its line but with no
# .git; custom/ not on a branch; a legacy item repository on another branch than its developer (main with none) or
# detached (pocs-tools-type-repos step 3: nothing guessed); an open work clone of the type.
test_refusals_change_nothing() {
  fixture
  local state
  printf 'extra\n' >>"$C/.gitignore"
  state="$(custom_state)"
  cr apply custom/pocs
  rc_is 1
  has "stop custom/pocs: custom/.gitignore has changes not committed"
  eq "nothing changed" "$state" "$(custom_state)"
  git -C "$C" checkout -q -- .gitignore
  cr apply custom/tools
  rc_is 0
  mv "$C/tools/.git" "$BASE/moved.$CURRENT.git"
  cr apply tools
  rc_is 1
  has "but it has no .git"
  mv "$BASE/moved.$CURRENT.git" "$C/tools/.git"
  # A legacy item repository checked out on another branch, then detached: its type waits, nothing guessed.
  legacy_repo pocs/fresh-idea
  git -C "$C/pocs/fresh-idea" switch -q -c spike
  state="$(custom_state)"
  cr apply custom/pocs
  rc_is 1
  has "stop custom/pocs: custom/pocs/fresh-idea is on the branch spike, not main: commit or stash its changes there, then git -C custom/pocs/fresh-idea switch main (the branch spike stays in its repository)"
  eq "nothing changed for the legacy repository" "$state" "$(custom_state)"
  git -C "$C/pocs/fresh-idea" switch -q --detach
  cr plan custom/pocs
  rc_is 1
  has "stop custom/pocs: custom/pocs/fresh-idea is not on a branch (a detached HEAD): git -C custom/pocs/fresh-idea switch main"
  [ -d "$C/pocs/fresh-idea/.git" ]; check "the legacy repository stays" $?
  rm -rf "$C/pocs/fresh-idea/.git"
  git -C "$C" revert --no-edit HEAD >/dev/null
  # An open work clone of a legacy item repository of the type: test_type_stop_reads_the_record.
  git -C "$C" switch -q --detach
  cr apply
  rc_is 1
  has "custom/ is not on a branch"
  git -C "$C" switch -q main
  cr apply custom/projects
  rc_is 2
  cr apply custom/pocs/a/b
  rc_is 2
  cr frobnicate
  rc_is 2
  cr --help
  rc_is 0
  has "Usage: scripts/custom-repos.sh plan [<type>...]"
}

# The undo of a type: its committed tree goes back into custom/, its line out, its .git kept in .work/undone-repos/.
test_undo_puts_it_back() {
  fixture
  local kept
  cr apply
  printf 'print("v4")\n' >"$C/tools/log-viewer/new.py"
  git -C "$C/tools" add log-viewer/new.py
  git -C "$C/tools" commit -q -m "feat: new"
  cr undo custom/tools
  rc_is 0
  has "undone: custom/tools is in custom/ again"
  [ ! -e "$C/tools/.git" ]; check "no .git in the folder" $?
  kept="$(find "$R/.work/undone-repos" -mindepth 1 -maxdepth 1 -name '*-tools.git')"
  eq "its history is kept" "feat: new" "$(git --git-dir="$kept" log -1 --format=%s)"
  ! grep -qxF /tools/ "$C/.gitignore"; check "its line is gone" $?
  eq "custom/ tracks its files again" "print(\"v4\")" "$(git -C "$C" show HEAD:tools/log-viewer/new.py)"
  eq "custom/ clean" "" "$(git -C "$C" status --porcelain)"
  git -C "$C" check-ignore -q tools/log-viewer/build/out.bin; check "build/ still ignored" $?
  cr undo tools
  rc_is 1
  has "nothing to undo"
  # The last one undone takes the header with it.
  cr undo custom/pocs/cache-test
  rc_is 0
  has "custom/pocs/cache-test: its type, custom/pocs"
  ! grep -q 'The repositories of the POCs and the tools' "$C/.gitignore"; check "no header left" $?
  eq "cache-test changes not committed are custom/'s again" "$(printf ' M pocs/cache-test/src/app.py\n?? pocs/cache-test/draft.txt')" \
    "$(git -C "$C" status --porcelain --untracked-files=all -- pocs/cache-test)"
}

# BR-34 for a legacy item repository: each published version has its tag: check names the missing one, tag makes it
# on HEAD, never moves it. An item of a type repository is refused by tag (its versions are tagged by the promotion),
# and check reads its <item>/CHANGELOG.md against its tags <item>/... (pocs-tools-type-repos BR-5).
test_tags_of_published_versions() {
  fixture
  local p="$C/tools/log-viewer"
  cr check tools/log-viewer
  rc_is 1
  has "not in a repository yet: custom/tools/log-viewer (bash scripts/custom-repos.sh apply custom/tools)"
  printf '# Changelog\n\n## [0.3.0] - 2026-11-02\n' >"$C/pocs/cache-test/CHANGELOG.md"
  cr apply custom/pocs
  cr tag pocs/cache-test 0.3.0
  rc_is 1
  has "custom/pocs/cache-test is an item of the repository custom/pocs: its versions are tagged by /promote main custom/pocs"
  git -C "$C/pocs" add cache-test/CHANGELOG.md
  git -C "$C/pocs" commit -q -m "docs: cache-test 0.3.0" -- cache-test/CHANGELOG.md
  cr check pocs/cache-test
  rc_is 1
  has "missing tag: custom/pocs/cache-test 0.3.0 (a version of cache-test/CHANGELOG.md with no tag cache-test/...: the tags of a type repository come from /promote main custom/pocs)"
  git -C "$C/pocs" tag -a -m "cache-test 0.3.0" cache-test/v0.3.0
  cr check pocs/cache-test
  rc_is 0
  legacy_repo tools/log-viewer
  cr check
  rc_is 1
  has "missing tag: custom/tools/log-viewer 1.0.0 (bash scripts/custom-repos.sh tag custom/tools/log-viewer 1.0.0)"
  hasnt "cache-test"
  cr tag tools/log-viewer 1.1.0
  rc_is 1
  has "has no section [1.1.0]"
  cr tag tools/log-viewer 1.0.0
  rc_is 0
  has "tagged: v1.0.0 on"
  eq "on HEAD" "$(git -C "$p" rev-parse HEAD)" "$(git -C "$p" rev-parse 'v1.0.0^{commit}')"
  eq "annotated" tag "$(git -C "$p" cat-file -t v1.0.0)"
  cr check
  rc_is 0
  cr tag tools/log-viewer 1.0.0
  rc_is 0
  has "already: v1.0.0"
  printf 'echo v3\n' >"$p/main.sh"
  cr tag tools/log-viewer 1.0.0
  rc_is 1
  has "changes not committed"
  git -C "$p" commit -q -am "fix: v3"
  cr tag tools/log-viewer 1.0.0
  rc_is 1
  has "a published tag is never moved"
  cr tag tools/log-viewer 1.0.0 --name release
  rc_is 2
  # Its own format: release-0.3.0 counts for check too.
  mkdir -p "$C/tools/fmt-tool"
  printf '# Changelog\n\n## [0.3.0] - 2026-11-02\n' >"$C/tools/fmt-tool/CHANGELOG.md"
  legacy_repo tools/fmt-tool
  cr tag tools/fmt-tool 0.3.0 --name release-0.3.0
  rc_is 0
  cr check tools/fmt-tool
  rc_is 0
  git -C "$p" remote add origin "$BASE/none.git"
  printf '# Changelog\n\n## [1.1.0] - 2026-11-03\n\n## [1.0.0] - 2026-11-01\n' >"$p/CHANGELOG.md"
  git -C "$p" commit -q -am "docs: 1.1.0"
  cr tag custom/tools/log-viewer 1.1.0
  rc_is 0
  has "push: git -C custom/tools/log-viewer push origin refs/tags/v1.1.0"
  [ -z "$(git -C "$BASE" ls-remote "$BASE/none.git" 2>/dev/null)" ]; check "nothing pushed" $?
}

# What open and the gate need in the workspace R beyond the fixture: the shared entry flow and the renderer of the
# profile of scripts/aiwp-cmds.sh, the gate and its libraries, a validate.sh and a docker first on PATH that pass, and
# a stand-in of the secret scan that passes ($BASE/scan-pass.sh, given as AIWP_SECRETS_CMD, so no Docker is asked).
gate_tools() {
  cp "$SCRIPTS/aiwp-profile.py" "$SCRIPTS/aiwp-gate.sh" "$SCRIPTS/agent-copy.py" "$R/scripts/"
  cp "$SCRIPTS/lib/aiwp-entry.sh" "$SCRIPTS/lib/flow-merge.sh" "$SCRIPTS/lib/flow-lock.sh" \
    "$SCRIPTS/lib/flow-close.sh" "$SCRIPTS/lib/flow-order.sh" "$R/scripts/lib/"
  printf '#!/usr/bin/env bash\necho "PASS every check"\n' >"$R/scripts/validate.sh"
  mkdir -p "$BASE/bin"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$BASE/bin/docker"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$BASE/scan-pass.sh"
  chmod +x "$BASE/bin/docker" "$BASE/scan-pass.sh"
}
# A command with the components, the stand-ins of gate_tools first on PATH and the stand-in of the secret scan; a
# clone's hooks get them too.
with_cmds() { env AIWP_COMPONENTS="$COMPONENTS" AIWP_SECRETS_CMD="$BASE/scan-pass.sh" PATH="$BASE/bin:$PATH" "$@"; }
# scripts/aiwp-cmds.sh from the workspace root, with_cmds; output in OUT, status in RC.
cmds() {
  OUT="$(cd "$R" && with_cmds bash scripts/aiwp-cmds.sh "$@" 2>&1)"
  RC=$?
}
# The value of a key of the record of a work clone (branch.<name>.<key>), read through scripts/aiwp-cmds.sh record.
record_value() { # <work>/<clone>, key
  (cd "$R" && with_cmds bash scripts/aiwp-cmds.sh record "$1" "$2" 2>/dev/null) | sed -n "s|^$2=||p"
}
# The person's /merge in the session sess-merge, as the UserPromptSubmit hook records it.
merge_order() {
  mkdir -p "$R/.history/merge-orders"
  printf 'order\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$R/.history/merge-orders/sess-merge"
}

# pocs-tools-type-repos BR-3: open of a POC (open <type>/<slug> <repo>... --work <work>) opens a clone of the
# repository of the POCs, custom--pocs, from its developer, with the line naming the type; two POCs in one call open one
# clone; custom/tools, no repository yet, is refused naming init-repo.sh and aiwp update, nothing created; a legacy item
# repository of an older workspace still opens as before, with the attention line, and open and the gate name its
# published version with no tag (an item of a type repository never: its tags come from the promotion).
test_open_a_poc_of_its_own() {
  if [ ! -f "$COMPONENTS/aiwp-cmds/aiwp-cmds.sh" ]; then
    echo "skip $CURRENT: no components (set AIWP_COMPONENTS)"
    return 0
  fi
  fixture
  gate_tools
  local lc sha c="$R/.work/clones/2026-12-05-cache-ttl/custom--pocs"
  local own="attention: custom/tools/log-viewer is not in the repository of its type yet: aiwp update brings it"
  local untagged="attention: custom/tools/log-viewer 1.0.0 (bash scripts/custom-repos.sh tag custom/tools/log-viewer"
  cr apply custom/pocs
  cmds open feat/cache-ttl custom/pocs/cache-test custom/pocs/fresh-idea --work 2026-12-05-cache-ttl
  rc_is 0
  has "custom/pocs/cache-test: a folder of the repository custom/pocs (clone custom--pocs)"
  has "custom/pocs/fresh-idea: a folder of the repository custom/pocs (clone custom--pocs)"
  has "opened: feat/cache-ttl at $c"
  hasnt "a published version with no tag"
  eq "one clone for two POCs" "custom--pocs" \
    "$(find "$R/.work/clones/2026-12-05-cache-ttl" -mindepth 1 -maxdepth 1 ! -name '.*' -exec basename {} \;)"
  eq "from developer of the repository of the POCs" "$(git -C "$C/pocs" rev-parse developer)" \
    "$(git -C "$c" rev-parse HEAD)"
  eq "base developer" developer "$(record_value 2026-12-05-cache-ttl/custom--pocs base)"
  eq "the env file is copied" "TOKEN=local" "$(cat "$c/cache-test/.env")"
  eq "the branch is in the repository of the POCs" "$(git -C "$c" rev-parse HEAD)" \
    "$(git -C "$C/pocs" rev-parse refs/heads/feat/cache-ttl)"
  cmds open feat/log-view custom/tools --work 2026-12-05-log-view
  rc_is 1
  has "custom/tools is not a repository yet: bash scripts/init-repo.sh --type tool --name <name> makes it"
  has "aiwp update"
  [ ! -e "$R/.work/clones/2026-12-05-log-view" ]; check "nothing created" $?
  legacy_repo tools/log-viewer
  # An older core made it with developer (born with the flow without qa).
  git -C "$C/tools/log-viewer" switch -q -c developer
  cmds open feat/log-view custom/tools/log-viewer --work 2026-12-05-log-view
  rc_is 0
  has "$own (bash scripts/custom-repos.sh apply custom/tools)"
  has "$untagged 1.0.0), a published version with no tag"
  lc="$R/.work/clones/2026-12-05-log-view/custom--tools--log-viewer"
  has "opened: feat/log-view at $lc"
  eq "the legacy repository's branch" "$(git -C "$lc" rev-parse HEAD)" \
    "$(git -C "$C/tools/log-viewer" rev-parse refs/heads/feat/log-view)"
  printf 'echo view\n' >"$lc/view.sh"
  git -C "$lc" add view.sh
  OUT="$(with_cmds git -C "$lc" commit -q -m "feat: view" 2>&1)"
  cmds gate 2026-12-05-log-view/custom--tools--log-viewer --test "test -f view.sh"
  rc_is 0
  sha="$(git -C "$lc" rev-parse HEAD)"
  merge_order
  OUT="$(cd "$R" && with_cmds env CLAUDECODE=1 CLAUDE_CODE_SESSION_ID=sess-merge \
    bash scripts/aiwp-cmds.sh gate --merge 2026-12-05-log-view/custom--tools--log-viewer "$sha" 2>&1)"
  RC=$?
  rc_is 0
  has "$untagged 1.0.0), a published version with no tag"
  eq "developer of the legacy repository holds the work" "$sha" "$(git -C "$C/tools/log-viewer" rev-parse developer)"
}

# pocs-tools-type-repos BR-4: the gate takes the work of a tool into developer of the repository of the tools: its
# README with no "## How to test" block refuses before any test runs, naming the way out; --item-test gives the
# command, run in the tool's folder; its checkout, on developer, follows, and main stays; validate.sh and docker are
# stubs that pass.
test_gate_takes_a_tool_of_its_own_in() {
  if [ ! -f "$COMPONENTS/aiwp-cmds/aiwp-cmds.sh" ]; then
    echo "skip $CURRENT: no components (set AIWP_COMPONENTS)"
    return 0
  fi
  fixture
  gate_tools
  local c="$R/.work/clones/2026-12-05-log-filter/custom--tools" sha main0
  cr apply
  main0="$(git -C "$C/tools" rev-parse main)"
  cmds open feat/log-filter custom/tools/log-viewer --work 2026-12-05-log-filter
  rc_is 0
  has "custom/tools/log-viewer: a folder of the repository custom/tools (clone custom--tools)"
  printf 'echo filter\n' >"$c/log-viewer/filter.sh"
  git -C "$c" add log-viewer/filter.sh
  OUT="$(with_cmds git -C "$c" commit -q -m "feat: filter" 2>&1)"
  cmds gate 2026-12-05-log-filter/custom--tools
  rc_is 1
  has "no test command for custom/tools/log-viewer (no fenced block under \"## How to test\" of its README"
  has "or give --item-test <item>=<command>; no test ran"
  hasnt "passed: custom/tools/log-viewer"
  cmds gate 2026-12-05-log-filter/custom--tools --item-test 'log-viewer=test -f filter.sh'
  rc_is 0
  has "tests: custom/tools/log-viewer: test -f filter.sh"
  has "passed: custom/tools/log-viewer"
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  OUT="$(cd "$R" && with_cmds env CLAUDECODE=1 CLAUDE_CODE_SESSION_ID=sess-merge \
    bash scripts/aiwp-cmds.sh gate --merge 2026-12-05-log-filter/custom--tools "$sha" 2>&1)"
  RC=$?
  rc_is 0
  hasnt "a published version with no tag"
  eq "developer of the tools holds the work" "$sha" "$(git -C "$C/tools" rev-parse developer)"
  eq "main of the tools did not move" "$main0" "$(git -C "$C/tools" rev-parse main)"
  eq "the work tree of the tools follows" "echo filter" "$(cat "$C/tools/log-viewer/filter.sh")"
  eq "custom/ untouched by the merge" "" "$(git -C "$C" status --porcelain)"
}

# The state of a POC of the repository of the POCs: inside the workspace, never "ignored"; the excluded one, which that
# repository ignores, stays outside.
test_state_of_a_poc_of_its_own() {
  fixture
  cr apply
  OUT="$(cd "$R" && bash scripts/aiwp-project-state.sh 2>&1)"
  RC=$?
  rc_is 0
  has "custom/pocs/cache-test"
  has "custom/pocs/fresh-idea"
  hasnt "legacy"
  OUT="$(cd "$R" && bash scripts/aiwp-project-state.sh custom/pocs/cache-test 2>&1)"
  RC=$?
  rc_is 0
  OUT="$(cd "$R" && bash scripts/aiwp-project-state.sh custom/pocs/legacy 2>&1)"
  RC=$?
  rc_is 1
  has "outside this workspace"
}

# --- adopt and main-copy: the git flow without qa in custom/ (product-urgent-fixes BR-6, BR-7, AC-7)

# The inode of a path (a folder made again gets a new one).
inode_of() { python3 -I -c 'import os, sys; print(os.stat(sys.argv[1]).st_ino)' "$1"; }
# The permission bits of a path, octal.
mode_of() { python3 -I -c 'import os, sys; print(format(os.stat(sys.argv[1]).st_mode & 0o777, "o"))' "$1"; }
# A bare remote of the test for repository $1 (custom/, a type repository or a legacy item's folder), named $2, with
# main pushed.
give_remote() { # repository, name
  local remote="$BASE/remotes.$CURRENT/$2.git"
  mkdir -p "$BASE/remotes.$CURRENT"
  git init -q --bare -b main "$remote"
  git -C "$1" remote add origin "$remote"
  git -C "$1" push -q origin main
}
# The ref of the remote named $1, or none.
remote_ref() { git -C "$BASE/remotes.$CURRENT/$1.git" rev-parse -q --verify "$2" 2>/dev/null || echo none; }

# AC-7: a workspace from before the adoption: custom/ on main only (with a remote), the repository of the tools with no
# developer and no remote, a legacy POC of its own (a type that is not one repository yet) with a remote and a tag.
# adopt creates developer from main in custom/ and the tools, pushes the one of custom/, moves each checkout to
# developer and makes the read-only copy of main; the POCs become one repository (pocs-tools-type-repos BR-6), the
# legacy POC's .git kept with its remote, which gets nothing; main and the tags never move; a second run prints
# nothing and changes nothing.
test_adopt_gives_developer_from_main_everywhere() {
  fixture
  local main_c main_own tags state kept="$R/.work/item-repos/pocs-fresh-idea.git"
  legacy_repo pocs/fresh-idea
  # The POCs stay tracked by custom/ here: their change not committed would hold the checkout of custom/ on main.
  git -C "$C" checkout -q -- pocs/cache-test/src/app.py
  cr apply custom/tools
  git -C "$C/tools" switch -q main
  git -C "$C/tools" branch -q -D developer
  give_remote "$C" custom
  give_remote "$C/pocs/fresh-idea" fresh-idea
  git -C "$C/pocs/fresh-idea" tag -a -m v1 v1.0.0
  main_c="$(git -C "$C" rev-parse main)"
  main_own="$(git -C "$C/pocs/fresh-idea" rev-parse main)"
  tags="$(git -C "$C/pocs/fresh-idea" tag)"
  cr adopt
  rc_is 0
  has "developer: custom, created from main $(git -C "$C" rev-parse --short main)"
  has "pushed: custom developer"
  has "custom/: the checkout is on developer now (it was on main)"
  has "copy of main: custom/ at $(git -C "$C" rev-parse --short main) in .work/custom-main/, read-only"
  has "made: custom/pocs, one repository on main with"
  has "tags: fresh-idea/v1.0.0"
  has "kept: custom/pocs/fresh-idea had a repository of its own, now .work/item-repos/pocs-fresh-idea.git (its remote $BASE/remotes.$CURRENT/fresh-idea.git stays); when you no longer need it: rm -rf .work/item-repos/pocs-fresh-idea.git (its map .work/item-repos/pocs-fresh-idea.map stays, for the requests of that repository)"
  has "developer: custom/tools, created from main"
  has "custom/tools/: the checkout is on developer now"
  hasnt "custom/tools/log-viewer"
  hasnt "pushed: custom/pocs"
  hasnt "custom/pocs/legacy"
  eq "custom/ on developer" developer "$(git -C "$C" symbolic-ref --short HEAD)"
  eq "main of custom/ did not move" "$main_c" "$(git -C "$C" rev-parse main)"
  eq "developer pushed before the POCs' commit, which is not pushed" "$main_c" "$(remote_ref custom refs/heads/developer)"
  eq "that commit on developer of custom/" "$main_c" "$(git -C "$C" rev-parse developer^)"
  eq "main of the remote did not move" "$main_c" "$(remote_ref custom refs/heads/main)"
  eq "the upstream of developer" origin "$(git -C "$C" config branch.developer.remote)"
  eq "developer of the tools" "$(git -C "$C/tools" rev-parse main)" "$(git -C "$C/tools" rev-parse developer)"
  eq "the checkout of the tools on developer" developer "$(git -C "$C/tools" symbolic-ref --short HEAD)"
  eq "the POCs on developer" developer "$(git -C "$C/pocs" symbolic-ref --short HEAD)"
  eq "the legacy POC's remote gets nothing" none "$(remote_ref fresh-idea refs/heads/developer)"
  eq "the legacy POC's tags as they were, kept" "$tags" "$(git --git-dir="$kept" tag)"
  eq "its main kept" "$main_own" "$(git --git-dir="$kept" rev-parse main)"
  [ ! -e "$C/pocs/legacy/.git" ]; check "the excluded POC untouched" $?
  eq "the copy holds main" "$main_c" "$(cat "$R/.work/custom-main/.aiwp-commit")"
  # A second run: nothing to adopt, nothing printed, nothing changed (offline too: the remotes are not read again).
  state="$(git -C "$C" for-each-ref) $(git -C "$C/pocs" for-each-ref) $(inode_of "$R/.work/custom-main")"
  mv "$BASE/remotes.$CURRENT" "$BASE/remotes.$CURRENT.away"
  cr adopt
  mv "$BASE/remotes.$CURRENT.away" "$BASE/remotes.$CURRENT"
  rc_is 0
  eq "a second run prints nothing" "" "$OUT"
  eq "a second run changes nothing" "$state" \
    "$(git -C "$C" for-each-ref) $(git -C "$C/pocs" for-each-ref) $(inode_of "$R/.work/custom-main")"
}

# product-urgent-fixes BR-7: what adopt cannot do is an attention: line, never forced, and the next run does it:
# custom/ on main with a tracked change (nothing created there, so main and developer never part, and no type becomes
# one repository while custom/ is not on developer), --no-push (the command to push is named); a legacy POC whose
# remote has a developer it lacks stops its type with the command (pocs-tools-type-repos), and once switched its
# developer is brought: on developer of the POCs, not on main.
test_adopt_leaves_what_it_cannot_and_the_next_run_does_it() {
  fixture
  local url other="$BASE/other.$CURRENT"
  legacy_repo pocs/fresh-idea
  # The POCs stay tracked by custom/ here: their change not committed would hold the checkout of custom/ on main.
  git -C "$C" checkout -q -- pocs/cache-test/src/app.py
  cr apply custom/tools
  give_remote "$C" custom
  give_remote "$C/pocs/fresh-idea" fresh-idea
  git -C "$C/tools" switch -q main
  give_remote "$C/tools" tools
  git -C "$C/tools" switch -q developer
  printf 'edited\n' >>"$C/README.md"
  cr adopt --no-push
  rc_is 1
  has "attention: custom/ has changes not committed on main"
  has "attention: developer of custom/tools is not on its remote yet: git -C custom/tools push -u origin developer"
  has "attention: custom/pocs is not one repository yet: it becomes one once custom/ is on developer"
  eq "custom/ stays on main" main "$(git -C "$C" symbolic-ref --short HEAD)"
  eq "no developer in custom/ yet" "" "$(git -C "$C" branch --list developer)"
  eq "its change kept" " M README.md" "$(git -C "$C" status --porcelain --untracked-files=no)"
  eq "nothing pushed" none "$(remote_ref tools refs/heads/developer)"
  [ -d "$C/pocs/fresh-idea/.git" ]; check "the legacy POC untouched" $?
  # The remote of the legacy POC gets developer from elsewhere meanwhile; the change of custom/ is committed on main.
  url="$(git -C "$C/pocs/fresh-idea" remote get-url origin)"
  git clone -q "$url" "$other"
  printf 'dev\n' >"$other/dev.txt"
  git -C "$other" add dev.txt
  git -C "$other" commit -q -m "feat: dev"
  git -C "$other" push -q origin HEAD:refs/heads/developer
  git -C "$C" commit -q -am "docs: edited"
  cr adopt
  rc_is 1
  has "developer: custom, created from main"
  has "pushed: custom developer"
  has "custom/: the checkout is on developer now"
  has "pushed: custom/tools developer"
  has "stop custom/pocs: custom/pocs/fresh-idea has no developer and its remote has one: git -C custom/pocs/fresh-idea switch developer"
  has "attention: custom/pocs is not one repository yet (above): the next aiwp update tries again"
  [ -d "$C/pocs/fresh-idea/.git" ]; check "the legacy POC still in place" $?
  git -C "$C/pocs/fresh-idea" switch -q developer
  cr adopt
  rc_is 0
  has "made: custom/pocs, one repository on main with"
  has "developer one commit ahead with the unreleased work of fresh-idea, checked out"
  eq "the remote's developer is on developer of the POCs" dev "$(git -C "$C/pocs" show developer:fresh-idea/dev.txt)"
  ! git -C "$C/pocs" cat-file -e main:fresh-idea/dev.txt 2>/dev/null; check "and not on main" $?
  git -C "$C/pocs" merge-base --is-ancestor main developer; check "main is an ancestor of developer" $?
  eq "the remote of the legacy POC gets nothing" "$(git -C "$other" rev-parse HEAD)" "$(remote_ref fresh-idea refs/heads/developer)"
  # main of custom/ with commits developer lacks (made on main by hand): it stays on main, named.
  git -C "$C" switch -q main
  printf 'more\n' >>"$C/README.md"
  git -C "$C" commit -q -am "docs: more"
  cr adopt
  rc_is 1
  has "attention: main of custom/ has commits developer lacks: it stays on main"
  eq "still on main" main "$(git -C "$C" symbolic-ref --short HEAD)"
}

# BR-6, AC-6 (the copy): main-copy keeps .work/custom-main/, a read-only copy of main of custom/ (what it tracks only:
# no filled .env, no data folder of a stack), made again when main moves or on --refresh, never through a link; with
# no main it is refused; aiwp-cmds.sh custom-main is the same command. AC-16: each stack of the copy gets the link
# data to its data folder in the checkout, unless main tracks a data entry there; a folder with no compose.yaml none.
test_main_copy_is_a_read_only_copy_of_main() {
  fixture
  local first second
  cr apply
  mkdir -p "$C/my-dockers/notes"
  printf 'services: {}\n' >"$C/my-dockers/notes/compose.yaml"
  printf 'data/\n' >"$C/my-dockers/notes/.gitignore"
  mkdir -p "$C/my-dockers/seeded/data" "$C/my-dockers/plain"
  printf 'services: {}\n' >"$C/my-dockers/seeded/compose.yaml"
  printf 'seed\n' >"$C/my-dockers/seeded/data/seed.sql"
  printf 'notes\n' >"$C/my-dockers/plain/README.md"
  git -C "$C" add my-dockers
  git -C "$C" commit -q -m "feat: the notes stack"
  printf 'TOKEN=local\n' >"$C/my-dockers/notes/.env"
  mkdir -p "$C/my-dockers/notes/data"
  printf 'row\n' >"$C/my-dockers/notes/data/db"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh custom-main 2>&1)"
  RC=$?
  rc_is 0
  has "copy of main: custom/ at"
  has "path: .work/custom-main"
  has "main: $(git -C "$C" rev-parse main)"
  eq "the compose files are in the copy" "services: {}" "$(cat "$R/.work/custom-main/my-dockers/notes/compose.yaml")"
  [ ! -e "$R/.work/custom-main/my-dockers/notes/.env" ] && [ -L "$R/.work/custom-main/my-dockers/notes/data" ]
  check "the filled .env and the data folder stay in the checkout only (data: a link)" $?
  eq "the data link is relative" "../../../../custom/my-dockers/notes/data" \
    "$(readlink "$R/.work/custom-main/my-dockers/notes/data")"
  eq "the data link reaches the checkout's data folder" "$(cd "$C/my-dockers/notes/data" && pwd -P)" \
    "$(cd "$R/.work/custom-main/my-dockers/notes/data" && pwd -P)"
  eq "the data of the checkout through the link" "row" "$(cat "$R/.work/custom-main/my-dockers/notes/data/db")"
  [ -d "$R/.work/custom-main/my-dockers/seeded/data" ] && [ ! -L "$R/.work/custom-main/my-dockers/seeded/data" ]
  check "a data folder main tracks stays as main has it" $?
  [ ! -e "$R/.work/custom-main/my-dockers/plain/data" ] && [ ! -L "$R/.work/custom-main/my-dockers/plain/data" ]
  check "a folder with no compose.yaml gets no data link" $?
  [ ! -e "$R/.work/custom-main/pocs/cache-test" ]; check "the POCs of their own are not in the copy" $?
  eq "a file is read-only" 444 "$(mode_of "$R/.work/custom-main/my-dockers/notes/compose.yaml")"
  eq "a folder is read-only" 555 "$(mode_of "$R/.work/custom-main/my-dockers")"
  eq "the copy's folder is read-only" 555 "$(mode_of "$R/.work/custom-main")"
  first="$(inode_of "$R/.work/custom-main")"
  cr main-copy
  rc_is 0
  hasnt "copy of main:"
  eq "current: not made again" "$first" "$(inode_of "$R/.work/custom-main")"
  # main moves (a promotion): the next call makes it again, swapped in place, the old one gone.
  printf 'services: {app: {}}\n' >"$C/my-dockers/notes/compose.yaml"
  git -C "$C" commit -q -am "feat: notes app"
  cr main-copy
  rc_is 0
  has "copy of main: custom/ at $(git -C "$C" rev-parse --short main)"
  eq "the new main in the copy" "services: {app: {}}" "$(cat "$R/.work/custom-main/my-dockers/notes/compose.yaml")"
  [ -L "$R/.work/custom-main/my-dockers/notes/data" ]; check "the copy made again keeps its data link" $?
  eq "the checkout keeps its data" "row" "$(cat "$C/my-dockers/notes/data/db")"
  second="$(inode_of "$R/.work/custom-main")"
  cr main-copy --refresh
  rc_is 0
  has "copy of main:"
  [ "$second" != "$(inode_of "$R/.work/custom-main")" ]; check "--refresh makes it again" $?
  eq "no folder left beside it" ".work/custom-main" "$(cd "$R" && find .work -mindepth 1 -maxdepth 1 | LC_ALL=C sort | tr '\n' ' ' | sed 's/ $//')"
  eq "the checkout keeps its .env" "TOKEN=local" "$(cat "$C/my-dockers/notes/.env")"
  # The commit a promotion published, given by its sha.
  OUT="$(cd "$R" && bash scripts/custom-repos.sh _main-copy "$(git -C "$C" rev-parse main~1)" 2>&1)"
  RC=$?
  rc_is 0
  eq "the copy of that commit" "services: {}" "$(cat "$R/.work/custom-main/my-dockers/notes/compose.yaml")"
  # Refusals: a link in its place, custom/ with no main.
  chmod -R u+w "$R/.work/custom-main" && rm -rf "$R/.work/custom-main"
  mkdir -p "$BASE/elsewhere.$CURRENT"
  ln -s "$BASE/elsewhere.$CURRENT" "$R/.work/custom-main"
  cr main-copy
  rc_is 1
  has "is a link"
  eq "nothing written through the link" "" "$(ls -A "$BASE/elsewhere.$CURRENT")"
  rm "$R/.work/custom-main"
  git -C "$C" branch -q -m main trunk
  cr main-copy
  rc_is 1
  has "custom/ has no main"
  cr main-copy --bogus
  rc_is 2
}

# my-dockers-folder BR-3, AC-5: a main of custom/ with no my-dockers/ but the old my-docker/: each stack of the copy's
# my-docker/ links its data to custom/my-dockers/<stack>/data; a copy at the same commit holding the old link (made by
# an older core) is made again; a main holding both folders links only my-dockers/.
test_main_copy_of_a_legacy_main_links_to_the_new_folder() {
  fixture
  cr apply
  mkdir -p "$C/my-docker/redis" "$C/my-dockers/redis"
  printf 'name: my-docker-redis\n' >"$C/my-docker/redis/compose.yaml"
  git -C "$C" add my-docker
  git -C "$C" commit -q -m "feat: the redis stack"
  printf 'KEY=new\n' >"$C/my-dockers/redis/.env"
  cr main-copy
  rc_is 0
  eq "AC-5: the old folder of the copy links to custom/my-dockers/redis/data" "../../../../custom/my-dockers/redis/data" \
    "$(readlink "$R/.work/custom-main/my-docker/redis/data")"
  [ ! -e "$R/.work/custom-main/my-dockers" ]; check "no my-dockers/ made in the copy" $?
  # A copy an older core made: the same commit, its link to the old folder; the next call makes it again.
  chmod u+w "$R/.work/custom-main/my-docker/redis"
  rm "$R/.work/custom-main/my-docker/redis/data"
  ln -s "../../../../custom/my-docker/redis/data" "$R/.work/custom-main/my-docker/redis/data"
  chmod a-w "$R/.work/custom-main/my-docker/redis"
  cr main-copy
  rc_is 0
  has "copy of main: custom/ at"
  eq "a stale data link: the copy made again" "../../../../custom/my-dockers/redis/data" \
    "$(readlink "$R/.work/custom-main/my-docker/redis/data")"
  cr main-copy
  hasnt "copy of main:"
  # main holds both folders (the rename promoted, an old file left): the copy reads my-dockers/ only.
  mkdir -p "$C/my-dockers/cache"
  printf 'name: my-dockers-cache\n' >"$C/my-dockers/cache/compose.yaml"
  git -C "$C" add my-dockers/cache/compose.yaml
  git -C "$C" commit -q -m "feat: the cache stack"
  cr main-copy
  rc_is 0
  eq "my-dockers/ linked" "../../../../custom/my-dockers/cache/data" "$(readlink "$R/.work/custom-main/my-dockers/cache/data")"
  [ ! -L "$R/.work/custom-main/my-docker/redis/data" ]; check "the old folder beside it gets no link" $?
}

# --- the migration of an older workspace (pocs-tools-type-repos BR-6, AC-4, AC-5): one fixture, built once and saved;
# git goes back where it can, the saved copy is restored where a .git moved.

MIG="$BASE/mig"
# The fixed date of every commit the migration makes, so two runs give the same shas.
MIG_DATE="1700009000 +0000"
# git with author and committer at the fixed date $1 (seconds).
git_at() { GIT_AUTHOR_DATE="$1 +0000" GIT_COMMITTER_DATE="$1 +0000" git "${@:2}"; }
# custom-repos.sh in the migration fixture, at the fixed date.
crm() {
  R="$MIG/ws"
  C="$R/custom"
  OUT="$(cd "$R" && GIT_AUTHOR_DATE="$MIG_DATE" GIT_COMMITTER_DATE="$MIG_DATE" bash scripts/custom-repos.sh "$@" 2>&1)"
  RC=$?
}

# The workspace of an older core, built once in $MIG (ws/ and the remote of a tool), and saved in $MIG.saved:
#   custom/            on developer; *.env and node_modules/ ignored.
#   pocs/cache-test    tracked by custom/ (3 commits); on disk a .env (ignored) and an untracked draft.
#   tools/log-viewer   a repository of its own: main (2 commits, the lightweight tag v0.0.1, the annotated v0.1.0),
#                      developer 2 commits beyond (unreleased), checked out; a branch spike; build/ ignored by its
#                      .git/info/exclude, an untracked notes.txt and .env (custom/ ignored *.env, it did not); a
#                      remote holding main, developer and the tags; a stash, a note on its first commit, and colors.sh
#                      staged in one version and changed again on disk.
#   tools/fmt-tool     a repository of its own with main only, checked out, no remote, no tag; custom/ neither
#                      tracks nor ignores it.
mig_fixture() {
  if [ -d "$MIG.saved" ]; then
    mig_restore
    return 0
  fi
  local r="$MIG/ws" c="$MIG/ws/custom" lv="$MIG/ws/custom/tools/log-viewer" fmt="$MIG/ws/custom/tools/fmt-tool"
  local header='# POCs and tools that are repositories of their own (scripts/custom-repos.sh)'
  mkdir -p "$r/scripts/lib" "$r/migrations" "$MIG/remote"
  cp "$SCRIPTS/custom-repos.sh" "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/git-flow.py" "$SCRIPTS/git-flow.json" \
    "$SCRIPTS/type-repo.py" "$r/scripts/"
  cp "$SCRIPTS/lib/projects.sh" "$SCRIPTS/lib/item-history.sh" "$SCRIPTS/lib/type-legacy.sh" \
    "$SCRIPTS/lib/type-journal.sh" "$r/scripts/lib/"
  printf '0.2.0\n' >"$r/VERSION"
  git init -q -b developer "$c"
  printf '*.env\nnode_modules/\n' >"$c/.gitignore"
  printf '# custom\n' >"$c/README.md"
  git -C "$c" add -A
  git_at 1700000000 -C "$c" commit -q -m "chore: start the custom layer"
  mkdir -p "$c/pocs/cache-test"
  printf 'v1\n' >"$c/pocs/cache-test/app.py"
  git -C "$c" add -A
  git_at 1700000100 -C "$c" commit -q -m "feat: cache-test"
  printf '# cache-test\n' >"$c/pocs/cache-test/README.md"
  git -C "$c" add -A
  git_at 1700000200 -C "$c" commit -q -m "docs: cache-test"
  printf 'v2\n' >"$c/pocs/cache-test/app.py"
  git -C "$c" add -A
  git_at 1700000300 -C "$c" commit -q -m "feat: cache-test v2"
  printf 'TOKEN=local\n' >"$c/pocs/cache-test/.env"
  printf 'draft\n' >"$c/pocs/cache-test/draft.txt"
  # log-viewer, a repository of its own with a remote.
  git init -q -b main "$lv"
  printf 'build/\n' >"$lv/.git/info/exclude"
  printf '# log-viewer\n' >"$lv/README.md"
  git -C "$lv" add -A
  git_at 1700001000 -C "$lv" commit -q -m "feat: log-viewer"
  git -C "$lv" tag v0.0.1
  printf '# Changelog\n\n## [0.1.0] - 2026-11-01\n\n- First.\n' >"$lv/CHANGELOG.md"
  git -C "$lv" add -A
  git_at 1700001100 -C "$lv" commit -q -m "docs: log-viewer 0.1.0"
  git_at 1700001150 -C "$lv" tag -a -m "log-viewer 0.1.0" v0.1.0
  git -C "$lv" switch -q -c spike
  printf 'spike\n' >"$lv/spike.sh"
  git -C "$lv" add -A
  git_at 1700001400 -C "$lv" commit -q -m "wip: spike"
  git -C "$lv" switch -q -c developer main
  printf 'filter\n' >"$lv/filter.sh"
  git -C "$lv" add -A
  git_at 1700001200 -C "$lv" commit -q -m "feat: filter"
  printf 'colors\n' >"$lv/colors.sh"
  git -C "$lv" add -A
  git_at 1700001300 -C "$lv" commit -q -m "feat: colors"
  git init -q --bare -b main "$MIG/remote/log-viewer.git"
  git -C "$lv" remote add origin "$MIG/remote/log-viewer.git"
  git -C "$lv" push -q origin main developer --tags
  printf 'filter wip\n' >"$lv/filter.sh"
  git_at 1700001500 -C "$lv" stash -q
  git_at 1700001600 -C "$lv" notes add -m "reviewed" v0.0.1
  printf 'colors staged\n' >"$lv/colors.sh"
  git -C "$lv" add colors.sh
  printf 'colors on disk\n' >"$lv/colors.sh"
  mkdir -p "$lv/build"
  printf 'binary\n' >"$lv/build/out.bin"
  printf 'notes\n' >"$lv/notes.txt"
  printf 'KEY=1\n' >"$lv/.env"
  # fmt-tool, a repository of its own with main only.
  git init -q -b main "$fmt"
  printf '# fmt-tool\n' >"$fmt/README.md"
  git -C "$fmt" add -A
  git_at 1700002000 -C "$fmt" commit -q -m "feat: fmt-tool"
  printf '\n%s\n/tools/log-viewer/\n' "$header" >>"$c/.gitignore"
  git -C "$c" add .gitignore
  git_at 1700000900 -C "$c" commit -q -m "chore(custom): the tools of their own"
  cp -a "$MIG" "$MIG.saved"
}
# Puts the saved fixture back in $MIG.
mig_restore() {
  chmod -R u+w "$MIG" 2>/dev/null
  rm -rf "$MIG"
  cp -a "$MIG.saved" "$MIG"
}
# The git dir of a legacy tool now: in its folder, else kept in .work/item-repos/.
mig_gitdir() {
  if [ -d "$C/tools/$1/.git" ]; then echo "$C/tools/$1/.git"; else echo "$R/.work/item-repos/tools-$1.git"; fi
}
# What the person had, for the checks after a stop: every commit and ref of each legacy tool, HEAD of custom/ and the
# content of every file of custom/ (the .git folders and custom/.gitignore out).
mig_original() {
  local n
  for n in fmt-tool log-viewer; do
    git --git-dir="$(mig_gitdir "$n")" for-each-ref --format='%(objectname) %(refname)' refs/heads refs/tags
    git --git-dir="$(mig_gitdir "$n")" rev-list --all
  done
  git -C "$C" rev-parse HEAD
  files_digest
}
# Checks that every commit, ref and file of the original state (mig_original printed it in $1) is still there: each
# legacy tool's refs as they were (in its folder or kept), its commits, the commit of custom/ in its history, every
# file with its content.
mig_nothing_lost() { # original, label
  local line sha ref n refs=""
  for n in fmt-tool log-viewer; do
    refs+="$(git --git-dir="$(mig_gitdir "$n")" for-each-ref --format='%(objectname) %(refname)' refs/heads refs/tags)"$'\n'
  done
  while IFS= read -r line; do
    sha="${line%% *}"
    ref="${line#* }"
    case "$line" in
      *' refs/'*) case "$refs" in *"$line"*) ;; *) check "$2: the ref $ref is gone or moved" 1 ;; esac ;;
      ./* | *' ./'*) ;;
      *)
        git --git-dir="$(mig_gitdir log-viewer)" cat-file -e "$sha^{commit}" 2>/dev/null ||
          git --git-dir="$(mig_gitdir fmt-tool)" cat-file -e "$sha^{commit}" 2>/dev/null ||
          git -C "$C" merge-base --is-ancestor "$sha" HEAD 2>/dev/null || check "$2: the commit $sha is gone" 1
        ;;
    esac
  done <<<"$1"
  eq "$2: every file with its content" "$(printf '%s\n' "$1" | grep ' \./')" "$(files_digest)"
}
# The records a run ends with: the refs, HEAD and status of each type repository, HEAD, .gitignore and status of
# custom/, the refs of each kept repository and the listing of .work/item-repos/, and no work folder left.
mig_records() {
  local t k
  for t in pocs tools; do
    git -C "$C/$t" for-each-ref --format='%(objectname) %(refname)'
    git -C "$C/$t" symbolic-ref HEAD
    status_of "$C/$t"
  done
  git -C "$C" rev-parse HEAD
  cat "$C/.gitignore"
  status_of "$C"
  for k in "$R/.work/item-repos"/*; do
    echo "${k##*/}"
    [ ! -d "$k" ] || git --git-dir="$k" for-each-ref --format='%(objectname) %(refname)' refs/heads refs/tags
  done
  [ ! -e "$R/.work/type-repos" ] || find "$R/.work/type-repos" -mindepth 1
}

# AC-4 (with the stop reasons, the remote, a failure after the switch and a second run): a POC tracked by custom/ and
# tools that are repositories of their own (one with commits, the tag v0.1.0, unreleased work on developer, another
# branch, a stash, a note, a staged version and a remote; one custom/ neither tracks nor ignores). plan names what
# apply brings; a checkout on another branch, a linked worktree, a name git refuses in a ref or a remote ahead stops
# the tools, a staged change of custom/ under pocs/ the POCs, nothing changed (a stale worktree entry does not); a failure of the proof in place (a remote that cannot
# be read, said) puts everything back; then apply brings both types: every commit, the tags <tool>/<tag> on the
# rewritten commits, the unreleased work on developer and not on main, the older repositories kept with their remote,
# which gets nothing; what is not brought named, each kind with the command that shows it, and the kept: line says
# what the kept repository still holds before the command that removes it (its map stays); the local ignored files
# stay ignored, the untracked ones untracked; a second run changes nothing.
test_apply_brings_tracked_and_own_repos_into_type_repos_ac4() {
  local lv original state digest old main dev
  mig_fixture
  R="$MIG/ws"
  C="$R/custom"
  lv="$C/tools/log-viewer"
  original="$(mig_original)"
  state="$(custom_state)"
  digest="$(files_digest)"
  crm plan
  rc_is 0
  has "make custom/pocs: 1 item(s) (cache-test), 3 commit(s) of its history from custom/"
  has "make custom/tools: 2 item(s): 0 from custom/ (0 commit(s)), 2 repositories of their own (2 tag(s) become <item>/<tag>), 0 never committed"
  # Nothing guessed: a checkout on another branch stops the tools until it is on developer.
  git -C "$lv" symbolic-ref HEAD refs/heads/spike
  crm apply custom/tools
  rc_is 1
  has "stop custom/tools: custom/tools/log-viewer is on the branch spike, not developer"
  git -C "$lv" symbolic-ref HEAD refs/heads/developer
  # A linked worktree: the switch would break it.
  git -C "$lv" worktree add -q --detach "$MIG/wt-live"
  crm apply custom/tools
  rc_is 1
  has "stop custom/tools: custom/tools/log-viewer has 1 linked worktree(s), which the switch would break: git -C custom/tools/log-viewer worktree list, then commit what each holds and remove it (git -C custom/tools/log-viewer worktree remove <path>)"
  git -C "$lv" worktree remove "$MIG/wt-live"
  # A name git refuses in a ref.
  mkdir -p "$C/tools/x.lock/.git"
  crm apply custom/tools
  rc_is 1
  has "stop custom/tools: custom/tools/x.lock: git refuses the name x.lock in a ref, and its tags become x.lock/<tag>: rename its folder"
  rm -rf "$C/tools/x.lock"
  # A staged change of custom/ under pocs/: the POCs wait, in plan and apply; the staged version stays in the index.
  printf 'v3 staged\n' >"$C/pocs/cache-test/app.py"
  git -C "$C" add pocs/cache-test/app.py
  printf 'v2\n' >"$C/pocs/cache-test/app.py"
  crm plan
  rc_is 1
  has "stop custom/pocs: custom/ has staged changes under pocs/ (git -C custom diff --cached -- pocs): commit them (git -C custom commit) or unstage them (git -C custom restore --staged -- pocs) first"
  crm apply custom/pocs
  rc_is 1
  has "stop custom/pocs: custom/ has staged changes under pocs/ (git -C custom diff --cached -- pocs): commit them (git -C custom commit) or unstage them (git -C custom restore --staged -- pocs) first"
  eq "the staged version still in the index" "v3 staged" "$(git -C "$C" show :pocs/cache-test/app.py)"
  git -C "$C" restore --staged pocs/cache-test/app.py
  # The remote's developer ahead of the local one: a stop naming the command; the remote goes back by git.
  old="$(git -C "$MIG/remote/log-viewer.git" rev-parse developer)"
  git -C "$MIG/remote/log-viewer.git" update-ref refs/heads/developer \
    "$(printf 'remote work\n' | git -C "$MIG/remote/log-viewer.git" commit-tree "$old^{tree}" -p "$old")"
  crm apply custom/tools
  rc_is 1
  has "stop custom/tools: custom/tools/log-viewer: developer of its remote has commits the local developer lacks: git -C custom/tools/log-viewer merge --ff-only origin/developer"
  git -C "$MIG/remote/log-viewer.git" update-ref refs/heads/developer "$old"
  eq "nothing changed by the stops" "$state" "$(custom_state)"
  eq "no file changed by the stops" "$digest" "$(files_digest)"
  # The proof in place fails (the test hook), the remote cannot be read: everything put back as it was.
  git -C "$lv" remote set-url origin "$MIG/remote/none.git"
  OUT="$(cd "$R" && AIWP_TEST_FAIL_AT=proof GIT_AUTHOR_DATE="$MIG_DATE" GIT_COMMITTER_DATE="$MIG_DATE" \
    bash scripts/custom-repos.sh apply custom/tools 2>&1)"
  RC=$?
  git -C "$lv" remote set-url origin "$MIG/remote/log-viewer.git"
  rc_is 1
  has "attention: the remote of custom/tools/log-viewer could not be read: its developer, main and tags are brought as they are here"
  has "failed: custom/tools: everything was put back as it was"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "files as they were" "$digest" "$(files_digest)"
  [ -d "$lv/.git" ] && [ -d "$C/tools/fmt-tool/.git" ] && [ ! -e "$C/tools/.git" ]; check "each .git back in place" $?
  eq "the staged version back in its index" "colors staged" "$(git -C "$lv" show :colors.sh)"
  [ ! -e "$R/.work/type-repos/tools" ] && [ -z "$(ls -A "$R/.work/item-repos" 2>/dev/null)" ]; check "no work folder, nothing kept" $?
  eq "the legacy tool's core.bare back" false "$(git -C "$lv" config core.bare)"
  mig_nothing_lost "$original" "after the failure"
  # The run: both types become one repository each; a stale worktree entry (its folder gone) is no stop.
  git -C "$lv" worktree add -q --detach "$MIG/wt-stale"
  rm -rf "$MIG/wt-stale"
  crm apply
  rc_is 0
  has "made: custom/pocs, one repository on main with 3 commit(s) holding cache-test, developer on the same commit and checked out"
  has "made: custom/tools, one repository on main with"
  has "holding fmt-tool, log-viewer, developer one commit ahead with the unreleased work of log-viewer, checked out"
  has "tags: log-viewer/v0.0.1 log-viewer/v0.1.0"
  has "attention: custom/tools/log-viewer: the branch spike is not brought; it stays in the kept repository .work/item-repos/tools-log-viewer.git"
  has "attention: custom/tools/log-viewer: its stash (1 entry(ies)) is not brought; it stays in the kept repository .work/item-repos/tools-log-viewer.git: git --git-dir=.work/item-repos/tools-log-viewer.git reflog show refs/stash"
  has "attention: custom/tools/log-viewer: its refs refs/notes/ (1) are not brought; they stay in the kept repository .work/item-repos/tools-log-viewer.git: git --git-dir=.work/item-repos/tools-log-viewer.git for-each-ref refs/notes/"
  has "attention: custom/tools/log-viewer: the staged version of colors.sh is not brought (the files on disk are); it stays in the index of the kept repository .work/item-repos/tools-log-viewer.git: git --git-dir=.work/item-repos/tools-log-viewer.git diff --cached"
  has "kept: custom/tools/log-viewer had a repository of its own, now .work/item-repos/tools-log-viewer.git (its remote $MIG/remote/log-viewer.git stays); it still holds what is nowhere else: the branches spike; the stash (1); the refs refs/notes/ (1); the staged version of colors.sh; when you no longer need it: rm -rf .work/item-repos/tools-log-viewer.git (its map .work/item-repos/tools-log-viewer.map stays, for the requests of that repository)"
  has "kept: custom/tools/fmt-tool had a repository of its own, now .work/item-repos/tools-fmt-tool.git; when you no longer need it: rm -rf .work/item-repos/tools-fmt-tool.git (its map .work/item-repos/tools-fmt-tool.map stays, for the requests of that repository)"
  has "attention: custom/tools has 3 path(s) not committed (git -C custom/tools status)"
  eq "the note in the kept repository" reviewed "$(git --git-dir="$R/.work/item-repos/tools-log-viewer.git" notes show v0.0.1)"
  eq "the staged version in its index" "colors staged" "$(git --git-dir="$R/.work/item-repos/tools-log-viewer.git" show :colors.sh)"
  eq "the stash in it" "filter wip" "$(git --git-dir="$R/.work/item-repos/tools-log-viewer.git" show refs/stash:filter.sh)"
  eq "every commit of log-viewer, with its message" "$(printf 'feat: colors\nfeat: filter\ndocs: log-viewer 0.1.0\nfeat: log-viewer')" \
    "$(git -C "$C/tools" log --format=%s developer -- log-viewer/ | grep -v '^chore(custom)')"
  eq "the tag on the commit holding the old v0.1.0" "$(git --git-dir="$R/.work/item-repos/tools-log-viewer.git" rev-parse 'v0.1.0^{tree}')" \
    "$(git -C "$C/tools" rev-parse 'log-viewer/v0.1.0^{commit}:log-viewer')"
  eq "annotated, named for the item" "tag log-viewer/v0.1.0" "$(git -C "$C/tools" cat-file tag log-viewer/v0.1.0 | sed -n 3p)"
  eq "its tagger kept" "$(git --git-dir="$R/.work/item-repos/tools-log-viewer.git" cat-file tag v0.1.0 | sed -n 4p)" \
    "$(git -C "$C/tools" cat-file tag log-viewer/v0.1.0 | sed -n 4p)"
  eq "the lightweight tag" commit "$(git -C "$C/tools" cat-file -t log-viewer/v0.0.1)"
  main="$(git -C "$C/tools" rev-parse main)"
  dev="$(git -C "$C/tools" rev-parse developer)"
  ! git -C "$C/tools" cat-file -e "main:log-viewer/filter.sh" 2>/dev/null; check "main holds no unreleased work" $?
  eq "developer holds it" filter "$(git -C "$C/tools" show developer:log-viewer/filter.sh)"
  git -C "$C/tools" merge-base --is-ancestor "$main" "$dev"; check "main is an ancestor of developer" $?
  eq "main holds log-viewer at its main" "$(git -C "$C/tools" rev-parse 'log-viewer/v0.1.0^{commit}:log-viewer')" \
    "$(git -C "$C/tools" rev-parse main:log-viewer)"
  eq "fmt-tool on both" "$(git -C "$C/tools" rev-parse main:fmt-tool)" "$(git -C "$C/tools" rev-parse developer:fmt-tool)"
  eq "the checkout on developer" developer "$(git -C "$C/tools" symbolic-ref --short HEAD)"
  eq "the disk as it was, the untracked untracked, the ignored ignored" \
    "$(printf ' M log-viewer/colors.sh\n?? log-viewer/.env\n?? log-viewer/notes.txt')" \
    "$(status_of "$C/tools")"
  git -C "$C/tools" check-ignore -q log-viewer/build/out.bin; check "build/ still ignored" $?
  eq "the POC's draft stays untracked" "?? cache-test/draft.txt" "$(status_of "$C/pocs")"
  eq "the remote of the older repository gets nothing" "$(git -C "$MIG.saved/remote/log-viewer.git" for-each-ref)" \
    "$(git -C "$MIG/remote/log-viewer.git" for-each-ref)"
  eq "the kept repository keeps its remote" "$MIG/remote/log-viewer.git" \
    "$(git --git-dir="$R/.work/item-repos/tools-log-viewer.git" remote get-url origin)"
  eq "and its spike" "wip: spike" "$(git --git-dir="$R/.work/item-repos/tools-log-viewer.git" log -1 --format=%s spike)"
  eq "custom/ ignores each type, no line per item left" "$(printf '*.env\nnode_modules/\n\n# The repositories of the POCs and the tools (scripts/custom-repos.sh)\n/pocs/\n/tools/')" \
    "$(cat "$C/.gitignore")"
  eq "custom/ clean" "" "$(git -C "$C" status --porcelain)"
  mig_nothing_lost "$original" "after the run"
  # A second run changes nothing; plan names the kept repositories while they exist.
  state="$(mig_records)"
  crm apply
  rc_is 0
  hasnt "made:"
  eq "a second run changes nothing" "$state" "$(mig_records)"
  crm plan
  rc_is 0
  has "done custom/tools: one repository, ignored by custom/"
  has "kept: custom/tools/log-viewer had a repository of its own, now .work/item-repos/tools-log-viewer.git (its remote $MIG/remote/log-viewer.git stays); it still holds what is nowhere else: the branches spike; the stash (1)"
  hasnt "embedded"
  mig_records >"$BASE/mig.reference"
}

# AC-5: a stop of one type leaves the other going on (the POCs made while a tool has a linked worktree); a failure
# halfway through the second move of a .git puts everything back; then the migration stopped at each point of the
# switch, after each step, between each journal line and its step and inside the removal of the work folder, one after
# the other (each run killed at the next point, after it took up the stop before), then a plain run: after each stop
# every commit, ref and file is still there, and the end is the same as the run with no stop (the reference AC-4
# recorded). Then, killed at gitignore, what the person does meanwhile stays: a file staged outside the type stays
# staged and the run ends as one with no stop; a commit made in custom/ stays, one commit taking the switch back on it,
# and the run ends with the same repository of the tools.
test_apply_stopped_at_each_point_ends_as_a_run_with_no_stop_ac5() {
  local point original state digest tools mine
  [ -f "$BASE/mig.reference" ] || test_apply_brings_tracked_and_own_repos_into_type_repos_ac4 >/dev/null
  mig_restore
  R="$MIG/ws"
  C="$R/custom"
  git -C "$C/tools/log-viewer" worktree add -q --detach "$MIG/wt-live"
  crm apply
  rc_is 1
  has "made: custom/pocs, one repository on main with 3 commit(s)"
  has "stop custom/tools: custom/tools/log-viewer has 1 linked worktree(s)"
  git -C "$C/tools/log-viewer" worktree remove "$MIG/wt-live"
  original="$(mig_original)"
  state="$(custom_state)"
  digest="$(files_digest)"
  OUT="$(cd "$R" && AIWP_TEST_FAIL_AT=moved:log-viewer GIT_AUTHOR_DATE="$MIG_DATE" GIT_COMMITTER_DATE="$MIG_DATE" \
    bash scripts/custom-repos.sh apply custom/tools 2>&1)"
  RC=$?
  rc_is 1
  has "failed: custom/tools: everything was put back as it was"
  eq "custom/ as it was after the second move failed" "$state" "$(custom_state)"
  eq "files as they were" "$digest" "$(files_digest)"
  [ -d "$C/tools/log-viewer/.git" ] && [ -d "$C/tools/fmt-tool/.git" ] && [ ! -e "$C/tools/.git" ] &&
    [ ! -e "$R/.work/type-repos" ] && [ -z "$(ls -A "$R/.work/item-repos" 2>/dev/null)" ]
  check "each .git back, no work folder, nothing kept" $?
  eq "core.bare back" false "$(git -C "$C/tools/log-viewer" config core.bare)"
  mig_nothing_lost "$original" "after the second move failed"
  for point in built journal:committed committed gitignore journal:moved:fmt-tool moved:fmt-tool \
    journal:moved:log-viewer moved:log-viewer journal:installed installed proved removing; do
    OUT="$(cd "$R" && AIWP_TEST_DIE_AT="$point" GIT_AUTHOR_DATE="$MIG_DATE" GIT_COMMITTER_DATE="$MIG_DATE" \
      bash scripts/custom-repos.sh apply custom/tools 2>&1)"
    RC=$?
    [ "$RC" -eq 137 ]; check "killed at $point" $?
    if [ "$point" = removing ]; then
      has "resumed: custom/tools: the migration a run left halfway is finished"
      has "made: custom/tools"
      [ -d "$R/.work/type-repos/.removing-tools" ] && [ ! -e "$R/.work/type-repos/tools" ]
      check "only the folder being removed left, never a journal to resume" $?
    else
      [ -d "$R/.work/type-repos/tools" ]; check "its journal left at $point" $?
    fi
    mig_nothing_lost "$original" "killed at $point"
  done
  crm apply custom/tools
  rc_is 0
  has "done custom/tools: one repository, ignored by custom/"
  eq "the same end as a run with no stop" "$(cat "$BASE/mig.reference")" "$(mig_records)"
  mig_nothing_lost "$original" "at the end"
  tools="$(git -C "$C/tools" for-each-ref --format='%(objectname) %(refname)')"
  # Killed at gitignore, then a file staged outside the type: it stays staged, and the run ends as one with no stop.
  mig_restore
  crm apply custom/pocs
  mig_die_at gitignore
  printf 'mine\n' >>"$C/README.md"
  git -C "$C" add README.md
  crm apply custom/tools
  rc_is 0
  has "made: custom/tools"
  eq "the staged version kept" "$(printf '# custom\nmine')" "$(git -C "$C" show :README.md)"
  git -C "$C" reset -q -- README.md
  git -C "$C" checkout -q -- README.md
  eq "then the same end as a run with no stop" "$(cat "$BASE/mig.reference")" "$(mig_records)"
  # Killed at gitignore, then a commit made in custom/: it stays, one commit takes the switch back on it, the run ends.
  mig_restore
  crm apply custom/pocs
  mig_die_at gitignore
  printf 'mine\n' >>"$C/README.md"
  git -C "$C" add README.md
  git -C "$C" commit -q -m "docs: mine"
  mine="$(git -C "$C" rev-parse HEAD)"
  crm apply custom/tools
  rc_is 0
  has "made: custom/tools"
  git -C "$C" merge-base --is-ancestor "$mine" HEAD; check "the commit made meanwhile kept" $?
  eq "after it, the switch taken back, then made again" \
    "$(printf 'chore(custom): tools becomes one repository\nchore(custom): tools back into custom/')" \
    "$(git -C "$C" log --format=%s "$mine..HEAD")"
  eq "the same repository of the tools" "$tools" "$(git -C "$C/tools" for-each-ref --format='%(objectname) %(refname)')"
  eq "custom/ clean" "" "$(git -C "$C" status --porcelain)"
}

# Runs apply custom/tools in the migration fixture killed at a point (AIWP_TEST_DIE_AT), checking it was.
mig_die_at() {
  OUT="$(cd "$R" && AIWP_TEST_DIE_AT="$1" GIT_AUTHOR_DATE="$MIG_DATE" GIT_COMMITTER_DATE="$MIG_DATE" \
    bash scripts/custom-repos.sh apply custom/tools 2>&1)"
  RC=$?
  rc_is 137
}

only=""
while [ $# -gt 0 ]; do
  case "$1" in
    --only) [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }; only="$2"; shift ;;
    *) echo "error: unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi

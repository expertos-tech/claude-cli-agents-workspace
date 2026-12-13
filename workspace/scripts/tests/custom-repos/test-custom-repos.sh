#!/usr/bin/env bash
# Tests of scripts/custom-repos.sh (BR-34, AC-13 of the git flow; migrations/0.2.0.md) in a throwaway workspace: a
# custom/ repo with history holding POCs and tools (one with a merge, one with local ignored files and changes not
# committed, one never committed, one excluded, one already a repository), each made a repository of its own; a second
# run, a failure midway, the undo, the tags of published versions, open of a POC of its own and its state.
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
#   tools/own-repo    already a git repository with its own commit, untracked in custom/.
fixture() {
  R="$BASE/ws.$CURRENT"
  C="$R/custom"
  rm -rf "$R"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/migrations"
  cp "$SCRIPTS/custom-repos.sh" "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-project-state.sh" "$SCRIPTS/git-flow.py" \
    "$SCRIPTS/git-flow.json" "$R/scripts/"
  cp "$SCRIPTS/lib/projects.sh" "$SCRIPTS/lib/flow-hooks.sh" "$SCRIPTS/lib/index-driver.sh" "$R/scripts/lib/"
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
  git init -q -b main "$C/tools/own-repo"
  printf 'own\n' >"$C/tools/own-repo/file.txt"
  git -C "$C/tools/own-repo" add -A
  git -C "$C/tools/own-repo" commit -q -m "own first"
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

# plan reads only and names what apply does to each item.
test_plan_reads_only() {
  fixture
  local state digest
  state="$(custom_state)"
  digest="$(files_digest)"
  cr plan
  rc_is 0
  has "convert pocs/cache-test: 5 commit(s) of its history"
  has "convert tools/log-viewer: 2 commit(s) of its history"
  has "convert pocs/fresh-idea: never committed, one initial commit"
  has "skip pocs/legacy: ignored by custom/ (outside this workspace)"
  has "ignore tools/own-repo: already a repository, custom/ starts ignoring it"
  eq "custom/ unchanged" "$state" "$(custom_state)"
  eq "files unchanged" "$digest" "$(files_digest)"
  [ ! -e "$C/pocs/cache-test/.git" ]; check "no repository made" $?
}

# AC-13: each POC and tool becomes its own repository with the history of its folder; custom/ ignores it; the trees,
# the local ignored files and the changes not committed are intact; nothing is lost.
test_apply_makes_each_a_repository() {
  fixture
  local digest p
  digest="$(files_digest)"
  cr apply
  rc_is 0
  has "converted: custom/pocs/cache-test, a repository of its own on main with 5 commit(s)"
  has "converted: custom/tools/log-viewer, a repository of its own on main with 2 commit(s)"
  has "converted: custom/pocs/fresh-idea, a repository of its own on main with 1 commit(s)"
  has "ignored: custom/tools/own-repo, already a repository"
  has "skip pocs/legacy"
  has "attention: nothing was pushed"
  eq "nothing lost or changed on disk" "$digest" "$(files_digest)"
  for p in pocs/cache-test tools/log-viewer pocs/fresh-idea tools/own-repo; do
    eq "$p is a repository" "$C/$p" "$(git -C "$C/$p" rev-parse --show-toplevel)"
    # product-urgent-fixes BR-7: a repository apply makes is born with developer on main, checked out; one that was
    # already a repository is left to adopt.
    if [ "$p" = tools/own-repo ]; then
      eq "$p on main" main "$(git -C "$C/$p" symbolic-ref --short HEAD)"
      eq "$p left as it was" "" "$(git -C "$C/$p" branch --list developer)"
    else
      eq "$p on developer" developer "$(git -C "$C/$p" symbolic-ref --short HEAD)"
      eq "$p born with developer on main" "$(git -C "$C/$p" rev-parse main)" "$(git -C "$C/$p" rev-parse -q --verify developer)"
    fi
    git -C "$C" check-ignore -q -- "$p/"; check "custom/ ignores $p" $?
    grep -qxF "/$p/" "$C/.gitignore"; check "the line of $p" $?
    eq "custom/ no longer tracks $p" "" "$(git -C "$C" ls-files -- "$p")"
  done
  # The history of the folder: the same commits (subject, author, dates), the merge included, and the same tree.
  for p in pocs/cache-test tools/log-viewer; do
    eq "history of $p" "$(git -C "$C" log --format='%s|%an|%ad|%cd|%p' --date=raw "$BEFORE" -- "$p" | sed 's/|[0-9a-f ]*$//')" \
      "$(git -C "$C/$p" log --format='%s|%an|%ad|%cd|%p' --date=raw | sed 's/|[0-9a-f ]*$//')"
    eq "tree of $p" "$(git -C "$C" rev-parse "$BEFORE:$p")" "$(git -C "$C/$p" rev-parse 'HEAD^{tree}')"
  done
  eq "the merge is a merge" 2 "$(git -C "$C/pocs/cache-test" log -1 --format=%p --grep='merge side' | wc -w | tr -d ' ')"
  # The changes not committed stay changes; ignored local files stay ignored, on disk.
  eq "status of cache-test" "$(printf ' M src/app.py\n?? draft.txt')" "$(status_of "$C/pocs/cache-test")"
  git -C "$C/pocs/cache-test" check-ignore -q .env; check "the .env stays ignored" $?
  git -C "$C/pocs/cache-test" check-ignore -q node_modules/dep/index.js; check "node_modules stays ignored" $?
  eq "status of log-viewer" "" "$(status_of "$C/tools/log-viewer")"
  git -C "$C/tools/log-viewer" check-ignore -q build/out.bin; check "build/ of the line with a slash stays ignored" $?
  # Never committed: one commit of what is on disk, the .env left out.
  eq "fresh-idea's one commit" "README.md" "$(git -C "$C/pocs/fresh-idea" ls-tree -r --name-only HEAD)"
  eq "fresh-idea clean" "" "$(status_of "$C/pocs/fresh-idea")"
  # Already a repository: untouched.
  eq "own-repo untouched" "own first" "$(git -C "$C/tools/own-repo" log --format=%s)"
  [ ! -e "$C/pocs/legacy/.git" ]; check "the excluded POC untouched" $?
  # One commit per item in custom/, by path: nothing else of custom/ in them.
  eq "four commits" 4 "$(git -C "$C" rev-list --count "$BEFORE..HEAD")"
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
  has "done pocs/cache-test: a repository of its own, ignored by custom/"
  hasnt "converted:"
  eq "custom/ unchanged" "$state" "$(custom_state)"
  eq "files unchanged" "$digest" "$(files_digest)"
  cr plan
  hasnt "convert "
}

# A failure midway (the folder cannot take its .git) puts custom/ back as it was; the next run converts it.
test_failure_midway_leaves_the_original() {
  fixture
  local state digest
  state="$(custom_state)"
  digest="$(files_digest)"
  chmod a-w "$C/pocs/cache-test"
  if [ -w "$C/pocs/cache-test" ]; then
    chmod u+w "$C/pocs/cache-test"
    echo "skip $CURRENT: running as root, a folder without write permission is still writable"
    return 0
  fi
  cr apply pocs/cache-test
  chmod u+w "$C/pocs/cache-test"
  rc_is 1
  has "failed: pocs/cache-test: custom/ and the folder were put back as they were"
  eq "custom/ as it was" "$state" "$(custom_state)"
  eq "files as they were" "$digest" "$(files_digest)"
  [ ! -e "$C/pocs/cache-test/.git" ]; check "no .git left" $?
  [ -z "$(find "$R/tmp" -mindepth 1 -maxdepth 1 -name 'custom-repos.*')" ]; check "no work folder left" $?
  cr apply pocs/cache-test
  rc_is 0
  has "converted: custom/pocs/cache-test"
}

# Refused before anything changes: custom/.gitignore with changes not committed; a folder ignored by its line but
# with no .git; custom/ not on a branch.
test_refusals_change_nothing() {
  fixture
  local state
  printf 'extra\n' >>"$C/.gitignore"
  state="$(custom_state)"
  cr apply pocs/cache-test
  rc_is 1
  has "custom/.gitignore has changes not committed"
  eq "nothing changed" "$state" "$(custom_state)"
  git -C "$C" checkout -q -- .gitignore
  cr apply tools/log-viewer
  rc_is 0
  mv "$C/tools/log-viewer/.git" "$BASE/moved.$CURRENT.git"
  cr apply tools/log-viewer
  rc_is 1
  has "it has no .git"
  git -C "$C" switch -q --detach
  cr apply
  rc_is 1
  has "custom/ is not on a branch"
  git -C "$C" switch -q main
  cr apply custom/projects/x
  rc_is 2
  cr frobnicate
  rc_is 2
  cr --help
  rc_is 0
  has "Usage: scripts/custom-repos.sh plan"
}

# The undo: the item's committed tree goes back into custom/, its line out, its .git kept in tmp/.
test_undo_puts_it_back() {
  fixture
  local kept
  cr apply
  printf 'print("v4")\n' >"$C/tools/log-viewer/new.py"
  git -C "$C/tools/log-viewer" add new.py
  git -C "$C/tools/log-viewer" commit -q -m "feat: new"
  cr undo custom/tools/log-viewer
  rc_is 0
  has "undone: custom/tools/log-viewer is in custom/ again"
  [ ! -e "$C/tools/log-viewer/.git" ]; check "no .git in the folder" $?
  kept="$(find "$R/.work/undone-repos" -mindepth 1 -maxdepth 1 -name '*-tools-log-viewer.git')"
  eq "its history is kept" "feat: new" "$(git --git-dir="$kept" log -1 --format=%s)"
  ! grep -qxF /tools/log-viewer/ "$C/.gitignore"; check "its line is gone" $?
  eq "custom/ tracks its files again" "print(\"v4\")" "$(git -C "$C" show HEAD:tools/log-viewer/new.py)"
  eq "custom/ clean" "" "$(git -C "$C" status --porcelain)"
  git -C "$C" check-ignore -q tools/log-viewer/build/out.bin; check "build/ still ignored" $?
  cr undo tools/log-viewer
  rc_is 1
  has "nothing to undo"
  # The last one undone takes the header with it.
  cr undo pocs/cache-test
  cr undo pocs/fresh-idea
  cr undo tools/own-repo
  rc_is 0
  ! grep -q 'repositories of their own' "$C/.gitignore"; check "no header left" $?
  eq "cache-test changes not committed are custom/'s again" "$(printf ' M pocs/cache-test/src/app.py\n?? pocs/cache-test/draft.txt')" \
    "$(git -C "$C" status --porcelain --untracked-files=all -- pocs/cache-test)"
}

# BR-34: each published version has its tag: check names the missing one, tag makes it on HEAD, never moves it.
test_tags_of_published_versions() {
  fixture
  local p="$C/tools/log-viewer"
  cr check tools/log-viewer
  rc_is 1
  has "not a repository of its own yet: custom/tools/log-viewer"
  cr apply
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
  # Its own format: release-1.0.0 counts for check too.
  git -C "$C/pocs/cache-test" stash -q -u
  printf '# Changelog\n\n## [0.3.0] - 2026-11-02\n' >"$C/pocs/cache-test/CHANGELOG.md"
  git -C "$C/pocs/cache-test" add CHANGELOG.md
  git -C "$C/pocs/cache-test" commit -q -m "docs: 0.3.0"
  cr tag pocs/cache-test 0.3.0 --name release-0.3.0
  rc_is 0
  cr check pocs/cache-test
  rc_is 0
  git -C "$p" remote add origin "$BASE/none.git"
  printf '# Changelog\n\n## [1.1.0] - 2026-11-03\n\n## [1.0.0] - 2026-11-01\n' >"$p/CHANGELOG.md"
  git -C "$p" commit -q -am "docs: 1.1.0"
  cr tag custom/tools/log-viewer 1.1.0
  rc_is 0
  has "push: git -C custom/tools/log-viewer push origin refs/tags/v1.1.0"
  [ -z "$(git -C "$BASE" ls-remote "$BASE/none.git" 2>/dev/null)" ]; check "nothing pushed" $?
}

# open works on a POC of its own: a clone of its repository, named custom--pocs--<name>, from main with no
# attention line about the flow; a version with no tag is named; the branch goes to the POC's repository.
test_open_a_poc_of_its_own() {
  fixture
  cr apply
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open 2026-12-05-cache-ttl custom/pocs/cache-test 2>&1)"
  RC=$?
  rc_is 0
  local c="$R/.work/clones/2026-12-05-cache-ttl/custom--pocs--cache-test"
  has "path: .work/clones/2026-12-05-cache-ttl/custom--pocs--cache-test"
  hasnt "has no developer"
  # product-urgent-fixes BR-7: born with developer, its work branches start there.
  eq "from developer of the POC" "$(git -C "$C/pocs/cache-test" rev-parse developer)" "$(git -C "$c" rev-parse HEAD)"
  eq "base developer" developer "$(git -C "$c" config aiwp.base)"
  eq "the env file is copied" "TOKEN=local" "$(cat "$c/.env")"
  eq "the branch is in the POC's repository" "$(git -C "$c" rev-parse HEAD)" \
    "$(git -C "$C/pocs/cache-test" rev-parse refs/heads/feat/cache-ttl)"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open 2026-12-05-log-view custom/tools/log-viewer 2>&1)"
  RC=$?
  rc_is 0
  has "attention: custom/tools/log-viewer 1.0.0 (bash scripts/custom-repos.sh tag custom/tools/log-viewer 1.0.0), a published version with no tag"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open 2026-12-05-legacy custom/pocs/legacy 2>&1)"
  RC=$?
  rc_is 1
  has "is not a repository of its own yet"
}

# The gate takes the work of a tool of its own into its developer (born with it: product-urgent-fixes BR-4, BR-7), as it
# takes a POC into custom/ (no remote: its own repository is where the branch goes); its checkout, on developer,
# follows, and main stays; validate.sh and docker are stubs that pass.
test_gate_takes_a_tool_of_its_own_in() {
  fixture
  local c sha main0
  cp "$SCRIPTS/aiwp-gate.sh" "$SCRIPTS/agent-copy.py" "$R/scripts/"
  cp "$SCRIPTS/lib/flow-merge.sh" "$SCRIPTS/lib/flow-lock.sh" "$SCRIPTS/lib/flow-close.sh" "$SCRIPTS/lib/flow-order.sh" \
    "$R/scripts/lib/"
  printf '#!/usr/bin/env bash\necho "PASS every check"\n' >"$R/scripts/validate.sh"
  mkdir -p "$BASE/bin"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$BASE/bin/docker"
  chmod +x "$BASE/bin/docker"
  cr apply
  main0="$(git -C "$C/tools/log-viewer" rev-parse main)"
  OUT="$(cd "$R" && PATH="$BASE/bin:$PATH" bash scripts/aiwp-cmds.sh open 2026-12-05-log-filter custom/tools/log-viewer 2>&1)"
  c="$R/.work/clones/2026-12-05-log-filter/custom--tools--log-viewer"
  printf 'echo filter\n' >"$c/filter.sh"
  git -C "$c" add filter.sh
  OUT="$(PATH="$BASE/bin:$PATH" git -C "$c" commit -q -m "feat: filter" 2>&1)"
  OUT="$(cd "$R" && PATH="$BASE/bin:$PATH" bash scripts/aiwp-cmds.sh gate 2026-12-05-log-filter/custom--tools--log-viewer --test true 2>&1)"
  RC=$?
  rc_is 0
  sha="$(git -C "$c" rev-parse HEAD)"
  # The person's /merge in the session, as the UserPromptSubmit hook records it.
  mkdir -p "$R/.history/merge-orders"
  printf 'order\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$R/.history/merge-orders/sess-merge"
  OUT="$(cd "$R" && PATH="$BASE/bin:$PATH" CLAUDECODE=1 CLAUDE_CODE_SESSION_ID=sess-merge \
    bash scripts/aiwp-cmds.sh gate --merge 2026-12-05-log-filter/custom--tools--log-viewer "$sha" 2>&1)"
  RC=$?
  rc_is 0
  has "attention: custom/tools/log-viewer 1.0.0 (bash scripts/custom-repos.sh tag custom/tools/log-viewer 1.0.0), a published version with no tag"
  eq "developer of the tool holds the work" "$sha" "$(git -C "$C/tools/log-viewer" rev-parse developer)"
  eq "main of the tool did not move" "$main0" "$(git -C "$C/tools/log-viewer" rev-parse main)"
  eq "the work tree of the tool follows" "echo filter" "$(cat "$C/tools/log-viewer/filter.sh")"
  eq "custom/ untouched by the merge" "" "$(git -C "$C" status --porcelain)"
}

# The state of a POC of its own: inside the workspace, never "ignored"; the excluded one stays outside.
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
# A bare remote of the test for repository $1 (custom/ or an item's folder), named $2, with main pushed.
give_remote() { # repository, name
  local remote="$BASE/remotes.$CURRENT/$2.git"
  mkdir -p "$BASE/remotes.$CURRENT"
  git init -q --bare -b main "$remote"
  git -C "$1" remote add origin "$remote"
  git -C "$1" push -q origin main
}
# The ref of the remote named $1, or none.
remote_ref() { git -C "$BASE/remotes.$CURRENT/$1.git" rev-parse -q --verify "$2" 2>/dev/null || echo none; }

# AC-7: a workspace from before the adoption: custom/ on main only (with a remote), a POC of its own with no developer
# and no remote, a tool of its own with a remote. adopt creates developer from main in each, pushes it where there is
# a remote, moves each checkout to developer, and makes the read-only copy of main; main and the tags never move; a
# POC already born with developer is left as it is; a second run prints nothing and changes nothing.
test_adopt_gives_developer_from_main_everywhere() {
  fixture
  local main_c main_own tags state
  cr apply
  git -C "$C/pocs/fresh-idea" switch -q main
  git -C "$C/pocs/fresh-idea" branch -q -D developer
  give_remote "$C" custom
  give_remote "$C/tools/own-repo" own-repo
  git -C "$C/tools/own-repo" tag -a -m v1 v1.0.0
  main_c="$(git -C "$C" rev-parse main)"
  main_own="$(git -C "$C/tools/own-repo" rev-parse main)"
  tags="$(git -C "$C/tools/own-repo" tag)"
  cr adopt
  rc_is 0
  has "developer: custom, created from main $(git -C "$C" rev-parse --short main)"
  has "pushed: custom developer"
  has "custom/: the checkout is on developer now (it was on main)"
  has "copy of main: custom/ at $(git -C "$C" rev-parse --short main) in .work/custom-main/, read-only"
  has "developer: custom/pocs/fresh-idea, created from main"
  has "custom/pocs/fresh-idea/: the checkout is on developer now"
  has "custom/tools/own-repo/: the checkout is on developer now"
  hasnt "custom/pocs/cache-test"
  has "developer: custom/tools/own-repo, created from main"
  has "pushed: custom/tools/own-repo developer"
  hasnt "attention:"
  hasnt "custom/pocs/legacy"
  eq "custom/ on developer" developer "$(git -C "$C" symbolic-ref --short HEAD)"
  eq "developer of custom/ is main" "$main_c" "$(git -C "$C" rev-parse developer)"
  eq "main of custom/ did not move" "$main_c" "$(git -C "$C" rev-parse main)"
  eq "developer on the remote of custom/" "$main_c" "$(remote_ref custom refs/heads/developer)"
  eq "main of the remote did not move" "$main_c" "$(remote_ref custom refs/heads/main)"
  eq "the upstream of developer" origin "$(git -C "$C" config branch.developer.remote)"
  eq "developer of the POC" "$(git -C "$C/pocs/fresh-idea" rev-parse main)" "$(git -C "$C/pocs/fresh-idea" rev-parse developer)"
  eq "the POC's checkout on developer" developer "$(git -C "$C/pocs/fresh-idea" symbolic-ref --short HEAD)"
  eq "developer of the tool on its remote" "$main_own" "$(remote_ref own-repo refs/heads/developer)"
  eq "the tool's tags as they were" "$tags" "$(git -C "$C/tools/own-repo" tag)"
  [ ! -e "$C/pocs/legacy/.git" ]; check "the excluded POC untouched" $?
  eq "the copy holds main" "$main_c" "$(cat "$R/.work/custom-main/.aiwp-commit")"
  # A second run: nothing to adopt, nothing printed, nothing changed (offline too: the remotes are not read again).
  state="$(git -C "$C" for-each-ref) $(git -C "$C/tools/own-repo" for-each-ref) $(inode_of "$R/.work/custom-main")"
  mv "$BASE/remotes.$CURRENT" "$BASE/remotes.$CURRENT.away"
  cr adopt
  mv "$BASE/remotes.$CURRENT.away" "$BASE/remotes.$CURRENT"
  rc_is 0
  eq "a second run prints nothing" "" "$OUT"
  eq "a second run changes nothing" "$state" \
    "$(git -C "$C" for-each-ref) $(git -C "$C/tools/own-repo" for-each-ref) $(inode_of "$R/.work/custom-main")"
}

# product-urgent-fixes BR-7: what adopt cannot do is an attention: line, never forced, and the next run does it:
# custom/ on main with a tracked change (nothing created there, so main and developer never part), a remote that cannot
# be read (nothing created there), --no-push (the command to push is named); a remote that already has developer gives
# it to the local branch.
test_adopt_leaves_what_it_cannot_and_the_next_run_does_it() {
  fixture
  local url other="$BASE/other.$CURRENT"
  cr apply
  give_remote "$C" custom
  give_remote "$C/tools/own-repo" own-repo
  give_remote "$C/pocs/fresh-idea" fresh-idea
  url="$(git -C "$C/tools/own-repo" remote get-url origin)"
  git -C "$C/tools/own-repo" remote set-url origin "$BASE/no-such-remote.git"
  printf 'edited\n' >>"$C/README.md"
  cr adopt --no-push
  rc_is 1
  has "attention: custom/ has changes not committed on main"
  has "attention: developer of custom/pocs/fresh-idea is not on its remote yet: git -C custom/pocs/fresh-idea push -u origin developer"
  has "attention: the remote of custom/tools/own-repo could not be read: developer not created"
  eq "custom/ stays on main" main "$(git -C "$C" symbolic-ref --short HEAD)"
  eq "no developer in custom/ yet" "" "$(git -C "$C" branch --list developer)"
  eq "its change kept" " M README.md" "$(git -C "$C" status --porcelain --untracked-files=no)"
  eq "nothing pushed" none "$(remote_ref fresh-idea refs/heads/developer)"
  eq "no developer for the unreadable remote" "" "$(git -C "$C/tools/own-repo" branch --list developer)"
  # The remote of the tool gets developer from elsewhere meanwhile; the change of custom/ is committed on main.
  git -C "$C/tools/own-repo" remote set-url origin "$url"
  git clone -q "$url" "$other"
  printf 'dev\n' >"$other/dev.txt"
  git -C "$other" add dev.txt
  git -C "$other" commit -q -m "feat: dev"
  git -C "$other" push -q origin HEAD:refs/heads/developer
  git -C "$C" commit -q -am "docs: edited"
  cr adopt
  rc_is 0
  has "developer: custom, created from main"
  has "pushed: custom developer"
  has "custom/: the checkout is on developer now"
  has "developer: custom/tools/own-repo, from developer of its remote"
  has "pushed: custom/pocs/fresh-idea developer"
  hasnt "attention:"
  eq "developer of the tool is the remote's" "$(git -C "$other" rev-parse HEAD)" "$(git -C "$C/tools/own-repo" rev-parse developer)"
  eq "developer of custom/ holds the commit made on main" "$(git -C "$C" rev-parse main)" "$(git -C "$C" rev-parse developer)"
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

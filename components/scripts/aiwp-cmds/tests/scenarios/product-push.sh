# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, product side: the git hooks of a clone, its keys and push. A fragment, sourced
# after product.sh, whose header says how it runs and whose s_ helpers it uses.
# SC2319, SC2154, SC2034, SC2329: as in product.sh. SC2016: the text of a script the test writes, in single quotes.
# shellcheck disable=SC2016,SC2319,SC2154,SC2034,SC2329

# S-289 (I-047, I-158, I-1120, I-1121, I-1123): the five hooks of a clone call the script by its absolute path, its own
# core.hooksPath names their folder, and a crooked one is repaired when the clone is opened again.
test_s_289() {
  fixture
  run open "$W" app
  rc_is 0
  local c hooks pair
  c="$(clone)"
  hooks="$(git -C "$c" rev-parse --absolute-git-dir)/hooks"
  for pair in "post-commit _autopush" "post-rewrite _autopush" "post-merge _autopush" "pre-push _prepush" \
    "pre-commit _precommit"; do
    [ -x "$hooks/${pair% *}" ]; check "${pair% *} is executable" $?
    grep -qF "exec bash $R/scripts/aiwp-cmds.sh ${pair#* } " "$hooks/${pair% *}"
    check "${pair% *} calls ${pair#* } of the script" $?
  done
  eq "the hooks path" "$hooks" "$(git config --file "$c/.git/config" --get-all core.hooksPath)"
  git config --file "$c/.git/config" core.hooksPath "$BASE/no-hooks"
  run open "$W" app
  rc_is 0
  has "path: .work/clones/$W/app (already open)"
  eq "the hooks path repaired" "$hooks" "$(git config --file "$c/.git/config" --get-all core.hooksPath)"
}

# S-290 (I-1036, I-1043, I-1051, I-1052): an internal hook with no clone stops on bash's own error, exit 1; _prepush with
# no remote reads origin.
test_s_290() {
  fixture
  run open "$W" app
  rc_is 0
  local hook
  for hook in _autopush _precommit _prepush; do
    run "$hook" </dev/null
    rc_is 1
    has "unbound variable"
    hasnt "usage:"
  done
  run _prepush "$(clone)" </dev/null
  rc_is 0
  eq "no remote given: origin, nothing to judge" "" "$OUT"
}

# S-292 (I-064, I-065, I-145, I-262, I-1046, I-1047): the keys open writes; without the base, status shows "?", a commit
# in a session is refused and the push goes; without the branch, both refuse.
test_s_292() {
  fixture
  run open "$W" app
  rc_is 0
  local c before
  c="$(clone)"
  eq "source" "$R/projects/app" "$(git -C "$c" config --local aiwp.source)"
  eq "branch" "feat/sample-change" "$(git -C "$c" config --local aiwp.branch)"
  eq "base" developer "$(git -C "$c" config --local aiwp.base)"
  eq "pushed" "$(git -C "$c" rev-parse HEAD)" "$(git -C "$c" config --local aiwp.pushed)"
  eq "no owner outside a session" "" "$(git -C "$c" config --local aiwp.session)"
  # The base key gone, and one commit on another local branch.
  git -C "$c" config --unset aiwp.base
  git -C "$c" switch -q -c extra
  commit_in "$c" extra.txt extra
  rc_is 0
  has "aiwp: HEAD is not on feat/sample-change: nothing pushed"
  git -C "$c" switch -q feat/sample-change
  run status "$W"
  rc_is 0
  has "branch=feat/sample-change base=? ahead=? not-pushed=1 uncommitted=0 owner=none"
  before="$(git -C "$c" rev-parse HEAD)"
  CLAUDECODE=1 commit_in "$c" a.txt one
  [ "$RC" -ne 0 ]; check "the commit is refused" $?
  has "aiwp: refused: the clone records no base: open it again"
  eq "no commit" "$before" "$(git -C "$c" rev-parse HEAD)"
  run push "$W/app"
  rc_is 0
  has "aiwp: pushed feat/sample-change"
  # The branch key gone.
  git -C "$c" config --unset aiwp.branch
  CLAUDECODE=1 commit_in "$c" a.txt one
  [ "$RC" -ne 0 ]; check "the commit is refused again" $?
  has "aiwp: refused: not a clone made by open: commit in a clone of bash scripts/aiwp-cmds.sh open"
  run push "$W/app"
  rc_is 1
  has "aiwp: not a clone made by open: $c"
}

# S-293 (I-050, I-051, I-053, I-263): open and push refuse the permanent branches, master included; any lower-case type
# opens; a session never pushes a permanent branch and may delete the clone's own.
test_s_293() {
  fixture
  local b c before
  for b in developer qa main master; do
    run open "$W" app --branch "$b"
    rc_is 2
    has "--branch: $b is a permanent branch: only the adoption of the flow creates it"
  done
  run open "$W" app --branch Wip/sample
  rc_is 2
  has "Wip/sample matches no branch type of the flow"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  run open "$W" app --branch wip/sample
  rc_is 0
  has "pushed: wip/sample"
  c="$(clone)"
  commit_in "$c" a.txt one
  before="$(remote_sha developer) $(remote_sha qa) $(remote_sha main) $(remote_sha master)"
  for b in developer qa main master; do
    git -C "$c" config aiwp.branch "$b"
    git -C "$c" checkout -q -B "$b"
    run push "$W/app"
    rc_is 1
    has "aiwp: refused to push $b"
    git -C "$c" config aiwp.branch wip/sample
    git -C "$c" checkout -q wip/sample
    OUT="$(CLAUDECODE=1 git -C "$c" push origin "HEAD:$b" 2>&1)"
    RC=$?
    [ "$RC" -ne 0 ]; check "a session's push to $b is refused" $?
    has "aiwp: refused: a clone never pushes to $b"
  done
  eq "no permanent branch moved" "$before" "$(remote_sha developer) $(remote_sha qa) $(remote_sha main) $(remote_sha master)"
  OUT="$(CLAUDECODE=1 git -C "$c" push -q origin ":refs/heads/wip/sample" 2>&1)"
  RC=$?
  rc_is 0
  eq "its own branch is deleted" none "$(remote_sha wip/sample)"
}

# S-305 (I-260, I-261, I-264): push with no argument or an unknown work prints its error and goes on with the current
# folder (inside a clone, that clone is pushed); an extra argument is ignored; HEAD off the branch pushes nothing.
test_s_305() {
  fixture
  run open "$W" app
  rc_is 0
  local c sha none="2026-11-17-none"
  c="$(clone)"
  run push
  rc_is 1
  has "is not a clone under .work/clones/<work>/"
  has "aiwp: not a clone made by open: "
  run push "$W/app" extra
  rc_is 0
  has "aiwp: pushed feat/sample-change"
  # A commit whose own push failed, then a push of another work run from inside the clone.
  s_remote off "$c"
  commit_in "$c" a.txt one
  sha="$(git -C "$c" rev-parse HEAD)"
  s_remote on "$c"
  OUT="$(cd "$c" && bash "$R/scripts/aiwp-cmds.sh" push "$none/app" 2>&1)"
  RC=$?
  rc_is 0
  has "error: not found: $none/app"
  has "aiwp: pushed feat/sample-change"
  eq "the clone of the current folder was pushed" "$sha" "$(remote_sha feat/sample-change)"
  git -C "$c" switch -q --detach
  commit_in "$c" b.txt two
  run push "$W/app"
  rc_is 1
  has "aiwp: HEAD is not on feat/sample-change: nothing pushed"
  eq "nothing more on the remote" "$sha" "$(remote_sha feat/sample-change)"
}

# S-309 (I-1048, I-1435): the commit lock holds only in a session: outside one a commit off the branch goes; in one, a merge
# with no conflict passes (git runs no pre-commit), and so does a commit at an edit stop of a rebase of the branch.
test_s_309() {
  fixture
  run open "$W" app
  rc_is 0
  local c before
  c="$(clone)"
  git -C "$c" switch -q --detach
  commit_in "$c" off.txt off
  rc_is 0
  git -C "$c" switch -q feat/sample-change
  commit_in "$c" a.txt one
  rc_is 0
  has "aiwp: pushed feat/sample-change"
  developer_moves d.txt two
  git -C "$c" fetch -q origin "+refs/heads/developer:refs/remotes/origin/developer"
  OUT="$(CLAUDECODE=1 git -C "$c" merge -m "merge developer" origin/developer 2>&1)"
  RC=$?
  rc_is 0
  has "aiwp: pushed feat/sample-change"
  eq "a merge commit, pushed" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  commit_in "$c" b.txt three
  before="$(remote_sha feat/sample-change)"
  printf '#!/usr/bin/env bash\nsed "s/^pick/edit/" "$1" >"$1.new" && mv "$1.new" "$1"\n' >"$BASE/edit.$CURRENT.sh"
  chmod +x "$BASE/edit.$CURRENT.sh"
  OUT="$(CLAUDECODE=1 GIT_SEQUENCE_EDITOR="$BASE/edit.$CURRENT.sh" git -C "$c" rebase -i HEAD~1 2>&1)"
  RC=$?
  rc_is 0
  [ -d "$c/.git/rebase-merge" ]; check "the rebase stopped" $?
  CLAUDECODE=1 commit_in "$c" stop.txt four
  rc_is 0
  eq "nothing pushed at the stop" "$before" "$(remote_sha feat/sample-change)"
  OUT="$(CLAUDECODE=1 GIT_EDITOR=true git -C "$c" rebase --continue 2>&1)"
  RC=$?
  rc_is 0
  run push "$W/app"
  rc_is 0
  eq "the branch with the commit of the stop" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
}

# S-311 (I-1053, I-1062, I-1063): the pre-push check: empty lines pass, a push of deletions alone still reads the remote,
# and the remote is always read. The product has no terms list and no promotion clone of its own.
test_s_311() {
  fixture
  run open "$W" app
  rc_is 0
  local c sha zero=0000000000000000000000000000000000000000
  c="$(clone)"
  s_remote off "$c"
  commit_in "$c" a.txt one
  sha="$(git -C "$c" rev-parse HEAD)"
  s_remote on "$c"
  run _prepush "$c" origin < <(printf '\nrefs/heads/feat/sample-change %s refs/heads/feat/sample-change %s\n\n' "$sha" "$zero")
  rc_is 0
  hasnt "refused"
  s_remote off "$c"
  run _prepush "$c" origin < <(printf '(delete) %s refs/heads/feat/sample-change %s\n' "$zero" "$sha")
  rc_is 1
  has "aiwp: refused: the remote cannot be read to know what is already there"
  run _prepush "$c" origin < <(printf 'refs/heads/feat/sample-change %s refs/heads/feat/sample-change %s\n' "$sha" "$zero")
  rc_is 1
  has "aiwp: refused: the remote cannot be read to know what is already there"
}

# S-396 (I-1086, I-1088): push with HEAD on developer pushes nothing; a recorded permanent branch is refused even with no
# python3; the hooks read aiwp.branch and aiwp.base through scripts/git-flow.py.
test_s_396() {
  fixture
  run open "$W" app
  rc_is 0
  local c before bare
  c="$(clone)"
  before="$(remote_sha developer)"
  git -C "$c" switch -q developer
  run push "$W/app"
  rc_is 1
  has "aiwp: HEAD is not on feat/sample-change: nothing pushed"
  CLAUDECODE=1 commit_in "$c" a.txt one
  [ "$RC" -ne 0 ]; check "the commit on developer is refused" $?
  has "aiwp: refused: a commit in this clone goes only on feat/sample-change, its own branch, never on developer"
  git -C "$c" config aiwp.branch developer
  bare="$(s_path_without python3)"
  PATH="$bare" run push "$W/app"
  rc_is 1
  has "aiwp: refused to push developer"
  CLAUDECODE=1 commit_in "$c" a.txt one
  [ "$RC" -ne 0 ]; check "the commit is still refused, by the flow" $?
  has "aiwp: refused: developer is a permanent branch"
  eq "developer of the remote stays" "$before" "$(remote_sha developer)"
}

# Leaves the record of the clone as the command of today leaves it, whichever command opened it: the keys of the section
# aiwp with today's values, and no section of the branch. "command git": the lines go to the configuration as they are,
# past the function of the parity runner, which would turn them into the keys of the new record.
s_old_record() { # clone
  command git -C "$1" config --remove-section branch.feat/sample-change 2>/dev/null || true
  command git -C "$1" config --remove-section aiwp 2>/dev/null || true
  command git -C "$1" config aiwp.source "$R/projects/app"
  command git -C "$1" config aiwp.branch feat/sample-change
  command git -C "$1" config aiwp.base developer
  command git -C "$1" config aiwp.pushed "$(command git -C "$1" rev-parse HEAD)"
}

# Leaves the record as the hooks of the command of today leave it when they push after the new command adopted it: they
# stay in the clone until it is opened again, and write the sha they pushed in their own key alone. Nothing to do where
# no record was adopted.
s_old_push() { # clone, the sha pushed when the record was adopted
  command git -C "$1" config branch.feat/sample-change.base >/dev/null || return 0
  command git -C "$1" config branch.feat/sample-change.pushed "$2"
  command git -C "$1" config aiwp.pushed "$(command git -C "$1" rev-parse HEAD)"
}

# S-416 (I-145, I-272): a work the command of today opened goes on: status, a commit, push, open again, a commit after
# it, one with a secret, refused, and a start over, which deletes the remote branch under the lease of the sha pushed
# last.
test_s_416() {
  fixture
  local c first last
  run open "$W" app
  rc_is 0
  c="$(clone)"
  first="$(git -C "$c" rev-parse HEAD)"
  s_old_record "$c"
  run status "$W"
  rc_is 0
  has "branch=feat/sample-change base=developer ahead=0 not-pushed=0 uncommitted=0"
  commit_in "$c" a.txt one
  rc_is 0
  has "aiwp: pushed feat/sample-change"
  eq "the commit is on the remote" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha feat/sample-change)"
  s_old_push "$c" "$first"
  run push "$W/app"
  rc_is 0
  has "aiwp: pushed feat/sample-change"
  run open "$W" app
  rc_is 0
  has "(already open)"
  commit_in "$c" b.txt two
  rc_is 0
  last="$(git -C "$c" rev-parse HEAD)"
  eq "the commit after it is on the remote" "$last" "$(remote_sha feat/sample-change)"
  commit_in "$c" c.txt "KEY=LEAKED"
  has "aiwp: refused: a secret in the commits above"
  run push "$W/app"
  rc_is 1
  has "aiwp: refused: a secret in the commits above"
  eq "the secret stays here" "$last" "$(remote_sha feat/sample-change)"
  run close "$W" --discard --start-over
  rc_is 0
  has "deleted on the remote: feat/sample-change (app)"
  eq "no remote branch" none "$(remote_sha feat/sample-change)"
  [ ! -e "$R/.work/clones/$W" ]; check "no work folder" $?
}

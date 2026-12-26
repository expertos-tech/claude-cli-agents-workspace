# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, maintenance side: the git hooks of a clone, its keys and push. A fragment whose
# way to run and s_ helpers are those of maintenance.sh.
# SC2016, SC2319, SC2329, SC2154, SC2034: as in maintenance.sh.
# shellcheck disable=SC2016,SC2319,SC2329,SC2154,SC2034

# Leaves one commit in the clone that its hook could not push (the remote away for it); prints its sha.
s_commit_unpushed() { # file
  s_remote off "$C"
  commit_in "$1" "not pushed"
  s_remote on "$C"
  git -C "$C" rev-parse HEAD
}

# S-289 (I-047, I-158, I-1120, I-1121, I-1123): the five hooks of a clone call the script by its absolute path, its own
# core.hooksPath names their folder, and a crooked one is repaired when the clone is opened again.
test_s_289() {
  fixture
  run open "$B"
  rc_is 0
  local hooks="$C/.git/hooks" pair
  for pair in "post-commit _autopush" "post-rewrite _autopush" "post-merge _autopush" "pre-push _prepush" \
    "pre-commit _precommit"; do
    [ -x "$hooks/${pair% *}" ]; check "${pair% *} is executable" $?
    grep -qF "exec bash $R/tests/caw-work.sh ${pair#* } " "$hooks/${pair% *}"
    check "${pair% *} calls ${pair#* } of the script" $?
  done
  eq "the hooks path" "$hooks" "$(git config --file "$C/.git/config" --get-all core.hooksPath)"
  git config --file "$C/.git/config" core.hooksPath "$BASE/no-hooks"
  run open "$B"
  rc_is 0
  has "path: .work/clones/$W/claude-cli-agents-workspace (already open)"
  eq "the hooks path repaired" "$hooks" "$(git config --file "$C/.git/config" --get-all core.hooksPath)"
}

# S-290 (I-1036, I-1043, I-1051, I-1052): an internal hook with no clone prints its usage, exit 2; _prepush with no remote
# takes origin.
test_s_290() {
  fixture
  run open "$B"
  rc_is 0
  run _autopush </dev/null
  rc_is 2
  has "usage: _autopush <clone> [<post-rewrite kind>]"
  run _precommit </dev/null
  rc_is 2
  has "usage: _precommit <clone>"
  run _prepush </dev/null
  rc_is 2
  has "usage: _prepush <clone> <remote>"
  run _prepush "$C" </dev/null
  rc_is 0
  eq "no remote given: origin, nothing to judge" "" "$OUT"
}

# S-292 (I-064, I-065, I-145, I-262, I-1046, I-1047): the keys open writes; without the base, developer is taken: status,
# commit and push go on; without the branch, all three refuse the clone.
test_s_292() {
  fixture
  run open "$B"
  rc_is 0
  local before
  eq "branch" "$B" "$(git -C "$C" config --local caw.branch)"
  eq "base" developer "$(git -C "$C" config --local caw.base)"
  eq "pushed" "$(git -C "$C" rev-parse HEAD)" "$(git -C "$C" config --local caw.pushed)"
  eq "no owner without a session id" "" "$(git -C "$C" config --local caw.session)"
  # The base key gone, and one commit the remote did not get.
  git -C "$C" config --unset caw.base
  s_remote off "$C"
  commit_in off.txt off
  has "caw-work: NOT pushed"
  run status "$W"
  rc_is 0
  has "branch=$B ahead=1 not-pushed=1 uncommitted=0 in-developer=no"
  s_remote on "$C"
  commit_in a.txt one
  rc_is 0
  has "caw-work: pushed $B"
  run push "$W"
  rc_is 0
  has "caw-work: pushed $B"
  # The branch key gone.
  git -C "$C" config --unset caw.branch
  before="$(git -C "$C" rev-parse HEAD)"
  commit_in b.txt two
  rc_not 0
  has "caw-work: refused: not a clone made by open: commit in a clone of bash tests/caw-work.sh open"
  eq "no commit" "$before" "$(git -C "$C" rev-parse HEAD)"
  run push "$W"
  rc_is 1
  has "error: not a clone made by open: .work/clones/$W/claude-cli-agents-workspace"
  run status "$W"
  rc_is 0
  has ".work/clones/$W/claude-cli-agents-workspace  not a clone made by open"
}

# S-293 (I-050, I-051, I-053, I-263): open and push refuse the permanent branches, master included; a type off the
# maintenance's list does not open; a session never pushes a permanent branch and may delete the clone's own.
test_s_293() {
  fixture
  local b before
  for b in developer qa main master; do
    run open "$b"
    rc_is 2
    has "error: refused: $b is a permanent branch: only the adoption of the flow creates it"
  done
  run open Wip/sample
  rc_is 2
  has "error: refused: Wip/sample matches no branch type of the flow"
  run open wip/sample
  rc_is 2
  has "error: <type>/<slug> must be one of feat fix docs refactor test chore perf build ci style fix-qa fix-main"
  s_no_work
  run open "$B"
  rc_is 0
  commit_in a.txt one
  before="$(remote_sha developer) $(remote_sha qa) $(remote_sha main) $(remote_sha master)"
  for b in developer qa main master; do
    git -C "$C" config caw.branch "$b"
    git -C "$C" checkout -q -B "$b"
    run push "$W"
    rc_is 1
    has "caw-work: refused: the recorded branch $b is not a work branch"
    git -C "$C" config caw.branch "$B"
    git -C "$C" checkout -q "$B"
    in_clone push origin "HEAD:refs/heads/$b"
    rc_not 0
    has "caw-work: refused: a work clone never pushes $b; /caw-merge, /caw-promote and /caw-bugfix move it"
  done
  eq "no permanent branch moved" "$before" "$(remote_sha developer) $(remote_sha qa) $(remote_sha main) $(remote_sha master)"
  in_clone push -q origin ":refs/heads/$B"
  rc_is 0
  eq "its own branch is deleted" none "$(remote_sha "heads/$B")"
}

# S-309 (I-1048, I-1435): the commit lock of a session: a commit off the branch is refused, a merge with no conflict passes
# (git runs no pre-commit), and so does a commit at an edit stop of a rebase of the branch. What a terminal may do, the
# suite's own test of a terminal says: this file never makes a session look like one.
test_s_309() {
  fixture
  run open "$B"
  rc_is 0
  local before
  git -C "$C" switch -q --detach
  commit_in off.txt off
  rc_not 0
  has "its own branch, never on a detached HEAD"
  git -C "$C" switch -q "$B"
  commit_in a.txt one
  rc_is 0
  developer_gains d.txt two
  in_clone fetch -q origin
  in_clone merge -m "merge developer" origin/developer
  rc_is 0
  has "caw-work: pushed $B"
  eq "a merge commit" 3 "$(git -C "$C" rev-list --parents -n 1 HEAD | wc -w | tr -d ' ')"
  eq "pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  commit_in b.txt four
  before="$(remote_sha "heads/$B")"
  printf '#!/usr/bin/env bash\nsed "s/^pick/edit/" "$1" >"$1.new" && mv "$1.new" "$1"\n' >"$BASE/edit.$CURRENT.sh"
  chmod +x "$BASE/edit.$CURRENT.sh"
  GIT_SEQUENCE_EDITOR="$BASE/edit.$CURRENT.sh" in_clone rebase -i HEAD~1
  rc_is 0
  [ -d "$C/.git/rebase-merge" ]; check "the rebase stopped" $?
  commit_in stop.txt five
  rc_is 0
  eq "nothing pushed at the stop" "$before" "$(remote_sha "heads/$B")"
  GIT_EDITOR=true in_clone rebase --continue
  rc_is 0
  run push "$W"
  rc_is 0
  eq "the branch with the commit of the stop" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

# S-310 (I-1040, I-1042): what the push after a commit sends: a commit made with --no-verify goes; during a rebase, after an
# amend and from a clone of a promotion (caw.flow) nothing does; at the end of a rebase it goes.
test_s_310() {
  fixture
  run open "$B"
  rc_is 0
  local before sha
  printf 'one\n' >"$C/a.txt"
  git -C "$C" add a.txt
  in_clone commit -q --no-verify -m "with no pre-commit"
  rc_is 0
  has "caw-work: pushed $B"
  before="$(git -C "$C" rev-parse HEAD)"
  eq "the commit is on the remote" "$before" "$(remote_sha "heads/$B")"
  sha="$(s_commit_unpushed b.txt)"
  run _autopush "$C" amend
  rc_is 0
  eq "after an amend: nothing said" "" "$OUT"
  # A rebase in progress whose HEAD is on the branch.
  mkdir "$C/.git/rebase-merge"
  printf 'refs/heads/%s\n' "$B" >"$C/.git/rebase-merge/head-name"
  run _autopush "$C"
  rc_is 0
  eq "during a rebase: nothing said" "" "$OUT"
  run _autopush "$C" amend
  rc_is 0
  eq "an amend during a rebase: nothing said" "" "$OUT"
  eq "nothing pushed so far" "$before" "$(remote_sha "heads/$B")"
  run _autopush "$C" rebase
  rc_is 0
  has "caw-work: pushed $B"
  eq "pushed at the end of the rebase" "$sha" "$(remote_sha "heads/$B")"
  rm -r "$C/.git/rebase-merge"
  # A promotion clone: its HEAD is detached, its key says so.
  git -C "$C" switch -q --detach
  git -C "$C" config caw.flow promote-qa
  commit_in c.txt three
  rc_is 0
  hasnt "caw-work:"
  eq "a promotion clone pushes nothing" "$sha" "$(remote_sha "heads/$B")"
}

# S-311 (I-1053, I-1062, I-1063): the pre-push check: empty lines pass, a push of deletions alone and one with no term to look
# for never read the remote, one with terms does; a clone of a promotion pushes nothing in a session.
test_s_311() {
  fixture
  run open "$B"
  rc_is 0
  local sha zero=0000000000000000000000000000000000000000
  sha="$(s_commit_unpushed a.txt)"
  run _prepush "$C" origin < <(printf '\nrefs/heads/%s %s refs/heads/%s %s\n\n' "$B" "$sha" "$B" "$zero")
  rc_is 0
  eq "empty lines: nothing said" "" "$OUT"
  s_remote off "$C"
  run _prepush "$C" origin < <(printf '(delete) %s refs/heads/%s %s\n' "$zero" "$B" "$sha")
  rc_is 0
  eq "deletions alone: nothing said" "" "$OUT"
  run _prepush "$C" origin < <(printf 'refs/heads/%s %s refs/heads/%s %s\n' "$B" "$sha" "$B" "$zero")
  rc_is 1
  has "caw-work: refused: the remote cannot be read to know what is already there"
  printf '# no term\n' >"$BASE/terms.$CURRENT.txt"
  run _prepush "$C" origin < <(printf 'refs/heads/%s %s refs/heads/%s %s\n' "$B" "$sha" "$B" "$zero")
  rc_is 0
  has "SKIP terms scan: the terms list holds no term"
  s_remote on "$C"
  git -C "$C" config caw.flow promote-qa
  in_clone push -q origin "HEAD:refs/heads/$B"
  rc_not 0
  has "caw-work: refused: a promotion clone pushes nothing: its publication does"
  [ "$(remote_sha "heads/$B")" != "$sha" ]; check "nothing pushed" $?
}

# S-396 (I-1086, I-1088): push with HEAD on developer pushes nothing; a recorded permanent branch is refused; the hooks
# read caw.branch and caw.base through workspace/scripts/git-flow.py.
test_s_396() {
  fixture
  run open "$B"
  rc_is 0
  local before
  before="$(remote_sha developer)"
  eq "the keys" "$B developer" "$(git -C "$C" config --local caw.branch) $(git -C "$C" config --local caw.base)"
  git -C "$C" switch -q --no-track -c developer origin/developer
  run push "$W"
  rc_is 1
  has "caw-work: HEAD is not on $B: nothing pushed"
  commit_in a.txt one
  rc_not 0
  has "caw-work: refused: a commit in this clone goes only on $B, its own branch, never on developer"
  git -C "$C" config caw.branch developer
  run push "$W"
  rc_is 1
  has "caw-work: refused: the recorded branch developer is not a work branch"
  commit_in a.txt one
  rc_not 0
  has "caw-work: refused: developer is a permanent branch"
  eq "developer of the remote stays" "$before" "$(remote_sha developer)"
}

# Leaves the record of the clone as the command of today leaves it, whichever command opened it: the keys of the section
# caw with today's values, and of the section of the branch only what git keeps there, its upstream. "command git": the
# lines go to the configuration as they are, past the function of the parity runner, which would turn them into the keys
# of the new record.
s_old_record() {
  command git -C "$C" config --remove-section "branch.$B"
  command git -C "$C" config --remove-section caw 2>/dev/null || true
  command git -C "$C" config "branch.$B.remote" origin
  command git -C "$C" config "branch.$B.merge" "refs/heads/$B"
  command git -C "$C" config caw.branch "$B"
  command git -C "$C" config caw.base developer
  command git -C "$C" config caw.pushed "$(command git -C "$C" rev-parse HEAD)"
}

# Leaves the record as the hooks of the command of today leave it when they push after the new command adopted it: they
# stay in the clone until it is opened again, and write the sha they pushed in their own key alone. Nothing to do where
# no record was adopted.
s_old_push() { # the sha pushed when the record was adopted
  command git -C "$C" config "branch.$B.base" >/dev/null || return 0
  command git -C "$C" config "branch.$B.pushed" "$1"
  command git -C "$C" config caw.pushed "$(command git -C "$C" rev-parse HEAD)"
}

# S-416 (I-145, I-272): a work the command of today opened goes on: status, a commit, push, open again, a commit after
# it, and a start over, which deletes the remote branch under the lease of the sha pushed last. A commit with a secret:
# today's command has no such scan here, and pushes it.
test_s_416() {
  fixture
  # The stand-in of the secret scan of the product's suite; the command of today never runs it.
  cat >"$BASE/scan.sh" <<'STUB'
#!/usr/bin/env bash
# shellcheck disable=SC2086  # the range is a list of revisions
if git -C "$1" log -p -m $2 | grep -q '^+.*LEAKED'; then echo "finding in $2"; exit 1; fi
exit 0
STUB
  chmod +x "$BASE/scan.sh"
  local -x AIWP_SECRETS_CMD="$BASE/scan.sh"
  local first
  run open "$B"
  rc_is 0
  first="$(git -C "$C" rev-parse HEAD)"
  s_old_record
  run status "$W"
  rc_is 0
  has "branch=$B ahead=0 not-pushed=0 uncommitted=0 in-developer=yes"
  commit_in a.txt one
  rc_is 0
  has "caw-work: pushed $B"
  eq "the commit is on the remote" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  s_old_push "$first"
  run push "$W"
  rc_is 0
  has "caw-work: pushed $B"
  run open "$B"
  rc_is 0
  has "(already open)"
  commit_in b.txt two
  rc_is 0
  eq "the commit after it is on the remote" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  commit_in c.txt "KEY=LEAKED"
  rc_is 0
  run push "$W"
  rc_is 0
  run close "$W" --discard --start-over
  rc_is 0
  has "deleted on origin: $B (start over)"
  eq "no remote branch" none "$(remote_sha "heads/$B")"
  [ ! -e "$R/.work/clones/$W" ]; check "no work folder" $?
}

# S-313 (I-1079): a terms list whose scan fails (a line grep cannot read as a pattern): today's command refuses the
# push, and the commit stays here; the new command has no scan of company terms (BR-9).
test_s_313() {
  fixture
  run open "$B"
  rc_is 0
  local pushed
  pushed="$(remote_sha "heads/$B")"
  printf 'acme(\n' >>"$BASE/terms.$CURRENT.txt"
  commit_in a.txt one
  has "caw-work: refused: the terms scan failed"
  eq "the commit stays here" "$pushed" "$(remote_sha "heads/$B")"
  run push "$W"
  rc_is 1
  has "caw-work: refused: the terms scan failed"
  eq "nothing pushed" "$pushed" "$(remote_sha "heads/$B")"
}

# S-373 (I-673, I-1237): the production with a terms list that holds no term and a commit holding a word a company
# would keep: the option that keeps a company term is a usage error beside --open, and the publication goes, the scan
# skipped; the new command has no such scan nor option (BR-9). The option's name is put together here, so no file of
# the command holds it.
test_s_373() {
  flow_fixture
  promote_to_qa
  local P="$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace" kept="--accept-"
  kept+="terms"
  printf '# no term\n' >"$BASE/terms.$CURRENT.txt"
  order promote main
  run promote main --open "$kept"
  rc_is 2
  run promote main --open
  rc_is 0
  printf 'made for acmecorp\n' >>"$P/workspace/CHANGELOG.md"
  version_commit "$P"
  publish main
  rc_is 0
  has "SKIP terms scan: the terms list holds no term"
  eq "main published" "$(git -C "$P" rev-parse HEAD)" "$(remote_sha main)"
}

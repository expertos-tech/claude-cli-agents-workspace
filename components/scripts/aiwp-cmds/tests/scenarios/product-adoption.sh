# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, product side: the adoption of qa (qa <repo> [--at <revision>] [--create]). A
# fragment: the parity runner sources it after the head of the git flow's suite of the product
# (workspace/scripts/tests/git-flow/test-git-flow.sh and its groups: adopt_fixture, adopt, adopt_main_fix, rsha, rrefs,
# promote_remote, has, rc_is, eq, check) and calls each function. Each one writes the command lines of today and
# asserts what the command does today. The facade of the workspace gives the new command the place it gives
# aiwp-flow.sh today (parity_flow_owner, D-12), as the changes of the matrix do for the adoption tests of today.
# SC2319: check takes the status of the test right before it. SC2154, SC2034: the variables are the suite's (OUT, RC,
# R, BASE, CURRENT). SC2329: the runner calls each function by name.
# shellcheck disable=SC2319,SC2154,SC2034,SC2329

# Writes, in the lock folder of a repository of the workspace, the lock of another operation that is still running, in
# the form each command reads: .lock/owner of today (a live pid) and lock/owner of the publication component (another
# host: alive whatever the pid).
s_adopt_lock() { # key
  local dir="$R/.work/merges/$1"
  mkdir -p "$dir/.lock" "$dir/lock"
  printf 'pid=%s session=other operation=promote qa branch=qa since=2026-12-01T00:00:00Z\n' "$$" >"$dir/.lock/owner"
  printf 'pid=1 host=elsewhere session=other what=promote qa since=2026-12-01T00:00:00Z\n' >"$dir/lock/owner"
}

# S-394 (I-1012, I-1014 to I-1020): the usage of qa and the refusals before anything: --help (exit 0), --at with no
# value or an empty one, an unknown option, two repositories and none (exit 2); a repository not found, a folder with
# no git and a repository with no origin (exit 1). Nothing is created anywhere.
test_s_394() {
  adopt_fixture
  parity_flow_owner
  local refs
  refs="$(rrefs billing-api)"
  adopt --help
  rc_is 0
  has "qa <repo> [--at <revision>] [--create]"
  adopt billing-api --at
  rc_is 2
  has "--at needs a revision"
  adopt billing-api --at ""
  rc_is 2
  has "--at needs a revision"
  adopt billing-api --x
  rc_is 2
  has "unknown option: --x"
  adopt billing-api acme
  rc_is 2
  has "qa takes one <repo>"
  adopt
  rc_is 2
  has "usage: qa <repo> [--at <revision>] [--create]"
  adopt no-such-repo --create
  rc_is 1
  has "repo not found: projects/no-such-repo"
  mkdir -p "$R/projects/plain"
  adopt plain --create
  rc_is 1
  has "projects/plain is not a repository"
  git init -q -b main "$R/projects/lonely"
  git -C "$R/projects/lonely" commit -q --allow-empty -m base
  adopt projects/lonely --create
  rc_is 1
  has "projects/lonely has no remote: qa is adopted on the remote"
  eq "nothing created on the remote" "$refs" "$(rrefs billing-api)"
  [ ! -e "$R/.work/merges/.fixes" ]
  check "no record" $?
}

# S-395 (I-1022, I-1023, I-1025, I-1028, I-1032): qa --create on a remote with no qa: refused while another operation
# holds the lock of the repository, then when the fetch fails, then when qa is moved by someone else during the
# adoption, then when the record of the way down it leaves pending cannot be written; each refusal before the
# creation changes nothing; then created once, its way down recorded once.
test_s_395() {
  adopt_fixture
  parity_flow_owner
  local remote url main refs work
  remote="$(promote_remote billing-api)"
  url="$(git -C "$R/projects/billing-api" remote get-url origin)"
  refs="$(rrefs billing-api)"
  # The lock of another operation: refused, nothing read or created; the plan alone takes no lock.
  s_adopt_lock billing-api
  adopt billing-api --create
  rc_is 1
  has "another operation"
  eq "nothing created while locked" "$refs" "$(rrefs billing-api)"
  adopt billing-api
  rc_is 0
  has "qa: to create at"
  rm -rf "$R/.work/merges/billing-api/.lock" "$R/.work/merges/billing-api/lock"
  # A fetch that fails: refused before the plan, nothing created.
  git -C "$R/projects/billing-api" remote set-url origin "$BASE/gone.$CURRENT.git"
  adopt billing-api --create
  rc_is 1
  has "could not fetch the branches and tags of projects/billing-api; nothing changed"
  git -C "$R/projects/billing-api" remote set-url origin "$url"
  eq "nothing created when the fetch fails" "$refs" "$(rrefs billing-api)"
  # qa moved by someone else right after its creation: the check after it refuses, and says so.
  main="$(rsha billing-api main)"
  cat >"$remote/hooks/post-receive" <<HOOK
#!/usr/bin/env bash
git update-ref refs/heads/qa "$(rsha billing-api developer)"
HOOK
  chmod +x "$remote/hooks/post-receive"
  adopt billing-api --create
  rc_is 1
  has "someone moved it meanwhile"
  rm -f "$remote/hooks/post-receive"
  git -C "$remote" update-ref -d refs/heads/qa
  git -C "$R/projects/billing-api" update-ref -d refs/remotes/origin/qa
  git -C "$R/projects/billing-api" branch -q -D qa 2>/dev/null
  # A way down left pending whose record cannot be written: qa created, the refusal says what could not be written.
  main="$(adopt_main_fix)"
  mkdir -p "$R/.work/merges"
  : >"$R/.work/merges/.fixes"
  adopt billing-api --create
  rc_is 1
  has "could not create .work/merges/.fixes"
  eq "qa created at main" "$main" "$(rsha billing-api qa)"
  rm -f "$R/.work/merges/.fixes"
  # Again: qa present, checked and never moved; the way down recorded once.
  work="$(date -u +%Y-%m-%d)-adopt-billing-api"
  adopt billing-api --create
  rc_is 0
  has "qa: present at ${main:0:12}: checked, never moved"
  has "way down pending: recorded as the fix $work"
  eq "the record" "projects/billing-api	fix-qa/adoption	qa" "$(cat "$R/.work/merges/.fixes/$work")"
  eq "qa never moved" "$main" "$(rsha billing-api qa)"
}

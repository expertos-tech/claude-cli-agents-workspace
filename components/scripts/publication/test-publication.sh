#!/usr/bin/env bash
# Scenarios of publication.py on one throwaway repository (billing-api) with a throwaway bare remote, developer, qa
# and main on its remote, a changelog and two plans (one passes, one fails): built once and marked by repo-marks
# (../repo-marks/pair.sh), each case starts from them brought back by git, runs the script and checks what it printed,
# its exit code, and what the remote and the repository hold after it.
# Everything it writes stays in ./tmp/ of the product (the folder above ./publication/): its repositories, the store of
# their mark, and the temporary folders of the tool, through TMPDIR. It removes its folder there when it ends.
# Usage: bash publication/test-publication.sh
# The single quotes keep literal $ on purpose: lines to judge, programs written to a file.
# shellcheck disable=SC2016
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/publication.py"
# shellcheck source=../repo-marks/pair.sh
. "$HERE/../repo-marks/pair.sh"
TMP_ROOT="$(cd "$HERE/.." && pwd)/tmp"
mkdir -p "$TMP_ROOT" || exit 2
WORK="$(mktemp -d "$TMP_ROOT/test-publication.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
# git never walks up out of the folder holding the run's folder: a git command in a folder of the run that is no
# repository fails ("not a git repository") instead of reaching the repository holding it. Absolute and real, as git
# takes it. No global or system configuration is read or written (below).
GIT_CEILING_DIRECTORIES="$(cd "$TMP_ROOT" && pwd -P)"
export GIT_CEILING_DIRECTORIES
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
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0 LC_ALL=C
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.com GIT_COMMITTER_NAME=Test
export GIT_COMMITTER_EMAIL=test@example.com
fails=0
passes=0

ok() { passes=$((passes + 1)); }
bad() {
  fails=$((fails + 1))
  echo "FAIL [$CASE] $1"
}
has() { if grep -qF -- "$1" <<<"$OUT"; then ok; else bad "missing: $1"; fi; }
hasnt() { if grep -qF -- "$1" <<<"$OUT"; then bad "unexpected: $1"; else ok; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok; else bad "exit $RC, want $1: $OUT"; fi; }
same() { if [ "$1" = "$2" ]; then ok; else bad "$3: '$1' is not '$2'"; fi; }
run() {
  OUT="$(python3 -I "$TOOL" "$@" 2>&1)"
  RC=$?
}
g() { git -C "$R" "$@"; }
remote_sha() { git -C "$O" rev-parse --verify --quiet "$1"; }
# Everything the repository and the remote hold as refs, to prove a run wrote nothing.
refs() { git -C "$R" for-each-ref --format='%(refname) %(objectname)' && git -C "$O" for-each-ref; }

# A fresh case in $D: a bare remote $O and a repository $R with developer, qa and main at one commit whose changelog
# says 1.0.0, the flow file $F, the plans $PASS and $FAIL; the repository is on developer. Built the first time and
# marked; every later case gets them back by git and whatever else it wrote in $D removed. The name each case gives
# is the case's own, read by no one.
fresh() {
  D="$WORK/world"
  R="$D/billing-api"
  O="$D/billing-api.git"
  F="$D/flow.json"
  PASS="$D/plan-pass.sh"
  FAIL="$D/plan-fail.sh"
  pair_case "$D" fresh build_fresh || bad "the world is not at its mark"
}

build_fresh() {
  git init -q --bare -b main "$O"
  git init -q -b main "$R"
  printf '# Changelog\n\n## 1.0.0\n\n- First version.\n' >"$R/CHANGELOG.md"
  printf 'rate=1\n' >"$R/billing.conf"
  g add -A
  g commit -qm "chore: first commit"
  g remote add origin "$O"
  g branch developer
  g branch qa
  g push -q origin main qa developer
  g switch -q developer
  cat >"$F" <<'EOF'
{"remote": "origin", "branches": ["developer", "qa", "main"],
 "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
 "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}
EOF
  printf '#!/bin/sh\necho "plan ran in $1 against $2"\ntest -f "$1/CHANGELOG.md"\n' >"$PASS"
  printf '#!/bin/sh\necho "acme check failed"\nexit 3\n' >"$FAIL"
  chmod +x "$PASS" "$FAIL"
}

# Commit a file on the current branch of $R.
change() {
  printf '%s\n' "$2" >"$R/$1"
  g add -A
  g commit -qm "${3:-feat: $1}"
}

# Write the changelog with a version on top.
version() { printf '# Changelog\n\n## %s\n\n- %s.\n' "$1" "${2:-A change}" >"$R/CHANGELOG.md"; }

prove() { run prove "$R" --flow "$F" --plan "${3:-$PASS}" --commit "$1" --base "$2"; }

# developer gets a 1.1.0 commit, proven against qa, promoted to qa.
to_qa() {
  version 1.1.0 "Billing rates"
  change rates.txt "${1:-rate=2}"
  g push -q origin developer
  prove developer origin/qa
  run promote "$R" --flow "$F" --plan "$PASS" --to qa
}

CASE=help
fresh help
run --help
rc_is 0
has "Usage:"
has "publication.py promote <repo>"

CASE='usage-errors'
fresh usage
run
rc_is 2
run status "$R"
rc_is 2
has "--flow is missing or empty"
run status relative/path --flow "$F"
rc_is 2
has "<repo> is not an absolute path"
run status "$R" --flow "$F" --plan "$PASS"
rc_is 2
has "status does not take --plan"
run promote "$R" --flow "$F" --plan "$PASS"
rc_is 2
has "promote needs --to"
run promote "$R" --flow "$F" --plan "$PASS" --to developer
rc_is 2
has "not a branch of the chain above the first"
run fix "$R" --flow "$F" --plan "$PASS" --on developer --ref HEAD
rc_is 2
run down "$R" --flow "$F" --into developer
rc_is 2
has "--into, --ref and --plan go together"
run prove "$R" --flow "$F" --plan "$D/no-plan" --commit HEAD --base HEAD
rc_is 2
has "not an executable file"
run prove "$R" --flow "$F" --plan "$PASS" --commit no-such-rev --base HEAD
rc_is 2
has "no such commit"
printf '{"remote": "origin", "branches": ["developer"], "tags": {}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/p", "extra": 1}' >"$D/bad.json"
run status "$R" --flow "$D/bad.json"
rc_is 2
has "unknown keys: extra"
printf '{"remote": "upstream", "branches": ["developer", "qa"], "tags": {}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/p"}' >"$D/bad.json"
run status "$R" --flow "$D/bad.json"
rc_is 2
has "is not a remote of the repository"
printf '{"remote": "origin", "branches": ["developer", "qa"], "tags": {"qa": "v{tag}"}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/p"}' >"$D/bad.json"
run status "$R" --flow "$D/bad.json"
rc_is 2
printf '{"remote": "origin", "branches": ["developer", "staging"], "tags": {}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/p"}' >"$D/bad.json"
run status "$R" --flow "$D/bad.json"
rc_is 2
has "the remote origin holds no branch staging"

CASE='status-reads-the-remote'
fresh status
run status "$R" --flow "$F"
rc_is 0
has "remote: origin"
has "branch developer $(g rev-parse --short=7 HEAD)"
has "branch main $(g rev-parse --short=7 HEAD)"
has "way down: none"
first="$OUT"
run status "$R" --flow "$F"
same "$first" "$OUT" "two runs differ"

CASE='prove-records-pass-and-fail'
fresh prove
version 1.1.0
change rates.txt rate=2
prove developer origin/qa "$FAIL"
rc_is 1
has "acme check failed"
has "proof fail: $(g rev-parse --short=7 HEAD) against"
has "exit 3"
prove developer origin/qa
rc_is 0
has "plan ran in"
has "proof pass:"
has "recorded: refs/notes/proofs"
OUT="$(g notes --ref refs/notes/proofs show HEAD)"
has '"result": "fail"'
has '"result": "pass"'
same "$(g worktree list | wc -l | tr -d ' ')" 1 "worktrees left"
prove origin/qa developer
rc_is 1
has "is not an ancestor of --commit"

CASE='prove-dry-run-records-nothing'
fresh prove-dry
change rates.txt rate=2
before="$(refs)"
prove developer origin/qa
prove developer origin/qa >/dev/null
g notes --ref refs/notes/proofs remove HEAD 2>/dev/null
g update-ref -d refs/notes/proofs
before="$(refs)"
run prove "$R" --flow "$F" --plan "$PASS" --commit developer --base origin/qa --dry-run
rc_is 0
has "would prove:"
hasnt "plan ran in"
same "$(refs)" "$before" "refs changed"

CASE='promote-refused-without-a-recorded-pass'
fresh no-proof
version 1.1.0
change rates.txt rate=2
g push -q origin developer
qa_before="$(remote_sha qa)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "refused: $(g rev-parse --short=7 HEAD) has no recorded pass of the plan $PASS"
has "no proof recorded"
has "prove $R --flow $F --plan $PASS --commit $(g rev-parse HEAD) --base $qa_before"
same "$(remote_sha qa)" "$qa_before" "qa moved"
prove developer origin/qa "$FAIL"
run promote "$R" --flow "$F" --plan "$FAIL" --to qa
rc_is 1
has "its last proof fail"
prove developer origin/qa
cp "$PASS" "$D/plan-other.sh"
echo "# another plan" >>"$D/plan-other.sh"
run promote "$R" --flow "$F" --plan "$D/plan-other.sh" --to qa
rc_is 1
has "no proof recorded"
same "$(remote_sha qa)" "$qa_before" "qa moved"

# prove --untested runs no plan and records "untested", never a pass: promote refuses it without --untested and
# publishes it with --untested, saying it was never counted passed; fix the same; other commands refuse the option.
CASE='untested-recorded-and-accepted-only-with-untested'
fresh untested
version 1.1.0
change rates.txt rate=2
g push -q origin developer
dev="$(g rev-parse HEAD)"
qa_before="$(remote_sha qa)"
run prove "$R" --flow "$F" --plan "$PASS" --commit developer --base origin/qa --untested --dry-run
rc_is 0
has "would record untested (not run): ${dev:0:7}"
if g notes --ref refs/notes/proofs show HEAD >/dev/null 2>&1; then bad "dry run recorded"; else ok; fi
run prove "$R" --flow "$F" --plan "$PASS" --commit developer --base origin/qa --untested
rc_is 0
hasnt "plan ran in"
has "proof untested: ${dev:0:7} against ${qa_before:0:7}"
has "not run, never counted passed"
has "recorded: refs/notes/proofs on ${dev:0:7}"
OUT="$(g notes --ref refs/notes/proofs show HEAD)"
has '"result": "untested"'
hasnt '"result": "pass"'
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "refused: ${dev:0:7} has no recorded pass of the plan $PASS against ${qa_before:0:7} (its last proof untested)"
has "an untested record is published only with --untested"
hasnt "untested, not run"
same "$(remote_sha qa)" "$qa_before" "qa moved"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --untested
rc_is 0
has "untested, not run: ${dev:0:7} against ${qa_before:0:7}, plan $PASS; never counted passed"
has "tag v1.1.0-rc.1 ${dev:0:7}"
same "$(remote_sha qa)" "$dev" "qa"
prove origin/qa origin/main "$FAIL"
run promote "$R" --flow "$F" --plan "$FAIL" --to main --untested
rc_is 1
has "its last proof fail"
same "$(remote_sha main)" "$qa_before" "main moved"
g switch -q -c fix/rate origin/qa
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
run prove "$R" --flow "$F" --plan "$PASS" --commit fix/rate --base origin/qa --untested
rc_is 0
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/rate --dry-run
rc_is 1
has "(its last proof untested)"
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/rate --untested --dry-run
rc_is 0
has "untested, not run: ${fix:0:7} against ${dev:0:7}, plan $PASS; never counted passed"
run down "$R" --flow "$F" --untested
rc_is 2
has "down does not take --untested"
run status "$R" --flow "$F" --untested
rc_is 2
has "status does not take --untested"

# A plan that leaves a tracked file of the worktree changed fails, whatever its exit, with the status --short lines;
# an untracked file it writes is not a change.
CASE='plan-changing-a-tracked-file-fails'
fresh plan-writes
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
printf '#!/bin/sh\necho "rate=9" >>"$1/billing.conf"\nexit 0\n' >"$D/plan-writes.sh"
printf '#!/bin/sh\necho "scratch" >"$1/scratch.txt"\nexit 0\n' >"$D/plan-untracked.sh"
chmod +x "$D/plan-writes.sh" "$D/plan-untracked.sh"
prove developer origin/qa "$D/plan-writes.sh"
rc_is 1
has "plan changed tracked files in the worktree:"
has "   M billing.conf"
has "proof fail: ${dev:0:7} against"
has "exit 0"
OUT="$(g notes --ref refs/notes/proofs show HEAD)"
has '"result": "fail"'
has '"changed": [" M billing.conf"]'
same "$(g worktree list | wc -l | tr -d ' ')" 1 "worktrees left"
prove developer origin/qa "$D/plan-untracked.sh"
rc_is 0
has "proof pass: ${dev:0:7}"
hasnt "plan changed tracked files"

CASE='promote-qa-dry-run-publishes-nothing'
fresh promote-dry
version 1.1.0
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --dry-run
rc_is 0
has "promote qa: developer $(g rev-parse --short=7 HEAD), version 1.1.0"
has "tag v1.1.0-rc.1 $(g rev-parse --short=7 HEAD)"
has "dry run: would publish 1 branch and 1 tag to origin in one atomic push; nothing published"
same "$(refs)" "$before" "refs changed"

CASE='promote-qa-then-main-with-tags'
fresh promote
to_qa
rc_is 0
dev="$(g rev-parse HEAD)"
has "branch qa "
has "tag v1.1.0-rc.1 ${dev:0:7}"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(printf '%s\n' "$OUT" | tail -n 1)" "closing check: passed" "last line"
hasnt "one ref at a time"
same "$(remote_sha qa)" "$dev" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "rc tag"
same "$(git -C "$O" cat-file -t v1.1.0-rc.1)" "tag" "tag type"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$dev" "local tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "nothing to promote: qa already holds developer"
change rates.txt rate=3
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
has "tag v1.1.0-rc.2 "
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "has no recorded pass"
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 0
has "tag v1.1.0 "
same "$(remote_sha main)" "$(remote_sha qa)" "main"
same "$(remote_sha 'v1.1.0^{commit}')" "$(remote_sha main)" "final tag"
run status "$R" --flow "$F"
has "v1.1.0 v1.1.0-rc.2"
change notes.txt more
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "version 1.1.0 is not newer than the released 1.1.0: cut a new version in CHANGELOG.md"

CASE='changelog-unreleased-or-missing-version'
fresh changelog
printf '# Changelog\n\n## Unreleased\n\n- Rates.\n\n## 1.0.0\n\n- First version.\n' >"$R/CHANGELOG.md"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "has entries under Unreleased: cut its version first"
printf '# Changelog\n\nNothing yet.\n' >"$R/CHANGELOG.md"
change rates.txt rate=3
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "has no version heading"
printf '# Changelog\n\n## Unreleased\n\n## [1.2.0] - 2026-01-01\n\n- Rates.\n' >"$R/CHANGELOG.md"
change rates.txt rate=4
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
has "tag v1.2.0-rc.1"

CASE='atomic-a-rejected-tag-moves-no-branch'
fresh atomic
printf '#!/bin/sh\ncase "$1" in refs/tags/*) echo "acme: no tags"; exit 1;; esac\n' >"$O/hooks/update"
chmod +x "$O/hooks/update"
qa_before="$(remote_sha qa)"
to_qa
rc_is 1
has "rejected the push: nothing published (the push is atomic)"
same "$(remote_sha qa)" "$qa_before" "qa moved"
if g rev-parse --verify --quiet refs/tags/v1.1.0-rc.1 >/dev/null; then bad "local tag written"; else ok; fi

# A remote that takes no atomic push: each push it receives is logged as one line of its refs, in $D/pushes.log;
# while $D/closed exists it rejects every push, while $D/no-tags exists every push of a tag.
no_atomic() {
  git -C "$O" config receive.advertiseAtomic false
  cat >"$O/hooks/pre-receive" <<HOOK
#!/bin/sh
refs=""
while read -r _old _new ref; do refs="\$refs\$ref "; done
echo "\$refs" >>"$D/pushes.log"
test -e "$D/closed" && { echo "acme: closed"; exit 1; }
case "\$refs" in *refs/tags/*) test -e "$D/no-tags" && { echo "acme: no tags"; exit 1; } ;; esac
exit 0
HOOK
  chmod +x "$O/hooks/pre-receive"
}
pushes() { tr -s ' \n' ' ' <"$D/pushes.log" | sed 's/ $//'; }
records_left() { find "$R/.git/publication-pending" -type f 2>/dev/null | wc -l | tr -d ' '; }
# developer gets a 1.1.0 commit, pushed and proven against qa; the log of the remote's pushes starts after it.
ready_for_qa() {
  version 1.1.0 "Billing rates"
  change rates.txt rate=2
  g push -q origin developer
  prove developer origin/qa
  rm -f "$D/pushes.log"
}
promote_qa() { run promote "$R" --flow "$F" --plan "$PASS" --to qa; }

CASE='no-atomic-remote-the-branch-first-then-the-tag'
fresh no-atomic
no_atomic
ready_for_qa
promote_qa
rc_is 0
dev="$(g rev-parse HEAD)"
has "no atomic push: origin does not take one; one ref at a time, the branches first"
has "pushed refs/heads/qa ${dev:0:7}: checked on origin"
has "pushed refs/tags/v1.1.0-rc.1 ${dev:0:7}: checked on origin"
has "published: 1 branch and 1 tag to origin, one ref at a time (origin takes no atomic push)"
same "$(wc -l <"$D/pushes.log" | tr -d ' ')" 2 "pushes"
same "$(pushes)" "refs/heads/qa refs/tags/v1.1.0-rc.1" "order"
same "$(remote_sha qa)" "$dev" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "rc tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$dev" "local tag"
same "$(records_left)" 0 "record left"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "nothing to promote: qa already holds developer"

CASE='no-atomic-a-stop-after-the-branch-then-a-rerun-pushes-the-tag'
fresh no-atomic-stop
no_atomic
ready_for_qa
touch "$D/no-tags"
promote_qa
rc_is 1
dev="$(g rev-parse HEAD)"
has "pushed refs/heads/qa ${dev:0:7}: checked on origin"
has "refs/tags/v1.1.0-rc.1 ${dev:0:7} is not on origin: the publication stopped after 1 of 2 refs"
has "rerun the same command to finish it"
has "promote $R --flow $F --plan $PASS --to qa"
same "$(remote_sha qa)" "$dev" "qa"
if remote_sha refs/tags/v1.1.0-rc.1 >/dev/null; then bad "tag on the remote"; else ok; fi
if g rev-parse --verify --quiet refs/tags/v1.1.0-rc.1 >/dev/null; then bad "local tag written"; else ok; fi
same "$(records_left)" 1 "record"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "a publication to origin was left halfway (promote --to qa): finish it first"
rm "$D/no-tags" "$D/pushes.log"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --dry-run
rc_is 0
has "skip refs/heads/qa ${dev:0:7}: already on origin"
has "would push refs/tags/v1.1.0-rc.1 ${dev:0:7}"
has "dry run: would finish publishing 1 branch and 1 tag to origin"
same "$(refs)" "$before" "refs changed"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
has "resume: the publication to origin left halfway (promote --to qa)"
has "skip refs/heads/qa ${dev:0:7}: already on origin"
has "pushed refs/tags/v1.1.0-rc.1 ${dev:0:7}: checked on origin"
has "published: 1 branch and 1 tag to origin, one ref at a time"
same "$(pushes)" "refs/tags/v1.1.0-rc.1" "only the tag pushed"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "rc tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$dev" "local tag"
same "$(records_left)" 0 "record left"

CASE='no-atomic-a-tag-at-another-sha-stops-the-rerun-nothing-moved'
fresh no-atomic-other
no_atomic
ready_for_qa
touch "$D/closed"
qa_before="$(remote_sha qa)"
promote_qa
rc_is 1
has "the publication stopped after 0 of 2 refs"
same "$(remote_sha qa)" "$qa_before" "qa moved"
rm "$D/closed"
g push -q origin "$qa_before:refs/tags/v1.1.0-rc.1"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "a ref is on origin at another sha: stopped, nothing moved"
has "refs/tags/v1.1.0-rc.1 is on origin at ${qa_before:0:7}"
has "rm "
same "$(refs)" "$before" "refs changed"
same "$(remote_sha qa)" "$qa_before" "qa moved"

CASE='no-atomic-a-fix-and-its-way-down-the-branches-first'
fresh no-atomic-fix
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
no_atomic
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "published: 3 branches and 1 tag to origin, one ref at a time"
same "$(pushes)" "refs/heads/main refs/heads/qa refs/heads/developer refs/tags/v1.1.1" "order"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "tag"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi

CASE='no-atomic-a-fix-stopped-before-its-tag-rerun-keeps-its-merge'
fresh no-atomic-fix-stop
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
no_atomic
touch "$D/no-tags"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "is not on origin: the publication stopped after 3 of 4 refs"
same "$(records_left)" 1 "record"
merge="$(remote_sha developer)"
same "$(git -C "$O" log -1 --format=%s developer)" "Merge branch 'qa' into developer" "merge message"
rm "$D/no-tags" "$D/pushes.log"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "resume: the publication to origin left halfway (fix --on main --ref fix/rate)"
has "skip refs/heads/developer ${merge:0:7}: already on origin"
has "branch developer "
has "${merge:0:7} (merge of qa)"
has "pushed refs/tags/v1.1.1 ${fix:0:7}: checked on origin"
has "published: 3 branches and 1 tag to origin, one ref at a time"
has "closing check: passed"
same "$(pushes)" "refs/tags/v1.1.1" "only the tag pushed"
same "$(remote_sha developer)" "$merge" "developer moved"
same "$(records_left)" 0 "record left"

CASE='fix-main-and-its-way-down-in-one-push'
fresh fix-main
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run
rc_is 0
has "branch qa "
has "(fast-forward to main)"
has "branch developer ${dev_before:0:7}..merge (merge of qa)"
has "dry run: would publish 3 branches and 1 tag"
same "$(refs)" "$before" "refs changed"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "fix main: ${fix:0:7}, version 1.1.1"
has "tag v1.1.1 ${fix:0:7}"
has "published: 3 branches and 1 tag to origin in one atomic push"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "tag"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi
if git -C "$O" merge-base --is-ancestor "$dev_before" developer; then ok; else bad "developer lost its work"; fi
same "$(git -C "$O" log -1 --format=%s developer)" "Merge branch 'qa' into developer" "merge message"
run status "$R" --flow "$F"
has "way down: none"

CASE='fix-main-needs-a-new-version'
fresh fix-version
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
main_before="$(remote_sha main)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "version 1.1.0 is not newer than the released 1.1.0"
same "$(remote_sha main)" "$main_before" "main moved"

CASE='fix-qa-takes-the-next-candidate'
fresh fix-qa
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa
rc_is 0
has "tag v1.1.0-rc.2 "
has "branch developer"
same "$(remote_sha qa)" "$(g rev-parse fix/qa)" "qa"
same "$(remote_sha developer)" "$(g rev-parse fix/qa)" "developer fast-forward"
same "$(remote_sha main)" "$(g rev-parse origin/main)" "main moved"

CASE='fix-not-built-on-the-tip-needs-the-person'
fresh fix-forced
to_qa
g switch -q -c fix/old main
change rates.txt rate=0 "fix: built on an old qa"
prove fix/old main
qa_before="$(remote_sha qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/old
rc_is 1
has "is not built on origin/qa"
has "would drop the 1 commit of qa it lacks"
has "this script never does it"
has "git -C $R push --force-with-lease=refs/heads/qa:$qa_before origin $(g rev-parse fix/old):refs/heads/qa"
same "$(remote_sha qa)" "$qa_before" "qa moved"

CASE='way-down-conflict-refuses-the-next-fix-until-resolved'
fresh conflict
to_qa rate=2
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change rates.txt rate=9 "feat: developer's rate"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q -c fix/rate origin/main
version 1.1.1
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "pending: developer cannot take qa"
has "conflict in rates.txt"
has "published: 2 branches and 1 tag"
same "$(remote_sha main)" "$(g rev-parse fix/rate)" "main"
same "$(remote_sha qa)" "$(g rev-parse fix/rate)" "qa"
same "$(remote_sha developer)" "$dev_before" "developer moved"
run status "$R" --flow "$F"
has "pending: qa holds 1 commit developer lacks"
has "way down: pending"
g switch -q -c fix/second origin/qa
version 1.1.2
change other.txt y "fix: another"
prove fix/second origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/second
rc_is 1
has "refused: no fix on qa while a way down is pending: qa holds 1 commit developer lacks"
has "down $R --flow $F"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "no promotion to qa while a way down is pending"
run down "$R" --flow "$F"
rc_is 1
has "pending: developer cannot take qa"
same "$(remote_sha developer)" "$dev_before" "developer moved"
g switch -q --detach origin/developer
g merge -q origin/qa >/dev/null 2>&1
printf 'rate=9.5\n' >"$R/rates.txt"
g add -A
g commit -qm "Merge branch 'qa' into developer"
resolved="$(g rev-parse HEAD)"
run down "$R" --flow "$F" --into developer --ref "$resolved" --plan "$PASS"
rc_is 1
has "has no recorded pass"
prove "$resolved" origin/developer
run down "$R" --flow "$F" --into developer --ref "$resolved" --plan "$PASS"
rc_is 0
has "(merge of qa, resolved)"
same "$(remote_sha developer)" "$resolved" "developer"
run status "$R" --flow "$F"
has "way down: none"
run down "$R" --flow "$F"
rc_is 1
has "nothing to bring down"

CASE='down-brings-a-branch-pushed-from-elsewhere'
fresh down
to_qa
g switch -q --detach origin/main
change hotfix.txt z "fix: pushed to main by hand"
g push -q origin HEAD:main
run down "$R" --flow "$F" --dry-run
rc_is 0
has "branch qa "
has "dry run: would publish 2 branches and 0 tags"
run down "$R" --flow "$F"
rc_is 0
has "published: 2 branches and 0 tags"
if git -C "$O" merge-base --is-ancestor main developer; then ok; else bad "developer lacks main"; fi

CASE='timeout-usage'
fresh timeout-usage
run status "$R" --flow "$F" --timeout 0
rc_is 2
has "--timeout: not a whole number of seconds from 1"
run status "$R" --flow "$F" --timeout soon
rc_is 2
has "--timeout: not a whole number of seconds from 1"
run prove "$R" --flow "$F" --plan "$PASS" --commit developer --base origin/qa --timeout 5
rc_is 2
has "prove does not take --timeout"
run status "$R" --flow "$F" --timeout 30
rc_is 0
has "way down: none"

# A remote that never answers: its upload-pack and receive-pack wait far longer than the limit of 1 second.
CASE='timeout-remote-never-answers'
fresh timeout
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
rc_is 0
HANG="$D/hang.sh"
printf '#!/bin/sh\nexec sleep 20\n' >"$HANG"
chmod +x "$HANG"
g config remote.origin.uploadpack "$HANG"
before="$(refs)"
start=$SECONDS
run status "$R" --flow "$F" --timeout 1
rc_is 1
has "refused: git ls-remote origin did not answer within 1 s"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --timeout 1
rc_is 1
has "refused: git fetch origin did not answer within 1 s"
hasnt "published:"
if [ $((SECONDS - start)) -lt 15 ]; then ok; else bad "the calls waited past the limit"; fi
same "$(refs)" "$before" "refs after the refused runs"
g config --unset remote.origin.uploadpack
g config remote.origin.receivepack "$HANG"
qa_before="$(remote_sha qa)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --timeout 1
rc_is 1
has "refused: git push origin did not answer within 1 s"
has "the push is atomic"
hasnt "published:"
same "$(remote_sha qa)" "$qa_before" "qa after the refused push"

CASE='check-usage'
fresh check-usage
run check "$R" --flow "$F"
rc_is 2
has "check needs --branch"
run check "$R" --flow "$F" --branch developer
rc_is 2
has "--branch: not <name>=<sha>"
run check "$R" --flow "$F" --branch developer=no-such-rev
rc_is 2
has "no such commit"
run check "$R" --flow "$F" --branch developer=HEAD --plan "$PASS"
rc_is 2
has "check does not take --plan"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --gone fix/rate
rc_is 2
has "promote does not take --gone"
run status "$R" --flow "$F" --down
rc_is 2
has "status does not take --down"

CASE='check-after-a-fix-whose-branch-is-on-the-remote'
fresh check-fix
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
g push -q origin fix/qa
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa
rc_is 0
has "closing check: passed"
fix="$(g rev-parse fix/qa)"
g branch -q -D qa
before="$(refs)"
run check "$R" --flow "$F" --branch "qa=$fix" --branch "developer=$fix" --tag "v1.1.0-rc.2=$fix" --down \
  --gone fix/qa --local --clean
rc_is 1
has "pending: branch fix/qa is still on origin"
has "pending: ${fix:0:7} is not on the local branch qa: there is no local branch qa"
has "pending: ${fix:0:7} is not on the local branch developer ("
has "closing check: failed (3 pending)"
hasnt "is not on origin/"
hasnt "a way down"
same "$(refs)" "$before" "refs changed by the check"
first="$OUT"
run check "$R" --flow "$F" --branch "qa=$fix" --branch "developer=$fix" --tag "v1.1.0-rc.2=$fix" --down \
  --gone fix/qa --local --clean
same "$OUT" "$first" "two runs differ"
g push -q origin --delete fix/qa
run check "$R" --flow "$F" --branch "qa=$fix" --tag "v1.1.0-rc.2=$fix" --down --gone fix/qa --pr-branch fix/qa
rc_is 0
hasnt "pending:"
has "closing check: passed"

CASE='check-names-each-thing-missing'
fresh check-missing
first="$(g rev-parse HEAD)"
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
printf 'draft\n' >"$R/notes.txt"
g tag -a v0.9.0 -m v0.9.0 "$first"
git -C "$O" fetch -q "$R" refs/tags/v0.9.0:refs/tags/v0.9.0
run check "$R" --flow "$F" --branch "developer=$dev" --branch "staging=$first" --tag "v1.0.0=$first" \
  --tag "v0.9.0=$dev" --clean --pr-branch developer
rc_is 1
has "pending: ${dev:0:7} is not on origin/developer (${first:0:7})"
has "pending: ${first:0:7} is not on origin/staging: origin holds no branch staging"
has "pending: tag v1.0.0 is not on origin"
has "pending: tag v0.9.0 is on ${first:0:7} on origin, not on ${dev:0:7}"
has "pending: pull-request branch developer is still on origin"
has "pending: a change not committed: ?? notes.txt"
has "closing check: failed (6 pending)"
rm "$R/notes.txt"
g push -q origin developer
run check "$R" --flow "$F" --branch "developer=$first" --branch "developer=$dev" --clean --dry-run
rc_is 0
has "closing check: passed"
# A repository inside the working tree that it does not track is no change of it; a file beside it is.
git init -q -b main "$R/vendor"
git -C "$R/vendor" commit -q --allow-empty -m "its own"
run check "$R" --flow "$F" --branch "developer=$dev" --clean
rc_is 0
has "closing check: passed"
printf 'draft\n' >"$R/notes.txt"
run check "$R" --flow "$F" --branch "developer=$dev" --clean
rc_is 1
has "pending: a change not committed: ?? notes.txt"
hasnt "vendor"
rm -rf "$R/vendor" "$R/notes.txt"

CASE='check-a-way-down-pending'
fresh check-down
to_qa rate=2
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change rates.txt rate=9 "feat: developer's rate"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "pending: developer cannot take qa"
has "closing check: passed"
run check "$R" --flow "$F" --branch "main=$(g rev-parse fix/rate)" --down
rc_is 1
has "pending: a way down: qa holds 1 commit developer lacks"
has "closing check: failed (1 pending)"

CASE='check-an-unreadable-remote'
fresh check-unreadable
g remote set-url origin "$D/no-such-remote.git"
run check "$R" --flow "$F" --branch "developer=$(g rev-parse HEAD)" --clean
rc_is 1
has "pending: the remote origin cannot be read: git ls-remote:"
has "closing check: failed (1 pending)"

# The remote drops the tag right after it took the push: the publication stands, the closing check fails, exit 1.
CASE='closing-check-fails-after-a-promotion'
fresh closing-fails
printf '#!/bin/sh\ngit update-ref -d refs/tags/v1.1.0-rc.1\n' >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
to_qa
rc_is 1
dev="$(g rev-parse HEAD)"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "pending: tag v1.1.0-rc.1 is not on origin"
has "closing check: failed (1 pending)"
same "$(remote_sha qa)" "$dev" "qa not published"

CASE='lock-and-log-usage'
fresh lock-usage
LK="$D/locks"
mkdir -p "$LK"
run status "$R" --flow "$F" --lock "$LK"
rc_is 2
has "status does not take --lock"
run check "$R" --flow "$F" --branch "developer=$(g rev-parse HEAD)" --log "$D/run.log"
rc_is 2
has "check does not take --log"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --session s-1
rc_is 2
has "--session goes with --lock"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock relative
rc_is 2
has "--lock is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$D/no-such-folder"
rc_is 2
has "--lock $D/no-such-folder: not a folder"
run lock "$LK" --what "merge into developer" true
rc_is 2
has "lock needs -- <command...>"
run lock "$LK" -- true
rc_is 2
has "lock needs --what"
run log "$D/run.log" shipped --repo "$R" --run "promote qa" --branch developer --target qa --sha "$(g rev-parse HEAD)"
rc_is 2
has "log: <step> is one of version, tested, pushed, tagged, close, pr, recorded, deleted"
run log "$D/run.log" pr --repo "$R" --run "promote qa" --branch developer --target qa --sha HEAD
rc_is 2
has "log needs --sha, a full commit id"

# lock runs its command under the lock, passes its exit code through, and releases the lock whatever the exit.
CASE='lock-runs-a-command-and-releases'
fresh lock-command
LK="$D/locks"
mkdir -p "$LK"
run lock "$LK" --what "merge into developer" --session s-7 -- sh -c 'cat "$1/lock/owner"; exit 4' sh "$LK"
rc_is 4
has "pid="
has "host="
has " session=s-7 what=merge into developer since="
if [ -e "$LK/lock" ]; then bad "lock left after the command"; else ok; fi
run lock "$LK" --what "merge into developer" -- true
rc_is 0
run lock "$LK" --what "merge into developer" --dry-run -- touch "$D/ran"
rc_is 0
has "dry run: would run under the lock of $LK: touch $D/ran"
if [ -e "$D/ran" ] || [ -e "$LK/lock" ]; then bad "the dry run ran or locked"; else ok; fi

# A slow remote keeps a promote running: a second promote and lock -- <command> are refused, naming it; the first ends.
CASE='lock-two-promotes-one-runs'
fresh lock-concurrent
LK="$D/locks"
mkdir -p "$LK"
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
SLOW="$D/slow.sh"
printf '#!/bin/sh\nsleep 3\nexec git-upload-pack "$@"\n' >"$SLOW"
chmod +x "$SLOW"
g config remote.origin.uploadpack "$SLOW"
python3 -I "$TOOL" promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK" --session s-1 >"$D/first.out" 2>&1 &
first=$!
for _ in $(seq 50); do [ -s "$LK/lock/owner" ] && break; sleep 0.1; done
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK" --session s-2
rc_is 1
has "refused: publication promote qa is running in $R since "
has "(pid $first)"
has "session s-1"
hasnt "published:"
run lock "$LK" --what "merge into developer" -- touch "$D/ran"
rc_is 1
has "refused: publication promote qa is running in $LK since "
if [ -e "$D/ran" ]; then bad "the command ran under a held lock"; else ok; fi
wait "$first"
RC=$?
OUT="$(cat "$D/first.out")"
rc_is 0
has "published: 1 branch and 1 tag"
if [ -e "$LK/lock" ]; then bad "lock left after the promote"; else ok; fi

# A lock of a pid that is gone, on this host, is taken over with an attention line; a refused run releases it too.
CASE='lock-stale-is-taken-over'
fresh lock-stale
LK="$D/locks"
mkdir -p "$LK/lock"
sh -c 'exit 0' &
dead=$!
wait "$dead"
host="$(python3 -I -c 'import socket; print(socket.gethostname())')"
printf 'pid=%s host=%s session= what=publication promote qa since=2026-01-01T00:00:00Z\n' "$dead" "$host" \
  >"$LK/lock/owner"
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK"
rc_is 0
has "attention: the lock of $R was held by publication promote qa since 2026-01-01T00:00:00Z (pid $dead), a process that is gone: taken over"
has "published: 1 branch and 1 tag"
if [ -e "$LK/lock" ] || compgen -G "$LK/*gone*" >/dev/null; then bad "lock left after the promote"; else ok; fi
run promote "$R" --flow "$F" --plan "$PASS" --to qa --lock "$LK"
rc_is 1
has "nothing to promote"
if [ -e "$LK/lock" ]; then bad "lock left after a refusal"; else ok; fi
printf 'pid=%s host=another-host session= what=publication fix main since=2026-01-01T00:00:00Z\n' "$dead" \
  >"$D/owner"
mkdir "$LK/lock"
cp "$D/owner" "$LK/lock/owner"
run promote "$R" --flow "$F" --plan "$PASS" --to main --lock "$LK"
rc_is 1
has "refused: publication fix main is running in $R since 2026-01-01T00:00:00Z (pid $dead)"
has "it runs on another-host"

# A promote that stopped after its push and before its tag: the same command with the same log tags, pushes nothing else.
CASE='log-resumes-a-promote-after-the-push'
fresh log-resume
L="$D/run.log"
version 1.1.0 "Billing rates"
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
g push -q origin developer
prove developer origin/qa
g push -q origin developer:qa
run log "$L" tested --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
rc_is 0
has "logged: tested promote qa qa ${dev:0:7}"
run log "$L" pushed --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L" --dry-run
rc_is 0
has "resume promote qa: qa ${dev:0:7} pushed, its tag missing, version 1.1.0"
has "dry run: would publish 0 branches and 1 tag"
same "$(wc -l <"$L" | tr -d ' ')" 2 "the dry run logged"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 0
has "resume promote qa: qa ${dev:0:7} pushed, its tag missing, version 1.1.0"
has "tag v1.1.0-rc.1 ${dev:0:7}"
hasnt "branch qa"
has "published: 0 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha qa)" "$dev" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "rc tag"
OUT="$(tail -n 1 "$L")"
has '"step": "tagged"'
has '"target": "v1.1.0-rc.1"'
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 1
has "nothing to promote: qa already holds developer"
# A logged push whose target moved since: refused.
change notes.txt more
g push -q origin developer:qa
run log "$L" pushed --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
remote_before="$(git -C "$O" for-each-ref)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 1
has "refused: origin/qa is at $(g rev-parse --short=7 HEAD), no longer at ${dev:0:7} that promote qa pushed in the log $L"
same "$(git -C "$O" for-each-ref)" "$remote_before" "remote changed"

# A promote with --log writes its steps; a fix whose branch is gone and whose way down conflicts is found by down.
CASE='log-steps-and-the-fix-found-by-down'
fresh log-fix
L="$D/run.log"
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --log "$L"
rc_is 0
OUT="$(cat "$L")"
has '"run": "promote qa", "sha": "'"$(g rev-parse HEAD)"'", "step": "tested", "target": "qa"'
has '"step": "pushed", "target": "qa"'
has '"step": "tagged", "target": "v1.1.0-rc.1"'
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main --log "$L"
rc_is 0
change rates.txt rate=9 "feat: developer's rate"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --log "$L"
rc_is 0
has "pending: developer cannot take qa"
OUT="$(grep '"run": "fix main"' "$L")"
has '"branch": "fix/rate", "repo": "'"$R"'", "run": "fix main", "sha": "'"$fix"'", "step": "pushed", "target": "main"'
has '"branch": "main", "repo": "'"$R"'", "run": "fix main", "sha": "'"$fix"'", "step": "pushed", "target": "qa"'
has '"step": "tagged", "target": "v1.1.1"'
g switch -q developer
g branch -q -D fix/rate
run down "$R" --flow "$F" --log "$L"
rc_is 1
has "fix main: fix/rate ${fix:0:7}, from the log, its way down pending"
has "pending: developer cannot take qa"
g switch -q --detach origin/developer
g merge -q origin/qa >/dev/null 2>&1
printf 'rate=9.5\n' >"$R/rates.txt"
g add -A
g commit -qm "Merge branch 'qa' into developer"
resolved="$(g rev-parse HEAD)"
prove "$resolved" origin/developer
run down "$R" --flow "$F" --into developer --ref "$resolved" --plan "$PASS" --log "$L"
rc_is 0
has "fix main: fix/rate ${fix:0:7}, from the log"
OUT="$(tail -n 2 "$L")"
has '"branch": "qa", "repo": "'"$R"'", "run": "fix main", "sha": "'"$resolved"'", "step": "tested", "target": "developer"'
has '"branch": "qa", "repo": "'"$R"'", "run": "fix main", "sha": "'"$resolved"'", "step": "pushed", "target": "developer"'
run log "$L" deleted --repo "$R" --run "fix main" --branch fix/rate --target fix/rate --sha "$fix"
rc_is 0
OUT="$(tail -n 1 "$L")"
has '"step": "deleted"'
# A fix pushed to main by hand, its push not in the log: refused without its tested step; with it, the same fix tags
# it and pushes nothing else, the pushed step logged.
H="$D/hand.log"
g switch -q -c fix/cents origin/main
version 1.1.2
change cents.txt cents=2 "fix: keep the cents"
cents="$(g rev-parse HEAD)"
g push -q origin "$cents:refs/heads/main"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/cents --tag v1.1.2 --log "$H"
rc_is 1
hasnt "resume fix main"
run log "$H" tested --repo "$R" --run "fix main" --branch fix/cents --target main --sha "$cents"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/cents --tag v1.1.2 --log "$H"
rc_is 0
has "resume fix main: main ${cents:0:7} pushed, its tag missing, tags v1.1.2"
has "published: 0 branches and 1 tag"
same "$(remote_sha 'v1.1.2^{commit}')" "$cents" "the tag on the commit pushed by hand"
OUT="$(cat "$H")"
has '"sha": "'"$cents"'", "step": "pushed", "target": "main"'
has '"step": "tagged", "target": "v1.1.2"'
g switch -q --detach origin/developer
g branch -q -D fix/cents

# An order line of the order file $1: kind $2, target $3, given $4 hours ago (0 when not given), naming the work $5
# (none when not given).
order() {
  python3 -I -c 'import datetime, json, sys
at = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=float(sys.argv[3]))
line = {"kind": sys.argv[1], "target": sys.argv[2], "at": at.strftime("%Y-%m-%dT%H:%M:%SZ")}
line.update({"work": sys.argv[4]} if sys.argv[4] else {})
print(json.dumps(line))' \
    "$2" "$3" "${4:-0}" "${5:-}" >>"$1"
}
HINT="the owner gives it with /promote"

CASE='order-usage'
fresh order-usage
run status "$R" --flow "$F" --order "$D/orders"
rc_is 2
has "status does not take --order"
run prove "$R" --flow "$F" --plan "$PASS" --commit HEAD --base HEAD --order "$D/orders"
rc_is 2
has "prove does not take --order"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order-hint "$HINT"
rc_is 2
has "--order-max-age and --order-hint go with --order"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order relative/orders
rc_is 2
has "--order is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order "$D/orders" --order-max-age 0
rc_is 2
has "--order-max-age: not a positive number of hours: '0'"
run order-check "$D/orders" --kind deploy --target qa
rc_is 2
has "order-check: --kind is one of promote, bugfix"
run order-check "$D/orders" --kind promote
rc_is 2
has "order-check needs --target"

# order-check answers 0 or 1 and writes nothing: the right order, another target, an old one, a spent one.
CASE='order-check-answers-and-writes-nothing'
fresh order-check
OF="$D/orders"
run order-check "$OF" --kind promote --target qa --order-hint "$HINT"
rc_is 1
has "refused: no order promote qa in $OF ($HINT)"
has "the file does not exist"
if [ -e "$D/orders" ]; then bad "order-check made the file"; else ok; fi
order "$OF" promote qa
order "$OF" bugfix main 13
before="$(cat "$OF")"
run order-check "$OF" --kind promote --target qa
rc_is 0
has "order: promote qa on line 1 of $OF"
run order-check "$OF" --kind promote --target main --order-hint "$HINT"
rc_is 1
has "refused: no order promote main in $OF ($HINT)"
has "none was given"
run order-check "$OF" --kind bugfix --target main
rc_is 1
has "the order on line 2 is older than 12 hours"
run order-check "$OF" --kind bugfix --target main --order-max-age 24
rc_is 0
has "order: bugfix main on line 2 of $OF"
printf '{"spent": 1, "by": "publication promote qa: qa 1234567"}\n' >>"$OF"
before="$(cat "$OF")"
run order-check "$OF" --kind promote --target qa
rc_is 1
has "the order on line 1 is spent"
same "$(cat "$OF")" "$before" "order-check wrote the file"

# promote --order: refused with no order line, nothing pushed; with an order, published and spent; again, refused.
CASE='order-promote-spends-its-order-once'
fresh order-promote
OF="$D/orders"
: >"$OF"
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order "$OF" --order-hint "$HINT"
rc_is 1
has "refused: no order promote qa in $OF ($HINT)"
same "$(refs)" "$before" "refs changed"
same "$(cat "$OF")" "" "order file written"
order "$OF" promote qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order "$OF" --dry-run
rc_is 0
same "$(refs)" "$before" "refs changed by a dry run"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "a dry run spent the order"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order "$OF"
rc_is 0
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(remote_sha qa)" "$(g rev-parse HEAD)" "qa not published"
OUT="$(tail -n 1 "$OF")"
has "{\"by\": \"publication promote qa: qa $(g rev-parse --short=7 HEAD) v1.1.0-rc.1\", \"spent\": 1}"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order "$OF" --order-hint "$HINT"
rc_is 1
has "refused: no order promote qa in $OF ($HINT)"
has "the order on line 1 is spent"
same "$(refs)" "$before" "refs changed"
same "$(wc -l <"$OF" | tr -d ' ')" "2" "a refusal wrote the order file"

# A publication whose closing check fails, or whose proof is missing, leaves its order unspent.
CASE='order-unspent-when-the-closing-check-fails'
fresh order-closing
OF="$D/orders"
order "$OF" promote qa
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order "$OF"
rc_is 1
has "has no recorded pass of the plan"
prove developer origin/qa
printf '#!/bin/sh\ngit update-ref -d refs/tags/v1.1.0-rc.1\n' >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order "$OF"
rc_is 1
has "closing check: failed (1 pending)"
hasnt "order spent"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "the order was spent"

# fix --order needs an order bugfix of its branch, down one of the branch it brings down; each is spent.
CASE='order-fix-and-down-take-a-bugfix-order'
fresh order-fix
OF="$D/orders"
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
order "$OF" promote main
order "$OF" bugfix qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --order "$OF" --order-hint "$HINT"
rc_is 1
has "refused: no order bugfix main in $OF ($HINT)"
order "$OF" bugfix main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --order "$OF"
rc_is 0
has "order spent: line 3 of $OF"
g switch -q --detach origin/main
change hotfix.txt z "fix: pushed to main by hand"
g push -q origin HEAD:main
run down "$R" --flow "$F" --order "$OF"
rc_is 1
has "refused: no order bugfix main in $OF"
order "$OF" bugfix main
run down "$R" --flow "$F" --order "$OF"
rc_is 0
has "published: 2 branches and 0 tags"
has "order spent: line 5 of $OF"
OUT="$(tail -n 1 "$OF")"
has '"by": "publication down: qa '

# --order-target and --order-work: an order for "merge" naming its work publishes the fix with both options; another
# work is refused, nothing published, the order unspent.
CASE='order-target-and-work-accept-the-order-of-the-work'
fresh order-work
OF="$D/orders"
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
order "$OF" bugfix merge 0 2026-12-05-total-cents
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --order "$OF" --order-target merge \
  --order-work 2026-12-05-other
rc_is 1
has "refused: the order on line 1 names the work 2026-12-05-total-cents, not 2026-12-05-other"
same "$(refs)" "$before" "refs changed"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "the order was spent"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --order "$OF" --order-target merge \
  --order-work 2026-12-05-total-cents
rc_is 0
has "order spent: line 1 of $OF"
same "$(remote_sha main)" "$(g rev-parse fix/rate)" "main"

# The newest order of the kind is the one judged: a newer order for qa replaces the order for merge.
CASE='order-target-newer-order-of-another-target-refuses'
fresh order-newer
OF="$D/orders"
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
order "$OF" bugfix merge 0 2026-12-05-total-cents
order "$OF" bugfix qa
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --order "$OF" --order-target merge
rc_is 1
has "refused: the order on line 2 is for qa, not merge"
same "$(refs)" "$before" "refs changed"
same "$(wc -l <"$OF" | tr -d ' ')" "2" "the order file was written"

# order-check with several --order-target words accepts an order of any of them, and refuses another target.
CASE='order-check-takes-any-order-target'
fresh order-targets
OF="$D/orders"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --order-target qa
rc_is 2
has "--order-target and --order-work go with --order"
run order-check "$OF" --kind bugfix --order-target qa --order-target 'two words'
rc_is 2
has "--order-target: one word, no blank"
for target in qa main merge; do
  order "$OF" bugfix "$target"
  run order-check "$OF" --kind bugfix --order-target qa --order-target main --order-target merge
  rc_is 0
  has "order: bugfix $target on line $(wc -l <"$OF" | tr -d ' ') of $OF"
done
order "$OF" bugfix developer
run order-check "$OF" --kind bugfix --order-target qa --order-target main --order-target merge
rc_is 1
has "refused: the order on line 4 is for developer, not qa or main or merge"

# Without --order-target and --order-work, as before: the work of a line is ignored, and the newest valid order of the
# kind and target counts, whatever newer order of another target follows it.
CASE='order-without-target-or-work-as-before'
fresh order-before
OF="$D/orders"
order "$OF" bugfix main 0 2026-12-05-total-cents
order "$OF" bugfix qa
run order-check "$OF" --kind bugfix --target main
rc_is 0
has "order: bugfix main on line 1 of $OF"
run order-check "$OF" --kind bugfix --target main --order-work 2026-12-05-other
rc_is 1
has "refused: the order on line 2 is for qa, not main"

# fix refuses a --ref that carries another branch's work: a developer commit merged into a fix of main is refused
# before the order is checked and before anything moves; the fix with its own commits only is published.
CASE='fix-refuses-a-ref-carrying-another-branch'
fresh fix-carries
OF="$D/orders"
L="$D/run.log"
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
g switch -q -c fix/mixed origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
g merge -q --no-edit origin/developer
prove fix/mixed origin/main
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/mixed --order "$OF" --log "$L"
rc_is 1
has "refused: --ref carries 1 commit of developer that main lacks; nothing published"
hasnt "no order"
same "$(refs)" "$before" "refs changed"
if [ -e "$L" ]; then bad "log written"; else ok; fi
order "$OF" bugfix main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/mixed --order "$OF" --dry-run
rc_is 1
has "refused: --ref carries 1 commit of developer that main lacks; nothing published"
same "$(refs)" "$before" "refs changed"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "the order was spent"
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --order "$OF"
rc_is 0
has "published: 3 branches and 1 tag"
has "order spent: line 1 of $OF"
same "$(remote_sha main)" "$(g rev-parse fix/rate)" "main"

# A commit of developer that main took by a squash merge is not lacked: the fix that carries it is published.
CASE='fix-carrying-a-commit-main-squashed-is-published'
fresh fix-squashed
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
dev="$(g rev-parse HEAD)"
g push -q origin developer
g switch -q --detach origin/main
g merge -q --squash "$dev" >/dev/null
g commit -qm "feat: developer moves on (#7)"
g push -q origin HEAD:main HEAD:qa
g switch -q -c fix/rate origin/main
g merge -q --no-edit "$dev"
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
hasnt "carries"
has "tag v1.1.1 "
same "$(remote_sha main)" "$(g rev-parse fix/rate)" "main"

# down --into refuses a resolved merge that carries commits of a branch below its target, besides the branch above.
CASE='down-into-refuses-a-ref-carrying-another-branch'
fresh down-carries
OF="$D/orders"
to_qa
change other.txt x "feat: developer moves on"
g push -q origin developer
g switch -q --detach origin/main
change hotfix.txt z "fix: pushed to main by hand"
g push -q origin HEAD:main
g switch -q --detach origin/qa
g merge -q --no-edit origin/main
g merge -q --no-edit origin/developer
mixed="$(g rev-parse HEAD)"
before="$(refs)"
run down "$R" --flow "$F" --into qa --ref "$mixed" --plan "$PASS" --order "$OF"
rc_is 1
has "refused: --ref carries 1 commit of developer that qa lacks; nothing published"
hasnt "no order"
same "$(refs)" "$before" "refs changed"
g switch -q --detach origin/qa
g merge -q --no-edit origin/main
resolved="$(g rev-parse HEAD)"
prove "$resolved" origin/qa
order "$OF" bugfix main
run down "$R" --flow "$F" --into qa --ref "$resolved" --plan "$PASS" --order "$OF"
rc_is 0
has "(merge of main, resolved)"
same "$(remote_sha qa)" "$resolved" "qa"

# --tag: the caller's tags, several series in one publication; the changelog is not read (a candidate heading).
CASE='tag-two-series-in-one-push'
fresh tag-two
L="$D/run.log"
printf '# Changelog\n\n## [1.1.0-rc.1]\n\n- Billing rates.\n' >"$R/CHANGELOG.md"
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
g push -q origin developer
prove developer origin/qa
printf '#!/bin/sh\necho push >>"%s"\n' "$D/pushes" >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag vm1.0.0-rc.1 --dry-run
rc_is 0
has "promote qa: developer ${dev:0:7}, tags v1.1.0-rc.1 vm1.0.0-rc.1"
has "dry run: would publish 1 branch and 2 tags"
same "$(remote_sha qa)" "$(g rev-parse main)" "the dry run moved qa"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag vm1.0.0-rc.1 --log "$L"
rc_is 0
has "tag v1.1.0-rc.1 ${dev:0:7}"
has "tag vm1.0.0-rc.1 ${dev:0:7}"
has "published: 1 branch and 2 tags to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha qa)" "$dev" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$dev" "product tag"
same "$(remote_sha 'vm1.0.0-rc.1^{commit}')" "$dev" "maintenance tag"
same "$(git -C "$O" cat-file -t vm1.0.0-rc.1)" "tag" "annotated"
same "$(wc -l <"$D/pushes" | tr -d ' ')" "1" "pushes"
same "$(grep -c '"step": "tagged"' "$L")" "2" "tagged steps"
OUT="$(git -C "$O" tag -l 'v1.1.0-rc.2')"
same "$OUT" "" "the template's tag was made"

# A tag of that name elsewhere, here or on the remote, or lightweight: refused before anything moves.
CASE='tag-refused-on-another-commit'
fresh tag-other
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
g tag -a v9.0.0 -m v9.0.0 main
g push -q origin v9.0.0
g tag -d v9.0.0 >/dev/null
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v2.0.0 --tag v9.0.0
rc_is 1
has "refused: the tag v9.0.0 is on $(g rev-parse --short=7 main) on origin, not on $(g rev-parse --short=7 HEAD)"
same "$(refs)" "$before" "refs changed"
g tag light main
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag light
rc_is 1
has "refused: the tag light is a lightweight tag here"
same "$(refs)" "$before" "refs changed"
g tag -d light >/dev/null
g tag light2 HEAD
g push -q origin light2
g tag -d light2 >/dev/null
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag light2
rc_is 1
has "refused: the tag light2 is a lightweight tag on origin"
g tag -a odd -m odd HEAD
odd="$(g rev-parse odd)"
g tag -d odd >/dev/null
g update-ref refs/tags/wrong "$odd"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag wrong
rc_is 1
has "refused: the tag wrong here is a tag object that differs"
same "$(refs)" "$before" "refs changed"
g update-ref -d refs/tags/wrong
# A local tag object already right is reused: the remote gets that very object.
g tag -a v2.0.0 -m v2.0.0 HEAD
local="$(g rev-parse v2.0.0)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v2.0.0
rc_is 0
has "published: 1 branch and 1 tag"
same "$(remote_sha v2.0.0)" "$local" "the local tag object was not reused"

# The remote refusing one ref: nothing published, exit 1.
CASE='tag-remote-rejects-a-ref'
fresh tag-reject
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
printf '#!/bin/sh\nwhile read -r old new ref; do case "$ref" in refs/tags/vm*) exit 1;; esac; done\n' >"$O/hooks/pre-receive"
chmod +x "$O/hooks/pre-receive"
qa_before="$(remote_sha qa)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag vm1.0.0-rc.1
rc_is 1
has "rejected the push: nothing published"
same "$(remote_sha qa)" "$qa_before" "qa moved"
same "$(remote_sha v1.1.0-rc.1 || echo none)" "none" "a tag was published"

# Run again after a stop between the push and the tag: a tag the remote holds is not pushed again.
CASE='tag-resume-leaves-out-what-the-remote-holds'
fresh tag-resume
L="$D/run.log"
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
g push -q origin developer
prove developer origin/qa
g tag -a v1.1.0-rc.1 -m v1.1.0-rc.1 "$dev"
g push -q origin developer:qa v1.1.0-rc.1
run log "$L" tested --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
run log "$L" pushed --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
printf '#!/bin/sh\necho "$@" >>"%s"\ncat >>"%s"\n' "$D/pushes" "$D/pushes" >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag vm1.0.0-rc.1 --log "$L"
rc_is 0
has "resume promote qa: qa ${dev:0:7} pushed, its tag missing, tags v1.1.0-rc.1 vm1.0.0-rc.1"
has "tag v1.1.0-rc.1 ${dev:0:7} (already on origin)"
has "tag vm1.0.0-rc.1 ${dev:0:7}"
has "published: 0 branches and 1 tag"
has "closing check: passed"
OUT="$(cat "$D/pushes")"
has "refs/tags/vm1.0.0-rc.1"
hasnt "refs/tags/v1.1.0-rc.1"
same "$(grep -c '"step": "tagged"' "$L")" "2" "tagged steps"
# Stopped again before the tagged steps: both on the remote, nothing pushed, the steps logged.
run log "$L" pushed --repo "$R" --run "promote qa" --branch developer --target qa --sha "$dev"
rm -f "$D/pushes"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag vm1.0.0-rc.1 --log "$L"
rc_is 0
has "tag vm1.0.0-rc.1 ${dev:0:7} (already on origin)"
has "published: 0 branches and 0 tags"
same "$([ -e "$D/pushes" ] && echo pushed || echo none)" "none" "pushed again"
same "$(grep -c '"step": "tagged"' "$L")" "4" "tagged steps"

# fix and down take --tag too; without it the template's tag stays.
CASE='tag-fix-and-down'
fresh tag-fix
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
printf '# Changelog\n\n## [1.1.1-rc.1]\n\n- Rate rounding.\n' >"$R/CHANGELOG.md"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.1.1 --tag vm1.0.1
rc_is 0
has "fix main: ${fix:0:7}, tags v1.1.1 vm1.0.1"
has "published: 3 branches and 2 tags"
has "closing check: passed"
same "$(remote_sha 'vm1.0.1^{commit}')" "$fix" "maintenance tag"
g switch -q --detach origin/main
change hotfix.txt z "fix: pushed to main by hand"
hot="$(g rev-parse HEAD)"
g push -q origin HEAD:main
run down "$R" --flow "$F" --tag vm1.0.2
rc_is 0
has "tag vm1.0.2 ${hot:0:7}"
has "published: 2 branches and 1 tag"
same "$(remote_sha 'vm1.0.2^{commit}')" "$hot" "down's tag"

# fix --hold-down: --on and its tag only, the way down left pending with the down that clears it; the order stays
# unspent until that down brings it down and spends it; the closing check passes. Other commands refuse the option.
CASE='fix-hold-down'
fresh hold-down
OF="$D/orders"
L="$D/run.log"
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
qa_before="$(remote_sha qa)"
dev_before="$(remote_sha developer)"
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
order "$OF" bugfix main
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --hold-down --dry-run
rc_is 0
has "pending: main holds 1 commit qa lacks"
has "dry run: would publish 1 branch and 1 tag"
same "$(refs)" "$before" "a dry run wrote nothing"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --hold-down --order "$OF" --log "$L"
rc_is 0
has "branch main"
has "(fix)"
hasnt "branch qa"
hasnt "branch developer"
has "tag v1.1.1 ${fix:0:7}"
has "pending: main holds 1 commit qa lacks"
has "next: the way down is held (--hold-down); bring it down with:"
has " down $R --flow $F --log $L --order $OF"
has "published: 1 branch and 1 tag"
has "closing check: passed"
hasnt "order spent"
same "$(remote_sha main)" "$fix" "main took the fix"
same "$(remote_sha qa)" "$qa_before" "qa held"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "the fix's tag"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "the order is not spent"
run status "$R" --flow "$F"
has "pending: main holds 1 commit qa lacks"
has "way down: pending"
run down "$R" --flow "$F" --log "$L" --order "$OF"
rc_is 0
has "fix main: fix/rate ${fix:0:7}, from the log, its way down pending"
has "published: 2 branches and 0 tags"
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(remote_sha qa)" "$fix" "qa took the fix by a fast-forward"
run status "$R" --flow "$F"
has "way down: none"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --hold-down
rc_is 2
has "promote does not take --hold-down"
run down "$R" --flow "$F" --hold-down
rc_is 2
has "down does not take --hold-down"

CASE='merge-config-usage'
fresh merge-config-usage
MC="$D/merge.gitconfig"
printf '[merge "changelog"]\n\tname = union\n\tdriver = git merge-file --union %%A %%O %%B\n' >"$MC"
run prove "$R" --flow "$F" --plan "$PASS" --commit HEAD --base HEAD --merge-config "$MC"
rc_is 2
has "prove does not take --merge-config"
run status "$R" --flow "$F" --merge-config merge.gitconfig
rc_is 2
has "--merge-config is not an absolute path"
run status "$R" --flow "$F" --merge-config "$D/none.gitconfig"
rc_is 2
has "--merge-config is not a file"
printf '[merge "changelog"]\n\tdriver = true\n[core]\n\thooksPath = /tmp\n' >"$D/bad.gitconfig"
run status "$R" --flow "$F" --merge-config "$D/bad.gitconfig"
rc_is 2
has "only merge.<name>.name and merge.<name>.driver lines"
printf '[merge "changelog"]\n\tname = union\n' >"$D/bad.gitconfig"
run status "$R" --flow "$F" --merge-config "$D/bad.gitconfig"
rc_is 2
has "no merge.<name>.driver in it"
run status "$R" --flow "$F" --merge-config "$MC"
rc_is 0

# A changelog changed on main by a fix and on developer meanwhile: with no driver the way down conflicts; with the
# repository's union driver (--merge-config) it goes down with every entry kept.
CASE='merge-config-fix-changelog-goes-down'
fresh merge-config-fix
MC="$D/merge.gitconfig"
FAILC="$D/merge-fail.gitconfig"
printf '[merge "changelog"]\n\tname = union\n\tdriver = git merge-file --union %%A %%O %%B\n' >"$MC"
printf '[merge "changelog"]\n\tname = fails\n\tdriver = false\n' >"$FAILC"
change .gitattributes "CHANGELOG.md merge=changelog" "chore: the changelog's merge driver"
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
printf '# Changelog\n\n## Unreleased\n\n- Dev entry.\n\n## 1.1.0\n\n- Billing rates.\n' >"$R/CHANGELOG.md"
change other.txt x "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q -c fix/rate origin/main
printf '# Changelog\n\n## 1.1.1\n\n- Rate rounding.\n\n## 1.1.0\n\n- Billing rates.\n' >"$R/CHANGELOG.md"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run
rc_is 0
has "pending: developer cannot take qa (${fix:0:7}) without a person: conflict in CHANGELOG.md"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run --merge-config "$FAILC"
rc_is 0
has "pending: developer cannot take qa (${fix:0:7}) without a person: conflict in CHANGELOG.md"
has "down $R --flow $F --plan $PASS --merge-config $FAILC --into developer --ref <merge>"
has "prove $R --flow $F --plan $PASS --commit <merge>"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run --merge-config "$MC"
rc_is 0
hasnt "conflict in"
has "branch developer ${dev_before:0:7}..merge (merge of qa)"
same "$(refs)" "$before" "a dry run wrote nothing"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --merge-config "$MC"
rc_is 0
has "published: 3 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$fix" "qa"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi
OUT="$(git -C "$O" show developer:CHANGELOG.md)"
has "- Dev entry."
has "- Rate rounding."
has "- Billing rates."
hasnt "<<<<<<<"
run status "$R" --flow "$F" --merge-config "$MC"
has "way down: none"

# A squash merge whose tree is the merge by the driver: took() judges it with the drivers of --merge-config only.
CASE='merge-config-judges-a-squash-merge'
fresh merge-config-squash
MC="$D/merge.gitconfig"
printf '[merge "changelog"]\n\tname = union\n\tdriver = git merge-file --union %%A %%O %%B\n' >"$MC"
change .gitattributes "CHANGELOG.md merge=changelog" "chore: the changelog's merge driver"
g push -q origin developer:developer developer:qa developer:main
g switch -q -c on-qa origin/qa
printf '# Changelog\n\n## 1.1.0\n\n- Candidate entry.\n\n## 1.0.0\n\n- First version.\n' >"$R/CHANGELOG.md"
change notes.txt q "feat: a candidate"
g push -q origin HEAD:qa HEAD:developer
g switch -q -c on-main origin/main
printf '# Changelog\n\n## 1.0.1\n\n- Fix entry.\n\n## 1.0.0\n\n- First version.\n' >"$R/CHANGELOG.md"
change rates.txt rate=2.5 "fix: round the rate"
g push -q origin HEAD:main
tree="$(git -C "$R" -c merge.changelog.driver='git merge-file --union %A %O %B' --attr-source=on-qa merge-tree --write-tree on-qa on-main)"
squash="$(g commit-tree "$tree" -p on-qa -m "fix: round the rate (squash)")"
g push -q origin "$squash:refs/heads/qa"
g fetch -q origin
run status "$R" --flow "$F"
has "pending: main holds 1 commit qa lacks"
run status "$R" --flow "$F" --merge-config "$MC"
hasnt "pending: main holds"

# A merge that fails with --merge-config is named by its git command, not by the -c options that come first.
CASE='merge-config-names-the-failing-command'
fresh merge-config-error
MC="$D/merge.gitconfig"
printf '[merge "changelog"]\n\tname = union\n\tdriver = git merge-file --union %%A %%O %%B\n' >"$MC"
g switch -q --orphan unrelated
change a.txt a "feat: an unrelated root"
change b.txt b "feat: on the unrelated root"
g push -q origin +HEAD:qa
g fetch -q origin
g switch -q developer
run status "$R" --flow "$F" --merge-config "$MC"
rc_is 2
has "publication: git merge-tree: fatal: refusing to merge unrelated histories"
hasnt "git -c:"

# billing-api with no .gitattributes: a fix on main changes the changelog, developer changed it meanwhile; $MC holds
# the driver "changelog" (union), $MA the line that names it for CHANGELOG.md, $fix the fix, $dev_before developer.
attributes_fix() {
  fresh "$1"
  MC="$D/merge.gitconfig"
  MA="$D/merge.attributes"
  printf '[merge "changelog"]\n\tname = union\n\tdriver = git merge-file --union %%A %%O %%B\n' >"$MC"
  printf 'CHANGELOG.md merge=changelog\n' >"$MA"
  to_qa
  prove origin/qa origin/main
  run promote "$R" --flow "$F" --plan "$PASS" --to main
  printf '# Changelog\n\n## Unreleased\n\n- Dev entry.\n\n## 1.1.0\n\n- Billing rates.\n' >"$R/CHANGELOG.md"
  change other.txt x "feat: developer moves on"
  g push -q origin developer
  dev_before="$(remote_sha developer)"
  g switch -q -c fix/rate origin/main
  printf '# Changelog\n\n## 1.1.1\n\n- Rate rounding.\n\n## 1.1.0\n\n- Billing rates.\n' >"$R/CHANGELOG.md"
  change rates.txt rate=2.5 "fix: round the rate"
  fix="$(g rev-parse HEAD)"
  prove fix/rate origin/main
}

# --merge-attributes names the driver for CHANGELOG.md: the way-down step merges it by the driver, written nowhere.
CASE='merge-attributes-fix-changelog-goes-down'
attributes_fix merge-attributes-fix
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --merge-config "$MC" --merge-attributes "$MA"
rc_is 0
hasnt "conflict in"
has "published: 3 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha main)" "$fix" "main"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi
OUT="$(git -C "$O" show developer:CHANGELOG.md)"
has "- Dev entry."
has "- Rate rounding."
hasnt "<<<<<<<"
# Written nowhere: no .gitattributes on developer, no driver in the config, no info/attributes (the folder names of the
# run hold the case's name, so the config's remote URL is not searched for the word).
OUT="$(git -C "$O" ls-tree -r --name-only developer; g config --get-regexp '^merge\.')"
hasnt ".gitattributes"
hasnt "merge.changelog"
if [ -e "$(g rev-parse --path-format=absolute --git-path info/attributes)" ]; then bad "info/attributes written"; else ok; fi
run status "$R" --flow "$F" --merge-config "$MC" --merge-attributes "$MA"
has "way down: none"

# The same with --merge-config alone: no attribute names the driver, the way down conflicts as before.
CASE='merge-attributes-left-out-conflicts-as-before'
attributes_fix merge-attributes-left-out
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run --merge-config "$MC"
rc_is 0
has "pending: developer cannot take qa (${fix:0:7}) without a person: conflict in CHANGELOG.md"
hasnt "--merge-attributes"
same "$(refs)" "$before" "a dry run wrote nothing"

# A name no driver of --merge-config sets, a line of another shape, or no --merge-config: exit 2, nothing published.
CASE='merge-attributes-usage'
attributes_fix merge-attributes-usage
before="$(refs)"
printf 'CHANGELOG.md merge=changelog\nREADME.md merge=ours\n' >"$D/other.attributes"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --merge-config "$MC" --merge-attributes "$D/other.attributes"
rc_is 2
has "line 2: no driver ours in --merge-config"
printf 'CHANGELOG.md merge=changelog text\n' >"$D/other.attributes"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --merge-config "$MC" --merge-attributes "$D/other.attributes"
rc_is 2
has 'line 1 is not "<pattern> merge=<name>"'
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --merge-attributes "$MA"
rc_is 2
has "--merge-attributes goes with --merge-config"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --merge-config "$MC" --merge-attributes merge.attributes
rc_is 2
has "--merge-attributes is not an absolute path"
same "$(refs)" "$before" "nothing published"

# A dry run judges with the same attributes: no conflict, the merge it would make, nothing written.
CASE='merge-attributes-dry-run-judges-the-same'
attributes_fix merge-attributes-dry-run
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run --merge-config "$MC" --merge-attributes "$MA"
rc_is 0
hasnt "conflict in"
has "branch developer ${dev_before:0:7}..merge (merge of qa)"
same "$(refs)" "$before" "a dry run wrote nothing"

CASE='tag-usage'
fresh tag-usage
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1 --tag v1
rc_is 2
has "--tag v1: given twice"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag 'bad..name'
rc_is 2
has "--tag: not a tag name"
run status "$R" --flow "$F" --tag v1
rc_is 2
has "status does not take --tag"

# --tag-message: the annotated tag of fix --on main carries the caller's message, its dry run says it first.
CASE='tag-message-fix-on-main'
fresh tag-message-fix
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 \
  --tag-message "v1.4.7=v1.4.7: a patch of v1.4.6" --dry-run
rc_is 0
has "tag v1.4.7 ${fix:0:7}"
has "would tag v1.4.7 ${fix:0:12}: v1.4.7: a patch of v1.4.6"
same "$(refs)" "$before" "a dry run wrote"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 \
  --tag-message "v1.4.7=v1.4.7: a patch of v1.4.6"
rc_is 0
hasnt "would tag"
has "closing check: passed"
same "$(git -C "$O" cat-file -t v1.4.7)" "tag" "annotated"
same "$(remote_sha 'v1.4.7^{commit}')" "$fix" "the tag's commit"
same "$(git -C "$O" for-each-ref --format='%(contents:subject)' refs/tags/v1.4.7)" "v1.4.7: a patch of v1.4.6" \
  "the tag's subject"

# --tag-message on down --into qa: the tag on the merge qa takes carries the caller's message.
CASE='tag-message-down-into-qa'
fresh tag-message-down
to_qa
g switch -q --detach origin/main
change hotfix.txt z "fix: pushed to main by hand"
g push -q origin HEAD:main
g switch -q --detach origin/qa
g merge -q --no-edit origin/main
resolved="$(g rev-parse HEAD)"
prove "$resolved" origin/qa
run down "$R" --flow "$F" --into qa --ref "$resolved" --plan "$PASS" --tag v1.4.8-rc.1 \
  --tag-message "v1.4.8-rc.1=v1.4.8-rc.1: includes the fix v1.4.7"
rc_is 0
has "(merge of main, resolved)"
has "tag v1.4.8-rc.1 ${resolved:0:7}"
same "$(remote_sha qa)" "$resolved" "qa"
same "$(git -C "$O" cat-file -t v1.4.8-rc.1)" "tag" "annotated"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$resolved" "the tag's commit"
same "$(git -C "$O" for-each-ref --format='%(contents:subject)' refs/tags/v1.4.8-rc.1)" \
  "v1.4.8-rc.1: includes the fix v1.4.7" "the tag's subject"

# A tag with no --tag-message keeps its name as its message; a --tag-message for a name not in --tag, given twice,
# empty or on a command that makes no tag is a usage error, nothing published.
CASE='tag-message-default-and-usage'
fresh tag-message-usage
change rates.txt rate=2
dev="$(g rev-parse HEAD)"
g push -q origin developer
prove developer origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag-message "v9.9.9=a message"
rc_is 2
has "--tag-message v9.9.9: not one of the --tag names of this run"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag-message "v1.1.0-rc.1=a message"
rc_is 2
has "--tag-message v1.1.0-rc.1: not one of the --tag names of this run"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag-message "v1.1.0-rc.1=one" \
  --tag-message "v1.1.0-rc.1=two"
rc_is 2
has "--tag-message v1.1.0-rc.1: given twice"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag-message "v1.1.0-rc.1="
rc_is 2
has "--tag-message v1.1.0-rc.1: the message is one line of text"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --tag-message "v1.1.0-rc.1"
rc_is 2
has "--tag-message: not <name>=<text>"
run check "$R" --flow "$F" --branch "qa=$dev" --tag-message "v1.1.0-rc.1=a message"
rc_is 2
has "check does not take --tag-message"
same "$(refs)" "$before" "a usage error moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1 --dry-run
rc_is 0
has "would tag v1.1.0-rc.1 ${dev:0:12}: v1.1.0-rc.1"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.1.0-rc.1
rc_is 0
has "closing check: passed"
same "$(git -C "$O" cat-file -t v1.1.0-rc.1)" "tag" "annotated"
same "$(git -C "$O" for-each-ref --format='%(contents:subject)' refs/tags/v1.1.0-rc.1)" "v1.1.0-rc.1" \
  "the tag's subject"

# developer gets a feature pushed, then a version commit of 1.1.0 on its remote tip, not pushed: $vc, subject
# "chore(release): <the words given>".
version_commit() {
  change rates.txt rate=2
  g push -q origin developer
  version 1.1.0 "Billing rates"
  g add -A
  g commit -qm "chore(release): $1"
  vc="$(g rev-parse HEAD)"
}

CASE='ref-promote-moves-the-branch-below-and-the-target'
fresh ref-promote
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --dry-run
rc_is 0
has "branch developer"
has "(version commit on developer)"
has "dry run: would publish 2 branches and 1 tag"
same "$(remote_sha developer)" "$(g rev-parse HEAD~1)" "a dry run moved developer"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 0
has "promote qa: ${vc:0:7} on developer"
has "tag v1.1.0-rc.1 ${vc:0:7}"
has "published: 2 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"
same "$(remote_sha qa)" "$vc" "qa"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$vc" "the tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "nothing to promote: developer and qa are at ${vc:0:7}"

CASE='ref-promote-resumes-by-the-remote-state'
fresh ref-resume
version_commit "vm1.0.0-rc.1 v1.1.0-rc.1"
prove "$vc" origin/qa
g push -q origin "$vc:refs/heads/developer" "$vc:refs/heads/qa"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --tag v1.1.0-rc.1 --tag vm1.0.0-rc.1
rc_is 0
has "branch developer ${vc:0:7} (already on origin)"
has "branch qa ${vc:0:7} (already on origin)"
has "published: 0 branches and 2 tags"
has "closing check: passed"
same "$(remote_sha 'vm1.0.0-rc.1^{commit}')" "$vc" "the maintenance tag"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$vc" "the product tag"
fresh ref-resume-template
version_commit v1.1.0-rc.1
g push -q origin "$vc:refs/heads/developer" "$vc:refs/heads/qa"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "against any base (no proof recorded)"
prove "$vc" "$vc^"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 0
has "published: 0 branches and 1 tag"
same "$(remote_sha 'v1.1.0-rc.1^{commit}')" "$vc" "the tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "nothing to promote"
hasnt "v1.1.0-rc.2"

CASE='ref-promote-refused-off-the-tip'
fresh ref-off
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
g switch -q --detach origin/developer
change other.txt x "feat: pushed from elsewhere"
g push -q origin HEAD:developer
g switch -q developer
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "is not built on origin/developer"
has "never forces a push"
has "cherry-pick ${vc}"
hasnt "push --force"
same "$(refs)" "$before" "refs changed"
fresh ref-grandparent
change rates.txt rate=2
version 1.1.0
change notes.txt n "chore(release): v1.1.0-rc.1"
vc="$(g rev-parse HEAD)"
prove "$vc" origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "is not one commit on origin/developer"
same "$(refs)" "$before" "refs changed"
fresh ref-subject
version_commit v9.9.9
prove "$vc" origin/qa
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc"
rc_is 1
has "is not the version commit of this publication"
has "not 'chore(release): v1.1.0-rc.1'"
same "$(refs)" "$before" "refs changed"

# qa at the candidate v1.1.0-rc.1 ($rc), then one commit more on qa and developer ($qa_tip); developer one more of its
# own with $1 ($dev_tip); $rc proven against main.
past_candidate() {
  fresh "$1"
  to_qa
  rc="$(remote_sha qa)"
  change after.txt x "feat: after the candidate"
  g push -q origin developer developer:qa
  qa_tip="$(remote_sha qa)"
  if [ -n "${2:-}" ]; then
    change more.txt y "feat: developer only"
    g push -q origin developer
  fi
  dev_tip="$(remote_sha developer)"
  prove "$rc" origin/main
}

CASE='ref-past-candidate-main-takes-it'
past_candidate ref-past
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$rc"
rc_is 0
has "promote main: ${rc:0:7} in the history of qa ${qa_tip:0:7}, version 1.1.0"
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "tag v1.1.0 ${rc:0:7}"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "closing check: passed"
hasnt "branch qa"
same "$(remote_sha main)" "$rc" "main"
same "$(remote_sha 'v1.1.0^{commit}')" "$rc" "the tag"
same "$(remote_sha qa)" "$qa_tip" "qa"
same "$(remote_sha developer)" "$dev_tip" "developer"

CASE='ref-past-candidate-close-leaves-developer'
past_candidate ref-past-close developer
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$rc" --close
rc_is 0
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "close: qa holds main already"
has "close: developer holds main already"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha main)" "$rc" "main"
same "$(remote_sha qa)" "$qa_tip" "qa"
same "$(remote_sha developer)" "$dev_tip" "developer"

CASE='ref-past-candidate-side-branch-refused'
past_candidate ref-past-side
g switch -q -c side "$rc"
change side.txt s "feat: off the candidate"
side="$(g rev-parse HEAD)"
prove "$side" origin/main
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$side"
rc_is 1
has "is not built on origin/qa"
hasnt "kept:"
same "$(refs)" "$before" "refs changed"

CASE='ref-past-candidate-dry-run-moves-nothing'
past_candidate ref-past-dry
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$rc" --dry-run
rc_is 0
has "promote main: ${rc:0:7} in the history of qa ${qa_tip:0:7}, version 1.1.0"
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "dry run: would publish 1 branch and 1 tag to origin in one atomic push; nothing published"
same "$(refs)" "$before" "a dry run moved a ref"

# past_candidate, then the version commit of 1.1.0 made on the candidate $rc, off qa's history: $vc, proven.
past_version() {
  past_candidate "$1"
  g switch -q --detach "$rc"
  change version.txt 1.1.0 "chore(release): v1.1.0"
  vc="$(g rev-parse HEAD)"
  g switch -q developer
  prove "$vc" origin/main
}

CASE='ref-past-version-commit-close-merges-main-into-qa'
past_version ref-past-version-close
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "promote main: ${vc:0:7} on ${rc:0:7} in the history of qa ${qa_tip:0:7}, version 1.1.0"
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "tag v1.1.0 ${vc:0:7}"
has "branch qa ${qa_tip:0:7}.."
has "(merge of main)"
hasnt "way down left"
has "closing check: passed"
same "$(remote_sha main)" "$vc" "main"
same "$(remote_sha 'v1.1.0^{commit}')" "$vc" "the tag"
same "$(remote_sha 'qa^1')" "$qa_tip" "qa moved only by the close merge"
if git -C "$O" merge-base --is-ancestor "$vc" qa; then ok; else bad "qa lacks the version commit"; fi
if git -C "$O" merge-base --is-ancestor "$vc" developer; then ok; else bad "developer lacks the version commit"; fi

CASE='ref-past-version-commit-without-close-leaves-the-way-down'
past_version ref-past-version-open
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc"
rc_is 0
has "kept: qa holds 1 commit after ${rc:0:12}: they stay out"
has "way down left: main holds 1 commit qa lacks: "
has "closing check: passed"
same "$(remote_sha main)" "$vc" "main"
same "$(remote_sha 'v1.1.0^{commit}')" "$vc" "the tag"
same "$(remote_sha qa)" "$qa_tip" "qa"
same "$(remote_sha developer)" "$dev_tip" "developer"
run status "$R" --flow "$F"
has "pending: main holds 1 commit qa lacks"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "no promotion to qa while a way down is pending: main holds 1 commit qa lacks"
same "$(refs)" "$before" "refs changed"

CASE='ref-past-two-commits-off-qa-refused'
past_candidate ref-past-two
g switch -q --detach "$rc"
change side.txt s "feat: off the candidate"
change version.txt 1.1.0 "chore(release): v1.1.0"
two="$(g rev-parse HEAD)"
g switch -q developer
prove "$two" origin/main
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$two"
rc_is 1
has "is not built on origin/qa"
hasnt "kept:"
same "$(refs)" "$before" "refs changed"

CASE='ref-from-fetches-the-commit'
fresh ref-from
W="$D/billing-api-release"
git clone -q -b developer "$O" "$W"
printf '# Changelog\n\n## 1.1.0\n\n- Billing rates.\n' >"$W/CHANGELOG.md"
git -C "$W" add -A
git -C "$W" commit -qm "chore(release): v1.1.0-rc.1"
vc="$(git -C "$W" rev-parse HEAD)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --from "$W" --dry-run
rc_is 2
has "a dry run fetches nothing"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --from "$W"
rc_is 1
has "fetched ${vc:0:7} from $W"
has "no recorded pass"
same "$(g cat-file -t "$vc")" commit "the commit in the repository"
prove "$vc" origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref HEAD --from "$W"
rc_is 0
hasnt "fetched"
has "published: 2 branches and 1 tag"
same "$(remote_sha qa)" "$vc" "qa"
same "$(remote_sha developer)" "$vc" "developer"
git -C "$W" fetch -q origin
git -C "$W" switch -q -c fix/rate origin/main
printf '# Changelog\n\n## 1.0.1\n\n- Rate rounding.\n' >"$W/CHANGELOG.md"
git -C "$W" commit -qam "fix: round the rate"
fx="$(git -C "$W" rev-parse HEAD)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --from "$W"
rc_is 1
has "fetched ${fx:0:7} from $W"
prove "$fx" origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$fx" --from "$W"
rc_is 0
same "$(remote_sha main)" "$fx" "main"

CASE='ref-from-usage'
fresh ref-usage
run promote "$R" --flow "$F" --plan "$PASS" --to qa --from "$D"
rc_is 2
has "--from goes with --ref"
run status "$R" --flow "$F" --from "$D"
rc_is 2
has "status does not take --from"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref HEAD --from relative
rc_is 2
has "--from is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref no-such --from "$R"
rc_is 2
has "--ref no-such: no such commit in --from"

# A remote that refuses the branches given, as a protected branch does: an update hook declines each with its own
# reason, so the atomic push gives the other refs the atomic failure. The pull-request program $PR records its
# arguments in $CALLS.
protect() {
  local b
  printf '#!/bin/sh\n' >"$O/hooks/update"
  for b in "$@"; do
    printf 'case "$1" in refs/heads/%s) echo "acme: %s is protected"; exit 1;; esac\n' "$b" "$b" >>"$O/hooks/update"
  done
  chmod +x "$O/hooks/update"
  PR="$D/open-pr.sh"
  CALLS="$D/pr-calls"
  printf '#!/bin/sh\nprintf "%%s|" "$@" >>"%s"\necho >>"%s"\necho "https://example.com/pr/1"\n' "$CALLS" "$CALLS" >"$PR"
  chmod +x "$PR"
}
# The person merges a pull request on the remote: a squash (one commit with the side branch's tree on the branch).
squash() {
  local c
  c="$(git -C "$O" commit-tree "$1^{tree}" -p "$2" -m "squash $1")"
  git -C "$O" update-ref "refs/heads/$2" "$c"
}
side_of() { git -C "$O" for-each-ref --format='%(refname:short)' "refs/heads/$1-$2/*"; }
calls() { if [ -f "$CALLS" ]; then wc -l <"$CALLS" | tr -d ' '; else echo 0; fi; }

CASE='pr-usage'
fresh pr-usage
protect main
run promote "$R" --flow "$F" --plan "$PASS" --to qa --who "the owner"
rc_is 2
has "--who goes with --pull-request"
run status "$R" --flow "$F" --pull-request "$PR"
rc_is 2
has "status does not take --pull-request"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --pull-request relative/open-pr.sh
rc_is 2
has "--pull-request is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --pull-request "$D/none.sh"
rc_is 2
has "not an executable file"

CASE='pr-protected-main-without-the-option-is-refused'
fresh pr-none
to_qa
prove origin/qa origin/main
protect main
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "rejected the push: nothing published (the push is atomic)"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(calls)" 0 "the program ran"

CASE='pr-protected-main-goes-by-pull-request'
fresh pr-main
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
protect main
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "protected: origin/main (hook declined)"
has "side branch promote-main/v1.1.0 ${qa:0:7}"
has "opened: pull request promote-main/v1.1.0 -> main"
has "next: the owner merges the pull request"
same "$(printf '%s\n' "$OUT" | tail -n 1)" "pending: pull request promote-main/v1.1.0 -> main" "last line"
hasnt "published: 1 branch"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(remote_sha promote-main/v1.1.0)" "$qa" "the side branch"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
same "$(cat "$CALLS")" "$R|promote-main/v1.1.0|main|promote main: main to ${qa:0:7} v1.1.0|" "the program's arguments"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "pending: pull request promote-main/v1.1.0 -> main"
same "$(calls)" 1 "the program ran again"
squash promote-main/v1.1.0 main
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
has "tag v1.1.0 ${merged:0:7}"
has "deleted: side branch promote-main/v1.1.0"
has "closing check: passed"
same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag on the squash"
if remote_sha promote-main/v1.1.0 >/dev/null; then bad "side branch left"; else ok; fi
run status "$R" --flow "$F"
has "way down: none"
version 1.2.0 "More rates"
change rates.txt rate=4
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
prove origin/qa "$(g merge-base origin/qa origin/main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "main is not an ancestor of qa"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
has "protected: origin/main (not a fast-forward: origin/main took its last commits by a squash merge)"
has "next: the person merges the pull request"
has "pending: pull request promote-main/v1.2.0 -> main"

# A remote whose pre-receive hook declines every push that touches main: git rejects every ref of the atomic push, the
# tag too, with one same reason, main named only in a "remote:" line. protect sets $PR and $CALLS, then the update
# hook is removed.
decline_main() {
  protect main
  rm -f "$O/hooks/update"
  printf '#!/bin/sh\nwhile read -r old new ref; do case "$ref" in refs/heads/main) echo "acme: main is protected"; exit 1;; esac; done\nexit 0\n' >"$O/hooks/pre-receive"
  chmod +x "$O/hooks/pre-receive"
}

CASE='pr-declined-push-goes-by-pull-request'
fresh pr-declined
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
decline_main
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
has "protected: origin/main (pre-receive hook declined)"
has "opened: pull request promote-main/v1.1.0 -> main"
same "$(printf '%s\n' "$OUT" | tail -n 1)" "pending: pull request promote-main/v1.1.0 -> main" "last line"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(remote_sha promote-main/v1.1.0)" "$qa" "the side branch"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
squash promote-main/v1.1.0 main
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
has "tag v1.1.0 ${merged:0:7}"
has "deleted: side branch promote-main/v1.1.0"
has "closing check: passed"
same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag on the merge"

CASE='pr-declined-push-without-the-option-is-refused'
fresh pr-declined-none
to_qa
prove origin/qa origin/main
decline_main
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main
rc_is 1
has "origin rejected the push: nothing published"
hasnt "pending: pull request"
same "$(refs)" "$before" "refs changed"
same "$(calls)" 0 "the program ran"

# A branch of the remote named like a side branch that no publication made (a fix work branch of the flow): never
# read as a pull request.
CASE='pr-foreign-side-branch-is-not-a-pull-request'
fresh pr-foreign
to_qa
protect
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the login null"
fix="$(g rev-parse HEAD)"
g push -q origin fix/qa:fix-qa/login-null
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --pull-request "$PR"
rc_is 0
hasnt "pending: pull request"
has "tag v1.1.0-rc.2 ${fix:0:7}"
has "closing check: passed"
same "$(remote_sha qa)" "$fix" "qa"
same "$(calls)" 0 "the program ran"

# The whole push declined by a hook touching main: one pull request, for main; qa and developer wait for its merge,
# then the rerun pushes them directly.
CASE='pr-declined-push-main-alone-then-the-way-down-directly'
fresh pr-declined-fix
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
decline_main
qa_before="$(remote_sha qa)"
dev_before="$(remote_sha developer)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/main (pre-receive hook declined)"
same "$(printf '%s\n' "$OUT" | grep -c '^pending: pull request')" 1 "pull requests"
has "pending: pull request fix-main/v1.1.1 -> main"
same "$(remote_sha qa)" "$qa_before" "qa moved"
same "$(remote_sha developer)" "$dev_before" "developer moved"
if remote_sha v1.1.1 >/dev/null; then bad "tagged"; else ok; fi
git -C "$O" update-ref refs/heads/main "$(remote_sha fix-main/v1.1.1)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "merged: pull request fix-main/v1.1.1 -> main (${fix:0:7})"
has "tag v1.1.1 ${fix:0:7}"
has "deleted: side branch fix-main/v1.1.1"
has "closing check: passed"
same "$(remote_sha qa)" "$fix" "qa"
if git -C "$O" merge-base --is-ancestor "$fix" developer; then ok; else bad "developer lacks the fix"; fi
same "$(calls)" 1 "the program's calls"

CASE='pr-no-atomic-protected-main-goes-by-pull-request'
fresh pr-no-atomic
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
protect main
no_atomic
main_before="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "no atomic push: origin does not take one"
has "protected: origin/main (hook declined)"
has "side branch promote-main/v1.1.0 ${qa:0:7}"
has "pending: pull request promote-main/v1.1.0 -> main"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(remote_sha promote-main/v1.1.0)" "$qa" "the side branch"
same "$(records_left)" 0 "record left"
squash promote-main/v1.1.0 main
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --who "the owner"
rc_is 0
has "pushed refs/tags/v1.1.0 ${merged:0:7}: checked on origin"
has "deleted: side branch promote-main/v1.1.0"
has "closing check: passed"
same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag on the squash"
if remote_sha promote-main/v1.1.0 >/dev/null; then bad "side branch left"; else ok; fi
same "$(records_left)" 0 "record left"

CASE='pr-another-tree-is-refused'
fresh pr-other
to_qa
prove origin/qa origin/main
protect main
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 0
c="$(git -C "$O" commit-tree "main^{tree}" -p main -m "something else")"
git -C "$O" update-ref refs/heads/main "$c"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR"
rc_is 1
has "holds neither the side branch promote-main/v1.1.0"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi

CASE='pr-way-down-into-a-protected-branch'
fresh pr-fix
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
protect developer
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/developer (hook declined)"
has "tag v1.1.1 ${fix:0:7}"
has "published: 2 branches and 1 tag"
hasnt "pending: pull request"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$dev_before" "developer held"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
side="$(side_of down developer)"
has "pending: pull request $side -> developer"
if git -C "$O" merge-base --is-ancestor "$fix" "$side"; then ok; else bad "the side branch lacks the fix"; fi
squash "$side" developer
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> developer"
has "deleted: side branch $side"
has "closing check: passed"
run status "$R" --flow "$F"
has "way down: none"

# A fix of main ready ($fix, proven), main at 1.1.0 with qa and developer on it; $L its log.
held_fix_ready() {
  fresh "$1"
  L="$D/run.log"
  to_qa
  prove origin/qa origin/main
  run promote "$R" --flow "$F" --plan "$PASS" --to main
  g switch -q -c fix/rate origin/main
  version 1.1.1 "Rate rounding"
  change rates.txt rate=2.5 "fix: round the rate"
  fix="$(g rev-parse HEAD)"
  prove fix/rate origin/main
  qa_before="$(remote_sha qa)"
  dev_before="$(remote_sha developer)"
}

# qa protected below --on: main and its tag go in one new atomic push, qa and developer held, no pull request; a later
# down --pull-request takes qa by its own pull request, then developer directly.
CASE='pr-fix-holds-a-protected-qa-below-main'
held_fix_ready pr-held-qa
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --log "$L"
rc_is 0
has "protected: origin/qa (hook declined)"
has "pending: main holds 1 commit qa lacks"
has "next: the way down is held (qa protected, by pull request); bring it down with:"
has "published: 1 branch and 1 tag"
has "closing check: passed"
hasnt "pending: pull request"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "the tag"
same "$(remote_sha qa)" "$qa_before" "qa held"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(git -C "$O" for-each-ref --format='%(refname)' 'refs/heads/fix-qa/*')" "" "a fix-qa side branch"
same "$(calls)" 0 "the program ran"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "fix main: fix/rate ${fix:0:7}, from the log, its way down pending"
side="$(side_of down qa)"
has "pending: pull request $side -> qa"
same "$(calls)" 1 "the program's calls"
git -C "$O" update-ref refs/heads/qa "$(remote_sha "$side")"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> qa"
has "closing check: passed"
same "$(remote_sha developer)" "$fix" "developer took the fix directly"
same "$(calls)" 1 "the program's calls"
run status "$R" --flow "$F"
has "way down: none"

# developer protected: main and qa in the one push, developer held; a later down --pull-request opens its pull request.
CASE='pr-fix-holds-a-protected-developer-below-main'
held_fix_ready pr-held-dev
cat >"$F" <<'JSON'
{"remote": "origin", "branches": ["developer", "qa", "main"],
 "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
 "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs", "descent": "down/{tag}"}
JSON
protect developer
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --log "$L"
rc_is 0
has "protected: origin/developer (hook declined)"
has "pending: qa holds 1 commit developer lacks"
has "published: 2 branches and 1 tag"
if remote_sha down/v1.1.1 >/dev/null; then bad "developer's descent tag pushed"; else ok; fi
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(calls)" 0 "the program ran"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
side="$(side_of down developer)"
has "pending: pull request $side -> developer"
same "$(calls)" 1 "the program's calls"

# main protected: as before, nothing published, main's pull request opened.
CASE='pr-fix-protected-main-goes-by-pull-request-as-before'
held_fix_ready pr-held-main
protect main
before_main="$(remote_sha main)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/main (hook declined)"
has "pending: pull request fix-main/v1.1.1 -> main"
hasnt "are held"
same "$(remote_sha main)" "$before_main" "main moved"
same "$(remote_sha qa)" "$qa_before" "qa moved"
if remote_sha v1.1.1 >/dev/null; then bad "tagged"; else ok; fi
same "$(calls)" 1 "the program's calls"

# A fix of qa with developer protected: qa in the one push, developer held.
CASE='pr-fix-of-qa-holds-a-protected-developer'
fresh pr-held-qa-fix
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
fix="$(g rev-parse HEAD)"
prove fix/qa origin/qa
dev_before="$(remote_sha developer)"
protect developer
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --pull-request "$PR"
rc_is 0
has "protected: origin/developer (hook declined)"
has "tag v1.1.0-rc.2 ${fix:0:7}"
has "pending: qa holds 1 commit developer lacks"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(calls)" 0 "the program ran"

# The dry run prints the plan with nothing pushed.
CASE='pr-fix-held-dry-run-pushes-nothing'
held_fix_ready pr-held-dry
protect qa
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --dry-run
rc_is 0
has "branch main"
has "dry run: would publish"
same "$(refs)" "$before" "a dry run wrote nothing"
same "$(calls)" 0 "the program ran"

# A fix of main by pull request, its work branch fix/rate on the remote (--branch): the first call opens main's pull
# request, the person merges it, and the second call (its output in the case's log) completes the fix under the rule
# of a protected branch below --on; $side is main's side branch.
resumed_fix_ready() {
  held_fix_ready "$1"
  shift
  g push -q origin fix/rate
  protect "$@"
  run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --branch fix/rate --pull-request "$PR" --log "$L"
  rc_is 0
  side="fix-main/v1.1.1"
  has "pending: pull request $side -> main"
  hasnt "deleted: work branch"
  same "$(calls)" 1 "the program's calls"
  git -C "$O" update-ref refs/heads/main "$(remote_sha "$side")"
  run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --branch fix/rate --pull-request "$PR" --log "$L"
}

# main and qa protected: once main's pull request merged, the resume tags main and holds qa and developer, with no
# side branch and no pull request for qa; the work branch is deleted.
CASE='pr-fix-resume-holds-a-protected-qa-below-main'
resumed_fix_ready pr-resume-held-qa main qa
rc_is 0
has "merged: pull request $side -> main (${fix:0:7})"
has "protected: origin/qa (hook declined)"
has "pending: main holds 1 commit qa lacks"
has "next: the way down is held (qa protected, by pull request); bring it down with:"
has "--pull-request $PR"
has "tag v1.1.1 ${fix:0:7}"
has "deleted: side branch $side"
has "deleted: work branch fix/rate"
has "published: 0 branches and 1 tag"
has "closing check: passed"
hasnt "pending: pull request"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "the tag"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha qa)" "$qa_before" "qa held"
same "$(remote_sha developer)" "$dev_before" "developer held"
same "$(git -C "$O" for-each-ref --format='%(refname)' 'refs/heads/fix-qa/*')" "" "a fix-qa side branch"
same "$(calls)" 1 "the program's calls"
if remote_sha refs/heads/fix/rate >/dev/null; then bad "the work branch is on the remote"; else ok; fi
if grep -q '"run": "fix main".*"step": "pushed".*"target": "main"' "$L"; then ok; else bad "no pushed step of main"; fi

# Then down --pull-request takes qa by its own pull request; after its merge, a rerun takes developer down and ends
# the way down.
CASE='pr-fix-resume-held-qa-then-down'
resumed_fix_ready pr-resume-held-down main qa
rc_is 0
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "fix main: fix/rate ${fix:0:7}, from the log, its way down pending"
down_side="$(side_of down qa)"
has "pending: pull request $down_side -> qa"
case "$down_side" in down-qa/*) ok ;; *) bad "the side branch: $down_side" ;; esac
same "$(calls)" 2 "the program's calls"
git -C "$O" update-ref refs/heads/qa "$(remote_sha "$down_side")"
run down "$R" --flow "$F" --log "$L" --pull-request "$PR"
rc_is 0
has "merged: pull request $down_side -> qa"
has "closing check: passed"
same "$(remote_sha developer)" "$fix" "developer took the fix"
same "$(calls)" 2 "the program's calls"
run status "$R" --flow "$F"
has "way down: none"

# main alone protected: the resume publishes the tag and the whole way down in one push, the work branch deleted.
CASE='pr-fix-resume-takes-the-way-down-with-only-main-protected'
resumed_fix_ready pr-resume-main-only main
rc_is 0
has "merged: pull request $side -> main (${fix:0:7})"
has "published: 2 branches and 1 tag to origin in one atomic push"
has "deleted: work branch fix/rate"
has "closing check: passed"
hasnt "protected:"
hasnt "the way down is held"
same "$(remote_sha qa)" "$fix" "qa"
same "$(remote_sha developer)" "$fix" "developer"
same "$(remote_sha 'v1.1.1^{commit}')" "$fix" "the tag"
same "$(calls)" 1 "the program's calls"
if remote_sha refs/heads/fix/rate >/dev/null; then bad "the work branch is on the remote"; else ok; fi

CASE='pr-down-into-a-protected-branch'
fresh pr-down
to_qa
g switch -q -c hot origin/qa
change hot.txt y "fix: straight on qa"
g push -q origin HEAD:qa
hot="$(g rev-parse HEAD)"
protect developer
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "side branch down-developer/${hot:0:7} ${hot:0:7}"
has "pending: pull request down-developer/${hot:0:7} -> developer"
git -C "$O" update-ref refs/heads/developer "$hot"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "merged: pull request down-developer/${hot:0:7} -> developer (${hot:0:7})"
has "deleted: side branch down-developer/${hot:0:7}"
has "closing check: passed"
if remote_sha down-developer/"${hot:0:7}" >/dev/null; then bad "side branch left"; else ok; fi

# A promotion's pull request merged in each way a host merges it: a squash (one commit with its tree), a merge commit
# (main then holds a commit qa lacks: its way down goes in the same push), a rebase or fast-forward (main at the side
# branch's commit). Each time the tag goes on main's tip, no way down is left and the order is spent.
for mode in squash merge rebase; do
  CASE=pr-promotion-merged-by-$mode
  fresh "pr-merged-by-$mode"
  to_qa
  qa="$(remote_sha qa)"
  prove origin/qa origin/main
  protect main
  OF="$D/orders"
  order "$OF" promote main
  run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
  rc_is 0
  has "pending: pull request promote-main/v1.1.0 -> main"
  case "$mode" in
  squash) squash promote-main/v1.1.0 main ;;
  merge)
    c="$(git -C "$O" commit-tree "promote-main/v1.1.0^{tree}" -p main -p promote-main/v1.1.0 -m "Merge pull request 1")"
    git -C "$O" update-ref refs/heads/main "$c"
    ;;
  rebase) git -C "$O" update-ref refs/heads/main "$qa" ;;
  esac
  merged="$(remote_sha main)"
  run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
  rc_is 0
  has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
  has "tag v1.1.0 ${merged:0:7}"
  has "closing check: passed"
  has "order spent: line 1 of $OF"
  same "$(remote_sha 'v1.1.0^{commit}')" "$merged" "the tag"
  if [ "$mode" = merge ]; then
    has "branch qa ${qa:0:7}..${merged:0:7} (fast-forward to main)"
    has "branch developer ${qa:0:7}..${merged:0:7} (fast-forward to qa)"
    has "published: 2 branches and 1 tag"
    same "$(remote_sha qa)" "$merged" "qa"
    same "$(remote_sha developer)" "$merged" "developer"
  else
    hasnt "branch qa"
    has "published: 0 branches and 1 tag"
    same "$(remote_sha qa)" "$qa" "qa moved"
  fi
  run status "$R" --flow "$F"
  has "way down: none"
done

# A promotion merged by a merge commit while developer, protected too, has moved on: its way down goes to developer by a
# pull request of its own, nothing published; while that one is open the run is pending and opens nothing more; once
# merged, qa takes main's tip, main is tagged, both side branches are deleted and the order is spent.
CASE='pr-promotion-merged-by-merge-into-a-protected-developer'
fresh pr-merged-protected-developer
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
change other.txt x "feat: developer moves on"
g push -q origin developer
protect main developer
OF="$D/orders"
order "$OF" promote main
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
has "pending: pull request promote-main/v1.1.0 -> main"
c="$(git -C "$O" commit-tree "promote-main/v1.1.0^{tree}" -p main -p promote-main/v1.1.0 -m "Merge pull request 1")"
git -C "$O" update-ref refs/heads/main "$c"
merged="$(remote_sha main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
side="$(side_of promote developer)"
has "merged: pull request promote-main/v1.1.0 -> main (${merged:0:7})"
has "protected: origin/developer (hook declined)"
has "pending: pull request $side -> developer"
hasnt "closing check"
same "$(calls)" 2 "the program's calls"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
same "$(wc -l <"$OF" | tr -d ' ')" "1" "the order spent"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
has "nothing published: a pull request is still open, nothing tagged"
has "pending: pull request $side -> developer"
same "$(calls)" 2 "the program ran again"
same "$(side_of promote developer)" "$side" "another side branch"
same "$(remote_sha qa)" "$qa" "qa moved"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
c="$(git -C "$O" commit-tree "$side^{tree}" -p developer -p "$side" -m "Merge pull request 2")"
git -C "$O" update-ref refs/heads/developer "$c"
run promote "$R" --flow "$F" --plan "$PASS" --to main --pull-request "$PR" --order "$OF"
rc_is 0
has "merged: pull request $side -> developer (${c:0:7})"
has "branch qa ${qa:0:7}..${merged:0:7} (fast-forward to main)"
has "tag v1.1.0 ${merged:0:7}"
has "deleted: side branch promote-main/v1.1.0"
has "deleted: side branch $side"
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(calls)" 2 "the program ran again"
same "$(remote_sha qa)" "$merged" "qa"
same "$(remote_sha developer)" "$c" "developer"
same "$(side_of promote developer)$(side_of promote main)" "" "side branches left"
run status "$R" --flow "$F"
has "way down: none"

# The same for promote --ref: a merged pull request of an earlier version commit is refused, and completed by the
# command it names.
CASE='pr-promote-refuses-an-earlier-side-branch'
fresh pr-earlier-promote
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
protect qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "pending: pull request promote-qa/v1.1.0-rc.1 -> qa"
squash promote-qa/v1.1.0-rc.1 qa
g switch -q --detach "$vc^"
version 1.1.0 "Billing rates, again"
g add -A
g commit -qm "chore(release): v1.1.0-rc.1"
vc2="$(g rev-parse HEAD)"
prove "$vc2" origin/qa
g switch -q developer
g fetch -q origin
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc2" --pull-request "$PR"
rc_is 1
earlier="the pull request promote-qa/v1.1.0-rc.1 -> qa merged is of an earlier publication"
has "refused: $earlier, not of --ref ${vc2:0:7}"
has "promote $R --flow $F --plan $PASS --to qa --ref $vc --pull-request $PR"
same "$(refs)" "$before" "a refusal moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "tag v1.1.0-rc.1"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"

# A merged side branch of an earlier promote --to qa, never completed, met by a promote --to main: the command it
# names is the promotion to qa (the --to of that publication, not this run's), with no --close, and it completes it.
CASE='pr-promote-names-the-level-of-an-earlier-side-branch'
fresh pr-earlier-promote-level
version_commit v1.1.0-rc.1
prove "$vc" origin/qa
protect qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "pending: pull request promote-qa/v1.1.0-rc.1 -> qa"
squash promote-qa/v1.1.0-rc.1 qa
g switch -q --detach "$vc"
version 1.1.0 "Billing rates, released"
g add -A
g commit -qm "chore(release): v1.1.0"
vc2="$(g rev-parse HEAD)"
prove "$vc2" origin/main
g switch -q developer
g fetch -q origin
main_before="$(remote_sha main)"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc2" --close --pull-request "$PR"
rc_is 1
has "refused: the pull request promote-qa/v1.1.0-rc.1 -> qa merged is of an earlier publication, not of --ref ${vc2:0:7}"
has "promote $R --flow $F --plan $PASS --to qa --ref $vc --pull-request $PR"
hasnt "--to main --ref $vc"
hasnt "--close"
same "$(refs)" "$before" "a refusal moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --ref "$vc" --pull-request "$PR"
rc_is 0
has "merged: pull request promote-qa/v1.1.0-rc.1 -> qa"
has "tag v1.1.0-rc.1"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"
same "$(remote_sha main)" "$main_before" "main moved"
if remote_sha v1.1.0 >/dev/null; then bad "tagged final"; else ok; fi

# A remote with developer and main only: qa deleted there and here, main one commit ahead of developer.
no_qa() {
  fresh "$1"
  g switch -q -c hot main
  change hot.txt y "fix: straight on main"
  g push -q origin HEAD:main
  g switch -q developer
  git -C "$O" update-ref -d refs/heads/qa
  g update-ref -d refs/remotes/origin/qa
  g branch -q -D qa hot
}

CASE='adopt-creates-the-branch-once'
no_qa adopt
run status "$R" --flow "$F"
rc_is 2
has "the remote origin holds no branch qa"
main="$(remote_sha main)"
before="$(refs)"
run adopt "$R" --flow "$F" --branch qa --at origin/main --dry-run
rc_is 0
has "branch qa would be created at ${main:0:7}"
has "pending: qa holds 1 commit developer lacks"
has "dry run: would create qa on origin by a plain push; nothing published"
same "$(refs)" "$before" "the dry run wrote"
run adopt "$R" --flow "$F" --branch qa --at origin/main --log "$D/run.log"
rc_is 0
has "branch qa created at ${main:0:7}"
has "pending: qa holds 1 commit developer lacks"
hasnt "pending: main holds"
has "closing check: passed"
same "$(remote_sha qa)" "$main" "qa on the remote"
same "$(g rev-parse origin/qa)" "$main" "origin/qa here"
same "$(remote_sha main)" "$main" "main moved"
if grep -qF '"run": "adopt qa"' "$D/run.log" && grep -qF '"step": "pushed"' "$D/run.log"; then ok; else bad "no pushed step logged"; fi
run adopt "$R" --flow "$F" --branch qa --at origin/main
rc_is 0
has "branch qa present at ${main:0:7}"
hasnt "created"
run status "$R" --flow "$F"
rc_is 0
has "pending: qa holds 1 commit developer lacks"

CASE='adopt-refusals'
no_qa adopt-refused
main="$(remote_sha main)"
change outside.txt z "feat: only on developer"
outside="$(g rev-parse HEAD)"
before="$(refs)"
run adopt "$R" --flow "$F" --branch qa --at "$outside"
rc_is 1
has "refused: --at ${outside:0:7} is not held by origin/main"
same "$(refs)" "$before" "a refusal wrote"
run adopt "$R" --flow "$F" --branch qa --at origin/main~1
rc_is 0
has "branch qa created at"
has "pending: main holds 1 commit qa lacks"
run adopt "$R" --flow "$F" --branch qa --at origin/main
rc_is 1
has "refused: origin/qa is at"
has "adopt never moves a branch"
run adopt "$R" --flow "$F" --branch main --at origin/main
rc_is 2
has "not a branch of the chain below the last"
run adopt "$R" --flow "$F" --at origin/main
rc_is 2
has "adopt needs one --branch <name>"
run adopt "$R" --flow "$F" --branch qa
rc_is 2
has "adopt needs --at"
run adopt "$R" --flow "$F" --branch qa --at origin/main --order "$D/orders.jsonl"
rc_is 2
has "adopt does not take --order"
run adopt "$R" --flow "$F" --branch qa --at origin/main --tag v9.9.9
rc_is 2
has "adopt does not take --tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa --at origin/main
rc_is 2
has "promote does not take --at"

# qa at a commit only developer has, the code published in QA that main lacks: created there, the way down from main
# left pending.
CASE='adopt-at-a-commit-only-the-branch-below-holds'
no_qa adopt-below
change only-dev.txt d "feat: published in QA, not in production"
g push -q origin developer
dev="$(remote_sha developer)"
run adopt "$R" --flow "$F" --branch qa --at origin/developer --log "$D/run.log"
rc_is 0
has "branch qa created at ${dev:0:7}"
has "pending: main holds 1 commit qa lacks"
hasnt "pending: qa holds"
same "$(remote_sha qa)" "$dev" "qa on the remote"
same "$(remote_sha developer)" "$dev" "developer moved"
if grep -qF '"branch": "developer", "repo"' "$D/run.log" && grep -qF '"run": "adopt qa"' "$D/run.log"; then ok; else bad "no pushed step from developer"; fi

# A commit neither developer nor main holds: refused, nothing created.
CASE='adopt-at-a-commit-neither-branch-holds'
no_qa adopt-neither
change stray.txt s "feat: never pushed"
stray="$(g rev-parse HEAD)"
before="$(refs)"
run adopt "$R" --flow "$F" --branch qa --at "$stray"
rc_is 1
has "refused: --at ${stray:0:7} is not held by origin/main"
has "nor by origin/developer"
same "$(refs)" "$before" "a refusal wrote"
if remote_sha refs/heads/qa >/dev/null; then bad "qa created"; else ok; fi

CASE='adopt-the-branch-above-moved'
no_qa adopt-moved
main="$(remote_sha main)"
g switch -q -c later origin/main
change later.txt w "fix: later on main"
later="$(g rev-parse HEAD)"
g push -q origin HEAD:refs/keep/later
g switch -q developer
# The remote moves main as it takes the creation of qa: another publication during the adoption.
printf '#!/bin/sh\ngit update-ref refs/heads/main %s\n' "$later" >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
mkdir -p "$D/locks"
run adopt "$R" --flow "$F" --branch qa --at origin/main --lock "$D/locks"
rc_is 1
has "refused: origin/main moved during the adoption (${main:0:7} to ${later:0:7})"
if [ -d "$D/locks/lock" ]; then bad "lock left"; else ok; fi

CASE='adopt-the-new-branch-moved'
no_qa adopt-new-moved
main="$(remote_sha main)"
dev="$(remote_sha developer)"
# The remote takes the creation of qa, then someone moves qa to developer before the adoption reads it again.
printf '#!/bin/sh\ngit update-ref refs/heads/qa %s\n' "$dev" >"$O/hooks/post-receive"
chmod +x "$O/hooks/post-receive"
run adopt "$R" --flow "$F" --branch qa --at origin/main
rc_is 1
has "refused: origin/qa is at ${dev:0:7}, not at ${main:0:7}: someone moved it meanwhile; nothing else changed"
hasnt "closing check"
same "$(remote_sha qa)" "$dev" "qa where the other one put it"
same "$(g rev-parse -q --verify refs/remotes/origin/qa)" "$dev" "the remote-tracking ref shows where qa is"

# A fix of main ready to publish: main and qa at 1.1.0 on the remote, developer one commit ahead, the fix proven on
# fix/rate; the repository back on developer, clean, at origin/developer.
fix_ready() {
  fresh "$1"
  to_qa
  prove origin/qa origin/main
  run promote "$R" --flow "$F" --plan "$PASS" --to main
  change other.txt x "feat: developer moves on"
  g push -q origin developer
  g switch -q -c fix/rate origin/main
  version 1.1.1 "Rate rounding"
  change rates.txt rate=2.5 "fix: round the rate"
  fix="$(g rev-parse HEAD)"
  prove fix/rate origin/main
  g switch -q developer
}

CASE='follow-local-fast-forwards'
fix_ready follow-ff
qa_local="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run --follow-local
rc_is 0
has "local developer would follow origin/developer (its new commit is made at the push)"
has "local qa ${qa_local:0:7}..${fix:0:7} would be moved (fast-forward)"
same "$(g rev-parse qa)" "$qa_local" "the dry run moved qa"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
dev="$(remote_sha developer)"
has "local developer "
has "(fast-forward, in $R)"
has "local qa ${qa_local:0:7}..${fix:0:7} (fast-forward)"
has "local main "
hasnt "attention:"
has "closing check: passed"
same "$(g rev-parse developer)" "$dev" "local developer"
same "$(g rev-parse qa)" "$fix" "local qa"
same "$(g rev-parse main)" "$fix" "local main"
same "$(g rev-parse 'v1.1.1^{commit}')" "$fix" "local tag"
same "$(g symbolic-ref --short HEAD)" "developer" "checked out"
same "$(cat "$R/rates.txt")" "rate=2.5" "the working tree"
same "$(g status --porcelain)" "" "the working tree is clean"

# The promotion already on the remote, the local qa and its tag behind: --follow-local brings them up, exit 0.
CASE='follow-local-nothing-to-push-catches-up'
fresh follow-caught-up
to_qa
qa_remote="$(remote_sha qa)"
qa_local="$(g rev-parse qa)"
g tag -d v1.1.0-rc.1 >/dev/null
run promote "$R" --flow "$F" --plan "$PASS" --to qa --follow-local
rc_is 0
hasnt "nothing to promote"
has "local qa ${qa_local:0:7}..${qa_remote:0:7} (fast-forward)"
same "$(g rev-parse qa)" "$qa_remote" "local qa"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$qa_remote" "local tag"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "nothing to promote"

CASE='follow-local-leaves-a-branch-ahead'
fix_ready follow-ahead
change local.txt l "feat: only here"
ahead="$(g rev-parse HEAD)"
qa_local="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
has "attention: local developer (${ahead:0:7}) holds 1 commit origin/developer lacks: left as it is"
has "log --oneline"
has "local qa ${qa_local:0:7}..${fix:0:7} (fast-forward)"
has "closing check: passed"
same "$(g rev-parse developer)" "$ahead" "local developer moved"

CASE='follow-local-leaves-changes-it-would-touch'
fix_ready follow-dirty
dev_local="$(g rev-parse developer)"
printf 'rate=9\n' >"$R/rates.txt"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
has "attention: local developer (${dev_local:0:7}) was not moved to"
has "merge --ff-only"
has "closing check: passed"
same "$(g rev-parse developer)" "$dev_local" "local developer moved"
same "$(cat "$R/rates.txt")" "rate=9" "the uncommitted change"

CASE='follow-local-off-moves-nothing'
fix_ready follow-off
dev_local="$(g rev-parse developer)"
qa_local="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
hasnt "local "
hasnt "attention:"
same "$(g rev-parse developer)" "$dev_local" "local developer moved"
same "$(g rev-parse qa)" "$qa_local" "local qa moved"

CASE='follow-local-creates-and-tags'
fresh follow-create
version 1.1.0 "Billing rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
g branch -q -D qa
g tag -a -m wrong v1.1.0-rc.1 HEAD~1
run promote "$R" --flow "$F" --plan "$PASS" --to qa --follow-local
rc_is 0
dev="$(remote_sha developer)"
has "local qa created at ${dev:0:7}"
has "attention: local tag v1.1.0-rc.1 is on"
has "tag -d v1.1.0-rc.1"
has "closing check: passed"
same "$(g rev-parse qa)" "$dev" "local qa"
run status "$R" --flow "$F" --follow-local
rc_is 2
has "status does not take --follow-local"
run check "$R" --flow "$F" --branch qa="$dev" --follow-local
rc_is 2
has "check does not take --follow-local"

CASE='follow-local-adopt'
no_qa follow-adopt
main="$(remote_sha main)"
run adopt "$R" --flow "$F" --branch qa --at origin/main --follow-local
rc_is 0
has "branch qa created at ${main:0:7}"
has "local qa created at ${main:0:7}"
same "$(g rev-parse qa)" "$main" "local qa"

# A merged pull request of an earlier fix, run again with another --ref: refused before anything moves, naming the
# earlier side branch and the command that completes it, the order unspent; that command completes it.
CASE='pr-fix-refuses-an-earlier-side-branch'
fix_ready pr-earlier-fix
protect main
OF="$D/orders"
order "$OF" bugfix main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR" --order "$OF"
rc_is 0
has "pending: pull request fix-main/v1.1.1 -> main"
squash fix-main/v1.1.1 main
g fetch -q origin
g switch -q -c fix/other origin/main
version 1.1.2 "Rate cap"
change cap.txt cap=9 "fix: cap the rate"
other="$(g rev-parse HEAD)"
prove fix/other origin/main
g switch -q developer
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/other --pull-request "$PR" --order "$OF"
rc_is 1
has "refused: the pull request fix-main/v1.1.1 -> main merged is of an earlier publication, not of --ref ${other:0:7}"
has "fix $R --flow $F --plan $PASS --on main --ref $fix --pull-request $PR --order $OF"
hasnt "closing check"
hasnt "tag v1.1.1"
same "$(refs)" "$before" "a refusal moved a ref"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "a refusal spent the order"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$fix" --pull-request "$PR" --order "$OF"
rc_is 0
has "merged: pull request fix-main/v1.1.1 -> main"
has "tag v1.1.1"
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(remote_sha 'v1.1.1^{tree}')" "$(g rev-parse "$fix^{tree}")" "the tag on fix A's tree"

# A production with its version commit on qa ($vc, "chore(release): v1.1.0", proven against main): qa and main move to
# it; developer is where qa was, unless the case gives it later work.
production_ready() {
  fresh "$1"
  to_qa
  prove origin/qa origin/main
  g switch -q -c release origin/qa
  version 1.1.0 "Billing rates, released"
  g add -A
  g commit -qm "chore(release): v1.1.0"
  vc="$(g rev-parse HEAD)"
  prove "$vc" origin/main
  g switch -q developer
}

CASE='close-usage'
production_ready close-usage
run promote "$R" --flow "$F" --plan "$PASS" --to qa --close
rc_is 2
has "--close goes with --to main"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref HEAD --close
rc_is 2
has "fix does not take --close"
run promote "$R" --flow "$F" --plan "$PASS" --to main --close-program "$PASS"
rc_is 2
has "--close-program goes with --close"
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --close-program close.sh
rc_is 2
has "--close-program is not an absolute path"
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --close-program "$D/none.sh"
rc_is 2
has "not an executable file"

CASE='close-fast-forwards-the-branches-behind'
production_ready close-ff
qa_before="$(remote_sha qa)"
same "$(remote_sha developer)" "$qa_before" "developer where qa is"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --dry-run
rc_is 0
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
has "dry run: would publish 3 branches and 1 tag"
same "$(refs)" "$before" "a dry run wrote nothing"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --log "$D/run.log"
rc_is 0
has "branch qa ${qa_before:0:7}..${vc:0:7} (version commit on qa)"
has "branch main"
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
has "tag v1.1.0 ${vc:0:7}"
has "published: 3 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha developer)" "$vc" "developer"
same "$(remote_sha qa)" "$vc" "qa"
same "$(remote_sha main)" "$vc" "main"
if grep -q '"step": "close"' "$D/run.log"; then ok; else bad "no close step in the log"; fi
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "already closed: every branch below main holds ${vc:0:7}"
run status "$R" --flow "$F"
has "way down: none"

# developer at the tip qa had before the publication: a fast-forward, as before a join was told apart; the dry run
# prints the same branch lines and moves nothing.
CASE='close-fast-forwards-from-the-tip-qa-had'
production_ready close-ff-qa-tip
qa_before="$(remote_sha qa)"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --dry-run
rc_is 0
dry="$(grep '^branch ' <<<"$OUT")"
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
hasnt "a join holds its commits"
same "$(refs)" "$before" "a dry run wrote nothing"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
same "$(grep '^branch ' <<<"$OUT")" "$dry" "the dry run's branch lines"
same "$(remote_sha developer)" "$vc" "developer"

CASE='close-commit-on-later-work'
production_ready close-commit
change later.txt l "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
CP="$D/close-tree.sh"
printf '#!/bin/sh\ntest -f "%s/close.lock" || { echo "close.lock is missing" >&2; exit 4; }\ngit -C "$1" rev-parse "$2^{tree}"\n' "$D" >"$CP"
chmod +x "$CP"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --close-program "$CP"
rc_is 1
has "the close program $CP did not close developer (exit 4): nothing published"
has "close.lock is missing"
same "$(refs)" "$before" "a refused close moved nothing"
touch "$D/close.lock"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --close-program "$CP" --dry-run
rc_is 0
has "branch developer ${dev_before:0:7}..close (close of main)"
same "$(refs)" "$before" "a dry run wrote nothing"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --close-program "$CP"
rc_is 0
has "(close of main)"
has "closing check: passed"
dev="$(remote_sha developer)"
same "$(git -C "$O" rev-parse "$dev^1") $(git -C "$O" rev-parse "$dev^2")" "$dev_before $vc" "the close's parents"
same "$(git -C "$O" rev-parse "$dev^{tree}")" "$(git -C "$O" rev-parse "$dev_before^{tree}")" "the program's tree"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --close-program "$CP"
rc_is 0
has "already closed"

CASE='close-merge-without-program'
production_ready close-merge
change later.txt l "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "branch developer ${dev_before:0:7}.."
has "(merge of main)"
has "closing check: passed"
dev="$(remote_sha developer)"
same "$(git -C "$O" rev-parse "$dev^1") $(git -C "$O" rev-parse "$dev^2")" "$dev_before $vc" "the merge's parents"
same "$(git -C "$O" show "$dev:later.txt")" "l" "developer's work kept"

CASE='close-conflict-publishes-the-rest'
production_ready close-conflict
MC="$D/merge.gitconfig"
printf '[merge "changelog"]\n\tname = union\n\tdriver = git merge-file --union %%A %%O %%B\n' >"$MC"
printf '# Changelog\n\n## 1.1.0\n\n- Billing rates.\n- Dev entry.\n' >"$R/CHANGELOG.md"
change .gitattributes "CHANGELOG.md merge=changelog" "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
qa_before="$(remote_sha qa)"
OF="$D/orders"
order "$OF" promote main
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --log "$D/run.log" --order "$OF"
rc_is 1
has "branch qa ${qa_before:0:7}..${vc:0:7} (version commit on qa)"
has "tag v1.1.0 ${vc:0:7}"
has "pending: developer cannot take main (${vc:0:7}) without a person: conflict in CHANGELOG.md"
has "down $R --flow $F --plan $PASS --into developer --ref <merge> --log $D/run.log --order $OF"
has "published: 2 branches and 1 tag to origin in one atomic push"
has "pending: a way down: qa holds 1 commit developer lacks"
has "closing check: failed (1 pending)"
hasnt "nothing published"
hasnt "order spent"
same "$(remote_sha main)" "$vc" "main"
same "$(remote_sha qa)" "$vc" "qa"
same "$(remote_sha 'v1.1.0^{commit}')" "$vc" "the tag"
same "$(remote_sha developer)" "$dev_before" "developer moved"
same "$(wc -l <"$OF" | tr -d ' ')" "1" "the order spent"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 1
has "pending: developer cannot take main (${vc:0:7}) without a person: conflict in CHANGELOG.md"
has "nothing published: nothing left to publish but the close of origin/developer, which waits for a person"
same "$(refs)" "$before" "a close left to a person moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to main --close
rc_is 1
has "pending: developer cannot take main (${vc:0:7}) without a person: conflict in CHANGELOG.md"
has "nothing published: nothing left to publish but the close of origin/developer, which waits for a person"
hasnt "while a way down is pending"
same "$(refs)" "$before" "a close left to a person moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --merge-config "$MC" --order "$OF"
rc_is 0
has "(merge of main)"
has "published: 1 branch and 0 tags"
has "closing check: passed"
has "order spent: line 1 of $OF"
OUT="$(git -C "$O" show developer:CHANGELOG.md)"
has "- Dev entry."
has "Billing rates, released"
hasnt "<<<<<<<"

CASE='close-plain-promote-holds-already'
fresh close-plain
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main --close
rc_is 0
has "close: qa holds main already"
has "close: developer holds main already"
has "published: 1 branch and 1 tag"
has "closing check: passed"
run promote "$R" --flow "$F" --plan "$PASS" --to main --close
rc_is 0
has "already closed"

# A first production of a main that holds a commit qa lacks: qa at the candidate $cand, main and developer at $m, the
# candidate and a commit X made on main alone; $join a commit with the candidate's tree and the parents $m and the
# candidate ($2: tree, $join with the tree of $m; parents, its parents $m and the candidate's parent), $vc the version
# commit on it, proven against main.
join_ready() {
  fresh "$1"
  to_qa
  cand="$(remote_sha qa)"
  g switch -q --detach "$cand"
  change hotfix.txt x "fix: made on main alone"
  m="$(g rev-parse HEAD)"
  g push -q origin "$m:refs/heads/main" "$m:refs/heads/developer"
  local tree="$cand" other="$cand"
  case "${2:-}" in
    tree) tree="$m" ;;
    parents) other="$cand^" ;;
  esac
  join="$(g commit-tree "$tree^{tree}" -p "$m" -p "$other" -m "Merge qa into main")"
  g switch -q --detach "$join"
  version 1.1.0 "Billing rates, released"
  g add -A
  g commit -qm "chore(release): v1.1.0"
  vc="$(g rev-parse HEAD)"
  prove "$vc" origin/main
  g switch -q -f developer
}

CASE='join-first-production-closes-the-chain'
join_ready join-first
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "join: main ${m:0:7} joined to qa ${cand:0:7} (a first production: main holds commits never homologated)"
same "$(head -1 <<<"$OUT")" "$(grep -F 'join: ' <<<"$OUT")" "the join line first"
has "branch main ${m:0:7}..${vc:0:7}"
has "branch qa ${cand:0:7}..${vc:0:7} (version commit on qa)"
has "(close of main: a join holds its commits without their code)"
has "tag v1.1.0 ${vc:0:7}"
has "closing check: passed"
same "$(remote_sha main)" "$vc" "main"
same "$(remote_sha qa)" "$vc" "qa"
dev="$(remote_sha developer)"
same "$(git -C "$O" rev-parse "$dev^1") $(git -C "$O" rev-parse "$dev^2")" "$m $vc" "the close's parents"
same "$(git -C "$O" show "$dev:hotfix.txt")" "x" "developer keeps X"
if git -C "$O" merge-base --is-ancestor main qa && git -C "$O" merge-base --is-ancestor main developer; then
  ok
else
  bad "main is not an ancestor of qa and of developer"
fi

CASE='join-of-another-shape-is-refused'
for shape in tree parents; do
  join_ready "join-$shape" "$shape"
  before="$(refs)"
  run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
  rc_is 1
  has "refused:"
  hasnt "join: "
  same "$(refs)" "$before" "a $shape refused moved a ref"
done

CASE='join-refused-when-main-holds-nothing-qa-lacks'
fresh join-nothing
to_qa
cand="$(remote_sha qa)"
m="$(remote_sha main)"
join="$(g commit-tree "$cand^{tree}" -p "$m" -p "$cand" -m "Merge qa into main")"
g switch -q --detach "$join"
version 1.1.0 "Billing rates, released"
g add -A
g commit -qm "chore(release): v1.1.0"
vc="$(g rev-parse HEAD)"
prove "$vc" origin/main
g switch -q -f developer
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 1
has "a join is only for a main that holds commits qa lacks"
hasnt "join: "
same "$(refs)" "$before" "a refused join moved a ref"

CASE='join-dry-run-prints-the-same-lines'
join_ready join-dry
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --dry-run
rc_is 0
dry="$(grep -E '^(join|promote|branch (main|qa)|tag) ' <<<"$OUT")"
has "join: main ${m:0:7} joined to qa ${cand:0:7} (a first production: main holds commits never homologated)"
has "(close of main: a join holds its commits without their code)"
has "dry run: would publish 3 branches and 1 tag"
same "$(refs)" "$before" "a dry run wrote nothing"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
same "$(grep -E '^(join|promote|branch (main|qa)|tag) ' <<<"$OUT")" "$dry" "the dry run's lines"

CASE='join-not-needed-on-the-candidate-as-before'
production_ready join-plain
qa_before="$(remote_sha qa)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
hasnt "join: "
has "branch qa ${qa_before:0:7}..${vc:0:7} (version commit on qa)"
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
has "closing check: passed"
same "$(remote_sha main)" "$vc" "main"

# --close into a protected developer that has moved on: the close goes by pull request, nothing published; while it
# is open the run is pending and opens nothing more; once merged, qa and main take the version commit with its tag,
# developer holds it by the merge, the side branch is deleted and the order spent.
CASE='pr-close-into-a-protected-developer'
production_ready pr-close-protected-developer
qa_before="$(remote_sha qa)"
main_before="$(remote_sha main)"
change later.txt l "feat: developer moves on"
g push -q origin developer
protect developer
OF="$D/orders"
order "$OF" promote main
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --pull-request "$PR" --order "$OF"
rc_is 0
side="$(side_of promote developer)"
has "protected: origin/developer (hook declined)"
has "pending: pull request $side -> developer"
same "$(remote_sha main)" "$main_before" "main moved"
same "$(remote_sha qa)" "$qa_before" "qa moved"
if remote_sha v1.1.0 >/dev/null; then bad "tagged"; else ok; fi
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --pull-request "$PR" --order "$OF"
rc_is 0
has "nothing published: a pull request is still open, nothing tagged"
has "pending: pull request $side -> developer"
same "$(calls)" 1 "the program ran again"
same "$(side_of promote developer)" "$side" "another side branch"
same "$(remote_sha main)" "$main_before" "main moved"
c="$(git -C "$O" commit-tree "$side^{tree}" -p developer -p "$side" -m "Merge pull request 1")"
git -C "$O" update-ref refs/heads/developer "$c"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --pull-request "$PR" --order "$OF"
rc_is 0
has "merged: pull request $side -> developer (${c:0:7})"
has "branch qa ${qa_before:0:7}..${vc:0:7} (version commit on qa)"
has "branch main ${main_before:0:7}..${vc:0:7} (fast-forward to qa)"
has "close: developer holds main already"
has "tag v1.1.0 ${vc:0:7}"
has "deleted: side branch $side"
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(remote_sha main)" "$vc" "main"
same "$(remote_sha qa)" "$vc" "qa"
same "$(remote_sha developer)" "$c" "developer"
same "$(side_of promote developer)" "" "side branch left"
run status "$R" --flow "$F"
has "way down: none"

# A merged pull request of an earlier production run with --close: the command that completes it keeps --close and
# --close-program, and closes the branches below.
CASE='pr-promote-again-keeps-the-close'
production_ready pr-again-close
protect main
CP="$D/close-tree.sh"
printf '#!/bin/sh\ngit -C "$1" rev-parse "$2^{tree}"\n' >"$CP"
chmod +x "$CP"
OF="$D/orders"
order "$OF" promote main
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --close-program "$CP" --pull-request "$PR" \
  --order "$OF"
rc_is 0
has "pending: pull request promote-main/v1.1.0 -> main"
git -C "$O" update-ref refs/heads/main "$vc"
g switch -q --detach "$vc^"
version 1.1.0 "Billing rates, released again"
g add -A
g commit -qm "chore(release): v1.1.0"
vc2="$(g rev-parse HEAD)"
prove "$vc2" origin/main
g switch -q developer
g fetch -q origin
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc2" --close --close-program "$CP" --pull-request "$PR" \
  --order "$OF"
rc_is 1
has "refused: the pull request promote-main/v1.1.0 -> main merged is of an earlier publication, not of --ref ${vc2:0:7}"
has "promote $R --flow $F --plan $PASS --to main --ref $vc --pull-request $PR --order $OF --close --close-program $CP"
same "$(refs)" "$before" "a refusal moved a ref"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --pull-request "$PR" --order "$OF" --close \
  --close-program "$CP"
rc_is 0
has "merged: pull request promote-main/v1.1.0 -> main (${vc:0:7})"
has "branch developer"
has "(fast-forward to main)"
has "tag v1.1.0 ${vc:0:7}"
has "closing check: passed"
has "order spent: line 1 of $OF"
same "$(remote_sha developer)" "$vc" "developer"
same "$(remote_sha qa)" "$vc" "qa"

# A merged way-down pull request of an earlier fix on qa, run again by a fix on main: the command it names is the fix
# on qa (the level of that publication, not this run's --on), and it completes it.
CASE='pr-fix-names-the-level-of-an-earlier-side-branch'
fresh pr-earlier-level
to_qa
change other.txt x "feat: developer moves on"
g push -q origin developer
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.5 "fix: round the rate on qa"
fixa="$(g rev-parse HEAD)"
prove fix/qa origin/qa
g switch -q -c fix/main origin/main
version 1.0.1 "Main rounding"
change cap.txt cap=9 "fix: cap the rate on main"
prove fix/main origin/main
g switch -q developer
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref "$fixa" --pull-request "$PR"
rc_is 0
side="$(side_of fix qa)"
has "pending: pull request $side -> qa"
squash "$side" qa
qa_squash="$(remote_sha qa)"
g fetch -q origin
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/main --pull-request "$PR"
rc_is 1
has "refused: the pull request $side -> qa merged is of an earlier publication"
has "fix $R --flow $F --plan $PASS --on qa --ref $fixa --pull-request $PR"
hasnt "--on main --ref $fixa"
same "$(refs)" "$before" "a refusal moved a ref"
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref "$fixa" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> qa"
has "tag v1.1.0-rc.2 ${qa_squash:0:7}"
has "closing check: passed"
same "$(remote_sha qa)" "$qa_squash" "qa"

# A repository with no remote, its flow "remote": null: fresh, then the remote dropped and the flow rewritten; $O,
# no longer named by the repository, keeps what fresh pushed ($OREFS), so a run that reached it would show; main gets
# 1.1.0 through qa, developer moves on, and fix/rate is a proven 1.1.1 fix built on main; the repository is on
# developer.
local_ready() {
  fresh "$1"
  g remote remove origin
  OREFS="$(git -C "$O" for-each-ref)"
  printf '{"remote": null, "branches": ["developer", "qa", "main"], "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}' >"$F"
  version 1.1.0 "Billing rates"
  change rates.txt rate=2
  prove developer qa
  run promote "$R" --flow "$F" --plan "$PASS" --to qa
  prove qa main
  run promote "$R" --flow "$F" --plan "$PASS" --to main
  change other.txt x "feat: developer moves on"
  g switch -q -c fix/rate main
  version 1.1.1 "Rate rounding"
  change rates.txt rate=2.5 "fix: round the rate"
  fix="$(g rev-parse HEAD)"
  prove fix/rate main
  g switch -q developer
}

CASE='local-fix-moves-main-and-tags-it'
local_ready local-fix
same "$(g rev-parse main)" "$(g rev-parse qa)" "main promoted"
same "$(g rev-parse 'v1.1.0^{commit}')" "$(g rev-parse main)" "the release tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$(g rev-parse qa)" "the candidate tag"
run status "$R" --flow "$F"
rc_is 0
has "remote: local"
has "way down: none"
main_before="$(g rev-parse main)"
dev_before="$(g rev-parse developer)"
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run
rc_is 0
has "branch main ${main_before:0:7}..${fix:0:7} (fix)"
has "branch developer ${dev_before:0:7}..merge (merge of qa)"
has "dry run: would publish 3 branches and 1 tag to local in one atomic push; nothing published"
same "$(refs)" "$before" "the dry run wrote"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --log "$D/run.log"
rc_is 0
has "fix main: ${fix:0:7}, version 1.1.1"
has "tag v1.1.1 ${fix:0:7}"
has "published: 3 branches and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "attention:"
same "$(g rev-parse main)" "$fix" "local main"
same "$(g rev-parse qa)" "$fix" "local qa"
same "$(g cat-file -t v1.1.1)" "tag" "an annotated tag"
same "$(g rev-parse 'v1.1.1^{commit}')" "$fix" "the tag"
if g merge-base --is-ancestor "$fix" developer && g merge-base --is-ancestor "$dev_before" developer; then ok; else bad "developer lacks the fix or its work"; fi
same "$(g log -1 --format=%s developer)" "Merge branch 'qa' into developer" "merge message"
same "$(cat "$R/rates.txt")" "rate=2.5" "the working tree of developer"
same "$(g status --porcelain)" "" "the working tree is clean"
same "$(g remote)" "" "a remote appeared"
same "$(git -C "$O" for-each-ref)" "$OREFS" "the old remote was written"
if grep -qF '"step": "pushed"' "$D/run.log" && grep -qF '"step": "tagged"' "$D/run.log"; then ok; else bad "steps not logged"; fi
run check "$R" --flow "$F" --branch "main=$fix" --tag "v1.1.1=$fix" --down
rc_is 0
has "closing check: passed"
run status "$R" --flow "$F"
has "branch main ${fix:0:7} v1.1.1"
has "way down: none"

CASE='local-refusals'
local_ready local-refused
printf 'rate=9\n' >"$R/billing.conf"
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "refused: developer is checked out in $R with changes not committed: nothing published"
has "M billing.conf"
same "$(refs)" "$before" "a refusal moved a ref"
g checkout -q -- billing.conf
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PASS"
rc_is 2
has '--pull-request needs a remote: the flow has "remote": null'
g switch -q -c fix/old qa~1
change rates.txt rate=0 "fix: built on an old qa"
g switch -q developer
prove fix/old qa~1
qa_before="$(g rev-parse qa)"
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/old
rc_is 1
has "is not built on local/qa"
has "git -C $R update-ref refs/heads/qa $(g rev-parse fix/old) $qa_before"
hasnt "push --force"
same "$(g rev-parse qa)" "$qa_before" "qa moved"

CASE='local-adopt-creates-the-branch'
local_ready local-adopt
g branch -q -D qa
main="$(g rev-parse main)"
run status "$R" --flow "$F"
rc_is 2
has "the remote local holds no branch qa"
run adopt "$R" --flow "$F" --branch qa --at main
rc_is 0
has "branch qa created at ${main:0:7}"
has "closing check: passed"
same "$(g rev-parse qa)" "$main" "local qa"
run adopt "$R" --flow "$F" --branch qa --at main
rc_is 0
has "branch qa present at ${main:0:7}"

CASE='local-follow-local-does-nothing-more'
local_ready local-follow
main_before="$(g rev-parse main)"
moves="$(g reflog show --format=%H refs/heads/main | wc -l | tr -d ' ')"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --follow-local
rc_is 0
has "published: 3 branches and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "attention:"
hasnt "local main"
hasnt "local qa"
hasnt "local developer"
hasnt "local tag"
same "$(g rev-parse main)" "$fix" "local main"
same "$(g rev-parse qa)" "$fix" "local qa"
same "$(g reflog show --format=%H refs/heads/main | wc -l | tr -d ' ')" "$((moves + 1))" "main moved more than once"
same "$(g status --porcelain)" "" "the working tree is clean"
# shellcheck disable=SC2001  # a pattern of seven digits
with="$(sed 's/[0-9a-f]\{7\}/<sha>/g' <<<"$OUT")"
local_ready local-follow-off
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
# shellcheck disable=SC2001  # a pattern of seven digits
same "$with" "$(sed 's/[0-9a-f]\{7\}/<sha>/g' <<<"$OUT")" "the output with --follow-local"

CASE='local-close-fast-forwards-the-branches-below'
fresh local-close
g remote remove origin
OREFS="$(git -C "$O" for-each-ref)"
printf '{"remote": null, "branches": ["developer", "qa", "main"], "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}' >"$F"
version 1.1.0 "Billing rates"
change rates.txt rate=2
prove developer qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa
g switch -q -c release qa
version 1.1.0 "Billing rates, released"
g add -A
g commit -qm "chore(release): v1.1.0"
vc="$(g rev-parse HEAD)"
prove "$vc" main
g switch -q developer
qa_before="$(g rev-parse qa)"
same "$(g rev-parse developer)" "$qa_before" "developer where qa is"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --dry-run
rc_is 0
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
has "dry run: would publish 3 branches and 1 tag to local in one atomic push; nothing published"
same "$(refs)" "$before" "a dry run wrote"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close --log "$D/run.log"
rc_is 0
has "branch qa ${qa_before:0:7}..${vc:0:7} (version commit on qa)"
has "branch developer ${qa_before:0:7}..${vc:0:7} (fast-forward to main)"
has "tag v1.1.0 ${vc:0:7}"
has "published: 3 branches and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "attention:"
same "$(g rev-parse developer)" "$vc" "local developer"
same "$(g rev-parse qa)" "$vc" "local qa"
same "$(g rev-parse main)" "$vc" "local main"
same "$(g rev-parse 'v1.1.0^{commit}')" "$vc" "the tag"
if grep -q '"step": "close"' "$D/run.log"; then ok; else bad "no close step in the log"; fi
if grep -qF "Billing rates, released" "$R/CHANGELOG.md"; then ok; else bad "the working tree of developer"; fi
same "$(g status --porcelain)" "" "the working tree is clean"
same "$(git -C "$O" for-each-ref)" "$OREFS" "the old remote was written"
before="$(refs)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$vc" --close
rc_is 0
has "already closed: every branch below main holds ${vc:0:7}"
same "$(refs)" "$before" "a second run moved a ref"

# A repository with no remote, as fresh "$1" leaves it, its flow "remote": null; developer gets a 1.1.0 commit proven
# against qa.
local_to_qa_ready() {
  fresh "$1"
  g remote remove origin
  printf '{"remote": null, "branches": ["developer", "qa", "main"], "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs"}' >"$F"
  version 1.1.0 "Billing rates"
  change rates.txt rate=2
  prove developer qa
}

# A reference-transaction hook of $R: once, right after git commits the move of refs/heads/$1 to a commit whose sha
# starts with $2, it runs git update-ref $3 $4, a ref moved by someone else between the read and the write.
meanwhile() {
  cat >"$R/.git/hooks/reference-transaction" <<HOOK
#!/bin/sh
test "\$1" = committed || exit 0
while read -r _old new ref; do
  case "\$ref \$new" in
  "refs/heads/$1 $2"*)
    test -e "$D/meanwhile" && exit 0
    : >"$D/meanwhile"
    git update-ref $3 $4
    ;;
  esac
done
exit 0
HOOK
  chmod +x "$R/.git/hooks/reference-transaction"
}

CASE='local-promote-moves-the-branch-then-creates-the-tag'
local_to_qa_ready local-promote
dev="$(g rev-parse developer)"
qa_before="$(g rev-parse qa)"
moves="$(g reflog show --format=%H refs/heads/qa | wc -l | tr -d ' ')"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 0
has "branch qa ${qa_before:0:7}..${dev:0:7}"
has "tag v1.1.0-rc.1 ${dev:0:7}"
has "published: 1 branch and 1 tag to local in one atomic push"
has "closing check: passed"
hasnt "refused:"
hasnt "attention:"
same "$(g rev-parse qa)" "$dev" "local qa"
same "$(g cat-file -t v1.1.0-rc.1)" "tag" "an annotated tag"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$dev" "the tag"
same "$(g reflog show --format=%H refs/heads/qa | wc -l | tr -d ' ')" "$((moves + 1))" "qa moved more than once"
same "$(g remote)" "" "a remote appeared"

# The tag of the publication made locally on another object between the read and the write: the tag's command fails,
# the branch moved before it is put back, nothing published.
CASE='local-a-tag-there-meanwhile-puts-the-branch-back'
local_to_qa_ready local-tag-meanwhile
dev="$(g rev-parse developer)"
qa_before="$(g rev-parse qa)"
main="$(g rev-parse main)"
meanwhile qa "$dev" refs/tags/v1.1.0-rc.1 "$main"
run promote "$R" --flow "$F" --plan "$PASS" --to qa
rc_is 1
has "refused: local rejected the push: nothing published (the push is atomic)"
has "refs/tags/v1.1.0-rc.1"
hasnt "left moved:"
hasnt "published:"
same "$(g rev-parse qa)" "$qa_before" "qa left moved"
same "$(g rev-parse 'v1.1.0-rc.1^{commit}')" "$main" "the tag made meanwhile"
if [ -e "$D/meanwhile" ]; then ok; else bad "the tag was not made meanwhile"; fi

# A branch moved between the read and the write, the last one the publication moves: its lease fails, every ref moved
# before it is put back, no tag made.
CASE='local-a-branch-moved-meanwhile-moves-nothing'
local_ready local-branch-meanwhile
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --dry-run
rc_is 0
order="$(sed -n 's/^branch \([a-z]*\) .*/\1/p' <<<"$OUT")"
first="$(head -n 1 <<<"$order")"
last="$(tail -n 1 <<<"$order")"
same "$(wc -l <<<"$order" | tr -d ' ')" "3" "the branches of the fix"
root="$(g rev-list --max-parents=0 HEAD)"
before="$(g for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags | grep -v "^refs/heads/$last ")"
first_new="$(sed -n "s/^branch $first [0-9a-f]*\.\.\([0-9a-f]*\).*/\1/p" <<<"$OUT")"
meanwhile "$first" "$first_new" "refs/heads/$last" "$root"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 1
has "refused: local rejected the push: nothing published (the push is atomic)"
has "refs/heads/$last"
hasnt "left moved:"
hasnt "published:"
same "$(g for-each-ref --format='%(refname) %(objectname)' refs/heads refs/tags | grep -v "^refs/heads/$last ")" "$before" \
  "a ref left moved"
same "$(g rev-parse "$last")" "$root" "the branch moved meanwhile"
if g rev-parse --verify --quiet refs/tags/v1.1.1 >/dev/null; then bad "the tag made"; else ok; fi
if [ -e "$D/meanwhile" ]; then ok; else bad "the branch was not moved meanwhile"; fi

# The flow file of the case with a descent template: the end of a way down is its annotated descent tag.
descent_flow() {
  cat >"$F" <<'JSON'
{"remote": "origin", "branches": ["developer", "qa", "main"],
 "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
 "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs", "descent": "down/{tag}"}
JSON
}
tag_text() { git -C "$O" cat-file tag "$1" | sed '1,/^$/d'; }

CASE='descent-usage'
fresh descent-usage
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 2
has 'regularize needs a descent template in the flow'
run down "$R" --flow "$F" --carries v1.0.0
rc_is 2
has '--carries needs a descent template in the flow'
descent_flow
run regularize "$R" --flow "$F" --upper main --lower developer
rc_is 2
has 'two adjacent branches of the chain'
run down "$R" --flow "$F" --carries down/v1.0.0
rc_is 2
has 'a descent tag is never a version'
run promote "$R" --flow "$F" --plan "$PASS" --to qa --carries v1.0.0
rc_is 2
has 'promote does not take --carries'
printf '{"remote": "origin", "branches": ["developer", "qa"], "tags": {}, "changelog": "CHANGELOG.md", "proofs": "refs/notes/p", "descent": "{tag}"}' >"$D/bad.json"
run status "$R" --flow "$D/bad.json"
rc_is 2
has 'descent must be a template with {tag} once'

# qa took a fix its way down held back; a person squashes it into developer by hand. Before the squash regularize is
# refused, nothing moved; after it status says the way down is pending, regularize makes the descent tag on developer's
# tip, status says none, and regularize again moves nothing.
CASE='descent-regularize-a-squash-made-by-hand'
fresh descent-regularize
descent_flow
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
fix="$(g rev-parse HEAD)"
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --hold-down
rc_is 0
has "tag v1.1.0-rc.2 ${fix:0:7}"
before="$(refs)"
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 1
has 'developer does not hold the changes of qa'
has 'rates.txt'
has 'nothing moved'
same "$(refs)" "$before" "refs changed"
squash qa developer
dev="$(remote_sha developer)"
g fetch -q origin
run status "$R" --flow "$F"
has "pending: qa holds 1 commit developer lacks"
has "way down: pending"
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 0
has "tag down/v1.1.0-rc.2 ${dev:0:7}"
has "regularized: down/v1.1.0-rc.2 on developer at ${dev:0:12}"
has "closing check: passed"
same "$(remote_sha 'down/v1.1.0-rc.2^{commit}')" "$dev" "the descent tag"
same "$(remote_sha developer)" "$dev" "developer moved"
OUT="$(tag_text down/v1.1.0-rc.2)"
has 'down/v1.1.0-rc.2: the way down of v1.1.0-rc.2 into developer, regularized (made outside the flow; its changes already in developer)'
run status "$R" --flow "$F"
has "way down: none"
before="$(refs)"
run regularize "$R" --flow "$F" --upper qa --lower developer
rc_is 0
has "regularized already: developer holds qa (${fix:0:12}); nothing moved"
same "$(refs)" "$before" "refs changed"

# A way down into developer leaves its descent tag in the same push; a later one (qa took a commit with a candidate of
# its own) carrying the same version, whose target holds that tag already, keeps it and makes none.
CASE='descent-down-tags-developer-and-keeps-it'
fresh descent-down
descent_flow
to_qa
g switch -q -c fix/qa origin/qa
change rates.txt rate=2.1 "fix: the candidate's rate"
fix="$(g rev-parse HEAD)"
prove fix/qa origin/qa
run fix "$R" --flow "$F" --plan "$PASS" --on qa --ref fix/qa --hold-down
rc_is 0
run down "$R" --flow "$F"
rc_is 0
has "branch developer"
has "tag down/v1.1.0-rc.2 ${fix:0:7}"
has "published: 1 branch and 1 tag to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha developer)" "$fix" "developer"
same "$(remote_sha 'down/v1.1.0-rc.2^{commit}')" "$fix" "the descent tag"
OUT="$(tag_text down/v1.1.0-rc.2)"
has 'down/v1.1.0-rc.2: the way down of v1.1.0-rc.2 into developer'
g switch -q -c hot origin/qa
change hot.txt y "fix: straight on qa"
g push -q origin HEAD:qa
hot="$(g rev-parse HEAD)"
run status "$R" --flow "$F"
has "way down: none"
git -C "$O" tag -a -m v1.1.0-rc.3 v1.1.0-rc.3 "$hot"
run status "$R" --flow "$F"
has "way down: pending"
run down "$R" --flow "$F" --carries v1.1.0-rc.2
rc_is 0
has "kept: down/v1.1.0-rc.2 on ${fix:0:12}, which developer holds now"
has "published: 1 branch and 0 tags"
same "$(remote_sha developer)" "$hot" "developer"
same "$(remote_sha 'down/v1.1.0-rc.2^{commit}')" "$fix" "the descent tag moved"

# The way down of a fix of main goes in the fix's own push, with the descent tag of the version it carries on the
# commit developer takes.
CASE='descent-fix-tags-its-own-way-down'
fresh descent-fix
descent_flow
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
change other.txt x "feat: developer moves on"
g push -q origin developer
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate
rc_is 0
has "tag v1.1.1 ${fix:0:7}"
has "published: 3 branches and 2 tags to origin in one atomic push"
has "closing check: passed"
dev="$(remote_sha developer)"
has "tag down/v1.1.1 ${dev:0:7}"
same "$(remote_sha 'down/v1.1.1^{commit}')" "$dev" "the descent tag"
OUT="$(tag_text down/v1.1.1)"
has 'down/v1.1.1: the way down of v1.1.1 into developer'
run status "$R" --flow "$F"
has "way down: none"

# A fix of main whose way down into a protected qa is merged by a squash: the rerun makes the descent tag on the commit
# qa took, brings it down to developer, and no way down is left.
CASE='descent-protected-qa-merged-by-a-squash'
fresh descent-pr
descent_flow
to_qa
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main
g switch -q -c fix/rate origin/main
version 1.1.1 "Rate rounding"
change rates.txt rate=2.5 "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --pull-request "$PR"
rc_is 0
has "protected: origin/qa (hook declined)"
same "$(remote_sha main)" "$fix" "main"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
side="$(side_of down qa)"
has "pending: pull request $side -> qa"
if remote_sha down/v1.1.1 >/dev/null; then bad "tagged"; else ok; fi
squash "$side" qa
qa="$(remote_sha qa)"
run down "$R" --flow "$F" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> qa"
has "tag down/v1.1.1 ${qa:0:7}"
has "closing check: passed"
same "$(remote_sha 'down/v1.1.1^{commit}')" "$qa" "the descent tag"
same "$(remote_sha developer)" "$qa" "developer"
same "$(remote_sha main)" "$fix" "main"
OUT="$(tag_text down/v1.1.1)"
has 'down/v1.1.1: the way down of v1.1.1 into qa, its pull request merged by a squash'
run status "$R" --flow "$F"
has "way down: none"

# A promotion to a protected main merged by a squash, with a descent template: the same promote --close run again after
# the merge tags main, closes qa onto the final (a close commit: its tip and the final) and developer onto qa's new
# tip (a fast-forward: developer was where qa was), makes no descent tag, and leaves no way down. The dry run before it
# prints the same branch lines.
CASE='descent-promotion-squashed-settled-by-the-close'
fresh descent-close
descent_flow
to_qa
qa="$(remote_sha qa)"
prove origin/qa origin/main
protect main
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --pull-request "$PR"
rc_is 0
has "pending: pull request promote-main/v1.1.0 -> main"
squash promote-main/v1.1.0 main
final="$(remote_sha main)"
g fetch -q origin
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --pull-request "$PR" --dry-run
rc_is 0
dry="$(grep '^branch ' <<<"$OUT")"
has "branch qa ${qa:0:7}..merge (merge of main)"
has "branch developer ${qa:0:7}..merge (fast-forward to main)"
run promote "$R" --flow "$F" --plan "$PASS" --to main --close --pull-request "$PR"
rc_is 0
has "merged: pull request promote-main/v1.1.0 -> main (${final:0:7})"
has "tag v1.1.0 ${final:0:7}"
has "(merge of main)"
hasnt "down/"
has "closing check: passed"
same "$(grep '^branch ' <<<"$OUT" | sed 's/\.\.[0-9a-f]* /..merge /')" "$dry" "the dry run's branch lines"
same "$(remote_sha 'v1.1.0^{commit}')" "$final" "the tag"
same "$(git -C "$O" rev-list --no-walk --parents qa | cut -d' ' -f2-)" "$qa $final" "the close commit of qa"
same "$(remote_sha developer)" "$(remote_sha qa)" "developer onto qa's close commit"
same "$(git -C "$O" tag -l 'down/*')" "" "a descent tag"
run status "$R" --flow "$F"
has "way down: none"

# --down-program: billing-api with main at v1.4.6 and qa at v1.4.7-rc.2 above developer, developer moved on, and a fix
# of main (fix/rate, $fix) proven; $P the down program: qa gets v1.4.8-rc.1 with its message, developer a tree whose
# changelog's top title is "## 1.4.8 (on developer)" (with $D/fail-developer, it fails); each call in $D/down.calls.
# With $D/count-calls, qa's candidate is numbered by the calls so far (a program that answers differently each time).
# $2 descent: the flow with a descent template.
down_case() {
  fresh "$1"
  if [ "${2:-}" = descent ]; then descent_flow; fi
  version 1.4.6 "Rates"
  change rates.txt rate=2
  g push -q origin developer
  prove developer origin/qa
  run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.4.6-rc.1
  prove origin/qa origin/main
  run promote "$R" --flow "$F" --plan "$PASS" --to main --tag v1.4.6
  version 1.4.7 "Discounts"
  change discount.txt d=1
  g push -q origin developer
  prove developer origin/qa
  run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.4.7-rc.2
  change other.txt x "feat: developer moves on"
  g push -q origin developer
  g switch -q -c fix/rate origin/main
  change fix.txt round "fix: round the rate"
  fix="$(g rev-parse HEAD)"
  prove fix/rate origin/main
  qa_before="$(remote_sha qa)"
  dev_before="$(remote_sha developer)"
  P="$D/down-program.sh"
  cat >"$P" <<'EOF'
#!/bin/sh
here="$(dirname "$0")"
echo "$*" >>"$here/down.calls"
repo=
branch=
commit=
while [ $# -gt 0 ]; do
  case "$1" in
  --repo) repo="$2" ;;
  --branch) branch="$2" ;;
  --commit) commit="$2" ;;
  esac
  shift 2
done
case "$branch" in
qa)
  n=1
  if [ -e "$here/count-calls" ]; then n="$(wc -l <"$here/down.calls" | tr -d ' ')"; fi
  echo "{\"tags\": [{\"name\": \"v1.4.8-rc.$n\", \"message\": \"v1.4.8-rc.$n: includes the fix v1.4.7\"}],"
  echo " \"tree\": null, \"say\": [\"qa takes v1.4.8-rc.$n\"]}"
  ;;
developer)
  if [ -e "$here/fail-developer" ]; then
    echo "acme: the changelog of developer cannot be read" >&2
    exit 3
  fi
  blob="$(printf '# Changelog\n\n## 1.4.8 (on developer)\n' | git -C "$repo" hash-object -w --stdin)"
  tree="$({
    git -C "$repo" ls-tree "$commit" | grep -v "	CHANGELOG.md\$"
    printf '100644 blob %s\tCHANGELOG.md\n' "$blob"
  } | git -C "$repo" mktree)"
  echo "{\"tags\": [], \"tree\": \"$tree\", \"say\": [\"developer: the title of 1.4.8\"]}"
  ;;
*) echo '{}' ;;
esac
EOF
  chmod +x "$P"
}
down_calls() { cat "$D/down.calls" 2>/dev/null; }

# One atomic push carries main with v1.4.7, qa's merge of main with the program's v1.4.8-rc.1 and developer's merge of
# qa with the program's tree, and down/v1.4.8-rc.1 on developer; the program saw what each step carries.
CASE='down-program-fix-gives-each-step-its-version'
down_case down-program-fix descent
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
has "qa takes v1.4.8-rc.1"
has "developer: the title of 1.4.8"
has "(merge of main)"
has "(merge of qa, its version decided)"
has "tag v1.4.7 ${fix:0:7}"
has "published: 3 branches and 3 tags to origin in one atomic push"
has "closing check: passed"
qa="$(remote_sha qa)"
dev="$(remote_sha developer)"
has "tag v1.4.8-rc.1 ${qa:0:7}"
has "tag down/v1.4.8-rc.1 ${dev:0:7}"
same "$(remote_sha main)" "$fix" "main"
same "$(remote_sha 'v1.4.7^{commit}')" "$fix" "the fix's tag"
same "$(git -C "$O" rev-list --no-walk --parents qa | cut -d' ' -f2-)" "$qa_before $fix" "qa's merge"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$qa" "qa's tag"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "qa's tag message"
same "$(git -C "$O" rev-list --no-walk --parents developer | cut -d' ' -f2-)" "$dev_before $qa" "developer's merge"
same "$(git -C "$O" log -1 --format=%s developer)" "Merge branch 'qa' into developer" "developer's merge message"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (on developer)" "developer's changelog title"
same "$(git -C "$O" show developer:fix.txt)" "round" "developer holds the fix"
same "$(remote_sha 'down/v1.4.8-rc.1^{commit}')" "$dev" "the descent tag"
same "$(git -C "$O" tag -l 'down/*')" "down/v1.4.8-rc.1" "the descent tags"
OUT="$(down_calls)"
has "--repo $R --branch qa --commit $qa --carries v1.4.7"
has "--repo $R --branch developer --commit "
has " --carries v1.4.8-rc.1"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 2 "the program's calls"
run status "$R" --flow "$F"
has "way down: none"

# The program fails for developer: refused with its first line of stderr, nothing pushed.
CASE='down-program-failing-refuses-nothing-pushed'
down_case down-program-fail descent
touch "$D/fail-developer"
before="$(git -C "$O" for-each-ref)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 1
has "refused: the version of developer on the way down could not be decided: acme: the changelog of developer cannot be read"
hasnt "published:"
same "$(git -C "$O" for-each-ref)" "$before" "the remote changed"
same "$(remote_sha main)" "$(g rev-parse 'v1.4.6^{commit}')" "main moved"
same "$(remote_sha qa)" "$qa_before" "qa moved"
same "$(remote_sha developer)" "$dev_before" "developer moved"

# down --into qa --ref <a resolved merge>: the resolved step takes the program's tag, carrying the newest version tag
# of main's series; developer goes on with its tree.
CASE='down-program-down-into-qa-tags-the-resolved-step'
down_case down-program-into
g push -q origin fix/rate:main
g switch -q --detach origin/qa
g merge -q --no-edit origin/main
resolved="$(g rev-parse HEAD)"
prove "$resolved" origin/qa
run down "$R" --flow "$F" --into qa --ref "$resolved" --plan "$PASS" --down-program "$P"
rc_is 0
has "(merge of main, resolved)"
has "tag v1.4.8-rc.1 ${resolved:0:7}"
has "(merge of qa, its version decided)"
has "closing check: passed"
same "$(remote_sha qa)" "$resolved" "qa"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$resolved" "the resolved step's tag"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "its message"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (on developer)" "developer's changelog title"
OUT="$(down_calls)"
has "--repo $R --branch qa --commit $resolved --carries v1.4.6"
has " --carries v1.4.8-rc.1"

# The dry run of the first case says the same branch and tag lines, the tags' messages among them, and pushes nothing.
CASE='down-program-dry-run-says-the-same'
down_case down-program-dry descent
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --dry-run
rc_is 0
has "qa takes v1.4.8-rc.1"
has "branch qa ${qa_before:0:7}..merge (merge of main)"
has "branch developer ${dev_before:0:7}..version (merge of qa, its version decided)"
has "would tag v1.4.7 ${fix:0:12}: v1.4.7"
has ": v1.4.8-rc.1: includes the fix v1.4.7"
has ": down/v1.4.8-rc.1: the way down of v1.4.8-rc.1 into developer"
has "dry run: would publish 3 branches and 3 tags to origin in one atomic push; nothing published"
same "$(refs)" "$before" "a dry run wrote"
if grep -qE '^would tag v1\.4\.8-rc\.1 [0-9a-f]{12}: v1\.4\.8-rc\.1: includes the fix v1\.4\.7$' <<<"$OUT"; then ok; else
  bad "the dry run's line of v1.4.8-rc.1"
fi
mask() { grep -E '^(branch|tag) ' | sed -E 's/\.\.[0-9a-z]+ /..X /; s/^(tag [^ ]+) [0-9a-f]+/\1 X/'; }
dry="$(mask <<<"$OUT")"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
same "$(mask <<<"$OUT")" "$dry" "the dry run's branch and tag lines"

# Without --down-program the same fix goes down as before: git's merges, the descent tag of the fix's own version.
CASE='down-program-left-out-as-before'
down_case down-program-none descent
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7
rc_is 0
hasnt "its version decided"
hasnt "v1.4.8"
has "published: 3 branches and 2 tags to origin in one atomic push"
dev="$(remote_sha developer)"
same "$(remote_sha 'down/v1.4.7^{commit}')" "$dev" "the descent tag"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.7" "developer's changelog"
same "$(down_calls)" "" "the program ran"

# A protected qa: its step goes by pull request with the program's tag in the side branch's name; after the merge (a
# merge commit), the rerun tags v1.4.8-rc.1 on the commit qa took, asks the program nothing for qa, and developer's
# step carries it. The same with a squash merge of the pull request.
# --carries by series: qa's candidate made in both series by the program, developer gets one descent tag per series
# carried, all in the fix's one push.
CASE='descent-carries-two-series'
down_case descent-two-series descent
cat >"$P" <<'EOF'
#!/bin/sh
branch=
while [ $# -gt 0 ]; do
  case "$1" in --branch) branch="$2" ;; esac
  shift 2
done
case "$branch" in
qa)
  echo '{"tags": [{"name": "v1.4.8-rc.1", "message": "v1.4.8-rc.1"}, {"name": "vm1.0.0-rc.1", "message": "vm1.0.0-rc.1"}]}'
  ;;
*) echo '{}' ;;
esac
EOF
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --carries vm --carries v
rc_is 0
dev="$(remote_sha developer)"
has "tag down/vm1.0.0-rc.1 ${dev:0:7}"
has "tag down/v1.4.8-rc.1 ${dev:0:7}"
has "published: 3 branches and 5 tags to origin in one atomic push"
has "closing check: passed"
same "$(remote_sha 'down/vm1.0.0-rc.1^{commit}')" "$dev" "the descent tag of vm"
same "$(remote_sha 'down/v1.4.8-rc.1^{commit}')" "$dev" "the descent tag of v"
run status "$R" --flow "$F"
has "way down: none"

# qa's step made again by the program (a new changelog section) and developer at qa's old tip: developer takes qa's
# new commit as it is, no commit of its own on top.
CASE='down-program-fast-forward-takes-the-rewritten-commit'
fresh down-program-rewritten
version 1.4.6 "Rates"
change rates.txt rate=2
g push -q origin developer
prove developer origin/qa
run promote "$R" --flow "$F" --plan "$PASS" --to qa --tag v1.4.6-rc.1
prove origin/qa origin/main
run promote "$R" --flow "$F" --plan "$PASS" --to main --tag v1.4.6
g switch -q -c fix/rate origin/main
change fix.txt round "fix: round the rate"
fix="$(g rev-parse HEAD)"
prove fix/rate origin/main
qa_before="$(remote_sha qa)"
same "$(remote_sha developer)" "$qa_before" "developer at qa's tip"
P="$D/down-program.sh"
cat >"$P" <<'EOF'
#!/bin/sh
repo=
branch=
commit=
while [ $# -gt 0 ]; do
  case "$1" in
  --repo) repo="$2" ;;
  --branch) branch="$2" ;;
  --commit) commit="$2" ;;
  esac
  shift 2
done
case "$branch" in
qa) title='## 1.4.8 (the section of qa)' ;;
developer) title='## unchanged (on developer)' ;;
*) echo '{}'; exit 0 ;;
esac
blob="$(printf '# Changelog\n\n%s\n' "$title" | git -C "$repo" hash-object -w --stdin)"
tree="$({
  git -C "$repo" ls-tree "$commit" | grep -v "	CHANGELOG.md\$"
  printf '100644 blob %s\tCHANGELOG.md\n' "$blob"
} | git -C "$repo" mktree)"
echo "{\"tree\": \"$tree\", \"say\": [\"$branch: $title\"]}"
EOF
chmod +x "$P"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
has "qa: ## 1.4.8 (the section of qa)"
hasnt "unchanged (on developer)"
has "closing check: passed"
qa="$(remote_sha qa)"
same "$(remote_sha developer)" "$qa" "developer at qa's new commit"
same "$(git -C "$O" rev-parse "$qa^")" "$fix" "qa's commit on the fix"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (the section of qa)" "developer's changelog"

CASE='down-program-pull-request-keeps-the-step-version'
down_case down-program-pr descent
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --pull-request "$PR"
rc_is 0
has "protected: origin/qa (hook declined)"
same "$(remote_sha main)" "$fix" "main"
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
side="$(side_of down qa)"
same "$side" "down-qa/v1.4.8-rc.1" "the side branch"
has "pending: pull request $side -> qa"
if remote_sha v1.4.8-rc.1 >/dev/null; then bad "tagged"; else ok; fi
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 4 "the program's calls"
merge_pr="$(git -C "$O" commit-tree "$side^{tree}" -p qa -p "$side" -m "Merge pull request $side")"
git -C "$O" update-ref refs/heads/qa "$merge_pr"
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
has "merged: pull request $side -> qa (${merge_pr:0:7})"
has "tag v1.4.8-rc.1 ${merge_pr:0:7}"
has "deleted: side branch $side"
has "closing check: passed"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$merge_pr" "the tag on the commit qa took"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "its message"
same "$(remote_sha 'down/v1.4.8-rc.1^{commit}')" "$(remote_sha developer)" "the descent tag"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 5 "the program's calls"
same "$(tail -n 1 "$D/down.calls" | sed 's/.* --carries //')" "v1.4.8-rc.1" "developer carries"
same "$(find "$R/.git/publication-pending" -type f 2>/dev/null | wc -l | tr -d ' ')" 0 "answers left"
down_case down-program-pr-squash descent
protect qa
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P" --pull-request "$PR"
rc_is 0
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
side="$(side_of down qa)"
squash "$side" qa
squashed="$(remote_sha qa)"
run down "$R" --flow "$F" --down-program "$P" --pull-request "$PR"
rc_is 0
has "tag v1.4.8-rc.1 ${squashed:0:7}"
has "closing check: passed"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$squashed" "the tag on the squash commit"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 5 "the program's calls"
same "$(tail -n 1 "$D/down.calls" | sed 's/.* --carries //')" "v1.4.8-rc.1" "developer carries"

# A remote that takes no atomic push stops the fix after its branches; the rerun takes the program's answers from the
# record (the program would now name another candidate) and pushes the recorded tags.
CASE='down-program-halfway-rerun-takes-the-recorded-answers'
down_case down-program-halfway
no_atomic
touch "$D/count-calls" "$D/no-tags"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 1
has "the publication stopped after 3 of 5 refs"
qa="$(remote_sha qa)"
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 2 "the program's calls"
rm -f "$D/no-tags"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref fix/rate --tag v1.4.7 --down-program "$P"
rc_is 0
has "resume: the publication to origin left halfway"
has "qa takes v1.4.8-rc.1"
has "pushed refs/tags/v1.4.8-rc.1 ${qa:0:7}: checked on origin"
has "closing check: passed"
same "$(remote_sha 'v1.4.8-rc.1^{commit}')" "$qa" "the recorded tag"
same "$(tag_text v1.4.8-rc.1)" "v1.4.8-rc.1: includes the fix v1.4.7" "its message"
if remote_sha v1.4.8-rc.3 >/dev/null; then bad "a new answer was used"; else ok; fi
same "$(wc -l <"$D/down.calls" | tr -d ' ')" 2 "the program ran again"
same "$(git -C "$O" show developer:CHANGELOG.md | sed -n 3p)" "## 1.4.8 (on developer)" "developer's changelog title"
same "$(records_left)" 0 "record left"

# fix --branch: main at 1.1.0 with qa and developer on it; the work branch fix-main/total-cents holds the fix 1.1.1,
# proven against main, on the remote too.
WORK_BRANCH='fix-main/total-cents'
branch_case() {
  fresh "$1"
  to_qa
  prove origin/qa origin/main
  run promote "$R" --flow "$F" --plan "$PASS" --to main
  g switch -q -c "$WORK_BRANCH" origin/main
  version 1.1.1 "Total in cents"
  change total.txt cents "fix: the total in cents"
  fix="$(g rev-parse HEAD)"
  g push -q origin "$WORK_BRANCH"
  prove "$WORK_BRANCH" origin/main
}

CASE='fix-branch-deletes-the-work-branch'
branch_case fix-branch-deletes
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH" --log "$D/fix.log"
rc_is 0
has "fix main: ${fix:0:7}, version 1.1.1"
has "deleted: work branch $WORK_BRANCH"
has "published: 3 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
hasnt "attention:"
same "$(remote_sha main)" "$fix" "main"
if remote_sha "refs/heads/$WORK_BRANCH" >/dev/null; then bad "the work branch is on the remote"; else ok; fi
if grep -q '"branch": "fix-main/total-cents".*"step": "deleted"' "$D/fix.log"; then ok; else bad "no deleted step"; fi

CASE='fix-branch-already-gone-is-no-error'
branch_case fix-branch-gone
g push -q origin --delete "$WORK_BRANCH"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH"
rc_is 0
has "already gone from the remote: $WORK_BRANCH"
has "published: 3 branches and 1 tag to origin in one atomic push"
has "closing check: passed"
hasnt "deleted: work branch"
hasnt "attention:"
same "$(remote_sha main)" "$fix" "main"

CASE='fix-branch-refuses-a-branch-of-the-flow-or-a-tag'
branch_case fix-branch-refused
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch main
rc_is 2
has "--branch main: a branch of the flow, never deleted"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch v1.1.0
rc_is 2
has "--branch v1.1.0: a tag, not a work branch"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH" --branch other
rc_is 2
has "fix takes one --branch <work branch>"
hasnt "published:"
same "$(refs)" "$before" "refs changed"

CASE='fix-branch-dry-run-deletes-nothing'
branch_case fix-branch-dry-run
before="$(refs)"
run fix "$R" --flow "$F" --plan "$PASS" --on main --ref "$WORK_BRANCH" --branch "$WORK_BRANCH" --dry-run
rc_is 0
has "would delete: work branch $WORK_BRANCH"
has "dry run: would publish 3 branches and 1 tag"
hasnt "deleted: work branch"
same "$(remote_sha "refs/heads/$WORK_BRANCH")" "$fix" "the work branch"
same "$(refs)" "$before" "refs changed"

echo "passed: $passes  failed: $fails"
[ "$fails" -eq 0 ]

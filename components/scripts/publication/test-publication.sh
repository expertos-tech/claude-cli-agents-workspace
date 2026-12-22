#!/usr/bin/env bash
# Scenarios of publication.py on throwaway repositories (billing-api) with a throwaway bare remote: each builds a
# repository with developer, qa and main on its remote, a changelog and two plans (one passes, one fails), runs the
# script and checks what it printed, its exit code, and what the remote and the repository hold after it.
# Everything it writes stays in ./tmp/ of the product (the folder above ./publication/): its repositories, and the
# temporary folders of the tool, through TMPDIR. It removes its folder there when it ends.
# Usage: bash publication/test-publication.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/publication.py"
TMP_ROOT="$(cd "$HERE/.." && pwd)/tmp"
mkdir -p "$TMP_ROOT" || exit 2
WORK="$(mktemp -d "$TMP_ROOT/test-publication.XXXXXX")" || exit 2
trap 'rm -rf "$WORK"' EXIT
export TMPDIR="$WORK/tmp"
mkdir -p "$TMPDIR"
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

# A fresh case: a bare remote $O and a repository $R with developer, qa and main at one commit whose changelog says
# 1.0.0, the flow file $F, the plans $PASS and $FAIL; the repository is on developer.
fresh() {
  D="$WORK/$1"
  R="$D/billing-api"
  O="$D/billing-api.git"
  F="$D/flow.json"
  PASS="$D/plan-pass.sh"
  FAIL="$D/plan-fail.sh"
  mkdir -p "$D"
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

CASE=usage-errors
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

CASE=status-reads-the-remote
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

CASE=prove-records-pass-and-fail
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

CASE=prove-dry-run-records-nothing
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

CASE=promote-refused-without-a-recorded-pass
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

CASE=promote-qa-dry-run-publishes-nothing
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

CASE=promote-qa-then-main-with-tags
fresh promote
to_qa
rc_is 0
dev="$(g rev-parse HEAD)"
has "branch qa "
has "tag v1.1.0-rc.1 ${dev:0:7}"
has "published: 1 branch and 1 tag to origin in one atomic push"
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

CASE=changelog-unreleased-or-missing-version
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

CASE=atomic-a-rejected-tag-moves-no-branch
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

CASE=no-atomic-remote-the-branch-first-then-the-tag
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

CASE=no-atomic-a-stop-after-the-branch-then-a-rerun-pushes-the-tag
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

CASE=no-atomic-a-tag-at-another-sha-stops-the-rerun-nothing-moved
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

CASE=no-atomic-a-fix-and-its-way-down-the-branches-first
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

CASE=fix-main-and-its-way-down-in-one-push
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

CASE=fix-main-needs-a-new-version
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

CASE=fix-qa-takes-the-next-candidate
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

CASE=fix-not-built-on-the-tip-needs-the-person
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

CASE=way-down-conflict-refuses-the-next-fix-until-resolved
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

CASE=down-brings-a-branch-pushed-from-elsewhere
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

echo "passed: $passes  failed: $fails"
[ "$fails" -eq 0 ]

# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: help, usage errors, status, prove and promote with their tags.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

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

# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: a ref carrying another branch's work, the caller's tags, --hold-down, the merge drivers.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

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

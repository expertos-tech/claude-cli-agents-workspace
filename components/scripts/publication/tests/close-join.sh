# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: promote --close, the join of a first production, a close by pull request.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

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

CASE='close-commit-takes-the-fixes-of-the-version-commit'
production_ready close-fixes
change later.txt l "feat: developer moves on"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q release
printf 'rate=9\n' >"$R/rates.txt"
printf '\n- The rate is rounded.\n' >>"$R/CHANGELOG.md"
g add -A
g commit -qm "fix: the rate"
last="$(g rev-parse HEAD)"
prove "$last" origin/main
g switch -q developer
CP="$D/close-tree.sh"
printf '#!/bin/sh\ngit -C "$1" rev-parse "$2^{tree}"\n' >"$CP"
chmod +x "$CP"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$last" --close --close-program "$CP"
rc_is 0
has "closing check: passed"
dev="$(remote_sha developer)"
same "$(git -C "$O" rev-parse "$dev^1") $(git -C "$O" rev-parse "$dev^2")" "$dev_before $last" "the close's parents"
same "$(git -C "$O" show "$dev:rates.txt")" "rate=9" "the fix in developer"
same "$(git -C "$O" show "$dev:later.txt")" "l" "developer's work kept"
same "$(git -C "$O" rev-parse "$dev:CHANGELOG.md")" "$(git -C "$O" rev-parse "$dev_before:CHANGELOG.md")" \
  "the changelog left to the program"

CASE='close-commit-fixes-reach-qa-ahead'
past_version close-fixes-past
g switch -q --detach "$vc"
change rates.txt rate=9 "fix: the rate"
last="$(g rev-parse HEAD)"
g switch -q developer
prove "$last" origin/main
CP="$D/close-tree.sh"
printf '#!/bin/sh\ngit -C "$1" rev-parse "$2^{tree}"\n' >"$CP"
chmod +x "$CP"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$last" --close --close-program "$CP"
rc_is 0
has "closing check: passed"
for name in qa developer; do same "$(git -C "$O" show "$name:rates.txt")" "rate=9" "the fix in $name"; done

CASE='close-commit-a-fix-that-conflicts-waits-for-a-person'
production_ready close-fixes-conflict
change rates.txt rate=5 "feat: developer moves the rate"
g push -q origin developer
dev_before="$(remote_sha developer)"
g switch -q release
change rates.txt rate=9 "fix: the rate"
last="$(g rev-parse HEAD)"
prove "$last" origin/main
g switch -q developer
CP="$D/close-tree.sh"
printf '#!/bin/sh\ngit -C "$1" rev-parse "$2^{tree}"\n' >"$CP"
chmod +x "$CP"
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$last" --close --close-program "$CP"
rc_is 1
has "pending: developer cannot take main (${last:0:7}) without a person: conflict in rates.txt"
has "next: the close of developer waits for a person"
same "$(remote_sha main)" "$last" "main"
same "$(remote_sha developer)" "$dev_before" "developer moved"

CASE='close-commit-fixes-of-a-main-merged-by-a-squash'
production_ready close-fixes-squash
change later.txt l "feat: developer moves on"
g push -q origin developer
g switch -q release
change rates.txt rate=9 "fix: the rate"
last="$(g rev-parse HEAD)"
prove "$last" origin/main
g switch -q developer
CP="$D/close-tree.sh"
printf '#!/bin/sh\ngit -C "$1" rev-parse "$2^{tree}"\n' >"$CP"
chmod +x "$CP"
protect main
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$last" --close --close-program "$CP" --pull-request "$PR"
rc_is 0
squash promote-main/v1.1.0 main
g fetch -q origin
run promote "$R" --flow "$F" --plan "$PASS" --to main --ref "$last" --close --close-program "$CP" --pull-request "$PR"
rc_is 0
has "closing check: passed"
for name in qa developer; do same "$(git -C "$O" show "$name:rates.txt")" "rate=9" "the fix in $name"; done
same "$(git -C "$O" show developer:later.txt)" "l" "developer's work kept"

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

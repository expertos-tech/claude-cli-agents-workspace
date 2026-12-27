# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The cases of test-publication.sh: the person's order.
# Sourced by ../test-publication.sh after helpers.sh, in its order: its globals, its helpers and its counts are
# the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose (SC2016).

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

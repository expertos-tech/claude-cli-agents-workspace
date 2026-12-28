# shellcheck shell=bash disable=SC2016,SC2034,SC2154
# The helpers of test-publication.sh and of its cases (tests/*.sh): the checks and their counts, the run of the
# tool, the world of each case and what builds it. Sourced by ../test-publication.sh after its setup: the
# globals they read and write are the runner's (SC2034, SC2154); the single quotes keep literal $ on purpose
# (SC2016).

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
  OUT="$(python3 -I -B "$TOOL" "$@" 2>&1)"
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

# past_candidate, then the version commit of 1.1.0 made on the candidate $rc, off qa's history: $vc, proven.
past_version() {
  past_candidate "$1"
  g switch -q --detach "$rc"
  change version.txt 1.1.0 "chore(release): v1.1.0"
  vc="$(g rev-parse HEAD)"
  g switch -q developer
  prove "$vc" origin/main
}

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

# A remote whose pre-receive hook declines every push that touches main: git rejects every ref of the atomic push, the
# tag too, with one same reason, main named only in a "remote:" line. protect sets $PR and $CALLS, then the update
# hook is removed.
decline_main() {
  protect main
  rm -f "$O/hooks/update"
  printf '#!/bin/sh\nwhile read -r old new ref; do case "$ref" in refs/heads/main) echo "acme: main is protected"; exit 1;; esac; done\nexit 0\n' >"$O/hooks/pre-receive"
  chmod +x "$O/hooks/pre-receive"
}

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

# The flow file of the case with a descent template: the end of a way down is its annotated descent tag.
descent_flow() {
  cat >"$F" <<'JSON'
{"remote": "origin", "branches": ["developer", "qa", "main"],
 "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
 "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs", "descent": "down/{tag}"}
JSON
}

tag_text() { git -C "$O" cat-file tag "$1" | sed '1,/^$/d'; }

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

mask() { grep -E '^(branch|tag) ' | sed -E 's/\.\.[0-9a-z]+ /..X /; s/^(tag [^ ]+) [0-9a-f]+/\1 X/'; }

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

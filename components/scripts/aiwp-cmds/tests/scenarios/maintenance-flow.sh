# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, maintenance side: the git flow of the root (promote, bugfix, down, migration
# and their usage). A fragment whose way to run is that of maintenance.sh (fixture, flow_fixture, run, has, hasnt,
# rc_is, eq, check of tests/test-caw-work.sh). Each one writes the command lines of today and asserts what the command
# does today; the parity compares the rest.
# SC2319, SC2329, SC2154, SC2034: as in maintenance.sh.
# shellcheck disable=SC2319,SC2329,SC2154,SC2034

# The option of the retired company-terms validation, which today's commands still take; spelled in parts, since
# no file of the new command holds its name (AC-11 of aiwp-cmds-unified).
s_f_retired="--accept-""terms"

# Asserts a refusal: any exit but 0 (the code of each command is compared by the parity).
s_f_refused() {
  [ "$RC" -ne 0 ]
  check "refused" $?
}

# The refs of the remote, one line each: what a refusal must leave as it was.
s_f_refs() {
  git -C "$REMOTE" for-each-ref --format='%(refname) %(objectname)'
}

# S-349 (I-600, I-601, I-603, I-751, I-826, I-1417): the usage with no argument (exit 2), --help and the help of
# promote (exit 0), promote help or with no target (exit 2).
test_s_349() {
  fixture
  run
  rc_is 2
  run --help
  rc_is 0
  has "promote qa|main --open"
  run promote --help
  rc_is 0
  run promote -h
  rc_is 0
  run promote help
  rc_is 2
  has "usage: promote qa|main --open | promote qa|main <work> <sha> [$s_f_retired]"
  run promote
  rc_is 2
}

# S-350 (I-602, I-608, I-614, I-615, I-671, I-672, I-676, I-677): promote with a target that is none, an unknown
# option, a work with no <sha>, --open with a word more, and main with --major: each a usage error, exit 2, nothing
# moved.
test_s_350() {
  flow_fixture
  local refs
  refs="$(s_f_refs)"
  run promote prod
  rc_is 2
  run promote qa --x
  rc_is 2
  run promote qa "$TODAY-promote-qa"
  rc_is 2
  has "usage: promote qa --open | promote qa <work> <sha> [$s_f_retired]"
  run promote qa --open x
  rc_is 2
  run promote main --major x
  rc_is 2
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-377 (I-829 to I-831, I-840, I-849, I-850, I-896, I-1280): bugfix with no word, one word or --version and a word
# more (exit 2), its help (exit 0), and the forms of the product's subcommands, whose first word is no work (exit 2).
test_s_377() {
  flow_fixture
  run bugfix
  rc_is 2
  has "usage: bugfix <work> --version | bugfix <work> <tag>... [$s_f_retired]"
  run bugfix x
  rc_is 2
  run bugfix 2026-12-05-login-null
  rc_is 2
  run bugfix 2026-12-05-login-null --version x
  rc_is 2
  run bugfix --help
  rc_is 0
  run bugfix -h
  rc_is 0
  run bugfix plan 2026-12-05-login-null 2026-12-05-login-null
  rc_is 2
  run bugfix publish 2026-12-05-login-null --x
  rc_is 2
}

# S-379 (I-917, I-918, I-1432): under the owner's /caw-bugfix --merge, down --help (exit 0), down with no work, with a
# word more and with a name that is no work (exit 2), and down of a work with no fix, with the option that keeps a
# company term (refused).
test_s_379() {
  flow_fixture
  order bugfix merge
  run down --help
  rc_is 0
  run down
  rc_is 2
  has "usage: down <work> [$s_f_retired]"
  run down 2026-12-05-login-null x
  rc_is 2
  run down not-a-work
  rc_is 2
  run down 2026-12-05-login-null "$s_f_retired"
  s_f_refused
}

# S-380 (I-832, I-834 to I-837, I-861): under the owner's /caw-bugfix --merge, the publication of a fix whose work is no
# name (exit 2), has no clone, or is a work of feat/ (exit 1): nothing moved.
test_s_380() {
  flow_fixture
  order bugfix merge
  local refs
  run bugfix not-a-work v0.1.1
  rc_is 2
  has "<work> must be <yyyy-mm-dd>-<kebab-slug>: not-a-work"
  run bugfix 2026-12-05-nothing v0.1.1
  rc_is 1
  has "not found: .work/clones/2026-12-05-nothing"
  run open feat/sample
  rc_is 0
  refs="$(s_f_refs)"
  run bugfix "$TODAY-sample" v0.1.1
  rc_is 1
  has "feat/sample is no fix of qa or main (fix-qa/<slug>, fix-main/<slug>): /caw-merge takes it"
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-392 (I-976 to I-978, I-980, I-983, I-985, I-1292): migration --help (exit 0), with no subcommand and with a work
# that is no name (exit 2), create of a work with no fix clone (exit 1), then a fix opened and the writer gone (exit
# 1).
test_s_392() {
  flow_fixture
  run migration --help
  rc_is 0
  run migration 2026-12-05-login-null
  rc_is 2
  run migration not-a-work create
  rc_is 2
  has "<work> must be <yyyy-mm-dd>-<kebab-slug>: not-a-work"
  run migration 2026-12-05-login-null create
  rc_is 1
  has "no clone of the fix of 2026-12-05-login-null"
  run open fix-qa/login-null
  rc_is 0
  rm -f "$R/workspace/scripts/flow-migration.py"
  run migration "$TODAY-login-null" status
  rc_is 1
  has "workspace/scripts/flow-migration.py or workspace/scripts/lib/flow-migration.sh not found"
}

# The promotion clone of today to a target.
s_f_clone() { # target
  printf '%s' "$R/.work/clones/$TODAY-promote-$1/claude-cli-agents-workspace"
}

# The publication of the promotion clone of today to a target, its HEAD as the commit judged.
s_f_publish() { # target
  run promote "$1" "$TODAY-promote-$1" "$(git -C "$(s_f_clone "$1")" rev-parse HEAD)"
}

# Writes the lock of the root held by another operation, in the form each command reads (.lock/owner of today,
# lock/owner of the publication component), with the pid given (alive, or gone) on this host.
s_f_lock() { # key, pid, operation
  local dir="$R/.work/merges/$1" host
  host="$(python3 -I -c 'import socket; print(socket.gethostname())')"
  mkdir -p "$dir/.lock" "$dir/lock"
  printf 'pid=%s session=other operation=%s branch=developer since=2026-12-01T00:00:00Z\n' "$2" "$3" >"$dir/.lock/owner"
  printf 'pid=%s host=%s session=other what=%s since=2026-12-01T00:00:00Z\n' "$2" "$host" "$3" >"$dir/lock/owner"
}

# Removes what the locks of s_f_lock left in a lock folder, in either form, taken over or not.
s_f_unlock() { # key
  rm -rf "$R/.work/merges/$1/.lock" "$R/.work/merges/$1/lock" "$R/.work/merges/$1"/.lock.gone.* \
    "$R/.work/merges/$1"/lock.gone*
}

# The pid of a process that ended.
s_f_gone_pid() {
  local pid
  sleep 0 &
  pid=$!
  wait "$pid"
  printf '%s' "$pid"
}

# Opens the promotion clone of today to a target under the owner's order, makes its version commit and runs its proof.
s_f_opened() { # target
  order promote "$1"
  run promote "$1" --open
  rc_is 0
  version_commit "$(s_f_clone "$1")"
  prove "$1"
}

# S-352 (I-680, I-681, I-1143 to I-1146, I-1150, I-1153): the publication of a production opened under the owner's
# order, then with an order older than 12 hours, an order for qa, no session id and one that is none: refused, exit
# 1, nothing moved.
test_s_352() {
  flow_fixture
  promote_to_qa
  local refs orders="$R/.history/merge-orders/promote/test-session"
  s_f_opened main
  refs="$(s_f_refs)"
  printf 'order\t2026-01-01T00:00:00Z\tmain\n' >"$orders"
  s_f_publish main
  rc_is 1
  has "is older than 12 hours"
  order promote qa
  s_f_publish main
  rc_is 1
  has "was for qa, not main"
  order promote main
  CLAUDE_CODE_SESSION_ID="" s_f_publish main
  rc_is 1
  has "(no CLAUDE_CODE_SESSION_ID in this environment)"
  CLAUDE_CODE_SESSION_ID="not a session" s_f_publish main
  rc_is 1
  has "(CLAUDE_CODE_SESSION_ID is not a session id)"
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-353 (I-749, I-756, I-1148, I-1149, I-1154, I-1199): the order in the orders folder of the main root: a promotion to
# qa to its end, and where its order is spent.
test_s_353() {
  flow_fixture
  promote_to_qa
  rc_is 0
  [ -f "$R/.history/merge-orders/promote/test-session" ]
  check "the order read from the orders of the main root" $?
}

# S-354 (I-620, I-645, I-686, I-1161 to I-1164, I-1166): the lock of the root at the publication: held by a live
# operation (refused, nothing moved), left by one that is gone (taken over, the publication goes on).
test_s_354() {
  flow_fixture
  local key refs gone
  key="$(basename "$R")"
  s_f_opened qa
  refs="$(s_f_refs)"
  s_f_lock "$key" "$$" "promote-qa"
  s_f_publish qa
  rc_is 1
  has "refused: another operation is writing a base of this repository"
  eq "nothing moved" "$refs" "$(s_f_refs)"
  s_f_unlock "$key"
  gone="$(s_f_gone_pid)"
  s_f_lock "$key" "$gone" "promote-qa"
  s_f_publish qa
  rc_is 0
  has "took over the lock of a gone operation"
  s_f_unlock "$key"
}

# S-355 (I-664, I-739, I-1157 to I-1160, I-1165, I-1167): a promotion to qa to its end: the log of the root in
# .work/merges/<the folder name of the root>/promote-qa.log.
test_s_355() {
  flow_fixture
  local log
  log="$R/.work/merges/$(basename "$R")/promote-qa.log"
  promote_to_qa
  [ -f "$log" ]
  check "the log of the root" $?
  grep -q "$(printf '\tpromoted\tdone\t')" "$log"
  check "the log says the promotion" $?
}

# S-356 (I-811, I-1436): the lock of the root held by a merge running: the publication of a promotion is refused,
# nothing moved.
test_s_356() {
  flow_fixture
  local refs
  s_f_opened qa
  refs="$(s_f_refs)"
  s_f_lock "$(basename "$R")" "$$" "merge into developer"
  s_f_publish qa
  rc_is 1
  has "refused: another operation is writing a base of this repository"
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-357 (I-643, I-646, I-647, I-682 to I-684, I-810): with TMPDIR an empty folder and the flow libraries of the product
# gone from developer (a commit pushed), promote qa --open.
test_s_357() {
  flow_fixture
  local tmp="$BASE/tmpdir.$CURRENT"
  mkdir -p "$tmp"
  git -C "$R" rm -q -- "workspace/scripts/lib/flow-*.sh"
  git -C "$R" commit -q -m "chore: the flow libraries gone"
  git -C "$R" push -q origin developer
  order promote qa
  TMPDIR="$tmp" run promote qa --open
  s_f_refused
  eq "nothing left in TMPDIR" "" "$(ls -A "$tmp")"
}

# S-358 (I-627 to I-632, I-1267, I-1416): promote qa --open refused before anything is created: a remote with no qa, qa
# holding a fix developer lacks, qa that is developer.
test_s_358() {
  flow_fixture
  local qa refs other="$BASE/other.$CURRENT"
  qa="$(remote_sha qa)"
  order promote qa
  git -C "$REMOTE" update-ref -d refs/heads/qa
  refs="$(s_f_refs)"
  run promote qa --open
  rc_is 1
  has "origin has no qa"
  eq "nothing created" "$refs" "$(s_f_refs)"
  git -C "$REMOTE" update-ref refs/heads/qa "$qa"
  git clone -q -b qa "$REMOTE" "$other"
  printf 'fix\n' >"$other/fix.txt"
  git -C "$other" add -A
  git -C "$other" commit -q -m "fix: on qa"
  git -C "$other" push -q origin qa
  refs="$(s_f_refs)"
  run promote qa --open
  rc_is 1
  has "qa holds a fix developer lacks"
  eq "nothing created" "$refs" "$(s_f_refs)"
  git -C "$REMOTE" update-ref refs/heads/qa "$(remote_sha developer)"
  run promote qa --open
  rc_is 1
  has "nothing to promote: qa is developer"
}

# A change of the product on developer, pushed: a file and its entry under Unreleased of workspace/CHANGELOG.md.
s_f_change() { # file, entry
  printf '%s\n' "$1" >"$R/workspace/$1"
  python3 - "$R/workspace/CHANGELOG.md" "$2" <<'PY'
import sys
path, entry = sys.argv[1:]
text = open(path, encoding='utf-8').read()
open(path, 'w', encoding='utf-8').write(text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n### Added\n\n{entry}\n', 1))
PY
  git -C "$R" add -A
  git -C "$R" commit -q -m "feat: $1"
  git -C "$R" push -q origin developer
}

# A commit pushed to a branch of the remote by another clone.
s_f_push() { # branch, file
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b "$1" "$REMOTE" "$other"
  printf '%s\n' "$2" >"$other/$2"
  git -C "$other" add -A
  git -C "$other" commit -q -m "chore: $2"
  git -C "$other" push -q origin "$1"
}

# S-359 (I-624, I-637, I-639, I-1263, I-1265, I-1266): with a local time zone 14 hours ahead of UTC, a second candidate
# of the cycle: promote qa --open.
test_s_359() {
  flow_fixture
  promote_to_qa
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --ff-only origin/developer
  s_f_change more.txt "- More."
  order promote qa
  TZ=XYZ-14 run promote qa --open
  rc_is 0
}

# S-360 (I-640, I-641, I-650, I-651, I-653, I-1251, I-1277): the publication of a promotion clone refused: a work that
# is no name, the clone of another target, a HEAD that is not the version commit, developer moved since it opened;
# then, with developer back, no plan of its proof recorded (no refusal of the new command, BR-1).
test_s_360() {
  flow_fixture
  local clone start
  s_f_opened qa
  clone="$(s_f_clone qa)"
  run promote qa not-a-work abc
  rc_is 2
  order promote main
  run promote main "$TODAY-promote-qa" "$(git -C "$clone" rev-parse HEAD)"
  rc_is 1
  has "is no promotion to main"
  order promote qa
  printf 'other\n' >"$clone/other.txt"
  git -C "$clone" add -A
  git -C "$clone" commit -q -m "chore: other"
  s_f_publish qa
  rc_is 1
  git -C "$clone" checkout -q --detach HEAD^
  start="$(remote_sha developer)"
  s_f_push developer moved.txt
  s_f_publish qa
  rc_is 1
  has "developer moved since the promotion opened"
  git -C "$REMOTE" update-ref refs/heads/developer "$start"
  git -C "$clone" config --unset caw.proof
  s_f_publish qa
  rc_is 1
}

# S-361 (I-727, I-1168, I-1169, I-1172 to I-1174, I-1176, I-1415): the remote holds the tag of the first candidate on
# another commit: the promotion takes the next number and publishes.
test_s_361() {
  flow_fixture
  git -C "$REMOTE" tag -a -m other v0.2.0-rc.1 main
  s_f_opened qa
  s_f_publish qa
  rc_is 0
}

# S-362 (I-622, I-687, I-737, I-1170, I-1171, I-1206, I-1230, I-1437): promote qa --open with a remote that cannot be
# read (refused, nothing created), then with no timeout(1) on the PATH.
test_s_362() {
  flow_fixture
  order promote qa
  git -C "$R" remote set-url origin "$BASE/gone.$CURRENT.git"
  run promote qa --open
  rc_is 1
  git -C "$R" remote set-url origin "$REMOTE"
  PATH="$(s_path_without timeout)" run promote qa --open
}

# S-363 (I-738, I-775, I-1178, I-1192, I-1207, I-1213, I-1233): developer of the root behind its remote (a commit pushed
# by another clone): the promotion to qa goes on and the local developer and qa follow.
test_s_363() {
  flow_fixture
  s_f_push developer extra.txt
  promote_to_qa
  eq "the local developer followed" "$(remote_sha developer)" "$(git -C "$R" rev-parse developer)"
}

# S-364 (I-659, I-661): the index of maintainers/ with requests in dev none of whose commits developer holds: promote qa
# --open says none reached qa.
test_s_364() {
  flow_fixture
  cp "$HERE/../.gitattributes" "$R/.gitattributes"
  mkdir -p "$R/maintainers/requests/to-do"
  local n outside
  outside="$(git -C "$R" commit-tree "$(git -C "$R" rev-parse 'HEAD^{tree}')" -p HEAD -m "not on developer")"
  for n in alpha beta; do
    printf '# %s\n' "$n" >"$R/maintainers/requests/to-do/$n.md"
    ix_at "$R" add request "$n" summary="The $n request" ready=true
    ix_at "$R" move "$n" doing
    ix_at "$R" move "$n" dev
    ix_at "$R" set "$n" "repos=[{\"name\": \"claude-cli-agents-workspace\", \"sha\": \"$outside\"}]"
  done
  git -C "$R" add -A
  git -C "$R" commit -q -m "docs(requests): two requests merged"
  git -C "$R" push -q origin developer
  order promote qa
  run promote qa --open
  rc_is 0
  has "requests: none of dev reached qa"
}

# S-365 (I-685, I-688, I-692, I-694 to I-696, I-722, I-723): the production of the candidate with main holding a commit
# never homologated.
test_s_365() {
  flow_fixture
  promote_to_qa
  s_f_push main hot.txt
  order promote main
  run promote main --open
}

# A pre-receive hook of the remote that refuses the refs matching a pattern; none: removed.
s_f_refuse() { # [pattern]
  local hook="$REMOTE/hooks/pre-receive"
  if [ -z "${1:-}" ]; then
    rm -f "$hook"
    return
  fi
  # shellcheck disable=SC2016  # the hook's own variables, expanded when it runs
  printf '#!/usr/bin/env bash\nwhile read -r old new ref; do case "$ref" in %s) echo "protected: $ref" >&2; exit 1 ;; esac; done\nexit 0\n' "$1" >"$hook"
  chmod +x "$hook"
}

# Opens the fix fix-<target>/<slug> and commits a fix with its entries under Unreleased of both changelogs; B, W and C
# name it.
s_f_fix() { # target, slug
  local f
  B="fix-$1/$2"
  W="$TODAY-$2"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  for f in workspace/CHANGELOG.md CHANGELOG.md; do
    python3 - "$C/$f" "$2" <<'PY'
import sys
path, slug = sys.argv[1:]
text = open(path, encoding='utf-8').read()
open(path, 'w', encoding='utf-8').write(text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n### Fixed\n\n- the {slug}\n', 1))
PY
    git -C "$C" add "$f"
  done
  commit_in workspace/fix.txt "$2" "fix: the $2"
}

# S-367 (I-732, I-733, I-735, I-773, I-782, I-1216): the publication of the production with a remote that refuses main
# and the branch of its pull request, then main alone with a pull-request program that fails: refused, main unchanged.
test_s_367() {
  production_ready
  s_f_refuse 'refs/heads/main|refs/heads/*/*'
  publish main
  rc_is 1
  eq "main unchanged" "$MAIN0" "$(remote_sha main)"
  s_f_refuse 'refs/heads/main'
  publish main
  rc_is 1
  eq "main unchanged" "$MAIN0" "$(remote_sha main)"
  s_f_refuse
}

# S-368 (I-740, I-750, I-776, I-799, I-1418): the publication of the production to the end, then the same publication
# again.
test_s_368() {
  production_ready
  publish main
  rc_is 0
  has "promotion done:"
  order promote main
  publish main
}

# S-369 (I-757, I-758, I-760, I-761, I-777, I-780, I-781, I-1420): down of the production before its publication, then
# after it (the cycle close).
test_s_369() {
  production_ready
  run down "$TODAY-promote-main"
  order promote main
  publish main
  rc_is 0
  run down "$TODAY-promote-main"
}

# S-374 (I-1204, I-1205, I-1210, I-1211): a fix of qa whose branch carries a commit of developer: its publication is
# refused by the lock of its own commits.
test_s_374() {
  flow_fixture
  promote_to_qa
  s_f_push developer extra.txt
  B="fix-qa/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  git -C "$C" fetch -q origin developer
  git -C "$C" merge -q --no-edit -m "Merge developer" FETCH_HEAD
  s_f_fix qa login-null
  order bugfix merge
  run bugfix "$W" --version
  version_commit "$C"
  prove_work "$W"
  # shellcheck disable=SC2046  # the tags of the fix, one word each
  run bugfix "$W" $(git -C "$C" config --get caw.tag)
  rc_not 0
}

# S-376 (I-1257): the version of a fix of qa: the line of its proof and the plan recorded; then of a fix of main.
test_s_376() {
  flow_fixture
  promote_to_qa
  s_f_fix qa login-null
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "proof: run in the clone: bash tests/check.sh --merge --base origin/qa --i18n-pending"
  eq "the plan recorded" "bash tests/check.sh --merge --base origin/qa --i18n-pending" "$(git -C "$C" config --get caw.proof)"
  s_f_fix main login-term
  run bugfix "$W" --version
}

# S-378 (I-828, I-856, I-923, I-1010, I-1316, I-1438): with TMPDIR an empty folder and MIGRATION_SCAN and
# MIGRATION_CLONES in the environment, the version of a fix: nothing is left in TMPDIR.
test_s_378() {
  flow_fixture
  promote_to_qa
  local tmp="$BASE/tmpdir.$CURRENT"
  mkdir -p "$tmp"
  s_f_fix qa login-null
  order bugfix merge
  TMPDIR="$tmp" MIGRATION_SCAN=x MIGRATION_CLONES=y run bugfix "$W" --version
  rc_is 0
  eq "nothing left in TMPDIR" "" "$(ls -A "$tmp")"
}

# S-387 (I-919 to I-922, I-924, I-928, I-929): down refused: a work that does not exist, a fix not published yet, a
# work that is no fix.
test_s_387() {
  flow_fixture
  promote_to_qa
  order bugfix merge
  run down "$TODAY-no-such"
  rc_not 0
  s_f_fix qa login-null
  run down "$W"
  rc_not 0
  run open feat/sample-other
  run down "$TODAY-sample-other"
  rc_not 0
}

# S-401 (I-1244): a proof command of a promotion clone that fails, run by run, to qa and then to main: the line of a
# finding of the promotion, nothing recorded.
test_s_401() {
  flow_fixture
  order promote qa
  run promote qa --open
  version_commit "$(s_f_clone qa)"
  PROOF_FAIL=1 run run "$TODAY-promote-qa" -- bash tests/check.sh --validations --base origin/qa --i18n-pending
  rc_is 1
  has "proof: a finding of the promotion"
  run close "$TODAY-promote-qa" --discard
  promote_to_qa
  order promote main
  run promote main --open
  version_commit "$(s_f_clone main)"
  PROOF_FAIL=1 run run "$TODAY-promote-main" -- bash tests/check.sh --validations --base v0.1.0
  rc_is 1
}

# S-300 (I-175 to I-177): the open of a fix with the migration writer gone (an attention line, the open goes on), then
# with a writer that fails (the record not written, the open stands).
test_s_300() {
  flow_fixture
  promote_to_qa
  local writer="$R/workspace/scripts/flow-migration.py" keep="$BASE/writer.$CURRENT"
  cp "$writer" "$keep"
  rm -f "$writer"
  run open fix-qa/login-null
  rc_is 0
  has "attention: migration:"
  printf '#!/usr/bin/env python3\nimport sys\nsys.exit(1)\n' >"$writer"
  run open fix-qa/login-term
  rc_is 0
  cp "$keep" "$writer"
}

# S-315 (I-1117): the publication of a promotion to qa with a nested repository, not ignored, in the root: today's
# closing check counts it as a change of the checkout; the new command leaves it out, as the product does (BR-4).
test_s_315() {
  flow_fixture
  s_f_opened qa
  git init -q -b main "$R/nested"
  git -C "$R/nested" commit -q --allow-empty -m nested
  s_f_publish qa
}

# S-348 (I-1445 to I-1447, I-1449): MIGRATION_DIR, LC_ALL and a distant TZ in the environment: the open of a work reads
# none of them but the date of its name.
test_s_348() {
  fixture
  MIGRATION_DIR=elsewhere LC_ALL=C.UTF-8 TZ=XYZ-14 run open "$B"
  rc_is 0
}

# S-375 (I-669, I-1183, I-1193): the publication of a promotion to qa with a file not committed in the root: the
# closing check names it; no branch or tag deleted.
test_s_375() {
  flow_fixture
  s_f_opened qa
  printf 'dirty\n' >"$R/dirty.txt"
  s_f_publish qa
}

# S-384 (I-858, I-887, I-892, I-895, I-1424, I-1425): the publication of a fix refused while another operation holds
# the lock of the root; then published, and published again.
test_s_384() {
  flow_fixture
  promote_to_qa
  local key tags
  key="$(basename "$R")"
  s_f_fix qa login-null
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  tags="$(git -C "$C" config --get caw.tag)"
  s_f_lock "$key" "$$" "promote-qa"
  # shellcheck disable=SC2086  # the tags of the fix, one word each
  run bugfix "$W" $tags
  rc_is 1
  s_f_unlock "$key"
  # shellcheck disable=SC2086
  run bugfix "$W" $tags
  rc_is 0
  order bugfix merge
  # shellcheck disable=SC2086
  run bugfix "$W" $tags
}

# S-385 (I-859, I-874, I-877, I-891, I-898, I-1428): the version of a fix with a local time zone 14 hours ahead of UTC,
# then its publication refused with a remote that cannot be read.
test_s_385() {
  flow_fixture
  promote_to_qa
  local url
  s_f_fix qa login-null
  order bugfix merge
  TZ=XYZ-14 run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  url="$(git -C "$C" remote get-url origin)"
  git -C "$R" remote set-url origin "$BASE/gone.$CURRENT.git"
  git -C "$C" remote set-url origin "$BASE/gone.$CURRENT.git"
  # shellcheck disable=SC2046  # the tags of the fix, one word each
  run bugfix "$W" $(git -C "$C" config --get caw.tag)
  rc_is 1
  git -C "$R" remote set-url origin "$REMOTE"
  git -C "$C" remote set-url origin "$url"
}

# S-383 (I-880 to I-882, I-885, I-886, I-888): the publication of a fix on a remote with no atomic push that refuses
# its tags: stopped halfway; once the remote takes them, the same publication pushes the rest.
test_s_383() {
  flow_fixture
  promote_to_qa
  local tags
  s_f_fix qa login-null
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  tags="$(git -C "$C" config --get caw.tag)"
  git -C "$REMOTE" config receive.advertiseAtomic false
  s_f_refuse 'refs/tags/*'
  # shellcheck disable=SC2086  # the tags of the fix, one word each
  run bugfix "$W" $tags
  rc_is 1
  s_f_refuse
  # shellcheck disable=SC2086
  run bugfix "$W" $tags
  rc_is 0
}

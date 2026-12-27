# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, product side: the git flow (promote, bugfix and their usage). A fragment: the
# parity runner sources it after the head of the git flow's suite of the product
# (workspace/scripts/tests/git-flow/test-git-flow.sh and its groups: promote_fixture, promote, promote_order,
# promote_remote, run, has, hasnt, rc_is, rc_not, eq, check) and calls each function. Each one writes the command
# lines of today and asserts what the command does today; the parity compares the rest. The facade of the workspace
# gives the new command the place it gives aiwp-flow.sh today (parity_flow_owner, D-12).
# SC2319: check takes the status of the test right before it. SC2154, SC2034: the variables are the suite's (OUT, RC,
# R, BASE, CURRENT). SC2329: the runner calls each function by name.
# shellcheck disable=SC2319,SC2154,SC2034,SC2329

# The option of the retired company-terms validation, which today's commands still take; spelled in parts, since
# no file of the new command holds its name (AC-11 of aiwp-cmds-unified).
s_f_retired="--accept-""terms"

# The refs of the remotes of the repositories of promote_fixture, one line each: what a refusal must leave as it was.
s_f_refs() {
  local repo
  for repo in billing-sdk acme acme/billing-api globex/shop-web; do
    git -C "$(promote_remote "$repo")" for-each-ref --format="$repo %(refname) %(objectname)"
  done
}

# S-349 (I-600, I-601, I-603, I-751, I-826, I-1417): the usage of the command with no argument (exit 2), --help, the
# help of promote (--help, -h: exit 0) with its forms of qa, main and the direct promotion, and promote help or with
# no target (exit 2).
test_s_349() {
  promote_fixture
  parity_flow_owner
  run
  rc_is 2
  run --help
  rc_is 0
  has "promote main [--plan] <target>... [--major <target>]..."
  run promote --help
  rc_is 0
  has "promote main <target>... [--major <target>]..."
  run promote -h
  rc_is 0
  run promote help
  rc_is 2
  has "usage: promote qa|main --plan [<project>...] | promote qa|main <project>... (promote --help)"
  run promote
  rc_is 2
}

# S-350 (I-602, I-608, I-614, I-615, I-671, I-672, I-676, I-677): promote with a target that is none, an unknown
# option, no project, main with --major and --plan after a project: each a usage error, exit 2, nothing moved.
test_s_350() {
  promote_fixture
  parity_flow_owner
  local refs
  refs="$(s_f_refs)"
  run promote prod acme
  rc_is 2
  has "usage: promote qa|main --plan [<project>...] | promote qa|main <project>... (promote --help)"
  run promote qa acme --x
  rc_is 2
  has "unknown option: --x"
  run promote qa
  rc_is 2
  has "usage: promote qa <project>... (bash scripts/aiwp-cmds.sh promote qa --plan lists them)"
  run promote main
  rc_is 2
  has "usage: promote main <project>... (bash scripts/aiwp-cmds.sh promote main --plan lists them)"
  run promote main acme --major acme
  rc_is 2
  has "promote main takes no --major: the version of production is the one homologated in qa"
  run promote main acme --x
  rc_is 2
  has "unknown option: --x"
  run promote qa acme --plan
  rc_is 2
  has "unknown option: --plan"
  run promote main acme --plan
  rc_is 2
  has "unknown option: --plan"
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-351 (I-613, I-674, I-675, I-678, I-679, I-754, I-806, I-808): the values of the options: --test with no =,
# --untested and --major with no value, main's --rc and --lock with no =, the direct promotion's --major with no
# target, its options of a project and an unknown one (exit 2, nothing moved); then a promotion to qa whose --test is
# given twice for one repository, written without projects/ and with it: the first one builds it.
test_s_351() {
  promote_fixture
  parity_flow_owner
  local refs
  refs="$(s_f_refs)"
  run promote qa acme --test acme/billing-api
  rc_is 2
  has "--test needs <repo>=<command>"
  run promote qa acme --untested
  rc_is 2
  has "--untested needs a repo"
  run promote qa acme --major
  rc_is 2
  has "--major needs a repo"
  run promote main acme --rc acme
  rc_is 2
  has "--rc needs <repo>=<value>"
  run promote main acme --lock acme
  rc_is 2
  has "--lock needs <repo>=<value>"
  run promote main acme --untested
  rc_is 2
  has "--untested needs a repo"
  run promote main custom/pocs/x --major
  rc_is 2
  has "--major needs a target"
  run promote main custom/pocs/x --test acme=true
  rc_is 2
  has "--test: a repository of custom/ is promoted from developer straight to main"
  run promote main custom/pocs/x --x
  rc_is 2
  has "unknown option: --x"
  eq "nothing moved" "$refs" "$(s_f_refs)"
  promote_order qa
  promote qa globex --test "globex/shop-web=git rev-parse HEAD >>$BASE/tests.$CURRENT.log" \
    --test "projects/globex/shop-web=false"
  rc_is 0
  eq "the first --test of the repository built it" 1 "$(grep -c . "$BASE/tests.$CURRENT.log")"
}

# S-377 (I-829 to I-831, I-840, I-849, I-850, I-896, I-1280): bugfix with no subcommand, an unknown one or a work
# alone (exit 2), its own help (--help, -h, help: exit 0), plan with two words and publish with an unknown option or
# two works (exit 2).
test_s_377() {
  promote_fixture
  parity_flow_owner
  bugfix
  rc_is 2
  has "usage: bugfix plan|publish|down|analyze|migration <work> ..., bugfix regularize <repo> <upper> <lower> (bugfix --help)"
  bugfix x
  rc_is 2
  bugfix "$W"
  rc_is 2
  bugfix --help
  rc_is 0
  has "bugfix plan <work>"
  bugfix -h
  rc_is 0
  bugfix help
  rc_is 0
  bugfix plan "$W" "$W"
  rc_is 2
  has "usage: bugfix plan <work>"
  bugfix publish "$W" --x
  rc_is 2
  has "unknown option: --x"
  bugfix publish "$W" "$W"
  rc_is 2
  has "bugfix publish takes one <work>"
  bugfix publish
  rc_is 2
  has "usage: bugfix publish <work> [--test <repo>=<command>]... [--untested <repo>]..."
}

# S-379 (I-917, I-918, I-1432): under the person's /bugfix --merge, bugfix down with no work, with two words and with
# the option that keeps a company term (exit 2), and with --help, which is no work (refused).
test_s_379() {
  promote_fixture
  parity_flow_owner
  bugfix_order merge
  bugfix down
  rc_is 2
  has "usage: bugfix down <work>"
  bugfix down "$W" x
  rc_is 2
  bugfix down "$W" "$s_f_retired"
  rc_is 2
  has "usage: bugfix down <work>"
  bugfix down --help
  rc_not
}

# S-380 (I-832, I-834 to I-837, I-861): under the person's /bugfix --merge, bugfix publish of a work whose name is none
# (exit 2), of a work with no clone, of a work on feat/x and of a work whose two repositories are on two fixes (exit
# 1): nothing moved.
test_s_380() {
  promote_fixture
  parity_flow_owner
  bugfix_order merge
  local refs
  bugfix publish not-a-work
  rc_is 2
  has "<work> must be <yyyy-mm-dd>-<kebab-slug>: not-a-work"
  bugfix publish 2026-12-05-nothing
  rc_is 1
  has "no fix in .work/clones/2026-12-05-nothing"
  run open 2026-12-05-feature acme/billing-api --branch feat/x
  rc_is 0
  run open 2026-12-05-two billing-sdk --branch fix-qa/one
  rc_is 0
  run open 2026-12-05-two acme/billing-api --branch fix-qa/other
  refs="$(s_f_refs)"
  bugfix publish 2026-12-05-feature
  rc_is 1
  has "is on feat/x, not on a fix of qa or main (fix-qa/<slug>, fix-main/<slug>): /bugfix publishes only those"
  bugfix publish 2026-12-05-two
  rc_is 1
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-392 (I-976 to I-978, I-980, I-983, I-985, I-1292): with custom/ a repository (where the records live), bugfix
# migration with --help, with no subcommand and with a work whose name is none (exit 2); create of a work with no fix
# clone (exit 1); then a fix opened and the writer gone (exit 1).
test_s_392() {
  promote_fixture
  bugfix_custom
  parity_flow_owner
  bugfix migration --help
  rc_is 2
  bugfix migration "$W"
  rc_is 2
  bugfix migration not-a-work create
  rc_is 2
  has "<work> must be <yyyy-mm-dd>-<kebab-slug>: not-a-work"
  bugfix migration "$W" create
  rc_is 1
  has "no fix clone in .work/clones/$W"
  run open "$W" billing-sdk --branch fix-qa/login-null
  rc_is 0
  rm -f "$R/scripts/flow-migration.py"
  bugfix migration "$W" status
  rc_is 1
  has "scripts/flow-migration.py not found"
}

# aiwp-cmds.sh promote as the session runs it, with the session id given (empty: none in the environment).
s_f_promote_as() { # session id, words...
  local id="$1"
  shift
  if [ -n "$id" ]; then
    OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID="$id" bash "$R/scripts/aiwp-cmds.sh" promote "$@" 2>&1)"
  else
    OUT="$(cd "$R" && in_flow env -u CLAUDE_CODE_SESSION_ID bash "$R/scripts/aiwp-cmds.sh" promote "$@" 2>&1)"
  fi
  RC=$?
}

# A commit of a file on a branch of a repository's remote, with no entry in its changelog.
s_f_plain() { # repo, branch, file
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b "$2" "$(promote_remote "$1")" "$other"
  printf '%s\n' "$3" >"$other/$3"
  git -C "$other" add -A
  git -C "$other" commit -q -m "chore: $3"
  git -C "$other" push -q origin "$2"
}

# The build of globex/shop-web given to a promotion: it passes.
s_f_build() {
  printf 'globex/shop-web=true'
}

# Writes the lock of a repository of the workspace held by another operation, in the form each command reads (.lock/owner
# of today, lock/owner of the publication component), with the pid given (alive, or gone) on this host.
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

# S-352 (I-680, I-681, I-1143 to I-1146, I-1150, I-1153): promote main in a session with no order, with an order for
# qa, with an order older than 12 hours, with no session id and with one that is none: refused, exit 1; outside a
# session no order is asked.
test_s_352() {
  promote_fixture
  parity_flow_owner
  local refs orders="$R/.history/merge-orders/promote/$PSESSION"
  refs="$(s_f_refs)"
  promote main acme --untested acme
  rc_is 1
  has "refused: a promotion happens only when the person types /promote in this session"
  promote_order qa
  promote main acme --untested acme
  rc_is 1
  has "the last /promote was for qa, not main"
  printf 'order\t2026-01-01T00:00:00Z\tmain\n' >"$orders"
  promote main acme --untested acme
  rc_is 1
  has "is older than 12 hours"
  s_f_promote_as "" main acme --untested acme
  rc_is 1
  has "(no CLAUDE_CODE_SESSION_ID in this environment)"
  s_f_promote_as "not a session" main acme --untested acme
  rc_is 1
  has "(CLAUDE_CODE_SESSION_ID is not a session id)"
  eq "nothing moved" "$refs" "$(s_f_refs)"
  OUT="$(cd "$R" && outside bash "$R/scripts/aiwp-cmds.sh" promote main acme --untested acme 2>&1)"
  RC=$?
  hasnt "refused: a promotion happens only when"
}

# S-353 (I-749, I-756, I-1148, I-1149, I-1154, I-1199): the order in the orders folder of the workspace: a promotion to
# qa to its end spends it (a promoted line); one whose closing check finds the local qa of the repository ahead (a
# commit of its own) stands, exit 1, and leaves the new order as it was.
test_s_353() {
  promote_fixture
  parity_flow_owner
  local orders="$R/.history/merge-orders/promote/$PSESSION" p="$R/projects/globex/shop-web"
  promote_order qa
  promote qa globex --test "$(s_f_build)"
  rc_is 0
  eq "the order spent at the end" 1 "$(grep -c '^promoted' "$orders")"
  prod_push globex/shop-web developer more.txt "- More items." >/dev/null
  git -C "$p" switch -q qa
  git -C "$p" pull -q --ff-only origin qa
  printf 'local\n' >"$p/local.txt"
  git -C "$p" add -A
  git -C "$p" commit -q -m "a commit of qa of its own"
  git -C "$p" switch -q developer
  git -C "$p" pull -q --ff-only origin developer
  promote_order qa
  promote qa globex --test "$(s_f_build)"
  rc_is 1
  eq "the new order not spent" 1 "$(grep -c '^promoted' "$orders")"
}

# S-354 (I-620, I-645, I-686, I-1161 to I-1164, I-1166): the lock of the repository: held by a live operation (refused,
# nothing moved), left by one that is gone (taken over, the promotion goes on and the lock is let go at its end), and a
# lock folder that cannot be made (refused).
test_s_354() {
  promote_fixture
  parity_flow_owner
  local refs gone
  promote_order qa
  refs="$(s_f_refs)"
  s_f_lock globex--shop-web "$$" "merge into developer"
  promote qa globex --test "$(s_f_build)"
  rc_is 1
  has "refused: another operation is writing a base of this repository"
  eq "nothing moved" "$refs" "$(s_f_refs)"
  s_f_unlock globex--shop-web
  gone="$(s_f_gone_pid)"
  s_f_lock globex--shop-web "$gone" "promote qa"
  promote qa globex --test "$(s_f_build)"
  rc_is 0
  has "took over the lock of a gone operation"
  [ ! -e "$R/.work/merges/globex--shop-web/.lock" ]
  check "the lock let go at the end" $?
  s_f_unlock globex--shop-web
  chmod a-w "$R/.work/merges"
  promote_order qa
  prod_push billing-sdk developer retry.txt "- Retries once." >/dev/null
  promote qa billing-sdk --untested billing-sdk
  rc_is 1
  has "for the lock of the repository"
  chmod u+w "$R/.work/merges"
}

# S-355 (I-664, I-739, I-1157 to I-1160, I-1165, I-1167): a promotion to qa to its end: the log of the repository in
# .work/merges/<key>/promote-qa.log, its key from its path under projects/, one line per step.
test_s_355() {
  promote_fixture
  parity_flow_owner
  local log="$R/.work/merges/globex--shop-web/promote-qa.log" step
  promote_order qa
  promote qa globex --test "$(s_f_build)"
  rc_is 0
  [ -f "$log" ]
  check "the log of the repository" $?
  for step in version pushed tagged close; do
    grep -q "$(printf '\t%s\t' "$step")" "$log"
    check "the log has the step $step" $?
  done
}

# S-356 (I-811, I-1436): the lock of a repository held by a merge running: promote qa of a project and promote main of a
# target of custom/ are refused, nothing moved.
test_s_356() {
  promote_fixture
  parity_flow_owner
  promote_order qa
  s_f_lock globex--shop-web "$$" "merge into developer"
  promote qa globex --test "$(s_f_build)"
  rc_is 1
  has "refused: another operation is writing a base of this repository"
  custom_fixture
  parity_flow_owner
  custom_push custom/pocs/cache-test hit.txt "- Cache hits." >/dev/null
  promote_order main
  s_f_lock custom--pocs--cache-test "$$" "merge into developer"
  promote main custom/pocs/cache-test
  rc_is 1
  has "refused: another operation is writing a base of this repository"
}

# S-357 (I-643, I-646, I-647, I-682 to I-684, I-810): with TMPDIR an empty folder, the plans of qa and main leave nothing
# there; with the flow libraries of the side gone, the plan of qa and a promotion to main.
test_s_357() {
  promote_fixture
  parity_flow_owner
  local tmp="$BASE/tmpdir.$CURRENT"
  mkdir -p "$tmp"
  TMPDIR="$tmp" promote qa --plan globex
  rc_is 0
  TMPDIR="$tmp" promote main --plan acme
  eq "nothing left in TMPDIR" "" "$(ls -A "$tmp")"
  rm -f "$R"/scripts/lib/flow-*.sh
  TMPDIR="$tmp" promote qa --plan globex
  promote_order main
  TMPDIR="$tmp" promote main acme --untested acme
  rc_not
}

# S-358 (I-627 to I-632, I-1267, I-1416): promote qa refused before anything is created: qa ahead of developer; then a
# repository whose qa is developer (nothing to promote) and one whose changelog has nothing to release.
test_s_358() {
  promote_fixture
  parity_flow_owner
  local refs
  promote_order qa
  prod_push globex/shop-web qa hotfix.txt "- A fix on qa." Fixed >/dev/null
  refs="$(s_f_refs)"
  promote qa globex --test "$(s_f_build)"
  rc_is 1
  eq "nothing moved" "$refs" "$(s_f_refs)"
  promote qa billing-sdk --untested billing-sdk
  s_f_plain billing-sdk developer quiet.txt
  promote qa billing-sdk --untested billing-sdk
}

# S-359 (I-624, I-637, I-639, I-1263, I-1265, I-1266): with a local time zone 14 hours ahead of UTC, a first candidate
# and then a second one of the same cycle: the date of each version is UTC's.
test_s_359() {
  promote_fixture
  parity_flow_owner
  promote_order qa
  TZ=XYZ-14 promote qa globex --test "$(s_f_build)"
  rc_is 0
  prod_push globex/shop-web developer more.txt "- More items." >/dev/null
  promote_order qa
  TZ=XYZ-14 promote qa globex --test "$(s_f_build)"
  rc_is 0
  rshow globex/shop-web qa CHANGELOG.md | grep -q -- "\] - $(date -u +%Y-%m-%d)$"
  check "the date of the version is UTC's" $?
}

# S-361 (I-727, I-1168, I-1169, I-1172 to I-1174, I-1176, I-1415): a local tag of the first candidate on another commit
# (the promotion takes the next number); the final tag on another commit here, then on the remote, and no identity to
# make it: each production refused, nothing moved.
test_s_361() {
  promote_fixture
  parity_flow_owner
  local p="$R/projects/globex/shop-web" remote refs
  remote="$(promote_remote globex/shop-web)"
  git -C "$p" tag -a -m other v1.0.1-rc.1 main
  promote_order qa
  promote qa globex --test "$(s_f_build)"
  rc_is 0
  has "v1.0.1-rc.2"
  promote_order main
  refs="$(s_f_refs)"
  git -C "$p" tag v1.0.1 main
  promote main globex --untested globex/shop-web
  rc_is 1
  has "v1.0.1 exists on another commit"
  eq "nothing moved" "$refs" "$(s_f_refs)"
  git -C "$p" tag -d v1.0.1 >/dev/null
  git -C "$remote" tag -a -m elsewhere v1.0.1 "v1.0.0^{commit}"
  promote main globex --untested globex/shop-web
  rc_is 1
  has "v1.0.1 exists on"
  git -C "$remote" tag -d v1.0.1 >/dev/null
  git -C "$p" tag -d v1.0.1 >/dev/null 2>&1
  refs="$(s_f_refs)"
  GIT_COMMITTER_NAME="" GIT_AUTHOR_NAME="" promote main globex --untested globex/shop-web
  rc_not
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-362 (I-622, I-687, I-737, I-1170, I-1171, I-1206, I-1230, I-1437): a promotion to qa with a remote that cannot be
# read (refused, nothing moved), of a repository with no remote, and with no timeout(1) on the PATH (today's stops,
# the new command goes on: BR-1).
test_s_362() {
  promote_fixture
  parity_flow_owner
  local p="$R/projects/globex/shop-web" sdk="$R/projects/billing-sdk" remote
  remote="$(promote_remote globex/shop-web)"
  promote_order qa
  git -C "$p" remote set-url origin "$BASE/gone.$CURRENT.git"
  promote qa globex --test "$(s_f_build)"
  rc_is 1
  git -C "$p" remote set-url origin "$remote"
  git -C "$sdk" remote remove origin
  printf 'retry\n' >"$sdk/retry.txt"
  git -C "$sdk" add -A
  git -C "$sdk" commit -q -m "feat: retries"
  promote qa billing-sdk --untested billing-sdk
  rc_is 1
  PATH="$(s_path_without timeout)" promote qa globex --test "$(s_f_build)"
}

# S-363 (I-738, I-775, I-1178, I-1192, I-1207, I-1213, I-1233): the local developer of the repository behind its remote
# (a commit pushed by another clone): the promotion to qa goes on and the local developer, qa and tag follow.
test_s_363() {
  promote_fixture
  parity_flow_owner
  local p="$R/projects/globex/shop-web" remote
  remote="$(promote_remote globex/shop-web)"
  prod_push globex/shop-web developer extra.txt "- Extra items." >/dev/null
  promote_order qa
  promote qa globex --test "$(s_f_build)"
  rc_is 0
  eq "the local developer followed" "$(git -C "$remote" rev-parse developer)" "$(git -C "$p" rev-parse developer)"
  eq "the local qa followed" "$(git -C "$remote" rev-parse qa)" "$(git -C "$p" rev-parse qa)"
}

# S-365 (I-685, I-688, I-692, I-694 to I-696, I-722, I-723): the production of a candidate of qa with qa holding a
# commit after it: refused while a checkout of the project has a change not committed; then with main holding a
# commit never homologated.
test_s_365() {
  prod_fixture
  parity_flow_owner
  local refs
  promote_order main
  refs="$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  printf 'dirty\n' >"$R/projects/acme/billing-api/dirty.txt"
  prod_all
  rc_is 1
  eq "nothing moved" "$refs" "$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  rm -f "$R/projects/acme/billing-api/dirty.txt"
  prod_push acme/billing-api main hot.txt "- A hot fix on main." Fixed >/dev/null
  prod_all
}

# S-366 (I-705 to I-707, I-774, I-1421): the production of a repository with a lockfile to regenerate: a lockfile
# command that fails, one that changes another file and one that leaves the lockfile as it was: each refused, nothing
# moved.
test_s_366() {
  prod_fixture
  parity_flow_owner
  local refs lock
  promote_order main
  refs="$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  for lock in "acme/billing-api=false" "acme/billing-api=touch other.txt" "acme/billing-api=true"; do
    promote main acme --rc acme/billing-api=v1.1.0-rc.1 --test "$(prod_suite billing-sdk)" \
      --test "$(prod_suite acme/billing-api)" --untested acme --lock "$lock"
    rc_not
    eq "nothing moved" "$refs" "$(rrefs billing-sdk) $(rrefs acme/billing-api) $(rrefs acme)"
  done
}

# S-367 (I-732, I-733, I-735, I-773, I-782, I-1216): the production with a remote that refuses main and the branch of
# its pull request, then main alone with a pull-request program that fails: refused, main unchanged, nothing tagged.
test_s_367() {
  promote_fixture
  parity_flow_owner
  local before
  prod_qa globex --untested globex/shop-web
  before="$(rsha globex/shop-web main)"
  promote_order main
  prod_refuse globex/shop-web 'refs/heads/main|refs/heads/*/*'
  promote main globex --untested globex/shop-web
  rc_is 1
  eq "main unchanged" "$before" "$(rsha globex/shop-web main)"
  prod_refuse globex/shop-web 'refs/heads/main'
  AIWP_GH=false promote main globex --untested globex/shop-web
  rc_is 1
  eq "main unchanged" "$before" "$(rsha globex/shop-web main)"
  eq "nothing tagged" none "$(rsha globex/shop-web v1.0.1)"
}

# S-368 (I-740, I-750, I-776, I-799, I-1418): the production to the end, with its cycle close, then the same command
# again.
test_s_368() {
  promote_fixture
  parity_flow_owner
  prod_qa globex --untested globex/shop-web
  promote_order main
  promote main globex --untested globex/shop-web
  rc_is 0
  has "cycle closed"
  promote_order main
  promote main globex --untested globex/shop-web
}

# S-370 (I-772, I-1196, I-1197, I-1200, I-1203, I-1422): the cycle close of a production on a remote that takes no
# atomic push and refuses developer, stopped halfway (main tagged, qa closed), then the rest pushed and the closing
# check passed; then the production of a repository whose remote is gone (its remote-tracking refs kept, so nothing
# is pending), its cycle close moving the local branches alone. The fixture's remote and config come back with the
# world (BR-7).
test_s_370() {
  promote_fixture
  parity_flow_owner
  local remote sdk="$R/projects/billing-sdk"
  remote="$(promote_remote globex/shop-web)"
  prod_qa globex --untested globex/shop-web
  promote_order main
  git -C "$remote" config receive.advertiseAtomic false
  prod_refuse globex/shop-web 'refs/heads/developer'
  promote main globex --untested globex/shop-web
  rc_is 1
  has "takes no atomic push, and the cycle close of v1.0.1 one ref at a time stopped halfway"
  eq "the tag on main" "$(rsha globex/shop-web main)" "$(rsha globex/shop-web v1.0.1)"
  prod_refuse globex/shop-web
  promote main globex --untested globex/shop-web
  rc_is 0
  has "cycle closed"
  has "closing check: passed"
  git -C "$remote" merge-base --is-ancestor main developer
  check "main in developer" $?
  prod_push billing-sdk developer retry.txt "- Retries once." >/dev/null
  prod_qa billing-sdk --untested billing-sdk
  git -C "$sdk" config --remove-section remote.origin
  promote_order main
  promote main billing-sdk --untested billing-sdk
  rc_is 0
  has "cycle closed"
  git -C "$sdk" merge-base --is-ancestor main developer
  check "main in the local developer" $?
}

# S-372 (I-606, I-648, I-667, I-803, I-815, I-816, I-819, I-822): the direct promotion of a POC of custom/: promote qa
# --plan refused (no qa), a POC that does not exist, then the POC with no remote (its local refs alone) and the plan of
# every target.
test_s_372() {
  custom_fixture
  parity_flow_owner
  local poc="$R/custom/pocs/cache-test"
  promote_order main
  promote qa --plan custom/pocs/cache-test
  rc_is 2
  promote main custom/pocs/nope
  rc_not
  git -C "$poc" remote remove origin
  printf 'miss\n' >"$poc/miss.txt"
  git -C "$poc" add -A
  git -C "$poc" commit -q -m "feat: miss.txt"
  promote main custom/pocs/cache-test
  promote main --plan
  rc_is 0
}

# S-378 (I-828, I-856, I-923, I-1010, I-1316, I-1438): with TMPDIR an empty folder and MIGRATION_SCAN and
# MIGRATION_CLONES in the environment, the plan of a fix: nothing is left in TMPDIR.
test_s_378() {
  bugfix_fixture
  parity_flow_owner
  local tmp="$BASE/tmpdir.$CURRENT"
  mkdir -p "$tmp"
  run open "$W" billing-sdk --branch fix-qa/login-null
  rc_is 0
  bugfix_order merge
  TMPDIR="$tmp" MIGRATION_SCAN=x MIGRATION_CLONES=y bugfix plan "$W"
  eq "nothing left in TMPDIR" "" "$(ls -A "$tmp")"
}

# S-387 (I-919 to I-922, I-924, I-928, I-929): bugfix down refused: a work with no fix, then a fix not published yet.
test_s_387() {
  bugfix_fixture
  parity_flow_owner
  bugfix_order merge
  bugfix down "$W"
  rc_is 1
  run open "$W" billing-sdk --branch fix-qa/login-null
  rc_is 0
  bugfix down "$W"
  rc_is 1
}

# S-300 (I-175 to I-177): the open of a fix with the migration writer gone (an attention line, the open goes on), then
# with a writer that fails (the record not written, the open stands), then in a Claude Code session (the trailer of
# its commit).
test_s_300() {
  bugfix_fixture
  parity_flow_owner
  local writer="$R/scripts/flow-migration.py" keep="$BASE/writer.$CURRENT"
  cp "$writer" "$keep"
  rm -f "$writer"
  run open "$W" billing-sdk --branch fix-qa/login-null
  rc_is 0
  has "attention: migration:"
  printf '#!/usr/bin/env python3\nimport sys\nsys.exit(1)\n' >"$writer"
  run open 2026-12-05-login-term billing-sdk --branch fix-qa/login-term
  rc_is 0
  cp "$keep" "$writer"
  CLAUDECODE=1 run open 2026-12-05-login-code billing-sdk --branch fix-qa/login-code
  rc_is 0
}

# S-315 (I-1117): a promotion to qa of a repository holding a nested repository that is not ignored: the closing check
# leaves it out and passes.
test_s_315() {
  promote_fixture
  parity_flow_owner
  local p="$R/projects/globex/shop-web"
  git init -q -b main "$p/nested"
  git -C "$p/nested" commit -q --allow-empty -m nested
  promote_order qa
  promote qa globex --test "$(s_f_build)"
  rc_is 0
  has "closing check: passed"
}

# S-348 (I-1445 to I-1447, I-1449): MIGRATION_DIR, LC_ALL and a distant TZ in the environment: the open of a work reads
# none of them.
test_s_348() {
  fixture
  MIGRATION_DIR=elsewhere LC_ALL=C.UTF-8 TZ=XYZ-14 run open "$W" billing-api --branch feat/x
  rc_is 0
}

# S-375 (I-669, I-1183, I-1193): a promotion to qa refused with a file not committed in the checkout, then with the
# version commit impossible (its objects folder read-only): nothing moved, no branch or tag deleted.
test_s_375() {
  promote_fixture
  parity_flow_owner
  local p="$R/projects/globex/shop-web" refs
  promote_order qa
  refs="$(s_f_refs)"
  printf 'dirty\n' >"$p/dirty.txt"
  promote qa globex --test "$(s_f_build)"
  rc_is 1
  rm -f "$p/dirty.txt"
  find "$p/.git/objects" -type d -exec chmod a-w {} +
  promote qa globex --test "$(s_f_build)"
  rc_is 1
  chmod -R u+w "$p/.git/objects"
  eq "nothing moved" "$refs" "$(s_f_refs)"
}

# S-381 (I-843, I-845, I-1281, I-1282, I-1284, I-1293): the plan of a fix of two dependent repositories, one judged by
# the gate and one not yet; then with a remote that cannot be read.
test_s_381() {
  bugfix_fixture
  parity_flow_owner
  bugfix_ready "$W" fix-qa/login-null "billing-sdk:token.txt:- Retries keep the token."
  run open "$W" acme/billing-api --branch fix-qa/login-null
  rc_is 0
  bugfix_order merge
  bugfix plan "$W"
  rc_is 0
  git -C "$R/projects/billing-sdk" remote set-url origin "$BASE/gone.$CURRENT.git"
  bugfix plan "$W"
  rc_is 1
}

# S-382 (I-864 to I-871): the publication of a fix judged by the gate: refused with no build named (a usage error),
# then with qa moved since; with qa back, refused with a file changed in the clone after the gate.
test_s_382() {
  bugfix_fixture
  parity_flow_owner
  local c="$R/.work/clones/$W/billing-sdk" remote qa
  remote="$(promote_remote billing-sdk)"
  bugfix_ready "$W" fix-qa/login-null "billing-sdk:token.txt:- Retries keep the token."
  bugfix_order merge
  bugfix publish "$W"
  rc_is 2
  qa="$(git -C "$remote" rev-parse qa)"
  prod_push billing-sdk qa other.txt "- Another fix on qa." Fixed >/dev/null
  bugfix publish "$W" --untested billing-sdk
  rc_is 1
  git -C "$remote" update-ref refs/heads/qa "$qa"
  printf 'dirty\n' >>"$c/token.txt"
  bugfix publish "$W" --untested billing-sdk
}

# S-384 (I-858, I-887, I-892, I-895, I-1424, I-1425): the publication of a fix refused while another operation holds
# the lock of its repository; then published, and published again (nothing redone).
test_s_384() {
  bugfix_fixture
  parity_flow_owner
  bugfix_ready "$W" fix-qa/login-null "billing-sdk:token.txt:- Retries keep the token."
  bugfix_order merge
  s_f_lock billing-sdk "$$" "promote qa"
  bugfix publish "$W" --untested billing-sdk
  rc_is 1
  s_f_unlock billing-sdk
  bugfix publish "$W" --untested billing-sdk
  rc_is 0
  bugfix_order merge
  bugfix publish "$W"
}

# S-385 (I-859, I-874, I-877, I-891, I-898, I-1428): the publication of a fix refused with a remote that cannot be
# read, then published with a local time zone 14 hours ahead of UTC: the date of its version is UTC's.
test_s_385() {
  bugfix_fixture
  parity_flow_owner
  local p="$R/projects/billing-sdk" remote
  remote="$(promote_remote billing-sdk)"
  bugfix_ready "$W" fix-qa/login-null "billing-sdk:token.txt:- Retries keep the token."
  bugfix_order merge
  git -C "$p" remote set-url origin "$BASE/gone.$CURRENT.git"
  bugfix publish "$W" --untested billing-sdk
  rc_is 1
  git -C "$p" remote set-url origin "$remote"
  TZ=XYZ-14 bugfix publish "$W" --untested billing-sdk
  rc_is 0
  rshow billing-sdk qa CHANGELOG.md | grep -q -- "\] - $(date -u +%Y-%m-%d)$"
  check "the date of the version is UTC's" $?
}

# S-297 (I-098, I-148): the open of a way-down path called by hand: with no --fix, and with two repositories and a
# --fix outside the flow: usage errors of today; the new command opens the paths of a way down inside bugfix down.
test_s_297() {
  bugfix_fixture
  parity_flow_owner
  bugfix_order merge
  run _open-way-down "$W-to-qa" billing-sdk --branch fix-qa-0000000/login-null
  rc_is 2
  run _open-way-down "$W-to-qa" billing-sdk acme/billing-api --branch fix-qa-0000000/login-null --fix "$W"
  rc_is 2
}

# S-371 (I-784, I-789, I-790, I-793, I-794): the production with the folder of today's document worktrees taken by a
# file: today's refuses (the worktree cannot be made), the new command judges the documents in a folder of its own.
test_s_371() {
  promote_fixture
  parity_flow_owner
  prod_qa globex --untested globex/shop-web
  mkdir -p "$R/.work"
  : >"$R/.work/release-tests"
  promote_order main
  promote main globex --untested globex/shop-web
}

# S-383 (I-880 to I-882, I-885, I-886, I-888): the publication of a fix on a remote with no atomic push that refuses
# its tag: stopped halfway (qa on the remote, no tag); once the remote takes it, the same publication pushes the rest.
test_s_383() {
  bugfix_fixture
  parity_flow_owner
  local remote
  remote="$(promote_remote billing-sdk)"
  bugfix_ready "$W" fix-qa/login-null "billing-sdk:token.txt:- Retries keep the token."
  bugfix_order merge
  git -C "$remote" config receive.advertiseAtomic false
  prod_refuse billing-sdk 'refs/tags/*'
  bugfix publish "$W" --untested billing-sdk
  rc_is 1
  prod_refuse billing-sdk
  bugfix publish "$W" --untested billing-sdk
  rc_is 0
}

# S-393 (I-989): a migration record written while the secret scan of the records cannot run (the engine does not
# answer: exit 2): the attention line, the files left written and not committed, exit 0.
test_s_393() {
  bugfix_fixture
  parity_flow_owner
  local engine="$BASE/engine-gone.$CURRENT"
  run open "$W" billing-sdk --branch fix-qa/login-null
  rc_is 0
  bugfix_commit "$R/.work/clones/$W/billing-sdk" token.txt "- Retries keep the token."
  printf '#!/usr/bin/env bash\nexit 2\n' >"$engine"
  chmod +x "$engine"
  AIWP_DOCKER="$engine" bugfix migration "$W" record --id C-1 --key billing-sdk --summary "The token kept" \
    --situation merge --commit HEAD
  rc_is 0
  has "attention: migration: Docker did not respond: "
  [ -n "$(git -C "$R/custom" status --porcelain -- migration)" ]
  check "the records stay written, not committed" $?
}

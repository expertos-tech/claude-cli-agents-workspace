# shellcheck shell=bash
# The group "custom" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: run, record_of, has,
# hasnt, rc_is, check, eq, commit_as, git_as, in_session, in_flow; merge_fixture, merge_gate, merge_order of the group
# "merge"): the kind custom of the flow (scripts/git-flow.json "kinds"), custom/ itself, the repository of the POCs
# (custom/pocs, one folder per POC: scripts/init-repo.sh, the gate testing each POC a branch touches) and a POC or
# tool of its own of an older workspace, which follow the flow with no qa: a work branch from developer (aiwp-cmds.sh
# open <type>/<slug> <repo> --work <work>), refused for a fix of qa or main, and /merge into developer
# (scripts/aiwp-gate.sh), main and the tags never moved by it. The promotion straight to main (promote main <target>)
# is the unified command's, tested with it (components/scripts/aiwp-cmds/tests/test_command_direct.py,
# scripts/tests/test_flow_direct.py). Every remote is a bare repository of the test; nothing is published. Names are
# invented (cache-test, queue-test, log-viewer).
# Run: bash scripts/tests/git-flow/test-git-flow.sh --group custom
# check takes the status of the test right before it, and OUT and RC are read by the helpers of the suite: SC2319 and
# SC2034 do not apply.
# shellcheck disable=SC2319,SC2034

# The bare remote of a repository of custom/ (its path from the workspace root).
custom_remote() { echo "$BASE/remotes.$CURRENT/${1//\//-}.git"; }
# A ref of that remote (peeled for a tag), or none.
csha() { git -C "$(custom_remote "$1")" rev-parse -q --verify "$2^{commit}" 2>/dev/null || echo none; }
# The tags of that remote, one line.
ctags() { git -C "$(custom_remote "$1")" tag | sort | tr '\n' ' ' | sed 's/ $//'; }

# A repository of custom/ at <path> with its bare remote: main at v1.0.0 (CHANGELOG.md with the final [1.0.0]), and
# developer on it unless <adopted> is no (a repository before the adoption: main only). <ignore>: its .gitignore.
custom_repo() { # path, [adopted yes|no], [ignore]
  local p="$R/$1" remote
  remote="$(custom_remote "$1")"
  mkdir -p "$p" "$BASE/remotes.$CURRENT"
  git init -q --bare -b main "$remote"
  git init -q -b main "$p"
  printf '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- First release.\n' \
    >"$p/CHANGELOG.md"
  [ -z "${3:-}" ] || printf '%b' "$3" >"$p/.gitignore"
  git -C "$p" add -A
  git -C "$p" commit -q -m "feat: first release"
  git -C "$p" tag -a -m v1.0.0 v1.0.0
  git -C "$p" remote add origin "$remote"
  git -C "$p" push -q origin main v1.0.0
  if [ "${2:-yes}" = yes ]; then
    git -C "$p" switch -q -c developer
    git -C "$p" push -q origin developer
  fi
  git -C "$p" fetch -q origin
}

# The workspace of the group "merge" plus custom/ and the POC cache-test adopted (developer and main) and the tool
# log-viewer not adopted yet (main only), each a repository of its own.
custom_fixture() {
  merge_fixture
  custom_repo custom yes '/pocs/cache-test/\n/tools/log-viewer/\n'
  custom_repo custom/pocs/cache-test yes
  custom_repo custom/tools/log-viewer no
}

# What creating a POC needs in the workspace R: scripts/init-repo.sh, scripts/custom-repos.sh (the birth of a type
# repository) with its libraries, and scripts/type-repo.py (aiwp-cmds.sh and lib/projects.sh are there already).
custom_type_tools() {
  cp "$SCRIPTS/init-repo.sh" "$SCRIPTS/custom-repos.sh" "$SCRIPTS/type-repo.py" "$R/scripts/"
  cp "$SCRIPTS/lib/item-history.sh" "$SCRIPTS/lib/type-legacy.sh" "$SCRIPTS/lib/type-journal.sh" "$R/scripts/lib/"
}

# init-repo.sh as the session runs it; output in OUT, status in RC.
init_repo() { OUT="$(cd "$R" && in_flow bash "$R/scripts/init-repo.sh" "$@" 2>&1)"; RC=$?; }

# Writes files in a clone (path=content pairs) and commits them in the session.
clone_commit() { # clone, message, path=content...
  local c="$1" msg="$2" pair
  shift 2
  for pair in "$@"; do
    mkdir -p "$(dirname "$c/${pair%%=*}")"
    printf '%s\n' "${pair#*=}" >"$c/${pair%%=*}"
    git -C "$c" add -- "${pair%%=*}"
  done
  git_as in_session "$c" commit -q -m "$msg"
}

# The chain of the repository of a type (pocs-tools-type-repos): one workspace, built once by
# test_custom_type_repo_chain, on which each step below runs in order, every case on a branch of its own. Before a
# case, case_start saves developer of custom/pocs; after it, case_end goes back to that sha by git (back) or keeps the
# merge the case made (keep), deletes the case branch (custom/pocs and its remote) and the work's clone, so the next
# case goes on from the last good state.

# Saves developer of custom/pocs as the state a case starts from.
case_start() { CASE_SHA="$(git -C "$R/custom/pocs" rev-parse developer)"; }

# Ends a case: keep (developer keeps what the case merged) or back (developer of custom/pocs and of its remote back
# to the saved sha); the case branch deleted in custom/pocs and its remote, the work's folder removed.
case_end() { # work, branch, keep|back
  local p="$R/custom/pocs" remote
  remote="$(custom_remote custom/pocs)"
  rm -rf "$R/.work/clones/$1"
  if [ "$3" = back ]; then
    git -C "$p" reset -q --hard "$CASE_SHA"
    [ ! -d "$remote" ] || git -C "$remote" update-ref refs/heads/developer "$CASE_SHA"
  fi
  git -C "$p" branch -q -D "$2" 2>/dev/null || true
  [ ! -d "$remote" ] || git -C "$remote" update-ref -d "refs/heads/$2" 2>/dev/null || true
  eq "custom/pocs back on developer" developer "$(git -C "$p" symbolic-ref --short HEAD)"
}

# Runs one step of the chain; a failure inside it is named with the step.
chain_step() { # function, what it proves
  local before="$FAILED"
  "$1"
  [ "$FAILED" -eq "$before" ] || echo "FAIL $CURRENT: in the step $1 ($2)"
}

# Writes a "## How to test" block holding <command> into the README of a POC in a clone and stages it.
poc_test_block() { # clone, item, command
  # shellcheck disable=SC2016  # the backticks are the README's fence, written as they are
  printf '# %s (POC)\n\n## How to test\n\n```bash\n%s\n```\n' "$2" "$3" >"$1/$2/README.md"
  git -C "$1" add -- "$2/README.md"
}

# AC-1, first half: no POC yet; the first POC makes custom/pocs one repository with developer and main on its commit
# and no remote, custom/ ignoring /pocs/ and tracking none of it.
chain_ac1_the_first_poc_makes_the_repository() {
  local p="$R/custom/pocs"
  init_repo --type poc --name cache-test
  rc_is 0
  has "made: custom/pocs, one repository on main with 1 commit(s) holding cache-test"
  eq "custom/pocs is one repository" "$p" "$(git -C "$p" rev-parse --show-toplevel)"
  eq "born with developer on main" "$(git -C "$p" rev-parse main)" "$(git -C "$p" rev-parse developer)"
  eq "on developer" developer "$(git -C "$p" symbolic-ref --short HEAD)"
  eq "no remote" "" "$(git -C "$p" remote)"
  git -C "$p" cat-file -e developer:cache-test/README.md; check "the first POC on developer" $?
  grep -qxF /pocs/ "$R/custom/.gitignore"; check "custom/ ignores /pocs/" $?
  git -C "$R/custom" check-ignore -q pocs/; check "custom/pocs/ ignored" $?
  eq "custom/ tracks none of it" "" "$(git -C "$R/custom" ls-tree --name-only HEAD pocs)"
}

# AC-1, second half: the second POC goes in a work clone of that repository (init-repo.sh opens it with
# aiwp-cmds.sh open feat/new-poc-<name> custom/pocs --work <work>; one commit, developer unchanged); the gate names it
# untested (new, its "## How to test" still the placeholder), never passed, and /merge takes it into developer, main
# unmoved.
chain_ac1_the_second_poc_enters_by_merge() {
  local p="$R/custom/pocs" c sha
  case_start
  init_repo --type poc --name queue-test --work "$W-second"
  rc_is 0
  has "path: .work/clones/$W-second/custom--pocs"
  has "next: /merge takes custom/pocs/queue-test into developer"
  c="$R/.work/clones/$W-second/custom--pocs"
  eq "its branch" feat/new-poc-queue-test "$(git -C "$c" symbolic-ref --short HEAD)"
  eq "one commit in the clone" "feat(queue-test): initial structure" "$(git -C "$c" log --format=%s "$CASE_SHA..HEAD")"
  eq "developer did not move" "$CASE_SHA" "$(git -C "$p" rev-parse developer)"
  merge_gate gate "$W-second/custom--pocs"
  rc_is 0
  has "SKIP tests: custom/pocs/queue-test: new, its \"## How to test\" still holds the placeholder"
  hasnt "passed: custom/pocs/queue-test"
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  merge_gate gate --merge "$W-second/custom--pocs" "$sha"
  rc_is 0
  has "closing check: passed"
  eq "developer holds both POCs" "cache-test queue-test" \
    "$(git -C "$p" ls-tree -d --name-only developer | tr '\n' ' ' | sed 's/ $//')"
  eq "main did not move" "$CASE_SHA" "$(git -C "$p" rev-parse main)"
  init_repo --type poc --name queue-test
  rc_is 0
  has "already: custom/pocs/queue-test"
  case_end "$W-second" feat/new-poc-queue-test keep
}

# The person gives the repository of the POCs its remote (a bare repository of the test): main and developer pushed.
chain_the_repository_gets_its_remote() {
  local p="$R/custom/pocs" remote
  remote="$(custom_remote custom/pocs)"
  git init -q --bare -b main "$remote"
  git -C "$p" remote add origin "$remote"
  git -C "$p" push -q origin main developer
  git -C "$p" fetch -q origin
  eq "the remote holds developer" "$(git -C "$p" rev-parse developer)" "$(csha custom/pocs developer)"
}

# Decision 4: a POC already on developer whose "## How to test" holds only the placeholder is refused when a branch
# changes it, before any test runs, naming the way out; developer does not move.
chain_the_placeholder_on_developer_is_refused() {
  local c
  case_start
  run open feat/touch-cache custom/pocs --work "$W-placeholder"
  rc_is 0
  c="$R/.work/clones/$W-placeholder/custom--pocs"
  clone_commit "$c" "feat: touch cache" cache-test/d.txt=d
  merge_gate gate "$W-placeholder/custom--pocs"
  rc_is 1
  has "no test command for custom/pocs/cache-test"
  has "or give --item-test <item>=<command>; no test ran"
  hasnt "passed: custom/pocs/cache-test"
  eq "developer did not move" "$CASE_SHA" "$(csha custom/pocs developer)"
  case_end "$W-placeholder" feat/touch-cache back
}

# AC-2, BR-4: a work that changes two POCs (their test commands written, test ! -e fail.txt: a file fail.txt in the
# POC fails it) runs the test of each one and is merged; a work whose change makes the test of either one fail is
# refused, every test run first, and developer does not move.
chain_ac2_the_gate_tests_each_poc_touched() {
  local c sha
  case_start
  run open feat/two-pocs custom/pocs --work "$W-two"
  rc_is 0
  c="$R/.work/clones/$W-two/custom--pocs"
  poc_test_block "$c" cache-test 'test ! -e fail.txt'
  poc_test_block "$c" queue-test 'test ! -e fail.txt'
  clone_commit "$c" "feat: both POCs" cache-test/a.txt=a queue-test/b.txt=b
  merge_gate gate "$W-two/custom--pocs"
  rc_is 0
  has "== 1/6 base: developer of custom/pocs"
  has "tests: custom/pocs/cache-test: test ! -e fail.txt"
  has "tests: custom/pocs/queue-test: test ! -e fail.txt"
  has "passed: custom/pocs/cache-test"
  has "passed: custom/pocs/queue-test"
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  merge_gate gate --merge "$W-two/custom--pocs" "$sha"
  rc_is 0
  eq "developer took the sha phase 1 judged" "$sha" "$(csha custom/pocs developer)"
  [ -d "$R/.work/merges/custom--pocs" ]; check "the merge log of the repository of the POCs" $?
  case_end "$W-two" feat/two-pocs keep
  case_start
  # The first item fails and the second still runs: all of them run before the refusal.
  run open feat/cache-fails custom/pocs --work "$W-fail"
  rc_is 0
  c="$R/.work/clones/$W-fail/custom--pocs"
  clone_commit "$c" "feat: cache fails" cache-test/fail.txt=boom queue-test/c.txt=c
  merge_gate gate "$W-fail/custom--pocs"
  rc_is 1
  has "FAILED: custom/pocs/cache-test"
  has "tests: custom/pocs/queue-test: test ! -e fail.txt"
  has "passed: custom/pocs/queue-test"
  has "the tests of cache-test failed: fix in the clone and run the gate again"
  eq "developer did not move" "$sha" "$(csha custom/pocs developer)"
  case_end "$W-fail" feat/cache-fails back
}

# Decision 4: --item-test replaces the README command of a POC the branch changes, a POC it does not change is a usage
# error; the root files have no test (a branch of the root alone: SKIP); a new POC with no "## How to test" block
# refuses before any test runs; --item-test with --docs-only is a usage error.
chain_item_test_root_and_missing_command() {
  local c
  case_start
  run open feat/narrow custom/pocs --work "$W-narrow"
  rc_is 0
  c="$R/.work/clones/$W-narrow/custom--pocs"
  clone_commit "$c" "feat: narrow" cache-test/e.txt=e README.md="# POCs, edited"
  merge_gate gate "$W-narrow/custom--pocs" --item-test 'queue-test=true'
  rc_is 2
  has "--item-test queue-test: the branch does not change custom/pocs/queue-test"
  merge_gate gate "$W-narrow/custom--pocs" --item-test 'cache-test=test -f e.txt' --docs-only
  rc_is 2
  has "--item-test goes with neither --docs-only nor --untested"
  merge_gate gate "$W-narrow/custom--pocs" --item-test 'cache-test=test -f e.txt'
  rc_is 0
  has "tests: custom/pocs/cache-test: test -f e.txt"
  has "tests: the root of custom/pocs (README.md): no test, the index and the ignore rules"
  hasnt "tests: custom/pocs/queue-test"
  case_end "$W-narrow" feat/narrow back
  case_start
  run open feat/root-only custom/pocs --work "$W-root"
  rc_is 0
  c="$R/.work/clones/$W-root/custom--pocs"
  clone_commit "$c" "chore: ignore a POC" .gitignore=excluded/
  merge_gate gate "$W-root/custom--pocs"
  rc_is 0
  has "SKIP tests: only the root of custom/pocs changed"
  case_end "$W-root" feat/root-only back
  case_start
  run open feat/bare-poc custom/pocs --work "$W-bare"
  rc_is 0
  c="$R/.work/clones/$W-bare/custom--pocs"
  clone_commit "$c" "feat: a POC with no test" new-test/README.md="# new-test" cache-test/d.txt=d
  merge_gate gate "$W-bare/custom--pocs"
  rc_is 1
  has "no test command for custom/pocs/new-test"
  hasnt "tests: custom/pocs/cache-test"
  case_end "$W-bare" feat/bare-poc back
}

# BR-3, decision 3: open of two POCs opens one clone of the repository of the POCs, the line naming the type for each;
# in a type that is not one repository yet, a tool of its own (an older workspace) still opens its own clone, with the
# attention line naming aiwp update; custom/tools, no repository, is refused naming init-repo.sh, nothing created; the
# kind of each is custom.
chain_open_maps_an_item_to_its_type() {
  local own="attention: custom/tools/log-viewer is not in the repository of its type yet: aiwp update brings it"
  case_start
  run open feat/both custom/pocs/cache-test custom/pocs/queue-test --work "$W-both"
  rc_is 0
  has "custom/pocs/cache-test: a folder of the repository custom/pocs (clone custom--pocs)"
  has "custom/pocs/queue-test: a folder of the repository custom/pocs (clone custom--pocs)"
  eq "one clone" "custom--pocs" "$(ls "$R/.work/clones/$W-both")"
  eq "from developer of the repository of the POCs" "$(csha custom/pocs developer)" \
    "$(git -C "$R/.work/clones/$W-both/custom--pocs" rev-parse HEAD)"
  case_end "$W-both" feat/both back
  run open feat/colors custom/tools/log-viewer --work "$W-tool"
  rc_is 0
  has "$own (bash scripts/custom-repos.sh apply custom/tools)"
  eq "its own clone, from its developer" "$(csha custom/tools/log-viewer developer)" \
    "$(git -C "$R/.work/clones/$W-tool/custom--tools--log-viewer" rev-parse HEAD)"
  rm -rf "$R/.work/clones/$W-tool"
  run open feat/none custom/tools --work "$W-none"
  rc_is 1
  has "custom/tools is not a repository yet: bash scripts/init-repo.sh --type tool --name <name> makes it"
  [ ! -e "$R/.work/clones/$W-none" ]; check "nothing created" $?
  eq "the kind of the repository of the POCs" custom "$(python3 -I "$R/scripts/git-flow.py" kind custom/pocs)"
}

# Legacy compatibility: a tool that is a repository of its own (an older workspace, custom/tools not one repository
# yet) still enters its own developer through the gate with --test, main and its tags untouched, its merge log a folder
# of its own; afterwards its work folder and branch go.
chain_a_legacy_item_repository_merges_into_its_developer() {
  local c sha main0 tags0 remote
  remote="$(custom_remote custom/tools/log-viewer)"
  run open feat/log-colors custom/tools/log-viewer --work "$W-legacy"
  rc_is 0
  c="$R/.work/clones/$W-legacy/custom--tools--log-viewer"
  eq "the base is developer" developer "$(record_of base "$W-legacy" custom--tools--log-viewer)"
  eq "from the tip of developer" "$(csha custom/tools/log-viewer developer)" "$(git -C "$c" rev-parse HEAD)"
  commit_as in_session "$c" colors.txt colors
  main0="$(csha custom/tools/log-viewer main)"
  tags0="$(ctags custom/tools/log-viewer)"
  merge_gate gate "$W-legacy/custom--tools--log-viewer" --test "test -f colors.txt"
  rc_is 0
  has "== 1/6 base: developer of custom/tools/log-viewer"
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  merge_gate gate --merge "$W-legacy/custom--tools--log-viewer" "$sha"
  rc_is 0
  has "closing check: passed"
  eq "developer took the sha phase 1 judged" "$sha" "$(csha custom/tools/log-viewer developer)"
  eq "main did not move" "$main0" "$(csha custom/tools/log-viewer main)"
  eq "no tag" "$tags0" "$(ctags custom/tools/log-viewer)"
  [ -d "$R/.work/merges/custom--tools--log-viewer" ]; check "the merge log of the tool has a folder of its own" $?
  rm -rf "$R/.work/clones/$W-legacy"
  git -C "$R/custom/tools/log-viewer" branch -q -D feat/log-colors 2>/dev/null || true
  git -C "$remote" update-ref -d refs/heads/feat/log-colors 2>/dev/null || true
}

# pocs-tools-type-repos: the workspace of the group "merge" with the scripts of creation, custom/ (developer and main,
# ignoring the tool log-viewer) and that tool as a repository of its own (an older workspace, adopted), with no POC yet;
# then each step in order on it. The promotions of the repository of the POCs (with no remote and resumed, an item
# promoting its type, a tag per changed item) are the unified command's: test_command_direct.py, test_flow_direct.py.
test_custom_type_repo_chain() {
  merge_fixture
  custom_type_tools
  custom_repo custom yes '/tools/log-viewer/\n'
  custom_repo custom/tools/log-viewer yes
  chain_step chain_ac1_the_first_poc_makes_the_repository "AC-1: the first POC makes custom/pocs"
  chain_step chain_ac1_the_second_poc_enters_by_merge "AC-1: the second POC by its clone and /merge"
  chain_step chain_the_repository_gets_its_remote "the remote of custom/pocs"
  chain_step chain_the_placeholder_on_developer_is_refused "decision 4: the placeholder of a POC on developer"
  chain_step chain_ac2_the_gate_tests_each_poc_touched "AC-2, BR-4: the gate tests each POC touched"
  chain_step chain_item_test_root_and_missing_command "decision 4: --item-test, the root, a missing command"
  chain_step chain_open_maps_an_item_to_its_type "BR-3, decision 3: open maps an item to its type"
  chain_step chain_a_legacy_item_repository_merges_into_its_developer \
    "legacy: an item repository merges into its developer"
}

# product-urgent-fixes BR-4: custom/, a POC and a tool have no qa: a fix-qa/ or fix-main/ branch of one is refused
# before any clone; a tool with no developer yet (before the adoption) starts an ordinary branch from main, its start
# said pre-adoption, with no attention line about the flow.
test_custom_no_fix_branches_and_the_pre_adoption_base() {
  custom_fixture
  run open fix-qa/cache-miss custom/pocs/cache-test --work "$W"
  rc_is 1
  has "is not of the flow of custom/"
  has "nothing was created"
  run open fix-main/team-notes custom --work "$W"
  rc_is 1
  has "fix-main/<slug> branch is not of the flow"
  has "nothing was created"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "no fix branch on the remote of the POC" "refs/heads/developer refs/heads/main" \
    "$(git -C "$(custom_remote custom/pocs/cache-test)" for-each-ref --format='%(refname)' refs/heads | sort |
      tr '\n' ' ' | sed 's/ $//')"
  eq "no fix branch on the remote of custom/" "refs/heads/developer refs/heads/main" \
    "$(git -C "$(custom_remote custom)" for-each-ref --format='%(refname)' refs/heads | sort | tr '\n' ' ' |
      sed 's/ $//')"
  run open feat/colors custom/tools/log-viewer --work "$W"
  rc_is 0
  has "base: main ($(csha custom/tools/log-viewer main | cut -c1-12), pre-adoption)"
  hasnt "attention: custom/tools/log-viewer has no developer"
  eq "before the adoption the base is main" main "$(record_of base "$W" custom--tools--log-viewer)"
  eq "the kind of a project" project "$(python3 -I "$R/scripts/git-flow.py" kind billing-api)"
  eq "the kind of a tool" custom "$(python3 -I "$R/scripts/git-flow.py" kind custom/tools/log-viewer/)"
}

# product-urgent-fixes BR-5: a clone of custom/ itself with no --test: the tests of what changed by kind, the rules
# configuration built on the clone (its warnings are WARNING lines of the audit, never a refusal).
test_custom_gate_of_custom_runs_the_checks_by_kind() {
  custom_fixture
  local c
  cp "$SCRIPTS/rules-config.py" "$R/scripts/"
  cp -R "$SCRIPTS/../rules" "$R/rules"
  cp "$SCRIPTS/../AGENTS.md" "$R/AGENTS.md"
  run open feat/team-rules custom --work "$W"
  rc_is 0
  c="$R/.work/clones/$W/custom"
  printf '{"core": {"rules": {"exclude": ["git.md"]}}}\n' >"$c/rules-config.json"
  git -C "$c" add rules-config.json
  git_as in_session "$c" commit -q -m "feat: turn a rule off"
  merge_gate gate "$W/custom"
  rc_is 0
  has "tests: the rules configuration (scripts/rules-config.py build): warnings, listed below"
  has "WARNING: the rules configuration — "
  has "gate: checks passed for"
}

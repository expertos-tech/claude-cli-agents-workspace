# shellcheck shell=bash
# The group "custom" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: run, has, hasnt, rc_is,
# check, eq, commit_as, in_session; merge_fixture, merge_gate, merge_order of the group "merge"; promote_tools,
# promote, promote_order of the group "promote"): the kind custom of the flow (scripts/git-flow.json "kinds"), custom/
# itself, the repository of the POCs (custom/pocs, one folder per POC: scripts/init-repo.sh, the gate testing each POC
# a branch touches) and a POC or tool of its own of an older workspace, which follow the flow with no qa: a work
# branch from developer, /merge into developer (scripts/aiwp-gate.sh), and /promote main <target> from developer
# straight to main with a final tag (scripts/lib/flow-direct.sh, scripts/flow-direct.py). Every remote is a bare
# repository of the test; nothing is published. Names are invented (cache-test, queue-test, log-viewer).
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
  printf '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- First release.\n' >"$p/CHANGELOG.md"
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

# The workspace of the group "merge" with the scripts of the promotions, plus custom/ and the POC cache-test adopted
# (developer and main) and the tool log-viewer not adopted yet (main only), each a repository of its own.
custom_fixture() {
  merge_fixture
  promote_tools
  custom_repo custom yes '/pocs/cache-test/\n/tools/log-viewer/\n'
  custom_repo custom/pocs/cache-test yes
  custom_repo custom/tools/log-viewer no
}

# What creating a POC needs in the workspace R: scripts/init-repo.sh and scripts/type-repo.py (custom-repos.sh,
# aiwp-cmds.sh and lib/projects.sh are there already).
custom_type_tools() { cp "$SCRIPTS/init-repo.sh" "$SCRIPTS/type-repo.py" "$R/scripts/"; }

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

# A commit of another session on developer of a repository of custom/: the file and, unless the entry is none, an
# Unreleased entry under ### Added. Prints its sha.
custom_push() { # path, file, entry or none
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b developer "$(custom_remote "$1")" "$other"
  printf '%s\n' "$2" >"$other/$2"
  if [ "$3" != none ]; then
    python3 - "$other/CHANGELOG.md" "$3" <<'PY'
import sys
path, entry = sys.argv[1:]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n### Added\n\n{entry}\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
  fi
  git -C "$other" add -A
  git -C "$other" commit -q -m "feat: $2"
  git -C "$other" push -q origin developer
  git -C "$other" rev-parse HEAD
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

# AC-1, second half: the second POC goes in a work clone of that repository (one commit, developer unchanged); the gate
# names it untested (new, its "## How to test" still the placeholder), never passed, and /merge takes it into developer.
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
  eq "developer holds both POCs" "cache-test queue-test" "$(git -C "$p" ls-tree -d --name-only developer | tr '\n' ' ' | sed 's/ $//')"
  eq "main did not move" "$CASE_SHA" "$(git -C "$p" rev-parse main)"
  init_repo --type poc --name queue-test
  rc_is 0
  has "already: custom/pocs/queue-test"
  case_end "$W-second" feat/new-poc-queue-test keep
}

# BR-2, BR-5: the repository of the POCs as it is born, with no remote: the promotion moves its local main and developer
# to one version commit and makes one local tag per released item (cache-test, never tagged, with no commit after main
# but entries under Unreleased; queue-test, after main), the closing check reading the local refs. A stop between
# developer and main (developer at the version commit, main and the tags not yet: set by git) resumes as the push
# action, to the end with every tag. Then developer, main and the tags go back as they were.
chain_promote_with_no_remote_and_its_resume() {
  local p="$R/custom/pocs" main0 v
  case_start
  main0="$(git -C "$p" rev-parse main)"
  promote_order main
  promote main custom/pocs
  rc_is 0
  has "version: custom/pocs: cache-test/v0.1.0 queue-test/v0.1.0, commit"
  has "in production: custom/pocs: main and developer at"
  has "closing check: passed"
  has "promotion done"
  v="$(git -C "$p" rev-parse developer)"
  eq "main at the version commit" "$v" "$(git -C "$p" rev-parse main)"
  eq "the version commit" "chore(release): cache-test/v0.1.0 queue-test/v0.1.0" "$(git -C "$p" log -1 --format=%s "$v")"
  eq "one local tag per item, on it" "cache-test/v0.1.0 queue-test/v0.1.0 $v $v" "$(git -C "$p" tag | sort | tr '\n' ' ')$(
    git -C "$p" rev-parse 'cache-test/v0.1.0^{commit}') $(git -C "$p" rev-parse 'queue-test/v0.1.0^{commit}')"
  git -C "$p" tag -d cache-test/v0.1.0 queue-test/v0.1.0 >/dev/null
  git -C "$p" update-ref refs/heads/main "$main0" "$v"
  promote_order main
  promote main custom/pocs
  rc_is 0
  has "in production: custom/pocs: main and developer at ${v:0:12}, tagged cache-test/v0.1.0 queue-test/v0.1.0"
  has "closing check: passed"
  eq "resumed: main and every tag on the version commit" "$v $v $v" "$(git -C "$p" rev-parse main) $(
    git -C "$p" rev-parse 'cache-test/v0.1.0^{commit}') $(git -C "$p" rev-parse 'queue-test/v0.1.0^{commit}')"
  git -C "$p" tag -d cache-test/v0.1.0 queue-test/v0.1.0 >/dev/null
  git -C "$p" update-ref refs/heads/main "$main0" "$v"
  git -C "$p" reset -q --hard "$CASE_SHA"
  eq "back: developer, main and no tag" "$CASE_SHA $main0 developer" \
    "$(git -C "$p" rev-parse developer) $(git -C "$p" rev-parse main)$(git -C "$p" tag) $(git -C "$p" symbolic-ref --short HEAD)"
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
  run open "$W-placeholder" custom/pocs --branch feat/touch-cache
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
  run open "$W-two" custom/pocs --branch feat/two-pocs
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
  run open "$W-fail" custom/pocs --branch feat/cache-fails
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
  run open "$W-narrow" custom/pocs --branch feat/narrow
  c="$R/.work/clones/$W-narrow/custom--pocs"
  clone_commit "$c" "feat: narrow" cache-test/e.txt=e README.md="# POCs, edited"
  merge_gate gate "$W-narrow/custom--pocs" --item-test 'queue-test=true'
  rc_is 2
  has "--item-test queue-test: the branch does not change custom/pocs/queue-test"
  merge_gate gate "$W-narrow/custom--pocs" --item-test 'cache-test=test -f e.txt' --docs-only
  rc_is 2
  merge_gate gate "$W-narrow/custom--pocs" --item-test 'cache-test=test -f e.txt'
  rc_is 0
  has "tests: custom/pocs/cache-test: test -f e.txt"
  has "tests: the root of custom/pocs (README.md): no test, the index and the ignore rules"
  hasnt "tests: custom/pocs/queue-test"
  case_end "$W-narrow" feat/narrow back
  case_start
  run open "$W-root" custom/pocs --branch feat/root-only
  c="$R/.work/clones/$W-root/custom--pocs"
  clone_commit "$c" "chore: ignore a POC" .gitignore=excluded/
  merge_gate gate "$W-root/custom--pocs"
  rc_is 0
  has "SKIP tests: only the root of custom/pocs changed"
  case_end "$W-root" feat/root-only back
  case_start
  run open "$W-bare" custom/pocs --branch feat/bare-poc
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
# attention line naming aiwp update; the kind of each is custom.
chain_open_maps_an_item_to_its_type() {
  case_start
  run open "$W-both" custom/pocs/cache-test custom/pocs/queue-test --branch feat/both
  rc_is 0
  has "custom/pocs/cache-test: a folder of the repository custom/pocs (clone custom--pocs)"
  has "custom/pocs/queue-test: a folder of the repository custom/pocs (clone custom--pocs)"
  eq "one clone" "custom--pocs" "$(ls "$R/.work/clones/$W-both")"
  eq "from developer of the repository of the POCs" "$(csha custom/pocs developer)" "$(git -C "$R/.work/clones/$W-both/custom--pocs" rev-parse HEAD)"
  case_end "$W-both" feat/both back
  run open "$W-tool" custom/tools/log-viewer --branch feat/colors
  rc_is 0
  has "attention: custom/tools/log-viewer is not in the repository of its type yet: aiwp update brings it"
  eq "its own clone, from its developer" "$(csha custom/tools/log-viewer developer)" \
    "$(git -C "$R/.work/clones/$W-tool/custom--tools--log-viewer" rev-parse HEAD)"
  rm -rf "$R/.work/clones/$W-tool"
  run open "$W-none" custom/tools --branch feat/none
  rc_is 1
  has "custom/tools is not a repository yet"
  eq "the kind of the repository of the POCs" custom "$(python3 -I "$R/scripts/git-flow.py" kind custom/pocs)"
}

# Legacy compatibility: a tool that is a repository of its own (an older workspace, custom/tools not one repository
# yet) still enters its own developer through the gate with --test, main and its tags untouched, its merge log a folder
# of its own; afterwards its work folder and branch go.
chain_a_legacy_item_repository_merges_into_its_developer() {
  local c sha main0 tags0 remote
  remote="$(custom_remote custom/tools/log-viewer)"
  run open "$W-legacy" custom/tools/log-viewer --branch feat/log-colors
  rc_is 0
  c="$R/.work/clones/$W-legacy/custom--tools--log-viewer"
  eq "the base is developer" developer "$(git -C "$c" config aiwp.base)"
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

# A commit of another session on developer of the remote of custom/pocs: <file> in the folder of <item> and, unless the
# entry is none, an Unreleased entry under ### Added of <item>/CHANGELOG.md. Prints its sha.
type_push() { # item, file, entry or none
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b developer "$(custom_remote custom/pocs)" "$other"
  mkdir -p "$other/$1"
  printf '%s\n' "$2" >"$other/$1/$2"
  if [ "$3" != none ]; then
    python3 - "$other/$1/CHANGELOG.md" "$3" <<'PY'
import sys
path, entry = sys.argv[1:]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n### Added\n\n{entry}\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
  fi
  git -C "$other" add -A
  git -C "$other" commit -q -m "feat($1): $2"
  git -C "$other" push -q origin developer
  git -C "$other" rev-parse HEAD
}

# The refs of the remote of custom/pocs, one line.
type_refs() { git -C "$(custom_remote custom/pocs)" for-each-ref --format='%(refname) %(objectname)' | tr '\n' ' '; }

# BR-5, decision 6: the first promotion of the repository of the POCs, named by one of its items: the plan names the
# type and every item it releases (cache-test and queue-test, never tagged, changed after main; log-test, brought in
# with no CHANGELOG.md, a patch); a remote that refuses main moves nothing and tags nothing; then, on a remote with no
# atomic push, the run takes the version commit from its log and stops after developer; once main is taken, the same
# command pushes main and every tag, each annotated "<item> <X.Y.Z>".
chain_promote_an_item_promotes_its_type_and_resumes_with_every_tag() {
  local p="$R/custom/pocs" remote hook before v
  remote="$(custom_remote custom/pocs)"
  type_push log-test notes.txt none >/dev/null
  promote main --plan custom/pocs/cache-test
  rc_is 0
  has "custom/pocs/cache-test: an item of custom/pocs; the promotion is of that repository: every item changed since its last tag"
  has "custom/pocs: promote 3 item(s) from developer at"
  has "  cache-test: cache-test/v0.1.0 ("
  has "  log-test: log-test/v0.0.1 (1 commit(s) after main, no tag yet; Unreleased had no entries"
  has "no log-test/CHANGELOG.md: the version commit adds one"
  has "  queue-test: queue-test/v0.1.0 ("
  hook="$remote/hooks/update"
  # shellcheck disable=SC2016  # the hook's own $1, expanded when it runs
  printf '#!/usr/bin/env bash\ncase "$1" in refs/heads/main) echo "protected: $1" >&2; exit 1 ;; esac\nexit 0\n' >"$hook"
  chmod +x "$hook"
  before="$(type_refs)"
  promote_order main
  promote main custom/pocs/cache-test
  rc_is 1
  has "version: custom/pocs: cache-test/v0.1.0 log-test/v0.0.1 queue-test/v0.1.0, commit"
  has "nothing moved and nothing is tagged"
  eq "nothing moved" "$before" "$(type_refs)"
  git -C "$remote" config receive.advertiseAtomic false
  promote main custom/pocs
  rc_is 1
  has "made before this run (its log)"
  has "pushed refs/heads/developer"
  has "/promote main again pushes the rest"
  eq "no tag yet" "" "$(ctags custom/pocs)"
  rm -f "$hook"
  promote main custom/pocs
  rc_is 0
  has "in production: custom/pocs: main and developer at"
  has "closing check: passed"
  has "promotion done"
  v="$(csha custom/pocs developer)"
  eq "every tag on the remote" "cache-test/v0.1.0 log-test/v0.0.1 queue-test/v0.1.0" "$(ctags custom/pocs)"
  eq "main and each tag on the version commit" "$v $v $v $v" "$(csha custom/pocs main) $(csha custom/pocs cache-test/v0.1.0) \
$(csha custom/pocs log-test/v0.0.1) $(csha custom/pocs queue-test/v0.1.0)"
  eq "the message of a tag" "queue-test 0.1.0" "$(git -C "$remote" tag -l --format='%(contents:subject)' queue-test/v0.1.0)"
  eq "the checkout followed" "$v" "$(git -C "$p" rev-parse developer)"
  OUT="$(git -C "$remote" show main:log-test/CHANGELOG.md)"
  has "## [0.0.1] - "
  has "- feat(log-test): notes.txt"
  git -C "$remote" config receive.advertiseAtomic true
}

# AC-3, BR-5: cache-test and queue-test changed on developer, log-test unchanged since its tag: the plan, named by an
# item, lists the two released and log-test left out with why; the promotion of the type gives main and developer one
# version commit whose only changes are the two CHANGELOG.md made final, tags cache-test/v0.2.0 (an Added entry: a
# minor) and queue-test/v0.1.1 (no entry: a patch) on it, and no new tag of log-test; a second run publishes nothing.
chain_ac3_the_promotion_tags_each_changed_item() {
  local p="$R/custom/pocs" remote v tags0
  remote="$(custom_remote custom/pocs)"
  type_push cache-test hit.txt "- Cache hits." >/dev/null
  type_push queue-test retry.txt none >/dev/null
  promote main --plan custom/pocs/queue-test
  rc_is 0
  has "custom/pocs: promote 2 item(s) from developer at"
  has "  cache-test: cache-test/v0.2.0 (1 commit(s) since cache-test/v0.1.0; minor"
  has "  queue-test: queue-test/v0.1.1 (1 commit(s) since queue-test/v0.1.0; Unreleased had no entries"
  has "  left out: log-test (no change since log-test/v0.0.1)"
  promote_order main
  promote main custom/pocs
  rc_is 0
  has "version: custom/pocs: cache-test/v0.2.0 queue-test/v0.1.1, commit"
  has "in production: custom/pocs: main and developer at"
  has "tagged cache-test/v0.2.0 queue-test/v0.1.1"
  has "promotion done"
  v="$(csha custom/pocs developer)"
  eq "main at the version commit" "$v" "$(csha custom/pocs main)"
  eq "the two tags on it" "$v $v" "$(csha custom/pocs cache-test/v0.2.0) $(csha custom/pocs queue-test/v0.1.1)"
  eq "no new tag of log-test" "cache-test/v0.1.0 cache-test/v0.2.0 log-test/v0.0.1 queue-test/v0.1.0 queue-test/v0.1.1" \
    "$(ctags custom/pocs)"
  eq "the version commit" "chore(release): cache-test/v0.2.0 queue-test/v0.1.1" "$(git -C "$remote" log -1 --format=%s main)"
  eq "its only changes" "$(printf 'cache-test/CHANGELOG.md\nqueue-test/CHANGELOG.md')" \
    "$(git -C "$remote" diff-tree --no-commit-id --name-only -r main)"
  OUT="$(git -C "$remote" show main:cache-test/CHANGELOG.md)"
  has "## [0.2.0] - "
  has "- Cache hits."
  OUT="$(git -C "$remote" show main:queue-test/CHANGELOG.md)"
  has "## [0.1.1] - "
  has "- feat(queue-test): retry.txt"
  eq "the checkout followed" "$v" "$(git -C "$p" rev-parse developer)"
  tags0="$(ctags custom/pocs)"
  promote_order main
  promote main custom/pocs
  rc_is 0
  has "already in production: custom/pocs: main and developer at ${v:0:12}, tagged cache-test/v0.2.0 queue-test/v0.1.1; nothing pushed"
  eq "nothing new" "$tags0 $v" "$(ctags custom/pocs) $(csha custom/pocs main)"
}

# pocs-tools-type-repos: the workspace of the group "merge" with the scripts of the promotions and of creation, custom/
# (developer and main, ignoring the tool log-viewer) and that tool as a repository of its own (an older workspace,
# adopted), with no POC yet; then each step in order on it.
test_custom_type_repo_chain() {
  merge_fixture
  promote_tools
  custom_type_tools
  custom_repo custom yes '/tools/log-viewer/\n'
  custom_repo custom/tools/log-viewer yes
  chain_step chain_ac1_the_first_poc_makes_the_repository "AC-1: the first POC makes custom/pocs"
  chain_step chain_ac1_the_second_poc_enters_by_merge "AC-1: the second POC by its clone and /merge"
  chain_step chain_promote_with_no_remote_and_its_resume "BR-2, BR-5: a promotion with no remote, resumed"
  chain_step chain_the_repository_gets_its_remote "the remote of custom/pocs"
  chain_step chain_the_placeholder_on_developer_is_refused "decision 4: the placeholder of a POC on developer"
  chain_step chain_ac2_the_gate_tests_each_poc_touched "AC-2, BR-4: the gate tests each POC touched"
  chain_step chain_item_test_root_and_missing_command "decision 4: --item-test, the root, a missing command"
  chain_step chain_open_maps_an_item_to_its_type "BR-3, decision 3: open maps an item to its type"
  chain_step chain_a_legacy_item_repository_merges_into_its_developer "legacy: an item repository merges into its developer"
  chain_step chain_promote_an_item_promotes_its_type_and_resumes_with_every_tag "BR-5: an item promotes its type; resumed with every tag"
  chain_step chain_ac3_the_promotion_tags_each_changed_item "AC-3: a tag per changed item, none for the unchanged"
}

# product-urgent-fixes BR-4: custom/, a POC and a tool have no qa: a fix-qa/ or fix-main/ branch of one is refused
# before any clone; a tool with no developer yet (before the adoption) starts an ordinary branch from main, as before,
# with no attention line about the flow.
test_custom_no_fix_branches_and_the_pre_adoption_base() {
  custom_fixture
  run open "$W" custom/pocs/cache-test --branch fix-qa/cache-miss
  rc_is 1
  has "is not of the flow of custom/"
  has "nothing was created"
  run open "$W" custom --branch fix-main/team-notes
  rc_is 1
  has "fix-main/<slug> branch is not of the flow"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  run open "$W" custom/tools/log-viewer --branch feat/colors
  rc_is 0
  hasnt "attention: custom/tools/log-viewer has no developer"
  eq "before the adoption the base is main" main "$(git -C "$R/.work/clones/$W/custom--tools--log-viewer" config aiwp.base)"
  eq "the kind of a project" project "$(python3 -I "$R/scripts/git-flow.py" kind billing-api)"
  eq "the kind of a tool" custom "$(python3 -I "$R/scripts/git-flow.py" kind custom/tools/log-viewer/)"
}

# product-urgent-fixes BR-4, AC-6: developer of custom/ ahead of main: /promote main custom gives main the version
# commit with the final tag v1.1.0, developer too, in one push; no rc tag, no qa; the checkout of custom/ follows; the
# read-only copy of main the stacks start from (.work/custom-main/) holds the new main (AC-6, BR-6); a second run has
# nothing to promote and leaves the copy as it is.
test_custom_promote_main_custom_gives_a_final_tag_and_no_rc() {
  custom_fixture
  local v
  custom_push custom notes.txt "- Team notes." >/dev/null
  promote main --plan custom
  rc_is 0
  has "custom: promote v1.1.0 from developer at"
  promote main custom
  rc_is 1
  has "no /promote from this session yet"
  promote_order main
  promote main custom
  rc_is 0
  has "in production: custom: main and developer at"
  has "closing check: passed"
  has "promotion done"
  has "copy of main: custom/ at "
  v="$(csha custom v1.1.0)"
  eq "main at the final tag" "$v" "$(csha custom main)"
  eq "developer at the version commit" "$v" "$(csha custom developer)"
  eq "no rc tag, no qa" "v1.0.0 v1.1.0 none" "$(ctags custom) $(csha custom qa)"
  eq "the version commit" "chore(release): v1.1.0" "$(git -C "$(custom_remote custom)" log -1 --format=%s main)"
  OUT="$(git -C "$(custom_remote custom)" show main:CHANGELOG.md)"
  has "## [1.1.0] - "
  has "- Team notes."
  eq "the checkout of custom/ followed" "$v" "$(git -C "$R/custom" rev-parse developer)"
  eq "the copy holds the new main" "$v" "$(cat "$R/.work/custom-main/.aiwp-commit")"
  OUT="$(cat "$R/.work/custom-main/CHANGELOG.md")"
  has "## [1.1.0] - "
  [ -e "$R/.work/custom-main/notes.txt" ]; check "the promoted file is in the copy" $?
  eq "the order is spent" 1 "$(grep -c '^promoted' "$R/.history/merge-orders/promote/$PSESSION")"
  promote_order main
  promote main custom
  rc_is 0
  has "already in production: custom: main and developer at ${v:0:12}, tagged v1.1.0; nothing pushed"
  hasnt "copy of main:"
  eq "still one final tag" "v1.0.0 v1.1.0" "$(ctags custom)"
}

# product-urgent-fixes BR-4: a POC whose Unreleased is empty is promoted as a patch with its commit subjects; a remote
# that refuses main moves nothing and tags nothing; once it takes it, the same command reuses the version commit it
# made.
test_custom_promote_main_a_poc_resumes_after_a_refused_push() {
  custom_fixture
  local before hook
  custom_push custom/pocs/cache-test miss.txt none >/dev/null
  hook="$(custom_remote custom/pocs/cache-test)/hooks/update"
  # shellcheck disable=SC2016  # the hook's own $1, expanded when it runs
  printf '#!/usr/bin/env bash\ncase "$1" in refs/heads/main) echo "protected: $1" >&2; exit 1 ;; esac\nexit 0\n' >"$hook"
  chmod +x "$hook"
  before="$(git -C "$(custom_remote custom/pocs/cache-test)" for-each-ref --format='%(refname) %(objectname)' | tr '\n' ' ')"
  promote_order main
  promote main custom/pocs/cache-test/
  rc_is 1
  has "version: custom/pocs/cache-test: v1.0.1"
  has "nothing moved and nothing is tagged"
  eq "nothing moved" "$before" "$(git -C "$(custom_remote custom/pocs/cache-test)" for-each-ref --format='%(refname) %(objectname)' | tr '\n' ' ')"
  rm -f "$hook"
  promote main custom/pocs/cache-test
  rc_is 0
  has "made before this run (its log)"
  has "promotion done"
  OUT="$(git -C "$(custom_remote custom/pocs/cache-test)" show v1.0.1:CHANGELOG.md)"
  has "## [1.0.1] - "
  has "- feat: miss.txt"
}

# BR-2 of bugfix-flow: a target of custom/ on a remote with no atomic push gets developer first, then main, then the
# tag, each checked on the remote; stopped after developer (main refused), the same command takes the version commit
# from developer and pushes the rest.
test_custom_promote_main_no_atomic_push_resumes_halfway() {
  custom_fixture
  local remote hook dev1
  custom_push custom/pocs/cache-test miss.txt none >/dev/null
  remote="$(custom_remote custom/pocs/cache-test)"
  git -C "$remote" config receive.advertiseAtomic false
  hook="$remote/hooks/update"
  # shellcheck disable=SC2016  # the hook's own $1, expanded when it runs
  printf '#!/usr/bin/env bash\ncase "$1" in refs/heads/main) echo "protected: $1" >&2; exit 1 ;; esac\nexit 0\n' >"$hook"
  chmod +x "$hook"
  promote_order main
  promote main custom/pocs/cache-test
  rc_is 1
  has "pushed refs/heads/developer"
  has "stopped after 1 of 3 refs"
  has "/promote main again pushes the rest"
  dev1="$(git -C "$remote" rev-parse developer)"
  eq "no tag yet" "" "$(git -C "$remote" tag --list v1.0.1)"
  rm -f "$hook"
  promote main custom/pocs/cache-test
  rc_is 0
  has "promotion done"
  eq "main and the tag on the version commit" "$dev1 $dev1" \
    "$(git -C "$remote" rev-parse main) $(git -C "$remote" rev-parse 'v1.0.1^{commit}')"
  git -C "$remote" config receive.advertiseAtomic true
}

# The index of the requests of custom/ (data root custom): each request "<name> <repo>=<sha>[,<repo>=<sha>...]" written
# in to-do/, added, moved to dev and given its repos, as /merge leaves it; committed on developer of custom/ and pushed.
custom_requests() { # request specs...
  local spec name pairs repos pair
  mkdir -p "$R/custom/requests/to-do"
  for spec in "$@"; do
    name="${spec%% *}"
    pairs="${spec#* }"
    repos=""
    for pair in ${pairs//,/ }; do repos+="${repos:+,}{\"name\":\"${pair%%=*}\",\"sha\":\"${pair#*=}\"}"; done
    printf '# %s\n\nRequested.\n' "$name" >"$R/custom/requests/to-do/$name.md"
    pix add request "$name" "summary=the $name request" >/dev/null
    pix move "$name" dev >/dev/null
    pix set "$name" "repos=[$repos]" >/dev/null
  done
  git -C "$R/custom" add requests
  git -C "$R/custom" commit -q -m "requests"
  git -C "$R/custom" push -q origin developer
}

# product-urgent-fixes BR-3 (step3 defect): a request whose one repository is a POC of its own, merged (in dev), goes
# from dev straight to main once /promote main <poc> brings its sha to main: one commit of custom/ "promote 1 requests
# to main", pushed; a request with the POC and a project stays in dev (the path of the project, dev -> qa -> main);
# the same promotion again moves nothing twice.
test_custom_promote_main_a_poc_moves_its_requests_to_main() {
  custom_fixture
  local hit api
  hit="$(custom_push custom/pocs/cache-test hit.txt "- Cache hits.")"
  api="$(git -C "$R/projects/billing-api" rev-parse developer)"
  custom_requests "hit custom/pocs/cache-test=$hit" "mixed custom/pocs/cache-test=$hit,billing-api=$api"
  promote_order main
  promote main custom/pocs/cache-test
  rc_is 0
  has "in production: custom/pocs/cache-test: main and developer at"
  has "requests to main: committed in custom/"
  has "  request:hit"
  hasnt "  request:mixed"
  has "closing check: passed"
  eq "the POC's request in main" main "$(pstatus hit)"
  eq "the mixed request stays in dev" dev "$(pstatus mixed)"
  eq "one commit of the move" "chore(requests): promote 1 requests to main" "$(git -C "$R/custom" log -1 --format=%s)"
  eq "the commit: the move of hit alone" "$(printf 'M\trequests/index.json\nR100\trequests/dev/hit.md\trequests/main/hit.md')" \
    "$(git -C "$R/custom" show -M --format= --name-status HEAD | sort)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(csha custom developer)"
  OUT="$(pix check)"
  eq "check" OK "$OUT"
  promote_order main
  promote main custom/pocs/cache-test
  rc_is 0
  has "requests to main: none reached"
  eq "the request moved once" 1 "$(promotes)"
}

# product-urgent-fixes BR-4: the refusals of /promote for the kind custom: a target with no developer (the adoption
# first), a project and a target in one call, promote qa of a target, an option of a project; promote main --plan with
# no target lists the targets after the projects.
test_custom_promote_refusals_and_the_listing() {
  custom_fixture
  promote_order main
  promote main custom/tools/log-viewer
  rc_is 1
  has "has not adopted the git flow yet; aiwp update adopts it"
  promote main custom billing-api
  rc_is 2
  has "never both in one call"
  promote main custom --untested custom
  rc_is 2
  has "no candidate and no suite of a project"
  promote qa custom/pocs/cache-test
  rc_is 2
  has "has no qa"
  promote main --plan
  rc_is 0
  has "route: developer -> main (the kind custom"
  has "custom/tools/log-viewer: left out (no developer"
  has "custom: left out (nothing to promote"
}

# product-urgent-fixes BR-5: a clone of custom/ itself with no --test: the tests of what changed by kind, the rules
# configuration built on the clone (its warnings are WARNING lines of the audit, never a refusal).
test_custom_gate_of_custom_runs_the_checks_by_kind() {
  custom_fixture
  local c
  cp "$SCRIPTS/rules-config.py" "$R/scripts/"
  cp -R "$SCRIPTS/../rules" "$R/rules"
  cp "$SCRIPTS/../AGENTS.md" "$R/AGENTS.md"
  run open "$W" custom --branch feat/team-rules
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

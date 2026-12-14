# shellcheck shell=bash
# The group "custom" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: run, has, hasnt, rc_is,
# check, eq, commit_as, in_session; merge_fixture, merge_gate, merge_order of the group "merge"; promote_tools,
# promote, promote_order of the group "promote"): the kind custom of the flow (scripts/git-flow.json "kinds"), custom/
# itself, a POC and a tool of their own, which follow the flow with no qa: a work branch from developer, /merge into
# developer (scripts/aiwp-gate.sh), and /promote main <target> from developer straight to main with a final tag
# (scripts/lib/flow-direct.sh, scripts/flow-direct.py). Every remote is a bare repository of the test; nothing is
# published. Names are invented (cache-test, log-viewer).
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

# product-urgent-fixes BR-4, AC-5: a POC of its own with developer: its work branch starts from developer, /merge
# takes it into developer only, main and the tags do not move, and its merge log has a folder of its own.
test_custom_a_poc_branch_enters_developer_and_main_stays() {
  custom_fixture
  local c sha main0 tags0
  run open "$W" custom/pocs/cache-test --branch feat/cache-hit
  rc_is 0
  hasnt "attention: custom/pocs/cache-test has no developer"
  c="$R/.work/clones/$W/custom--pocs--cache-test"
  eq "the base is developer" developer "$(git -C "$c" config aiwp.base)"
  eq "from the tip of developer" "$(csha custom/pocs/cache-test developer)" "$(git -C "$c" rev-parse HEAD)"
  commit_as in_session "$c" hit.txt hit
  main0="$(csha custom/pocs/cache-test main)"
  tags0="$(ctags custom/pocs/cache-test)"
  merge_gate gate "$W/custom--pocs--cache-test" --test "test -f hit.txt"
  rc_is 0
  has "== 1/6 base: developer of custom/pocs/cache-test"
  sha="$(git -C "$c" rev-parse HEAD)"
  merge_order
  merge_gate gate --merge "$W/custom--pocs--cache-test" "$sha"
  rc_is 0
  has "closing check: passed"
  eq "developer took the sha phase 1 judged" "$sha" "$(csha custom/pocs/cache-test developer)"
  eq "main did not move" "$main0" "$(csha custom/pocs/cache-test main)"
  eq "no tag" "$tags0" "$(ctags custom/pocs/cache-test)"
  [ -d "$R/.work/merges/custom--pocs--cache-test" ]; check "the merge log of the POC has a folder of its own" $?
}

# product-urgent-fixes BR-4: custom/, a POC and a tool have no qa: a fix-qa/ or fix-main/ branch of one is refused
# before any clone; a tool with no developer yet (before the adoption) starts an ordinary branch from main, as before,
# with no attention line.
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
  hasnt "attention:"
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

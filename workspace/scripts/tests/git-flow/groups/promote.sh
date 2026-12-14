# shellcheck shell=bash
# The group "promote" of scripts/tests/git-flow/test-git-flow.sh, sourced by it (its helpers: run, has, hasnt, rc_is,
# rc_not, eq, check, in_session, outside; and merge_fixture, merge_gate, merge_order of the group "merge"): /promote qa
# (scripts/aiwp-flow.sh promote, through scripts/aiwp-cmds.sh) in a throwaway workspace of three projects, each repo
# with a bare remote of the test: billing-sdk (a plain repo, unchanged since v1.0.0), acme (a root repo holding
# acme/billing-api, which depends on the SDK by its package.json) and globex (a plain folder holding globex/shop-web).
# Nothing is published: the remotes are folders, the tests are commands of the test.
# Run: bash scripts/tests/git-flow/test-git-flow.sh --group promote
# check takes the status of the test right before it, and OUT and RC are read by the helpers of the suite: SC2319 and
# SC2034 do not apply.
# shellcheck disable=SC2319,SC2034

PSESSION="sess-promote"

# A repo of projects/<1> with its bare remote $BASE/remotes.$CURRENT/<1 with / as ->.git: main, qa and developer at
# v1.0.0 (its CHANGELOG.md with the final section [1.0.0]), then on developer the commits of the extra file <2> with
# the Unreleased entry <3> (none: developer stays at qa). The checkout stays on developer.
promote_repo() { # path, file, entry ("### Added|- Login.")
  local p="$R/projects/$1" remote
  remote="$(promote_remote "$1")"
  mkdir -p "$p"
  git init -q --bare -b main "$remote"
  git init -q -b main "$p"
  printf '# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-01-01\n\n### Added\n\n- First release.\n' >"$p/CHANGELOG.md"
  [ ! -f "$p/.gitignore.pending" ] || mv "$p/.gitignore.pending" "$p/.gitignore"
  git -C "$p" add -A
  git -C "$p" commit -q -m "feat: first release"
  git -C "$p" tag -a -m v1.0.0 v1.0.0
  git -C "$p" branch -q qa
  git -C "$p" switch -q -c developer
  if [ -n "${2:-}" ]; then
    printf '%s\n' "$2" >"$p/$2"
    python3 - "$p/CHANGELOG.md" "${3%%|*}" "${3#*|}" <<'PY'
import sys
path, category, entry = sys.argv[1:]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n{category}\n\n{entry}\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
    git -C "$p" add -A
    git -C "$p" commit -q -m "feat: $2"
  fi
  git -C "$p" remote add origin "$remote"
  git -C "$p" push -q origin main qa developer v1.0.0
  git -C "$p" fetch -q origin
}
promote_remote() { echo "$BASE/remotes.$CURRENT/${1//\//-}.git"; }

# The scripts of the promotions, the fixes and the adoption (scripts/aiwp-flow.sh, its Python and its libraries) in the workspace R.
promote_tools() {
  local f
  mkdir -p "$R/scripts/lib"
  cp "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-flow.sh" "$SCRIPTS/git-flow.py" "$SCRIPTS/git-flow.json" "$SCRIPTS/index.py" \
    "$SCRIPTS/index.schema.json" "$SCRIPTS/custom-repos.sh" "$SCRIPTS/flow-migration.schema.json" "$R/scripts/"
  for f in flow-projects flow-deps flow-version flow-promote flow-production flow-refs flow-bugfix flow-adopt flow-docs flow-direct \
    flow-migration; do
    cp "$SCRIPTS/$f.py" "$R/scripts/"
  done
  # The stub of scripts/validate.sh (the standard of the documents of /promote main): it records each call and the
  # files listed in validate.log, and its markdown check fails on each line of a listed file that holds BADMD, named
  # as markdownlint names a finding.
  cat >"$R/scripts/validate.sh" <<'STUB'
#!/usr/bin/env bash
ws="$(cd "$(dirname "$0")/.." && pwd)"
echo "validate $*" >>"$ws/validate.log"
list=""
while [ $# -gt 0 ]; do
  [ "$1" != --files ] || list="$2"
  shift
done
bad=0
if [ -n "$list" ]; then
  while IFS= read -r f; do
    echo "listed $f" >>"$ws/validate.log"
    for n in $(grep -n BADMD "$ws/$f" | cut -d: -f1); do
      echo "$f:$n error MD999/badmd out of standard"
      bad=1
    done
  done <"$list"
fi
if [ "$bad" = 1 ]; then echo "FAIL markdown"; exit 1; fi
echo "PASS markdown"
STUB
  for f in projects flow-hooks flow-merge flow-lock flow-close flow-tag flow-pr flow-production flow-cycle flow-commit flow-order flow-bugfix \
    flow-down flow-adopt flow-direct index-driver flow-migration; do
    cp "$SCRIPTS/lib/$f.sh" "$R/scripts/lib/"
  done
}

# The workspace: the scripts of the promotion and the three projects.
promote_fixture() {
  R="$BASE/ws.$CURRENT"
  rm -rf "$R" "$BASE/remotes.$CURRENT" "$BASE/tests.$CURRENT.log"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp" "$BASE/remotes.$CURRENT"
  promote_tools
  mkdir -p "$R/projects/billing-sdk"
  printf '{"name": "@acme/billing-sdk", "version": "1.0.0"}\n' >"$R/projects/billing-sdk/package.json"
  promote_repo billing-sdk
  mkdir -p "$R/projects/acme"
  printf 'billing-api/\n' >"$R/projects/acme/.gitignore.pending"
  promote_repo acme
  mkdir -p "$R/projects/acme/billing-api"
  printf '{"name": "billing-api", "dependencies": {"@acme/billing-sdk": "^1.0.0"}}\n' >"$R/projects/acme/billing-api/package.json"
  promote_repo acme/billing-api login.txt "### Added|- Login with a one-time code."
  promote_repo globex/shop-web cart.txt "### Fixed|- The cart keeps its items."
}

# aiwp-cmds.sh promote as the session runs it; output in OUT, status in RC.
promote() {
  OUT="$(cd "$R" && in_flow env CLAUDE_CODE_SESSION_ID="$PSESSION" bash "$R/scripts/aiwp-cmds.sh" promote "$@" 2>&1)"
  RC=$?
}
# The person's /promote <environment> in that session, as the UserPromptSubmit hook records it.
promote_order() {
  mkdir -p "$R/.history/merge-orders/promote"
  printf 'order\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${1:-qa}" >>"$R/.history/merge-orders/promote/$PSESSION"
}
# The test command of a repo: records the commit it ran on, and needs the file the repo adds.
promote_test() { # repo, file
  printf '%s=git rev-parse HEAD >>%s && test -f %s' "$1" "$BASE/tests.$CURRENT.log" "${2:-CHANGELOG.md}"
}
promote_all() {
  promote qa acme globex --test "$(promote_test acme/billing-api login.txt)" --test "$(promote_test globex/shop-web cart.txt)" \
    --untested acme
}
# custom/ as a git repo with a bare remote of the test, its requests indexed (index-json part 3): each request
# "<name> <repo>=<sha>[,<repo>=<sha>...]" written in to-do/, added, moved to dev and given its repos, as /merge leaves
# it; committed and pushed.
promote_custom() { # request specs...
  local custom="$R/custom" spec name pairs repos pair new=1
  [ ! -e "$custom/.git" ] || new=0
  mkdir -p "$custom/requests/to-do"
  if [ "$new" = 1 ]; then
    git init -q -b main "$custom"
    git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  fi
  printf '/requests/index.json merge=aiwp-index\n' >"$custom/.gitattributes"
  for spec in "$@"; do
    name="${spec%% *}"
    pairs="${spec#* }"
    repos=""
    for pair in ${pairs//,/ }; do repos+="${repos:+,}{\"name\":\"${pair%%=*}\",\"sha\":\"${pair#*=}\"}"; done
    printf '# %s\n\nRequested.\n' "$name" >"$custom/requests/to-do/$name.md"
    pix add request "$name" "summary=the $name request" >/dev/null
    pix move "$name" dev >/dev/null
    pix set "$name" "repos=[$repos]" >/dev/null
  done
  git -C "$custom" add -A
  git -C "$custom" commit -q -m "requests"
  [ "$new" = 0 ] || git -C "$custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$custom" push -q -u origin main
}
# The index script on custom/ of the workspace R, from its root.
pix() { (cd "$R" && AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B scripts/index.py --root custom "$@" 2>&1); }
# The status of a request in the index of custom/.
pstatus() { pix show "$1" | sed -n 's/^status: //p'; }
# The commits of custom/ that promote requests.
promotes() { git -C "$R/custom" log --format=%s | grep -c '^chore(requests): promote ' || true; }
# A ref of the remote of a repo (peeled for a tag), or none.
rsha() { git -C "$(promote_remote "$1")" rev-parse -q --verify "$2^{commit}" 2>/dev/null || echo none; }
# A file as committed on a ref of the remote of a repo.
rshow() { git -C "$(promote_remote "$1")" show "$2:$3" 2>/dev/null; }
# The heads and tags of the remote of a repo, one line.
rrefs() { git -C "$(promote_remote "$1")" for-each-ref --format='%(refname) %(objectname)' | tr '\n' ' '; }
# A commit pushed to a branch of the remote of a repo from elsewhere (another session's merge), outside any session.
promote_push_elsewhere() { # repo, branch, file, changelog entry or none
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b "$2" "$(promote_remote "$1")" "$other"
  printf '%s\n' "$3" >"$other/$3"
  if [ -n "${4:-}" ]; then
    python3 - "$other/CHANGELOG.md" "$4" <<'PY'
import sys
path, entry = sys.argv[1:]
text = open(path, encoding='utf-8').read()
text = text.replace('## [Unreleased]\n', f'## [Unreleased]\n\n### Fixed\n\n{entry}\n', 1)
open(path, 'w', encoding='utf-8').write(text)
PY
  fi
  git -C "$other" add -A
  git -C "$other" commit -q -m "fix: $3"
  git -C "$other" push -q origin "$2"
  git -C "$other" rev-parse HEAD
}
# A server hook of the remote of a repo that refuses the refs matching a pattern (a protected branch); none: removed.
promote_refuse() { # repo, pattern
  local hook
  hook="$(promote_remote "$1")/hooks/update"
  if [ -z "${2:-}" ]; then
    rm -f "$hook"
    return
  fi
  # shellcheck disable=SC2016  # the hook's own $1, expanded when it runs
  printf '#!/usr/bin/env bash\ncase "$1" in %s) echo "protected: $1" >&2; exit 1 ;; esac\nexit 0\n' "$2" >"$hook"
  chmod +x "$hook"
}
# The state a run of an older version left (a ref pushed on its own) or a move by hand: developer of the remote of a
# repo at the version commit <tag> the last promote made (its "version:" line in OUT), qa not. Prints that commit.
promote_left_developer() { # repo, tag
  local v
  v="$(printf '%s\n' "$OUT" | sed -n "s|^version: projects/$1: $2, commit \([0-9a-f]*\) .*|\1|p")"
  v="$(git -C "$R/projects/$1" rev-parse "$v^{commit}")"
  git -C "$R/projects/$1" push -q origin "$v:refs/heads/developer"
  printf '%s\n' "$v"
}

# AC-5: two projects, one of them depending on an unchanged SDK: only the builds given ran, on the commit that
# was tagged; each changed repo has its rc section and its tag on its qa commit; the SDK reuses its tag and none of its
# branches moved; the project root repo gets its version with the Components table; the output names fixed commits.
test_promote_qa_two_projects_and_an_unchanged_sdk() {
  promote_fixture
  local sdk0 api web root
  sdk0="$(rrefs billing-sdk)"
  promote qa --plan
  rc_is 0
  has "to promote: 2 project(s)"
  has "billing-sdk: qa already holds developer"
  promote qa --plan acme globex
  rc_is 0
  has "joins: billing-sdk (projects/acme/billing-api -> projects/billing-sdk"
  has "projects/billing-sdk (joined): reuse v1.0.0"
  has "projects/acme/billing-api (selected): promote v1.1.0-rc.1"
  has "projects/globex/shop-web (selected): promote v1.0.1-rc.1"
  has "projects/acme (selected): promote v1.1.0-rc.1"
  eq "the plan moves nothing" "$sdk0" "$(rrefs billing-sdk)"
  promote_order
  promote_all
  rc_is 0
  has "promotion done"
  has "closing check: passed"
  api="$(rsha acme/billing-api v1.1.0-rc.1)"
  web="$(rsha globex/shop-web v1.0.1-rc.1)"
  root="$(rsha acme v1.1.0-rc.1)"
  has "projects/acme/billing-api: v1.1.0-rc.1 at $api"
  has "projects/globex/shop-web: v1.0.1-rc.1 at $web"
  has "projects/acme: v1.1.0-rc.1 at $root"
  has "projects/billing-sdk: reused v1.0.0 at $(rsha billing-sdk v1.0.0)"
  eq "the SDK: no branch moved, no tag made" "$sdk0" "$(rrefs billing-sdk)"
  for repo in acme/billing-api globex/shop-web acme; do
    case "$repo" in acme/billing-api) sha="$api" ;; globex/shop-web) sha="$web" ;; *) sha="$root" ;; esac
    eq "$repo: qa at the tagged commit" "$sha" "$(rsha "$repo" qa)"
    eq "$repo: developer at the same commit" "$sha" "$(rsha "$repo" developer)"
    eq "$repo: main untouched" "$(rsha "$repo" v1.0.0)" "$(rsha "$repo" main)"
    eq "$repo: the version commit" "chore(release): $(git -C "$(promote_remote "$repo")" describe --tags --exact-match "$sha")" \
      "$(git -C "$(promote_remote "$repo")" log -1 --format=%s "$sha")"
    eq "$repo: an annotated tag" tag "$(git -C "$(promote_remote "$repo")" cat-file -t "refs/tags/$(git -C "$(promote_remote "$repo")" describe --tags --exact-match "$sha")")"
    eq "$repo: the local qa follows" "$sha" "$(git -C "$R/projects/$repo" rev-parse qa)"
    eq "$repo: the checkout on developer, clean" "developer " "$(git -C "$R/projects/$repo" symbolic-ref --short HEAD) $(git -C "$R/projects/$repo" status --porcelain --untracked-files=no)"
  done
  rshow acme/billing-api qa CHANGELOG.md | grep -q '^## \[1.1.0-rc.1\] - [0-9-]*$'
  check "billing-api: the rc section" $?
  rshow acme/billing-api qa CHANGELOG.md | grep -q '^## \[Unreleased\]$'
  check "billing-api: an empty Unreleased on top" $?
  rshow globex/shop-web qa CHANGELOG.md | grep -q '^## \[1.0.1-rc.1\]'
  check "shop-web: a patch candidate" $?
  rshow acme qa CHANGELOG.md | grep -q '^| billing-api | 1.1.0-rc.1 | \[changelog\](billing-api/CHANGELOG.md) |$'
  check "acme: the Components table" $?
  rshow acme qa CHANGELOG.md | grep -q '^- Components: billing-api 1.1.0-rc.1.$'
  check "acme: its entry" $?
  # Only the builds given ran, each once, on the commit that was then tagged.
  eq "the tests ran on the tagged commits" "$(printf '%s\n' "$api" "$web" | sort)" "$(sort "$BASE/tests.$CURRENT.log")"
  [ ! -e "$R/.work/release-tests/acme--billing-api" ]
  check "the worktree of the tests is gone" $?
  [ ! -e "$R/.work/merges/acme--billing-api/.lock" ]
  check "the lock is freed" $?
  grep -q "	tagged	done	tag=v1.1.0-rc.1 sha=$api" "$R/.work/merges/acme--billing-api/promote-qa.log"
  check "the log" $?
}

# AC-6: two promotions in one cycle with merges in between: the merges do not reach qa before the second promotion,
# rc.1 stays on its commit, and the rc section is renamed in place.
test_promote_qa_twice_in_one_cycle() {
  promote_fixture
  local rc1 merged log
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 0
  rc1="$(rsha globex/shop-web v1.0.1-rc.1)"
  merged="$(promote_push_elsewhere globex/shop-web developer pay.txt "- Payment retries once.")"
  eq "a merge into developer does not reach qa" "$rc1" "$(rsha globex/shop-web qa)"
  promote qa globex --test "$(promote_test globex/shop-web pay.txt)"
  rc_is 1
  has "the last /promote already ended in a promotion"
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web pay.txt)"
  rc_is 0
  has "projects/globex/shop-web: v1.0.1-rc.2 at"
  eq "rc.1 still on its commit" "$rc1" "$(rsha globex/shop-web v1.0.1-rc.1)"
  eq "qa at rc.2" "$(rsha globex/shop-web v1.0.1-rc.2)" "$(rsha globex/shop-web qa)"
  git -C "$(promote_remote globex/shop-web)" merge-base --is-ancestor "$merged" qa
  check "the merge reached qa with rc.2" $?
  log="$(rshow globex/shop-web qa CHANGELOG.md)"
  eq "one candidate section, renamed in place" "## [1.0.1-rc.2]" "$(printf '%s\n' "$log" | grep '^## \[1' | grep -v '1.0.0' | cut -d' ' -f1-2)"
  printf '%s\n' "$log" | grep -q '^- Payment retries once.$'
  check "the new entry" $?
  printf '%s\n' "$log" | grep -q '^- The cart keeps its items.$'
  check "the entry of rc.1 kept" $?
  # A project root repo: its version follows its repos, its Components table renamed in place with them.
  local root1
  promote_order
  promote qa acme --test "$(promote_test acme/billing-api login.txt)" --untested acme
  rc_is 0
  root1="$(rsha acme v1.1.0-rc.1)"
  promote_push_elsewhere acme/billing-api developer otp.txt "- One-time codes expire." >/dev/null
  promote_order
  promote qa acme --test "$(promote_test acme/billing-api otp.txt)" --untested acme
  rc_is 0
  has "projects/acme: v1.1.0-rc.2 at"
  has "projects/billing-sdk: reused v1.0.0"
  log="$(rshow acme qa CHANGELOG.md)"
  eq "acme: one candidate section" "## [1.1.0-rc.2]" "$(printf '%s\n' "$log" | grep '^## \[1' | grep -v '1.0.0' | cut -d' ' -f1-2)"
  eq "acme: one Components table, with the new version" "1 | billing-api | 1.1.0-rc.2 | [changelog](billing-api/CHANGELOG.md) |" \
    "$(printf '%s\n' "$log" | grep -c '^### Components$') $(printf '%s\n' "$log" | grep '^| billing-api')"
  eq "acme rc.1 still on its commit" "$root1" "$(rsha acme v1.1.0-rc.1)"
  eq "acme qa at rc.2" "$(rsha acme v1.1.0-rc.2)" "$(rsha acme qa)"
}

# AC-9 (the qa promotion): interrupted after each step and run again under the same /promote: it goes on from where it
# stopped, with no tag duplicated, no version changed twice, no test run twice; its request stays in dev while the
# publication is not whole, then moves to qa once (index-json part 3, the assumed decision: right after the
# publication).
test_promote_qa_resumes_after_each_step() {
  promote_fixture
  local remote v dev0 qa0
  remote="$(promote_remote globex/shop-web)"
  dev0="$(rsha globex/shop-web developer)"
  promote_custom "cart globex/shop-web=$dev0"
  qa0="$(rsha globex/shop-web qa)"
  # 1. The remote refuses qa: the atomic push moves nothing, no tag; a remote left with developer at the version
  # commit and qa not (an older run, or by hand) is the state the next steps resume from.
  promote_refuse globex/shop-web "refs/heads/qa"
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  eq "developer did not move" "$dev0" "$(rsha globex/shop-web developer)"
  eq "qa did not move" "$qa0" "$(rsha globex/shop-web qa)"
  eq "no tag on the remote" none "$(rsha globex/shop-web v1.0.1-rc.1)"
  eq "no local tag" "" "$(git -C "$R/projects/globex/shop-web" tag --list v1.0.1-rc.1)"
  eq "a promotion stopped before its publication moves no request" dev "$(pstatus cart)"
  v="$(promote_left_developer globex/shop-web v1.0.1-rc.1)"
  # 2. Again, with the tags refused: qa and the tag refused together, no new version commit, no test again.
  promote_refuse globex/shop-web "refs/tags/*"
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "passed before this run"
  eq "developer: no second version commit" "$v" "$(rsha globex/shop-web developer)"
  eq "qa still where it was" "$qa0" "$(rsha globex/shop-web qa)"
  eq "still no tag" none "$(rsha globex/shop-web v1.0.1-rc.1)"
  eq "the tests ran once" 1 "$(grep -c . "$BASE/tests.$CURRENT.log")"
  # 3. Again, everything taken: the tag on that commit; the requests get their line.
  promote_refuse globex/shop-web
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 0
  has "promotion done"
  eq "the tag on the version commit" "$v" "$(rsha globex/shop-web v1.0.1-rc.1)"
  eq "one rc section" 1 "$(rshow globex/shop-web qa CHANGELOG.md | grep -c '^## \[1.0.1-rc')"
  eq "the request moved to qa" qa "$(pstatus cart)"
  has "requests to qa: committed in custom/"
  has "  request:cart"
  eq "one commit of the move" "chore(requests): promote 1 requests to qa" "$(git -C "$R/custom" log -1 --format=%s)"
  eq "committed in custom/" "" "$(git -C "$R/custom" status --porcelain)"
  eq "pushed" "$(git -C "$R/custom" rev-parse HEAD)" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  eq "no Published line" 0 "$(grep -c '^Published in qa' "$R/custom/requests/qa/cart.md")"
  OUT="$(pix show cart)"
  has "repo: globex/shop-web ${dev0:0:12} tag v1.0.1-rc.1"
  has "missing: globex/shop-web (not in main yet): it stays in qa until every one is in main"
  # 4. The remote done, the local refs not (a stop before they followed): a new /promote ends it, nothing new made.
  git -C "$R/projects/globex/shop-web" update-ref refs/heads/qa "$qa0"
  git -C "$R/projects/globex/shop-web" tag -d v1.0.1-rc.1 >/dev/null
  promote_order
  promote qa globex
  rc_is 0
  has "requests to qa: none reached"
  eq "the request moved once" "1 " "$(promotes) $(git -C "$R/custom" status --porcelain)"
  has "projects/globex/shop-web: v1.0.1-rc.1 at $v"
  # e2e of git-flow: a repo the plan marks done is said already promoted, never promoted again.
  has "already promoted: projects/globex/shop-web: developer and qa at ${v:0:12}, tagged v1.0.1-rc.1; nothing pushed"
  eq "a done repo is not said promoted" 0 "$(printf '%s\n' "$OUT" | grep -c '^promoted: projects/globex/shop-web')"
  eq "the local qa follows" "$v" "$(git -C "$R/projects/globex/shop-web" rev-parse qa)"
  eq "the local tag is the remote's" "$(git -C "$remote" rev-parse v1.0.1-rc.1)" "$(git -C "$R/projects/globex/shop-web" rev-parse v1.0.1-rc.1)"
  eq "the tests did not run again" 1 "$(grep -c . "$BASE/tests.$CURRENT.log")"
  # 5. An incoherent state: qa holds a commit developer lacks; nothing moves.
  promote_push_elsewhere globex/shop-web qa hot.txt >/dev/null
  promote_push_elsewhere globex/shop-web developer more.txt "- More." >/dev/null
  dev0="$(rrefs globex/shop-web)"
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web more.txt)"
  rc_is 1
  has "qa is not in developer: qa cannot fast-forward"
  has "the promotion stops before anything changes"
  eq "nothing moved" "$dev0" "$(rrefs globex/shop-web)"
}

# AC-16: a selected project with a change not committed on developer stops the whole promotion before anything
# changes, naming the project and the change; the plan says the same.
test_promote_qa_stops_on_pending_work() {
  promote_fixture
  local before
  before="$(rrefs acme/billing-api) $(rrefs globex/shop-web)"
  printf 'draft\n' >>"$R/projects/globex/shop-web/cart.txt"
  promote qa --plan acme globex
  rc_is 1
  has "globex: projects/globex/shop-web: change not committed:  M cart.txt"
  promote_order
  promote_all
  rc_is 1
  has "globex: projects/globex/shop-web: change not committed:  M cart.txt"
  has "the promotion stops before anything changes"
  hasnt "promotion done"
  eq "nothing moved in any project" "$before" "$(rrefs acme/billing-api) $(rrefs globex/shop-web)"
  [ ! -e "$BASE/tests.$CURRENT.log" ]
  check "no test ran" $?
}

# BR-35: a protected qa (the remote refuses the push) moves nothing and tags nothing: developer, qa and the tag go in
# one atomic push.
test_promote_qa_a_refused_qa_tags_nothing() {
  promote_fixture
  local before
  before="$(rrefs globex/shop-web)"
  promote_refuse globex/shop-web "refs/heads/qa"
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "refused the push"
  has "nothing moved and nothing is tagged"
  eq "the remote unchanged" "$before" "$(rrefs globex/shop-web)"
  eq "no local tag" "" "$(git -C "$R/projects/globex/shop-web" tag --list 'v1.0.1*')"
  eq "the local developer unchanged" "$(rsha globex/shop-web developer)" "$(git -C "$R/projects/globex/shop-web" rev-parse developer)"
}

# BR-2 of bugfix-flow (W-12 of git-flow part 2 before it): a remote with no atomic push gets the refs of a promotion
# one at a time, developer and qa first, then the tag, each checked on the remote; stopped halfway (qa refused), the
# first refs stay on the remote, and the same promotion again pushes only the rest.
test_promote_qa_no_atomic_push_one_ref_at_a_time() {
  promote_fixture
  local remote dev1
  remote="$(promote_remote globex/shop-web)"
  git -C "$remote" config receive.advertiseAtomic false
  prod_refuse globex/shop-web "refs/heads/qa"
  promote_order
  promote qa globex --untested globex/shop-web
  rc_is 1
  has "no atomic push: the remote of projects/globex/shop-web takes none"
  has "pushed refs/heads/developer"
  has "stopped after 1 of 3 refs"
  has "/promote qa again pushes the rest"
  dev1="$(rsha globex/shop-web developer)"
  eq "no tag" none "$(rsha globex/shop-web v1.0.1-rc.1)"
  prod_refuse globex/shop-web
  promote qa globex --untested globex/shop-web
  rc_is 0
  hasnt "pushed refs/heads/developer"
  has "pushed refs/heads/qa"
  has "pushed refs/tags/v1.0.1-rc.1"
  eq "developer, qa and the tag together" "$dev1 $dev1 $dev1" \
    "$(rsha globex/shop-web developer) $(rsha globex/shop-web qa) $(rsha globex/shop-web v1.0.1-rc.1)"
  git -C "$remote" config receive.advertiseAtomic true
}

# BR-15, BR-28: the tag of the version commit already on another commit is refused before anything moves; a test
# command missing, or a failing test, moves nothing either.
test_promote_qa_refuses_a_tag_on_another_commit() {
  promote_fixture
  local remote before
  remote="$(promote_remote globex/shop-web)"
  promote_refuse globex/shop-web "refs/heads/qa"
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  promote_left_developer globex/shop-web v1.0.1-rc.1 >/dev/null
  promote_refuse globex/shop-web
  git -C "$remote" tag -a -m elsewhere v1.0.1-rc.1 "v1.0.0^{commit}"
  before="$(rrefs globex/shop-web)"
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "v1.0.1-rc.1 exists on another commit"
  has "the promotion stops before anything changes"
  eq "nothing moved" "$before" "$(rrefs globex/shop-web)"
  # A fresh repo: no test command, then a failing one.
  promote_fixture
  before="$(rrefs globex/shop-web)"
  promote_order
  promote qa globex
  rc_is 2
  has "--test <repo>=<its build command> (or --untested <repo> when it has none) for: projects/globex/shop-web; nothing changed"
  promote qa globex --test "globex/shop-web=false"
  rc_is 1
  has "the build of projects/globex/shop-web failed"
  has "nothing moved on qa and nothing is tagged: fix it by the normal flow, a fix/<slug> clone opened from developer"
  has "and /merge, then /promote qa again (it goes on from where it stopped)"
  eq "nothing moved after a failing test" "$before" "$(rrefs globex/shop-web)"
}

# BR-15 of git-flow: a tag of the candidate's name made on another commit after the plan (here by the test command,
# between the version commit and the push) is refused by the check before the push: nothing moves, the tag stays.
test_promote_qa_refuses_a_tag_made_after_the_plan() {
  promote_fixture
  local remote before elsewhere
  remote="$(promote_remote globex/shop-web)"
  before="$(rsha globex/shop-web developer) $(rsha globex/shop-web qa)"
  elsewhere="$(rsha globex/shop-web 'v1.0.0^{commit}')"
  promote_order
  promote qa globex --test "globex/shop-web=git --git-dir='$remote' tag -a -m elsewhere v1.0.1-rc.1 $elsewhere"
  rc_is 1
  has "v1.0.1-rc.1 exists on the remote on another commit; a tag is never moved: nothing moved"
  eq "developer and qa as they were" "$before" "$(rsha globex/shop-web developer) $(rsha globex/shop-web qa)"
  eq "the tag of the remote untouched" "$elsewhere" "$(rsha globex/shop-web 'v1.0.1-rc.1^{commit}')"
  eq "no local tag" "" "$(git -C "$R/projects/globex/shop-web" tag --list v1.0.1-rc.1)"
}

# A-3: inside a session the promotion needs the person's /promote qa, recorded by the hook; a /merge is no such order,
# nor a /promote main; outside a session it runs.
test_promote_qa_needs_the_promote_order() {
  promote_fixture
  local before
  before="$(rrefs globex/shop-web)"
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "a promotion happens only when the person types /promote in this session: no /promote from this session yet"
  mkdir -p "$R/.history/merge-orders"
  printf 'order\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$R/.history/merge-orders/$PSESSION"
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "a /merge is no order to promote"
  promote_order main
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "the last /promote was for main, not qa"
  printf 'order\t2026-01-01T00:00:00Z\tqa\n' >>"$R/.history/merge-orders/promote/$PSESSION"
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "older than 12 hours"
  eq "nothing moved" "$before" "$(rrefs globex/shop-web)"
  OUT="$(cd "$R" && outside bash "$R/scripts/aiwp-cmds.sh" promote qa globex --test "$(promote_test globex/shop-web cart.txt)" 2>&1)"
  RC=$?
  rc_is 0
  has "promotion done"
}

# A-3, the reverse: a /promote is no order to merge; the gate's phase 2 still needs /merge.
test_promote_qa_a_promote_order_is_no_merge_order() {
  merge_fixture
  local c sha dev0
  run open "$W" billing-api --branch feat/login-null
  c="$(clone)"
  commit_as in_session "$c" login.txt fixed
  merge_gate gate "$W/billing-api" --test "test -f login.txt"
  rc_is 0
  sha="$(git -C "$c" rev-parse HEAD)"
  dev0="$(remote_sha developer)"
  mkdir -p "$R/.history/merge-orders/promote"
  printf 'order\t%s\tqa\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$R/.history/merge-orders/promote/sess-merge"
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 1
  has "no /merge from this session yet"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
  merge_order
  merge_gate gate --merge "$W/billing-api" "$sha"
  rc_is 0
  has "closing check: passed"
}

# W-1 of git-flow (BR-9): promoting is the human's decision, even when only documentation changed. A repo with
# commits on developer and no Unreleased entry is promoted: one ### Changed entry per commit subject, a patch version;
# a repo with nothing to promote stays as it is (its tag reused).
test_promote_qa_an_empty_unreleased_is_promoted_as_a_patch() {
  promote_fixture
  local sha
  promote_order qa
  promote qa billing-sdk --untested billing-sdk
  rc_is 0
  has "projects/billing-sdk: reused v1.0.0"
  eq "nothing to promote: no tag" none "$(rsha billing-sdk v1.0.1-rc.1)"
  promote_push_elsewhere billing-sdk developer guide.txt >/dev/null
  # AC-6 of index-json part 3: a transition commit of the index among the commits promoted is no entry.
  git -C "$BASE/other.$CURRENT" commit -q --allow-empty -m "chore(requests): start guide"
  git -C "$BASE/other.$CURRENT" commit -q --allow-empty -m "chore(archive): archive 1 requests and 0 plans"
  git -C "$BASE/other.$CURRENT" push -q origin developer
  git -C "$R/projects/billing-sdk" pull -q --ff-only origin developer
  promote_order qa
  promote qa --plan billing-sdk
  rc_is 0
  has "promote v1.0.1-rc.1"
  has "Unreleased had no entries: 1 entry(ies) from the commit subjects under ### Changed, a patch: 1.0.1"
  promote qa billing-sdk --untested billing-sdk
  rc_is 0
  has "promotion done"
  sha="$(rsha billing-sdk v1.0.1-rc.1)"
  eq "qa at the candidate" "$sha" "$(rsha billing-sdk qa)"
  eq "the section with the commit subject" "## [1.0.1-rc.1]|### Changed|- fix: guide.txt" \
    "$(rshow billing-sdk qa CHANGELOG.md | grep -E '^(## \[1\.0\.1|### |- fix: )' | head -n 3 | sed 's/ - 20.*//' | tr '\n' '|' | sed 's/|$//')"
  eq "no entry of a transition commit" 0 "$(rshow billing-sdk qa CHANGELOG.md | grep -c 'chore(requests)\|chore(archive)')"
}

# AC-3 and AC-4 of index-json part 3: two requests merged in the two repos of acme, and a /promote qa whose commit of
# acme lacks the commit one of them recorded there: only the request whose every recorded sha is in qa moves, and show
# names the repository the other waits for; another session's change not committed in custom/ (a request written by
# hand, its file and its entry, and a note) stays as it was, on top of the move.
test_promote_qa_moves_the_requests_whose_every_repo_is_in_qa() {
  promote_fixture
  local api portal
  api="$(rsha acme/billing-api developer)"
  git -C "$R/projects/acme" switch -q -c feat/portal
  git -C "$R/projects/acme" commit -q --allow-empty -m "feat: portal"
  portal="$(git -C "$R/projects/acme" rev-parse HEAD)"
  git -C "$R/projects/acme" switch -q developer
  promote_custom "login acme/billing-api=$api" "portal acme/billing-api=$api,acme=$portal"
  printf '# Draft\n' >"$R/custom/requests/to-do/draft.md"
  pix add request draft summary=draft >/dev/null
  printf 'a note\n' >"$R/custom/notes.md"
  promote_order
  promote qa acme --test "$(promote_test acme/billing-api login.txt)" --untested acme
  rc_is 0
  has "promotion done"
  has "requests to qa: committed in custom/"
  has "  request:login"
  hasnt "  request:portal"
  eq "login in qa" qa "$(pstatus login)"
  eq "portal stays in dev" dev "$(pstatus portal)"
  OUT="$(pix show portal)"
  has "missing: acme (not in qa yet): it stays in dev until every one is in qa"
  has "repo: acme/billing-api ${api:0:12} tag v1.1.0-rc.1"
  has "repo: acme ${portal:0:12} no tag yet"
  OUT="$(pix reached qa)"
  eq "reached says the same" "request:portal  stays: acme (not in qa yet)" "$OUT"
  eq "the commit: the move of login alone" "$(printf 'M\trequests/index.json\nR100\trequests/dev/login.md\trequests/qa/login.md')" \
    "$(git -C "$R/custom" show -M --format= --name-status HEAD | sort)"
  eq "the other session's change untouched" "$(printf ' M requests/index.json\n?? notes.md\n?? requests/to-do/draft.md')" \
    "$(git -C "$R/custom" status --porcelain --untracked-files=all | sort)"
  eq "its entry still on disk" to-do "$(pstatus draft)"
  eq "and only it differs from HEAD" 1 "$(git -C "$R/custom" diff HEAD -- requests/index.json | grep -c '^+.*"name": ')"
  OUT="$(pix check)"
  eq "check" OK "$OUT"
}

# AC-5 of index-json part 3: a promotion stopped after its publication and before its commit of custom/ (HEAD of
# custom/ locked): the promotion stands, the request stays in dev; run again, it moves it, once; once more, nothing.
test_promote_qa_moves_its_requests_when_run_again() {
  promote_fixture
  local web
  web="$(rsha globex/shop-web developer)"
  promote_custom "cart globex/shop-web=$web"
  : >"$R/custom/.git/refs/heads/main.lock"
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 1
  has "the promotion stands, but its requests could not move to qa in custom/"
  eq "published" "$(rsha globex/shop-web v1.0.1-rc.1)" "$(rsha globex/shop-web qa)"
  eq "the request stays in dev" dev "$(pstatus cart)"
  eq "no commit of custom/" 0 "$(promotes)"
  rm -f "$R/custom/.git/refs/heads/main.lock"
  promote qa globex
  rc_is 0
  has "already promoted: projects/globex/shop-web"
  has "  request:cart"
  eq "moved on the rerun" qa "$(pstatus cart)"
  eq "one commit" 1 "$(promotes)"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  promote_order
  promote qa globex
  rc_is 0
  has "requests to qa: none reached"
  eq "still one commit" 1 "$(promotes)"
}

# W-6 of the merge review of index-json part 3: a promotion whose commit of custom/ was made and not pushed (its push
# failed; a run stopped before it leaves the same state): run again, it moves nothing more and pushes that commit,
# once, naming it; a commit of custom/ not pushed that is not a transition, or titled as one and not that shape,
# stops that push, each named, nothing pushed.
test_promote_qa_pushes_a_move_left_unpushed() {
  promote_fixture
  local web remote hook move note
  web="$(rsha globex/shop-web developer)"
  promote_custom "cart globex/shop-web=$web"
  remote="$BASE/custom.$CURRENT.git"
  hook="$remote/hooks/pre-receive"
  printf '#!/usr/bin/env bash\necho "refused by the test" >&2\nexit 1\n' >"$hook"
  chmod +x "$hook"
  promote_order
  promote qa globex --test "$(promote_test globex/shop-web cart.txt)"
  rc_is 0
  has "requests to qa: committed in custom/"
  has "attention: the push of custom/ failed"
  eq "moved" qa "$(pstatus cart)"
  move="$(git -C "$R/custom" rev-parse HEAD)"
  [ "$move" != "$(git -C "$remote" rev-parse main)" ]
  check "the move stays only in custom/" $?
  rm -f "$hook"
  # A commit not pushed on top that is not a transition: nothing pushed, both named.
  printf 'a note\n' >"$R/custom/notes.md"
  git -C "$R/custom" add notes.md
  git -C "$R/custom" commit -q -m "docs: a note"
  note="$(git -C "$R/custom" log -1 --format=%h)"
  promote_order
  promote qa globex
  rc_is 0
  has "requests to qa: none reached"
  has "attention: custom/ has commits not pushed that are not transitions of its index"
  has "  not pushed: $note docs: a note"
  has "  not pushed, left by an earlier run: $(git -C "$R/custom" log -1 --format=%h "$move") chore(requests): promote 1 requests to qa"
  [ "$move" != "$(git -C "$remote" rev-parse main)" ]
  check "nothing pushed" $?
  # Without it: the move pushed, once, nothing more moved.
  git -C "$R/custom" reset -q --hard "$move"
  promote_order
  promote qa globex
  rc_is 0
  has "requests to qa: none reached"
  has "pushed: custom/ main"
  has "  with a commit an earlier run left unpushed: $(git -C "$R/custom" log -1 --format=%h "$move") chore(requests): promote 1 requests to qa"
  eq "pushed" "$move" "$(git -C "$remote" rev-parse main)"
  eq "one move" 1 "$(promotes)"
  promote_order
  promote qa globex
  rc_is 0
  hasnt "pushed: custom/"
  hasnt "left unpushed"
  # A commit titled as a move that is not one (the request's file edited, no status change): never pushed.
  printf 'edited\n' >>"$R/custom/requests/qa/cart.md"
  git -C "$R/custom" commit -q -am "chore(requests): promote 1 requests to qa" -m "- request:cart"
  promote_order
  promote qa globex
  rc_is 0
  has "  not pushed: $(git -C "$R/custom" log -1 --format=%h) chore(requests): promote 1 requests to qa"
  eq "still the move on the remote" "$move" "$(git -C "$remote" rev-parse main)"
}

# W-15 of git-flow part 2: a repo promoted --untested is never read as tested by a run that resumes: the rerun names it
# again (--untested, or a test), else it stops before anything changes, and it is never "passed before this run".
test_promote_qa_untested_is_never_passed_on_a_rerun() {
  promote_fixture
  promote_refuse globex/shop-web "refs/heads/qa"
  promote_order
  promote qa globex --untested globex/shop-web
  rc_is 1
  has "tests: projects/globex/shop-web: none (--untested"
  promote_left_developer globex/shop-web v1.0.1-rc.1 >/dev/null
  promote_refuse globex/shop-web
  promote qa globex
  rc_is 2
  has "(or --untested <repo> when it has none) for: projects/globex/shop-web; nothing changed"
  promote qa globex --untested globex/shop-web
  rc_is 0
  hasnt "passed before this run"
  has "tests: projects/globex/shop-web: none (--untested"
}

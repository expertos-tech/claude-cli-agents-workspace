#!/usr/bin/env bash
# Tests of tests/caw-work.sh in a throwaway repository: copies of tests/caw-work.sh and tests/lib/terms.sh in a repo
# with developer and main, a local bare remote, and a terms list holding an invented term. This repository is never
# touched. Run: bash tests/test-caw-work.sh [--only <test_name>]... [--jobs <n>] (--help); the scenarios run in parallel.
# check takes the status of the test right before it on purpose: SC2319 does not apply. The tests run through a list
# built at run time: SC2329 does not apply. The backticks in single quotes are Markdown of the requests README, not
# command substitutions: SC2016 does not apply.
# shellcheck disable=SC2016,SC2319,SC2329
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'real_cleanup; chmod -R u+rwX "$BASE" 2>/dev/null; rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
# The pull-request route never runs the real gh: a test that needs it gives its own stub (AIWP_GH).
export AIWP_GH=false
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE AIWP_TERMS_FILE CLAUDE_CODE_SESSION_ID
# Every scenario runs as a command of a Claude Code session, whoever runs the suite; detached runs one as a terminal.
export CLAUDECODE=1
# No terms list of this machine reaches the tests: each scenario sets its own.
export AIWP_WORKSPACE="$BASE/no-workspace"
# A fake docker first on PATH for every test (REAL_PATH keeps the machine's): it records each call in DOCKER_LOG and
# answers from $DSTUB: containers/<project> (the compose folder; the container is c-<project>, web 80/tcp on host port
# 61500), res/<kind>.<project> (the lines of docker <kind> ls for that label), config.json (docker compose config).
REAL_PATH="$PATH"
mkdir -p "$BASE/bin"
export DOCKER_LOG="$BASE/docker.log" DSTUB="$BASE/dstub"
cat >"$BASE/bin/docker" <<'STUB'
#!/usr/bin/env bash
echo "docker $*" >>"$DOCKER_LOG"
label="com.docker.compose.project"
case "$*" in
  "version "*) [ -z "${DOCKER_DOWN:-}" ] || exit 1; echo 28.0 ;;
  "ps -aq --filter label=$label="*) p="${4##*=}"; [ ! -f "$DSTUB/containers/$p" ] || echo "c-$p" ;;
  "ps -aq --filter label=$label") for f in "$DSTUB"/containers/*; do [ -f "$f" ] && echo "c-${f##*/}"; done ;;
  "inspect "*)
    shift
    sep=""
    printf '['
    for id in "$@"; do
      p="${id#c-}"
      printf '%s{"Id":"%s","Config":{"Labels":{"%s":"%s","%s.working_dir":"%s","com.docker.compose.service":"web"}},"State":{"Running":true},"NetworkSettings":{"Ports":{"80/tcp":[{"HostIp":"0.0.0.0","HostPort":"61500"}]}}}' \
        "$sep" "$id" "$label" "$p" "$label" "$(cat "$DSTUB/containers/$p")"
      sep=","
    done
    printf ']\n'
    ;;
  "network ls --filter label=$label="* | "volume ls --filter label=$label="* | "image ls --filter label=$label="*)
    p="${4#label="$label"=}"
    [ ! -f "$DSTUB/res/$1.$p" ] || cat "$DSTUB/res/$1.$p"
    ;;
  compose*" config --format json"*) cat "$DSTUB/config.json" ;;
  compose*" up -d --build"*) echo "cwd $PWD" >>"$DOCKER_LOG" ;;
  # markdownlint of validate.sh: a file holding NOT-STANDARD is out of the standard.
  compose*" run --rm -T markdownlint "*)
    rc=0
    for a in "$@"; do
      case "$a" in /work/*) ;; *) continue ;; esac
      echo "markdownlint ${a#/work/tmp/caw-documents.*/}" >>"$DOCKER_LOG"
      for n in $(grep -n NOT-STANDARD "$WORKSPACE_DIR/${a#/work/}" | cut -d: -f1); do
        echo "$a:$n error MD000/fake out of the standard"
        rc=1
      done
    done
    exit "$rc"
    ;;
esac
exit 0
STUB
chmod +x "$BASE/bin/docker"
export PATH="$BASE/bin:$PATH"
TODAY="$(date +%Y-%m-%d)"
B="feat/sample-change"
W="$TODAY-sample-change"
FAILED=0
OUT=""
RC=0
CURRENT=""
R=""
REMOTE=""
C=""
MAIN0=""

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "no [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
rc_not() { [ "$RC" -ne "$1" ]; check "rc not $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }

# Fresh root: tests/caw-work.sh and tests/lib/terms.sh copied, developer and main pushed to a bare remote, and a terms
# list with the invented term acmecorp in AIWP_TERMS_FILE.
fixture() {
  R="$BASE/root.$CURRENT"
  REMOTE="$BASE/remote.$CURRENT.git"
  rm -rf "$R" "$REMOTE"
  git init -q --bare -b main "$REMOTE"
  git init -q -b main "$R"
  mkdir -p "$R/tests/lib"
  cp "$HERE/caw-work.sh" "$R/tests/caw-work.sh"
  # caw_common.py: the main root and the orders folder, read by lib/flow.sh, caw-guard.py and proofs.py.
  cp "$HERE/lib/terms.sh" "$HERE/lib/flow.sh" "$HERE/lib/caw_common.py" "$R/tests/lib/"
  mkdir -p "$R/workspace/scripts/lib"
  # guard-bash.py and guard_flow.py: the product's work-name pattern, read through tests/lib/caw_common.py work-name.
  cp "$HERE/../workspace/scripts/agent-copy.py" "$HERE/../workspace/scripts/git-flow.py" "$HERE/../workspace/scripts/git-flow.json" \
    "$HERE/../workspace/scripts/flow-version.py" "$HERE/../workspace/scripts/guard-bash.py" \
    "$HERE/../workspace/scripts/guard_flow.py" "$R/workspace/scripts/"
  cp "$HERE"/../workspace/scripts/lib/flow-*.sh "$HERE/../workspace/scripts/lib/index-driver.sh" "$R/workspace/scripts/lib/"
  rm -rf "$DSTUB" "$AIWP_WORKSPACE"
  mkdir -p "$DSTUB/containers" "$DSTUB/res"
  : >"$DOCKER_LOG"
  unset DOCKER_DOWN CAW_TEST_INSTALL INSTALL_RESULT CAW_TEST_HOOK_AFTER_CHECKS CAW_TEST_HOOK_AFTER_OPERATION \
    CAW_TEST_HOOK_BEFORE_COMMIT CAW_TEST_HOOK_BEFORE_PUSH CAW_TEST_HOOK_AT_PUSH
  printf 'tmp/\n.work/\n.history/\n__pycache__/\n.claude/settings.local.json\n' >"$R/.gitignore"
  printf '# sample\n' >"$R/README.md"
  git -C "$R" add -A
  git -C "$R" commit -q -m base
  git -C "$R" branch developer
  git -C "$R" switch -q developer
  git -C "$R" remote add origin "$REMOTE"
  git -C "$R" push -q origin main developer
  printf '\xEF\xBB\xBF# company terms of the tests\n\n  acmecorp  \n' >"$BASE/terms.$CURRENT.txt"
  rm -f "$BASE/terms.$CURRENT.txt.accepted"
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
}

# caw-work.sh from the root, as the session runs it; with the root's git facade first on PATH once the fixture has it
# (flow_fixture), so its own moves of qa, main and the tags are judged and pass.
run() {
  local facade=""
  [ ! -x "$R/tests/facade/git" ] || facade="$R/tests/facade:"
  OUT="$(cd "$R" && PATH="$facade$PATH" bash "$R/tests/caw-work.sh" "$@" 2>&1)"
  RC=$?
}

# The product's index script on the maintainers/ of a checkout (the root or the clone), as a session writes it.
ix_at() { # checkout, index.py arguments...
  local at="$1"
  shift
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$R/workspace/scripts/index.py" --root "$at/maintainers" "$@" >/dev/null
}
remote_sha() { git -C "$REMOTE" rev-parse -q --verify "${1#refs/}" 2>/dev/null || echo none; }
commit_in() { # file, content, [message]: commits in the clone; the hooks' output lands in OUT
  printf '%s\n' "$2" >"$C/$1"
  git -C "$C" add -- "$1"
  OUT="$(git -C "$C" commit -q -m "${3:-change $1}" 2>&1)"
  RC=$?
}
in_clone() { # git command in the clone; output in OUT
  OUT="$(git -C "$C" "$@" 2>&1)"
  RC=$?
}
# Takes the work branch into developer on the remote, as /caw-merge does from the root.
merge_into_developer() {
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --no-edit "origin/$B" >/dev/null
  git -C "$R" push -q origin developer
}

test_open_pushes_a_branch_with_hooks() {
  fixture
  run open "$B"
  rc_is 0
  has "pushed: $B"
  has "path: .work/clones/$W/claude-cli-agents-workspace"
  eq "branch" "$B" "$(git -C "$C" symbolic-ref --short HEAD)"
  eq "starts at origin/developer" "$(remote_sha developer)" "$(git -C "$C" rev-parse HEAD)"
  eq "branch on the remote" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  eq "origin is the root's origin" "$REMOTE" "$(git -C "$C" remote get-url origin)"
  eq "branch recorded" "$B" "$(git -C "$C" config caw.branch)"
  eq "upstream" "origin/$B" "$(git -C "$C" rev-parse --abbrev-ref '@{upstream}')"
  eq "no other local branch" "$B" "$(git -C "$C" for-each-ref --format='%(refname:short)' refs/heads)"
  eq "hooks path is the clone's own" "$C/.git/hooks" "$(git -C "$C" config core.hooksPath)"
  local h
  for h in post-commit post-merge post-rewrite pre-push; do
    [ -x "$C/.git/hooks/$h" ]; check "hook $h" $?
    grep -qF "$R/tests/caw-work.sh" "$C/.git/hooks/$h"; check "hook $h calls the script by its absolute path" $?
  done
  eq "root untouched" "" "$(git -C "$R" status --porcelain)"
  eq "root branches" "developer main" "$(git -C "$R" for-each-ref --format='%(refname:short)' refs/heads | tr '\n' ' ' | sed 's/ $//')"
  run open "$B"
  rc_is 0
  has "(already open)"
  # A clone of the same branch opened another day is reused where it is.
  mv "$R/.work/clones/$W" "$R/.work/clones/2026-01-01-sample-change"
  run open "$B"
  rc_is 0
  has "path: .work/clones/2026-01-01-sample-change/claude-cli-agents-workspace (already open)"
  [ ! -e "$R/.work/clones/$W" ]; check "no second clone" $?
}

# The owner of a clone (caw.session, in the clone's own configuration), as the product's open records aiwp.session.
owner_of() { git -C "$1" config --local --get caw.session 2>/dev/null || echo none; }

# BR-20: open records the session as the clone's owner, new or reused; a session that opens it again becomes its owner;
# with no session id, or one that is not an id, the owner stays as it is.
test_open_records_the_session_as_owner() {
  fixture
  # An earlier scenario of the suite exports a session id: this one starts with none.
  unset CLAUDE_CODE_SESSION_ID
  run open "$B"
  rc_is 0
  eq "no session, no owner" none "$(owner_of "$C")"
  CLAUDE_CODE_SESSION_ID="not/an id" run open "$B"
  rc_is 0
  has "(already open)"
  eq "not a session id, no owner" none "$(owner_of "$C")"
  local other="$R/.work/clones/$TODAY-other-change/claude-cli-agents-workspace"
  CLAUDE_CODE_SESSION_ID=session-a.1 run open feat/other-change
  rc_is 0
  has "pushed: feat/other-change"
  eq "a new clone is the session's" session-a.1 "$(owner_of "$other")"
  CLAUDE_CODE_SESSION_ID=session-b_2 run open feat/other-change
  rc_is 0
  has "(already open)"
  eq "reopened by another session, the owner moves" session-b_2 "$(owner_of "$other")"
  run open feat/other-change
  rc_is 0
  eq "reopened with no session, the owner stays" session-b_2 "$(owner_of "$other")"
  CLAUDE_CODE_SESSION_ID=session-c run open "$B"
  rc_is 0
  eq "a clone with no owner gets the session that reopens it" session-c "$(owner_of "$C")"
  eq "the other clone keeps its owner" session-b_2 "$(owner_of "$other")"
  eq "the root holds no owner" none "$(git -C "$R" config --local --get caw.session 2>/dev/null || echo none)"
}

# AC-13: the product's session-clones.py lists, with the maintenance's namespace, the clone open records for the
# session once it holds a commit ahead of origin/<caw.base>; the product's namespace on the same clones and session
# gives the same set.
test_session_clones_lists_the_opened_clone() {
  fixture
  local lister="$HERE/../workspace/scripts/session-clones.py" head
  clones() { # session, namespace
    python3 -I -B "$lister" --root "$R" --session "$1" --namespace "$2" 2>&1
  }
  CLAUDE_CODE_SESSION_ID=session-a run open "$B"
  rc_is 0
  eq "owner recorded" session-a "$(owner_of "$C")"
  eq "on its base, not listed" "" "$(clones session-a caw)"
  commit_in note.txt "a change"
  rc_is 0
  head="$(git -C "$C" rev-parse HEAD)"
  eq "a commit ahead, listed" "$(printf '%s\t%s' "$W/claude-cli-agents-workspace" "$head")" "$(clones session-a caw)"
  eq "another session's clone is not listed" "" "$(clones session-b caw)"
  # The same clones in the product's namespace (aiwp.session, aiwp.base) give the same set.
  git -C "$C" config aiwp.session "$(git -C "$C" config --local --get caw.session)"
  git -C "$C" config aiwp.base "$(git -C "$C" config --local --get caw.base)"
  eq "product and maintenance namespaces agree" "$(clones session-a aiwp)" "$(clones session-a caw)"
  eq "product namespace, another session" "" "$(clones session-b aiwp)"
}

test_open_refuses_bad_names() {
  fixture
  run open developer
  rc_is 2
  run open main
  rc_is 2
  # A type the product's flow takes but the maintenance's list has not: the maintenance's filter refuses it.
  run open feature/sample
  rc_is 2
  has "must be one of feat fix docs refactor test chore perf build ci style fix-qa fix-main"
  # The product's flow is always asked (git-flow.py check-create --by open), its reason shown, even for a name of the
  # maintenance's list.
  run open feat/Bad_Slug
  rc_is 2
  has "refused: feat/Bad_Slug matches no branch type of the flow"
  run open feat/main
  rc_is 2
  has "refused: feat/main: the slug cannot be a base (main)"
  run open fix/developer
  rc_is 2
  has "the slug cannot be a base (developer)"
  run open fix-qa-abc1234/sample
  rc_is 2
  has "never by open"
  run open
  rc_is 2
  git -C "$R" tag feat/tagged
  run open feat/tagged
  rc_is 1
  has "is the name of a tag"
  # A tag only on the remote is refused too.
  git -C "$R" tag fix/remote-tag
  git -C "$R" push -q origin fix/remote-tag
  git -C "$R" tag -d fix/remote-tag >/dev/null
  run open fix/remote-tag
  rc_is 1
  has "tag on origin"
  # A branch already on the remote with no clone here.
  git -C "$R" push -q origin developer:refs/heads/docs/elsewhere
  run open docs/elsewhere
  rc_is 1
  has "on origin already"
  [ -z "$(ls -A "$R/.work/clones" 2>/dev/null)" ]; check "nothing created" $?
  # Another branch with the same slug, the same day.
  run open "$B"
  rc_is 0
  run open fix/sample-change
  rc_is 1
  has "is open already for $B"
}

test_open_needs_an_origin() {
  fixture
  git -C "$R" remote remove origin
  run open "$B"
  rc_is 1
  has "no origin remote"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
}

# The value of "language" in a settings file, or "-" when the file has none or cannot be read.
language_of() {
  python3 -I -c 'import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    data = None
print(data.get("language", "-") if isinstance(data, dict) else "-")' "$1"
}

# BR-1, BR-3: open gives a new clone the root's preferred language, so a session there neither asks it again nor misses it.
test_open_copies_the_preferred_language() {
  fixture
  mkdir -p "$R/.claude"
  printf '{\n  "language": "portuguese",\n  "model": "x"\n}\n' >"$R/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  has "language: portuguese (from the root .claude/settings.local.json)"
  eq "clone language" "portuguese" "$(language_of "$C/.claude/settings.local.json")"
  eq "only the language is copied" '{"language": "portuguese"}' "$(python3 -I -c 'import json, sys; print(json.dumps(json.load(open(sys.argv[1]))))' "$C/.claude/settings.local.json")"
  git -C "$C" check-ignore -q -- .claude/settings.local.json; check "git ignores it in the clone" $?
  eq "clone clean" "" "$(git -C "$C" status --porcelain)"
  eq "no temp file left" "settings.local.json" "$(ls -A "$C/.claude")"
  eq "root file untouched" "portuguese" "$(language_of "$R/.claude/settings.local.json")"
}

# A clone file keeps its other keys, and a language of its own is never replaced.
test_open_merges_the_language_into_the_clone_file() {
  fixture
  mkdir -p "$R/.claude"
  printf '{"language": "portuguese"}\n' >"$R/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  mkdir -p "$C/.claude"
  printf '{"permissions": {"allow": ["Bash(ls)"]}, "env": {"A": "1"}}\n' >"$C/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  has "(already open)"
  has "language: portuguese"
  eq "language added" "portuguese" "$(language_of "$C/.claude/settings.local.json")"
  eq "other keys kept" '{"permissions": {"allow": ["Bash(ls)"]}, "env": {"A": "1"}, "language": "portuguese"}' \
    "$(python3 -I -c 'import json, sys; print(json.dumps(json.load(open(sys.argv[1]))))' "$C/.claude/settings.local.json")"
  printf '{"language": "spanish", "model": "y"}\n' >"$C/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  hasnt "language: portuguese"
  eq "own language kept" '{"language": "spanish", "model": "y"}' "$(cat "$C/.claude/settings.local.json")"
  # A malformed clone file is left as it is, with a warning; open still succeeds.
  printf '{"language": \n' >"$C/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  has "attention: "
  has "left as it is"
  eq "malformed file untouched" '{"language": ' "$(cat "$C/.claude/settings.local.json")"
  printf '["portuguese"]\n' >"$C/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  has "left as it is"
  eq "not an object: untouched" '["portuguese"]' "$(cat "$C/.claude/settings.local.json")"
}

# No language at the root (no file, no key, an empty one, a malformed file): nothing written, nothing said.
test_open_without_a_root_language_writes_nothing() {
  fixture
  run open "$B"
  rc_is 0
  hasnt "language:"
  hasnt "attention: the language"
  [ ! -e "$C/.claude/settings.local.json" ]; check "no file without the root file" $?
  local body
  for body in '{"model": "x"}' '{"language": "  "}' '{"language": 3}' '{"language": ' '["portuguese"]'; do
    mkdir -p "$R/.claude"
    printf '%s\n' "$body" >"$R/.claude/settings.local.json"
    run open "$B"
    rc_is 0
    hasnt "language:"
    hasnt "attention"
    [ ! -e "$C/.claude/settings.local.json" ]; check "nothing written for [$body]" $?
  done
}

# A clone where git would not ignore .claude/settings.local.json gets no file: it would be committed.
test_open_copies_the_language_only_where_git_ignores_it() {
  fixture
  # The default global excludes file ($XDG_CONFIG_HOME/git/ignore, else ~/.config/git/ignore) may ignore it already.
  local XDG_CONFIG_HOME="$BASE/xdg"
  export XDG_CONFIG_HOME
  printf 'tmp/\n.work/\n' >"$R/.gitignore"
  git -C "$R" commit -q -am "no ignore of the local settings"
  git -C "$R" push -q origin developer
  mkdir -p "$R/.claude"
  printf '{"language": "portuguese"}\n' >"$R/.claude/settings.local.json"
  run open "$B"
  rc_is 0
  has "attention: "
  has "git does not ignore"
  [ ! -e "$C/.claude/settings.local.json" ]; check "nothing written" $?
}

test_every_commit_is_pushed() {
  fixture
  run open "$B"
  commit_in a.txt one
  rc_is 0
  has "caw-work: pushed $B"
  eq "remote has the commit" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  eq "tracking ref follows" "$(git -C "$C" rev-parse HEAD)" "$(git -C "$C" rev-parse "origin/$B")"
}

test_a_term_in_a_file_is_not_pushed() {
  fixture
  run open "$B"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  commit_in notes.txt "made for ACMECORP inc"
  rc_is 0
  has "notes.txt:1:made for ACMECORP inc"
  has "WARNING: a company term"
  has "this repository is public"
  has "NOT pushed, waiting for the owner (a warning, not an error)"
  has "bash tests/caw-work.sh push $W/claude-cli-agents-workspace --accept-terms"
  hasnt "refused"
  eq "remote unchanged" "$pushed" "$(remote_sha "heads/$B")"
  eq "commit stays" "change notes.txt" "$(git -C "$C" log -1 --format=%s)"
  # Removing it in a later commit is not enough: the first one would still leave.
  commit_in notes.txt "made for a customer"
  has "WARNING: a company term"
  eq "still not pushed" "$pushed" "$(remote_sha "heads/$B")"
  # Rewriting the commits not on the remote is: the push is a fast-forward.
  git -C "$C" reset -q --soft "$pushed"
  OUT="$(git -C "$C" commit -q -m "add notes" 2>&1)"
  has "caw-work: pushed $B"
  eq "pushed after the rewrite" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_a_term_in_a_message_is_not_pushed() {
  fixture
  run open "$B"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  commit_in b.txt b "fix the acmecorp export"
  has ":message:1:fix the acmecorp export"
  has "NOT pushed"
  eq "remote unchanged" "$pushed" "$(remote_sha "heads/$B")"
  # An amend of a commit not on the remote is fine.
  OUT="$(git -C "$C" commit -q --amend -m "fix the export" 2>&1)"
  has "caw-work: pushed $B"
  eq "amend pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_rewriting_pushed_commits_is_refused() {
  fixture
  run open "$B"
  commit_in a.txt one
  local pushed
  pushed="$(remote_sha "heads/$B")"
  printf 'two\n' >>"$C/a.txt"
  OUT="$(git -C "$C" commit -q -am amended --amend 2>&1)"
  has "force push"
  has "git reset --soft ${pushed:0:12}"
  has "NOT pushed"
  eq "remote unchanged by the amend" "$pushed" "$(remote_sha "heads/$B")"
  in_clone push -q --force origin "HEAD:refs/heads/$B"
  rc_not 0
  has "that is a force push"
  eq "remote unchanged by --force" "$pushed" "$(remote_sha "heads/$B")"
  in_clone push -q --force-with-lease origin "HEAD:refs/heads/$B"
  rc_not 0
  has "that is a force push"
  eq "remote unchanged by a lease" "$pushed" "$(remote_sha "heads/$B")"
}

test_rebase_pushes_at_the_end() {
  fixture
  run open "$B"
  # Two commits left unpushed: the terms list names no file, so the hooks refuse.
  export AIWP_TERMS_FILE="$BASE/missing.txt"
  commit_in b.txt b
  has "AIWP_TERMS_FILE names no file"
  commit_in c.txt c
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  OUT="$(GIT_SEQUENCE_EDITOR=true git -C "$C" rebase -q -i --force-rebase HEAD~2 2>&1)"
  RC=$?
  rc_is 0
  hasnt "HEAD is not on"
  has "caw-work: pushed $B"
  eq "the rebase is pushed at the end" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_a_merge_is_pushed() {
  fixture
  run open "$B"
  commit_in a.txt one
  printf 'news\n' >"$R/news.txt"
  git -C "$R" add news.txt
  git -C "$R" commit -q -m news
  git -C "$R" push -q origin developer
  in_clone fetch -q origin
  in_clone merge -q --no-edit origin/developer
  has "caw-work: pushed $B"
  eq "merge pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

test_protected_refs_are_refused() {
  fixture
  run open "$B"
  commit_in a.txt one
  local dev main
  dev="$(remote_sha developer)"
  main="$(remote_sha main)"
  in_clone push -q origin HEAD:developer
  rc_not 0
  has "never pushes developer"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  in_clone push -q origin HEAD:main
  rc_not 0
  has "never pushes main"
  eq "main unchanged" "$main" "$(remote_sha main)"
  in_clone push -q origin HEAD:qa
  rc_not 0
  has "never pushes qa"
  eq "no qa" none "$(remote_sha qa)"
  git -C "$C" tag v9.9.9
  in_clone push -q origin v9.9.9
  rc_not 0
  has "never pushes a tag"
  eq "no tag on the remote" none "$(remote_sha tags/v9.9.9)"
  in_clone push -q origin HEAD:refs/notes/x
  rc_not 0
  has "branches only"
  # Another branch: pushed after the scan, and its deletion passes.
  in_clone push -q origin HEAD:refs/heads/chore/side
  rc_is 0
  eq "side branch pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha heads/chore/side)"
  in_clone push -q origin --delete chore/side
  rc_is 0
  eq "side branch deleted" none "$(remote_sha heads/chore/side)"
  in_clone push -q origin --delete developer
  rc_not 0
  eq "developer not deleted" "$dev" "$(remote_sha developer)"
}

# BR-5, AC-4: the throwaway repository of tests/test-install.sh, in the clone's own tmp/, takes main as that script
# pushes it (a snapshot commit over HEAD, made by commit-tree); main to origin, a tag and a force push stay refused.
test_scratch_destination_in_tmp_takes_the_test_installation() {
  fixture
  run open "$B"
  commit_in a.txt one
  local dir="$C/tmp/test-install/20261118-120000" snap main pushed
  mkdir -p "$dir"
  git init -q --bare "$dir/remote.git"
  snap="$(git -C "$C" commit-tree "$(git -C "$C" write-tree)" -p HEAD -m "test installation snapshot")"
  in_clone push -q "$dir/remote.git" "$snap:refs/heads/main"
  rc_is 0
  eq "the snapshot reached the throwaway repository" "$snap" "$(git --git-dir="$dir/remote.git" rev-parse -q --verify main)"
  # Any branch, developer included, and the scan still ran on it.
  in_clone push "$dir/remote.git" HEAD:refs/heads/developer
  rc_is 0
  hasnt "refused"
  # The same clone still never pushes main to origin.
  main="$(remote_sha main)"
  in_clone push -q origin HEAD:main
  rc_not 0
  has "never pushes main"
  eq "main unchanged on origin" "$main" "$(remote_sha main)"
  # A tag and a force push stay refused there too.
  git -C "$C" tag v9.9.9
  in_clone push -q "$dir/remote.git" v9.9.9
  rc_not 0
  has "never pushes a tag"
  pushed="$(git --git-dir="$dir/remote.git" rev-parse main)"
  in_clone push -q --force "$dir/remote.git" HEAD:refs/heads/main
  rc_not 0
  has "force push"
  eq "main kept in the throwaway repository" "$pushed" "$(git --git-dir="$dir/remote.git" rev-parse main)"
  # A company term is still stopped by the scan.
  commit_in b.txt "made for acmecorp"
  in_clone push -q "$dir/remote.git" HEAD:refs/heads/side
  rc_not 0
  has "WARNING: a company term"
  eq "nothing with the term" none "$(git --git-dir="$dir/remote.git" rev-parse -q --verify side || echo none)"
}

# A term already on origin was scanned when it left: the test installation, whose throwaway repository starts empty,
# does not scan the whole history again; a term only in the clone is still stopped.
test_scratch_destination_skips_what_origin_has() {
  fixture
  printf 'made for acmecorp\n' >"$R/old.txt"
  git -C "$R" add -- old.txt
  git -C "$R" commit -q -m "an old commit, already public"
  git -C "$R" push -q origin developer
  run open "$B"
  local dir="$C/tmp/test-install/20261118-120000" snap
  mkdir -p "$dir"
  git init -q --bare "$dir/remote.git"
  snap="$(git -C "$C" commit-tree "$(git -C "$C" write-tree)" -p HEAD -m "test installation snapshot")"
  in_clone push -q "$dir/remote.git" "$snap:refs/heads/main"
  rc_is 0
  hasnt "WARNING: a company term"
  eq "the snapshot reached the throwaway repository" "$snap" "$(git --git-dir="$dir/remote.git" rev-parse -q --verify main)"
  # A term the clone adds, not on origin, is still stopped there.
  commit_in new.txt "for acmecorp again"
  snap="$(git -C "$C" commit-tree "$(git -C "$C" write-tree)" -p HEAD -m "test installation snapshot")"
  in_clone push -q "$dir/remote.git" "$snap:refs/heads/side"
  rc_not 0
  has "new.txt:1:for acmecorp again"
  hasnt "old.txt"
  # origin unreadable: the scan only widens, it still runs (a fresh throwaway repository: it knows nothing yet).
  git -C "$C" remote set-url origin "$BASE/missing.$CURRENT.git"
  git init -q --bare "$dir/fresh.git"
  in_clone push -q "$dir/fresh.git" "$snap:refs/heads/main"
  rc_not 0
  has "origin cannot be read: the terms scan covers every commit"
  has "old.txt:1:made for acmecorp"
}

# BR-5: only an absolute path strictly inside the clone's tmp/, links resolved: never outside it, never by a named
# remote, never a relative path or a URL.
test_scratch_destination_is_only_the_clones_tmp() {
  fixture
  run open "$B"
  commit_in a.txt one
  local snap target
  snap="$(git -C "$C" rev-parse HEAD)"
  mkdir -p "$C/tmp" "$BASE/outside.$CURRENT"
  for target in "$BASE/outside.$CURRENT/r.git" "$C/r.git" "$C/tmp/../r.git" "$C/tmp/link.git" "$C/tmp/named.git"; do
    rm -rf "$target"
    git init -q --bare "$target"
  done
  rm -rf "$C/tmp/link.git"
  ln -s "$BASE/outside.$CURRENT/r.git" "$C/tmp/link.git"
  for target in "$BASE/outside.$CURRENT/r.git" "$C/r.git" "$C/tmp/../r.git" "$C/tmp/link.git" "file://$C/tmp/named.git"; do
    in_clone push -q "$target" "$snap:refs/heads/main"
    rc_not 0
    has "never pushes main"
  done
  git -C "$C" remote add scratch "$C/tmp/named.git"
  in_clone push -q scratch "$snap:refs/heads/main"
  rc_not 0
  has "never pushes main"
  OUT="$(cd "$C" && git push -q tmp/named.git "$snap:refs/heads/main" 2>&1)"
  RC=$?
  rc_not 0
  has "never pushes main"
  eq "nothing reached outside tmp/" none "$(git --git-dir="$BASE/outside.$CURRENT/r.git" rev-parse -q --verify main || echo none)"
  eq "nothing by a name or a relative path" none "$(git --git-dir="$C/tmp/named.git" rev-parse -q --verify main || echo none)"
}

test_no_terms_list_skips_the_scan() {
  fixture
  run open "$B"
  unset AIWP_TERMS_FILE
  commit_in a.txt "acmecorp"
  has "SKIP terms scan: no terms list"
  has "caw-work: pushed $B"
  eq "pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # A list with no term skips too; the AIWP_WORKSPACE lookup is used.
  mkdir -p "$AIWP_WORKSPACE/custom"
  printf '# none\n' >"$AIWP_WORKSPACE/custom/core-terms.txt"
  commit_in b.txt b
  has "SKIP terms scan: the terms list holds no term"
  rm -rf "$AIWP_WORKSPACE"
}

test_run_refuses_paths_outside_the_clone_and_its_git_dir() {
  fixture
  run open "$B"
  run run "$W" -- touch marker ../../escape
  rc_is 1
  has "../../escape: a path outside the clone"
  [ ! -e "$C/marker" ] && [ ! -e "$R/tmp/escape" ]; check "nothing ran" $?
  run run "$W" -- cat "$BASE/terms.$CURRENT.txt"
  rc_is 1
  has "a path outside the clone"
  run run "$W" -- ls "~"
  rc_is 1
  has "under ~"
  run run "$W" -- ls ~/x
  rc_is 1
  ln -s "$BASE" "$C/link"
  run run "$W" -- cat link/x
  rc_is 1
  has "link/x: a path outside the clone"
  rm "$C/link"
  # Attached values of short options and --opt=value.
  run run "$W" -- cp "-t$BASE" README.md
  rc_is 1
  run run "$W" -- cp "-at$BASE" README.md
  rc_is 1
  run run "$W" -- cp "--target-directory=$BASE" README.md
  rc_is 1
  [ ! -e "$BASE/README.md" ]; check "nothing copied outside" $?
  # The clone's git dir: its hooks and config.
  run run "$W" -- rm .git/hooks/pre-push
  rc_is 1
  has "a path in the clone's git dir"
  [ -f "$C/.git/hooks/pre-push" ]; check "pre-push kept" $?
  run run "$W" -- cp README.md .git/config
  rc_is 1
  run run "$W" -- sed -i s/hooks/x/ .git/config
  rc_is 1
  run run "$W" -- chmod -x .git/hooks/pre-push
  rc_is 1
  run run "$W" -- mv .git moved
  rc_is 1
  run run "$W" -- rm -r sub/../.git
  rc_is 1
  run run "$W" -- touch .GIT/x
  rc_is 1
  eq "hooks path unchanged" "$C/.git/hooks" "$(git -C "$C" config core.hooksPath)"
  [ -x "$C/.git/hooks/pre-push" ]; check "pre-push still executable" $?
  run run "$W" -- rm -rf .
  rc_is 1
  has "rm on the clone itself"
  run run "$W" -- chmod -R 777 .
  rc_is 1
  [ -d "$C/.git" ]; check "clone kept" $?
  run run nope -- ls
  rc_is 2
  run run 2026-01-01-missing -- ls
  rc_is 1
  run run "$W" ls
  rc_is 2
}

test_run_refuses_what_is_not_on_its_list() {
  fixture
  run open "$B"
  printf 'echo ok\n' >"$C/ok.sh"
  local dev main
  dev="$(remote_sha developer)"
  main="$(remote_sha main)"
  mkdir -p "$BASE/home"
  # The bypasses the reviews proved.
  # shellcheck disable=SC2016  # $HOME is for the inner shell, which must never run
  HOME="$BASE/home" run run "$W" -- git ls-remote '--upload-pack=touch "$HOME/pwned1"; exit 1' .
  rc_is 1
  has "not on run's list: run it as a plain command (the permission mode decides)"
  run run "$W" -- python3 -m timeit -s "__import__('os').system('touch $BASE/home/pwned2')" pass
  rc_is 1
  # shellcheck disable=SC2016
  HOME="$BASE/home" run run "$W" -- bash -c 'touch "$HOME/pwned3"'
  rc_is 1
  run run "$W" -- sort "-o$BASE/home/pwned4" README.md
  rc_is 1
  run run "$W" -- perl "-Mstrict;system('touch $BASE/home/pwned5')" -e 1
  rc_is 1
  run run "$W" -- node --import "data:text/javascript,process.exit(0)" ok.js
  rc_is 1
  [ -z "$(ls -A "$BASE/home")" ]; check "nothing ran outside the clone" $?
  # python3 takes only -I and -B before its file (.claude/rules/scripts.md): any other option is refused, running nothing.
  run run "$W" -- python3 -I -X dev ok.sh
  rc_is 1
  has "python3 runs a script file of the clone, with only -I or -B before it"
  run run "$W" -- python3 -IS ok.sh
  rc_is 1
  has "refused: nothing was run"
  run run "$W" -- bash -B ok.sh
  rc_is 1
  has "bash runs a script file of the clone, with no option before it"
  git -C "$C" clone -q "$REMOTE" sub
  run run "$W" -- git --git-dir=sub/.git push "$REMOTE" HEAD:refs/heads/developer
  rc_is 1
  run run "$W" -- env GIT_DIR=sub/.git git push origin HEAD:refs/heads/main
  rc_is 1
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  eq "main unchanged" "$main" "$(remote_sha main)"
  local args
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # each line is a command, split on purpose
    run run "$W" -- $args </dev/null
    [ "$RC" -eq 1 ]; check "refused: $args" $?
  done <<'LIST'
git
git push origin
git push -q origin HEAD:refs/heads/feat/sample-change
git -C sub status
git --no-pager log
git -c user.name=x status
git ls-remote origin
git clone sub other
git fetch --upload-pack=x origin
git fetch -u x origin
git fetch ext::sh
git fetch file:///etc
git grep -O x
git grep --open-files-in-pager=vi x
git rebase -x true HEAD
git rebase --exec=true HEAD
git rebase -i HEAD
git rebase --interactive HEAD
git config user.name x
git config --unset caw.branch
git config caw.branch
git config --global --list
git config --file x --list
git difftool
git mergetool
git archive --exec=x HEAD
git submodule foreach true
git send-pack origin
env true
xargs true
nohup true
timeout 5 true
sort -o out README.md
awk 1 README.md
perl -e 1
ruby -e 1
node -e 1
deno eval 1
python -c pass
python3 -c pass
python3 -I -c pass
python3 -Ic pass
python3 -I -B -c pass
python3 -I
python3 -I -B
python3 -IS ok.sh
python3 -I -X dev ok.sh
python3 -E ok.sh
python3 -I -m timeit pass
python3 -m timeit pass
python3 -m pip list
python3
python3 missing.py
python3 .git/hooks/pre-push
bash
bash -c true
bash -x ok.sh
bash -B ok.sh
sh -I ok.sh
bash missing.sh
bash .git/hooks/pre-push
sh -c true
zsh ok.sh
./ok.sh
/bin/ls
source ok.sh
eval true
find . -exec true ;
find . -execdir true ;
find . -ok true ;
find . -delete
find . -fprint x
sed -f ok.sh README.md
sed --file=ok.sh README.md
sed 1e README.md
sed -e 1e README.md
sed -n -e p -e 1e README.md
sed s/a/b/w README.md
sed s/a/b/gw README.md
sed s/a/b/e README.md
sed 1rREADME.md README.md
sed 1R/etc/passwd README.md
sed --expression=W README.md
sed /x/{w README.md
sed -ne 1e README.md
chmod -R 777 .
rm -rf .
rm -r sub/..
mv . other
ln -s /etc x
curl example.com
LIST
}

test_run_refuses_abbreviated_and_grouped_options() {
  fixture
  run open "$B"
  commit_in a.txt one
  commit_in b.txt two
  local m="$BASE/home" args
  mkdir -p "$m"
  # The forms the third review proved, each with a marker file that must never appear.
  run run "$W" -- git rebase -q --exe "touch $m/p1" HEAD~1
  rc_is 1
  has "not on run's list of options for git rebase"
  run run "$W" -- git rebase -qx "touch $m/p2" HEAD~1
  rc_is 1
  run run "$W" -- git rebase --inter HEAD~1
  rc_is 1
  run run "$W" -- git fetch --upl="sh -c \"touch $m/p3\" x" .
  rc_is 1
  run run "$W" -- git fetch .
  rc_is 1
  has "name a remote of the clone (origin)"
  run run "$W" -- git grep --open="touch $m/p4" one
  rc_is 1
  run run "$W" -- git grep "-iOtouch $m/p5" one
  rc_is 1
  run run "$W" -- sed -n ":a;e touch $m/p6" README.md
  rc_is 1
  has "sed: not on run's list"
  [ -z "$(ls -A "$m")" ]; check "no marker file" $?
  eq "the branch is where it was" "$(remote_sha "heads/$B")" "$(git -C "$C" rev-parse HEAD)"
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # each line is a command, split on purpose
    run run "$W" -- $args </dev/null
    [ "$RC" -eq 1 ]; check "refused: $args" $?
  done <<'LIST'
git rebase --exec=true HEAD~1
git rebase --exe=true HEAD~1
git rebase --ex=true HEAD~1
git rebase -x true HEAD~1
git rebase -xtrue HEAD~1
git rebase -qxtrue HEAD~1
git rebase -i HEAD~1
git rebase -qi HEAD~1
git rebase --interactive HEAD~1
git rebase --i HEAD~1
git rebase --root
git rebase origin/developer HEAD~1
git fetch --upload-pack=true origin
git fetch --upload=true origin
git fetch --u=true origin
git fetch -u origin
git fetch -qu origin
git fetch ../x
git fetch ext::sh
git fetch https://example.com/x.git
git fetch
git grep -O one
git grep -Otrue one
git grep -nO one
git grep -nOtrue one
git grep --open-files-in-pager=true one
git grep --open-files=true one
git grep --o=true one
git log --output=out
git log --outp=out
git diff --output=out
git show --output=out
git log --ext-diff
git diff --ext-diff
git log --textconv
git commit -c HEAD
git commit --reuse-message=HEAD
git commit --no-verify -m x
git commit -n -m x
git merge -s ours origin/developer
git merge --strategy=ours origin/developer
git status --untracked-files=all
git branch -m x
git config --get-regexp x
git config -lz
git checkout -p
git stash -p
git add -p
git add --patch
LIST
}

test_terms_in_paths_and_identities_are_not_pushed() {
  fixture
  run open "$B"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  # A term only in the name of a file.
  printf 'clean\n' >"$C/acmecorp-notes.txt"
  git -C "$C" add -- acmecorp-notes.txt
  OUT="$(git -C "$C" commit -q -m "add notes" 2>&1)"
  has "path:1:"
  has "acmecorp-notes.txt"
  has "NOT pushed"
  eq "a term in a path is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  git -C "$C" reset -q --hard "$pushed"
  # A term only in a renamed path.
  commit_in plain.txt clean
  pushed="$(remote_sha "heads/$B")"
  eq "a clean commit is pushed" "$(git -C "$C" rev-parse HEAD)" "$pushed"
  git -C "$C" mv plain.txt sub-acmecorp.txt
  OUT="$(git -C "$C" commit -q -m "rename" 2>&1)"
  has "sub-acmecorp.txt"
  eq "a term in a renamed path is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  git -C "$C" reset -q --hard "$pushed"
  # A term only in the author's e-mail, then only in the committer's name.
  OUT="$(GIT_AUTHOR_EMAIL=dev@acmecorp.example git -C "$C" commit -q --allow-empty -m "clean" 2>&1)"
  has "identity:1:"
  has "NOT pushed"
  eq "a term in an author e-mail is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  git -C "$C" reset -q --hard "$pushed"
  OUT="$(GIT_COMMITTER_NAME="Acmecorp Bot" git -C "$C" commit -q --allow-empty -m "clean" 2>&1)"
  has "identity:1:"
  eq "a term in a committer name is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  git -C "$C" reset -q --hard "$pushed"
  run push "$W"
  rc_is 0
}

test_run_allows_its_list() {
  fixture
  run open "$B"
  printf 'echo "ok-sh $*"\n' >"$C/ok.sh"
  printf 'print("ok-py")\n' >"$C/s.py"
  # shellcheck disable=SC2016  # the variable is for the script written here
  printf 'pwd -P\nprintf "%%s\\n" "${AIWP_TERMS_FILE:-}"\n' >"$C/where.sh"
  run run "$W" -- bash ok.sh one two
  rc_is 0
  eq "bash script with arguments" "ok-sh one two" "$OUT"
  run run "$W/claude-cli-agents-workspace" -- sh ok.sh
  eq "sh script" "ok-sh " "$OUT"
  run run "$W" -- python3 s.py
  eq "python script" ok-py "$OUT"
  run run "$W" -- python3 -m unittest --help
  rc_is 0
  run run "$W" -- python3 -m pytest --version
  hasnt "not on run's list"
  # python3 -I and -B before the file, as the rules run Python (.claude/rules/scripts.md).
  local py
  for py in "-I -B" "-I" "-B" "-IB" "-BI" "-B -I"; do
    # shellcheck disable=SC2086  # the options are split on purpose
    run run "$W" -- python3 $py s.py
    rc_is 0
    eq "python3 $py script" ok-py "$OUT"
  done
  run run "$W" -- python3 -I -B -m unittest --help
  rc_is 0
  hasnt "refused"
  run run "$W" -- bash tests/caw-work.sh --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh"
  run run "$W" -- bash where.sh
  eq "cwd and a set AIWP_TERMS_FILE" "$C"$'\n'"$BASE/terms.$CURRENT.txt" "$OUT"
  unset AIWP_TERMS_FILE
  mkdir -p "$AIWP_WORKSPACE/custom"
  printf 'acmecorp\n' >"$AIWP_WORKSPACE/custom/core-terms.txt"
  run run "$W" -- bash where.sh
  eq "the root's terms list exported" "$C"$'\n'"$AIWP_WORKSPACE/custom/core-terms.txt" "$OUT"
  rm -rf "$AIWP_WORKSPACE"
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  # The tools.
  local args
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # each line is a command, split on purpose
    run run "$W" -- $args </dev/null
    [ "$RC" -eq 0 ]; check "allowed: $args" $?
  done <<'LIST'
cat README.md
head -n1 README.md
tail -n 1 README.md
wc -l README.md
sha256sum README.md
ls -la
ls
grep -n sample README.md
find . -name ok.sh
mkdir -p sub/dir
touch sub/dir/f
cp README.md sub/
cp -t sub ok.sh
mv sub/README.md sub/r.md
rm sub/r.md
rm -r sub
chmod +x ok.sh
diff README.md README.md
cp /dev/null empty.txt
LIST
  run run "$W" -- cp /dev/null "$C/abs.txt"
  rc_is 0
  [ -f "$C/abs.txt" ]; check "absolute path inside the clone" $?
  # git in the clone.
  run run "$W" -- git status --short
  rc_is 0
  has "ok.sh"
  run run "$W" -- git add ok.sh s.py where.sh
  rc_is 0
  run run "$W" -- git commit -q -m "add the scripts"
  rc_is 0
  has "caw-work: pushed $B"
  eq "commit through run pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # each line is a command, split on purpose
    run run "$W" -- $args </dev/null
    [ "$RC" -eq 0 ]; check "allowed: $args" $?
  done <<'LIST'
git log --oneline -1 --format=%s
git diff --stat HEAD~1
git show --stat HEAD
git rev-parse HEAD
git ls-files
git blame README.md
git config --get caw.branch
git config --list
git fetch -q origin
git grep -n sample
git branch --list
git mv ok.sh moved.sh
git commit -q -m move
git revert --no-edit HEAD
git rebase -q origin/developer
git switch -q -c side
git switch -q feat/sample-change
git branch -D side
git restore --staged README.md
git reset -q HEAD
git log --format=%h%x20%s
LIST
  run run "$W" -- git log -1 --format=%s
  has "Revert"
  eq "the revert pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

# The steps of a record, one per line: n script step exit_code result commit dirty session (- when it has none).
record_steps() { # request-steps.json
  python3 -I -c 'import json, sys
for s in json.load(open(sys.argv[1], encoding="utf-8"))["steps"]:
    print(s["n"], s["script"], s["step"], s["exit_code"], s["result"], s["commit"], s["dirty"], s.get("session", "-"))
' "$1"
}

# The execution record of a work branch (workspace/scripts/run-record.py, in the root as the product has it; the other
# scenarios run with no such file, so open and run are there exactly what they were): open gives the clone its
# identity, out of git, and its folder of logs at the root; run keeps the output, the exit code and the refusals of the
# command and records each step; nothing of it is ever committed or left as a file not committed at the root.
test_open_and_run_keep_the_execution_record() {
  fixture
  # No session here but the one a step names: another scenario exports its session id for the rest of the run, and
  # a local variable left unset would not take it out of the environment of the commands. Put back at the end.
  local session_was="${CLAUDE_CODE_SESSION_ID+set}" session_id="${CLAUDE_CODE_SESSION_ID-}"
  unset CLAUDE_CODE_SESSION_ID
  local record="$R/workspace/scripts/run-record.py" id logs base head
  cp "$HERE/../workspace/scripts/run-record.py" "$record"
  git -C "$R" add workspace/scripts/run-record.py
  git -C "$R" commit -q -m "the execution record"
  git -C "$R" push -q origin developer
  base="$(remote_sha developer)"
  run open "$B"
  rc_is 0
  has "pushed: $B"
  hasnt "attention:"
  hasnt "id:"
  id="$(head -n 1 "$C/.work-branch-hash" 2>/dev/null)"
  [[ "$id" =~ ^[0-9a-f]{12}$ ]]; check "the id is line 1 of .work-branch-hash: [$id]" $?
  eq "the branch, its base and its start" "branch: $B|base: developer|start: $base" "$(sed -n 2,4p "$C/.work-branch-hash" | tr '\n' '|' | sed 's/|$//')"
  eq "the identity is out of git" "" "$(git -C "$C" status --porcelain)"
  eq "by the clone's exclude file, not .gitignore" "1 0" "$(grep -cx '/.work-branch-hash' "$C/.git/info/exclude") $(grep -c 'work-branch' "$C/.gitignore")"
  logs="$R/.work/logs/$id"
  [ -d "$logs" ]; check "the folder of the logs at the root" $?
  eq "root untouched" "" "$(git -C "$R" status --porcelain)"
  eq "root .gitignore as it was" "" "$(git -C "$R" diff --name-only)"
  # A clone already open keeps its identity.
  run open "$B"
  rc_is 0
  has "(already open)"
  eq "the same id" "$id" "$(head -n 1 "$C/.work-branch-hash")"
  eq "one exclude line" "1" "$(grep -cx '/.work-branch-hash' "$C/.git/info/exclude")"
  # run: the output and the exit code as they are, the output in the log, the step in the record.
  printf 'echo "ok-sh $*"\necho to-err >&2\nexit 3\n' >"$C/step.sh"
  run run "$W" -- bash step.sh one two
  rc_is 3
  eq "the output as it is" "ok-sh one two"$'\n'"to-err" "$OUT"
  eq "the log" "ok-sh one two"$'\n'"to-err" "$(cat "$logs/bash/001-step.log" 2>&1)"
  run run "$W" -- git status --short
  rc_is 0
  eq "git through the record" "?? step.sh" "$OUT"
  CLAUDE_CODE_SESSION_ID=session-acme-1 run run "$W/claude-cli-agents-workspace" -- python3 -m unittest --help
  rc_is 0
  has "usage:"
  # A refused command runs nothing and records nothing.
  run run "$W" -- touch marker ../../escape
  rc_is 1
  has "../../escape: a path outside the clone"
  run run "$W" -- curl example.com
  rc_is 1
  has "not on run's list"
  # A commit through run: the hooks push it, and the identity is never in it.
  run run "$W" -- git add --all
  rc_is 0
  run run "$W" -- git commit -q -m "a step"
  rc_is 0
  head="$(git -C "$C" rev-parse HEAD)"
  eq "the commit holds the script only" "step.sh" "$(git -C "$C" show --name-only --format= HEAD)"
  eq "the hooks pushed it" "$head" "$(remote_sha "heads/$B")"
  # A clone opened before the record (no identity) gets the same one at its first run: its branch and start are the same.
  rm "$C/.work-branch-hash"
  run run "$W" -- bash step.sh
  rc_is 3
  eq "the identity is back" "$id" "$(head -n 1 "$C/.work-branch-hash" 2>/dev/null)"
  eq "the steps" "1 bash step 3 fail $base True -
2 git status 0 pass $base True -
3 python3 unittest 0 pass $base True session-acme-1
4 git add 0 pass $base True -
5 git commit 0 pass $base True -
6 bash step 3 fail $head False -" "$(record_steps "$logs/request-steps.json" 2>&1)"
  eq "one log per step" "bash/001-step.log bash/006-step.log git/002-status.log git/004-add.log git/005-commit.log python3/003-unittest.log" \
    "$(cd "$logs" && find . -name '*.log' | sed 's|^\./||' | sort | tr '\n' ' ' | sed 's/ $//')"
  # The record is read, never produced by running again: last and show of the product's script.
  OUT="$(python3 -I -B "$record" last --root "$R" --clone "$C" --step step 2>&1)"
  RC=$?
  rc_is 0
  has '"n": 6'
  has '"exit_code": 3'
  OUT="$(python3 -I -B "$record" last --root "$R" --clone "$C" --step deploy 2>&1)"
  RC=$?
  rc_is 1
  OUT="$(python3 -I -B "$record" show --root "$R" --clone "$C" 2>&1)"
  RC=$?
  rc_is 0
  has "id: $id  branch: $B  base: developer"
  eq "no session id in a folder or file name" "" "$(find "$R/.work" -name '*session-acme*')"
  eq "the clone is clean" "" "$(git -C "$C" status --porcelain)"
  eq "the root has no file not committed" "" "$(git -C "$R" status --porcelain)"
  # The fixture's .gitignore already ignores .work/, so run-record.py adds no exclude line at the root (it does only
  # when git would see the folder).
  git -C "$R" check-ignore -q ".work/logs/$id/request-steps.json"
  check ".work/ is out of git at the root" $?
  eq "no exclude line at the root where .gitignore ignores .work/" "0" "$(grep -cx '/.work/' "$R/.git/info/exclude")"
  # product-urgent-fixes BR-19: --level and --class pass through to the record as they are; a value off its list or
  # another option: 2, nothing run or recorded.
  run run "$W" --level 1 --class environment -- bash step.sh
  rc_is 3
  eq "the level and the class" "7 1 environment" "$(python3 -I -c 'import json, sys
s = json.load(open(sys.argv[1], encoding="utf-8"))["steps"][-1]
print(s["n"], s.get("level"), s.get("class"))' "$logs/request-steps.json" 2>&1)"
  run run "$W" --level 7 -- bash step.sh
  rc_is 2
  run run "$W" --bogus -- bash step.sh
  rc_is 2
  has "usage: run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  eq "nothing more recorded" "7" "$(python3 -I -c 'import json, sys
print(len(json.load(open(sys.argv[1], encoding="utf-8"))["steps"]))' "$logs/request-steps.json" 2>&1)"
  [ -z "$session_was" ] || export CLAUDE_CODE_SESSION_ID="$session_id"
}

test_a_missing_pre_push_still_blocks_a_term() {
  fixture
  run open "$B"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  # Removed by hand (an editor, a script): push_branch scans on its own.
  rm "$C/.git/hooks/pre-push"
  commit_in notes.txt "acmecorp"
  has "WARNING: a company term"
  has "NOT pushed"
  eq "not pushed without pre-push" "$pushed" "$(remote_sha "heads/$B")"
  run push "$W"
  rc_is 1
  eq "push refuses it too" "$pushed" "$(remote_sha "heads/$B")"
  # The hooks path pointed elsewhere: no hook runs, and push still scans.
  git -C "$C" reset -q --hard "$pushed"
  git -C "$C" config core.hooksPath "$BASE/no-hooks"
  commit_in notes.txt "acmecorp again"
  run push "$W"
  rc_is 1
  has "WARNING: a company term"
  eq "still not pushed" "$pushed" "$(remote_sha "heads/$B")"
  # A clean commit still goes.
  git -C "$C" reset -q --hard "$pushed"
  commit_in clean.txt clean
  run push "$W"
  rc_is 0
  eq "a clean commit is pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # A recorded branch rewritten to a base is refused.
  git -C "$C" config caw.branch developer
  run push "$W"
  rc_is 1
  has "is not a work branch"
}

test_push_command() {
  fixture
  run open "$B"
  export AIWP_TERMS_FILE="$BASE/missing.txt"
  commit_in a.txt one
  has "NOT pushed"
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  run push "$W"
  rc_is 0
  has "caw-work: pushed $B"
  eq "pushed by push" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  run push "$W/claude-cli-agents-workspace"
  rc_is 0
  commit_in b.txt acmecorp
  local pushed
  pushed="$(remote_sha "heads/$B")"
  run push "$W"
  rc_is 1
  has "WARNING: a company term"
  eq "a term is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  git -C "$C" switch -q -c other
  run push "$W"
  rc_is 1
  has "HEAD is not on $B"
  run push
  rc_is 2
  run push bad
  rc_is 2
  run push 2026-01-01-missing
  rc_is 1
}

# The lines of the accepted file that are terms (no comment), sorted.
accepted_terms() {
  grep -v '^#' "$AIWP_TERMS_FILE.accepted" 2>/dev/null | sort | tr '\n' ' ' | sed 's/ $//'
}

test_accept_terms_keeps_a_term_and_pushes() {
  fixture
  printf 'globex\n' >>"$AIWP_TERMS_FILE"
  run open "$B"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  commit_in notes.txt "made for acmecorp"
  rc_is 0
  has "WARNING: a company term"
  has "NOT pushed, waiting for the owner"
  eq "a warned term is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  [ ! -e "$AIWP_TERMS_FILE.accepted" ]
  check "nothing accepted by the warning" $?
  # A direct git push stops at the pre-push hook with the same warning.
  in_clone push -q origin "HEAD:refs/heads/$B"
  rc_not 0
  has "WARNING: a company term"
  eq "pre-push keeps it" "$pushed" "$(remote_sha "heads/$B")"
  # The owner keeps it: recorded, private, outside the repository, then pushed.
  run push "$W" --accept-terms
  rc_is 0
  has "accepted by the owner: 1 company term(s)"
  has "caw-work: pushed $B"
  hasnt "WARNING"
  eq "pushed after the confirmation" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  eq "only the matching line of the list is accepted" "acmecorp" "$(accepted_terms)"
  [ -n "$(find "$AIWP_TERMS_FILE.accepted" -prune -perm 600)" ]
  check "the accepted file is 600" $?
  eq "nothing new in the root" "" "$(git -C "$R" status --porcelain)"
  eq "nothing new in the clone" "" "$(git -C "$C" status --porcelain)"
  # The same term again: pushed with no warning.
  commit_in more.txt "acmecorp again"
  has "caw-work: pushed $B"
  hasnt "WARNING"
  eq "an accepted term is pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # A new term warns again, and only it is reported.
  pushed="$(remote_sha "heads/$B")"
  commit_in other.txt "globex deal"
  has "WARNING: a company term"
  has "other.txt:1:globex deal"
  hasnt "more.txt"
  eq "a new term is not pushed" "$pushed" "$(remote_sha "heads/$B")"
  run push "$W/claude-cli-agents-workspace" --accept-terms
  rc_is 0
  eq "both kept" "acmecorp globex" "$(accepted_terms)"
  eq "pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # Nothing to accept: it just pushes, and the file keeps each term once.
  commit_in clean.txt clean
  run push "$W" --accept-terms
  rc_is 0
  eq "no term twice" "acmecorp globex" "$(accepted_terms)"
  # A term the owner removes from the accepted file warns again.
  printf 'globex\n' >"$AIWP_TERMS_FILE.accepted"
  pushed="$(remote_sha "heads/$B")"
  commit_in last.txt "acmecorp"
  has "WARNING: a company term"
  eq "warned again" "$pushed" "$(remote_sha "heads/$B")"
}

test_accept_terms_keeps_the_hard_refusals() {
  fixture
  run open "$B"
  local pushed
  commit_in a.txt one
  pushed="$(remote_sha "heads/$B")"
  # A force push stays refused, with or without the confirmation.
  printf 'acmecorp\n' >>"$C/a.txt"
  OUT="$(git -C "$C" commit -q -am amended --amend 2>&1)"
  has "force push"
  run push "$W" --accept-terms
  rc_is 1
  has "that is a force push"
  eq "remote unchanged by the amend" "$pushed" "$(remote_sha "heads/$B")"
  [ ! -e "$AIWP_TERMS_FILE.accepted" ]
  check "nothing accepted on a force push" $?
  git -C "$C" reset -q --hard "$pushed"
  commit_in b.txt acmecorp
  # AIWP_TERMS_FILE naming no file is a misconfiguration, not a term.
  export AIWP_TERMS_FILE="$BASE/missing.txt"
  run push "$W" --accept-terms
  rc_is 1
  has "AIWP_TERMS_FILE names no file"
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  # The remote that cannot be read.
  git -C "$C" remote set-url origin "$BASE/nowhere.git"
  run push "$W" --accept-terms
  rc_is 1
  has "the remote cannot be read"
  git -C "$C" remote set-url origin "$REMOTE"
  # A terms list inside the repository, where git does not ignore the accepted file.
  cp "$AIWP_TERMS_FILE" "$R/terms.txt"
  export AIWP_TERMS_FILE="$R/terms.txt"
  run push "$W" --accept-terms
  rc_is 1
  has "inside this repository"
  [ ! -e "$R/terms.txt.accepted" ]
  check "no accepted file in the repository" $?
  # An accepted file that is a symbolic link.
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  ln -s "$BASE/elsewhere" "$AIWP_TERMS_FILE.accepted"
  run push "$W" --accept-terms
  rc_is 1
  has "is not a regular file"
  [ ! -e "$BASE/elsewhere" ]
  check "nothing written through the link" $?
  rm -f "$AIWP_TERMS_FILE.accepted"
  eq "nothing pushed by a refusal" "$pushed" "$(remote_sha "heads/$B")"
  # Inside the repository where git ignores it (tmp/): accepted and pushed.
  mkdir -p "$R/tmp"
  cp "$AIWP_TERMS_FILE" "$R/tmp/terms.txt"
  export AIWP_TERMS_FILE="$R/tmp/terms.txt"
  run push "$W" --accept-terms
  rc_is 0
  has "caw-work: pushed $B"
  [ -f "$R/tmp/terms.txt.accepted" ]
  check "accepted next to an ignored list" $?
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  # The usage, and run never confirms for the owner.
  run push "$W" --accept
  rc_is 2
  run push "$W" --accept-terms extra
  rc_is 2
  run push --accept-terms "$W"
  rc_is 2
  run run "$W" -- bash tests/caw-work.sh push "$W" --accept-terms
  rc_is 1
  has "--accept-terms: the owner confirms it"
  # developer, main and a tag stay refused after a term is accepted.
  in_clone push -q origin HEAD:developer
  rc_not 0
  has "never pushes developer"
  in_clone push -q origin HEAD:main
  rc_not 0
  has "never pushes main"
  git -C "$C" tag v9.9.8
  in_clone push -q origin v9.9.8
  rc_not 0
  has "never pushes a tag"
}

# tests/check.sh repo-terms in a throwaway repository: the product gate and the caw-work, caw-layers,
# caw-session-index, caw-language, caw-ask-question-format, caw-migrate-index and caw-guard suites are stubs (the gate
# copies the terms list it gets to GATE_TERMS_OUT).
# A throwaway tree for tests/check.sh in $k: the suites are stubs that pass, the product gate one that copies the
# terms list it gets to GATE_TERMS_OUT and prints its arguments.
check_tree() {
  local k="$1"
  rm -rf "$k"
  mkdir -p "$k/tests/lib" "$k/workspace/scripts"
  cp "$HERE/check.sh" "$k/tests/check.sh"
  cp "$HERE/lib/terms.sh" "$k/tests/lib/terms.sh"
  cp "$HERE/lib/layers.sh" "$k/tests/lib/layers.sh"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$k/tests/test-caw-work.sh"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$k/tests/test-review-fixtures.sh"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$k/tests/test-caw-layers.sh"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$k/tests/test-caw-session-index.sh"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$k/tests/test-caw-language.sh"
  printf '#!/usr/bin/env bash\nexit 0\n' >"$k/tests/test-caw-guard.sh"
  printf 'raise SystemExit(0)\n' >"$k/tests/test-caw-ask-question-format.py"
  printf 'raise SystemExit(0)\n' >"$k/tests/test-caw-session-name.py"
  printf 'raise SystemExit(0)\n' >"$k/tests/test-caw-migrate-index.py"
  # The session index and its hook, and the work folder's entries, as caw-layers requires them (tests/lib/layers.sh).
  mkdir -p "$k/.claude"
  printf '@workspace/AGENTS.md\n\n## Ignore from the product index\n\n## Mapping\n\n## CAW index\n' \
    >"$k/.claude/session-index.md"
  printf '/.work/\n' >"$k/.gitignore"
  cat >"$k/.claude/settings.json" <<'JSON'
{"claudeMdExcludes": ["**/claude-cli-agents-workspace/.work/**",
  "**/claude-cli-agents-workspace/.claude/worktrees/*/.work/**"],
 "permissions": {"allow": ["Edit(/.work/clones/**)"]},
 "hooks": {"SessionStart": [{"matcher": "startup|resume|clear|compact", "hooks": [
  {"type": "command", "command": "python3 -I -B \"$CLAUDE_PROJECT_DIR/workspace/scripts/run-cached.py\" \"$CLAUDE_PROJECT_DIR\" \"$CLAUDE_PROJECT_DIR/tests/caw-session-index.py\"", "timeout": 10}]}]}}
JSON
  cat >"$k/workspace/scripts/check-workspace.sh" <<'STUB'
#!/usr/bin/env bash
cp "$AIWP_TERMS_FILE" "$GATE_TERMS_OUT"
echo "gate args: $*"
STUB
  export GATE_TERMS_OUT="$BASE/gate-terms.$CURRENT"
  git init -q "$k"
  printf 'made for acmecorp\n' >"$k/notes.md"
  git -C "$k" add -A
  git -C "$k" commit -q -m base
}

test_check_repo_terms_skips_accepted_terms() {
  local k="$BASE/check.$CURRENT" list="$BASE/terms.$CURRENT.txt"
  check_tree "$k"
  printf 'acmecorp\nglobex\n' >"$list"
  rm -f "$list.accepted"
  export AIWP_TERMS_FILE="$list"
  # A company term is a warning, never a refusal: where it is, never the line (.claude/rules/security.md).
  OUT="$(bash "$k/tests/check.sh" 2>&1)"
  RC=$?
  rc_is 0
  has "WARNING: company term at "
  has "PASS repo-terms: a warning, not a refusal"
  hasnt "FAIL repo-terms"
  eq "the gate gets the whole list" "acmecorp globex" "$(tr '\n' ' ' <"$GATE_TERMS_OUT" | sed 's/ $//')"
  # The owner kept acmecorp: skipped, counted, never printed.
  printf '# kept\nacmecorp\n' >"$list.accepted"
  OUT="$(bash "$k/tests/check.sh" 2>&1)"
  RC=$?
  rc_is 0
  has "PASS repo-terms (skipped 1 matching line(s) of company terms the owner accepted)"
  hasnt "acmecorp"
  eq "the gate gets the list without the accepted term" "globex" "$(cat "$GATE_TERMS_OUT")"
  # A new term warns again, with its place only.
  printf 'globex deal\n' >"$k/more.md"
  OUT="$(bash "$k/tests/check.sh" 2>&1)"
  RC=$?
  rc_is 0
  has "WARNING: company term at more.md:1 "
  hasnt "globex deal"
  hasnt "FAIL repo-terms"
  hasnt "notes.md"
  # Every term accepted: passes.
  printf 'acmecorp\nglobex\n' >"$list.accepted"
  OUT="$(bash "$k/tests/check.sh" 2>&1)"
  RC=$?
  rc_is 0
  has "PASS repo-terms (skipped 2 matching line(s)"
  unset GATE_TERMS_OUT
}

# index-json part 4, BR-4: check.sh runs index.py check on maintainers/ once an index exists there; none: SKIP.
test_check_runs_the_index_check() {
  local k="$BASE/check.$CURRENT"
  check_tree "$k"
  : >"$BASE/terms.$CURRENT.txt"
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  OUT="$(bash "$k/tests/check.sh" --part product 2>&1)"
  RC=$?
  rc_is 0
  has "SKIP index: maintainers/ has no index yet"
  cp "$HERE/../workspace/scripts/index.py" "$HERE/../workspace/scripts/index.schema.json" "$k/workspace/scripts/"
  mkdir -p "$k/maintainers/requests/to-do"
  printf '# One\n' >"$k/maintainers/requests/to-do/one.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$k/workspace/scripts/index.py" --root "$k/maintainers" \
    add request one summary="One" ready=true >/dev/null
  OUT="$(bash "$k/tests/check.sh" --part product 2>&1)"
  RC=$?
  rc_is 0
  has "PASS index"
  # A file with no entry breaks it.
  printf '# Two\n' >"$k/maintainers/requests/to-do/two.md"
  OUT="$(bash "$k/tests/check.sh" --part product 2>&1)"
  RC=$?
  rc_is 1
  has "FAIL index: the index of maintainers/ above"
  has "two.md"
  unset AIWP_TERMS_FILE
}


# git-flow part 2, BR-6: --part product runs the product gate alone (no suite of the maintenance), --part maintenance
# the gate with --floor (none of the product's suites) and every suite of the maintenance; a bad part is a usage error.
test_check_part() {
  local k="$BASE/check.$CURRENT"
  check_tree "$k"
  printf 'globex\n' >"$BASE/terms.$CURRENT.txt"
  export AIWP_TERMS_FILE="$BASE/terms.$CURRENT.txt"
  printf '#!/usr/bin/env bash\necho ran caw-work\nexit 1\n' >"$k/tests/test-caw-work.sh"
  OUT="$(bash "$k/tests/check.sh" --part product --all --base v0.1.0 2>&1)"
  RC=$?
  rc_is 0
  has "gate args: --all --base v0.1.0"
  hasnt "--floor"
  has "SKIP the maintenance's suites (--part product)"
  hasnt "caw-layers-tests"
  has "PASS repo-terms"
  OUT="$(bash "$k/tests/check.sh" --part=maintenance --all --base vm0.2.0 2>&1)"
  RC=$?
  rc_is 1
  has "gate args: --all --base vm0.2.0 --floor"
  has "PASS caw-layers-tests"
  has "FAIL caw-work"
  OUT="$(bash "$k/tests/check.sh" --base v0.1.0 2>&1)"
  RC=$?
  has "gate args: --base v0.1.0"
  has "FAIL caw-work"
  OUT="$(bash "$k/tests/check.sh" --part both 2>&1)"
  RC=$?
  rc_is 2
  OUT="$(bash "$k/tests/check.sh" --part 2>&1)"
  RC=$?
  rc_is 2
}

test_status() {
  fixture
  run status
  has "no clone under .work/clones/"
  run open "$B"
  run status "$W"
  rc_is 0
  has ".work/clones/$W/claude-cli-agents-workspace  branch=$B ahead=0 not-pushed=0 uncommitted=0 in-developer=yes"
  commit_in a.txt one
  printf 'x\n' >"$C/dirty.txt"
  commit_in b.txt "acmecorp"
  run status
  has "branch=$B ahead=2 not-pushed=1 uncommitted=1 in-developer=no"
  run status bad
  rc_is 2
}

test_close_refuses_what_would_be_lost() {
  fixture
  run open "$B"
  commit_in a.txt one
  printf 'x\n' >"$C/dirty.txt"
  run close "$W"
  rc_is 1
  has "files changed and not committed"
  has "$B is not in origin/developer"
  rm "$C/dirty.txt"
  printf 'y\n' >>"$C/a.txt"
  git -C "$C" stash -q
  run close "$W"
  rc_is 1
  has "a stash"
  git -C "$C" stash drop -q
  commit_in b.txt "acmecorp"
  run close "$W"
  rc_is 1
  has "commits not on the remote"
  printf 'notes\n' >"$R/.work/clones/$W/notes.txt"
  printf '{"attempts": []}\n' >"$R/.work/clones/$W/attempts.json"
  run close "$W"
  has "notes.txt: not a clone made by open"
  hasnt "attempts.json"
  [ -d "$C" ]; check "clone kept" $?
  run close bad
  rc_is 2
  run close "$W" --force
  rc_is 2
  run close 2026-01-01-missing
  rc_is 1
}

test_close_after_the_merge_deletes_the_remote_branch() {
  fixture
  run open "$B"
  commit_in a.txt one
  merge_into_developer
  # The effort-ladder counter is part of the work folder: no reason to refuse, deleted with it.
  printf '{"attempts": []}\n' >"$R/.work/clones/$W/attempts.json"
  run close "$W"
  rc_is 0
  has "deleted on origin: $B"
  has "closed: .work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed, the counter with it" $?
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
  eq "developer kept" "$(git -C "$R" rev-parse developer)" "$(remote_sha developer)"
}

test_close_discard() {
  fixture
  run open "$B"
  commit_in a.txt one
  commit_in b.txt "acmecorp"
  local pushed
  pushed="$(remote_sha "heads/$B")"
  run close "$W" --discard
  rc_is 0
  has "discarded: .work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "remote branch stays" "$pushed" "$(remote_sha "heads/$B")"
}

# Builds a test installation inside the clone as tests/test-install.sh leaves it (git-ignored tmp/test-install/
# <timestamp>/: core folders 555, files 444, executables 555, a bare remote.git), with two symlinks out of the work
# folder: to a read-only file and to a read-only folder of $BASE, which close must leave as they are.
read_only_install_in_clone() {
  local d="$C/tmp/test-install/20261118-101500"
  mkdir -p "$d/workspace/rules/skills/merge" "$d/workspace/scripts" "$d/home" "$BASE/outside.$CURRENT/dir"
  git init -q --bare "$d/remote.git"
  printf '# agents\n' >"$d/workspace/AGENTS.md"
  printf '# merge\n' >"$d/workspace/rules/skills/merge/SKILL.md"
  printf '#!/usr/bin/env bash\n' >"$d/workspace/scripts/aiwp.sh"
  printf 'keep\n' >"$BASE/outside.$CURRENT/file"
  printf 'keep\n' >"$BASE/outside.$CURRENT/dir/inner"
  ln -s "$BASE/outside.$CURRENT/file" "$d/workspace/link-to-file"
  ln -s "$BASE/outside.$CURRENT/dir" "$d/workspace/link-to-dir"
  chmod 444 "$d/workspace/AGENTS.md" "$d/workspace/rules/skills/merge/SKILL.md" "$BASE/outside.$CURRENT/file" \
    "$BASE/outside.$CURRENT/dir/inner"
  chmod 555 "$d/workspace/scripts/aiwp.sh" "$BASE/outside.$CURRENT/dir"
  find "$d/remote.git" -type f -exec chmod 444 {} +
  find "$d/remote.git" "$d/workspace" -type d -exec chmod 555 {} +
}
# Checks that what the symlinks of read_only_install_in_clone point at kept its modes and content.
outside_untouched() {
  [ ! -w "$BASE/outside.$CURRENT/file" ] && [ ! -w "$BASE/outside.$CURRENT/dir" ] &&
    [ ! -w "$BASE/outside.$CURRENT/dir/inner" ] && [ "$(cat "$BASE/outside.$CURRENT/dir/inner")" = keep ]
  check "the targets of the symlinks kept their modes" $?
}

test_close_after_a_test_installation_in_the_clone() {
  fixture
  run open "$B"
  commit_in a.txt one
  read_only_install_in_clone
  merge_into_developer
  run close "$W"
  rc_is 0
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed completely" $?
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
  case "$OUT" in *"closed: .work/clones/$W"*"deleted on origin: $B"*) check "folder first, then the remote" 0 ;;
    *) check "folder first, then the remote" 1 ;; esac
  outside_untouched
}

test_close_discard_with_a_read_only_tree() {
  fixture
  run open "$B"
  commit_in a.txt one
  read_only_install_in_clone
  local pushed
  pushed="$(remote_sha "heads/$B")"
  run close "$W" --discard
  rc_is 0
  has "discarded: .work/clones/$W"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed completely" $?
  eq "remote branch stays" "$pushed" "$(remote_sha "heads/$B")"
  outside_untouched
}

# An rm first on PATH that fails as a delete the owner cannot complete does: close stops before the remote, says what
# is left, and a later close (rm working again) finishes, the remote branch deleted then.
test_close_failed_delete_keeps_the_remote_branch() {
  fixture
  run open "$B"
  commit_in a.txt one
  merge_into_developer
  local pushed
  pushed="$(remote_sha "heads/$B")"
  mkdir -p "$BASE/rmstub.$CURRENT"
  printf '#!/usr/bin/env bash\necho "rm: cannot remove: Permission denied" >&2\nexit 1\n' >"$BASE/rmstub.$CURRENT/rm"
  chmod +x "$BASE/rmstub.$CURRENT/rm"
  OUT="$(cd "$R" && PATH="$BASE/rmstub.$CURRENT:$PATH" bash "$R/tests/caw-work.sh" close "$W" 2>&1)"
  RC=$?
  rc_is 1
  has "could not delete .work/clones/$W"
  has "left: .work/clones/$W/claude-cli-agents-workspace"
  has "the remote branch stays: $B"
  hasnt "deleted on origin"
  eq "remote branch kept" "$pushed" "$(remote_sha "heads/$B")"
  [ -d "$C/.git" ]; check "clone kept" $?
  OUT="$(cd "$R" && PATH="$BASE/rmstub.$CURRENT:$PATH" bash "$R/tests/caw-work.sh" close "$W" --discard 2>&1)"
  RC=$?
  rc_is 1
  has "could not delete .work/clones/$W"
  hasnt "discarded:"
  run close "$W"
  rc_is 0
  has "deleted on origin: $B"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
}

# Writes a tool of the clone: workspace/tools/<id>/compose.yaml (with $2 as its text) and an app file.
tool_in_clone() {
  mkdir -p "$C/workspace/tools/$1"
  printf '%s\n' "$2" >"$C/workspace/tools/$1/compose.yaml"
  printf 'print(1)\n' >"$C/workspace/tools/$1/app.py"
}

# The map of proofs of this repository (tests/proofs.py, tests/proofs.json) on developer, so publish asks it which paths
# are of the area installer.
proofs_on_developer() {
  cp "$HERE/proofs.py" "$HERE/proofs.json" "$R/tests/"
  git -C "$R" add tests/proofs.py tests/proofs.json
  git -C "$R" commit -q -m "the map of proofs"
  git -C "$R" push -q origin developer
}

test_publish_routes_by_what_changed() {
  fixture
  proofs_on_developer
  run open "$B"
  run publish "$W"
  rc_is 0
  has "nothing to publish"
  mkdir -p "$C/docs" "$C/workspace/tools/acme-tool"
  printf '# doc\n' >"$C/docs/guide.md"
  printf '# tool\n' >"$C/workspace/tools/acme-tool/README.md"
  run publish "$W"
  rc_is 0
  has "nothing to publish"
  hasnt "test installation"
  # A tool: its copy in its own group, with the installed workspace's configuration.
  mkdir -p "$AIWP_WORKSPACE/custom/env" "$AIWP_WORKSPACE/custom/config/acme-tool"
  printf 'ACME_KEY=k\n' >"$AIWP_WORKSPACE/custom/env/acme-tool.env"
  tool_in_clone acme-tool 'services: {}'
  printf '{"name":"acme-tool","services":{"web":{"build":{"context":"%s/workspace/tools/acme-tool","dockerfile":"Dockerfile"},"container_name":"acme-tool","ports":[{"target":80,"published":"8080","protocol":"tcp"}],"volumes":[{"type":"bind","source":"%s/workspace/custom/config/acme-tool/users.json","target":"/c","read_only":true}]}}}\n' "$C" "$C" >"$DSTUB/config.json"
  local g ov
  g="$(printf 'agent_%s-sample-change--acme-tool' "$(date +%m%d)")"
  ov="$R/.work/clones/$W/agent-acme-tool.compose.yaml"
  run publish "$W"
  rc_is 0
  has "copy: workspace/tools/acme-tool"
  has "group: $g"
  has "published: $g"
  has "port: web 80/tcp -> 6"
  hasnt "test installation"
  grep -q "^docker compose -p $g -f compose.yaml -f $ov --env-file $AIWP_WORKSPACE/custom/env/acme-tool.env up -d --build$" "$DOCKER_LOG"
  check "the tool's copy in its group, with the installed env file" $?
  grep -qx "cwd $C/workspace/tools/acme-tool" "$DOCKER_LOG"; check "from the clone's tool" $?
  grep -q "source: \"$AIWP_WORKSPACE/custom/config/acme-tool/users.json\"" "$ov"; check "configuration bind from the installed custom/" $?
  grep -q 'container_name: !reset null' "$ov"; check "fixed name dropped" $?
  # A machine tool with no compose file: nothing to publish for it.
  mkdir -p "$C/workspace/tools/acme-console"
  printf 'x\n' >"$C/workspace/tools/acme-console/main.go"
  run publish "$W"
  has "nothing to publish for workspace/tools/acme-console: it has no compose.yaml"
  # A path of the area installer of tests/proofs.json: a test installation.
  rm -rf "$C/workspace/tools"
  mkdir -p "$C/workspace"
  printf 'tmp/\n' >"$C/workspace/.gitignore"
  cat >"$BASE/test-install.$CURRENT" <<'STUB'
#!/usr/bin/env bash
echo "test installation: $1/tmp/test-install/1"
echo "PASS manifest"
echo "workspace: $1/tmp/test-install/1/workspace"
echo "result: ${INSTALL_RESULT:-PASS}"
[ "${INSTALL_RESULT:-PASS}" = PASS ]
STUB
  chmod +x "$BASE/test-install.$CURRENT"
  export CAW_TEST_INSTALL="$BASE/test-install.$CURRENT"
  run publish "$W"
  rc_is 0
  has "  workspace: $C/tmp/test-install/1/workspace"
  has "  result: PASS"
  hasnt "PASS manifest"
  has "published: test installation"
  [ -f "$R/.work/clones/$W/agent-test-install.log" ]; check "log kept beside the clone" $?
  INSTALL_RESULT=FAIL run publish "$W"
  rc_is 1
  has "error: the test installation failed"
  rm -f "$C/workspace/.gitignore"
  printf 'echo\n' >"$C/install.sh"
  run publish "$W"
  rc_is 0
  has "published: test installation"
  rm -f "$C/install.sh"
  # Out of the area installer: nothing of .claude/ reaches an installation, nor do a product rule or a script no hook
  # calls (.claude/rules/product.md, tests/proofs.json).
  mkdir -p "$C/.claude/rules" "$C/workspace/rules" "$C/workspace/scripts"
  printf 'x\n' >"$C/.claude/rules/x.md"
  printf '# rule\n' >"$C/workspace/rules/x.md"
  printf 'echo\n' >"$C/workspace/scripts/x.sh"
  run publish "$W"
  rc_is 0
  has "nothing to publish"
  hasnt "test installation"
  # A map of proofs that cannot be read: publish fails, publishing nothing.
  printf 'not json\n' >"$C/tests/proofs.json"
  run publish "$W"
  rc_is 1
  has "the map of proofs"
  hasnt "test installation:"
  git -C "$C" checkout -q -- tests/proofs.json
  unset CAW_TEST_INSTALL
  run publish
  rc_is 2
  run publish 2026-01-01-missing
  rc_is 1
}

test_status_and_close_with_copy_groups() {
  fixture
  run open "$B"
  local g
  g="$(printf 'agent_%s-sample-change--acme-tool' "$(date +%m%d)")"
  echo "$C/workspace/tools/acme-tool" >"$DSTUB/containers/$g"
  echo "/elsewhere" >"$DSTUB/containers/agent_0101-other"
  echo "$C" >"$DSTUB/containers/claude-cli-agents-workspace"
  printf 'name: "%s"\n' "${g%-acme-tool}-down" >"$R/.work/clones/$W/agent-down.compose.yaml"
  run status "$W"
  rc_is 0
  has "copy: $g running 1/1 ports=web:80->61500"
  has "copy: ${g%-acme-tool}-down down ports=-"
  hasnt "agent_0101-other"
  DOCKER_DOWN=1 run status
  rc_is 0
  has "Docker: not reachable"
  # A refused close destroys nothing.
  printf 'x\n' >"$C/dirty.txt"
  run close "$W"
  rc_is 1
  hasnt "agent-down.compose.yaml"
  ! grep -q '^docker \(rm\|network rm\|volume rm\|image rm\)' "$DOCKER_LOG"; check "nothing destroyed" $?
  printf 'sha256:b %s-web:latest\n' "$g" >"$DSTUB/res/image.$g"
  run close "$W" --discard
  rc_is 0
  has "destroyed: $g (1 containers, 0 networks, 0 volumes, 1 images)"
  has "nothing to destroy: ${g%-acme-tool}-down"
  has "kept: claude-cli-agents-workspace (not a copy group)"
  ! grep -q 'rm.*\(c-claude-cli-agents-workspace\|agent_0101\)' "$DOCKER_LOG"; check "another project removed" $?
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
}

# Real Docker, only names this test generates (the tool acme-t<random> and its agent_ group): a tool of the clone
# published as a copy, its configuration bound from the installed workspace, then destroyed by close. Skipped when
# Docker is not reachable or the base image is not on this machine (a test never downloads one).
# The Docker network check before a test that creates a real Docker network (scripts/docker-network.py guard --point
# test), with the AIWP_NET_* and FAKE_DOCKER_* of the suite's start: the tests change them for their fakes. Blocked:
# box C printed, a SKIP line, and the suite fails, so a skipped real-network test never reads as a pass.
NET_ENV_AT_START="$(declare -px | grep -E '^declare -x (AIWP_NET_|FAKE_DOCKER_)' || true)"
real_network_guard() { # the test's name
  local rc=0
  (
    unset "${!AIWP_NET_@}" "${!FAKE_DOCKER_@}"
    eval "$NET_ENV_AT_START"
    PATH="$REAL_PATH" python3 -I "$HERE/../workspace/scripts/docker-network.py" guard --point test
  ) || rc=$?
  [ "$rc" -ne 0 ] || return 0
  echo "SKIP $1: Docker network check fails (box C above)"
  FAILED=$((FAILED + 1))
  return 1
}
REAL_GROUP=""
real_cleanup() {
  [ -n "$REAL_GROUP" ] || return 0
  PATH="$REAL_PATH" python3 -I "$HERE/../workspace/scripts/agent-copy.py" destroy "$REAL_GROUP" >/dev/null 2>&1
  REAL_GROUP=""
}

test_real_docker_publish_of_a_tool() {
  local image="${AIWP_TEST_BASE_IMAGE:-alpine:3.20}" rnd tool g id
  if ! PATH="$REAL_PATH" docker version >/dev/null 2>&1 || ! PATH="$REAL_PATH" docker image inspect "$image" >/dev/null 2>&1; then
    echo "SKIP $CURRENT: Docker not reachable or $image not on this machine"
    return 0
  fi
  real_network_guard "$CURRENT" || return 0
  fixture
  proofs_on_developer
  run open "$B"
  rnd="$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')"
  tool="acme-t$rnd"
  g="agent_$(date +%m%d)-sample-change--$tool"
  REAL_GROUP="$g"
  tool_in_clone "$tool" "name: acmet$rnd
services:
  web:
    build: .
    image: acmet$rnd-web:latest
    container_name: acmet$rnd-web
    ports: [\"127.0.0.1:8080:80\"]
    volumes:
      - \${ACME_CFG:-../../custom/config/$tool/cfg.txt}:/cfg.txt:ro"
  printf 'FROM %s\nCMD ["sh", "-c", "sleep 600"]\n' "$image" >"$C/workspace/tools/$tool/Dockerfile"
  mkdir -p "$AIWP_WORKSPACE/custom/config/$tool"
  printf 'from-installed\n' >"$AIWP_WORKSPACE/custom/config/$tool/cfg.txt"
  OUT="$(cd "$R" && PATH="$REAL_PATH" bash "$R/tests/caw-work.sh" publish "$W" 2>&1)"
  RC=$?
  rc_is 0
  has "published: $g"
  id="$(PATH="$REAL_PATH" docker ps -q --filter "label=com.docker.compose.project=$g")"
  [ -n "$id" ]; check "the copy runs" $?
  eq "configuration from the installed workspace" from-installed "$(PATH="$REAL_PATH" docker exec "$id" cat /cfg.txt 2>&1)"
  PATH="$REAL_PATH" docker exec "$id" env | grep -q '^AGENT_PORT_WEB_80=6'; check "port variable in the container" $?
  OUT="$(cd "$R" && PATH="$REAL_PATH" bash "$R/tests/caw-work.sh" status "$W" 2>&1)"
  has "copy: $g running 1/1 ports=web:80->6"
  OUT="$(cd "$R" && PATH="$REAL_PATH" bash "$R/tests/caw-work.sh" close "$W" --discard 2>&1)"
  RC=$?
  rc_is 0
  has "destroyed: $g"
  eq "group gone" "" "$(PATH="$REAL_PATH" docker ps -aq --filter "label=com.docker.compose.project=$g")$(PATH="$REAL_PATH" docker image ls -q --filter "label=com.docker.compose.project=$g")$(PATH="$REAL_PATH" docker network ls -q --filter "label=com.docker.compose.project=$g")"
  eq "no image of the tool's own name" "" "$(PATH="$REAL_PATH" docker image ls -q "acmet$rnd-web")"
  real_cleanup
}

# Requests in progress: a fixture with the index of maintainers/ (index-json part 4): sample and other ready in to-do,
# idea an idea (ready false), each with its file, on developer, pushed; the product's index script and the merge driver
# declared (.gitattributes), as this repository has them.
requests_fixture() {
  fixture
  cp "$HERE/../workspace/scripts/index.py" "$HERE/../workspace/scripts/index.schema.json" "$R/workspace/scripts/"
  cp "$HERE/../.gitattributes" "$R/.gitattributes"
  mkdir -p "$R/maintainers/requests/to-do"
  printf '# Sample request\n\nBody.\n' >"$R/maintainers/requests/to-do/sample.md"
  printf '# Other request\n' >"$R/maintainers/requests/to-do/other.md"
  printf '# Idea\n' >"$R/maintainers/requests/to-do/idea.md"
  ix_at "$R" add request sample summary="A sample" ready=true
  ix_at "$R" add request other summary="Another" ready=true
  ix_at "$R" add request idea summary="An idea" ready=false
  git -C "$R" add -A
  git -C "$R" commit -q -m requests
  git -C "$R" push -q origin developer
}

dev_title() { git -C "$REMOTE" log -1 --format=%s developer; }
# The status of an item in the indexes of a tree-ish of the remote (default developer): its "status" field, or none.
status_on_remote() { # name, [tree-ish], [kind]
  local c out
  for c in requests plans archive; do
    out="$(git -C "$REMOTE" show "${2:-developer}:maintainers/$c/index.json" 2>/dev/null | python3 -I -c '
import json, sys
text = sys.stdin.read()
for item in (json.loads(text) if text.strip() else {}).get("items", []):
    if item.get("name") == sys.argv[1] and item.get("kind") == sys.argv[2]:
        print(item.get("status"))' "$1" "${3:-request}")"
    [ -z "$out" ] || { echo "$out"; return 0; }
  done
  echo none
}
on_remote() { git -C "$REMOTE" cat-file -e "developer:$1" 2>/dev/null; }
# The fields of a request in the index of a checkout's maintainers/, as index.py show prints them.
show_at() { # checkout, name
  python3 -I -B "$R/workspace/scripts/index.py" --root "$1/maintainers" show "$2" 2>&1
}

# index-json part 4, AC-3, BR-3: start makes one transition commit on origin/developer, only the rename of the request
# and its entry's move fields (status, path, since, one history entry), and the clone opened after it holds the move.
test_start_moves_the_request_and_pushes() {
  requests_fixture
  local before
  before="$(remote_sha developer)"
  run start sample.md --branch "$B"
  rc_is 0
  has "pushed: developer $(remote_sha developer | cut -c1-7) chore(requests): start sample"
  has "chore(requests): start sample"
  has "next: bash tests/caw-work.sh open $B --request sample"
  eq "one commit on origin/developer" "$before" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "title" "chore(requests): start sample" "$(dev_title)"
  git -C "$REMOTE" log -1 --format=%B developer | grep -qF "in progress on the branch $B"; check "body names the branch" $?
  eq "only the rename and the index" "$(printf 'M\tmaintainers/requests/index.json\nR100\tmaintainers/requests/to-do/sample.md\tmaintainers/requests/doing/sample.md')" \
    "$(git -C "$REMOTE" diff --name-status -M100% developer^ developer | LC_ALL=C sort)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" shape "$(remote_sha developer)" request:sample --to doing 2>&1)"
  RC=$?
  rc_is 0
  eq "status doing" doing "$(status_on_remote sample)"
  eq "other unchanged" to-do "$(status_on_remote other)"
  eq "root equal to origin" "$(remote_sha developer)" "$(git -C "$R" rev-parse developer)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  run open "$B" --request sample
  rc_is 0
  has "request: maintainers/requests/doing/sample.md (in progress in .work/clones/$W)"
  [ -f "$C/maintainers/requests/doing/sample.md" ]; check "the branch holds the move" $?
  [ ! -e "$C/maintainers/requests/to-do/sample.md" ]; check "not in to-do on the branch" $?
  eq "recorded" "maintainers/requests/doing/sample.md" "$(cat "$R/.work/clones/$W/.request")"
  eq "open moved no base" "chore(requests): start sample" "$(dev_title)"
  run start sample
  rc_is 1
  has "request:sample is in doing on origin/developer already: the request is in progress (/caw-request sample resumes it or starts over)"
  has "nothing was committed or pushed"
}

# Asserts that start refused and changed nothing: rc 1, the reason, origin/developer and the root where they were, the
# request still in to-do.
refused_unchanged() { # reason, remote developer before, root HEAD before
  rc_is 1
  has "$1"
  has "nothing was committed or pushed"
  eq "origin/developer unchanged" "$2" "$(remote_sha developer)"
  eq "root HEAD unchanged" "$3" "$(git -C "$R" rev-parse HEAD)"
  on_remote maintainers/requests/to-do/sample.md; check "still in to-do on origin" $?
}

# A commit at the root not on the remote.
test_start_refuses_a_local_commit() {
  requests_fixture
  printf 'x\n' >"$R/local.txt"
  git -C "$R" add local.txt
  git -C "$R" commit -q -m local
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start sample
  refused_unchanged "developer has 1 commit(s) not on origin/developer" "$dev" "$head"
}

# A file not committed at the root, untracked or changed.
test_start_refuses_an_uncommitted_file() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  printf 'x\n' >"$R/loose.txt"
  run start sample
  refused_unchanged "1 file(s) not committed at the root" "$dev" "$head"
  [ -f "$R/loose.txt" ]; check "the loose file is kept" $?
  rm "$R/loose.txt"
  printf 'more\n' >>"$R/README.md"
  run start sample
  refused_unchanged "1 file(s) not committed at the root" "$dev" "$head"
  eq "the change is kept" " M README.md" "$(git -C "$R" status --porcelain)"
}

# The request not in the index of origin/developer: missing, written here and not committed, or committed only here.
test_start_refuses_a_request_not_on_origin() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start missing
  refused_unchanged "request:missing is not in the index of origin/developer" "$dev" "$head"
  has "take that branch into developer with /caw-merge, then run start again"
  printf '# Loose\n' >"$R/maintainers/requests/to-do/loose.md"
  run start loose
  refused_unchanged "request:loose is not on origin/developer, and maintainers/requests/to-do/loose.md is not committed" "$dev" "$head"
  has "Commit it (/caw-commit) on the branch that wrote it"
  rm "$R/maintainers/requests/to-do/loose.md"
  printf '# New\n' >"$R/maintainers/requests/to-do/new.md"
  ix_at "$R" add request new summary="New" ready=true
  git -C "$R" add -A
  git -C "$R" commit -q -m "new request"
  head="$(git -C "$R" rev-parse HEAD)"
  run start new
  refused_unchanged "request:new is not on origin/developer: committed here only" "$dev" "$head"
  has "Take its commit there with /caw-merge, then run start again"
}

# AC-3: anything in the commit besides the rename and its entry's move is rolled back, and nothing is pushed.
test_start_refuses_a_change_besides_the_move() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  # A pre-commit hook that slips another file into the commit.
  printf '#!/usr/bin/env bash\nprintf "extra\\n" >extra.txt\ngit add extra.txt\n' >"$R/.git/hooks/pre-commit"
  chmod +x "$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "the commit is not only chore(requests): start sample: rolled back, nothing was pushed"
  has "FAIL shape: extra.txt: changed by the commit, and not a file of this operation"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing" ]
  check "the tree is as before" $?
  # The file the hook committed went with the commit: the root is the base again.
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  [ ! -e "$R/extra.txt" ]; check "the hook's file went with the commit" $?
  # A hook that changes a line of the request: no longer a pure rename.
  printf '#!/usr/bin/env bash\nprintf "changed\\n" >>maintainers/requests/doing/sample.md\ngit add maintainers/requests/doing/sample.md\n' >"$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "is not a pure rename: its content changed"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  # A hook that changes another entry of the index, then one that changes another field of the request's own entry.
  printf '#!/usr/bin/env bash\nAIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B workspace/scripts/index.py --root maintainers set other priority=high >/dev/null\ngit add maintainers/requests/index.json\n' >"$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "FAIL shape: request:other: its entry changed, and it is not an item of this operation"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  printf '#!/usr/bin/env bash\nAIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B workspace/scripts/index.py --root maintainers set sample priority=high >/dev/null\ngit add maintainers/requests/index.json\n' >"$R/.git/hooks/pre-commit"
  run start sample
  rc_is 1
  has "FAIL shape: request:sample"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "root rolled back" "$head" "$(git -C "$R" rev-parse HEAD)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  eq "still to-do" to-do "$(status_on_remote sample)"
}

# The root not on developer.
test_start_refuses_off_developer() {
  requests_fixture
  local dev head
  git -C "$R" switch -q -c feat/elsewhere
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start sample
  refused_unchanged "the root is on feat/elsewhere, not developer" "$dev" "$head"
}

# BR-3: the eligibility of the plan, read from the index of origin/developer: an idea, a required predecessor still
# pending (the owner's decision, refused without it: order-is-a-question BR-6), a request merged already; a suggested
# one out of order is a warning, and it starts.
test_start_checks_the_eligibility() {
  requests_fixture
  local dev head
  ix_at "$R" set other 'after=[{"name": "sample", "order": "required"}]'
  printf '# Late\n' >"$R/maintainers/requests/to-do/late.md"
  ix_at "$R" add request late summary="Late" ready=true 'after=[{"name": "sample", "order": "suggested"}]'
  printf '# Finished\n' >"$R/maintainers/requests/to-do/finished.md"
  ix_at "$R" add request finished summary="Finished" ready=true
  ix_at "$R" move finished doing
  ix_at "$R" move finished dev
  git -C "$R" add -A
  git -C "$R" commit -q -m "orders"
  git -C "$R" push -q origin developer
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run start idea
  refused_unchanged "not eligible: request:idea" "$dev" "$head"
  run start other
  refused_unchanged "request:other starts only with the owner's decision: required sample is to-do; /caw-request asks it" "$dev" "$head"
  run start finished
  refused_unchanged "request:finished is in dev on origin/developer: it was merged and does not run again" "$dev" "$head"
  run start late
  rc_is 0
  has "warning: suggested sample is to-do"
  has "pushed: developer"
  eq "late in doing" doing "$(status_on_remote late)"
}

# The last history entry of a request in the index of a tree-ish of the remote, as JSON with its keys sorted, with
# "at" left out when a second argument says so.
last_entry_on_remote() { # name, [no-at]
  git -C "$REMOTE" show developer:maintainers/requests/index.json | python3 -I -c '
import json, sys
item = next(i for i in json.load(sys.stdin)["items"] if i.get("name") == sys.argv[1])
last = dict(item["history"][-1])
if sys.argv[2]:
    last.pop("at")
print(json.dumps(last, sort_keys=True))' "$1" "${2:-}"
}

# order-is-a-question AC-6, AC-7, BR-6: a request held only by the owner's decision (its required after in doing).
# The maintenance's index eligible is the product's, byte for byte, with no "not eligible:" line; start refuses it,
# nothing committed or pushed; start --start-anyway makes the start commit with the product's body line and the
# product's history entry (accepted), its shape checked; an idea stays refused with the option; the option on any
# other transition is a usage error; an eligible request with the option starts as it would without it.
test_start_anyway_by_the_owners_decision() {
  requests_fixture
  local dev head product prc copy
  printf '# B\n' >"$R/maintainers/requests/to-do/b.md"
  ix_at "$R" add request b summary="B" ready=true
  ix_at "$R" move b doing
  printf '# A\n' >"$R/maintainers/requests/to-do/a.md"
  ix_at "$R" add request a summary="A" ready=true 'after=[{"name": "b", "order": "required"}]'
  ix_at "$R" set idea 'after=[{"name": "b", "order": "required"}]'
  git -C "$R" add -A
  git -C "$R" commit -q -m "a after b, b started"
  git -C "$R" push -q origin developer
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  # AC-7: the product's eligible and the maintenance's, the same output and exit code.
  product="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" eligible a 2>&1)"
  prc=$?
  run index eligible a
  rc_is 3
  eq "index eligible: the product's exit code" "$prc" "$RC"
  eq "index eligible: the product's output" "$product" "$OUT"
  eq "only the question" "ask: request:a: required b is doing" "$OUT"
  # AC-6: refused without the decision, nothing committed or pushed.
  run start a
  refused_unchanged "request:a starts only with the owner's decision: required b is doing; /caw-request asks it" "$dev" "$head"
  eq "still to-do" to-do "$(status_on_remote a)"
  # An idea stays refused with the option: ready is not true.
  run start idea --start-anyway
  refused_unchanged "ready is not true" "$dev" "$head"
  eq "the idea still to-do" to-do "$(status_on_remote idea)"
  # The option on put back, drop and archive: usage errors, nothing done.
  run drop a --start-anyway
  rc_is 2
  run archive --start-anyway
  rc_is 2
  run close "$W" --discard --start-anyway
  rc_is 2
  eq "origin/developer unchanged by the usage errors" "$dev" "$(remote_sha developer)"
  # The product's move on the same index, in a copy: the entry the start must write, but for its time.
  copy="$BASE/copy.$CURRENT"
  rm -rf "$copy"
  mkdir -p "$copy"
  cp -R "$R/maintainers" "$copy/maintainers"
  AIWP_INDEX_NOW=2026-12-07T10:00:00Z python3 -I -B "$R/workspace/scripts/index.py" --root "$copy/maintainers" \
    move a doing --start-anyway >/dev/null
  product="$(python3 -I -c '
import json, sys
item = next(i for i in json.load(open(sys.argv[1]))["items"] if i.get("name") == "a")
last = dict(item["history"][-1])
last.pop("at")
print(json.dumps(last, sort_keys=True))' "$copy/maintainers/requests/index.json")"
  run start a --start-anyway --branch feat/a-thing
  rc_is 0
  has "pushed: developer $(remote_sha developer | cut -c1-7) chore(requests): start a"
  eq "one commit on origin/developer" "$dev" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "title" "chore(requests): start a" "$(dev_title)"
  git -C "$REMOTE" log -1 --format=%B developer | grep -qxF -- "- started by the person's decision, out of: required b is doing"
  check "the body names the decision, as the product's" $?
  git -C "$REMOTE" log -1 --format=%B developer | grep -qxF -- "- in progress on the branch feat/a-thing"
  check "the body names the branch" $?
  eq "a in doing" doing "$(status_on_remote a)"
  eq "the history entry keeps the decision" '{"accepted": ["required b is doing"], "event": "status", "from": "to-do", "to": "doing"}' \
    "$(last_entry_on_remote a no-at)"
  eq "the product's entry, but for its time" "$product" "$(last_entry_on_remote a no-at)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" shape "$(remote_sha developer)" request:a --to doing 2>&1)"
  RC=$?
  rc_is 0
  eq "root equal to origin" "$(remote_sha developer)" "$(git -C "$R" rev-parse developer)"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  # An eligible request with the option: started as without it, no decision recorded.
  run start sample --start-anyway
  rc_is 0
  eq "sample in doing" doing "$(status_on_remote sample)"
  ! git -C "$REMOTE" log -1 --format=%B developer | grep -qF "person's decision"
  check "no decision in the body of an eligible start" $?
  eq "no accepted on an eligible start" '{"event": "status", "from": "to-do", "to": "doing"}' "$(last_entry_on_remote sample no-at)"
}

# BR-3: origin/developer moved between the fetch and the push: fetched, made again once; moved again: rolled back.
test_start_redoes_once_when_the_remote_moved() {
  requests_fixture
  local other="$BASE/other.$CURRENT" moved
  rm -rf "$other"
  git clone -q "$REMOTE" "$other"
  git -C "$other" switch -q developer
  # A pre-push hook of the root that pushes another commit to developer first: once, or every time with ALWAYS.
  cat >"$R/.git/hooks/pre-push" <<HOOK
#!/usr/bin/env bash
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
if [ -e "$BASE/moved.$CURRENT" ] && [ ! -e "$BASE/always.$CURRENT" ]; then exit 0; fi
touch "$BASE/moved.$CURRENT"
git -C "$other" fetch -q origin
git -C "$other" reset -q --hard origin/developer
git -C "$other" commit -q --allow-empty -m "moved elsewhere"
git -C "$other" push -q origin HEAD:refs/heads/developer
HOOK
  chmod +x "$R/.git/hooks/pre-push"
  rm -f "$BASE/moved.$CURRENT" "$BASE/always.$CURRENT"
  run start sample
  rc_is 0
  has "origin/developer moved during the push: developer fast-forwarded to it"
  has "pushed: developer"
  eq "title" "chore(requests): start sample" "$(dev_title)"
  eq "on top of the other commit" "moved elsewhere" "$(git -C "$REMOTE" log -1 --format=%s developer^)"
  eq "root equal to origin" "$(remote_sha developer)" "$(git -C "$R" rev-parse developer)"
  # Moved again on the second push too: stop, nothing pushed.
  touch "$BASE/always.$CURRENT"
  run start other
  rc_is 1
  has "origin/developer moved again during the push: rolled back; nothing was pushed"
  moved="$(remote_sha developer)"
  eq "origin/developer holds only the other commits" "moved elsewhere" "$(dev_title)"
  on_remote maintainers/requests/to-do/other.md; check "other still in to-do on origin" $?
  [ -f "$R/maintainers/requests/to-do/other.md" ]; check "other still in to-do at the root" $?
  eq "root holds no start commit" "" "$(git -C "$R" rev-list "$moved..HEAD")"
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
  rm -f "$R/.git/hooks/pre-push"
}

# A merge commit at the root's developer, not on the remote, as /caw-merge phase 2 makes before its push; prints it.
# Nothing moves: a test hook of caw-work.sh fast-forwards the root to it (CAW_TEST_HOOK_<moment>).
other_merge() {
  local side
  side="$(git -C "$R" commit-tree "HEAD^{tree}" -p HEAD -m "feature of another session")"
  git -C "$R" commit-tree "HEAD^{tree}" -p HEAD -p "$side" -m "Merge feature into developer"
}

# Asserts a transition commit refused because another operation moved the root: rc 1, the reason, origin/developer
# where it was, the root's developer on the other commit, the request still in to-do at the root and on origin.
moved_refused() { # remote developer before, the other commit
  rc_is 1
  has "another operation is moving the root; run it again once it ends"
  hasnt "pushed: developer"
  eq "origin/developer unchanged" "$1" "$(remote_sha developer)"
  eq "the root keeps the other commit" "$2" "$(git -C "$R" rev-parse developer)"
  git -C "$REMOTE" cat-file -e "$2" 2>/dev/null; check "the other commit is not on the remote" $((1 - $?))
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing/sample.md" ]
  check "still in to-do at the root" $?
  show_at "$R" sample | grep -q 'status: to-do'; check "to-do in the root's index" $?
  on_remote maintainers/requests/to-do/sample.md; check "still in to-do on origin" $?
  eq "root clean" "" "$(git -C "$R" status --porcelain)"
}

# operation-end-fixes AC-5, BR-7: the root's developer fast-forwarded (a /caw-merge phase 2) after the fetch and the
# checks of start, before its commit: before the operation wrote anything, and after it wrote the move. Refused with
# the reason, nothing committed or pushed, the other commit kept on the root's developer.
test_start_refuses_when_developer_moves_before_its_commit() {
  requests_fixture
  local dev x
  dev="$(remote_sha developer)"
  x="$(other_merge)"
  export CAW_TEST_HOOK_AFTER_CHECKS="git merge -q --ff-only $x"
  run start sample
  unset CAW_TEST_HOOK_AFTER_CHECKS
  moved_refused "$dev" "$x"
  has "nothing was committed or pushed"
  git -C "$R" reset -q --hard "$dev"
  export CAW_TEST_HOOK_AFTER_OPERATION="git merge -q --ff-only $x"
  run start sample
  unset CAW_TEST_HOOK_AFTER_OPERATION
  moved_refused "$dev" "$x"
  has "rolled back; nothing was committed or pushed"
  has "attention: the root's developer was moved by another operation: it stays where that one put it"
  [ ! -e "$R/maintainers/requests/doing" ]; check "the folder the move made is gone" $?
}

# operation-end-fixes AC-6, BR-7, BR-8: HEAD moved between the check before the commit and the commit itself. Made on
# the other commit: undone back to it, the other kept, nothing pushed. Moved inside git commit (its pre-commit hook):
# the commit fails, only the files of the move are undone. Moved after the commit, before the push: refused, the
# other commit kept.
test_transition_commit_undoes_only_its_own_commit() {
  requests_fixture
  local dev x y
  dev="$(remote_sha developer)"
  x="$(other_merge)"
  export CAW_TEST_HOOK_BEFORE_COMMIT="git merge -q --ff-only $x"
  run start sample
  unset CAW_TEST_HOOK_BEFORE_COMMIT
  moved_refused "$dev" "$x"
  has "its commit was undone; nothing was pushed"
  has "the commit was made on $(git -C "$R" rev-parse --short "$x"), not on origin/developer"
  eq "nothing of the start on the root" "" "$(git -C "$R" log --format=%s "$dev..developer" | grep -F 'start sample')"
  git -C "$R" reset -q --hard "$dev"
  # Moved by the root's pre-commit hook: git commit refuses its own ref update (HEAD is not what it read).
  printf '#!/usr/bin/env bash\nunset GIT_INDEX_FILE\ngit update-ref refs/heads/developer %s\n' "$x" >"$R/.git/hooks/pre-commit"
  chmod +x "$R/.git/hooks/pre-commit"
  run start sample
  rm -f "$R/.git/hooks/pre-commit"
  moved_refused "$dev" "$x"
  has "the commit failed; rolled back; nothing was committed or pushed"
  has "attention: the root's developer was moved by another operation"
  git -C "$R" reset -q --hard "$dev"
  # After the commit, before the push: developer moved to another commit on the base.
  y="$(git -C "$R" commit-tree "HEAD^{tree}" -p HEAD -m "another commit")"
  export CAW_TEST_HOOK_BEFORE_PUSH="git update-ref refs/heads/developer $y"
  run start sample
  unset CAW_TEST_HOOK_BEFORE_PUSH
  moved_refused "$dev" "$y"
  has "its commit was undone; nothing was pushed"
  git -C "$R" reset -q --hard "$dev"
  run start sample
  rc_is 0
  eq "a normal start after them" doing "$(status_on_remote sample)"
}

# operation-end-fixes BR-7, the defect seen: something lands on the root's developer during the push itself, after the
# last check of HEAD and before git resolves what it pushes (CAW_TEST_HOOK_AT_PUSH; a pre-push hook runs too late:
# git has resolved the refs by then, so a push by the ref name would pass there too). The push sends the commit of the
# operation by its sha: origin/developer is exactly that commit, on the base, and the other commit is not published.
test_transition_push_sends_only_its_commit() {
  requests_fixture
  local dev made
  dev="$(remote_sha developer)"
  export CAW_TEST_HOOK_AT_PUSH='git update-ref refs/heads/developer "$(git commit-tree "HEAD^{tree}" -p HEAD -m "landed during the push")"'
  run start sample
  unset CAW_TEST_HOOK_AT_PUSH
  rc_is 0
  made="$(git -C "$R" rev-parse developer^)"
  has "pushed: developer $(git -C "$R" rev-parse --short "$made") chore(requests): start sample"
  has "attention: the root's developer moved during the push (another operation)"
  eq "origin/developer is the commit of the operation" "$made" "$(remote_sha developer)"
  eq "on the base read before the checks" "$dev" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "the other commit stays at the root only" "landed during the push" "$(git -C "$R" log -1 --format=%s developer)"
  git -C "$REMOTE" cat-file -e "$(git -C "$R" rev-parse developer)" 2>/dev/null
  check "the other commit is not on the remote" $((1 - $?))
  eq "status doing" doing "$(status_on_remote sample)"
}

# operation-end-fixes BR-8: another operation moves the root's developer after start wrote its move, and writes a file
# under maintainers/ of its own. The rollback undoes only the files of the move (the request's two paths and the
# requests' index.json); the other file stays, named, and nothing else under maintainers/ is touched.
test_transition_rollback_keeps_a_file_it_did_not_write() {
  requests_fixture
  local dev x
  dev="$(remote_sha developer)"
  x="$(other_merge)"
  export CAW_TEST_HOOK_AFTER_OPERATION="git merge -q --ff-only $x && printf 'notes\\n' >maintainers/requests/to-do/notes-of-another.md"
  run start sample
  unset CAW_TEST_HOOK_AFTER_OPERATION
  rc_is 1
  has "another operation is moving the root; run it again once it ends"
  has "rolled back; nothing was committed or pushed"
  has "only the files of this operation under maintainers/ were undone"
  has "were not written by this operation and stay as they are"
  has "  maintainers/requests/to-do/notes-of-another.md"
  hasnt "pushed: developer"
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  eq "the root keeps the other commit" "$x" "$(git -C "$R" rev-parse developer)"
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing/sample.md" ]
  check "the move is undone" $?
  [ ! -e "$R/maintainers/requests/doing" ]; check "the folder the move made is gone" $?
  show_at "$R" sample | grep -q 'status: to-do'; check "to-do in the root's index" $?
  eq "the other file is still there" notes "$(cat "$R/maintainers/requests/to-do/notes-of-another.md" 2>&1)"
  eq "only the other file is left" "?? maintainers/requests/to-do/notes-of-another.md" "$(git -C "$R" status --porcelain -uall)"
}

test_start_usage() {
  requests_fixture
  run start
  rc_is 2
  run start a/b.md
  rc_is 2
  run start README.md
  rc_is 2
  run start sample --branch bad
  rc_is 2
  run start sample --bogus
  rc_is 2
  run start sample other
  rc_is 2
  on_remote maintainers/requests/to-do/sample.md; check "nothing moved" $?
}

# BR-6: drop, a transition commit of the move alone: a request of to-do or a plan in planning to the archive's
# dropped/; refused for a request in doing and for a reason given (it goes in a work branch).
test_drop_is_a_transition_commit() {
  requests_fixture
  mkdir -p "$R/maintainers/plans/planning"
  printf '# Plan\n' >"$R/maintainers/plans/planning/old-plan.md"
  ix_at "$R" add plan old-plan summary="An old plan"
  git -C "$R" add -A
  git -C "$R" commit -q -m plan
  git -C "$R" push -q origin developer
  local dev
  run drop other --reason "absorbed"
  rc_is 2
  has "go in a work branch"
  run drop other
  rc_is 0
  has "pushed: developer"
  eq "title" "chore(requests): drop other" "$(dev_title)"
  eq "the rename and the two indexes" "$(printf 'A\tmaintainers/archive/index.json\nM\tmaintainers/requests/index.json\nR100\tmaintainers/requests/to-do/other.md\tmaintainers/archive/dropped/other.md')" \
    "$(git -C "$REMOTE" diff --name-status -M100% developer^ developer | LC_ALL=C sort)"
  eq "dropped" dropped "$(status_on_remote other)"
  run drop plan:old-plan
  rc_is 0
  eq "plan dropped" dropped "$(status_on_remote old-plan developer plan)"
  eq "plan title" "chore(requests): drop old-plan" "$(dev_title)"
  run start sample
  dev="$(remote_sha developer)"
  run drop sample
  rc_is 1
  has "request:sample is in doing: only a request in to-do drops"
  has "nothing was committed or pushed"
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
  run drop nope
  rc_is 1
  has "nope cannot be dropped"
}

# BR-6: archive, a transition commit: the requests in main and the plans promoted for more than N days, listed; with
# none, nothing committed.
test_archive_is_a_transition_commit() {
  requests_fixture
  local dev
  run archive
  rc_is 0
  has "nothing to archive: nothing committed"
  dev="$(remote_sha developer)"
  eq "nothing pushed" "$dev" "$(remote_sha developer)"
  for s in doing dev qa main; do
    AIWP_INDEX_NOW=2026-11-01T10:00:00Z python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" move sample "$s" >/dev/null
  done
  git -C "$R" add -A
  git -C "$R" commit -q -m "sample in production"
  git -C "$R" push -q origin developer
  run archive --days x
  rc_is 2
  run archive --requests --days 7
  rc_is 0
  has "archived: request:sample maintainers/archive/requests/sample.md"
  has "pushed: developer"
  eq "title" "chore(archive): archive 1 requests and 0 plans" "$(dev_title)"
  eq "archived" archived "$(status_on_remote sample)"
  git -C "$REMOTE" log -1 --format=%B developer | grep -qF -- "- request:sample -> maintainers/archive/requests/sample.md"
  check "the body lists it" $?
}

# open --request: only a request start moved, only once per work and per request.
test_open_request_refusals() {
  requests_fixture
  run open "$B" --request sample
  rc_is 1
  has "maintainers/requests/doing/sample.md is not on origin/developer: run bash tests/caw-work.sh start sample first"
  [ ! -e "$R/.work/clones/$W" ]; check "nothing created" $?
  eq "branch not pushed" none "$(remote_sha "heads/$B")"
  run open "$B" --request ../x
  rc_is 2
  run start sample
  run open "$B" --request sample.md
  rc_is 0
  run open fix/another-thing --request sample
  rc_is 1
  has "maintainers/requests/doing/sample.md is in progress in .work/clones/$W"
  [ ! -e "$R/.work/clones/$TODAY-another-thing" ]; check "nothing created" $?
  run start other
  run open "$B" --request other
  rc_is 1
  has ".work/clones/$W records another request (maintainers/requests/doing/sample.md)"
  run open "$B" --request sample
  rc_is 0
  has "(already open)"
  eq "still recorded" "maintainers/requests/doing/sample.md" "$(cat "$R/.work/clones/$W/.request")"
}

# status names the request of each work and the stale ones.
test_status_names_the_request_and_the_stale_ones() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  run start other
  rc_is 0
  run status
  rc_is 0
  has ".work/clones/$W  request=maintainers/requests/doing/sample.md"
  has "branch=$B"
  has "stale: maintainers/requests/doing/other.md"
  hasnt "stale: maintainers/requests/doing/sample.md"
  run status "$W"
  has "request=maintainers/requests/doing/sample.md"
  hasnt "stale:"
}

# BR-3: close --discard puts the request back to to-do by the reverse transition commit, before the folder goes.
test_close_discard_puts_the_request_back() {
  requests_fixture
  run start sample --branch "$B"
  run open "$B" --request sample
  commit_in a.txt one
  local pushed start_sha
  pushed="$(remote_sha "heads/$B")"
  start_sha="$(remote_sha developer)"
  run close "$W" --discard
  rc_is 0
  has "pushed: developer"
  has "chore(requests): put back sample"
  has "request: maintainers/requests/to-do/sample.md (to-do again)"
  has "discarded: .work/clones/$W"
  eq "one commit on the start" "$start_sha" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "title" "chore(requests): put back sample" "$(dev_title)"
  eq "only the rename and the index" "$(printf 'M\tmaintainers/requests/index.json\nR100\tmaintainers/requests/doing/sample.md\tmaintainers/requests/to-do/sample.md')" \
    "$(git -C "$REMOTE" diff --name-status -M100% developer^ developer | LC_ALL=C sort)"
  eq "status to-do" to-do "$(status_on_remote sample)"
  [ -f "$R/maintainers/requests/to-do/sample.md" ] && [ ! -e "$R/maintainers/requests/doing/sample.md" ]
  check "to-do again at the root" $?
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "remote branch stays" "$pushed" "$(remote_sha "heads/$B")"
  run start sample
  rc_is 0
}

# The reverse commit is under the checks of start: refused, nothing is deleted; a request no longer in doing/ on
# origin/developer is not moved.
test_close_discard_refused_keeps_the_work() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  local dev
  dev="$(remote_sha developer)"
  printf 'x\n' >"$R/loose.txt"
  run close "$W" --discard
  rc_is 1
  has "1 file(s) not committed at the root"
  has ".work/clones/$W was not deleted"
  [ -d "$C" ]; check "clone kept" $?
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
  rm "$R/loose.txt"
  # /caw-merge took it to dev meanwhile.
  ix_at "$R" move sample dev
  git -C "$R" add -A
  git -C "$R" commit -q -m "to dev"
  git -C "$R" push -q origin developer
  dev="$(remote_sha developer)"
  run close "$W" --discard
  rc_is 0
  has "attention: maintainers/requests/doing/sample.md is not on origin/developer"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "origin/developer unchanged" "$dev" "$(remote_sha developer)"
}

# A plain close after the merge: the record of the request is no obstacle, nothing moves, and a request /caw-merge
# left in doing/ is named.
test_close_after_the_merge_with_a_request() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  commit_in a.txt one
  merge_into_developer
  local dev
  dev="$(remote_sha developer)"
  run close "$W"
  rc_is 0
  has "closed: .work/clones/$W"
  has "deleted on origin: $B"
  has "attention: maintainers/requests/doing/sample.md is still in doing/ at the root: /caw-merge moves it to dev"
  eq "no commit on developer" "$dev" "$(remote_sha developer)"
}

# index-json part 4, BR-4: merged moves the request of the work to dev in the work branch, with its Execution block and
# repos (this repository at the work's HEAD before it), in one commit checked by shape and pushed by the hooks; again:
# already; refused with another change not committed, nothing changed.
test_merged_moves_the_request_to_dev_in_the_branch() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  commit_in a.txt one
  local judged head
  judged="$(git -C "$C" rev-parse HEAD)"
  printf 'x\n' >"$C/stray.txt"
  printf '\n## Execution\n\nDone.\n' >>"$C/maintainers/requests/doing/sample.md"
  run merged "$W"
  rc_is 1
  has "has changes not committed besides maintainers/requests/doing/sample.md"
  eq "nothing committed" "$judged" "$(git -C "$C" rev-parse HEAD)"
  rm "$C/stray.txt"
  run merged "$W"
  rc_is 0
  has "committed: "
  has "request: maintainers/requests/dev/sample.md (dev; claude-cli-agents-workspace at ${judged:0:12})"
  eq "title" "chore(requests): merged sample into developer" "$(git -C "$C" log -1 --format=%s)"
  git -C "$C" log -1 --format=%B | grep -qF -- "- the Execution block of the merge"; check "the body names the block" $?
  eq "pushed by the hooks" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  OUT="$(show_at "$C" sample)"
  has "status: dev"
  has "\"sha\": \"$judged\""
  grep -q '^## Execution' "$C/maintainers/requests/dev/sample.md"; check "the block is in the file" $?
  eq "clean" "" "$(git -C "$C" status --porcelain)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" shape HEAD request:sample --to dev --set repos --edited 2>&1)"
  RC=$?
  rc_is 0
  head="$(git -C "$C" rev-parse HEAD)"
  run merged "$W"
  rc_is 0
  has "already: request:sample is in dev"
  eq "no new commit" "$head" "$(git -C "$C" rev-parse HEAD)"
}
# BR-4: merged with no clone, at the root on developer: --request names it (to-do goes straight to dev), committed at
# the root and not pushed (/caw-merge pushes developer); usage and refusals change nothing.
test_merged_at_the_root() {
  requests_fixture
  local dev head
  dev="$(remote_sha developer)"
  head="$(git -C "$R" rev-parse HEAD)"
  run merged
  rc_is 2
  run merged --request nope
  rc_is 1
  has "request:nope in the root"
  run merged --request idea.md
  rc_is 0
  has "request: maintainers/requests/dev/idea.md (dev; claude-cli-agents-workspace at ${head:0:12})"
  eq "one commit at the root" "$head" "$(git -C "$R" rev-parse HEAD^)"
  eq "not pushed" "$dev" "$(remote_sha developer)"
  eq "clean" "" "$(git -C "$R" status --porcelain)"
  git -C "$R" switch -q -c feat/elsewhere
  run merged --request sample
  rc_is 1
  has "runs at the root on developer only"
}


# multi-step-requests BR-12: requests_fixture plus request:multi with two steps (step1, step2), its file holding their
# headings, on developer, pushed; the product's step-range.py, which step range runs, copied.
steps_fixture() {
  requests_fixture
  cp "$HERE/../workspace/scripts/step-range.py" "$R/workspace/scripts/"
  printf '# Multi request\n\n## 11. Steps and effort\n\n### step1: the first\n\n### step2: the second\n' \
    >"$R/maintainers/requests/to-do/multi.md"
  ix_at "$R" add request multi summary="Two steps" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "claude-opus-5-5", "effort": "high", "status": "pending"}, {"id": "step2", "profile": ["developer"], "model": "claude-opus-5-5", "effort": "medium", "status": "pending"}]'
  git -C "$R" add -A
  git -C "$R" commit -q -m "multi"
  git -C "$R" push -q origin developer
}

# A commit on origin/developer made at the root, as another merge brings it.
developer_gains() { # file, content
  printf '%s\n' "$2" >"$R/$1"
  git -C "$R" add -- "$1"
  git -C "$R" commit -q -m "developer gains $1"
  git -C "$R" push -q origin developer
}

# The "## Stopped — <step> — <date>" section of a step, committed in the clone (the hooks push it).
stopped_in() { # step
  printf '\n## Stopped — %s — 2026-12-13\n\n- Built: %s.\n' "$1" "$1" >>"$C/maintainers/requests/doing/multi.md"
  git -C "$C" add -- maintainers/requests/doing/multi.md
  OUT="$(git -C "$C" commit -q -m "docs(requests): multi $1, its Stopped section" 2>&1)"
  RC=$?
}

# The field of a step in the index of the clone: its status, or the sha of its base or sha.
step_field() { # step, status|base|sha
  python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" show request:multi --json | python3 -I -c '
import json, sys
step = next(s for s in json.load(sys.stdin)["item"]["steps"] if s["id"] == sys.argv[1])
value = step.get(sys.argv[2])
print(value if isinstance(value, str) or value is None else value[0]["sha"])' "$1" "$2"
}

# multi-step-requests AC-1, AC-2, AC-3, AC-5, AC-6, AC-14: the life of a request with two steps in the maintenance.
# step start records the base (HEAD; after a merge of developer when it has something new) in one checked commit of
# the work branch, pushed; step done needs the step's Stopped section and records the sha; merged refuses while a step
# is not done, naming it and changing nothing; step range starts at the sha of the step done last and skips the step
# records and what developer brought; with every step done, merged moves the request to dev as before.
test_steps_of_a_request_in_the_maintenance() {
  steps_fixture
  run start multi
  run open "$B" --request multi
  rc_is 0
  run step start "$W"
  rc_is 0
  has "up to date: developer has nothing new"
  has "committed: "
  has "chore(requests): step step1 of multi"
  local base1 sha1 head
  base1="$(git -C "$C" rev-parse HEAD^)"
  eq "step1 doing" doing "$(step_field step1 status)"
  eq "base: HEAD when it started" "$base1" "$(step_field step1 base)"
  eq "the record is a commit of its own" "chore(requests): step step1 of multi" "$(git -C "$C" log -1 --format=%s)"
  eq "pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  eq "clean" "" "$(git -C "$C" status --porcelain)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" shape HEAD request:multi --step step1 2>&1)"
  RC=$?
  rc_is 0
  run step start "$W"
  rc_is 0
  has "already: request:multi step1 started"
  commit_in a.txt one
  head="$(git -C "$C" rev-parse HEAD)"
  # AC-6: no Stopped section, no done.
  run step "done" "$W"
  rc_is 1
  has "nothing changed in the work branch"
  eq "still doing" doing "$(step_field step1 status)"
  eq "no commit" "$head" "$(git -C "$C" rev-parse HEAD)"
  stopped_in step1
  sha1="$(git -C "$C" rev-parse HEAD)"
  run step "done" "$W"
  rc_is 0
  has "chore(requests): step step1 of multi"
  eq "step1 done" "done" "$(step_field step1 status)"
  eq "sha: HEAD the review approved" "$sha1" "$(step_field step1 sha)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" progress multi 2>&1)"
  has "next: step2"
  # AC-1, AC-2: merged refuses with step2 left, naming it, and nothing changes.
  head="$(git -C "$C" rev-parse HEAD)"
  run merged "$W"
  rc_is 1
  has "step2"
  has "/caw-request multi runs step2 next"
  has "nothing changed"
  eq "no commit" "$head" "$(git -C "$C" rev-parse HEAD)"
  eq "still in doing" doing "$(python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" show request:multi --json | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["item"]["status"])')"
  [ -f "$C/maintainers/requests/doing/multi.md" ]; check "the file stays in doing/" $?
  eq "branch on the remote" "$head" "$(remote_sha "heads/$B")"
  # AC-3: developer with something new is merged in, and the merge is the base.
  developer_gains d.txt dev
  run step start "$W"
  rc_is 0
  has "merged: origin/developer into $B"
  local merge
  merge="$(git -C "$C" rev-parse HEAD^)"
  eq "the base is the merge" "$merge" "$(step_field step2 base)"
  eq "a merge commit" 2 "$(git -C "$C" rev-list --parents -n 1 "$merge" | wc -w | tr -d ' ' | awk '{print $1 - 1}')"
  eq "its message" "Merge origin/developer into $B" "$(git -C "$C" log -1 --format=%s "$merge")"
  commit_in b.txt two
  # BR-11: the review covers what came after step1's sha; the step records and developer's merge are skipped.
  run step range "$W"
  rc_is 0
  has "from: ${sha1:0:12} (the sha of step1)"
  has "review: "
  has "change b.txt"
  has "skip: "
  has "skip: ${merge:0:12} Merge origin/developer into $B (a merge with nothing of its own)"
  hasnt "change a.txt"
  stopped_in step2
  run step "done" "$W"
  rc_is 0
  eq "step2 done" "done" "$(step_field step2 status)"
  run step start "$W"
  rc_is 1
  has "every step of request:multi is done: /caw-merge takes it"
  run merged "$W"
  rc_is 0
  has "request: maintainers/requests/dev/multi.md"
}

# multi-step-requests BR-3, AC-4: a conflict at step start stops it (exit 3) with nothing recorded, the merge left in
# the clone; resolved and committed, step start records the resolution as the base, and step range shows it.
test_step_start_with_a_conflict() {
  steps_fixture
  run start multi
  run open "$B" --request multi
  commit_in a.txt one
  developer_gains a.txt two
  run step start "$W"
  rc_is 3
  has "conflict: a.txt"
  has "then run step start again"
  eq "nothing recorded" pending "$(step_field step1 status)"
  git -C "$C" rev-parse -q --verify MERGE_HEAD >/dev/null; check "the merge left in the clone" $?
  run step start "$W"
  rc_is 1
  has "changes not committed"
  printf 'both\n' >"$C/a.txt"
  git -C "$C" add a.txt
  git -C "$C" commit -q --no-edit >/dev/null 2>&1
  local merge
  merge="$(git -C "$C" rev-parse HEAD)"
  run step start "$W"
  rc_is 0
  eq "the base is the resolution" "$merge" "$(step_field step1 base)"
  run step range "$W"
  rc_is 0
  has "resolution: ${merge:0:12} Merge origin/developer into $B"
}

# multi-step-requests AC-9: one step or none: no step start or done; usage and a clone with no request refused.
test_step_usage_and_one_step() {
  steps_fixture
  run start sample
  run open "$B" --request sample
  run step start "$W"
  rc_is 1
  has "request:sample has one step or none: it runs as one stage, with no step start"
  run step "done" "$W"
  rc_is 1
  has "has one step or none"
  run step
  rc_is 2
  run step start
  rc_is 2
  run step start "$W" --bogus
  rc_is 2
  run step "done" "$W" --at other-repo=abc
  rc_is 2
  has "--at: no clone of the work is other-repo"
}

# multi-step-requests AC-12, AC-14: index move <name> doing --repair --reason is a transition commit on developer, the
# reason in its history; refused for a request whose every step is done (or with one step or none), and with no reason
# index.py says what is missing; index repairs names this script's command.
test_repair_is_a_transition_commit() {
  steps_fixture
  ix_at "$R" move request:multi doing
  ix_at "$R" move request:multi dev
  ix_at "$R" move request:sample doing
  ix_at "$R" move request:sample dev
  git -C "$R" add -A
  git -C "$R" commit -q -m "to dev before the steps flow"
  git -C "$R" push -q origin developer
  run index repairs
  rc_is 0
  has "request:multi"
  has "repair: bash tests/caw-work.sh index move multi doing --repair --reason"
  local before
  before="$(remote_sha developer)"
  run index move multi doing --repair
  rc_not 0
  eq "no reason: nothing moved" "$before" "$(remote_sha developer)"
  run index move sample doing --repair --reason "nothing left"
  rc_is 1
  has "every step of request:sample is done (or it has one step or none): nothing to repair"
  has "nothing was committed or pushed"
  eq "nothing moved" "$before" "$(remote_sha developer)"
  run index move multi doing --repair --reason "merged with step2 left"
  rc_is 0
  has "chore(requests): repair multi"
  eq "one commit on origin/developer" "$before" "$(git -C "$REMOTE" rev-parse developer^)"
  eq "title" "chore(requests): repair multi" "$(dev_title)"
  git -C "$REMOTE" log -1 --format=%B developer | grep -qF -- "- reason: merged with step2 left"; check "the body names the reason" $?
  eq "status doing" doing "$(status_on_remote multi)"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" history multi 2>&1)"
  has "merged with step2 left"
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$R/maintainers" shape "$(remote_sha developer)" request:multi --to doing --repair 2>&1)"
  RC=$?
  rc_is 0
  run index move multi doing --repair --reason "again"
  rc_is 1
  has "request:multi is in doing on origin/developer, not dev"
}

# AC-4, start over: the remote work branch and the folder go, the request stays in doing/ with no commit, and a new
# clone of the same branch starts from the base.
test_close_start_over() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  commit_in a.txt one
  local dev
  dev="$(remote_sha developer)"
  run close "$W" --start-over
  rc_is 2
  run close "$W" --discard --start-over
  rc_is 0
  has "deleted on origin: $B (start over)"
  has "discarded: .work/clones/$W (started over"
  has "next: bash tests/caw-work.sh open $B --request sample"
  eq "remote branch deleted" none "$(remote_sha "heads/$B")"
  [ ! -e "$R/.work/clones/$W" ]; check "folder removed" $?
  eq "no commit on developer" "$dev" "$(remote_sha developer)"
  on_remote maintainers/requests/doing/sample.md; check "still in doing/" $?
  run open "$B" --request sample
  rc_is 0
  has "pushed: $B"
  eq "new clone from the base" "$dev" "$(git -C "$C" rev-parse HEAD)"
  [ ! -e "$C/a.txt" ]; check "the old work is gone" $?
}

# Start over never deletes a commit pushed to the work branch from elsewhere (the lease).
test_close_start_over_keeps_a_branch_pushed_from_elsewhere() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  commit_in a.txt one
  local other="$BASE/other.$CURRENT" pushed
  rm -rf "$other"
  git clone -q "$REMOTE" "$other"
  git -C "$other" switch -q "$B"
  git -C "$other" commit -q --allow-empty -m "from elsewhere"
  git -C "$other" push -q origin "$B"
  pushed="$(remote_sha "heads/$B")"
  run close "$W" --discard --start-over
  rc_is 1
  has "could not be deleted on origin"
  has "nothing else was deleted"
  [ -d "$C" ]; check "clone kept" $?
  eq "remote branch kept" "$pushed" "$(remote_sha "heads/$B")"
}

# Start over with no caw.pushed (a clone from before it existed) is refused, never leasing on the tracking ref: here a
# fetch brought a commit pushed from elsewhere into it, which that lease would have deleted.
test_close_start_over_refuses_without_caw_pushed() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  commit_in a.txt one
  local other="$BASE/other.$CURRENT" pushed
  rm -rf "$other"
  git clone -q "$REMOTE" "$other"
  git -C "$other" switch -q "$B"
  git -C "$other" commit -q --allow-empty -m "from elsewhere"
  git -C "$other" push -q origin "$B"
  pushed="$(remote_sha "heads/$B")"
  git -C "$C" config --unset caw.pushed
  git -C "$C" fetch -q origin
  eq "the tracking ref holds the commit from elsewhere" "$pushed" "$(git -C "$C" rev-parse "refs/remotes/origin/$B")"
  run close "$W" --discard --start-over
  rc_is 1
  has "records no sha it pushed (caw.pushed)"
  has "git push origin --delete $B"
  has "nothing else was deleted"
  [ -d "$C" ]; check "clone kept" $?
  eq "remote branch kept" "$pushed" "$(remote_sha "heads/$B")"
  on_remote maintainers/requests/doing/sample.md; check "still in doing/" $?
}

# AC-4, resume: the folder gone, the branch on the remote: --resume checks it out, with no commit on the base.
test_open_resume() {
  requests_fixture
  run start sample
  run open "$B" --request sample
  commit_in a.txt one
  local pushed dev
  pushed="$(remote_sha "heads/$B")"
  dev="$(remote_sha developer)"
  rm -rf "${R:?}/.work/clones/$W"
  run open "$B" --request sample
  rc_is 1
  has "--resume to go on with it"
  CLAUDE_CODE_SESSION_ID=session-resume-1 run open "$B" --request sample --resume
  rc_is 0
  has "resumed: $B from origin"
  eq "the resumed clone is the session's (BR-20)" session-resume-1 "$(owner_of "$C")"
  hasnt "pushed: $B"
  eq "at the remote branch" "$pushed" "$(git -C "$C" rev-parse HEAD)"
  eq "upstream" "origin/$B" "$(git -C "$C" rev-parse --abbrev-ref '@{upstream}')"
  [ -f "$C/a.txt" ]; check "the work is there" $?
  eq "no commit on developer" "$dev" "$(remote_sha developer)"
  eq "recorded" "maintainers/requests/doing/sample.md" "$(cat "$R/.work/clones/$W/.request")"
  commit_in b.txt two
  eq "the next commit is pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # --resume of a branch that is not on the remote starts from developer.
  run open fix/fresh-start --resume
  rc_is 0
  has "attention: fix/fresh-start is not on origin: it starts from origin/developer"
  has "pushed: fix/fresh-start"
}

# The git flow (git-flow stage 8). A command of a terminal outside Claude Code: run in a grandchild whose parent has
# exited (a double fork), with CLAUDECODE removed, so no Claude Code process is above it even when the suite runs in a
# session (python3 -I workspace/scripts/git-flow.py session); its exit code comes back through a pipe.
detached() { # command...
  env -u CLAUDECODE python3 -I -c '
import os, subprocess, sys, time
read, write = os.pipe()
middle = os.fork()
if middle == 0:
    os.close(read)
    parent = os.getpid()
    if os.fork() == 0:
        while os.getppid() == parent:
            time.sleep(0.005)
        code = subprocess.call(sys.argv[1:])
        os.write(write, str(code).encode())
    os._exit(0)
os.close(write)
os.waitpid(middle, 0)
answer = b""
while True:
    chunk = os.read(read, 16)
    if not chunk:
        break
    answer += chunk
sys.exit(int(answer) if answer else 1)
' "$@"
}

# A root with the product's changelog and version, v0.1.0 on main, and qa adopted at main, all pushed; then one
# commit on developer, a change of the product (workspace/feature.txt), or of the maintenance only with "tests"
# (tests/feature.txt). With "vm" the maintenance has its version on main too (vm0.1.0, on the commit of v0.1.0).
flow_fixture() { # [workspace|tests] [vm]
  local where="${1:-workspace}"
  fixture
  mkdir -p "$R/tests/facade" "$R/workspace/scripts/facade"
  cp "$HERE/caw-guard.py" "$R/tests/"
  cp "$HERE/facade/git" "$R/tests/facade/git"
  cp "$HERE/../workspace/scripts/facade/git" "$R/workspace/scripts/facade/git"
  cp "$HERE"/../workspace/scripts/*.py "$HERE"/../workspace/scripts/*.json "$HERE/../workspace/scripts/validate.sh" \
    "$HERE/../workspace/scripts/check-ledger.sh" "$R/workspace/scripts/"
  cp "$HERE/../workspace/scripts/lib/env.sh" "$R/workspace/scripts/lib/"
  cp "$HERE/../workspace/.markdownlint-cli2.jsonc" "$R/workspace/"
  # The areas of the repository (the area installer of publish); the plan of an adapted way down names none of them.
  cp "$HERE/proofs.py" "$HERE/proofs.json" "$R/tests/"
  # The commands of the plan of a proof: stubs that log their call in PROOF_LOG and pass, or fail with PROOF_FAIL set.
  for f in check.sh test-install.sh; do
    printf '#!/usr/bin/env bash\necho "%s $*" >>"${PROOF_LOG:-/dev/null}"\n[ -z "${PROOF_FAIL:-}" ]\n' "$f" >"$R/tests/$f"
  done
  mkdir -p "$R/workspace"
  printf '0.1.0\n' >"$R/workspace/VERSION"
  printf '# Changelog\n\n## [Unreleased]\n\n### Added\n\n- a feature\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$R/workspace/CHANGELOG.md"
  printf '# Changelog\n\n## [Unreleased]\n\n### Product\n\n- a feature\n\n## [0.1.0] - 2026-11-01\n\n### Product\n\n- the start\n' \
    >"$R/CHANGELOG.md"
  git -C "$R" add -A
  git -C "$R" commit -q -m "chore(release): v0.1.0"
  git -C "$R" tag -a v0.1.0 -m v0.1.0
  git -C "$R" push -q origin HEAD:main HEAD:developer HEAD:qa v0.1.0
  if [ "${2:-}" = vm ]; then
    git -C "$R" tag -a vm0.1.0 -m vm0.1.0
    git -C "$R" push -q origin vm0.1.0
  fi
  mkdir -p "$R/$where"
  printf 'feature\n' >"$R/$where/feature.txt"
  git -C "$R" add "$where/feature.txt"
  git -C "$R" commit -q -m "feat: a feature"
  git -C "$R" push -q origin developer
  export CLAUDE_CODE_SESSION_ID=test-session
  rm -rf "$R/.history"
}

# The owner's order of the session, as tests/caw-order.py records it: <kind> <target> [<work>] (merge <work>: the
# /caw-bugfix --merge <work> that ends a fix).
order() {
  local named=""
  [ -z "${3:-}" ] || named="$(printf '\t%s' "$3")"
  mkdir -p "$R/.history/merge-orders/$1"
  printf 'order\t%s\t%s%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$2" "$named" >>"$R/.history/merge-orders/$1/test-session"
}

# Commits everything changed in a promotion or fix clone as its version commit, named by the tags the script recorded
# (caw.tag), or by the ones given.
version_commit() { # clone, [tags]
  git -C "$1" add -A
  OUT="$(git -C "$1" commit -q -m "chore(release): ${2:-$(git -C "$1" config --get caw.tag)}" 2>&1)"
  RC=$?
}

# The proof of a clone of the flow as the session runs it: each command of its plan (caw.proof: promote --open,
# bugfix --version, down), through run, which records its pass of HEAD.
prove_work() { # work
  local plan cmd words
  plan="$(git -C "$R/.work/clones/$1/claude-cli-agents-workspace" config --get caw.proof)"
  [ -n "$plan" ] || return 0
  while IFS= read -r cmd; do
    read -ra words <<<"$cmd"
    run run "$1" -- "${words[@]}"
  done <<<"${plan//; /$'\n'}"
}
prove() { prove_work "$TODAY-promote-$1"; } # target

# The publication of a promotion clone after its proof: promote <target> <work> <HEAD>.
publish() { # target
  prove "$1"
  run promote "$1" "$TODAY-promote-$1" "$(git -C "$R/.work/clones/$TODAY-promote-$1/claude-cli-agents-workspace" rev-parse HEAD)"
}

# BR-5 of git-flow: qa, like developer and main, never leaves a work clone in a session; outside a session (a terminal)
# the ref locks step aside, and the terms scan still holds.
test_flow_locks_step_aside_outside_a_session() {
  fixture
  git -C "$R" push -q origin main:qa
  run open "$B"
  commit_in a.txt one
  local qa
  qa="$(remote_sha qa)"
  in_clone push -q origin HEAD:qa
  rc_not 0
  has "never pushes qa"
  eq "qa unchanged in a session" "$qa" "$(remote_sha qa)"
  OUT="$(detached git -C "$C" push -q origin HEAD:qa 2>&1)"
  RC=$?
  rc_is 0
  eq "a terminal moves qa" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha qa)"
  printf 'acmecorp\n' >"$C/t.txt"
  git -C "$C" add t.txt
  git -C "$C" commit -q --no-verify -m "a term" >/dev/null 2>&1
  OUT="$(detached git -C "$C" push -q origin HEAD:refs/heads/chore/term 2>&1)"
  RC=$?
  rc_not 0
  eq "the terms scan holds outside a session" none "$(remote_sha heads/chore/term)"
}

# BR-4, BR-5: open takes the base and the start from the flow (fix-qa/ from the last version of qa, never its tip),
# refuses a way-down name, and the commit lock holds the clone's own branch on its base.
test_open_takes_the_base_from_the_flow() {
  flow_fixture
  git -C "$R" commit -q --allow-empty -m "after the version"
  git -C "$R" push -q origin developer:qa
  B="fix-qa/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  eq "base" qa "$(git -C "$C" config caw.base)"
  # The start is the parent of the clone's first commit, the migration records of the fix (bugfix-migration, AC-1).
  eq "start: the last version of qa" "$(git -C "$R" rev-parse 'v0.1.0^{commit}')" "$(git -C "$C" rev-parse HEAD^)"
  eq "the first commit: the migration records" "chore(migration): create $W" "$(git -C "$C" log -1 --format=%s)"
  run open "fix-qa-abc1234/login-null"
  rc_is 2
  has "only by the way down"
  run open qa
  rc_is 2
  commit_in b.txt two
  rc_is 0
  git -C "$C" config caw.base developer
  commit_in c.txt three
  rc_not 0
  has "refused"
  git -C "$C" config caw.base qa
  git -C "$C" switch -q --detach
  commit_in d.txt four
  rc_not 0
  has "never on a detached HEAD"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# W-16 of git-flow: open of a clone already open, from a session behind the root's facade, writes its hooks again and
# points its core.hooksPath at them through the product's trusted path (workspace/scripts/lib/flow-hooks.sh): a clone
# opened before a hook existed gets it and its locks hold.
test_open_repairs_the_hooks_of_an_old_clone() {
  flow_fixture
  run open "$B"
  rc_is 0
  local h
  rm -f "$C/.git/hooks/pre-commit" "$C/.git/hooks/pre-push" "$C/.git/hooks/post-commit"
  git -C "$C" config --unset core.hooksPath
  git -C "$C" config --add core.hooksPath "$BASE/no-hooks"
  git -C "$C" config --add core.hooksPath "$BASE/no-hooks-either"
  # The facade refuses the session's own git config of the hooks in a clone.
  OUT="$(cd "$C" && PATH="$R/tests/facade:$PATH" CLAUDECODE=1 git config core.hooksPath "$C/.git/hooks" 2>&1)"
  RC=$?
  rc_not 0
  run open "$B"
  rc_is 0
  has "(already open)"
  eq "hooks path repaired, one value" "$C/.git/hooks" "$(git -C "$C" config --get-all core.hooksPath)"
  for h in pre-commit pre-push post-commit post-merge post-rewrite; do
    [ -x "$C/.git/hooks/$h" ]; check "hook $h back" $?
  done
  git -C "$C" switch -q --detach
  commit_in d.txt four
  rc_not 0
  has "never on a detached HEAD"
  git -C "$C" reset -q
  rm -f "$C/d.txt"
  git -C "$C" switch -q "$B"
  commit_in e.txt five
  rc_is 0
  eq "the push hook runs again" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
}

# A pre-receive hook of the remote that records each push it receives as one line of the refs it updates
# ($BASE/pushes.log): one atomic push is one line.
log_pushes() {
  # shellcheck disable=SC2016  # the hook's own variables, expanded when it runs
  printf '#!/usr/bin/env bash\nrefs=""\nwhile read -r old new ref; do refs="$refs $ref"; done\necho "push:$refs" >>"%s/pushes.log"\nexit 0\n' "$BASE" \
    >"$REMOTE/hooks/pre-receive"
  chmod +x "$REMOTE/hooks/pre-receive"
  : >"$BASE/pushes.log"
}

# BR-11, BR-14, BR-8: /caw-promote qa: the candidate prepared in a clone, published only under the owner's order, with
# developer, qa and the annotated tag in one push, the closing check, and the order spent.
# AC-6 of git-flow part 2: a product change makes both candidates, vX.Y.Z-rc.N and vmX.Y.Z-rc.N, in one push, and the
# root changelog records the product's; the plan of the proof is the validations of the difference, never a suite or
# a test installation (maintenance-speed part 1, BR-7, AC-5).
test_promote_qa() {
  flow_fixture
  run promote qa --open
  rc_is 0
  has "version: v0.2.0-rc.1, the product's candidate"
  has "version: vm0.2.0-rc.1, the maintenance's candidate"
  has "proof: the product changed since qa (1 commit(s) in workspace/, install.sh)"
  has "proof: the maintenance unchanged since qa"
  has "proof: run in the clone: bash tests/check.sh --validations --base origin/qa --i18n-pending"
  hasnt "test-install"
  hasnt "--part"
  local P="$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace" sha dev
  grep -q '^## \[0.2.0-rc.1\] - ' "$P/workspace/CHANGELOG.md"; check "product changelog released as the candidate" $?
  grep -q '^## \[0.2.0-rc.1\] - ' "$P/CHANGELOG.md"; check "root changelog as the maintenance's candidate" $?
  sed -n '/^## \[0.2.0-rc.1\]/,/^## \[0.1.0\]/p' "$P/CHANGELOG.md" | grep -q '^- Product v0.2.0-rc.1 published in qa: see '
  check "the root changelog records the product's candidate in its section" $?
  # The session's commands run in the promotion clone like in any work clone (the suite, the translations).
  run run "$TODAY-promote-qa" -- git rev-parse HEAD
  rc_is 0
  has "$(remote_sha developer)"
  run status
  has "flow=promote-qa tag=v0.2.0-rc.1,vm0.2.0-rc.1"
  version_commit "$P"
  rc_is 0
  eq "nothing pushed by the clone" none "$(remote_sha heads/promote-qa)"
  sha="$(git -C "$P" rev-parse HEAD)"
  dev="$(remote_sha developer)"
  publish qa
  rc_not 0
  has "/caw-promote"
  eq "no order: developer unchanged" "$dev" "$(remote_sha developer)"
  run promote qa "$TODAY-promote-qa"
  rc_is 2
  has "usage: promote qa --open | promote qa <work> <sha>"
  order promote main
  publish qa
  rc_not 0
  eq "an order for main is none for qa" none "$(remote_sha tags/v0.2.0-rc.1)"
  order promote qa
  printf 'x\n' >"$P/stray.txt"
  publish qa
  rc_not 0
  has "not committed"
  eq "a file not committed: developer unchanged" "$dev" "$(remote_sha developer)"
  rm "$P/stray.txt"
  rm -rf "$P/.history/check-ledger"
  run promote qa "$TODAY-promote-qa" "$sha"
  rc_is 1
  has "  bash tests/caw-work.sh run $TODAY-promote-qa -- bash tests/check.sh --validations --base origin/qa --i18n-pending"
  eq "no recorded proof: developer unchanged" "$dev" "$(remote_sha developer)"
  log_pushes
  publish qa
  rc_is 0
  has "promotion done: v0.2.0-rc.1 vm0.2.0-rc.1"
  eq "one push of the branches and both tags" \
    "push: refs/heads/developer refs/heads/qa refs/tags/v0.2.0-rc.1 refs/tags/vm0.2.0-rc.1" "$(cat "$BASE/pushes.log")"
  eq "the maintenance's tag" "$sha" "$(git -C "$REMOTE" rev-parse 'vm0.2.0-rc.1^{commit}')"
  has "closing check: passed"
  eq "developer" "$sha" "$(remote_sha developer)"
  eq "qa" "$sha" "$(remote_sha qa)"
  eq "the tag" "$sha" "$(git -C "$REMOTE" rev-parse 'v0.2.0-rc.1^{commit}')"
  eq "annotated" tag "$(git -C "$REMOTE" cat-file -t v0.2.0-rc.1)"
  publish qa
  rc_not 0
  has "already ended"
  run close "$TODAY-promote-qa"
  rc_is 0
}

# The company-terms scan of what a promotion sends: a term the owner has not kept is a WARNING, never the term, and the
# promotion stops, nothing moved; the same command with --accept-terms keeps it (the accepted list of push
# --accept-terms) and publishes.
test_promote_stops_on_a_term() {
  flow_fixture
  run promote qa --open
  local P="$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace" dev
  printf 'acmecorp\n' >>"$P/workspace/CHANGELOG.md"
  version_commit "$P"
  dev="$(remote_sha developer)"
  order promote qa
  publish qa
  rc_not 0
  has "WARNING: company term at"
  has "--accept-terms"
  hasnt "acmecorp"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  eq "no tag" none "$(remote_sha tags/v0.2.0-rc.1)"
  run promote qa "$TODAY-promote-qa" "$(git -C "$P" rev-parse HEAD)" --accept-terms
  rc_is 0
  has "kept by the owner (--accept-terms)"
  grep -qx acmecorp "$AIWP_TERMS_FILE.accepted"; check "the term kept in the accepted list" $?
  eq "developer published" "$(git -C "$P" rev-parse HEAD)" "$(remote_sha developer)"
  [ "$(remote_sha tags/v0.2.0-rc.1)" != none ]; check "the tag published" $?
}

# AC-6, AC-7, BR-12 of git-flow part 2: a change of the maintenance alone is promoted (never "no product change"),
# only when nothing is pending at the root: qa gets vm0.2.0-rc.1 alone, in one push, the product's changelog and
# version untouched; the production makes only vm0.2.0, its plan the strict validations since the last final tag.
test_promote_the_maintenance_alone() {
  flow_fixture tests vm
  local P="$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace" M="$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace"
  local dev wlog
  dev="$(remote_sha developer)"
  printf 'x\n' >"$R/pending.txt"
  run promote qa --open
  rc_is 1
  has "pending at the root: files not committed at the root"
  [ ! -e "$P" ]; check "nothing created" $?
  rm "$R/pending.txt"
  git -C "$R" commit -q --allow-empty -m "local only"
  run promote qa --open
  rc_is 1
  has "developer at the root holds commits origin/developer lacks"
  git -C "$R" reset -q --hard HEAD~1
  run promote qa --open
  rc_is 0
  has "version: no product version: workspace/ and install.sh unchanged since qa"
  has "version: vm0.2.0-rc.1, the maintenance's candidate"
  hasnt "no product change"
  has "proof: the product unchanged since qa"
  has "proof: the maintenance changed since qa (1 commit(s)"
  has "proof: run in the clone: bash tests/check.sh --validations --base origin/qa --i18n-pending"
  wlog="$(git -C "$P" show "$dev:workspace/CHANGELOG.md")"
  eq "the product's changelog untouched" "$wlog" "$(cat "$P/workspace/CHANGELOG.md")"
  grep -q '^## \[0.2.0-rc.1\] - ' "$P/CHANGELOG.md"; check "the root changelog released" $?
  ! grep -q 'Product v' "$P/CHANGELOG.md"; check "no product publication recorded" $?
  version_commit "$P"
  eq "the version commit names the maintenance's tag" "chore(release): vm0.2.0-rc.1" "$(git -C "$P" log -1 --format=%s)"
  order promote qa
  log_pushes
  publish qa
  rc_is 0
  has "promotion done: vm0.2.0-rc.1 at"
  eq "one push, the maintenance's tag alone" "push: refs/heads/developer refs/heads/qa refs/tags/vm0.2.0-rc.1" "$(cat "$BASE/pushes.log")"
  eq "no product candidate" none "$(remote_sha tags/v0.2.0-rc.1)"
  run close "$TODAY-promote-qa"
  run promote main --open
  rc_is 0
  has "version: no product version: qa holds no product candidate not in production"
  has "version: vm0.2.0, the production of vm0.2.0-rc.1"
  has "proof: the product unchanged since v0.1.0"
  has "proof: the maintenance changed since vm0.1.0"
  has "proof: run in the clone: bash tests/check.sh --validations --base vm0.1.0"
  hasnt "i18n-pending"
  hasnt "test-install"
  eq "VERSION untouched" 0.1.0 "$(cat "$M/workspace/VERSION")"
  grep -q '^## \[0.2.0\] - ' "$M/CHANGELOG.md"; check "the root changelog made final" $?
  version_commit "$M"
  order promote main
  publish main
  rc_is 0
  has "documents: main"
  has "promotion done: vm0.2.0 at"
  eq "main" "$(git -C "$M" rev-parse HEAD)" "$(git -C "$REMOTE" rev-parse 'vm0.2.0^{commit}')"
  eq "no product version" none "$(remote_sha tags/v0.2.0)"
}

# AC-7 of git-flow part 2: a production with a product change only (the maintenance has only its records since its
# last final version) plans the strict validations and the document proof of the root changelog, no suite and no test
# installation; the root changelog records the product's release; a broken reference in a promoted document stops it
# with nothing moved (BR-5), and both final tags go in one push once it is fixed.
test_promote_main_of_a_product_change() {
  flow_fixture workspace vm
  promote_to_qa
  run promote main --open
  rc_is 0
  local M="$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace" main0
  has "version: v0.2.0, the production of v0.2.0-rc.1"
  has "version: vm0.2.0, the production of vm0.2.0-rc.1"
  has "proof: the product changed since v0.1.0"
  has "proof: the maintenance unchanged since vm0.1.0 (only its records"
  has "proof: run in the clone: bash tests/check.sh --validations --base vm0.1.0"
  hasnt "test-install"
  has "proof: the documents from main"
  sed -n '/^## \[0.2.0\]/,/^## \[0.1.0\]/p' "$M/CHANGELOG.md" | grep -q '^- Product v0.2.0 released: see '
  check "the root changelog records the product's release in its final section" $?
  printf '# Notes\n\nSee [the guide](missing-guide.md).\n' >"$M/notes.md"
  version_commit "$M"
  main0="$(remote_sha main)"
  order promote main
  publish main
  rc_is 1
  has "missing-guide.md"
  has "nothing moved on main and nothing is tagged: fix it by /caw-bugfix qa"
  eq "main unchanged" "$main0" "$(remote_sha main)"
  eq "no tag" none "$(remote_sha tags/vm0.2.0)"
  git -C "$M" reset -q --soft HEAD~1
  git -C "$M" rm -q --cached notes.md
  rm "$M/notes.md"
  version_commit "$M"
  log_pushes
  publish main
  rc_is 0
  has "promotion done: v0.2.0 vm0.2.0 at"
  eq "one push of main, qa and both tags" "push: refs/heads/main refs/heads/qa refs/tags/v0.2.0 refs/tags/vm0.2.0" "$(cat "$BASE/pushes.log")"
}

# W-9 of git-flow part 2, BR-5, AC-3: the standard of the documents a production promotes, the root's judged as the
# product's (validate.sh --only markdown, then flow-docs.py standard): a promoted root document out of it stops
# /caw-promote main with nothing moved; legacy debt is not judged, in a root document main already holds (never linted)
# or on a line of a promoted one the range did not write (pre-existing); fixed, the production goes on.
test_promote_main_proves_the_standard_of_root_documents() {
  flow_fixture tests vm
  mkdir -p "$R/docs"
  printf '# Old\n\nNOT-STANDARD\n' >"$R/docs/old.md"
  printf '# Legacy\n\nNOT-STANDARD\n' >"$R/docs/legacy.md"
  git -C "$R" add docs
  git -C "$R" commit -q -m "docs: legacy pages"
  git -C "$R" push -q origin developer developer:qa developer:main
  printf '# Guide\n\nNOT-STANDARD\n' >"$R/docs/guide.md"
  printf '\nA new line.\n' >>"$R/docs/legacy.md"
  printf 'more\n' >"$R/tests/more.txt"
  git -C "$R" add docs tests/more.txt
  git -C "$R" commit -q -m "feat: a guide"
  git -C "$R" push -q origin developer
  promote_to_qa
  run promote main --open
  rc_is 0
  local M="$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace" main0
  version_commit "$M"
  main0="$(remote_sha main)"
  order promote main
  : >"$DOCKER_LOG"
  publish main
  rc_is 1
  has "documents: their standard, workspace/scripts/validate.sh --only markdown on 3 file(s)"
  has "standard: docs/guide.md:3: error MD000/fake out of the standard"
  has "pre-existing: standard: docs/legacy.md:3: error MD000/fake"
  hasnt "old.md"
  has "nothing moved on main and nothing is tagged: fix it by /caw-bugfix qa"
  eq "main unchanged" "$main0" "$(remote_sha main)"
  eq "no tag" none "$(remote_sha tags/vm0.2.0)"
  grep -qx "markdownlint CHANGELOG.md" "$DOCKER_LOG"; check "the root changelog judged" $?
  ! grep -q "old.md" "$DOCKER_LOG"; check "the untouched page not judged" $?
  [ -z "$(find "$R/workspace/tmp" -mindepth 1 2>/dev/null)" ]; check "no copy left under workspace/tmp/" $?
  git -C "$M" reset -q --soft HEAD~1
  printf '# Guide\n\nStandard.\n' >"$M/docs/guide.md"
  version_commit "$M"
  publish main
  rc_is 0
  has "pre-existing: standard: docs/legacy.md:3: error MD000/fake"
  has "promotion done: vm0.2.0 at"
  eq "the tag" "$(git -C "$M" rev-parse HEAD)" "$(git -C "$REMOTE" rev-parse 'vm0.2.0^{commit}')"
}

# Maintenance-speed part 1, BR-7, AC-5: the plan of the proof of a promotion is the validations of what it promotes,
# whatever changed (a document, a translation, a record, the maintenance, the product): never a suite, a --part or a
# test installation; strict at the production (no --i18n-pending), from its last final tag. W-10 of git-flow part 2,
# the plan by what changed, is gone with the suites: each area was proven by the request that changed it.
test_proof_plan_is_the_validations() {
  local where
  for where in docs i18n/pt-BR/docs maintainers/requests tests workspace; do
    flow_fixture "$where" vm
    run promote qa --open
    rc_is 0
    has "proof: run in the clone: bash tests/check.sh --validations --base origin/qa --i18n-pending"
    has "proof: no suite and no test installation"
    hasnt "--part"
    hasnt "test-install"
    eq "the plan recorded ($where)" "bash tests/check.sh --validations --base origin/qa --i18n-pending" \
      "$(git -C "$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace" config --get caw.proof)"
  done
  promote_to_qa_opened
  run promote main --open
  rc_is 0
  has "proof: run in the clone: bash tests/check.sh --validations --base vm0.1.0"
  hasnt "--part"
  hasnt "--all"
  hasnt "test-install"
}

# Publishes the promotion clone to qa that promote qa --open made, under the order, and closes it.
promote_to_qa_opened() {
  version_commit "$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace"
  order promote qa
  publish qa
  rc_is 0
  run close "$TODAY-promote-qa"
}

# Promotes developer to qa as v0.2.0-rc.1 under the order (the start of the production tests).
promote_to_qa() {
  run promote qa --open
  version_commit "$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace"
  order promote qa
  publish qa
  run close "$TODAY-promote-qa"
}

# BR-11, BR-14, BR-29: /caw-promote main: the newest candidate plus one version commit on main and qa with the final
# tag; then the cycle close takes it down to developer, which moved since, through a way-down clone.
test_promote_main_and_the_cycle_close() {
  flow_fixture
  promote_to_qa
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --ff-only origin/developer
  printf 'later\n' >"$R/later.txt"
  git -C "$R" add later.txt
  git -C "$R" commit -q -m "feat: later work"
  git -C "$R" push -q origin developer
  run promote main --open
  rc_is 0
  has "version: v0.2.0"
  local P="$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace" sha D
  eq "VERSION" 0.2.0 "$(cat "$P/workspace/VERSION")"
  grep -q '^## \[0.2.0\] - ' "$P/workspace/CHANGELOG.md"; check "final section" $?
  version_commit "$P"
  sha="$(git -C "$P" rev-parse HEAD)"
  order promote main
  run promote main "$TODAY-promote-main" "$(git -C "$P" rev-parse HEAD^)"
  rc_not 0
  has "the commit the checks judged"
  eq "main unchanged" "$(git -C "$REMOTE" rev-parse 'v0.1.0^{commit}')" "$(remote_sha main)"
  # W-2 of the merge review: the sha is mandatory, and main moves only on a recorded passing proof of it.
  run promote main "$TODAY-promote-main"
  rc_is 2
  has "usage: promote main --open | promote main <work> <sha>"
  run promote main "$TODAY-promote-main" "$sha"
  rc_is 1
  has "  bash tests/caw-work.sh run $TODAY-promote-main -- bash tests/check.sh --validations --base v0.1.0"
  hasnt "test-install"
  has "no recorded passing proof of ${sha:0:12}"
  eq "no proof: main unchanged" "$(git -C "$REMOTE" rev-parse 'v0.1.0^{commit}')" "$(remote_sha main)"
  eq "no proof: no tag" none "$(remote_sha tags/v0.2.0)"
  PROOF_FAIL=1 run run "$TODAY-promote-main" -- bash tests/check.sh --validations --base v0.1.0
  rc_is 1
  has "failed (exit 1) on ${sha:0:12}; nothing recorded"
  printf 'x\n' >"$P/stray.txt"
  run run "$TODAY-promote-main" -- bash tests/check.sh --validations --base v0.1.0
  rc_is 0
  has "nothing recorded"
  rm "$P/stray.txt"
  run promote main "$TODAY-promote-main" "$sha"
  rc_is 1
  has "no recorded passing proof of ${sha:0:12}"
  eq "a pass with a file not committed records nothing: main unchanged" "$(git -C "$REMOTE" rev-parse 'v0.1.0^{commit}')" "$(remote_sha main)"
  PROOF_LOG="$BASE/proof.$CURRENT.log" run run "$TODAY-promote-main" -- bash tests/check.sh --validations --base v0.1.0
  rc_is 0
  has "proof: bash tests/check.sh --validations --base v0.1.0: passed on ${sha:0:12}, recorded for its publication"
  eq "the command ran in the clone" "check.sh --validations --base v0.1.0" "$(cat "$BASE/proof.$CURRENT.log")"
  run promote main "$TODAY-promote-main" "$sha"
  rc_is 0
  has "promotion done: v0.2.0"
  has "down $TODAY-promote-main"
  eq "main" "$sha" "$(remote_sha main)"
  eq "qa" "$sha" "$(remote_sha qa)"
  eq "the tag" "$sha" "$(git -C "$REMOTE" rev-parse 'v0.2.0^{commit}')"
  # BR-7, AC-6 of maintenance-speed part 1: a clean way down carries commits already proven: no proof, no suite.
  : >"$BASE/proof.$CURRENT.log"
  PROOF_LOG="$BASE/proof.$CURRENT.log" run down "$TODAY-promote-main"
  rc_is 0
  has "merged: qa"
  has "a clean merge carries commits already proven, no proof"
  hasnt "tests/check.sh"
  D="$R/.work/clones/$TODAY-promote-main-to-developer/claude-cli-agents-workspace"
  eq "the way-down branch on the remote" "$(git -C "$D" rev-parse HEAD)" "$(remote_sha "heads/$(git -C "$D" config caw.branch)")"
  PROOF_LOG="$BASE/proof.$CURRENT.log" run down "$TODAY-promote-main"
  rc_is 0
  has "proof: a clean merge of developer and ${sha:0:12}: commits already proven, no proof"
  has "way down: developer at"
  eq "no proof ran in the clean way down" "" "$(cat "$BASE/proof.$CURRENT.log")"
  has "cycle closed"
  git -C "$REMOTE" merge-base --is-ancestor "$sha" developer; check "developer holds the production" $?
  git -C "$REMOTE" merge-base --is-ancestor "$(git -C "$REMOTE" rev-parse 'v0.2.0-rc.1^{commit}')" main; check "main holds the candidate" $?
  run down "$TODAY-promote-main"
  rc_not 0
  has "already ended"
  # A second cycle close, under a new order, changes nothing.
  order promote main
  local before
  before="$(remote_sha developer)"
  run down "$TODAY-promote-main"
  rc_is 0
  has "cycle closed"
  eq "developer unchanged" "$before" "$(remote_sha developer)"
}

# index-json part 4: the flow fixture with the index of maintainers/ on developer: alpha and beta in dev with repos at
# the feature commit (in developer), gamma in dev at a commit developer does not hold. Prints nothing.
flow_requests_fixture() { # [flow_fixture arguments]
  flow_fixture "$@"
  cp "$HERE/../.gitattributes" "$R/.gitattributes"
  mkdir -p "$R/maintainers/requests/to-do"
  local n s at outside
  at="$(git -C "$R" rev-parse HEAD)"
  outside="$(git -C "$R" commit-tree "$(git -C "$R" rev-parse 'HEAD^{tree}')" -p HEAD -m "not on developer")"
  for n in alpha beta gamma; do
    printf '# %s\n' "$n" >"$R/maintainers/requests/to-do/$n.md"
    ix_at "$R" add request "$n" summary="The $n request" ready=true
    for s in doing dev; do ix_at "$R" move "$n" "$s"; done
    s="$at"
    [ "$n" != gamma ] || s="$outside"
    ix_at "$R" set "$n" "repos=[{\"name\": \"claude-cli-agents-workspace\", \"sha\": \"$s\"}]"
  done
  git -C "$R" add -A
  git -C "$R" commit -q -m "docs(requests): three requests merged"
  git -C "$R" push -q origin developer
}

# index-json part 4, AC-4, BR-5: /caw-promote qa moves the requests whose sha is in developer to qa inside its version
# commit, and /caw-promote main moves them to main inside its version commit; no other commit on qa or main, and the
# way down takes them into developer.
test_promote_moves_the_requests_in_the_version_commit() {
  flow_requests_fixture
  local P="$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace" start sha M
  start="$(remote_sha developer)"
  run promote qa --open
  rc_is 0
  has "requests: 2 moved from dev to qa in the version commit: alpha beta"
  has "requests: request:gamma stays in dev: claude-cli-agents-workspace (not in qa yet)"
  eq "staged, not committed" "$start" "$(git -C "$P" rev-parse HEAD)"
  version_commit "$P"
  rc_is 0
  sha="$(git -C "$P" rev-parse HEAD)"
  order promote qa
  publish qa
  rc_is 0
  has "promotion done:"
  eq "qa is the version commit" "$sha" "$(remote_sha qa)"
  eq "developer is the version commit" "$sha" "$(remote_sha developer)"
  eq "its parent is the developer promoted" "$start" "$(git -C "$REMOTE" rev-parse "$sha^")"
  eq "alpha in qa" qa "$(status_on_remote alpha qa)"
  eq "beta in qa" qa "$(status_on_remote beta qa)"
  eq "gamma stays in dev" dev "$(status_on_remote gamma qa)"
  git -C "$REMOTE" cat-file -e "qa:maintainers/requests/qa/alpha.md"; check "the file in qa/" $?
  run close "$TODAY-promote-qa"
  M="$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace"
  run promote main --open
  rc_is 0
  has "requests: 2 moved from qa to main in the version commit: alpha beta"
  version_commit "$M"
  sha="$(git -C "$M" rev-parse HEAD)"
  order promote main
  publish main
  rc_is 0
  has "promotion done:"
  eq "main is the version commit" "$sha" "$(remote_sha main)"
  eq "one commit over the candidate" "$(remote_sha qa)" "$sha"
  eq "alpha in main" main "$(status_on_remote alpha main)"
  eq "gamma still in dev" dev "$(status_on_remote gamma main)"
  run down "$TODAY-promote-main"
  rc_is 0
  has "cycle closed"
  eq "developer holds it" main "$(status_on_remote alpha developer)"
}

# BR-5: a version commit that does anything else in maintainers/ (an edit of a request, a move the promotion did not
# make, a reached request left out) is refused with nothing moved; and the requests stay in dev when the promotion
# stops (close --discard).
test_promote_refuses_a_version_commit_beyond_its_moves() {
  flow_requests_fixture
  local P="$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace" dev qa
  dev="$(remote_sha developer)"
  qa="$(remote_sha qa)"
  run promote qa --open
  rc_is 0
  printf 'edited\n' >>"$P/maintainers/requests/qa/alpha.md"
  version_commit "$P"
  order promote qa
  publish qa
  rc_is 1
  has "the version commit moves its requests otherwise than the promotion does"
  has "nothing moved"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  eq "qa unchanged" "$qa" "$(remote_sha qa)"
  # The move of beta undone by hand: a reached request left out.
  git -C "$P" reset -q --hard HEAD^
  git -C "$P" checkout -q HEAD -- maintainers
  git -C "$P" clean -q -fd -- maintainers
  python3 -I -B "$R/workspace/scripts/index.py" --root "$P/maintainers" move alpha qa >/dev/null
  version_commit "$P"
  publish qa
  rc_is 1
  has "request:beta reached qa (its sha is in"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  # gamma moved too, though developer does not hold its sha.
  git -C "$P" reset -q --hard HEAD^
  for n in alpha beta gamma; do python3 -I -B "$R/workspace/scripts/index.py" --root "$P/maintainers" move "$n" qa >/dev/null; done
  version_commit "$P"
  publish qa
  rc_is 1
  has "request:gamma is moved to qa, but its recorded sha is not in"
  eq "qa unchanged" "$qa" "$(remote_sha qa)"
  run close "$TODAY-promote-qa" --discard
  rc_is 0
  eq "alpha still in dev" dev "$(status_on_remote alpha)"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
}

# BR-5: a promotion of the maintenance alone moves its requests too; with no index, nothing changes in the promotion.
test_promote_of_the_maintenance_alone_moves_its_requests() {
  flow_requests_fixture tests vm
  local P="$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace"
  run promote qa --open
  rc_is 0
  has "proof: the product unchanged since qa"
  has "requests: 2 moved from dev to qa in the version commit: alpha beta"
  version_commit "$P"
  order promote qa
  publish qa
  rc_is 0
  eq "alpha in qa" qa "$(status_on_remote alpha qa)"
}

# BR-24, BR-29: a cycle close whose merge conflicts stops with the files; the session adapts them, commits (the
# commit lock holds the way-down branch), and the same command publishes it once the proof of what the adaptation
# touches is recorded (maintenance-speed part 1, BR-7): the validations alone, even when a file that differs from git's
# own merge is of an area of tests/proofs.json (here the layers' area): its tests are those execute-before-commit.sh
# names, never a suite of what the merge carries nor a whole area proof.
test_down_stops_on_a_conflict() {
  flow_fixture
  promote_to_qa
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --ff-only origin/developer
  sed 's/^## \[Unreleased\]$/## [Unreleased]\n\n### Added\n\n- later work/' "$R/workspace/CHANGELOG.md" >"$R/c.tmp"
  mv "$R/c.tmp" "$R/workspace/CHANGELOG.md"
  git -C "$R" commit -q -am "feat: later work"
  git -C "$R" push -q origin developer
  run promote main --open
  version_commit "$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace"
  order promote main
  publish main
  rc_is 0
  run down "$TODAY-promote-main"
  rc_is 1
  has "conflict: workspace/CHANGELOG.md"
  # bugfix-flow BR-11, AC-10: the analysis package of the conflict (flow-bugfix.py package), named in the next: line.
  has "the analysis package in .work/way-down/$TODAY-promote-main/developer/"
  local pkg="$R/.work/way-down/$TODAY-promote-main/developer" f
  for f in index.txt upper-tree.txt base-tree.txt fix.diff lower.diff conflicts.txt; do
    [ -s "$pkg/$f" ]; check "the package holds $f" $?
  done
  grep -qx 'workspace/CHANGELOG.md' "$pkg/conflicts.txt"; check "the package names the conflict" $?
  local D="$R/.work/clones/$TODAY-promote-main-to-developer/claude-cli-agents-workspace"
  run down "$TODAY-promote-main"
  rc_not 0
  has "not committed"
  printf '# Changelog\n\n## [Unreleased]\n\n### Added\n\n- later work\n\n## [0.2.0] - 2026-12-05\n\n### Added\n\n- a feature\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$D/workspace/CHANGELOG.md"
  printf '#!/usr/bin/env bash\necho "test-caw-layers.sh $*" >>"${PROOF_LOG:-/dev/null}"\n' >"$D/tests/test-caw-layers.sh"
  git -C "$D" add workspace/CHANGELOG.md tests/test-caw-layers.sh
  OUT="$(git -C "$D" commit -q --no-edit 2>&1)"
  RC=$?
  rc_is 0
  local dw="$TODAY-promote-main-to-developer" dev plan
  plan="bash tests/check.sh --validations --base origin/developer --i18n-pending; bash tests/test-caw-layers.sh"
  dev="$(remote_sha developer)"
  run down "$TODAY-promote-main"
  rc_is 1
  has "proof: the adaptation touches tests/test-caw-layers.sh workspace/CHANGELOG.md"
  has "proof: run in the clone: $plan"
  has "  bash tests/caw-work.sh run $dw -- bash tests/check.sh --validations --base origin/developer --i18n-pending"
  has "  bash tests/caw-work.sh run $dw -- bash tests/test-caw-layers.sh"
  has "no recorded passing proof of $(git -C "$D" rev-parse --short=12 HEAD)"
  eq "no proof: developer unchanged" "$dev" "$(remote_sha developer)"
  eq "the plan recorded in the clone" "$plan" "$(git -C "$D" config --get caw.proof)"
  run run "$dw" -- bash tests/check.sh --validations --base origin/developer --i18n-pending
  rc_is 0
  has "recorded for its publication"
  run down "$TODAY-promote-main"
  rc_is 1
  hasnt "-- bash tests/check.sh"
  has "  bash tests/caw-work.sh run $dw -- bash tests/test-caw-layers.sh"
  eq "a proof of the plan missing: developer unchanged" "$dev" "$(remote_sha developer)"
  : >"$BASE/proof.$CURRENT.log"
  PROOF_LOG="$BASE/proof.$CURRENT.log" run run "$dw" -- bash tests/test-caw-layers.sh
  rc_is 0
  eq "the proof of the area ran in the clone" "test-caw-layers.sh " "$(cat "$BASE/proof.$CURRENT.log")"
  run down "$TODAY-promote-main"
  rc_is 0
  has "cycle closed"
  grep -q '^- later work$' <(git -C "$REMOTE" show developer:workspace/CHANGELOG.md); check "the newer work kept" $?
  grep -q '^## \[0.2.0\] - ' <(git -C "$REMOTE" show developer:workspace/CHANGELOG.md); check "the final section on developer" $?
}

# BR-12, BR-23: /caw-bugfix qa: the fix from the last candidate of qa, published as the next patch of it as its rc.1
# (bugfix-flow BR-5: the product's flow-bugfix.py version; Unreleased released as a section of its own, the candidate
# of the cycle left as it is; each tag's message the version it patches), then down to developer with its descent tag
# (BR-7). Maintenance-speed part 1, BR-7: the fix is proven in its own
# clone by the check of a merge alone (bugfix --version records it) and the tests execute-before-commit.sh names, and its
# publication refuses with no recorded pass.
test_bugfix_qa() {
  flow_fixture
  promote_to_qa
  B="fix-qa/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  eq "from the candidate" "$(git -C "$REMOTE" rev-parse 'v0.2.0-rc.1^{commit}')" "$(git -C "$C" rev-parse HEAD^)"
  local f
  for f in workspace/CHANGELOG.md CHANGELOG.md; do
    sed 's/^## \[Unreleased\]$/## [Unreleased]\n\n### Fixed\n\n- the login/' "$C/$f" >"$C/c.tmp"
    mv "$C/c.tmp" "$C/$f"
    git -C "$C" add "$f"
  done
  commit_in workspace/fix.txt fixed "fix: the login"
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "version: v0.2.1-rc.1, the product's"
  has "version: vm0.2.1-rc.1, the maintenance's"
  has "proof: run in the clone: bash tests/check.sh --merge --base origin/qa --i18n-pending"
  has "proof: its tests are those bash workspace/scripts/execute-before-commit.sh $C $B origin/qa names, each run by name through bash tests/caw-work.sh run $W --level 3 -- <test>: a partial run is the proof"
  eq "the plan recorded" "bash tests/check.sh --merge --base origin/qa --i18n-pending" "$(git -C "$C" config --get caw.proof)"
  grep -q '^## \[0.2.1-rc.1\] - ' "$C/workspace/CHANGELOG.md"; check "a section of its own" $?
  grep -q '^## \[0.2.0-rc.1\] - ' "$C/workspace/CHANGELOG.md"; check "the candidate of the cycle kept" $?
  has "vm0.2.1-rc.1: a patch of vm0.2.0-rc.1"
  eq "the messages recorded" "v0.2.1-rc.1 v0.2.1-rc.1: a patch of v0.2.0-rc.1|vm0.2.1-rc.1 vm0.2.1-rc.1: a patch of vm0.2.0-rc.1" \
    "$(git -C "$C" config --get-all caw.tagmessage | paste -sd '|' -)"
  grep -q '^- Product v0.2.1-rc.1 published in qa' "$C/CHANGELOG.md"; check "the root changelog records the product" $?
  version_commit "$C"
  run bugfix "$W" v0.2.1-rc.1
  rc_is 2
  has "not v0.2.1-rc.1"
  local qa0
  qa0="$(remote_sha qa)"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 1
  has "  bash tests/caw-work.sh run $W -- bash tests/check.sh --merge --base origin/qa --i18n-pending"
  has "no recorded passing proof of $(git -C "$C" rev-parse --short=12 HEAD)"
  eq "no proof: qa unchanged" "$qa0" "$(remote_sha qa)"
  eq "no proof: no tag" none "$(remote_sha tags/vm0.2.1-rc.1)"
  : >"$BASE/proof.$CURRENT.log"
  PROOF_LOG="$BASE/proof.$CURRENT.log" run run "$W" -- bash tests/check.sh --merge --base origin/qa --i18n-pending
  rc_is 0
  has "recorded for its publication"
  eq "the check of a merge ran in the fix clone" "check.sh --merge --base origin/qa --i18n-pending" "$(cat "$BASE/proof.$CURRENT.log")"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  has "published: qa at"
  eq "the tag" "$(git -C "$C" rev-parse HEAD)" "$(git -C "$REMOTE" rev-parse 'v0.2.1-rc.1^{commit}')"
  eq "the maintenance's tag" "$(git -C "$C" rev-parse HEAD)" "$(git -C "$REMOTE" rev-parse 'vm0.2.1-rc.1^{commit}')"
  tag_message_is vm0.2.1-rc.1 "vm0.2.1-rc.1: a patch of vm0.2.0-rc.1"
  tag_message_is v0.2.1-rc.1 "v0.2.1-rc.1: a patch of v0.2.0-rc.1"
  eq "AC-15: no descent tag before the way down" "" "$(git -C "$REMOTE" tag --list 'down/*')"
  # bugfix-flow BR-13: a /caw-bugfix qa typed since is no order to take the fix down: refused, nothing moved.
  local dev0
  dev0="$(remote_sha developer)"
  order bugfix qa
  run down "$W"
  rc_is 1
  has "/caw-bugfix --merge $W"
  eq "no order: developer unchanged" "$dev0" "$(remote_sha developer)"
  order bugfix merge "$W"
  run down "$W"
  rc_is 0
  # bugfix-flow BR-16: the works of the fix to close, after close's own check of them all.
  has "close: $W"
  has "fix done"
  git -C "$REMOTE" merge-base --is-ancestor qa developer; check "developer holds the fix" $?
  # BR-7: developer gets the one descent tag of the fix, of the maintenance's series, with developer.
  eq "the descent tag on developer" "$(remote_sha developer)" "$(git -C "$REMOTE" rev-parse -q --verify 'down/vm0.2.1-rc.1^{commit}' || echo none)"
  eq "one descent tag" "down/vm0.2.1-rc.1" "$(git -C "$REMOTE" tag --list 'down/*')"
  tag_message_is down/vm0.2.1-rc.1 "down/vm0.2.1-rc.1: the way down of vm0.2.1-rc.1 into developer"
  eq "developer never gets a version tag" "" "$(git -C "$REMOTE" tag --points-at developer --list 'v*')"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# The message of an annotated tag of the remote: tag_message_is <tag> <message>.
tag_message_is() {
  eq "the message of $1" "$2" "$(git -C "$REMOTE" cat-file tag "refs/tags/$1" 2>/dev/null | awk 'body { print; next } /^$/ { body = 1 }')"
}

# A company term in a fix of qa: its branch reaches the remote only through push --accept-terms (the owner keeps
# it), so the publication and the way down send nothing new to scan. bugfix and down take --accept-terms only last,
# never after --version or another word, and with it publish and end as they would without.
test_bugfix_and_down_take_accept_terms() {
  flow_fixture
  promote_to_qa
  W="$TODAY-login-term"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open fix-qa/login-term
  rc_is 0
  local f
  for f in workspace/CHANGELOG.md CHANGELOG.md; do
    sed 's/^## \[Unreleased\]$/## [Unreleased]\n\n### Fixed\n\n- the login/' "$C/$f" >"$C/c.tmp"
    mv "$C/c.tmp" "$C/$f"
    git -C "$C" add "$f"
  done
  commit_in workspace/fix.txt acmecorp "fix: the login"
  run bugfix "$W" --version --accept-terms
  rc_is 2
  has "usage: bugfix <work> --version | bugfix <work> <tag>... [--accept-terms]"
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  : >"$BASE/proof.$CURRENT.log"
  PROOF_LOG="$BASE/proof.$CURRENT.log" run run "$W" -- bash tests/check.sh --merge --base origin/qa --i18n-pending
  rc_is 0
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 1
  has "the fix is not pushed as it is here: bash tests/caw-work.sh push $W"
  hasnt "acmecorp"
  eq "the term not pushed: no tag" none "$(remote_sha tags/vm0.2.1-rc.1)"
  run push "$W" --accept-terms
  rc_is 0
  grep -qx acmecorp "$AIWP_TERMS_FILE.accepted"; check "the term kept in the accepted list" $?
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1 --accept-terms
  rc_is 0
  has "published: qa at"
  hasnt "acmecorp"
  run down "$W" extra
  rc_is 2
  has "usage: down <work> [--accept-terms]"
  run down "$W" --accept-terms
  rc_is 0
  has "fix done"
  git -C "$REMOTE" merge-base --is-ancestor qa developer; check "developer holds the fix" $?
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# BR-12, BR-23, BR-24: /caw-bugfix main: the fix from the last version of main, its patch tag, the fix branch off the
# remote, then the way down main -> qa (a fast-forward) -> developer (a way-down clone). bugfix-flow BR-13, BR-14,
# BR-16, AC-14, AC-15: the /caw-bugfix main that opened the fix versions and publishes nothing, nor a /caw-bugfix --merge
# of another work; at fix done close's own check of every work of the fix, all or none: a commit not pushed in a
# way-down clone closes nothing, names it and leaves the order open; settled, one close: line per work, then closed,
# the work branches gone and every tag kept.
test_bugfix_main_and_its_way_down() {
  flow_fixture
  B="fix-main/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  eq "from the last version of main" "$(git -C "$R" rev-parse 'v0.1.0^{commit}')" "$(git -C "$C" rev-parse HEAD^)"
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- the login\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$C/workspace/CHANGELOG.md"
  cp "$C/workspace/CHANGELOG.md" "$C/CHANGELOG.md"
  git -C "$C" add workspace/CHANGELOG.md CHANGELOG.md
  commit_in workspace/fix.txt fixed "fix: the login"
  order bugfix main
  run bugfix "$W" --version
  rc_is 1
  has "/caw-bugfix --merge $W"
  has "only opens and works the fix"
  eq "AC-15: nothing versioned" "" "$(git -C "$C" config --get caw.tag || true)"
  eq "AC-15: VERSION as it was" 0.1.0 "$(cat "$C/workspace/VERSION")"
  order bugfix merge 2026-01-01-other-fix
  run bugfix "$W" --version
  rc_is 1
  has "--merge named 2026-01-01-other-fix, not $W"
  order bugfix merge "$W"
  run bugfix "$W" --version
  rc_is 0
  has "version: v0.1.1, the product's (v0.1.1: a patch of v0.1.0)"
  # A-1 of git-flow part 2: the maintenance's first patch on main, with no vm tag there, continues its CHANGELOG.md.
  has "version: vm0.1.1, the maintenance's (vm0.1.1: a patch of 0.1.0 (CHANGELOG.md))"
  eq "VERSION" 0.1.1 "$(cat "$C/workspace/VERSION")"
  grep -q '^## \[0.1.1\] - ' "$C/CHANGELOG.md"; check "the root changelog takes the maintenance's patch" $?
  grep -q '^- Product v0.1.1 released' "$C/CHANGELOG.md"; check "and records the product's" $?
  has "proof: run in the clone: bash tests/check.sh --merge --base origin/main"
  has "proof: its tests are those bash workspace/scripts/execute-before-commit.sh $C $B origin/main names, each run by name through bash tests/caw-work.sh run $W --level 3 -- <test>: a partial run is the proof"
  hasnt "i18n-pending"
  version_commit "$C"
  local sha
  sha="$(git -C "$C" rev-parse HEAD)"
  # A /caw-bugfix main typed again is no order to publish: refused, nothing moved, naming the --merge.
  order bugfix main
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 1
  has "/caw-bugfix --merge"
  eq "no order: main unchanged" "$(git -C "$REMOTE" rev-parse 'v0.1.0^{commit}')" "$(remote_sha main)"
  order bugfix merge
  run bugfix "$W" v0.1.1-rc.1
  rc_is 2
  # A fix clone versioned before its plan was recorded gets it at the publication, and is refused until it passes.
  git -C "$C" config --unset caw.proof
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 1
  has "  bash tests/caw-work.sh run $W -- bash tests/check.sh --merge --base origin/main"
  has "nothing moved on main"
  eq "no proof: main unchanged" "$(git -C "$REMOTE" rev-parse 'v0.1.0^{commit}')" "$(remote_sha main)"
  prove_work "$W"
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 0
  has "published: main at"
  eq "main" "$sha" "$(remote_sha main)"
  eq "the tag" "$sha" "$(git -C "$REMOTE" rev-parse 'v0.1.1^{commit}')"
  eq "the maintenance's tag" "$sha" "$(git -C "$REMOTE" rev-parse 'vm0.1.1^{commit}')"
  eq "the fix branch left the remote" none "$(remote_sha "heads/$B")"
  tag_message_is v0.1.1 "v0.1.1: a patch of v0.1.0"
  run down "$W"
  rc_is 0
  # The fix has its migration record: the step into qa goes through its way-down clone, a fast-forward or not.
  has "way down: qa at"
  git -C "$REMOTE" merge-base --is-ancestor "$sha" qa; check "qa holds the fix" $?
  # BR-6: qa held a final (a closed cycle): it takes the fix as it is, with no tag of its own.
  eq "no new candidate on qa" "" "$(git -C "$REMOTE" tag --list '*-rc.*')"
  # AC-14: a commit not pushed in the way-down clone of qa (the remote refuses its push; the clone's hooks run, so
  # the session's git facade lets the commit through): the fix done closes nothing.
  local Q="$R/.work/clones/$W-to-qa/claude-cli-agents-workspace" w orders="$R/.history/merge-orders/bugfix/test-session"
  # shellcheck disable=SC2016  # the hook's own variables, expanded when it runs
  printf '#!/usr/bin/env bash\nwhile read -r old new ref; do case "$ref" in refs/heads/fix-*) echo "refused: $ref" >&2; exit 1 ;; esac; done\nexit 0\n' \
    >"$REMOTE/hooks/pre-receive"
  chmod +x "$REMOTE/hooks/pre-receive"
  printf 'note\n' >"$Q/note.txt"
  git -C "$Q" add note.txt
  local note
  note="$(git -C "$Q" commit -q -m "chore: a note left here" 2>&1)" || true
  rm -f "$REMOTE/hooks/pre-receive"
  eq "the note committed ($note)" "chore: a note left here" "$(git -C "$Q" log -1 --format=%s)"
  eq "the note is the one commit off the remote" 1 "$(git -C "$Q" rev-list --count HEAD --not --remotes)"
  run down "$W"
  rc_is 1
  has "way down: developer at"
  has "its close comes at fix done"
  has "refused: closing .work/clones/$W-to-qa would lose:"
  has "  claude-cli-agents-workspace: commits not on the remote"
  has "nothing is closed in any of them"
  hasnt "close: "
  ! printf '%s\n' "$OUT" | grep -qx 'fix done'; check "no fix done" $?
  for w in "$W" "$W-to-qa" "$W-to-developer"; do
    [ -d "$R/.work/clones/$w" ]; check "AC-14: $w kept" $?
  done
  [ "$(tail -n 1 "$orders" | cut -f 1)" = order ]; check "the order not spent" $?
  git -C "$Q" reset -q --hard HEAD^
  run down "$W"
  rc_is 0
  for w in "$W" "$W-to-qa" "$W-to-developer"; do has "close: $w"; done
  has "fix done"
  [ "$(tail -n 1 "$orders" | cut -f 1)" = fixed ]; check "the order spent" $?
  git -C "$REMOTE" merge-base --is-ancestor "$sha" developer; check "developer holds the fix" $?
  eq "the descent tag on developer" "$(remote_sha developer)" "$(git -C "$REMOTE" rev-parse -q --verify 'down/vm0.1.1^{commit}' || echo none)"
  # BR-16: the close of each line: the clones go, no work branch of the fix stays, every tag stays.
  local tags
  tags="$(git -C "$REMOTE" tag --list | LC_ALL=C sort | tr '\n' ' ')"
  for w in "$W" "$W-to-qa" "$W-to-developer"; do
    run close "$w"
    rc_is 0
    [ ! -e "$R/.work/clones/$w" ]; check "AC-14: $w closed" $?
  done
  eq "AC-14: no work branch of the fix on the remote" "" "$(git -C "$REMOTE" for-each-ref --format='%(refname:short)' refs/heads | grep '^fix-' || true)"
  eq "AC-14: no tracking ref of a work branch of the fix at the root" "" "$(git -C "$R" for-each-ref --format='%(refname)' refs/remotes/origin | grep '^refs/remotes/origin/fix-' || true)"
  eq "AC-14: every tag kept" "$tags" "$(git -C "$REMOTE" tag --list | LC_ALL=C sort | tr '\n' ' ')"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# bugfix-flow AC-5, AC-6, AC-7, BR-6, BR-7, BR-9: a fix of main while qa holds a candidate: the patch of main is not
# blocked by it (the product's flow-bugfix.py version), its tags say what they patch; nothing of the way down happens
# before the publication (AC-15); on the way down qa takes a new candidate (down-version: the cycle's next rc, its
# message the fix it includes), its changelogs written by down-changelog (the cycle's candidate renamed to it, the fix's
# entries in its Fixed, the fix's own section kept), with no proof due for them, pushed with qa; developer then gets
# the descent tag of that candidate and no version tag.
test_bugfix_main_with_a_candidate_in_qa() {
  flow_fixture workspace vm
  promote_to_qa
  B="fix-main/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- the total\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$C/workspace/CHANGELOG.md"
  cp "$C/workspace/CHANGELOG.md" "$C/CHANGELOG.md"
  git -C "$C" add workspace/CHANGELOG.md CHANGELOG.md
  commit_in workspace/fix.txt fixed "fix: the total"
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "version: v0.1.1, the product's (v0.1.1: a patch of v0.1.0)"
  has "version: vm0.1.1, the maintenance's (vm0.1.1: a patch of vm0.1.0)"
  grep -q '^## \[0.1.1\] - ' "$C/CHANGELOG.md"; check "the root changelog takes the patch" $?
  version_commit "$C"
  eq "AC-15: nothing tagged before the publication" "none none" "$(remote_sha tags/vm0.1.1) $(remote_sha tags/vm0.2.0-rc.2)"
  prove_work "$W"
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 0
  has "published: main at"
  tag_message_is vm0.1.1 "vm0.1.1: a patch of vm0.1.0"
  eq "AC-15: no descent tag before the way down" "" "$(git -C "$REMOTE" tag --list 'down/*')"
  local qa0 D Q
  qa0="$(remote_sha qa)"
  Q="$R/.work/clones/$W-to-qa/claude-cli-agents-workspace"
  D="$R/.work/clones/$W-to-developer/claude-cli-agents-workspace"
  run down "$W"
  rc_is 0
  has "version: qa takes vm0.2.0-rc.2 (vm0.2.0-rc.2: includes the fix vm0.1.1)"
  has "version: qa takes v0.2.0-rc.2 (v0.2.0-rc.2: includes the fix v0.1.1)"
  has "changelog: CHANGELOG.md of the way down written by flow-bugfix.py down-changelog --fix 0.1.1 --top 0.2.0-rc.2"
  eq "qa unchanged until the step is published" "$qa0" "$(remote_sha qa)"
  eq "no candidate before it" none "$(remote_sha tags/vm0.2.0-rc.2)"
  grep -q '^## \[0.2.0-rc.2\] - ' "$Q/CHANGELOG.md"; check "the cycle's candidate renamed to the new one" $?
  grep -q '^## \[0.1.1\] - ' "$Q/CHANGELOG.md"; check "the fix's own section kept" $?
  awk '/^## \[0.2.0-rc.2\]/ { s = 1; next } /^## / { s = 0 } s && /^- the total$/ { f = 1 } END { exit !f }' "$Q/workspace/CHANGELOG.md"
  check "the fix's entry in the new candidate" $?
  run down "$W"
  rc_is 0
  has "proof: a clean merge of qa and"
  hasnt "the adaptation touches"
  has "tagged v0.2.0-rc.2 vm0.2.0-rc.2"
  has "homologation: restarts on v0.2.0-rc.2 vm0.2.0-rc.2"
  eq "qa takes the candidate" "$(remote_sha qa)" "$(git -C "$REMOTE" rev-parse 'vm0.2.0-rc.2^{commit}')"
  eq "the product's candidate too" "$(remote_sha qa)" "$(git -C "$REMOTE" rev-parse 'v0.2.0-rc.2^{commit}')"
  tag_message_is vm0.2.0-rc.2 "vm0.2.0-rc.2: includes the fix vm0.1.1"
  has "way down: developer at"
  has "fix done"
  eq "the descent tag of the candidate on developer" "$(remote_sha developer)" "$(git -C "$REMOTE" rev-parse -q --verify 'down/vm0.2.0-rc.2^{commit}' || echo none)"
  eq "developer never gets a version tag" "" "$(git -C "$REMOTE" tag --points-at developer --list 'v*')"
  python3 -I "$R/workspace/scripts/git-flow.py" way-down --repo "$R" --remote origin qa developer >/dev/null
  check "the product's way-down check: done" $?
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# bugfix-flow BR-10: qa holds vm0.1.1-rc.1, a fix of main takes vm0.1.1 (a candidate never blocks a final), its way
# down gives qa vm0.1.2-rc.1; the production of that candidate names the candidate the fix replaced (flow-version.py
# replaced, to-final --replaces) in its final section.
test_promote_main_names_the_candidates_a_fix_replaced() {
  flow_fixture tests vm
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- a small fix\n\n## [0.1.0] - 2026-11-01\n\n### Product\n\n- the start\n' \
    >"$R/CHANGELOG.md"
  git -C "$R" commit -q -am "fix: a small fix"
  git -C "$R" push -q origin developer
  promote_to_qa
  eq "the candidate of qa" "$(remote_sha qa)" "$(git -C "$REMOTE" rev-parse -q --verify 'vm0.1.1-rc.1^{commit}' || echo none)"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open fix-main/login-null
  rc_is 0
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- the login\n\n## [0.1.0] - 2026-11-01\n\n### Product\n\n- the start\n' \
    >"$C/CHANGELOG.md"
  git -C "$C" add CHANGELOG.md
  commit_in tests/login.txt fixed "fix: the login"
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "version: vm0.1.1, the maintenance's (vm0.1.1: a patch of vm0.1.0)"
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" vm0.1.1
  rc_is 0
  run down "$W"
  rc_is 0
  has "version: qa takes vm0.1.2-rc.1 (vm0.1.2-rc.1: includes the fix vm0.1.1)"
  run down "$W"
  rc_is 0
  has "fix done"
  run promote main --open
  rc_is 0
  has "version: vm0.1.2, the production of vm0.1.2-rc.1"
  has "version: vm0.1.2 replaces the candidates never released: 0.1.1-rc.1"
  grep -q 'Released as vm0.1.2: the candidate 0.1.1-rc.1' "$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace/CHANGELOG.md"
  check "the final section names the candidate it replaces" $?
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# bugfix-flow BR-8, AC-8: regularize, on the owner's /caw-bugfix order only: a way down whose content the lower branch
# already holds (here a squash of qa into developer) gets its descent tag on the lower tip, down/<the vm tag of qa>,
# and the product's way-down check then holds it done, so down ends the fix with nothing to merge; refused, nothing
# moved, while merging qa into developer would change developer; usage errors exit 2.
test_regularize_a_way_down_taken_by_another_route() {
  flow_fixture workspace vm
  promote_to_qa
  B="fix-qa/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run regularize qa
  rc_is 2
  run regularize developer qa
  rc_is 2
  has "usage: regularize <upper> <lower>: a pair of the way down"
  run regularize qa developer
  rc_not 0
  has "/caw-bugfix"
  run open "$B"
  rc_is 0
  sed 's/^## \[Unreleased\]$/## [Unreleased]\n\n### Fixed\n\n- the login/' "$C/CHANGELOG.md" >"$C/c.tmp"
  mv "$C/c.tmp" "$C/CHANGELOG.md"
  git -C "$C" add CHANGELOG.md
  commit_in tests/fix.txt fixed "fix: the login"
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "version: no product version"
  has "version: vm0.2.1-rc.1, the maintenance's"
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" vm0.2.1-rc.1
  rc_is 0
  local dev
  dev="$(remote_sha developer)"
  run regularize qa developer
  rc_is 1
  has "changes"
  has "the way down is due"
  eq "refused: developer unchanged" "$dev" "$(remote_sha developer)"
  eq "refused: no descent tag" "" "$(git -C "$REMOTE" tag --list 'down/*')"
  # Another route: qa squashed into developer, outside the flow.
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --ff-only origin/developer
  git -C "$R" merge -q --squash origin/qa >/dev/null 2>&1
  git -C "$R" commit -q -m "fix: the login, squashed"
  git -C "$R" push -q origin developer
  dev="$(remote_sha developer)"
  # bugfix-flow: regularize takes any /caw-bugfix of the owner (qa, main or --merge); down only --merge.
  order bugfix qa
  run regularize qa developer
  rc_is 0
  has "regularized: down/vm0.2.1-rc.1 on developer at ${dev:0:12}"
  has "way down: qa -> developer done: down/vm0.2.1-rc.1 exists"
  eq "the descent tag on the lower tip" "$dev" "$(git -C "$REMOTE" rev-parse -q --verify 'down/vm0.2.1-rc.1^{commit}' || echo none)"
  eq "developer unchanged" "$dev" "$(remote_sha developer)"
  tag_message_is down/vm0.2.1-rc.1 "down/vm0.2.1-rc.1: developer ${dev:0:12} holds the content of qa $(git -C "$REMOTE" rev-parse --short=12 qa) (vm0.2.1-rc.1), regularized"
  run regularize qa developer
  rc_is 0
  has "regularize: down/vm0.2.1-rc.1 is on the remote already"
  run down "$W"
  rc_is 1
  has "/caw-bugfix --merge $W"
  order bugfix merge
  run down "$W"
  rc_is 0
  has "fix done"
  eq "the way down merged nothing" "$dev" "$(remote_sha developer)"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# ----- The migration records of a fix (bugfix-migration, BR-12): the product's, in migration/ of this repository -----

KEY=claude-cli-agents-workspace
# A field of the migration index of a fix at a checkout (a folder) or at a ref of the remote: status, or the outcome
# of a correction on a step ("-" for none).
mig_of() { # folder | ref:, work, status | <id> <step>
  local at="$1" text
  shift
  case "$at" in
    *:) text="$(git -C "$REMOTE" show "${at}migration/index.json" 2>/dev/null)" ;;
    *) text="$(cat "$at/migration/index.json" 2>/dev/null)" ;;
  esac
  printf '%s' "$text" | python3 -I -c '
import json, sys
work, *what = sys.argv[1:]
fix = json.load(sys.stdin)["fixes"][work]
if what == ["status"]:
    print(fix["status"])
else:
    item = next(c for c in fix["corrections"] if c["id"] == what[0])
    print(item["outcomes"].get(what[1], {}).get("outcome", "-"))
' "$@"
}
# The changelog entries of a fix (### Fixed under Unreleased of both changelogs), staged in the clone.
fix_entries() { # clone
  local f
  for f in workspace/CHANGELOG.md CHANGELOG.md; do
    sed 's/^## \[Unreleased\]$/## [Unreleased]\n\n### Fixed\n\n- the total/' "$1/$f" >"$1/c.tmp"
    mv "$1/c.tmp" "$1/$f"
    git -C "$1" add "$f"
  done
}
# A commit on developer at the root, pushed (later work of developer).
dev_commit() { # file, content
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --ff-only origin/developer
  printf '%s\n' "$2" >"$R/$1"
  git -C "$R" add "$1"
  git -C "$R" commit -q -m "feat: $1 on developer"
  git -C "$R" push -q origin developer
}
# A section of the guide of the fix, as the session writes it, in a clone.
guide_add() { # clone, text
  printf '%s\n' "$2" >>"$1/migration/$W.md"
}

# AC-1, BR-12: open of a fix writes the entry and the guide skeleton in migration/ of its clone, one commit of those
# files alone, pushed by its hooks; an ordinary branch writes none. The migration command runs the product's writer
# there: suggest, record (its own commit), check and show; its usage errors.
test_migration_open_and_command() {
  flow_fixture
  run open feat/other-change
  rc_is 0
  [ ! -e "$R/.work/clones/$TODAY-other-change/claude-cli-agents-workspace/migration" ]; check "an ordinary branch: no record" $?
  B="fix-main/total-cents"
  W="$TODAY-total-cents"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  has "committed: "
  has "chore(migration): create $W"
  eq "one commit of the records alone" "migration/$W.md migration/index.json" \
    "$(git -C "$C" show --name-only --format= HEAD | LC_ALL=C sort | tr '\n' ' ' | sed 's/ $//')"
  eq "pushed by the hooks" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  python3 -I - "$C/migration/index.json" "$W" "$(git -C "$C" rev-parse HEAD^)" <<'CHECK'
import json, sys
path, work, base = sys.argv[1:]
fix = json.load(open(path, encoding="utf-8"))["fixes"][work]
assert (fix["target"], fix["lower"], fix["status"], fix["branch"]) == ("main", "qa", "open", "fix-main/total-cents"), fix
repo = fix["repos"]["claude-cli-agents-workspace"]
assert repo == {"folder": "claude-cli-agents-workspace", "base": base, "guide": work + ".md"}, repo
CHECK
  check "the entry: target main, lower qa, status open, the fix base, flat" $?
  grep -q "^- Lower: qa$" "$C/migration/$W.md"; check "the guide skeleton" $?
  fix_entries "$C"
  commit_in workspace/total.txt cents "fix: the total"
  run migration "$W" suggest --key "$KEY" --commit HEAD
  rc_is 0
  has "suggested: merge"
  run migration "$W" record --id C-1 --key "$KEY" --summary "The total keeps its cents" --commit HEAD --situation merge
  rc_is 0
  has "recorded: C-1 $KEY merge"
  has "chore(migration): record C-1 $W"
  eq "the record committed alone" "migration/index.json" "$(git -C "$C" show --name-only --format= HEAD)"
  eq "and pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  run migration "$W" check
  rc_is 0
  has "ok: $W: 1 corrections recorded, no gap"
  run migration "$W" show
  rc_is 0
  has "C-1 $KEY: merge: The total keeps its cents"
  run migration "$W"
  rc_is 2
  run migration "$W" nope
  rc_is 2
  run migration "$TODAY-no-such-fix" show
  rc_is 1
  has "no clone of the fix of $TODAY-no-such-fix"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# AC-5, AC-7, AC-8 (mixed), BR-12: a fix of qa with a correction developer fixed its own way (already-fixed), one that
# merges and a commit in no correction: --version and the publication name that commit and go on, the version commit
# holds the status published; the way down keeps developer's version of the files already fixed, records synchronized
# and merged in the way-down clone, is published with no proof (the kept file is as developer has it), and its last
# step writes the status done there.
test_migration_fix_of_qa_mixed_way_down() {
  flow_fixture
  promote_to_qa
  dev_commit workspace/nulls.txt "skipped on developer"
  B="fix-qa/total-nulls"
  W="$TODAY-total-nulls"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  fix_entries "$C"
  local nulls extra
  commit_in workspace/nulls.txt "the total accepts no null line" "fix: nulls"
  nulls="$(git -C "$C" rev-parse HEAD)"
  commit_in workspace/round.txt rounded "fix: round"
  commit_in workspace/extra.txt extra "fix: extra"
  extra="$(git -C "$C" rev-parse HEAD)"
  run migration "$W" suggest --key "$KEY" --commit "$nulls"
  has "suggested: adapt"
  guide_add "$C" $'\n## C-1: Null lines\n\n- developer skips null lines its own way: keep it.'
  run migration "$W" record --id C-1 --key "$KEY" --summary "Null lines" --commit "$nulls" --situation already-fixed --reason "developer fixed it another way"
  rc_is 0
  run migration "$W" record --id C-2 --key "$KEY" --summary "Rounding" --commit "$extra^" --situation merge
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "migration: $KEY: ${extra:0:12} fix: extra: in no correction"
  has "recorded: $W published"
  has "version: vm0.2.1-rc.1, the maintenance's"
  version_commit "$C"
  eq "the version commit holds the status published" published "$(mig_of "$C" "$W" status)"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  has "migration: $KEY: ${extra:0:12} fix: extra: in no correction"
  has "published: qa at"
  local D="$R/.work/clones/$W-to-developer/claude-cli-agents-workspace"
  run down "$W"
  rc_is 0
  has "migration guide of the step into developer (bash tests/caw-work.sh migration $W show):"
  has " origin/developer names, each run by name through bash tests/caw-work.sh run $W-to-developer --level 1 -- <test>: a partial run is the proof"
  has "next: those tests, then bash tests/caw-work.sh down $W publishes it: a clean merge records no plan"
  has "C-1 $KEY: already-fixed (suggested adapt; reason: developer fixed it another way): Null lines"
  has "migration: the way down into developer, the files of the corrections already on developer kept as developer has them (1 file(s))"
  has "merged: qa "
  # bugfix-flow BR-9, AC-7: the changelogs of the step by the product's down-changelog, the fix's entry in Fixed of
  # developer's top version (Unreleased), never git's text merge; no proof due for that text.
  has "changelog: CHANGELOG.md of the way down written by flow-bugfix.py down-changelog --fix 0.2.1-rc.1"
  has "version: developer unchanged"
  awk '/^## \[Unreleased\]/ { s = 1; next } /^## / { s = 0 } s && /^- the total$/ { f = 1 } END { exit !f }' "$D/CHANGELOG.md"
  check "the fix's entry in developer's Unreleased" $?
  eq "developer's own fix kept" "skipped on developer" "$(cat "$D/workspace/nulls.txt")"
  eq "the other correction merged" rounded "$(cat "$D/workspace/round.txt")"
  eq "the outcomes in the way-down clone" "synchronized merged" "$(mig_of "$D" "$W" C-1 developer) $(mig_of "$D" "$W" C-2 developer)"
  eq "committed there and pushed" "$(git -C "$D" rev-parse HEAD)" "$(remote_sha "heads/$(git -C "$D" config caw.branch)")"
  run down "$W"
  rc_is 0
  hasnt "has no outcome"
  has "proof: kept as developer has them, by the corrections synchronized on the step: workspace/nulls.txt"
  has "proof: a clean merge of developer and"
  has "fix done"
  eq "developer: the record done" "done" "$(mig_of developer: "$W" status)"
  eq "developer: the outcomes" "synchronized merged" "$(mig_of developer: "$W" C-1 developer) $(mig_of developer: "$W" C-2 developer)"
  eq "qa: the record published" published "$(mig_of qa: "$W" status)"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# AC-9, AC-11, BR-12: a correction to adapt that git merges cleanly: the merge is left uncommitted with the guide; the
# session commits it, writes its notes and records adapted (outcome --step developer lands in the way-down clone); the
# publication then names no missing outcome, writes the status done, and the fix ends.
test_migration_adapt_is_left_to_the_session() {
  flow_fixture
  dev_commit workspace/total.txt "$(printf 'one\ntwo\nthree')"
  promote_to_qa
  dev_commit workspace/total.txt "$(printf 'one\ntwo\nthree on developer')"
  B="fix-qa/total-one"
  W="$TODAY-total-one"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  fix_entries "$C"
  printf 'one fixed\ntwo\nthree\n' >"$C/workspace/total.txt"
  git -C "$C" add workspace/total.txt
  commit_in workspace/round.txt rounded "fix: the total"
  run migration "$W" suggest --key "$KEY" --commit HEAD
  has "suggested: adapt"
  guide_add "$C" $'\n## C-1: The first line\n\n- workspace/total.txt: keep the third line of developer.'
  run migration "$W" record --id C-1 --key "$KEY" --summary "The first line" --commit HEAD --situation adapt
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  hasnt "in no correction"
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  local D="$R/.work/clones/$W-to-developer/claude-cli-agents-workspace"
  run down "$W"
  rc_is 1
  has "is left uncommitted in .work/clones/$W-to-developer/claude-cli-agents-workspace: C-1 to adapt by the guide above"
  has "record each outcome (bash tests/caw-work.sh migration $W outcome --id <C-n> --step developer"
  git -C "$D" rev-parse -q --verify MERGE_HEAD >/dev/null; check "the merge is left uncommitted" $?
  eq "with no conflict" "" "$(git -C "$D" diff --name-only --diff-filter=U)"
  OUT="$(git -C "$D" commit -q --no-edit 2>&1)"
  RC=$?
  rc_is 0
  guide_add "$D" $'\n### Step developer\n\nThe third line of developer kept.'
  run migration "$W" outcome --id C-1 --step developer adapted
  rc_is 0
  has "recorded: C-1 adapted on developer"
  eq "written in the way-down clone" adapted "$(mig_of "$D" "$W" C-1 developer)"
  eq "and not in the fix clone" - "$(mig_of "$C" "$W" C-1 developer)"
  run down "$W"
  rc_is 0
  hasnt "has no outcome"
  has "fix done"
  eq "the record done" "done" "$(mig_of developer: "$W" status)"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# AC-11, BR-8, BR-12 (the product's test_bugfix_migration_fix_done_names_a_missing_outcome): a correction to adapt
# whose step conflicts; the session adapts and commits it but records no outcome: the publication of the step names it
# on the step's line and on the closing check's, with the product's lines but the command, and the fix ends done.
test_migration_a_missing_outcome_is_named_at_the_step_and_fix_done() {
  flow_fixture
  promote_to_qa
  dev_commit workspace/login.txt passkey
  B="fix-qa/login-code"
  W="$TODAY-login-code"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  fix_entries "$C"
  commit_in workspace/login.txt "the code expires" "fix: the code expires"
  guide_add "$C" $'\n## C-1: The one-time code expires\n\n- workspace/login.txt: keep the passkey line of developer.'
  run migration "$W" record --id C-1 --key "$KEY" --summary "The one-time code expires" --commit HEAD --situation adapt
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  local D="$R/.work/clones/$W-to-developer/claude-cli-agents-workspace"
  run down "$W"
  rc_is 1
  has "conflict: workspace/login.txt"
  printf 'passkey\nthe code expires\n' >"$D/workspace/login.txt"
  git -C "$D" add workspace/login.txt
  OUT="$(git -C "$D" commit -q --no-edit 2>&1)"
  RC=$?
  rc_is 0
  run down "$W"
  rc_is 1
  has "proof: run in the clone: "
  prove_work "$W-to-developer"
  run down "$W"
  rc_is 0
  has "migration: C-1 (adapt) has no outcome on developer: bash tests/caw-work.sh migration $W outcome --id C-1 --step developer merged|synchronized|adapted"
  has "migration: C-1 has no outcome on developer (bash tests/caw-work.sh migration $W outcome --id C-1 --step developer ...)"
  has "fix done"
  eq "the record done, the outcome still missing" "done -" "$(mig_of developer: "$W" status) $(mig_of developer: "$W" C-1 developer)"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# AC-8, BR-8, BR-12 (the product's test_bugfix_migration_already_fixed_synchronizes): every correction already-fixed:
# the flow makes the step itself with developer's tree but the changelogs, synchronized recorded; a later commit of the
# step in another file is named on a migration: line, with the product's line, and the step is published all the same.
test_migration_a_synchronized_step_names_a_file_it_changes() {
  flow_fixture
  promote_to_qa
  dev_commit workspace/nulls.txt "skipped on developer"
  B="fix-qa/total-nulls"
  W="$TODAY-total-nulls"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  fix_entries "$C"
  commit_in workspace/nulls.txt "the total accepts no null line" "fix: nulls"
  guide_add "$C" $'\n## C-1: The total accepts no null line\n\n- developer skips null lines since its own commit.'
  run migration "$W" record --id C-1 --key "$KEY" --summary "Null lines" --commit HEAD --situation already-fixed --reason "developer fixed it another way"
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  local D="$R/.work/clones/$W-to-developer/claude-cli-agents-workspace"
  run down "$W"
  rc_is 0
  hasnt "conflict:"
  has "migration: the way down into developer, every correction is already on developer"
  eq "developer's own fix kept" "skipped on developer" "$(cat "$D/workspace/nulls.txt")"
  eq "synchronized recorded by the script" synchronized "$(mig_of "$D" "$W" C-1 developer)"
  local C_FIX="$C"
  C="$D"
  commit_in workspace/extra.txt extra "fix: extra"
  rc_is 0
  C="$C_FIX"
  run down "$W"
  rc_is 1
  has "migration: C-1 synchronized on developer, but workspace/extra.txt differs from developer at "
  hasnt "nulls.txt differs"
  prove_work "$W-to-developer"
  run down "$W"
  rc_is 0
  has "migration: C-1 synchronized on developer, but workspace/extra.txt differs from developer at "
  has "fix done"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# AC-10, AC-11, BR-12: a fix of main: its step into qa could fast-forward, and goes through its way-down clone all the
# same (the record of the fix is published on main): the clean merge, C-1 merged on qa committed there, published in
# the same run; the step qa -> developer is the code's, a clean merge recording merged; the fix ends done.
test_migration_fix_of_main_fast_forward() {
  flow_fixture
  B="fix-main/total-cents"
  W="$TODAY-total-cents"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- the total\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$C/workspace/CHANGELOG.md"
  cp "$C/workspace/CHANGELOG.md" "$C/CHANGELOG.md"
  git -C "$C" add workspace/CHANGELOG.md CHANGELOG.md
  commit_in workspace/total.txt cents "fix: the total"
  run migration "$W" record --id C-1 --key "$KEY" --summary "The total keeps its cents" --commit HEAD --situation merge
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 0
  run down "$W"
  rc_is 0
  hasnt "fast-forwarded"
  has "recorded: C-1 merged on qa"
  has "way down: qa at "
  eq "qa's copy holds its own step" "published merged" "$(mig_of qa: "$W" status) $(mig_of qa: "$W" C-1 qa)"
  eq "qa holds main" 0 "$(git -C "$REMOTE" merge-base --is-ancestor main qa; echo $?)"
  run down "$W"
  rc_is 0
  hasnt "has no outcome"
  hasnt "attention: migration"
  has "fix done"
  eq "the record done on developer" "done merged merged" \
    "$(mig_of developer: "$W" status) $(mig_of developer: "$W" C-1 qa) $(mig_of developer: "$W" C-1 developer)"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# B-2 (BR-2, BR-10): each branch's copy of the records holds only what was recorded on it, so no outcome is ever
# guessed from one. A fix of main F1: its step into qa could fast-forward (its clone records merged on qa); its step
# into developer conflicts and the session records adapted there. The next fix of main F2 opens from main, whose copy
# of F1 holds no outcome, and writes nothing of F1; its way down merges qa into developer with no conflict of the
# records, and F1's record on developer stays qa merged, developer adapted, done. bugfix-flow BR-15, AC-13: the adapted
# step asks no review, from its conflict to its publication: only the plan of its proof and its tests.
test_migration_an_adapted_step_merges_with_the_next_fix() {
  flow_fixture
  cp "$HERE/../.gitattributes" "$R/.gitattributes"
  git -C "$R" add .gitattributes
  git -C "$R" commit -q -m "chore: the merge drivers declared"
  git -C "$R" push -q origin developer
  dev_commit workspace/total.txt dollars
  B="fix-main/total-cents"
  W="$TODAY-total-cents"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- the total\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$C/workspace/CHANGELOG.md"
  cp "$C/workspace/CHANGELOG.md" "$C/CHANGELOG.md"
  git -C "$C" add workspace/CHANGELOG.md CHANGELOG.md
  commit_in workspace/total.txt cents "fix: the total"
  run migration "$W" record --id C-1 --key "$KEY" --summary "The total keeps its cents" --commit HEAD --situation merge
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 0
  run down "$W"
  rc_is 1
  has "recorded: C-1 merged on qa"
  has "conflict: workspace/total.txt"
  hasnt "review"
  local W1="$W" D="$R/.work/clones/$W-to-developer/claude-cli-agents-workspace"
  printf 'cents\n' >"$D/workspace/total.txt"
  git -C "$D" add workspace/total.txt
  OUT="$(git -C "$D" commit -q --no-edit 2>&1)"
  RC=$?
  rc_is 0
  guide_add "$D" $'\n## C-1: The total keeps its cents\n\nMerged.\n\n### Step developer\n\nThe cents of the fix kept over the dollars of developer.'
  run migration "$W" outcome --id C-1 --step developer adapted
  rc_is 0
  run down "$W"
  rc_is 1
  has "proof: run in the clone: "
  hasnt "review"
  prove_work "$W-to-developer"
  run down "$W"
  rc_is 0
  hasnt "review"
  has "close: $W-to-developer"
  has "fix done"
  eq "F1 on developer" "done merged adapted" \
    "$(mig_of developer: "$W" status) $(mig_of developer: "$W" C-1 qa) $(mig_of developer: "$W" C-1 developer)"
  eq "F1 on qa: its own step only" "published merged -" \
    "$(mig_of qa: "$W" status) $(mig_of qa: "$W" C-1 qa) $(mig_of qa: "$W" C-1 developer)"
  eq "F1 on main: no step" "published - -" \
    "$(mig_of main: "$W" status) $(mig_of main: "$W" C-1 qa) $(mig_of main: "$W" C-1 developer)"
  local C2
  B="fix-main/login-code"
  W="$TODAY-login-code"
  C2="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  hasnt "$W1"
  eq "F2's clone: F1 as main has it" "published - -" \
    "$(mig_of "$C2" "$W1" status) $(mig_of "$C2" "$W1" C-1 qa) $(mig_of "$C2" "$W1" C-1 developer)"
  C="$C2"
  fix_entries "$C"
  commit_in workspace/login.txt "the code expires" "fix: the login"
  run migration "$W" record --id C-1 --key "$KEY" --summary "The code expires" --commit HEAD --situation merge
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.1.2 vm0.1.2
  rc_is 0
  run down "$W"
  rc_is 0
  hasnt "conflict"
  run down "$W"
  rc_is 0
  hasnt "conflict"
  run down "$W"
  rc_is 0
  hasnt "conflict"
  has "fix done"
  eq "F1 on developer, after F2" "done merged adapted" \
    "$(mig_of developer: "$W1" status) $(mig_of developer: "$W1" C-1 qa) $(mig_of developer: "$W1" C-1 developer)"
  eq "F2 on developer" "done merged merged" \
    "$(mig_of developer: "$W" status) $(mig_of developer: "$W" C-1 qa) $(mig_of developer: "$W" C-1 developer)"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# BR-10, BR-3: a fix of qa whose way down could be one fast-forward (developer had nothing new): the step goes through
# its way-down clone, its outcomes merged committed there, published in the same run, and the fix ends done on
# developer. A correction committed after --version is recorded all the same, its commit in one correction only.
test_migration_a_way_down_of_fast_forwards_ends_done() {
  flow_fixture
  promote_to_qa
  B="fix-qa/total-nulls"
  W="$TODAY-total-nulls"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  fix_entries "$C"
  commit_in workspace/nulls.txt "no null line" "fix: nulls"
  run migration "$W" record --id C-1 --key "$KEY" --summary "Null lines" --commit HEAD --situation merge
  rc_is 0
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "recorded: $W published"
  # A correction committed after --version: recorded all the same (no outcome yet), its commit in one correction only.
  commit_in workspace/round.txt rounded "fix: round"
  local round
  round="$(git -C "$C" rev-parse HEAD)"
  run migration "$W" record --id C-2 --key "$KEY" --summary "Rounding" --commit "$round" --situation merge
  rc_is 0
  has "recorded: C-2 $KEY merge"
  run migration "$W" record --id C-3 --key "$KEY" --summary "Rounding again" --commit "$round" --situation merge
  rc_is 1
  has "is already in C-2: a commit belongs to exactly one correction"
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  run down "$W"
  rc_is 0
  hasnt "fast-forwarded"
  has "recorded: C-1 merged on developer"
  has "way down: developer at "
  has "fix done"
  hasnt "attention: migration"
  eq "the record done on developer, every outcome merged" "done merged merged" \
    "$(mig_of developer: "$W" status) $(mig_of developer: "$W" C-1 developer) $(mig_of developer: "$W" C-2 developer)"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# BR-6, BR-10: a write of the records that fails (the status published, the migration folder read only at --version)
# never stops the fix: the version commit carries the record open, its way down fast-forwards by the code, and fix done
# names the record left open on developer on its "ends open on developer" line.
test_migration_a_record_left_open_is_named_at_fix_done() {
  flow_fixture
  promote_to_qa
  B="fix-qa/total-zero"
  W="$TODAY-total-zero"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  fix_entries "$C"
  commit_in workspace/zero.txt "no zero total" "fix: zero totals"
  run migration "$W" record --id C-1 --key "$KEY" --summary "Zero totals" --commit HEAD --situation merge
  rc_is 0
  # The write of published fails (a facilitator write): the version commit carries the record open.
  chmod 444 "$C/migration/index.json"
  chmod 555 "$C/migration"
  order bugfix merge
  run bugfix "$W" --version
  chmod 755 "$C/migration"
  chmod 644 "$C/migration/index.json"
  rc_is 0
  hasnt "recorded: $W published"
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  run down "$W"
  rc_is 0
  has "fast-forwarded"
  has "migration: the record of $W ends open on developer"
  has "fix done"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# AC-5, AC-12: a fix whose records were deleted: --version says it has none, the way down says it goes on by the code,
# and the fix ends as before.
test_migration_no_record_goes_down_by_the_code() {
  flow_fixture
  promote_to_qa
  B="fix-qa/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  git -C "$C" rm -q -r migration
  fix_entries "$C"
  commit_in workspace/fix.txt fixed "fix: the login"
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "migration: no record of $W in .work/clones/$W/claude-cli-agents-workspace/migration/index.json"
  hasnt "recorded: $W published"
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  dev_commit workspace/later.txt later
  run down "$W"
  rc_is 0
  has "migration: no record of $W: the way down goes on by the code"
  hasnt "attention: migration"
  run down "$W"
  rc_is 0
  hasnt "migration:"
  has "fix done"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# AC-12 on a step that fast-forwards (developer with nothing of its own): the fix with no record says so all the same,
# as the product does at every step.
test_migration_no_record_fast_forward_says_so() {
  flow_fixture
  promote_to_qa
  B="fix-qa/login-blank"
  W="$TODAY-login-blank"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  rc_is 0
  git -C "$C" rm -q -r migration
  fix_entries "$C"
  commit_in workspace/fix.txt fixed "fix: the login"
  order bugfix merge
  run bugfix "$W" --version
  rc_is 0
  has "migration: no record of $W in .work/clones/$W/claude-cli-agents-workspace/migration/index.json"
  hasnt "recorded: $W published"
  version_commit "$C"
  prove_work "$W"
  run bugfix "$W" v0.2.1-rc.1 vm0.2.1-rc.1
  rc_is 0
  run down "$W"
  rc_is 0
  has "migration: no record of $W: the way down goes on by the code"
  has "way down: developer fast-forwarded to qa"
  hasnt "attention: migration"
  has "fix done"
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# A pre-receive hook of the remote that refuses the refs matching a case pattern (a protected branch), and a stub of gh
# (AIWP_GH) that records its call and prints the URL of a pull request; nothing is published.
protect() { # pattern
  # shellcheck disable=SC2016  # the hook's own variables, expanded when it runs
  printf '#!/usr/bin/env bash\nwhile read -r old new ref; do case "$ref" in %s) echo "protected: $ref" >&2; exit 1 ;; esac; done\nexit 0\n' "$1" \
    >"$REMOTE/hooks/pre-receive"
  chmod +x "$REMOTE/hooks/pre-receive"
  printf '#!/usr/bin/env bash\necho "gh $*" >>"%s/gh.log"\necho https://example.com/acme/sample/pull/1\n' "$BASE" >"$BASE/gh.sh"
  chmod +x "$BASE/gh.sh"
  : >"$BASE/gh.log"
  export AIWP_GH="$BASE/gh.sh"
}
# The owner merges the branch of a pull request into <dest> on the server: a merge commit of its tree.
merge_on_server() { # branch, dest
  local head merged
  head="$(git -C "$REMOTE" rev-parse "refs/heads/$1")"
  merged="$(git -C "$REMOTE" commit-tree "$head^{tree}" -p "$2" -p "$head" -m "Merge pull request")"
  git -C "$REMOTE" update-ref "refs/heads/$2" "$merged"
  echo "$merged"
}

# W-4, W-2 of git-flow: /caw-promote main with a protected main: the pull request of the version commit from
# promote-main/<tag> through the product's route, nothing tagged until its merge; then main tagged on the merge and the
# branch off the remote.
test_promote_main_protected_goes_through_a_pull_request() {
  flow_fixture
  promote_to_qa
  run promote main --open
  local P="$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace" main0 merged
  version_commit "$P"
  protect "refs/heads/main"
  main0="$(remote_sha main)"
  order promote main
  publish main
  rc_is 1
  has "pull request https://example.com/acme/sample/pull/1 opened from promote-main/v0.2.0"
  grep -q "pr create --base main --head promote-main/v0.2.0" "$BASE/gh.log"; check "gh opened it" $?
  eq "main unchanged" "$main0" "$(remote_sha main)"
  eq "nothing tagged" none "$(remote_sha tags/v0.2.0)"
  publish main
  rc_is 1
  has "waits for its merge"
  merged="$(merge_on_server promote-main/v0.2.0 main)"
  publish main
  rc_is 0
  has "promotion done: v0.2.0 vm0.2.0 at ${merged:0:12}"
  eq "the tag on the merge" "$merged" "$(git -C "$REMOTE" rev-parse 'v0.2.0^{commit}')"
  has "deleted from the remote: promote-main/v0.2.0"
  eq "the branch of the pull request left" none "$(remote_sha heads/promote-main/v0.2.0)"
  export AIWP_GH=false
}

# W-4, W-2 of git-flow: /caw-bugfix main with main and qa protected: the publication and the way down into qa go
# through pull requests (bugfix-main/<tag>, bugfix-qa/<step>); after each merge the same command goes on, and the fix
# ends with no branch of a pull request left.
test_bugfix_main_protected_goes_through_pull_requests() {
  flow_fixture
  B="fix-main/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- the login\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$C/workspace/CHANGELOG.md"
  cp "$C/workspace/CHANGELOG.md" "$C/CHANGELOG.md"
  git -C "$C" add workspace/CHANGELOG.md CHANGELOG.md
  commit_in workspace/fix.txt fixed "fix: the login"
  order bugfix merge
  run bugfix "$W" --version
  version_commit "$C"
  prove_work "$W"
  local merged step
  protect "refs/heads/main|refs/heads/qa"
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 1
  has "opened from bugfix-main/v0.1.1"
  eq "nothing tagged" none "$(remote_sha tags/v0.1.1)"
  eq "the maintenance's tag neither" none "$(remote_sha tags/vm0.1.1)"
  merged="$(merge_on_server bugfix-main/v0.1.1 main)"
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 0
  eq "both tags on the merge" "$merged $merged" "$(git -C "$REMOTE" rev-parse 'v0.1.1^{commit}') $(git -C "$REMOTE" rev-parse 'vm0.1.1^{commit}')"
  has "published: main at ${merged:0:12}"
  eq "the tag on the merge" "$merged" "$(git -C "$REMOTE" rev-parse 'v0.1.1^{commit}')"
  eq "the branch of the pull request left" none "$(remote_sha heads/bugfix-main/v0.1.1)"
  eq "the fix branch left" none "$(remote_sha "heads/$B")"
  run down "$W"
  rc_is 1
  step="bugfix-qa/fix-main-${merged:0:12}-login-null"
  has "opened from $step"
  run down "$W"
  rc_is 1
  has "waits for its merge"
  merge_on_server "$step" qa >/dev/null
  run down "$W"
  has "deleted from the remote: $step"
  run down "$W"
  has "close: $W-to-qa"
  has "fix done"
  git -C "$REMOTE" merge-base --is-ancestor main qa && git -C "$REMOTE" merge-base --is-ancestor qa developer
  check "main in qa in developer" $?
  eq "no work branch left" "developer main qa" "$(git -C "$REMOTE" for-each-ref --format='%(refname:lstrip=2)' refs/heads | sort | tr '\n' ' ' | sed 's/ $//')"
  export AIWP_GH=false
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# BR-7, BR-8 of bugfix-flow: /caw-bugfix main with a closed cycle (qa at v0.1.0, main's version) and qa protected,
# the pull request of the way down into qa merged by a squash (qa holds its tree, not its commit): down leaves on the
# commit qa took the descent tag of the maintenance's version the step carries, reads the way down from it from then
# on (never the content); the step into developer carries that version (read from the squash's descent tag, never
# git describe through it), keeps that tag as its own, and the fix ends with none pending.
test_bugfix_main_protected_qa_squash_leaves_the_descent_tag() {
  flow_fixture
  B="fix-main/login-null"
  W="$TODAY-login-null"
  C="$R/.work/clones/$W/claude-cli-agents-workspace"
  run open "$B"
  printf '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- the login\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$C/workspace/CHANGELOG.md"
  cp "$C/workspace/CHANGELOG.md" "$C/CHANGELOG.md"
  git -C "$C" add workspace/CHANGELOG.md CHANGELOG.md
  commit_in workspace/fix.txt fixed "fix: the login"
  order bugfix merge
  run bugfix "$W" --version
  version_commit "$C"
  prove_work "$W"
  local head squash step
  # developer with work of its own, so its step is a merge in a way-down clone (down_versions reads the versions the
  # squash carries).
  printf 'work\n' >"$R/next.txt"
  git -C "$R" add next.txt
  git -C "$R" commit -q -m "work of developer"
  git -C "$R" push -q origin developer
  protect "refs/heads/qa"
  run bugfix "$W" v0.1.1 vm0.1.1
  rc_is 0
  run down "$W"
  rc_is 1
  step="bugfix-qa/fix-main-$(git -C "$REMOTE" rev-parse --short=12 main)-login-null"
  has "opened from $step"
  head="$(git -C "$REMOTE" rev-parse "refs/heads/$step")"
  squash="$(git -C "$REMOTE" commit-tree "$head^{tree}" -p qa -m "Way down (#2)")"
  git -C "$REMOTE" update-ref refs/heads/qa "$squash"
  run down "$W"
  has "way down: qa took ${head:0:12} by a squash at ${squash:0:12}"
  eq "the descent tag on the squash" "$squash" "$(git -C "$REMOTE" rev-parse -q --verify 'down/vm0.1.1^{commit}' || echo none)"
  eq "its message" "down/vm0.1.1: the way down of vm0.1.1 into qa, its pull request merged by a squash" \
    "$(git -C "$REMOTE" tag -l --format='%(contents:subject)' down/vm0.1.1)"
  hasnt "homologation: restarts"
  eq "the product's descent tag on the squash too" "$squash" "$(git -C "$REMOTE" rev-parse 'down/v0.1.1^{commit}')"
  # The same run opens the step into developer: its versions read from the squash's descent tags.
  has "version: developer"
  hasnt "v0.1.0 took"
  hasnt "vm0.1.0 took"
  run down "$W"
  has "kept: down/vm0.1.1 on ${squash:0:12}"
  # The clone of the squashed step holds its step by the commit qa took (caw.held): close's check passes on it.
  has "close: $W-to-qa"
  has "fix done"
  eq "no descent tag of the older version" "" "$(git -C "$REMOTE" tag -l 'down/vm0.1.0' 'down/v0.1.0')"
  eq "down/vm0.1.1 stays on the squash" "$squash" "$(git -C "$REMOTE" rev-parse 'down/vm0.1.1^{commit}')"
  git -C "$REMOTE" merge-base --is-ancestor qa developer
  check "qa in developer" $?
  git -C "$R" fetch -q --tags origin
  eq "no way down pending" "done done" "$(for pair in 'main qa' 'qa developer'; do
    # shellcheck disable=SC2086  # the pair splits into its two branches
    python3 -I "$R/workspace/scripts/git-flow.py" way-down --repo "$R" --remote origin $pair | cut -d: -f1
  done | tr '\n' ' ' | sed 's/ $//')"
  ! git -C "$REMOTE" merge-base --is-ancestor main qa
  check "main is not in qa: only its descent tag ends that way down" $?
  eq "no work branch left" "developer main qa" "$(git -C "$REMOTE" for-each-ref --format='%(refname:lstrip=2)' refs/heads | sort | tr '\n' ' ' | sed 's/ $//')"
  export AIWP_GH=false
  B="feat/sample-change"
  W="$TODAY-sample-change"
}

# index passes maintainers/ and the group alias all=prod to the product's script of the same checkout and adds
# nothing: the same output and exit code as the script (AC-7).
test_index_is_the_product_script_on_maintainers() {
  fixture
  cp "$HERE/../workspace/scripts/index.py" "$HERE/../workspace/scripts/index.schema.json" "$R/workspace/scripts/"
  mkdir -p "$R/maintainers/requests/to-do"
  printf '# sample\n' >"$R/maintainers/requests/to-do/sample-change.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index add request sample-change summary="A sample" ready=true focus=all
  rc_is 0
  has "added: request:sample-change to-do maintainers/requests/to-do/sample-change.md"
  local direct args
  for args in "list" "next" "next all" "check" "show sample-change"; do
    # shellcheck disable=SC2086  # the words of args are the arguments
    direct="$(cd "$R" && python3 -I -B workspace/scripts/index.py --root maintainers --group-alias all=prod $args 2>&1)"
    # shellcheck disable=SC2086
    run index $args
    rc_is 0
    eq "index $args" "$direct" "$OUT"
  done
  has "focus: all"
  run index next
  has "prod  request:sample-change  to-do"
  run index show nope
  rc_is 2
}

# new-request-status-script BR-5, BR-7, AC-3, AC-4, status-panel-layout BR-4, BR-5, status-panel BR-18, BR-20, AC-23:
# index status gets the maintenance's run, plan and close commands, the groups of maintainers/groups.json, the works
# of .work/clones/ that record a request, with their clones and the session of their request from the store of session
# names, and the language of the root's .claude/settings.local.json (none: English); a request in doing is never
# offered to run.
test_index_status_passes_the_names_and_the_works() {
  fixture
  cp "$HERE/../workspace/scripts/index.py" "$HERE/../workspace/scripts/index.schema.json" \
    "$HERE/../workspace/scripts/session-title.py" "$HERE/../workspace/scripts/session-rename.py" "$R/workspace/scripts/"
  cp "$HERE/caw-session-name.py" "$HERE/caw-session-index.py" "$R/tests/"
  mkdir -p "$R/maintainers/requests/to-do" "$R/maintainers/plans/planning" "$R/.history/session-names" "$BASE/config.$CURRENT/sessions"
  printf '[{"id": "flow", "title": {"en": "Flow", "pt": "Fluxo", "es": "Flujo"}}]\n' >"$R/maintainers/groups.json"
  printf '{"applied": "rq-busy", "kind": "rq", "words": "busy", "request": "busy.md", "time": 1}\n' \
    >"$R/.history/session-names/s1.json"
  printf '# sample\n' >"$R/maintainers/requests/to-do/sample-change.md"
  printf '# busy\n' >"$R/maintainers/requests/to-do/busy.md"
  printf '# idle\n' >"$R/maintainers/requests/to-do/idle.md"
  printf '# draft\n' >"$R/maintainers/plans/planning/draft-idea.md"
  ix_at "$R" add request sample-change summary="A sample" ready=true subject=flow
  ix_at "$R" add request busy summary="Busy" ready=true
  ix_at "$R" add request idle summary="Idle" ready=true
  ix_at "$R" add plan draft-idea summary="A draft" criticality=high
  ix_at "$R" move busy doing
  ix_at "$R" move idle doing
  mkdir -p "$C/.git"
  printf 'maintainers/requests/doing/busy.md\n' >"$R/.work/clones/$W/.request"
  rm -f "$R/.claude/settings.local.json"
  CLAUDE_CONFIG_DIR="$BASE/config.$CURRENT" AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "### Flow"
  has "| 🔵 | 1 | — | busy running: session rq-busy, branch - | Busy |"
  has "| 🔵 | 2 | — | idle running: no open work, branch - | Idle |"
  has "- $W (busy): session rq-busy is not running — resume: /caw-request busy, in a new session; end: bash tests/caw-work.sh close $W --discard"
  has "- Request: \`/caw-request sample-change\`, in a new session"
  has "- Plan: \`/caw-new-request draft-idea\` turns it into a request (or the architect)"
  hasnt "\`/caw-request busy\`"
  hasnt "\`/caw-request idle\`"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status --doing
  rc_is 0
  has "| 🔵 | busy | maintainers/requests/doing/busy.md | Busy | $W; branch -; clones claude-cli-agents-workspace; no steps"
  has "| 🔵 | idle | maintainers/requests/doing/idle.md | Idle | no open work; branch -; clones none; no steps"
  hasnt "/caw-request"
  mkdir -p "$R/.claude"
  printf '{\n  "language": "portuguese"\n}\n' >"$R/.claude/settings.local.json"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "**Próximo a rodar**"
  has "- Request: \`/caw-request sample-change\`, numa sessão nova"
  hasnt "Next to run"
  printf 'not json\n' >"$R/.claude/settings.local.json"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z run index status
  rc_is 0
  has "**Next to run**"
  run index status --works '[]'
  rc_is 2
  has "--works given twice"
  printf '{\n  "language": "portuguese"\n}\n' >"$R/.claude/settings.local.json"
  run index status --language english
  rc_is 0
  has "**Next to run**"
  hasnt "Próximo a rodar"
}

# index-json BR-10, AC-5: open configures the merge driver of the index in the clone (new or reused); a merge run in the
# clone where an index changed and the driver is not configured is refused before merging, naming the configuration
# and open; configured, both changes merge; a merge whose indexes then fail check exits 1, naming the failure.
test_run_merges_an_index_only_with_its_driver() {
  local head want
  fixture
  cp "$HERE/../workspace/scripts/index.py" "$HERE/../workspace/scripts/index.schema.json" "$R/workspace/scripts/"
  cp "$HERE/../.gitattributes" "$R/.gitattributes"
  mkdir -p "$R/maintainers/requests/to-do"
  printf '# sample\n' >"$R/maintainers/requests/to-do/sample-change.md"
  ix_at "$R" add request sample-change summary="A sample" ready=true
  git -C "$R" add -A
  git -C "$R" commit -q -m "the index"
  git -C "$R" push -q origin developer
  run open "$B"
  rc_is 0
  want="python3 -I -B '$R/workspace/scripts/index.py' merge-driver %O %A %B %P"
  eq "open configures the driver" "$want" "$(git config --file "$C/.git/config" merge.aiwp-index.driver)"
  # Adjacent fields of one item: a text conflict as plain text.
  ix_at "$C" set sample-change priority=high
  OUT="$(git -C "$C" commit -q -am "priority" 2>&1)"
  ix_at "$R" set sample-change ready=false
  git -C "$R" commit -q -am "ready"
  git -C "$R" push -q origin developer
  git -C "$C" config --unset merge.aiwp-index.driver
  head="$(git -C "$C" rev-parse HEAD)"
  run run "$W" -- git fetch -q origin
  run run "$W" -- git merge --no-edit -qm "Merge origin/developer into $B" origin/developer
  rc_is 1
  has "refused before merging: merge.aiwp-index.driver is not configured in $C, and maintainers/requests/index.json (merge=aiwp-index in .gitattributes) changed since the merge base"
  has "Configure it: bash tests/caw-work.sh open $B configures a clone open already"
  eq "nothing merged" "$head" "$(git -C "$C" rev-parse HEAD)"
  run open "$B"
  has "(already open)"
  eq "a reused clone gets it back" "$want" "$(git -C "$C" config merge.aiwp-index.driver)"
  run run "$W" -- git merge --no-edit -m "Merge origin/developer into $B" origin/developer
  rc_is 0
  OUT="$(python3 -I -B "$R/workspace/scripts/index.py" --root "$C/maintainers" show sample-change 2>&1)"
  has "priority: high"
  has "ready: false"
  eq "the merge pushed" "$(git -C "$C" rev-parse HEAD)" "$(remote_sha "heads/$B")"
  # A merge whose indexes then fail check: exit 1, the failure named.
  printf '# stray\n' >"$R/maintainers/requests/to-do/stray.md"
  ix_at "$R" set sample-change summary="A sample, changed"
  git -C "$R" add -A
  git -C "$R" commit -q -m "a stray file"
  git -C "$R" push -q origin developer
  run run "$W" -- git fetch -q origin
  run run "$W" -- git merge --no-edit -m "Merge origin/developer into $B" origin/developer
  rc_is 1
  has "FAIL file-entry: maintainers/requests/to-do/stray.md has no entry"
  has "the index check failed after the merge"
}

# A pre-receive hook of the remote that refuses the first push it receives (whatever it holds) and takes the others.
refuse_once() {
  # shellcheck disable=SC2016  # the hook's own variables, expanded when it runs
  printf '#!/usr/bin/env bash\nif [ ! -e "%s/refused-once" ]; then : >"%s/refused-once"; echo "refused once" >&2; exit 1; fi\nexit 0\n' \
    "$BASE" "$BASE" >"$REMOTE/hooks/pre-receive"
  chmod +x "$REMOTE/hooks/pre-receive"
  rm -f "$BASE/refused-once"
}

# The remote has published nothing of the production v0.2.0, vm0.2.0: main where it was, neither tag.
nothing_published() { # main before
  eq "main where it was" "$1" "$(remote_sha main)"
  eq "no product tag" none "$(remote_sha tags/v0.2.0)"
  eq "no maintenance tag" none "$(remote_sha tags/vm0.2.0)"
}

# A production ready to publish: v0.2.0-rc.1 and vm0.2.0-rc.1 in qa, the clone of main opened with its version commit,
# and the owner's order; MAIN0 is main on the remote.
production_ready() {
  flow_fixture
  promote_to_qa
  run promote main --open
  version_commit "$R/.work/clones/$TODAY-promote-main/claude-cli-agents-workspace"
  order promote main
  MAIN0="$(remote_sha main)"
}

# W-12 of git-flow part 2, BR-11, with BR-2 of bugfix-flow: the refs of a publication go in one atomic push, all or
# none: a refused atomic push publishes no branch and no tag on its own (main), and so after the merge of a pull
# request (the tags). A remote with no atomic push gets them one ref at a time, the branches first, each checked on
# the remote (the product's push_refs): qa and main each stopped halfway by a refused tag, then the same publication
# pushes the rest; the tags after the merge of a pull request.
test_publish_is_atomic_or_nothing() {
  local qa1 main1
  flow_fixture
  run promote qa --open
  version_commit "$R/.work/clones/$TODAY-promote-qa/claude-cli-agents-workspace"
  git -C "$REMOTE" config receive.advertiseAtomic false
  protect "refs/tags/*"
  order promote qa
  publish qa
  rc_not 0
  has "stopped after 2 of 4 refs"
  eq "no product candidate yet" none "$(remote_sha tags/v0.2.0-rc.1)"
  rm -f "$REMOTE/hooks/pre-receive"
  publish qa
  rc_is 0
  has "no atomic push"
  has "skip refs/heads/developer"
  has "pushed refs/tags/v0.2.0-rc.1"
  qa1="$(remote_sha qa)"
  eq "developer with qa" "$qa1" "$(remote_sha developer)"
  eq "the product candidate on qa" "$qa1" "$(git -C "$REMOTE" rev-parse 'v0.2.0-rc.1^{commit}')"
  eq "the maintenance candidate on qa" "$qa1" "$(git -C "$REMOTE" rev-parse 'vm0.2.0-rc.1^{commit}')"
  git -C "$REMOTE" config receive.advertiseAtomic true
  # main, a remote with no atomic push that refuses the tags: main alone, then the rest.
  production_ready
  git -C "$REMOTE" config receive.advertiseAtomic false
  protect "refs/tags/*"
  publish main
  rc_not 0
  has "pushed refs/heads/main"
  has "stopped after 2 of 4 refs"
  main1="$(remote_sha main)"
  [ "$main1" != "$MAIN0" ]
  check "main moved first" $?
  eq "no product tag" none "$(remote_sha tags/v0.2.0)"
  rm -f "$REMOTE/hooks/pre-receive"
  publish main
  rc_is 0
  eq "both tags on main" "$main1 $main1" "$(git -C "$REMOTE" rev-parse 'v0.2.0^{commit}') $(git -C "$REMOTE" rev-parse 'vm0.2.0^{commit}')"
  git -C "$REMOTE" config receive.advertiseAtomic true
  # main, the atomic push refused once: no branch and no tag on its own after it.
  production_ready
  refuse_once
  publish main
  rc_not 0
  nothing_published "$MAIN0"
  # A protected main: after the merge of its pull request, the tags all or none, or one at a time with no atomic push.
  production_ready
  protect "refs/heads/main"
  publish main
  rc_is 1
  has "opened from promote-main/v0.2.0"
  merge_on_server promote-main/v0.2.0 main >/dev/null
  MAIN0="$(remote_sha main)"
  refuse_once
  publish main
  rc_not 0
  nothing_published "$MAIN0"
  git -C "$REMOTE" config receive.advertiseAtomic false
  publish main
  rc_is 0
  has "no atomic push"
  eq "both tags on the merge" "$MAIN0 $MAIN0" "$(git -C "$REMOTE" rev-parse 'v0.2.0^{commit}') $(git -C "$REMOTE" rev-parse 'vm0.2.0^{commit}')"
  git -C "$REMOTE" config receive.advertiseAtomic true
  export AIWP_GH=false
}

test_usage() {
  fixture
  run --help
  rc_is 0
  has "Usage: bash tests/caw-work.sh"
  has "open <type>/<slug>"
  has "run <work>[/<clone>] [--level 1|2|3|4|production] [--class <class>] -- <command>..."
  has "push <work>[/<clone>] [--accept-terms]"
  has "start <name> [--branch <type>/<slug>] [--start-anyway]"
  has "open <type>/<slug> [--request <name>] [--resume]"
  has "close <work> [--discard [--start-over]]"
  has "index <command> [args]"
  has "migration <work> create|suggest|record|outcome|status|check|show|corrections [args]"
  has "regularize <upper> <lower>"
  run regularize --help
  rc_is 0
  has "regularize <upper> <lower>"
  run
  rc_is 2
  run nope
  rc_is 2
}

usage() {
  cat <<'USAGE'
Usage: bash tests/test-caw-work.sh [--only <test_name>]... [--jobs <n>] [--help]

The scenarios of tests/caw-work.sh, each in throwaway repositories of its own. They run in parallel, up to --jobs at a
time; each one's lines are printed together, in the order of their names, whatever order they end in, then
"ok: <n> tests" or "failed: <n> checks".

Options:
  --only <test_name>  Only that scenario (a test_ function of this file); repeated, only those.
  --jobs <n>          Scenarios run at the same time. Default: the processors of the machine, at most the number of
                      scenarios. 1 runs them one after another.
USAGE
}

only=""
jobs=""
while [ $# -gt 0 ]; do
  case "$1" in
    --only)
      [ $# -ge 2 ] || { echo "error: --only needs a test name" >&2; exit 2; }
      case "$2" in '' | *[[:space:]]*) echo "error: --only needs one test name: [$2]" >&2; exit 2 ;; esac
      only="$only$2
"
      shift
      ;;
    --jobs)
      [ $# -ge 2 ] || { echo "error: --jobs needs a value" >&2; exit 2; }
      case "$2" in '' | *[!0-9]*) echo "error: --jobs needs a whole number of 1 or more: $2" >&2; exit 2 ;; esac
      [ "$((10#$2))" -ge 1 ] || { echo "error: --jobs needs a whole number of 1 or more: $2" >&2; exit 2; }
      jobs="$((10#$2))"
      shift
      ;;
    -h | --help) usage; exit 0 ;;
    *) echo "error: unknown argument: $1 (--help)" >&2; exit 2 ;;
  esac
  shift
done
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
if [ -n "$only" ]; then
  for t in $only; do
    printf '%s\n' "$tests" | grep -qxF -- "$t" || { echo "error: --only $t: no such test (a test_ function of this file)" >&2; exit 2; }
  done
  tests="$(printf '%s\n' "$tests" | grep -xF -- "${only%?}")"
fi

# Each scenario runs in a subshell of its own, in the background, with its own BASE under the suite's folder: the
# scenarios write fixed names there (home, pushes.log, gh.log, the docker log and answers), so no two share a file. Its
# lines go to its log; its failed checks to its .end file, written whole (a rename), so a file that exists is a scenario
# that ended, even one that exited before its last line; one killed outright, with no .end, counts one failed check. Each one runs in a process group of its own (job control on
# for its launch only, its input /dev/null), which the suite's EXIT trap stops whole: a background job of a script
# ignores SIGINT, so a Ctrl-C alone would leave its commands running.
SUITE_DIR="$BASE"
test_pids=""
stop_tests() {
  local pid
  for pid in $test_pids; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap 'stop_tests; real_cleanup; chmod -R u+rwX "$SUITE_DIR" 2>/dev/null; rm -rf "$SUITE_DIR"' EXIT

# Prints the number of processors of the machine, 1 when no tool tells it.
cpu_count() {
  local n
  n="$(getconf _NPROCESSORS_ONLN 2>/dev/null || nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || true)"
  case "$n" in '' | *[!0-9]*) n=1 ;; esac
  [ "$n" -ge 1 ] || n=1
  echo "$n"
}

start_test() { # number, scenario
  local i="$1" t="$2"
  set -m
  (
    set +m
    ended=""
    trap 'rc=$?; real_cleanup
      if [ -z "$ended" ]; then FAILED=$((FAILED + 1)); echo "FAIL $CURRENT: the scenario exited before its end (rc=$rc)"; fi
      echo "$FAILED" >"$SUITE_DIR/test.$i.end.tmp"; mv "$SUITE_DIR/test.$i.end.tmp" "$SUITE_DIR/test.$i.end"' EXIT
    BASE="$SUITE_DIR/s.$i"
    mkdir -p "$BASE"
    export DOCKER_LOG="$BASE/docker.log" DSTUB="$BASE/dstub" AIWP_WORKSPACE="$BASE/no-workspace"
    CURRENT="$t"
    FAILED=0
    "$t"
    ended=1
  ) >"$SUITE_DIR/test.$i.log" 2>&1 </dev/null &
  test_pid[i]=$!
  set +m
  test_pids="$test_pids $!"
}

declare -a list test_pid
for t in $tests; do list+=("$t"); done
total="${#list[@]}"
max="${jobs:-$(cpu_count)}"
[ "$max" -le "$total" ] || max="$total"
next=0
running=0
live=""
while [ "$next" -lt "$total" ] || [ "$running" -gt 0 ]; do
  while [ "$next" -lt "$total" ] && [ "$running" -lt "$max" ]; do
    start_test "$next" "${list[next]}"
    live="$live $next"
    next=$((next + 1))
    running=$((running + 1))
  done
  still=""
  for i in $live; do
    if [ ! -f "$SUITE_DIR/test.$i.end" ]; then
      if kill -0 "${test_pid[i]}" 2>/dev/null || [ -f "$SUITE_DIR/test.$i.end" ]; then
        still="$still $i"
        continue
      fi
      # Gone with no .end: killed outright (SIGKILL, the OOM killer), its EXIT trap never ran. One failed check.
      echo "FAIL ${list[i]}: the scenario was killed before its end" >>"$SUITE_DIR/test.$i.log"
      echo 1 >"$SUITE_DIR/test.$i.end"
    fi
    wait "${test_pid[i]}" 2>/dev/null || true
    running=$((running - 1))
  done
  if [ "$still" = "$live" ]; then sleep 0.2; fi
  live="$still"
done
test_pids=""
# Each scenario counted its failed checks in its own subshell: the sum of their .end files.
failed_checks=0
i=0
while [ "$i" -lt "$total" ]; do
  cat "$SUITE_DIR/test.$i.log"
  read -r n <"$SUITE_DIR/test.$i.end"
  failed_checks=$((failed_checks + n))
  i=$((i + 1))
done
if [ "$failed_checks" -eq 0 ]; then echo "ok: $total tests"; else echo "failed: $failed_checks checks"; exit 1; fi

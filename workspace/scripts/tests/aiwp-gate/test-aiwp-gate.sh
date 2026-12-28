#!/usr/bin/env bash
# Tests of scripts/aiwp-gate.sh (gate, apply, developer, checkpoint, bring) in a throwaway workspace: a project with a
# bare remote, a clone made by aiwp-cmds.sh open, and stubs for validate.sh, the secret scan and terraform. The real
# workspace is never touched. The components of the command are those of AIWP_COMPONENTS, else the repository's
# components/scripts.
# Run: bash scripts/tests/aiwp-gate/test-aiwp-gate.sh [--only <test_name>]
# check takes the status of the test right before it on purpose: SC2319 does not apply.
# shellcheck disable=SC2319
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$HERE/../.." && pwd)"
[ -n "${AIWP_COMPONENTS:-}" ] || AIWP_COMPONENTS="$(cd "$SCRIPTS/../../components/scripts" 2>/dev/null && pwd -P)" || AIWP_COMPONENTS=""
[ -f "$AIWP_COMPONENTS/aiwp-cmds/aiwp-cmds.sh" ] || { echo "error: no components: set AIWP_COMPONENTS" >&2; exit 2; }
export AIWP_COMPONENTS
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
# The pull-request route never runs the real gh: a test that needs it gives its own stub (AIWP_GH).
export AIWP_GH=false
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
# The suite may run from a Claude Code session: phase 2 runs as in a terminal unless a test sets these itself.
unset CLAUDECODE CLAUDE_CODE_SESSION_ID
# A fake docker first on PATH for every test: the merge destroys the clone's copy groups, and no test reaches the real
# Docker. It records each call in DOCKER_LOG and answers from $DSTUB: containers/<project> (the compose folder; the
# container is c-<project>), res/<kind>.<project> (the lines of docker <kind> ls for that label) and
# compose/<project>.json (docker compose -p <project> ... config --format json, also as written; none: a compose error).
mkdir -p "$BASE/bin"
export DOCKER_LOG="$BASE/docker.log" DSTUB="$BASE/dstub"
cat >"$BASE/bin/docker" <<'STUB'
#!/usr/bin/env bash
echo "docker $*" >>"$DOCKER_LOG"
label="com.docker.compose.project"
case "$*" in
  "version "*) [ -z "${DOCKER_DOWN:-}" ] || exit 1; echo 28.0 ;;
  "compose -p "*" config"*)
    [ -f "$DSTUB/compose/$3.json" ] || { echo "no such file" >&2; exit 1; }
    case "$*" in *" --format json"*) cat "$DSTUB/compose/$3.json" ;; *) printf 'name: %s\nservices:\n' "$3" ;; esac
    ;;
  "ps -aq --filter label=$label="*) p="${4##*=}"; [ ! -f "$DSTUB/containers/$p" ] || echo "c-$p" ;;
  "ps -aq --filter label=$label") for f in "$DSTUB"/containers/*; do [ -f "$f" ] && echo "c-${f##*/}"; done ;;
  "inspect "*)
    shift
    sep=""
    printf '['
    for id in "$@"; do
      p="${id#c-}"
      printf '%s{"Id":"%s","Config":{"Labels":{"%s":"%s","%s.working_dir":"%s"}},"State":{"Running":true}}' \
        "$sep" "$id" "$label" "$p" "$label" "$(cat "$DSTUB/containers/$p")"
      sep=","
    done
    printf ']\n'
    ;;
  "network ls --filter label=$label="* | "volume ls --filter label=$label="* | "image ls --filter label=$label="*)
    p="${4#label="$label"=}"
    [ ! -f "$DSTUB/res/$1.$p" ] || cat "$DSTUB/res/$1.$p"
    ;;
esac
exit 0
STUB
chmod +x "$BASE/bin/docker"
export PATH="$BASE/bin:$PATH"
FAILED=0
COUNT=0
OUT=""
RC=0
CURRENT=""
R=""
REMOTE=""
W="2026-11-16-sample-change"

check() { # description, status (0 = ok)
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1 (rc=$RC out=[$OUT])"
  fi
}
has() { case "$OUT" in *"$1"*) check "has [$1]" 0 ;; *) check "missing [$1]" 1 ;; esac; }
hasnt_out() { case "$OUT" in *"$1"*) check "unexpected [$1]" 1 ;; *) check "absent [$1]" 0 ;; esac; }
rc_is() { [ "$RC" -eq "$1" ]; check "rc $1" $?; }
eq() { [ "$2" = "$3" ]; check "$1: expected [$2] got [$3]" $?; }

# Fresh workspace with the scripts, a stub validate.sh, projects/app on developer with a bare remote, and a clone on
# OPEN_BRANCH (default feat/sample-change). The stub validate.sh prints PASS or FAIL per check it runs (every check, or
# --only, less --skip), as the real one does: secrets fails, with VALIDATE_SECRETS set, when LEAKED is anywhere in the
# target (the whole-tree scan of the ordinary gate); a check named in VALIDATE_FAIL (comma list) fails; VALIDATE_RC
# exits with that code before any check (validate.sh that could not run).
fixture() {
  R="$BASE/ws.$CURRENT"
  REMOTE="$BASE/remote.$CURRENT.git"
  rm -rf "$R" "$REMOTE"
  mkdir -p "$R/scripts/lib" "$R/projects" "$R/tmp" "$R/migrations"
  cp "$SCRIPTS/aiwp-cmds.sh" "$SCRIPTS/aiwp-profile.py" "$SCRIPTS/aiwp-gate.sh" "$SCRIPTS/aiwp-project-state.sh" \
    "$SCRIPTS/agent-copy.py" "$R/scripts/"
  cp "$SCRIPTS/git-flow.py" "$SCRIPTS/git-flow.json" "$R/scripts/"
  # The migration records of a fix (open of a fix-qa/ or fix-main/, the gate's merge of a way-down step).
  cp "$SCRIPTS/flow-migration.py" "$SCRIPTS/flow-migration.schema.json" "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" \
    "$R/scripts/"
  rm -rf "$DSTUB"
  mkdir -p "$DSTUB/containers" "$DSTUB/res"
  : >"$DOCKER_LOG"
  unset DOCKER_DOWN
  cp "$SCRIPTS/lib/aiwp-entry.sh" "$R/scripts/lib/"
  cp "$SCRIPTS/lib/projects.sh" "$SCRIPTS/lib/flow-hooks.sh" "$SCRIPTS/lib/flow-merge.sh" "$SCRIPTS/lib/flow-lock.sh" "$SCRIPTS/lib/flow-close.sh" "$SCRIPTS/lib/flow-order.sh" "$SCRIPTS/lib/index-driver.sh" "$SCRIPTS/lib/flow-migration.sh" "$R/scripts/lib/"
  printf '0.1.0\n' >"$R/VERSION"
  printf '# 0.1.0\n' >"$R/migrations/0.1.0.md"
  cat >"$R/scripts/validate.sh" <<STUB
#!/usr/bin/env bash
echo "validate \$*" >>"$R/validate.log"
target=""
checks="secrets vuln iac shell dockerfile markdown mermaid terraform python typescript coverage"
skip=""
while [ \$# -gt 0 ]; do
  case "\$1" in
    --path) target="\$2"; shift ;;
    --only) checks="\$(echo "\$2" | tr ',' ' ')"; shift ;;
    --skip) skip="\$2"; shift ;;
    --files) shift ;;
  esac
  shift
done
[ -z "\${VALIDATE_RC:-}" ] || exit "\$VALIDATE_RC"
rc=0
for c in \$checks; do
  case ",\$skip," in *",\$c,"*) continue ;; esac
  if [ "\$c" = secrets ] && [ -n "\${VALIDATE_SECRETS:-}" ] && grep -rq --exclude-dir=.git LEAKED "$R/\$target"; then
    echo "FAIL secrets"
    rc=1
  elif case ",\${VALIDATE_FAIL:-}," in *",\$c,"*) true ;; *) false ;; esac; then
    echo "FAIL \$c"
    echo "  FAIL a finding of \$c"
    rc=1
  else
    echo "PASS \$c"
  fi
done
exit "\$rc"
STUB
  git init -q --bare -b main "$REMOTE"
  git init -q -b main "$R/projects/app"
  mkdir -p "$R/projects/app/tests" "$R/projects/app/infra"
  printf 'v1\n' >"$R/projects/app/app.txt"
  printf 'it("works", () => { expect(1).toBe(1) })\n' >"$R/projects/app/tests/a.test.js"
  printf 'terraform {}\n' >"$R/projects/app/infra/main.tf"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m base
  git -C "$R/projects/app" branch developer
  git -C "$R/projects/app" switch -q developer
  git -C "$R/projects/app" remote add origin "$REMOTE"
  git -C "$R/projects/app" push -q origin main developer
  cat >"$BASE/scan.sh" <<'STUB'
#!/usr/bin/env bash
[ -z "${SCAN_EAT_STDIN:-}" ] || cat >/dev/null
# shellcheck disable=SC2086  # the range is a list of revisions
if git -C "$1" log -p -m $2 | grep -q '^+.*LEAKED'; then echo "finding in $2"; exit 1; fi
exit 0
STUB
  chmod +x "$BASE/scan.sh"
  export AIWP_SECRETS_CMD="$BASE/scan.sh"
  unset VALIDATE_RC VALIDATE_SECRETS VALIDATE_FAIL
  (cd "$R" && bash scripts/aiwp-cmds.sh open "${OPEN_BRANCH:-feat/sample-change}" app --work "$W" >/dev/null 2>&1)
}

# Runs a command as a terminal outside Claude Code runs it: with no Claude Code process above it, even when the suite
# runs inside a session (an agent, a person's !), since phase 2 tells a session by CLAUDECODE or by Claude Code among
# the processes above it (python3 -I scripts/git-flow.py session). The command runs in a grandchild whose parent has
# exited (a double fork); its output goes where the caller's goes, and its exit code comes back through a pipe.
detached() { # command...
  python3 -I -c '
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
# A process of a session that dropped CLAUDECODE: the command runs below a stand-in for Claude Code (bash run by a link
# named claude), detached from the suite's own processes.
below_claude() { # command...
  local fake="$BASE/fake/claude"
  [ -e "$fake" ] || { mkdir -p "${fake%/*}" && ln -s "$(command -v bash)" "$fake"; }
  # shellcheck disable=SC2016  # the inner shell expands its own arguments
  detached "$fake" -c '"$@"; exit $?' claude env -u CLAUDECODE "$@"
}

# The gate as the person runs it in a terminal.
gate() {
  OUT="$(cd "$R" && detached env -u CLAUDECODE bash scripts/aiwp-gate.sh "$@" 2>&1)"
  RC=$?
}
c() { echo "$R/.work/clones/$W/app"; }
commit_in() { # file, content
  mkdir -p "$(dirname "$(c)/$1")"
  printf '%s\n' "$2" >"$(c)/$1"
  git -C "$(c)" add -A
  git -C "$(c)" commit -q -m "change $1" >/dev/null 2>&1
}
remote_sha() { git -C "$REMOTE" rev-parse -q --verify "refs/heads/$1" 2>/dev/null || echo none; }
# The record of the work branch of a clone (its path), as open keeps it: branch.<the branch it is on>.<key>.
record_set() { git -C "$1" config "branch.$(git -C "$1" symbolic-ref --short HEAD).$2" "$3"; }
record_get() { git -C "$1" config --get "branch.$(git -C "$1" symbolic-ref --short HEAD).$2"; }
# A second clone of the remote that moves developer, as another session's merge would.
move_remote_developer() {
  rm -rf "$BASE/other"
  git clone -q -b developer "$REMOTE" "$BASE/other"
  printf '%s\n' "$2" >"$BASE/other/$1"
  git -C "$BASE/other" add -A
  git -C "$BASE/other" commit -q -m "other $1"
  git -C "$BASE/other" push -q origin developer
}

test_gate_happy_path_then_merge() {
  fixture
  commit_in feature.txt one
  gate gate "$W/app" --test "test -f feature.txt"
  rc_is 0
  has "gate: checks passed for"
  local sha
  sha="$(git -C "$(c)" rev-parse HEAD)"
  [ -f "$R/.work/clones/$W/gate-app.md" ]; check "audit written" $?
  grep -q "validate --path .work/clones/$W/app" "$R/validate.log"; check "validate on the clone" $?
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  eq "local developer" "$sha" "$(git -C "$R/projects/app" rev-parse developer)"
  eq "remote developer" "$sha" "$(remote_sha developer)"
  eq "work branch deleted from the remote" none "$(remote_sha feat/sample-change)"
  eq "main untouched" "$(git -C "$R/projects/app" rev-parse main)" "$(remote_sha main)"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh close "$W" 2>&1)"
  RC=$?
  rc_is 0
  has "closed: $W"
}

test_merge_destroys_the_copy_groups_of_the_clone() {
  fixture
  local g=agent_1116-sample-change sha
  commit_in feature.txt one
  printf 'name: "%s-app"\n' "$g" >"$R/.work/clones/$W/agent-app.compose.yaml"
  c >"$DSTUB/containers/$g"
  echo /elsewhere >"$DSTUB/containers/agent_1116-other"
  c >"$DSTUB/containers/app"
  printf 'sha256:bbb %s-web:latest\n' "$g" >"$DSTUB/res/image.$g"
  echo "${g}_data" >"$DSTUB/res/volume.$g"
  echo "${g}-app_data" >"$DSTUB/res/volume.$g-app"
  gate gate "$W/app" --test "test -f feature.txt"
  rc_is 0
  [ ! -s "$DOCKER_LOG" ]; check "phase 1 leaves Docker alone" $?
  sha="$(git -C "$(c)" rev-parse HEAD)"
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  has "destroyed: $g (1 containers, 0 networks, 1 volumes, 1 images)"
  has "destroyed: $g-app (0 containers, 0 networks, 1 volumes, 0 images)"
  has "kept: app (not a copy group)"
  grep -qx "docker rm -f c-$g" "$DOCKER_LOG"; check "containers" $?
  grep -qx "docker image rm $g-web:latest" "$DOCKER_LOG"; check "the group's images" $?
  ! grep -q 'rm.*\(c-app\|other\)' "$DOCKER_LOG"; check "another project removed" $?
  has "next: bash scripts/aiwp-cmds.sh close $W"
}

test_a_copy_that_cannot_be_destroyed_never_fails_the_merge() {
  fixture
  local sha
  commit_in feature.txt one
  gate gate "$W/app" --test "test -f feature.txt"
  sha="$(git -C "$(c)" rev-parse HEAD)"
  DOCKER_DOWN=1 gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  has "Docker: not reachable: nothing destroyed"
  has "attention: a Docker copy group of $W/app was not destroyed"
  eq "remote developer" "$sha" "$(remote_sha developer)"
  # B-2 of index-json-part-5: the sha phase 1 judged stays for merged (/merge step 8), under a name phase 2 never reads.
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record for phase 2" $?
  eq "kept for merged" "$sha" "$(cut -d' ' -f1 "$R/.work/clones/$W/.gate-app.merged")"
  gate gate --merge "$W/app" "$sha"
  rc_is 1
  has "phase 1 did not pass"
}

test_gate_needs_tests_unless_docs_only() {
  fixture
  commit_in feature.txt one
  gate gate "$W/app"
  rc_is 2
  has "--test"
  gate gate "$W/app" --docs-only
  rc_is 2
  has "changes more than documentation"
  fixture
  commit_in docs/guide.md "# guide"
  gate gate "$W/app" --docs-only
  rc_is 0
  has "SKIP tests: documentation only"
}

# B-1 of index-json-part-5: a clone of custom/ that saves a plan or a request (/draft-prompt, /new-request) changes its
# collection's index.json with it, and --docs-only takes it there; an index.json of a project is still not
# documentation.
test_gate_docs_only_takes_the_index_of_custom_only() {
  fixture
  commit_in data/index.json '{}'
  gate gate "$W/app" --docs-only
  rc_is 2
  has "changes more than documentation"
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$R/scripts/"
  rm -rf "$BASE/custom.$CURRENT.git"
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git init -q -b main "$R/custom"
  printf '# custom\n' >"$R/custom/README.md"
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m base
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open docs/sample-plan custom --work "$W" 2>&1)"
  eq "open custom" 0 "$?"
  local k="$R/.work/clones/$W/custom"
  mkdir -p "$k/requests/to-do"
  printf '# a request\n' >"$k/requests/to-do/billing-api.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$R/scripts/index.py" --root "$k" add request billing-api \
    summary="the billing API" >/dev/null
  git -C "$k" add -A
  git -C "$k" commit -q -m "the request" >/dev/null 2>&1
  gate gate "$W/custom" --docs-only
  rc_is 0
  has "SKIP tests: documentation only"
}

# M-4 of the merge review of index-json: in a clone of custom/, only the three collection indexes at its root
# (requests/, plans/, archive/) count as documentation; any other index.json, a tool's, does not.
test_gate_docs_only_takes_only_the_collection_indexes_of_custom() {
  fixture
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$R/scripts/"
  rm -rf "$BASE/custom.$CURRENT.git"
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git init -q -b main "$R/custom"
  printf '# custom\n' >"$R/custom/README.md"
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m base
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open docs/sample-plan custom --work "$W" 2>&1)"
  eq "open custom" 0 "$?"
  local k="$R/.work/clones/$W/custom"
  mkdir -p "$k/tools/x"
  printf '{}\n' >"$k/tools/x/index.json"
  printf '# x\n' >"$k/tools/x/README.md"
  git -C "$k" add -A
  git -C "$k" commit -q -m "a tool's index" >/dev/null 2>&1
  gate gate "$W/custom" --docs-only
  rc_is 2
  has "changes more than documentation"
}

# product-urgent-fixes BR-3, AC-4: a step of a request another session runs is committed at once in custom/ (index
# set --step), so the checkout of custom/ stays clean: the /merge of a clone of custom/ passes both phases, and that
# step record reaches the remote unchanged.
test_gate_of_custom_passes_while_another_request_records_a_step() {
  fixture
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$R/scripts/"
  rm -rf "$BASE/custom.$CURRENT.git"
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git init -q -b main "$R/custom"
  printf '# custom\n' >"$R/custom/README.md"
  printf '/requests/index.json merge=aiwp-index\n' >"$R/custom/.gitattributes"
  mkdir -p "$R/custom/requests/to-do"
  printf '# other\n\n## 11. Steps and effort\n\n### step1: it\n' >"$R/custom/requests/to-do/other.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$R/scripts/index.py" --root "$R/custom" add request other \
    summary="another session's request" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", "status": "pending"}]' >/dev/null
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$R/scripts/index.py" --root "$R/custom" move other doing >/dev/null
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m base
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open docs/sample-plan custom --work "$W" 2>&1)"
  eq "open custom" 0 "$?"
  local k="$R/.work/clones/$W/custom" sha
  mkdir -p "$k/requests/to-do"
  printf '# a request\n' >"$k/requests/to-do/billing-api.md"
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$R/scripts/index.py" --root "$k" add request billing-api \
    summary="the billing API" >/dev/null
  git -C "$k" add -A
  git -C "$k" commit -q -m "the request" >/dev/null 2>&1
  # Another session, at the root, records the start of its step: committed and pushed at once.
  OUT="$(cd "$R" && AIWP_INDEX_NOW=2026-12-06T11:00:00Z bash scripts/aiwp-cmds.sh index set other --step step1 status=doing 2>&1)"
  eq "the step record" 0 "$?"
  has "committed in custom/"
  has "chore(requests): step step1 of other"
  has "pushed: custom/ main"
  eq "custom/ clean" "" "$(git -C "$R/custom" status --porcelain)"
  gate gate "$W/custom" --docs-only
  rc_is 0
  has "gate: checks passed for"
  sha="$(git -C "$k" rev-parse HEAD)"
  gate gate --merge "$W/custom" "$sha"
  rc_is 0
  eq "the remote holds the merge" "$sha" "$(git -C "$BASE/custom.$CURRENT.git" rev-parse main)"
  OUT="$(git -C "$BASE/custom.$CURRENT.git" show main:requests/index.json | python3 -I -c 'import json, sys
items = {i["name"]: i for i in json.load(sys.stdin)["items"]}
print(items["other"]["steps"][0]["status"], items["other"]["history"][-1]["at"], "billing-api" in items)')"
  eq "the step record reached the remote unchanged" "doing 2026-12-06T11:00:00Z True" "$OUT"
}

# BR-5 of product-urgent-fixes: a clone of custom/ that changes only a container stack, my-dockers/<stack>/compose.yaml,
# is tested by scripts/my-docker.py check (its .env.example, docker compose config, the rule of a stack), with the
# fake docker: a stack that holds passes phase 1 with its tests line; one with an absolute bind mount refuses phase 1;
# a stack the branch deletes is not checked; with no docker, a WARNING says the stack was not tested.
test_gate_of_custom_tests_a_changed_container_stack() {
  fixture
  cp "$SCRIPTS/my-docker.py" "$SCRIPTS/docker_stacks.py" "$R/scripts/"
  rm -rf "$BASE/custom.$CURRENT.git"
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git init -q -b main "$R/custom"
  printf '# custom\n' >"$R/custom/README.md"
  mkdir -p "$R/custom/my-dockers/acme-old"
  printf 'name: my-dockers-acme-old\nservices: {}\n' >"$R/custom/my-dockers/acme-old/compose.yaml"
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m base
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open feat/acme-cache custom --work "$W" 2>&1)"
  eq "open custom" 0 "$?"
  local k="$R/.work/clones/$W/custom"
  mkdir -p "$k/my-dockers/acme-cache" "$DSTUB/compose"
  printf 'name: my-dockers-acme-cache\nservices:\n  cache:\n    image: acme/cache:7\n' >"$k/my-dockers/acme-cache/compose.yaml"
  printf '{"name":"my-dockers-acme-cache","services":{"cache":{"image":"acme/cache:7"}}}\n' \
    >"$DSTUB/compose/my-dockers-acme-cache.json"
  git -C "$k" rm -q -r my-dockers/acme-old
  git -C "$k" add -A
  git -C "$k" commit -q -m "the acme-cache stack" >/dev/null 2>&1
  gate gate "$W/custom"
  rc_is 0
  has "ok: acme-cache"
  has "tests: the stacks of my-dockers/ (scripts/my-docker.py check: acme-cache): passed"
  has "gate: checks passed for"
  hasnt_out "SKIP tests"
  grep -q -- "-p my-dockers-acme-cache -f $k/my-dockers/acme-cache/compose.yaml config --format json" "$DOCKER_LOG"
  check "the clone's own compose file is checked" $?
  ! grep -q acme-old "$DOCKER_LOG"
  check "the deleted stack is not checked" $?
  # The same stack with an absolute bind mount: phase 1 refuses, naming it.
  printf '  volumes:\n    - /srv/acme:/data\n' >>"$k/my-dockers/acme-cache/compose.yaml"
  printf '{"name":"my-dockers-acme-cache","services":{"cache":{"image":"acme/cache:7","volumes":[%s]}}}\n' \
    '{"type":"bind","source":"/srv/acme","target":"/data"}' >"$DSTUB/compose/my-dockers-acme-cache.json"
  git -C "$k" commit -q -am "an absolute bind mount" >/dev/null 2>&1
  rm -f "$R/.work/clones/$W/.gate-custom"
  gate gate "$W/custom"
  rc_is 1
  has "failed: acme-cache: bind mount refused: service cache mounts /srv/acme at /data, an absolute path"
  has "error: the container stack check failed (above)"
  [ ! -f "$R/.work/clones/$W/.gate-custom" ]; check "no record" $?
  # No docker on the machine (a check that says so stands in for it): not tested, a WARNING, never a refusal.
  printf 'print("skip: docker not found")\n' >"$R/scripts/my-docker.py"
  gate gate "$W/custom"
  rc_is 0
  has "WARNING: the container stacks acme-cache of my-dockers/ — not tested: docker is not on this machine"
  has "tests: the stacks of my-dockers/ (scripts/my-docker.py check): not tested, listed below"
  has "with 1 warning(s)"
}

# my-dockers-folder AC-7, BR-2: a clone of custom/ whose branch changes a file under the old my-docker/ is refused
# naming aiwp docker-fix, with nothing recorded; the branch that renames my-docker/ to my-dockers/ passes that check.
test_gate_of_custom_refuses_a_change_under_the_old_folder() {
  fixture
  cp "$SCRIPTS/my-docker.py" "$SCRIPTS/docker_stacks.py" "$R/scripts/"
  rm -rf "$BASE/custom.$CURRENT.git"
  git init -q --bare -b main "$BASE/custom.$CURRENT.git"
  git init -q -b main "$R/custom"
  printf '# custom\n' >"$R/custom/README.md"
  mkdir -p "$R/custom/my-docker/redis"
  printf 'name: my-docker-redis\nservices:\n  cache:\n    image: redis:7\n' >"$R/custom/my-docker/redis/compose.yaml"
  git -C "$R/custom" add -A
  git -C "$R/custom" commit -q -m base
  git -C "$R/custom" remote add origin "$BASE/custom.$CURRENT.git"
  git -C "$R/custom" push -q origin main
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open feat/redis custom --work "$W" 2>&1)"
  eq "open custom" 0 "$?"
  local k="$R/.work/clones/$W/custom"
  printf '    ports:\n      - "127.0.0.1:26379:6379"\n' >>"$k/my-docker/redis/compose.yaml"
  git -C "$k" commit -q -am "redis: a port" >/dev/null 2>&1
  gate gate "$W/custom"
  rc_is 1
  has "my-docker/redis/compose.yaml"
  has "error: the branch adds or changes files under my-docker/ (above), the old home of the container stacks: run aiwp docker-fix"
  [ ! -f "$R/.work/clones/$W/.gate-custom" ]; check "AC-7: a change under my-docker/ refused, no record" $?
  # The rename to my-dockers/ (the fix): only removals under my-docker/, so the check passes and the stack is checked.
  mkdir -p "$DSTUB/compose"
  git -C "$k" mv my-docker my-dockers
  printf 'name: my-dockers-redis\nservices:\n  cache:\n    image: redis:7\n' >"$k/my-dockers/redis/compose.yaml"
  printf '{"name":"my-dockers-redis","services":{"cache":{"image":"redis:7"}}}\n' >"$DSTUB/compose/my-dockers-redis.json"
  git -C "$k" add -A
  git -C "$k" commit -q -m "rename my-docker/ to my-dockers/" >/dev/null 2>&1
  gate gate "$W/custom"
  rc_is 0
  hasnt_out "aiwp docker-fix"
  has "tests: the stacks of my-dockers/ (scripts/my-docker.py check: redis): passed"
  [ -f "$R/.work/clones/$W/.gate-custom" ]; check "AC-7: the rename passes the gate" $?
}

test_gate_stops_on_failing_tests_or_a_validate_that_could_not_run() {
  fixture
  commit_in feature.txt one
  gate gate "$W/app" --test "false"
  rc_is 1
  has "the tests failed"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record" $?
  local code
  for code in 1 2; do
    export VALIDATE_RC="$code"
    gate gate "$W/app" --test true
    rc_is 1
    [ "$code" = 2 ] || has "the secrets check failed"
    [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record with validate exit $code" $?
  done
  unset VALIDATE_RC
}

# A failing check of validate.sh that is not secrets is a warning: phase 1 passes, prints it and writes it into the
# audit's Warnings section; the secrets check runs alone first, and the rest with --skip secrets.
test_gate_turns_a_failing_check_that_is_not_secrets_into_a_warning() {
  fixture
  commit_in feature.txt one
  export VALIDATE_FAIL=shell,coverage
  gate gate "$W/app" --test true
  rc_is 0
  has "gate: checks passed for"
  has "with 2 warning(s)"
  has "WARNING: the shell check of validate.sh failed on .work/clones/$W/app — lint or format findings"
  has "WARNING: the coverage check of validate.sh failed on .work/clones/$W/app — a module is under 85%"
  has "not refused: shell is not a hard rule"
  hasnt_out "WARNING: the  FAIL"
  [ -f "$R/.work/clones/$W/.gate-app" ]; check "phase 1 recorded" $?
  grep -qx -- "validate --path .work/clones/$W/app --only secrets" "$R/validate.log"; check "secrets alone first" $?
  grep -qx -- "validate --path .work/clones/$W/app --skip secrets" "$R/validate.log"; check "the rest after it" $?
  OUT="$(sed -n '/^## Warnings$/,$p' "$R/.work/clones/$W/gate-app.md")"
  has "- WARNING: the shell check of validate.sh failed on .work/clones/$W/app"
  has "- WARNING: the coverage check of validate.sh failed"
  hasnt_out "none"
  local sha
  sha="$(git -C "$(c)" rev-parse HEAD)"
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  unset VALIDATE_FAIL
  # No failed check: the section is there, with none.
  fixture
  commit_in feature.txt one
  gate gate "$W/app" --test true
  rc_is 0
  hasnt_out "warning(s)"
  OUT="$(sed -n '/^## Warnings$/,$p' "$R/.work/clones/$W/gate-app.md")"
  has "none"
}

# The hard rules still refuse, with warnings around them: a failing test command, a secret in the tree, an env file
# in the commits, a normalization out of its scope.
test_the_hard_rules_still_refuse_beside_warnings() {
  fixture
  export VALIDATE_FAIL=python,vuln
  commit_in feature.txt one
  gate gate "$W/app" --test false
  rc_is 1
  has "the tests failed"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record: tests" $?
  fixture
  export VALIDATE_FAIL=python,vuln VALIDATE_SECRETS=1
  printf 'token LEAKED-OLD\n' >"$R/projects/app/config.txt"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "config with an old token"
  git -C "$R/projects/app" push -q origin developer
  rm -rf "$R/.work/clones"
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/other-change app --work "$W" >/dev/null 2>&1)
  commit_in feature.txt one
  gate gate "$W/app" --test true
  rc_is 1
  has "the secrets check failed"
  hasnt_out "WARNING:"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record: secret" $?
  unset VALIDATE_SECRETS
  # A secret only trivy's secret scanner finds fails the secrets check too (validate.sh runs it there): refused.
  fixture
  export VALIDATE_FAIL=secrets,vuln
  commit_in feature.txt one
  gate gate "$W/app" --test true
  rc_is 1
  has "the secrets check failed"
  hasnt_out "WARNING:"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record: secret of the secrets check" $?
  fixture
  export VALIDATE_FAIL=python
  commit_in feature.txt one
  mkdir -p "$(c)/cfg"
  printf 'K=1\n' >"$(c)/cfg/.env"
  git -C "$(c)" add -f cfg/.env
  git -C "$(c)" commit -q --no-verify -m env >/dev/null 2>&1
  git -C "$(c)" push -q --no-verify origin HEAD:refs/heads/feat/sample-change 2>/dev/null
  record_set "$(c)" pushed "$(git -C "$(c)" rev-parse HEAD)"
  gate gate "$W/app" --test true
  rc_is 1
  has "carry a local env file"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record: env file" $?
  norm_fixture
  export VALIDATE_FAIL=markdown
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  commit_in src/app.js "code"
  gate gate "$W/app" --test true
  rc_is 1
  has "a normalization changes only documentation"
  has "src/app.js"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record: scope" $?
  unset VALIDATE_FAIL
}

# The lint run of a normalization follows the same rule: its failures are warnings.
test_normalization_lint_failures_are_warnings() {
  norm_fixture
  export VALIDATE_FAIL=markdown
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  gate gate "$W/app" --test true
  rc_is 0
  has "WARNING: the markdown check of validate.sh failed on .work/clones/$W/app"
  [ ! -e "$R/.work/clones/$W/.gate-files-app" ]; check "list removed" $?
  grep -q "^- WARNING: the markdown check" "$R/.work/clones/$W/gate-app.md"; check "in the audit" $?
  export VALIDATE_RC=2
  gate gate "$W/app" --test true
  rc_is 1
  has "validate could not run its checks (exit 2"
  [ ! -e "$R/.work/clones/$W/.gate-files-app" ]; check "list removed on a refusal" $?
  unset VALIDATE_FAIL VALIDATE_RC
}

test_gate_brings_the_updated_base_in() {
  fixture
  commit_in feature.txt one
  move_remote_developer other.txt two
  gate gate "$W/app" --test "test -f other.txt && test -f feature.txt"
  rc_is 0
  local sha
  sha="$(git -C "$(c)" rev-parse HEAD)"
  eq "merge commit pushed" "$sha" "$(remote_sha feat/sample-change)"
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  git -C "$R/projects/app" merge-base --is-ancestor "$(git -C "$BASE/other" rev-parse HEAD)" developer; check "other work kept" $?
}

# The index of the project's requests (data/, a data root of scripts/index.py), as a session writes it.
ix_in() { # folder, index.py arguments...
  local dir="$1"
  shift
  AIWP_INDEX_NOW=2026-12-06T10:00:00Z python3 -I -B "$R/scripts/index.py" --root "$dir/data" "$@" >/dev/null
}

# AC-5 of index-json: an index both sides changed merges by the driver of the index, never as plain text. open
# configures it; with none configured, phase 1 refuses before merging, naming it and the command that writes it; once
# configured it merges both changes; an index the check fails after the merge refuses.
test_gate_merges_an_index_only_with_its_driver() {
  fixture
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$R/scripts/"
  eq "open configures the driver" "python3 -I -B '$R/scripts/index.py' merge-driver %O %A %B %P" \
    "$(git -C "$(c)" config merge.aiwp-index.driver)"
  rm -rf "$BASE/other"
  git clone -q -b developer "$REMOTE" "$BASE/other"
  printf '/data/requests/index.json merge=aiwp-index\n' >"$BASE/other/.gitattributes"
  mkdir -p "$BASE/other/data/requests/to-do"
  printf '# a\n' >"$BASE/other/data/requests/to-do/billing-api.md"
  ix_in "$BASE/other" add request billing-api summary="the billing API" ready=true
  git -C "$BASE/other" add -A
  git -C "$BASE/other" commit -q -m "the index"
  git -C "$BASE/other" push -q origin developer
  git -C "$(c)" fetch -q origin
  git -C "$(c)" merge -q --ff-only origin/developer >/dev/null 2>&1
  # Adjacent fields of one item: a text conflict as plain text.
  ix_in "$(c)" set billing-api priority=high
  git -C "$(c)" commit -q -am "priority" >/dev/null 2>&1
  ix_in "$BASE/other" set billing-api ready=false
  git -C "$BASE/other" commit -q -am "ready"
  git -C "$BASE/other" push -q origin developer
  git -C "$(c)" config --unset merge.aiwp-index.driver
  local head
  head="$(git -C "$(c)" rev-parse HEAD)"
  gate gate "$W/app" --test true
  rc_is 1
  has "refused before merging: merge.aiwp-index.driver is not configured in $(c), and data/requests/index.json (merge=aiwp-index in .gitattributes) changed since the merge base"
  has "Configure it: bash scripts/aiwp-cmds.sh open feat/sample-change app --work $W configures a clone open already"
  eq "nothing merged" "$head" "$(git -C "$(c)" rev-parse HEAD)"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open feat/sample-change app --work "$W" 2>&1)"
  has "(already open)"
  gate gate "$W/app" --test true
  rc_is 0
  has "gate: checks passed for"
  OUT="$(python3 -I -B "$R/scripts/index.py" --root "$(c)/data" show billing-api 2>&1)"
  has "priority: high"
  has "ready: false"
  # What enters must pass the full check: a file of a status folder with no entry refuses.
  printf '# stray\n' >"$(c)/data/requests/to-do/stray.md"
  git -C "$(c)" add -A
  git -C "$(c)" commit -q -m stray >/dev/null 2>&1
  gate gate "$W/app" --test true
  rc_is 1
  has "FAIL file-entry: data/requests/to-do/stray.md has no entry"
  has "the index check failed with developer merged in"
}

test_gate_merge_refuses_what_phase_one_did_not_check() {
  fixture
  commit_in feature.txt one
  gate gate --merge "$W/app" HEAD
  rc_is 1
  has "phase 1 did not pass"
  gate gate "$W/app" --test true
  local sha
  sha="$(git -C "$(c)" rev-parse HEAD)"
  gate gate --merge "$W/app" "$(git -C "$(c)" rev-parse HEAD~1)"
  rc_is 1
  has "is not the sha phase 1 checked"
  move_remote_developer late.txt late
  gate gate --merge "$W/app" "$sha"
  rc_is 1
  has "developer moved after phase 1"
  eq "developer not merged" "$(git -C "$BASE/other" rev-parse HEAD)" "$(remote_sha developer)"
  gate gate "$W/app" --test true
  commit_in after.txt after
  gate gate --merge "$W/app" "$sha"
  rc_is 1
}

# A custom/ index (no git: steps-left only reads it) with request r in doing, its two steps in the statuses given
# (pending, doing or done; a step past pending gets its base, a step done its sha and its Stopped section), recorded
# as the request of the work.
steps_request() { # status of step1, status of step2
  local n status
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$R/scripts/"
  rm -rf "$R/custom"
  mkdir -p "$R/custom/requests/to-do"
  printf '# r\n\n## 11. Steps and effort\n\n### step1: a\n\n### step2: b\n' >"$R/custom/requests/to-do/r.md"
  ix_steps add request r summary="the r request" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", "status": "pending"}, {"id": "step2", "profile": ["developer"], "model": "m", "effort": "low", "status": "pending"}]'
  ix_steps move r doing
  n=0
  for status in "$@"; do
    n=$((n + 1))
    [ "$status" != pending ] || continue
    ix_steps set r --step "step$n" status=doing 'base=[{"name": "app", "sha": "1a2b3c4"}]'
    [ "$status" = "done" ] || continue
    printf '\n## Stopped — step%s — 2026-12-13\n\nstep%s built.\n' "$n" "$n" >>"$R/custom/requests/doing/r.md"
    ix_steps set r --step "step$n" status=done 'sha=[{"name": "app", "sha": "5d6e7f8"}]'
  done
  printf 'custom/requests/doing/r.md\n' >"$R/.work/clones/$W/.request"
}
ix_steps() { # index.py arguments...
  AIWP_INDEX_NOW=2026-12-13T10:00:00Z python3 -I -B "$R/scripts/index.py" --root "$R/custom" "$@" >/dev/null ||
    echo "FAIL fixture: index.py $*"
}

# multi-step-requests BR-1, AC-1, AC-2 and AC-9: a work whose request has more than one step and a step not done is
# refused by phase 1 and by phase 2 before anything changes, naming the steps left and the next one; once the last
# step is done both pass as before; a request with one step pending is merged as before.
test_gate_refuses_a_request_with_steps_left() {
  fixture
  commit_in feature.txt one
  steps_request "done" pending
  local head dev refusal
  head="$(git -C "$(c)" rev-parse HEAD)"
  dev="$(remote_sha developer)"
  refusal="refused: request:r: step2 pending (low); next: step2 (low): the work enters its base and the request dev only after its last step; /request r runs step2 next; nothing changed"
  gate gate "$W/app" --test true
  rc_is 1
  has "$refusal"
  hasnt_out "== 1/6"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record of phase 1" $?
  eq "the clone did not move" "$head" "$(git -C "$(c)" rev-parse HEAD)"
  printf '%s %s 0\n' "$head" "$(git -C "$R/projects/app" rev-parse developer)" >"$R/.work/clones/$W/.gate-app"
  gate gate --merge "$W/app" "$head"
  rc_is 1
  has "$refusal"
  eq "developer did not move" "$dev" "$(remote_sha developer)"
  # In a session with no /merge typed: the steps are refused first, before the person's order is read.
  in_session steps-left-session gate --merge "$W/app" "$head"
  rc_is 1
  has "$refusal"
  hasnt_out "/merge"
  [ ! -e "$R/.history/merge-orders/steps-left-session" ]; check "no order file read or written" $?
  rm -f "$R/.work/clones/$W/.gate-app"
  steps_request "done" "done"
  gate gate "$W/app" --test true
  rc_is 0
  has "gate: checks passed for"
  gate gate --merge "$W/app" "$(git -C "$(c)" rev-parse HEAD)"
  rc_is 0
  has "merged: "
}

test_gate_takes_a_request_of_one_step_as_before() {
  fixture
  commit_in feature.txt one
  cp "$SCRIPTS/index.py" "$SCRIPTS/index.schema.json" "$R/scripts/"
  mkdir -p "$R/custom/requests/to-do"
  printf '# r\n\n## 11. Steps and effort\n\n### step1: a\n' >"$R/custom/requests/to-do/r.md"
  ix_steps add request r summary="the r request" ready=true \
    'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", "status": "pending"}]'
  ix_steps move r doing
  printf 'custom/requests/doing/r.md\n' >"$R/.work/clones/$W/.request"
  gate gate "$W/app" --test true
  rc_is 0
  has "gate: checks passed for"
}

test_gate_refuses_a_dirty_or_moved_source_and_conflicts() {
  fixture
  commit_in feature.txt one
  printf 'x\n' >"$R/projects/app/stray.txt"
  gate gate "$W/app" --test true
  rc_is 1
  has "has changes in its checkout"
  rm "$R/projects/app/stray.txt"
  git -C "$R/projects/app" switch -q main
  gate gate "$W/app" --test true
  rc_is 1
  has "is on main, not developer"
  git -C "$R/projects/app" switch -q developer
  commit_in app.txt mine
  move_remote_developer app.txt theirs
  gate gate "$W/app" --test true
  rc_is 1
  has "conflict merging developer"
  [ -z "$(git -C "$(c)" status --porcelain)" ]; check "merge aborted, clone clean" $?
}

test_gate_refuses_secrets_that_never_reached_the_remote() {
  fixture
  commit_in leak.txt "token LEAKED"
  gate gate "$W/app" --test true
  rc_is 1
  has "the branch is not on the remote"
}

test_audit_lists_what_leaves_the_base() {
  fixture
  git -C "$(c)" rm -q tests/a.test.js
  git -C "$(c)" commit -q -m "drop test" >/dev/null 2>&1
  commit_in tests/b.test.js 'it.skip("later", () => {})'
  commit_in db/migrations/002.sql "DROP TABLE users;"
  commit_in compose.yaml "services: {}"
  commit_in package.json '{"dependencies": {}}'
  printf 'API_KEY=sample-secret-value\nHOST: example.com\nbare-token-line\n' >"$R/projects/app/.env.example"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "sample env with values"
  git -C "$R/projects/app" push -q origin developer
  git -C "$(c)" fetch -q origin developer
  git -C "$(c)" merge -q --no-edit FETCH_HEAD >/dev/null 2>&1
  printf 'API_KEY=\n' >"$(c)/.env.example"
  git -C "$(c)" add -A
  git -C "$(c)" commit -q -m "no values" >/dev/null 2>&1
  gate gate "$W/app" --test true
  rc_is 0
  OUT="$(cat "$R/.work/clones/$W/gate-app.md")"
  has ".env.example: removed the line of API_KEY (its value is never copied here)"
  has ".env.example: removed the line of HOST"
  has ".env.example: removed a line with no key (never copied here)"
  hasnt_out "bare-token-line"
  hasnt_out "sample-secret-value"
  hasnt_out "example.com"
  has "- tests/a.test.js"
  has "deleted test file: tests/a.test.js"
  has "tests/b.test.js: 1 test(s) disabled"
  has "db/migrations/002.sql: DROP TABLE users;"
  has "changed migration: db/migrations/002.sql"
  has "A	compose.yaml"
  has "package.json"
}

# main of a repo moved to developer by the person in a terminal (production is /promote main, scripts/aiwp-flow.sh,
# proven by the group "production" of scripts/tests/git-flow/): the remote's, then the local ref.
main_by_hand() {
  git -C "$R/projects/$1" push -q origin developer:main
  git -C "$R/projects/$1" fetch -q . developer:main
}

# terraform stub: logs its arguments; "plan -out=<f>" writes f; AIWP_TF_FAIL makes apply fail.
tf_stub() {
  cat >"$BASE/tf.sh" <<'STUB'
#!/usr/bin/env bash
echo "terraform $* @ $(git rev-parse HEAD)" >>"$TF_LOG"
[ "$1" = init ] && echo "lock" >>.terraform.lock.hcl
for a in "$@"; do case "$a" in -out=*) echo plan >"${a#-out=}" ;; esac; done
[ "$1" = apply ] && [ -n "${AIWP_TF_FAIL:-}" ] && exit 1
exit 0
STUB
  chmod +x "$BASE/tf.sh"
  export AIWP_TERRAFORM="$BASE/tf.sh" TF_LOG="$BASE/tf.$CURRENT.log"
  : >"$TF_LOG"
}

test_apply_plans_from_main_and_applies_only_the_latest_plan() {
  fixture
  tf_stub
  local main_sha plan first
  main_sha="$(git -C "$R/projects/app" rev-parse main)"
  gate apply app infra
  rc_is 0
  has "next, only on the human's request"
  grep -q "terraform plan -input=false -out=.* @ $main_sha" "$TF_LOG"; check "plan ran on the main commit" $?
  ! grep -q '^terraform apply' "$TF_LOG"; check "phase 1 applies nothing" $?
  eq "projects/app never left developer" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  eq "projects/app clean, lock file included" "" "$(git -C "$R/projects/app" status --porcelain)"
  eq "no worktree left" 1 "$(git -C "$R/projects/app" worktree list | wc -l | tr -d ' ')"
  first="$(printf '%s\n' "$OUT" | sed -n 's/^plan: \([^ ]*\) .*/\1/p')"
  [ -n "$first" ] && [ -f "$R/$first" ]; check "plan file kept" $?
  sleep 1
  gate apply app infra
  plan="$(printf '%s\n' "$OUT" | sed -n 's/^plan: \([^ ]*\) .*/\1/p')"
  gate apply app infra --apply "$R/$first"
  rc_is 1
  has "not the latest plan shown"
  printf 'tampered\n' >>"$R/$plan"
  gate apply app infra --apply "$R/$plan"
  rc_is 1
  has "the plan file changed since it was shown"
  gate apply app infra
  plan="$(printf '%s\n' "$OUT" | sed -n 's/^plan: \([^ ]*\) .*/\1/p')"
  export AIWP_TF_FAIL=1
  gate apply app infra --apply "$R/$plan"
  rc_is 1
  eq "still on developer after a failed apply" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  unset AIWP_TF_FAIL
  gate apply app infra --apply "$R/$plan"
  rc_is 0
  grep -q "terraform apply -input=false $R/.work/clones/_apply/.applying-.*.tfplan @ $main_sha" "$TF_LOG"; check "applied a checked copy of the plan on the main commit" $?
  [ ! -f "$R/$plan" ]; check "plan consumed" $?
  eq "projects/app clean after apply" "" "$(git -C "$R/projects/app" status --porcelain)"
  gate apply app infra
  plan="$(printf '%s\n' "$OUT" | sed -n 's/^plan: \([^ ]*\) .*/\1/p')"
  rm -rf "$BASE/other"
  git clone -q -b main "$REMOTE" "$BASE/other"
  printf 'x\n' >"$BASE/other/new.txt"
  git -C "$BASE/other" add -A
  git -C "$BASE/other" commit -q -m newer
  git -C "$BASE/other" push -q origin main
  gate apply app infra --apply "$R/$plan"
  rc_is 1
  has "main changed since the plan"
  gate apply app ../escape
  rc_is 2
}

test_gate_checks_commits_already_on_the_remote() {
  fixture
  mkdir -p "$(c)/cfg"
  printf 'K=1\n' >"$(c)/cfg/.env"
  git -C "$(c)" add -f cfg/.env
  git -C "$(c)" commit -q --no-verify -m env >/dev/null 2>&1
  git -C "$(c)" push -q --no-verify origin HEAD:refs/heads/feat/sample-change 2>/dev/null
  gate gate "$W/app" --test true
  rc_is 1
  has "carry a local env file"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record" $?
}

test_gate_ignores_a_base_ref_the_session_moved() {
  fixture
  mkdir -p "$(c)/cfg"
  printf 'K=1\n' >"$(c)/cfg/.env"
  git -C "$(c)" add -f cfg/.env
  git -C "$(c)" commit -q --no-verify -m env >/dev/null 2>&1
  git -C "$(c)" push -q --no-verify origin HEAD:refs/heads/feat/sample-change 2>/dev/null
  gate gate "$W/app" --test "git update-ref refs/remotes/origin/developer HEAD"
  rc_is 1
  has "carry a local env file"
}

test_gate_refuses_a_tree_the_tests_rewrote() {
  fixture
  commit_in src/app.js broken
  gate gate "$W/app" --test "sed -i s/broken/fixed/ src/app.js && grep -q fixed src/app.js"
  rc_is 1
  has "changed tracked files of the clone"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record" $?
}

test_audit_sees_renames_that_take_tests_away() {
  fixture
  mkdir -p "$(c)/old"
  git -C "$(c)" mv tests/a.test.js old/a.test.js.bak
  git -C "$(c)" commit -q -m "move test away" >/dev/null 2>&1
  commit_in tests/c.test.js 'xit("later", () => {})'
  gate gate "$W/app" --test true
  rc_is 0
  OUT="$(cat "$R/.work/clones/$W/gate-app.md")"
  has "- tests/a.test.js"
  has "deleted test file: tests/a.test.js"
  has "tests/a.test.js: 1 test case(s) removed"
  has "tests/c.test.js: 1 test(s) disabled"
  fixture
  mkdir -p "$(c)/docs"
  git -C "$(c)" mv app.txt docs/app.md
  git -C "$(c)" commit -q -m "code into docs" >/dev/null 2>&1
  gate gate "$W/app" --docs-only
  rc_is 2
  has "changes more than documentation"
}

MARKER="<!-- AI-WORKSPACE-PROJECT 0.1.0 -->"

# A project whose base already holds an old token, normalized on feat/ai-workspace-migration.
norm_fixture() {
  fixture
  rm -rf "$R/.work/clones"
  mkdir -p "$R/projects/app/docs"
  printf 'token LEAKED-OLD\nport 80\n' >"$R/projects/app/docs/setup.md"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "setup notes with an old token"
  git -C "$R/projects/app" push -q origin developer
  (cd "$R" && bash scripts/aiwp-cmds.sh open "${1:-feat/ai-workspace-migration}" app --work "$W" >/dev/null 2>&1)
}

# A bare remote hook that refuses any push to main, as a protected branch does.
protect_main() {
  # The $1 belongs to the hook: SC2016 does not apply.
  # shellcheck disable=SC2016
  printf '#!/bin/sh\n[ "$1" = refs/heads/main ] && { echo "main is protected" >&2; exit 1; }\nexit 0\n' >"$REMOTE/hooks/update"
  chmod +x "$REMOTE/hooks/update"
}

remote_tag() { git -C "$REMOTE" rev-parse -q --verify "refs/tags/$1" 2>/dev/null || echo none; }

test_gate_shows_the_project_state_without_blocking() {
  fixture
  commit_in feature.txt one
  gate gate "$W/app" --test true
  rc_is 0
  has "attention: projects/app has no AI-WORKSPACE-PROJECT marker"
  has "/normalize-projects app"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open feat/other app --work 2026-11-16-other 2>&1)"
  has "attention: projects/app has no AI-WORKSPACE-PROJECT marker"
  has "opened: feat/other at $R/.work/clones/2026-11-16-other/app"
}

test_normalization_gate_judges_only_what_the_branch_adds() {
  norm_fixture
  export VALIDATE_SECRETS=1
  commit_in README.md "$(printf '%s\n# app\n\n## How to test\n\n    true' "$MARKER")"
  printf 'token LEAKED-OLD\nport 8080\n' >"$(c)/docs/setup.md"
  git -C "$(c)" commit -q -am "touch the file with the old token" >/dev/null 2>&1
  gate gate "$W/app" --test true
  rc_is 0
  has "normalization: judged on what feat/ai-workspace-migration adds"
  has "the added lines only"
  hasnt_out "attention: projects/app has no AI-WORKSPACE-PROJECT marker"
  grep -q -- "--only shell,dockerfile,markdown,mermaid,python,typescript --files" "$R/validate.log"; check "lint checks on the changed files" $?
  ! grep -q "validate --path .work/clones/$W/app\$" "$R/validate.log"; check "no whole-tree validate" $?
  grep -q "## Normalization" "$R/.work/clones/$W/gate-app.md"; check "audit says normalization" $?
  # The same old token fails the ordinary gate, whose secrets check scans the whole tree.
  fixture
  printf 'token LEAKED-OLD\n' >"$R/projects/app/config.txt"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "config with an old token"
  git -C "$R/projects/app" push -q origin developer
  rm -rf "$R/.work/clones"
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/other-change app --work "$W" >/dev/null 2>&1)
  export VALIDATE_SECRETS=1
  commit_in feature.txt one
  gate gate "$W/app" --test true
  rc_is 1
  has "the secrets check failed"
  unset VALIDATE_SECRETS
}

test_normalization_gate_blocks_a_new_secret() {
  norm_fixture
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  printf 'token LEAKED-OLD\nport 80\nnew LEAKED-NEW\n' >"$(c)/docs/setup.md"
  git -C "$(c)" commit -q -am "a new token" >/dev/null 2>&1
  gate gate "$W/app" --test true
  rc_is 1
  has "the branch is not on the remote"
  git -C "$(c)" push -q --no-verify origin HEAD:refs/heads/feat/ai-workspace-migration 2>/dev/null
  record_set "$(c)" pushed "$(git -C "$(c)" rev-parse HEAD)"
  gate gate "$W/app" --test true
  rc_is 1
  has "env files or secrets in the commits"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record" $?
  norm_fixture
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  printf 'K=1\n' >"$(c)/.env"
  git -C "$(c)" add -f .env
  git -C "$(c)" commit -q --no-verify -m env >/dev/null 2>&1
  git -C "$(c)" push -q --no-verify origin HEAD:refs/heads/feat/ai-workspace-migration 2>/dev/null
  record_set "$(c)" pushed "$(git -C "$(c)" rev-parse HEAD)"
  gate gate "$W/app" --test true
  rc_is 1
  has "a normalization changes only documentation"
  has ".env"
  norm_fixture
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  mkdir -p "$(c)/cfg"
  printf 'K=1\n' >"$(c)/cfg/.env"
  git -C "$(c)" add -f cfg/.env
  git -C "$(c)" rm -q app.txt
  git -C "$(c)" commit -q --no-verify -m "env in a commit whose files the scope allows" >/dev/null 2>&1
  git -C "$(c)" rm -q cfg/.env
  git -C "$(c)" commit -q --no-verify -m "untrack it again" >/dev/null 2>&1
  git -C "$(c)" push -q --no-verify origin HEAD:refs/heads/feat/ai-workspace-migration 2>/dev/null
  record_set "$(c)" pushed "$(git -C "$(c)" rev-parse HEAD)"
  gate gate "$W/app" --test true
  rc_is 1
  has "carry a local env file"
}

test_normalization_gate_needs_the_marker_and_changes_only_documentation() {
  norm_fixture
  commit_in README.md "# app without the marker"
  gate gate "$W/app" --test true
  rc_is 1
  has "a normalization ends with the marker on line 1 of README.md"
  commit_in README.md "$(printf '<!-- AI-WORKSPACE-PROJECT 0.0.9 -->\n# app')"
  gate gate "$W/app" --test true
  rc_is 1
  has "a normalization ends with the marker"
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  commit_in package.json '{"dependencies": {}}'
  gate gate "$W/app" --test true
  rc_is 1
  has "a normalization changes only documentation"
  has "package.json"
  git -C "$(c)" rm -q package.json
  git -C "$(c)" commit -q -m "drop it" >/dev/null 2>&1
  commit_in app.txt "code changed"
  gate gate "$W/app" --test true
  rc_is 1
  has "app.txt"
  git -C "$(c)" rm -q app.txt infra/main.tf
  git -C "$(c)" commit -q -m "deletions are allowed" >/dev/null 2>&1
  commit_in deploy/README.md "# how it deploys"
  commit_in docs/diagram.png "png"
  commit_in .gitignore ".env"
  commit_in .env.example "API_KEY="
  gate gate "$W/app" --test true
  rc_is 0
}

test_normalization_gate_only_for_a_project_that_needs_it() {
  norm_fixture
  printf '%s\n# app\n' "$MARKER" >"$R/projects/app/README.md"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "already marked"
  git -C "$R/projects/app" push -q origin developer
  commit_in docs/more.md "more"
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  gate gate "$W/app" --untested
  rc_is 1
  has "needs no normalization (state current)"
  [ ! -f "$R/.work/clones/$W/.gate-app" ]; check "no record" $?
  fixture
  rm -rf "$R/.work/clones"
  mkdir -p "$R/projects/app/workspace/scripts"
  printf '0.1.0\n' >"$R/projects/app/workspace/VERSION"
  printf 'x\n' >"$R/projects/app/workspace/scripts/aiwp-cmds.sh"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "the product layout"
  git -C "$R/projects/app" push -q origin developer
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/ai-workspace-migration app --work "$W" >/dev/null 2>&1)
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  gate gate "$W/app" --untested
  rc_is 1
  has "state workspace"
}

test_untested_is_only_for_a_normalization_and_one_test_option_at_a_time() {
  fixture
  commit_in feature.txt one
  gate gate "$W/app" --untested
  rc_is 2
  has "--untested is only for a normalization"
  gate gate "$W/app" --untested --test true
  rc_is 2
  has "use one of --test, --docs-only and --untested"
  norm_fixture
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  gate gate "$W/app" --untested
  rc_is 0
  has "SKIP tests: the person chose to go on with the normalization untested"
  grep -q "Tests: not run; the person chose to go on untested" "$R/.work/clones/$W/gate-app.md"; check "audit records it" $?
}

test_normalization_end_to_end_on_a_local_bare_remote() {
  norm_fixture
  local dev0 main0 sha
  dev0="$(git -C "$R/projects/app" rev-parse developer)"
  main0="$(git -C "$R/projects/app" rev-parse main)"
  gate checkpoint app --date 2026-11-16
  rc_is 0
  has "pushed: ai-workspace-migration/2026-11-16/developer"
  has "pushed: ai-workspace-migration/2026-11-16/main"
  eq "developer tag on the remote, at the old head" "$dev0" "$(git -C "$REMOTE" rev-parse 'refs/tags/ai-workspace-migration/2026-11-16/developer^{commit}')"
  eq "main tag on the remote, at the old head" "$main0" "$(git -C "$REMOTE" rev-parse 'refs/tags/ai-workspace-migration/2026-11-16/main^{commit}')"
  eq "annotated" tag "$(git -C "$REMOTE" cat-file -t refs/tags/ai-workspace-migration/2026-11-16/main)"
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  gate gate "$W/app" --test true
  rc_is 0
  sha="$(git -C "$(c)" rev-parse HEAD)"
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "recorded: feat/ai-workspace-migration at $sha into developer"
  has "deleted from the remote: feat/ai-workspace-migration"
  eq "developer on the remote" "$sha" "$(remote_sha developer)"
  eq "the branch leaves the remote (E-7)" none "$(remote_sha feat/ai-workspace-migration)"
  grep -q "	recorded	done	branch=feat/ai-workspace-migration tip=$sha destination=developer" \
    "$R/.work/merges/app/feat_ai-workspace-migration.log"; check "its sha recorded in the log" $?
  eq "the checkpoint tags stay" "$main0" "$(git -C "$REMOTE" rev-parse 'refs/tags/ai-workspace-migration/2026-11-16/main^{commit}')"
  main_by_hand app
  eq "main on the remote" "$sha" "$(remote_sha main)"
  eq "local main" "$sha" "$(git -C "$R/projects/app" rev-parse main)"
  eq "the marker on main" "$MARKER" "$(git -C "$REMOTE" show main:README.md | head -n 1)"
  OUT="$(cd "$R" && bash scripts/aiwp-project-state.sh app)"
  has "projects/app: up to date (marker 0.1.0, workspace 0.1.0)"
}

test_a_later_normalization_branch_names_a_pending_migration() {
  norm_fixture feat/ai-workspace-migration-0-2-0
  commit_in README.md "$(printf '%s\n# app' "$MARKER")"
  gate gate "$W/app" --untested
  rc_is 1
  has "names no pending migration"
  # A project marked 0.1.0 in a workspace on 0.2.0 with the migration 0.2.0 pending.
  norm_fixture
  rm -rf "$R/.work/clones"
  printf '0.2.0\n' >"$R/VERSION"
  printf '# 0.2.0\n' >"$R/migrations/0.2.0.md"
  printf '%s\n# app\n' "$MARKER" >"$R/projects/app/README.md"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "marked 0.1.0"
  git -C "$R/projects/app" push -q origin developer
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/ai-workspace-migration-0-2-0 app --work "$W" >/dev/null 2>&1)
  commit_in README.md "$(printf '<!-- AI-WORKSPACE-PROJECT 0.2.0 -->\n# app')"
  gate gate "$W/app" --untested
  rc_is 0
  has "normalization: judged on what feat/ai-workspace-migration-0-2-0 adds"
}

test_checkpoint_realigns_a_local_main_ahead_only_with_commits_the_remote_holds() {
  fixture
  local src="$R/projects/app" remote_main
  remote_main="$(remote_sha main)"
  # A local main one commit ahead of the remote's main, that commit already on the remote's developer: the state a
  # folder brought with --from can have (the work was merged into developer, main was never pushed).
  move_remote_developer merged.txt merged
  git -C "$src" fetch -q origin
  git -C "$src" branch -q -f --no-track main origin/developer
  gate checkpoint app --date 2026-11-16
  rc_is 0
  has "realigned: main of projects/app to origin/main"
  eq "main tag at the remote's main" "$remote_main" "$(git -C "$REMOTE" rev-parse 'refs/tags/ai-workspace-migration/2026-11-16/main^{commit}')"
  eq "local main back at the remote's main" "$remote_main" "$(git -C "$src" rev-parse main)"
  # A local main ahead with a commit no ref of the remote has: refused, named as ahead, nothing moved.
  git -C "$src" switch -q main
  printf 'local only\n' >"$src/local.txt"
  git -C "$src" add local.txt
  git -C "$src" commit -q -m "local only"
  local local_main
  local_main="$(git -C "$src" rev-parse main)"
  git -C "$src" switch -q developer
  gate checkpoint app --date 2026-11-17
  rc_is 1
  has "main of projects/app is 1 commit(s) ahead of the remote, with commits the remote does not have"
  eq "local main kept" "$local_main" "$(git -C "$src" rev-parse main)"
  eq "nothing pushed" none "$(remote_tag ai-workspace-migration/2026-11-17/main)"
  # Diverged: behind the remote too.
  git -C "$src" fetch -q origin
  rm -rf "$BASE/other-main"
  git clone -q -b main "$REMOTE" "$BASE/other-main"
  printf 'remote\n' >"$BASE/other-main/remote.txt"
  git -C "$BASE/other-main" add -A
  git -C "$BASE/other-main" commit -q -m remote
  git -C "$BASE/other-main" push -q origin main
  gate checkpoint app --date 2026-11-18
  rc_is 1
  has "main of projects/app diverged from the remote (1 ahead, 1 behind)"
  eq "local main still kept" "$local_main" "$(git -C "$src" rev-parse main)"
}

test_sync_never_trusts_a_stale_remote_ref_nor_moves_a_checked_out_branch() {
  fixture
  local src="$R/projects/app" kept dev
  # A local main whose extra commit was only on a remote branch deleted since: the stale tracking ref does not count.
  rm -rf "$BASE/other-gone"
  git clone -q -b main "$REMOTE" "$BASE/other-gone"
  git -C "$BASE/other-gone" switch -q -c feature/gone
  printf 'gone\n' >"$BASE/other-gone/gone.txt"
  git -C "$BASE/other-gone" add -A
  git -C "$BASE/other-gone" commit -q -m gone
  git -C "$BASE/other-gone" push -q origin feature/gone
  git -C "$src" fetch -q origin
  git -C "$src" branch -q -f --no-track main origin/feature/gone
  kept="$(git -C "$src" rev-parse main)"
  git -C "$BASE/other-gone" push -q origin --delete feature/gone
  gate checkpoint app --date 2026-11-16
  rc_is 1
  has "main of projects/app is 1 commit(s) ahead of the remote, with commits the remote does not have"
  eq "main not moved" "$kept" "$(git -C "$src" rev-parse main)"
  ! git -C "$src" rev-parse -q --verify refs/remotes/origin/feature/gone >/dev/null; check "the stale tracking ref was pruned" $?
  # The checked-out developer ahead of the remote, even with a commit the remote holds elsewhere: refused, unmoved.
  git -C "$src" branch -q -f --no-track main origin/main
  # The remote's developer gains a commit that a second branch also holds; then developer goes back one commit.
  move_remote_developer side.txt side
  git -C "$src" fetch -q origin
  git -C "$src" push -q origin "refs/remotes/origin/developer:refs/heads/side"
  git -C "$src" fetch -q origin
  git -C "$src" merge -q --ff-only origin/developer
  dev="$(git -C "$src" rev-parse developer)"
  git -C "$BASE/other" reset -q --hard HEAD~1
  git -C "$BASE/other" push -q -f origin developer
  gate checkpoint app --date 2026-11-17
  rc_is 1
  has "developer of projects/app is checked out 1 commit(s) ahead of origin/developer"
  eq "developer not moved" "$dev" "$(git -C "$src" rev-parse developer)"
  eq "nothing pushed" none "$(remote_tag ai-workspace-migration/2026-11-17/developer)"
}

test_checkpoint_never_moves_a_tag_and_needs_a_clean_developer_with_a_remote() {
  fixture
  gate checkpoint app --date 2026-11-16
  rc_is 0
  local first
  first="$(remote_tag ai-workspace-migration/2026-11-16/developer)"
  gate checkpoint app --date 2026-11-16
  rc_is 0
  eq "same tag, pushed again" "$first" "$(remote_tag ai-workspace-migration/2026-11-16/developer)"
  move_remote_developer later.txt later
  gate checkpoint app --date 2026-11-16
  rc_is 1
  has "exists on another commit; a tag is never moved"
  eq "remote tag unchanged" "$first" "$(remote_tag ai-workspace-migration/2026-11-16/developer)"
  git -C "$R/projects/app" tag -d ai-workspace-migration/2026-11-16/developer >/dev/null
  gate checkpoint app --date 2026-11-16
  rc_is 1
  has "exists on the remote with another object"
  eq "remote tag still unchanged" "$first" "$(remote_tag ai-workspace-migration/2026-11-16/developer)"
  gate checkpoint app --date 16-11-2026
  rc_is 2
  gate checkpoint app --date 2026-11-17
  rc_is 0
  eq "the day's tag at the new head" "$(git -C "$BASE/other" rev-parse HEAD)" "$(git -C "$REMOTE" rev-parse 'refs/tags/ai-workspace-migration/2026-11-17/developer^{commit}')"
  git -C "$R/projects/app" switch -q main
  gate checkpoint app --date 2026-11-18
  rc_is 1
  has "is on main, not developer"
  eq "nothing pushed" none "$(remote_tag ai-workspace-migration/2026-11-18/main)"
  git -C "$R/projects/app" switch -q developer
  git -C "$R/projects/app" remote remove origin
  gate checkpoint app --date 2026-11-18
  rc_is 1
  has "has no remote"
}

# A new commit on developer of projects/app, on the remote too.
developer_ahead() {
  printf '%s\n' "$1" >"$R/projects/app/$1.txt"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m "add $1"
  git -C "$R/projects/app" push -q origin developer
}
local_tag() { git -C "$R/projects/app" rev-parse -q --verify "refs/tags/$1" 2>/dev/null || echo none; }
# A tag on the remote at a commit, pushed from a second clone, as another person would.
remote_tag_at() { # tag, commit
  rm -rf "$BASE/other"
  git clone -q "$REMOTE" "$BASE/other"
  git -C "$BASE/other" tag -a "$1" -m "$1" "$2"
  git -C "$BASE/other" push -q origin "refs/tags/$1"
}

test_developer_switches_only_safely_and_creates_only_when_asked() {
  fixture
  git -C "$R/projects/app" switch -q main
  gate developer app
  rc_is 0
  has "switched: projects/app from main to developer"
  eq "on developer" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  git -C "$R/projects/app" switch -q -c feature/local
  printf 'x\n' >"$R/projects/app/local.txt"
  git -C "$R/projects/app" add -A
  git -C "$R/projects/app" commit -q -m local
  gate developer app
  rc_is 1
  has "with commits not on the remote"
  eq "still on the feature" feature/local "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  printf 'y\n' >"$R/projects/app/dirty.txt"
  gate developer app
  rc_is 1
  has "has changes in its checkout"
  rm "$R/projects/app/dirty.txt"
  git -C "$R/projects/app" switch -q developer
  # A project whose remote has only main.
  git -C "$REMOTE" branch -D developer >/dev/null
  git -C "$R/projects/app" switch -q main
  git -C "$R/projects/app" branch -q -D developer feature/local
  gate developer app
  rc_is 1
  has "developer is not on the remote"
  eq "nothing created" none "$(remote_sha developer)"
  gate developer app --create
  rc_is 0
  has "created on the remote: developer, from main"
  eq "developer on the remote at main" "$(remote_sha main)" "$(remote_sha developer)"
  eq "on developer" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  git -C "$R/projects/app" remote remove origin
  gate developer app
  rc_is 1
  has "has no remote"
}

test_bring_from_a_local_folder_keeps_local_branches_and_points_origin_to_its_remote() {
  fixture
  local src="$BASE/old-$CURRENT"
  rm -rf "$src"
  git clone -q -b developer "$REMOTE" "$src"
  git -C "$src" switch -q -c feature/never-pushed
  printf 'wip\n' >"$src/wip.txt"
  git -C "$src" add -A
  git -C "$src" commit -q -m wip
  git -C "$src" tag local-tag
  # A local commit on a branch the remote has: brought, and named with its count, not as a branch the remote lacks.
  git -C "$src" switch -q developer
  printf 'local\n' >"$src/local.txt"
  git -C "$src" add local.txt
  git -C "$src" commit -q -m local
  git -C "$src" switch -q feature/never-pushed
  printf 'dirty\n' >>"$src/app.txt"
  printf 'new\n' >"$src/untracked.txt"
  git -C "$src" stash -q 2>/dev/null || true
  printf 'dirty again\n' >>"$src/app.txt"
  gate bring "$src" acme/billing-api
  rc_is 0
  has "brought: projects/acme/billing-api, on developer"
  has "origin: the source's remote"
  has "uncommitted in the source, not brought"
  has "app.txt"
  has "untracked.txt"
  has "1 stash(es) in the source"
  has "brought, not on the source's remote: developer (1 commit(s) the remote does not have) feature/never-pushed (not on the remote)"
  local dest="$R/projects/acme/billing-api"
  eq "origin is the real remote" "$REMOTE" "$(git -C "$dest" remote get-url origin)"
  eq "local branch kept" "$(git -C "$src" rev-parse feature/never-pushed)" "$(git -C "$dest" rev-parse feature/never-pushed)"
  git -C "$dest" rev-parse -q --verify refs/tags/local-tag >/dev/null; check "tags kept" $?
  eq "tracking refs are the remote's" "$(remote_sha developer)" "$(git -C "$dest" rev-parse origin/developer)"
  ! git -C "$dest" rev-parse -q --verify refs/remotes/origin/feature/never-pushed >/dev/null; check "no tracking ref of a local branch" $?
  eq "clean checkout" "" "$(git -C "$dest" status --porcelain)"
  eq "source untouched" "dirty again" "$(tail -n 1 "$src/app.txt")"
  gate bring "$src" acme/billing-api
  rc_is 1
  has "exists already"
  # Any layout: a project brought inside a repo is a repo inside that repo.
  gate bring "$src" acme/billing-api/inner
  rc_is 0
  has "brought: projects/acme/billing-api/inner"
  eq "a repo of its own inside the repo" "$dest/inner" "$(git -C "$dest/inner" rev-parse --show-toplevel)"
  gate bring "$R/projects/app" copy
  rc_is 1
  has "inside this workspace"
  gate bring "$src" Bad_Name
  rc_is 2
  git -C "$src" remote remove origin
  gate bring "$src" solo
  rc_is 0
  has "the source has no remote"
  ! git -C "$R/projects/solo" remote get-url origin >/dev/null 2>&1; check "no origin" $?
}

test_bring_from_a_url_checks_out_developer() {
  fixture
  gate bring "file://$REMOTE" from-url
  rc_is 0
  has "brought: projects/from-url, on developer"
  eq "origin" "file://$REMOTE" "$(git -C "$R/projects/from-url" remote get-url origin)"
  gate bring "file://$BASE/missing.git" nothing
  rc_is 1
  has "could not clone"
}

test_bring_branch_fetches_a_head_or_a_branch_and_never_runs_the_source() {
  fixture
  local src="$BASE/old-$CURRENT" wt="$BASE/old-$CURRENT-spike" sha before
  rm -rf "$src" "$wt" "$BASE/ran"
  git clone -q -b developer "$REMOTE" "$src"
  git -C "$src" worktree add -q --detach "$wt"
  printf 'spike\n' >"$wt/spike.txt"
  git -C "$wt" add spike.txt
  git -C "$wt" commit -q -m spike
  sha="$(git -C "$wt" rev-parse HEAD)"
  git -C "$src" branch -q feature/side
  # A source whose fsmonitor and clean filter would leave a mark if git ran them.
  printf '#!/bin/sh\ntouch "%s/ran"\ncat\n' "$BASE" >"$BASE/mark.sh"
  chmod +x "$BASE/mark.sh"
  printf '*.txt filter=mark\n' >"$src/.gitattributes"
  git -C "$src" config filter.mark.clean "$BASE/mark.sh"
  git -C "$src" config core.fsmonitor "$BASE/mark.sh"
  touch "$src/app.txt"
  before="$(git -C "$REMOTE" for-each-ref)"
  gate bring-branch "$wt" app HEAD import/spike
  rc_is 0
  has "brought: import/spike into projects/app"
  eq "branch at the detached head" "$sha" "$(git -C "$R/projects/app" rev-parse refs/heads/import/spike)"
  eq "checkout untouched" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  gate bring-branch "$src" app feature/side imported/side
  rc_is 0
  eq "a branch of the source" "$(git -C "$src" rev-parse feature/side)" "$(git -C "$R/projects/app" rev-parse imported/side)"
  gate bring-branch "$wt" app "$sha" import/by-sha
  rc_is 0
  eq "a full sha through the HEAD that holds it" "$sha" "$(git -C "$R/projects/app" rev-parse import/by-sha)"
  gate bring-branch "$wt" app HEAD import/spike
  rc_is 1
  has "has a branch import/spike already"
  gate bring-branch "$wt" app HEAD "bad..name"
  rc_is 2
  gate bring-branch "$wt" app --upload-pack=x import/x
  rc_is 2
  gate bring-branch "$R/projects/app" app HEAD import/x
  rc_is 1
  has "inside this workspace"
  gate bring-branch "$src" app nope import/x
  rc_is 1
  has "no commit nope"
  gate bring-branch "$src" missing HEAD import/x
  rc_is 1
  gate bring-branch "$src" app HEAD
  rc_is 2
  gate bring "$src" from-old
  rc_is 0
  has "uncommitted in the source"
  [ ! -e "$BASE/ran" ]; check "nothing of the source ran" $?
  eq "nothing pushed" "$before" "$(git -C "$REMOTE" for-each-ref)"
  # An empty folder (a parent's checkout of a gitlink) takes the project; a folder with files does not.
  mkdir -p "$R/projects/slot" "$R/projects/full"
  printf 'x\n' >"$R/projects/full/x.txt"
  gate bring "$src" slot
  rc_is 0
  has "brought: projects/slot"
  gate bring "$src" full
  rc_is 1
  has "exists already"
}

# A snapshot of a folder taken while git wrote in it: a branch whose commit was not copied, one whose file was not.
test_bring_a_snapshot_with_missing_objects_brings_the_complete_refs() {
  fixture
  local src="$BASE/old-$CURRENT" none="$BASE/none-$CURRENT" dest blob sha
  rm -rf "$src" "$none"
  git clone -q -b developer "$REMOTE" "$src"
  git -C "$src" switch -q -c feature/kept
  printf 'kept\n' >"$src/kept.txt"
  git -C "$src" add kept.txt
  git -C "$src" commit -q -m kept
  git -C "$src" switch -q -c feature/torn developer
  printf 'torn\n' >"$src/torn.txt"
  git -C "$src" add torn.txt
  git -C "$src" commit -q -m torn
  git -C "$src" switch -q developer
  blob="$(git -C "$src" rev-parse feature/torn:torn.txt)"
  rm -f "$src/.git/objects/${blob:0:2}/${blob:2}"
  printf '1234567890abcdef1234567890abcdef12345678\n' >"$src/.git/refs/heads/feature/lost"
  gate bring "$src" acme/snap
  rc_is 0
  has "brought: projects/acme/snap, on developer"
  has "not brought, a missing object in it or in its history: refs/heads/feature/lost refs/heads/feature/torn"
  dest="$R/projects/acme/snap"
  eq "a complete branch brought" "$(git -C "$src" rev-parse feature/kept)" "$(git -C "$dest" rev-parse -q --verify feature/kept)"
  ! git -C "$dest" rev-parse -q --verify refs/heads/feature/lost >/dev/null; check "the ref to a missing commit not brought" $?
  ! git -C "$dest" rev-parse -q --verify refs/heads/feature/torn >/dev/null; check "the ref missing a file not brought" $?
  git -C "$dest" fsck --connectivity-only >/dev/null 2>&1; check "the project has every object it names" $?
  eq "origin is the real remote" "$REMOTE" "$(git -C "$dest" remote get-url origin)"
  gate bring-branch "$src" app feature/lost import/lost
  rc_is 1
  has "feature/lost of $src points to a missing object"
  gate bring-branch "$src" app feature/torn import/torn
  rc_is 1
  has "feature/torn of $src misses an object of its history"
  ! git -C "$R/projects/app" rev-parse -q --verify refs/heads/import/torn >/dev/null; check "no branch left by a refusal" $?
  # Nothing complete: a clear failure, and no project left behind.
  git init -q -b main "$none"
  printf 'x\n' >"$none/x.txt"
  git -C "$none" add x.txt
  git -C "$none" commit -q -m x
  sha="$(git -C "$none" rev-parse HEAD)"
  rm -f "$none/.git/objects/${sha:0:2}/${sha:2}"
  gate bring "$none" none
  rc_is 1
  has "nothing of $none can be brought: every branch has a missing object in it or in its history (refs/heads/main)"
  [ ! -e "$R/projects/none" ]; check "nothing left in projects/" $?
}

# A clone made with --shared on another machine: the folder its objects/info/alternates names is gone.
test_bring_a_source_whose_alternates_are_gone_fails_with_the_reason() {
  fixture
  local base="$BASE/shared-$CURRENT.git" src="$BASE/old-$CURRENT"
  rm -rf "$base" "$base.gone" "$src"
  git clone -q --bare "$REMOTE" "$base"
  git clone -q --shared -b developer "$base" "$src"
  printf 'local\n' >"$src/local.txt"
  git -C "$src" add local.txt
  git -C "$src" commit -q -m local
  mv "$base" "$base.gone"
  gate bring "$src" shared
  rc_is 1
  has "its objects/info/alternates names $base/objects, which is gone"
  has "nothing of $src can be brought"
  [ ! -e "$R/projects/shared" ]; check "nothing left in projects/" $?
}

# A worktree moved with its workspace: its .git file names a path that is gone; its own git folder is read instead.
test_bring_branch_from_the_git_folder_of_a_moved_worktree() {
  fixture
  local old="$BASE/old-$CURRENT" moved="$BASE/moved-$CURRENT" sha
  rm -rf "$old" "$moved"
  mkdir -p "$old"
  git clone -q -b developer "$REMOTE" "$old/app"
  git -C "$old/app" worktree add -q --detach "$old/spike"
  printf 'spike\n' >"$old/spike/spike.txt"
  git -C "$old/spike" add spike.txt
  git -C "$old/spike" commit -q -m spike
  sha="$(git -C "$old/spike" rev-parse HEAD)"
  mv "$old" "$moved"
  gate bring-branch "$moved/spike" app HEAD import/spike
  rc_is 1
  has "not the root of a git repo"
  gate bring-branch "$moved/app/.git/worktrees/spike" app HEAD import/spike
  rc_is 0
  eq "the moved worktree's head" "$sha" "$(git -C "$R/projects/app" rev-parse -q --verify refs/heads/import/spike)"
  gate bring-branch "$moved/app/.git" app HEAD import/main-git
  rc_is 1
  has "not the root of a git repo"
}

# Creates projects/$1 as a repo on developer with a bare remote, one committed file and, when given, a .gitignore $2.
nested_project() {
  local dir="$R/projects/$1" remote="$BASE/remote.$CURRENT.${1//\//-}.git"
  rm -rf "$remote"
  git init -q --bare -b main "$remote"
  git init -q -b main "$dir"
  printf '%s\n' "$1" >"$dir/readme.txt"
  [ -z "${2:-}" ] || printf '%s\n' "$2" >"$dir/.gitignore"
  git -C "$dir" add readme.txt ${2:+.gitignore}
  git -C "$dir" commit -q -m base
  git -C "$dir" switch -q -c developer
  git -C "$dir" remote add origin "$remote"
  git -C "$dir" push -q origin main developer
}

# A project root repo with two repos inside it (one it ignores, one it does not) and a repo of the same last folder
# name elsewhere: open names each clone after its whole path, the gate merges each at its depth, and the parent's
# checkout counts as clean with its nested repos.
test_nested_repos_are_handled_at_their_depth() {
  fixture
  local w="2026-11-17-nested-change" rel name
  nested_project billing "$(printf 'billing-web/\n.env')"
  nested_project billing/billing-api ".env"
  nested_project billing/billing-web
  nested_project other/billing-api
  printf 'ROOT=1\n' >"$R/projects/billing/.env"
  printf 'API=1\n' >"$R/projects/billing/billing-api/.env"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh open feat/nested-change billing billing/billing-api billing/billing-web other/billing-api --work "$w" 2>&1)"
  RC=$?
  rc_is 0
  for name in billing billing--billing-api billing--billing-web other--billing-api; do
    has "opened: feat/nested-change at $R/.work/clones/$w/$name"
  done
  has "attention: projects/billing/billing-api has no AI-WORKSPACE-PROJECT marker"
  eq "the root's own .env copied" "ROOT=1" "$(cat "$R/.work/clones/$w/billing/.env" 2>/dev/null)"
  [ ! -e "$R/.work/clones/$w/billing/billing-api" ]; check "the nested repo stays out of the root's clone" $?
  eq "the nested repo's .env in its own clone" "API=1" "$(cat "$R/.work/clones/$w/billing--billing-api/.env" 2>/dev/null)"
  eq "same last folder, two sources" "$R/projects/other/billing-api" "$(record_get "$R/.work/clones/$w/other--billing-api" source)"
  for rel in billing billing/billing-api billing/billing-web; do
    name="${rel//\//--}"
    printf 'change\n' >"$R/.work/clones/$w/$name/change.txt"
    git -C "$R/.work/clones/$w/$name" add change.txt
    git -C "$R/.work/clones/$w/$name" commit -q -m "change $rel" >/dev/null 2>&1
    gate gate "$w/$name" --test "test -f change.txt"
    rc_is 0
    has "gate: checks passed for"
    gate gate --merge "$w/$name" "$(git -C "$R/.work/clones/$w/$name" rev-parse HEAD)"
    rc_is 0
    eq "developer of projects/$rel" "$(git -C "$R/.work/clones/$w/$name" rev-parse HEAD)" "$(git -C "$R/projects/$rel" rev-parse developer)"
    [ -f "$R/projects/$rel/change.txt" ]; check "checkout of projects/$rel updated" $?
  done
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh status "$w" 2>&1)"
  has "feat/nested-change at $R/.work/clones/$w/billing--billing-api"
  eq "the root does not ignore billing-api: git sees it" "?? billing-api/" "$(git -C "$R/projects/billing" status --porcelain)"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh close "$w" 2>&1)"
  RC=$?
  rc_is 0
  has "closed: $w"
}

# --- A fix of production: judged against main by the gate, published only by /bugfix ---------------------------------

HW="2026-11-17-hotfix-login-null"
hc() { echo "$R/.work/clones/$HW/app"; }
local_sha() { git -C "$R/projects/app" rev-parse -q --verify "refs/heads/$1" 2>/dev/null || echo none; }
# A commit in the fix-main/ clone (its hooks push it).
hcommit() { # file, content
  mkdir -p "$(dirname "$(hc)/$1")"
  printf '%s\n' "$2" >"$(hc)/$1"
  git -C "$(hc)" add -A
  git -C "$(hc)" commit -q -m "fix $1" >/dev/null 2>&1
}
# The fixture, developer one commit ahead of main (unreleased work, on the remote too), and a fix-main/ clone.
hotfix_fixture() {
  fixture
  developer_ahead unreleased
  (cd "$R" && bash scripts/aiwp-cmds.sh open fix-main/login-null app --work "$HW" >/dev/null 2>&1)
}
# A fix published on main of the remote, not gone down to developer (what bugfix publish leaves before its way down).
main_fixed() { # file
  local other="$BASE/other.$CURRENT"
  rm -rf "$other"
  git clone -q -b main "$REMOTE" "$other"
  printf 'fixed\n' >"$other/$1"
  git -C "$other" add -A
  git -C "$other" commit -q -m "fix: $1"
  git -C "$other" push -q origin main
  git -C "$R/projects/app" fetch -q origin main:main
}

# AC-2 (merge), stage 5 of git-flow: a fix-main/ clone is judged against main by phase 1, and phase 2 never takes it
# in (a fix enters main only with its version and tag, bugfix publish); developer, main and the tags stay as they
# were.
test_a_fix_main_clone_is_judged_against_main_and_never_merged_by_the_gate() {
  hotfix_fixture
  local dev0 main0 sha
  dev0="$(local_sha developer)"
  main0="$(local_sha main)"
  eq "the clone starts from main" "$main0" "$(git -C "$(hc)" rev-parse HEAD)"
  hcommit fix.txt fixed
  sha="$(git -C "$(hc)" rev-parse HEAD)"
  gate gate "$HW/app" --test "test -f fix.txt && test ! -f unreleased.txt"
  rc_is 0
  has "== 1/6 base: main of projects/app (the checkout stays on developer)"
  has "merge lock: fix-main/login-null brings only its own commits into main"
  has "gate: checks passed for $sha"
  [ -f "$R/.work/clones/$HW/gate-app.md" ]; check "audit written" $?
  grep -q "Range: \`$main0..$sha\`" "$R/.work/clones/$HW/gate-app.md"; check "audit of main..fix" $?
  eq "checkout still on developer" developer "$(git -C "$R/projects/app" symbolic-ref --short HEAD)"
  eq "main untouched by phase 1" "$main0" "$(remote_sha main)"
  gate gate --merge "$HW/app" "$sha"
  rc_is 1
  has "refused: fix-main/login-null is a fix of main: it enters main only with its version and tag"
  has "bash scripts/aiwp-cmds.sh bugfix publish $HW"
  eq "remote main untouched" "$main0" "$(remote_sha main)"
  eq "remote developer untouched" "$dev0" "$(remote_sha developer)"
  eq "the fix branch stays on the remote" "$sha" "$(git -C "$REMOTE" rev-parse -q --verify refs/heads/fix-main/login-null)"
  eq "no tag" "" "$(git -C "$REMOTE" tag)"
  [ -f "$R/.work/clones/$HW/.gate-app" ]; check "the record of phase 1 stays for bugfix publish" $?
}

# AC-2 (merge lock): a fix-main/ branch that brought developer work in (a merge commit, a reset) is refused before
# anything changes; a cherry-pick of developer is refused by its content; the branch's own fix passes.
test_a_fix_main_gate_refuses_unreleased_developer_work() {
  hotfix_fixture
  local before
  git -C "$(hc)" fetch -q origin developer
  git -C "$(hc)" merge -q --no-edit FETCH_HEAD >/dev/null 2>&1
  before="$(git -C "$(hc)" rev-parse HEAD)"
  gate gate "$HW/app" --test true
  rc_is 1
  has "refused: fix-main/login-null carries 1 commit(s) of developer that main does not have"
  has "nothing changed"
  eq "the gate changed nothing in the clone" "$before" "$(git -C "$(hc)" rev-parse HEAD)"
  [ ! -f "$R/.work/clones/$HW/.gate-app" ]; check "no record" $?
  git -C "$(hc)" reset -q --hard origin/main
  git -C "$(hc)" fetch -q origin developer
  git -C "$(hc)" reset -q --soft FETCH_HEAD
  git -C "$(hc)" reset -q --hard FETCH_HEAD
  gate gate "$HW/app" --test true
  rc_is 1
  has "commit(s) of developer that main does not have"
  git -C "$(hc)" reset -q --hard origin/main
  # -x: a new commit even within the same second (onto the same parent, a plain cherry-pick can be the very commit).
  # Its content is developer's: the lock refuses it by its content (BR-5).
  git -C "$(hc)" cherry-pick -x "$(git -C "$R/projects/app" rev-parse developer)" >/dev/null 2>&1
  gate gate "$HW/app" --test "test -f unreleased.txt"
  rc_is 1
  has "by their content"
  # The branch's own fix passes.
  git -C "$(hc)" reset -q --hard origin/main
  printf 'fixed\n' >"$(hc)/hotfix.txt"
  git -C "$(hc)" add hotfix.txt
  git -C "$(hc)" commit -q -m "fix: the login null case"
  gate gate "$HW/app" --test "test -f hotfix.txt"
  rc_is 0
  has "gate: checks passed for"
}

# The merge lock: an ordinary branch of developer that merges main in carries a commit of main and is refused (the
# way down of a production fix is a fix-main-<sha>/ branch of /bugfix, never the session's).
test_an_ordinary_branch_cannot_carry_main() {
  fixture
  developer_ahead unreleased
  main_fixed fix.txt
  local rw="2026-11-17-login-null-developer" rc_dir before dev0
  dev0="$(remote_sha developer)"
  (cd "$R" && bash scripts/aiwp-cmds.sh open fix/login-null-developer app --work "$rw" >/dev/null 2>&1)
  rc_dir="$R/.work/clones/$rw/app"
  git -C "$rc_dir" fetch -q origin main
  git -C "$rc_dir" merge -q --no-edit origin/main >/dev/null 2>&1
  before="$(git -C "$rc_dir" rev-parse HEAD)"
  gate gate "$rw/app" --test "test -f fix.txt"
  rc_is 1
  has "refused: fix/login-null-developer carries"
  has "commit(s) of main that developer does not have"
  eq "the gate changed nothing in the clone" "$before" "$(git -C "$rc_dir" rev-parse HEAD)"
  eq "remote developer unchanged" "$dev0" "$(remote_sha developer)"
  [ ! -f "$R/.work/clones/$rw/.gate-app" ]; check "no record" $?
}

# The blocking of a pending hotfix is gone (A-14 of git-flow: the way down of /bugfix replaces it): a fix on main not
# yet down blocks no merge into developer, and phase 2 says the way down is pending. The old release and the hotfix
# commands are gone: production is /promote main, a fix /bugfix.
test_a_fix_on_main_not_yet_down_blocks_no_merge_into_developer() {
  fixture
  commit_in feature.txt one
  gate gate "$W/app" --test true
  rc_is 0
  local sha cmd
  sha="$(git -C "$(c)" rev-parse HEAD)"
  main_fixed fix.txt
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer of projects/app"
  hasnt_out "hotfix"
  eq "developer moved" "$sha" "$(remote_sha developer)"
  for cmd in release hotfix hotfix-tag hotfix-down; do
    gate "$cmd" app v1.1.0
    rc_is 2
    has "unknown command: $cmd"
  done
  eq "no tag" none "$(remote_tag v1.1.0)"
}

# --- The person's order: inside Claude Code, phase 2 needs a /merge typed in the session ---------------------------

# The UserPromptSubmit hook of the product, run as Claude Code runs it, for a prompt of a session.
typed() { # session id, prompt
  printf '{"session_id": "%s", "prompt": "%s"}' "$1" "$2" | python3 -I -B "$SCRIPTS/session-title.py" "$R" >/dev/null
}
in_session() { # session id (empty: unset), gate arguments...
  local id="$1"
  shift
  if [ -n "$id" ]; then
    OUT="$(cd "$R" && CLAUDECODE=1 CLAUDE_CODE_SESSION_ID="$id" bash scripts/aiwp-gate.sh "$@" 2>&1)"
  else
    OUT="$(cd "$R" && env -u CLAUDE_CODE_SESSION_ID CLAUDECODE=1 bash scripts/aiwp-gate.sh "$@" 2>&1)"
  fi
  RC=$?
}
checked() { # work, clone, file: a commit in the clone and phase 1 on it
  printf 'x\n' >"$R/.work/clones/$1/$2/$3"
  git -C "$R/.work/clones/$1/$2" add "$3"
  git -C "$R/.work/clones/$1/$2" commit -q -m "change $3" >/dev/null 2>&1
  gate gate "$1/$2" --test "test -f $3"
  rc_is 0
}

test_gate_merge_needs_the_persons_order_inside_claude_code() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" sha dev0 orders w2 w3 w4
  orders="$R/.history/merge-orders/sess-1"
  checked "$W" app one.txt
  sha="$(git -C "$(c)" rev-parse HEAD)"
  dev0="$(remote_sha developer)"
  in_session "" gate --merge "$W/app" "$sha"
  rc_is 1
  has "$refused (no CLAUDE_CODE_SESSION_ID"
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 1
  has "$refused: no /merge from this session yet"
  in_session ../sess-1 gate --merge "$W/app" "$sha"
  rc_is 1
  has "$refused (CLAUDE_CODE_SESSION_ID is not a session id)"
  typed sess-1 "please /merge it"
  typed sess-1 "/mergex"
  typed sess-2 "/merge"
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 1
  has "$refused: no /merge from this session yet"
  eq "developer unchanged while refused" "$dev0" "$(remote_sha developer)"
  [ -f "$R/.work/clones/$W/.gate-app" ]; check "the phase 1 record stays while refused" $?

  typed sess-1 "/merge"
  grep -qE "^order	[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z\$" "$orders"; check "the hook recorded the order, with no target" $?
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  eq "remote developer" "$sha" "$(remote_sha developer)"
  eq "the merge consumed the order" "merged	$W/app	$sha" "$(tail -n 1 "$orders" | cut -f 1,3,4)"

  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 1
  has "$refused: the last /merge already merged $W/app"
  w2="2026-11-18-other-change"
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/other-change app --work "$w2" >/dev/null 2>&1)
  checked "$w2" app two.txt
  sha="$(git -C "$R/.work/clones/$w2/app" rev-parse HEAD)"
  in_session sess-1 gate --merge "$w2/app" "$sha"
  rc_is 1
  has "$refused: the last /merge took in the work $W; $w2 is another work"
  typed sess-1 "<command-message>merge</command-message>\\n<command-name>/merge</command-name>\\n<command-args></command-args>"
  in_session sess-1 gate --merge "$w2/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"

  # One /merge takes in every clone of one work (the repos of one request), each once.
  nested_project web
  w3="2026-11-18-two-repos"
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/two-repos app web --work "$w3" >/dev/null 2>&1)
  checked "$w3" app three.txt
  checked "$w3" web three.txt
  typed sess-1 "/merge"
  in_session sess-1 gate --merge "$w3/app" "$(git -C "$R/.work/clones/$w3/app" rev-parse HEAD)"
  rc_is 0
  in_session sess-1 gate --merge "$w3/web" "$(git -C "$R/.work/clones/$w3/web" rev-parse HEAD)"
  rc_is 0
  has "merged: $(git -C "$R/.work/clones/$w3/web" rev-parse HEAD) into developer of projects/web"

  # The person in a terminal (no CLAUDECODE): phase 2 runs as before, with no order and none recorded.
  w4="2026-11-18-from-a-terminal"
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/from-a-terminal app --work "$w4" >/dev/null 2>&1)
  checked "$w4" app four.txt
  sha="$(git -C "$R/.work/clones/$w4/app" rev-parse HEAD)"
  gate gate --merge "$w4/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  eq "nothing recorded outside Claude Code" 0 "$(grep -c "	$sha\$" "$orders")"
}

# BR-13: a process of the session that drops CLAUDECODE is still the session's (Claude Code among the processes above
# it): its phase 2 needs the person's order, and is refused without one, with or without a session id; nothing moves.
# The same phase 2 from a terminal merges.
test_gate_merge_without_claudecode_below_claude_code_needs_the_order() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" sha dev0
  checked "$W" app one.txt
  sha="$(git -C "$(c)" rev-parse HEAD)"
  dev0="$(remote_sha developer)"
  OUT="$(cd "$R" && below_claude env -u CLAUDE_CODE_SESSION_ID bash scripts/aiwp-gate.sh gate --merge "$W/app" "$sha" 2>&1)"
  RC=$?
  rc_is 1
  has "$refused (no CLAUDE_CODE_SESSION_ID"
  OUT="$(cd "$R" && below_claude env CLAUDE_CODE_SESSION_ID=sess-1 bash scripts/aiwp-gate.sh gate --merge "$W/app" "$sha" 2>&1)"
  RC=$?
  rc_is 1
  has "$refused: no /merge from this session yet"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
  [ -f "$R/.work/clones/$W/.gate-app" ]; check "the phase 1 record stays" $?
  typed sess-1 "/merge"
  OUT="$(cd "$R" && below_claude env CLAUDE_CODE_SESSION_ID=sess-1 bash scripts/aiwp-gate.sh gate --merge "$W/app" "$sha" 2>&1)"
  RC=$?
  rc_is 0
  has "merged: $sha into developer"
}

# W-1 of 2026-12-05: nothing releases the order inside a session: a phase 2 of the session carrying the variable of
# the old release (a ! command of the person included), with CLAUDECODE or only Claude Code above it, still needs the
# person's /merge; nothing moves.
test_gate_merge_order_holds_a_session_with_the_old_release() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" sha dev0
  checked "$W" app one.txt
  sha="$(git -C "$(c)" rev-parse HEAD)"
  dev0="$(remote_sha developer)"
  OUT="$(cd "$R" && CLAUDECODE=1 CLAUDE_CODE_SESSION_ID=sess-1 GIT_GATE_OVERRIDE=human bash scripts/aiwp-gate.sh gate --merge "$W/app" "$sha" 2>&1)"
  RC=$?
  rc_is 1
  has "$refused: no /merge from this session yet"
  OUT="$(cd "$R" && below_claude env CLAUDE_CODE_SESSION_ID=sess-1 GIT_GATE_OVERRIDE=human bash scripts/aiwp-gate.sh gate --merge "$W/app" "$sha" 2>&1)"
  RC=$?
  rc_is 1
  has "$refused: no /merge from this session yet"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
  [ -f "$R/.work/clones/$W/.gate-app" ]; check "the phase 1 record stays" $?
}

# The person in a terminal: no Claude Code above, no order needed.
test_gate_merge_from_a_terminal_needs_no_order() {
  fixture
  local sha
  checked "$W" app one.txt
  sha="$(git -C "$(c)" rev-parse HEAD)"
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  [ ! -e "$R/.history/merge-orders" ]; check "no order file written from a terminal" $?
}

# BR-10 of git-flow: /merge takes no parameter, so an order typed with one never merges; an order older than its time
# limit is spent.
test_an_order_with_a_parameter_is_refused_and_an_order_expires() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" orders sha prompt
  orders="$R/.history/merge-orders/sess-1"
  checked "$W" app one.txt
  sha="$(git -C "$(c)" rev-parse HEAD)"
  for prompt in "/merge $W/app" "/merge $W" "/merge --main app" "/merge --hotfix app the login fails" "/merge the login fix" \
    "<command-name>/merge</command-name>\\n<command-args>$W</command-args>"; do
    typed sess-1 "$prompt"
    in_session sess-1 gate --merge "$W/app" "$sha"
    rc_is 1
    has "$refused: the last /merge was typed with a parameter, and /merge takes none"
  done
  eq "developer unchanged" "$(git -C "$R/projects/app" rev-parse developer)" "$(remote_sha developer)"
  # The target lines of an older hook are an order with a parameter too.
  printf 'order\t%s\twork\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$W" >>"$orders"
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 1
  has "/merge takes none"
  # An order older than 12 hours is spent.
  printf 'order\t2026-01-01T00:00:00Z\n' >>"$orders"
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 1
  has "$refused: the last /merge (2026-01-01T00:00:00Z) is older than 12 hours"
  printf 'order\tnot-a-time\n' >>"$orders"
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 1
  has "is older than 12 hours"
  typed sess-1 "/merge"
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
}

# A project, or projects/ itself, may be a link to a folder elsewhere: the plain order still merges its clone.
test_a_plain_order_holds_for_a_linked_project_or_projects_folder() {
  local sha w2=2026-11-18-linked-app
  fixture
  mv "$R/projects/app" "$BASE/linked-app.$CURRENT"
  ln -s "$BASE/linked-app.$CURRENT" "$R/projects/app"
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/linked-app app --work "$w2" >/dev/null 2>&1)
  checked "$w2" app one.txt
  sha="$(git -C "$R/.work/clones/$w2/app" rev-parse HEAD)"
  typed sess-1 "/merge"
  in_session sess-1 gate --merge "$w2/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  fixture
  mv "$R/projects" "$BASE/linked-projects.$CURRENT"
  ln -s "$BASE/linked-projects.$CURRENT" "$R/projects"
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/linked-app app --work "$w2" >/dev/null 2>&1)
  checked "$w2" app one.txt
  sha="$(git -C "$R/.work/clones/$w2/app" rev-parse HEAD)"
  typed sess-1 "/merge"
  in_session sess-1 gate --merge "$w2/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
}

test_a_plain_order_binds_to_the_first_work_it_merges() {
  fixture
  local sha
  checked "$W" app one.txt
  sha="$(git -C "$(c)" rev-parse HEAD)"
  typed sess-1 "/merge"
  grep -qE '^order	[0-9T:Z-]+$' "$R/.history/merge-orders/sess-1"; check "no target recorded" $?
  in_session sess-1 gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  # With no target, the first merge binds the order to its work.
  (cd "$R" && bash scripts/aiwp-cmds.sh open feat/other-change app --work 2026-11-18-other-change >/dev/null 2>&1)
  checked 2026-11-18-other-change app two.txt
  in_session sess-1 gate --merge 2026-11-18-other-change/app "$(git -C "$R/.work/clones/2026-11-18-other-change/app" rev-parse HEAD)"
  rc_is 1
  has "the last /merge took in the work $W; 2026-11-18-other-change is another work"
}

# R-8 of git-flow: a clone opened by an older flow (its recorded base is not the one its type gives) is refused with the
# way out, in both phases, and nothing changes.
test_a_clone_of_an_older_flow_is_refused_with_the_way_out() {
  fixture
  commit_in feature.txt one
  local head dev0
  head="$(git -C "$(c)" rev-parse HEAD)"
  dev0="$(remote_sha developer)"
  record_set "$(c)" base main
  gate gate "$W/app" --test true
  rc_is 1
  has "refused: feat/sample-change enters developer (python3 -I scripts/git-flow.py table), but this clone was opened from main by an older flow"
  has "bash scripts/aiwp-cmds.sh close $W --discard"
  eq "the clone unchanged" "$head" "$(git -C "$(c)" rev-parse HEAD)"
  record_set "$(c)" base developer
  gate gate "$W/app" --test true
  rc_is 0
  record_set "$(c)" base main
  gate gate --merge "$W/app" "$(git -C "$(c)" rev-parse HEAD)"
  rc_is 1
  has "by an older flow"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
}

# Turns the record of the clone into the one an older core wrote (aiwp.<key>, its branch under aiwp.branch), as a
# clone opened before the switch holds it: what the first read of the command adopts.
old_record() {
  local branch key value
  branch="$(git -C "$(c)" symbolic-ref --short HEAD)"
  for key in source base fix pushed; do
    value="$(record_get "$(c)" "$key")" || continue
    git -C "$(c)" config "aiwp.$key" "$value"
  done
  git -C "$(c)" config aiwp.branch "$branch"
  for key in base session kind leave scanner start source pushed fix held; do
    git -C "$(c)" config --unset "branch.$branch.$key" || true
  done
}

# BR-8 of aiwp-cmds-switch: the gate takes a clone by its record (bash scripts/aiwp-cmds.sh record): a folder of
# .work/clones/<work>/ with no record of open, a repository or not, is refused in both phases.
test_gate_refuses_a_path_open_did_not_make() {
  fixture
  git init -q -b feat/by-hand "$R/.work/clones/$W/plain"
  printf 'x\n' >"$R/.work/clones/$W/plain/x.txt"
  git -C "$R/.work/clones/$W/plain" add x.txt
  git -C "$R/.work/clones/$W/plain" commit -q -m "by hand"
  mkdir -p "$R/.work/clones/$W/folder"
  gate gate "$W/plain" --test true
  rc_is 1
  has "not a clone made by aiwp-cmds.sh open: $W/plain"
  gate gate --merge "$W/plain" "$(git -C "$R/.work/clones/$W/plain" rev-parse HEAD)"
  rc_is 1
  has "not a clone made by aiwp-cmds.sh open: $W/plain"
  gate gate "$W/folder" --test true
  rc_is 1
  has "not a clone made by aiwp-cmds.sh open: $W/folder"
  [ ! -f "$R/.work/clones/$W/.gate-plain" ]; check "no record of phase 1" $?
}

# BR-3 and BR-8 of aiwp-cmds-switch: a clone an older core opened (its record aiwp.*) is judged and merged as one the
# command opens now, its record adopted under branch.<branch>.* by the gate's first read.
test_gate_judges_a_clone_of_the_older_command() {
  fixture
  commit_in feature.txt one
  local src sha
  src="$(record_get "$(c)" source)"
  old_record
  gate gate "$W/app" --test "test -f feature.txt"
  rc_is 0
  has "gate: checks passed for"
  eq "the record adopted" "$src" "$(record_get "$(c)" source)"
  eq "its base adopted" developer "$(record_get "$(c)" base)"
  sha="$(git -C "$(c)" rev-parse HEAD)"
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "merged: $sha into developer"
  eq "remote developer" "$sha" "$(remote_sha developer)"
}

# BR-8 of aiwp-cmds-switch: phase 2 of a step of a way down reads the work of its fix from the record (fix=<work>, as
# bugfix down records it, or an older core's aiwp.fix adopted), and asks the person's /bugfix --merge of that fix.
test_a_way_down_merge_reads_its_fix_from_the_record() {
  fixture
  commit_in feature.txt one
  git -C "$(c)" branch -m feat/sample-change fix-qa-1234567/login-null
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh record "$W/app" fix=2026-11-20-login-null 2>&1)"
  RC=$?
  rc_is 0
  in_session sess-1 gate --merge "$W/app" "$(git -C "$(c)" rev-parse HEAD)"
  rc_is 1
  has "offer /bugfix --merge 2026-11-20-login-null"
  record_set "$(c)" fix 2026-11-21-login-null
  old_record
  in_session sess-1 gate --merge "$W/app" "$(git -C "$(c)" rev-parse HEAD)"
  rc_is 1
  has "offer /bugfix --merge 2026-11-21-login-null"
  eq "the fix adopted" 2026-11-21-login-null "$(record_get "$(c)" fix)"
}

# Phase 1 of a way-down clone names its next steps: prove, then bugfix down with the fix's work read from the record,
# and the gate's merge for a way-down clone an older core opened.
test_a_way_down_check_names_the_fix_of_the_record() {
  fixture
  commit_in feature.txt one
  git -C "$REMOTE" branch qa developer
  git -C "$(c)" branch -m feat/sample-change "fix-qa-$(git -C "$REMOTE" rev-parse --short=7 qa)/login-null"
  OUT="$(cd "$R" && bash scripts/aiwp-cmds.sh record "$W/app" fix=2026-11-20-login-null 2>&1)"
  RC=$?
  rc_is 0
  gate gate "$W/app" --test true
  rc_is 0
  has "then bash scripts/aiwp-cmds.sh bugfix down 2026-11-20-login-null"
  has "(a way-down clone an older core opened: bash scripts/aiwp-cmds.sh gate --merge $W/app "
}

# E-2 of git-flow: one operation at a time per repository. A phase 2 while another operation holds the lock of the
# repository is refused, naming it, and changes nothing; a lock whose process is gone is taken over, and said; the
# log of the merge has a line per step.
test_one_operation_at_a_time_per_repository() {
  fixture
  commit_in feature.txt one
  gate gate "$W/app" --test true
  rc_is 0
  local sha dev0 holder lock="$R/.work/merges/app/.lock"
  sha="$(git -C "$(c)" rev-parse HEAD)"
  dev0="$(remote_sha developer)"
  sleep 60 &
  holder=$!
  mkdir -p "$lock"
  printf 'pid=%s session=other operation=merge into developer branch=feat/other since=2026-12-05T10:00:00Z\n' "$holder" >"$lock/owner"
  gate gate --merge "$W/app" "$sha"
  rc_is 1
  has "refused: another operation is writing a base of this repository: pid=$holder session=other operation=merge into developer branch=feat/other"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
  eq "the other lock stays" "pid=$holder" "$(cut -d' ' -f1 "$lock/owner")"
  kill "$holder" 2>/dev/null
  wait "$holder" 2>/dev/null
  gate gate --merge "$W/app" "$sha"
  rc_is 0
  has "attention: took over the lock of a gone operation (pid=$holder"
  has "merged: $sha into developer"
  has "closing check: passed"
  [ ! -e "$lock" ]; check "the lock is freed at the end" $?
  eq "a line per step" "phase1 done;phase2 started;merged done;recorded done;deleted done;close passed;" \
    "$(awk -F '\t' '{ printf "%s %s;", $2, $3 }' "$R/.work/merges/app/feat_sample-change.log")"
}

# E-2 of git-flow (W-3 of the qa): the takeover of a gone operation's lock is atomic. Several operations that find
# the same gone lock at once: exactly one of them holds the lock, in every round.
test_the_takeover_of_a_gone_lock_has_one_winner() {
  fixture
  local lock="$R/.work/merges/app/.lock" go="$BASE/go.$CURRENT" held="$BASE/held.$CURRENT" round n gone
  for round in 1 2 3 4 5 6 7 8 9 10; do
    sh -c 'exit 0' &
    gone=$!
    wait "$gone"
    rm -rf "$lock" "$held" "$go"
    mkdir -p "$lock" "$held"
    printf 'pid=%s session=gone operation=merge into developer branch=feat/gone since=2026-12-05T10:00:00Z\n' "$gone" >"$lock/owner"
    for n in 1 2 3 4 5 6 7 8; do
      # shellcheck disable=SC2016  # expanded by the taker
      bash -c '. "$1/scripts/lib/flow-lock.sh"; while [ ! -e "$2" ]; do :; done
        if flow_lock "$1" "$1/projects/app" "merge into developer" "feat/taker-$4" >/dev/null 2>&1; then
          : >"$3/$4"; sleep 1; flow_unlock
        fi' _ "$R" "$go" "$held" "$n" &
    done
    sleep 0.3
    : >"$go"
    wait
    eq "round $round: one taker holds the lock" 1 "$(find "$held" -type f | wc -l | tr -d ' ')"
    [ ! -e "$lock" ]; check "round $round: the lock is freed by its holder" $?
  done
}

# --- One /merge covers the session's ready clones (the cover lines the hook writes with the order) -----------------

# Opens <work> on <repo>s with branch feat/<work without its date>, owned by session $1 (the session of its record, as
# an open run from that session writes it).
owned_open() { # session, work, repo...
  local id="$1" work="$2" repo
  shift 2
  (cd "$R" && bash scripts/aiwp-cmds.sh open "feat/${work#????-??-??-}" "$@" --work "$work" >/dev/null 2>&1)
  for repo in "$@"; do record_set "$R/.work/clones/$work/${repo//\//--}" session "$id"; done
}
cover_head() { git -C "$R/.work/clones/$1" rev-parse HEAD; }

# AC-1: a session owning three clones of three works, each a commit ahead: the hook writes one order and three cover
# lines in one append, and each phase 2 passes in turn.
test_one_order_covers_the_ready_clones_of_every_work() {
  fixture
  local orders="$R/.history/merge-orders/sess-1" w1=2026-12-13-billing-one w2=2026-12-13-billing-two \
    w3=2026-12-13-billing-three clone
  nested_project web
  nested_project api
  owned_open sess-1 "$w1" app
  owned_open sess-1 "$w2" web
  owned_open sess-1 "$w3" api
  checked "$w1" app one.txt
  checked "$w2" web two.txt
  checked "$w3" api three.txt
  typed sess-1 "/merge"
  # The cover lines come sorted by work and clone: one, three, two.
  eq "an order and its three cover lines" "order;cover	$w1/app	$(cover_head "$w1/app");cover	$w3/api	$(cover_head "$w3/api");cover	$w2/web	$(cover_head "$w2/web");" \
    "$(awk -F '\t' '{ printf "%s;", ($1 == "order") ? $1 : $0 }' "$orders")"
  for clone in "$w1/app" "$w2/web" "$w3/api"; do
    in_session sess-1 gate --merge "$clone" "$(cover_head "$clone")"
    rc_is 0
    has "merged: $(cover_head "$clone") into developer"
  done
  eq "three merges under the one order" 3 "$(grep -c '^merged	' "$orders")"
}

# AC-2: a clone of another session, a work opened after the order and a clone with no commit ahead when the order was
# typed are refused as not covered, naming the clone; no destination moves.
test_a_clone_the_order_does_not_cover_is_refused() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" dev0 w1=2026-12-13-billing-one \
    other=2026-12-13-billing-other idle=2026-12-13-billing-idle later=2026-12-13-billing-later clone
  owned_open sess-1 "$w1" app
  owned_open sess-2 "$other" app
  owned_open sess-1 "$idle" app
  checked "$w1" app one.txt
  checked "$other" app two.txt
  typed sess-1 "/merge"
  eq "only the ready clone of the session is covered" "cover	$w1/app" "$(grep '^cover' "$R/.history/merge-orders/sess-1" | cut -f 1,2)"
  owned_open sess-1 "$later" app
  checked "$idle" app three.txt
  checked "$later" app four.txt
  dev0="$(remote_sha developer)"
  for clone in "$other/app" "$idle/app" "$later/app"; do
    in_session sess-1 gate --merge "$clone" "$(cover_head "$clone")"
    rc_is 1
    has "$refused: $clone is not covered by the last /merge"
    has "needs a new /merge from the person"
  done
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
  # A clone of another session taken over after the order (opened again by this session) is not covered either.
  owned_open sess-1 "$other" app
  in_session sess-1 gate --merge "$other/app" "$(cover_head "$other/app")"
  rc_is 1
  has "$other/app is not covered by the last /merge"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
}

# BR-4: only the session's last order counts. A clone covered by an earlier /merge, taken over by another session
# before the next /merge (so the last order lists no cover line of it), is refused as not covered, even once the
# session owns it again; no destination moves.
test_a_clone_covered_only_by_an_earlier_order_is_refused() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" orders dev0 \
    w1=2026-12-13-billing-one w2=2026-12-13-billing-two
  orders="$R/.history/merge-orders/sess-1"
  owned_open sess-1 "$w1" app
  owned_open sess-1 "$w2" app
  checked "$w1" app one.txt
  checked "$w2" app two.txt
  typed sess-1 "/merge"
  eq "the first order covers both clones" "cover	$w1/app;cover	$w2/app;" \
    "$(awk -F '\t' '$1 == "cover" { printf "%s\t%s;", $1, $2 }' "$orders")"
  record_set "$R/.work/clones/$w1/app" session sess-2
  typed sess-1 "/merge"
  eq "the last order covers only the clone the session still owns" "cover	$w2/app;" \
    "$(awk -F '\t' '$1 == "order" { last = "" } $1 == "cover" { last = last $1 "\t" $2 ";" } END { print last }' "$orders")"
  record_set "$R/.work/clones/$w1/app" session sess-1
  dev0="$(remote_sha developer)"
  in_session sess-1 gate --merge "$w1/app" "$(cover_head "$w1/app")"
  rc_is 1
  has "$refused: $w1/app is not covered by the last /merge"
  has "needs a new /merge from the person"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
  in_session sess-1 gate --merge "$w2/app" "$(cover_head "$w2/app")"
  rc_is 0
  has "merged: $(cover_head "$w2/app") into developer"
}

# BR-6: an order with cover lines expires after 12 hours like any other: its covered clone is refused as older than 12
# hours; no destination moves.
test_an_order_with_cover_lines_expires() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" orders dev0 \
    w1=2026-12-13-billing-one
  orders="$R/.history/merge-orders/sess-1"
  owned_open sess-1 "$w1" app
  checked "$w1" app one.txt
  mkdir -p "${orders%/*}"
  printf 'order\t2026-01-01T00:00:00Z\ncover\t%s\t%s\n' "$w1/app" "$(cover_head "$w1/app")" >>"$orders"
  dev0="$(remote_sha developer)"
  in_session sess-1 gate --merge "$w1/app" "$(cover_head "$w1/app")"
  rc_is 1
  has "$refused: the last /merge (2026-01-01T00:00:00Z) is older than 12 hours"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
}

# AC-3: a clone already merged under the order is refused as already merged; the resumption of that same merge (the
# destination already at its sha) goes on, also after the order ended.
test_a_covered_clone_merges_once_and_its_merge_resumes() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" sha w1=2026-12-13-billing-one
  owned_open sess-1 "$w1" app
  checked "$w1" app one.txt
  sha="$(cover_head "$w1/app")"
  typed sess-1 "/merge"
  : >"$R/projects/app/.git/index.lock"
  in_session sess-1 gate --merge "$w1/app" "$sha"
  rc_is 1
  has "merged: $sha into developer"
  in_session sess-1 gate --end-order
  rc_is 0
  rm -f "$R/projects/app/.git/index.lock"
  in_session sess-1 gate --merge "$w1/app" "$sha"
  rc_is 0
  has "resumed: developer of the remote is already at $sha"
  has "closing check: passed"
  eq "the merge recorded once" 1 "$(grep -c "^merged	.*	$w1/app	$sha\$" "$R/.history/merge-orders/sess-1")"
  in_session sess-1 gate --merge "$w1/app" "$sha"
  rc_is 1
  has "$refused: the last /merge already merged $w1/app"
}

# AC-4 and BR-6: gate --end-order ends the last order: a covered clone not merged yet is refused and asks for a new
# /merge; it is idempotent, never creates a file, and outside a session changes nothing; a new /merge covers again.
test_an_ended_order_takes_no_more_clones() {
  fixture
  local refused="refused: the merge happens only when the person types /merge in this session" orders dev0 \
    w1=2026-12-13-billing-one
  orders="$R/.history/merge-orders/sess-1"
  in_session sess-1 gate --end-order
  rc_is 0
  has "no /merge from this session: no order to end"
  [ ! -e "$orders" ]; check "no order file created" $?
  in_session "" gate --end-order
  rc_is 0
  has "no /merge order to end"
  in_session ../x gate --end-order
  rc_is 1
  owned_open sess-1 "$w1" app
  checked "$w1" app one.txt
  typed sess-1 "/merge"
  in_session sess-1 gate --end-order
  rc_is 0
  has "ended: the last /merge of this session"
  in_session sess-1 gate --end-order
  rc_is 0
  has "ended already"
  eq "one ended line" 1 "$(grep -c '^ended	' "$orders")"
  dev0="$(remote_sha developer)"
  in_session sess-1 gate --merge "$w1/app" "$(cover_head "$w1/app")"
  rc_is 1
  has "$refused: the last /merge was ended (gate --end-order); a merge now needs a new /merge from the person"
  eq "developer unchanged" "$dev0" "$(remote_sha developer)"
  typed sess-1 "/merge"
  in_session sess-1 gate --merge "$w1/app" "$(cover_head "$w1/app")"
  rc_is 0
  has "merged: $(cover_head "$w1/app") into developer"
}

# AC-5 and BR-5: an order with no cover line (an older hook, a listing that failed) keeps the rule before them: it
# binds to the first work it merges, each clone once; an ended one is refused too.
test_an_order_with_no_cover_line_binds_to_the_first_work() {
  fixture
  local orders w1=2026-12-13-billing-one w2=2026-12-13-billing-two
  orders="$R/.history/merge-orders/sess-1"
  owned_open sess-1 "$w1" app
  owned_open sess-1 "$w2" app
  checked "$w1" app one.txt
  mkdir -p "${orders%/*}"
  printf 'order\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$orders"
  in_session sess-1 gate --merge "$w1/app" "$(cover_head "$w1/app")"
  rc_is 0
  checked "$w2" app two.txt
  in_session sess-1 gate --merge "$w2/app" "$(cover_head "$w2/app")"
  rc_is 1
  has "the last /merge took in the work $w1; $w2 is another work"
  printf 'order\t%s\nended\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$orders"
  in_session sess-1 gate --merge "$w2/app" "$(cover_head "$w2/app")"
  rc_is 1
  has "the last /merge was ended"
}

# AC-7: two covered works of the same repository: after the first enters, the second's phase 2 with its old sha is
# refused as moved after phase 1; phase 1 again (which merges the destination in, a new sha) and it enters under the
# same order: the cover line names the clone, its sha is a record only.
test_two_covered_works_of_one_repository_enter_in_turn() {
  fixture
  local w1=2026-12-13-billing-one w2=2026-12-13-billing-two old
  owned_open sess-1 "$w1" app
  owned_open sess-1 "$w2" app
  checked "$w1" app one.txt
  checked "$w2" app two.txt
  old="$(cover_head "$w2/app")"
  typed sess-1 "/merge"
  in_session sess-1 gate --merge "$w1/app" "$(cover_head "$w1/app")"
  rc_is 0
  in_session sess-1 gate --merge "$w2/app" "$old"
  rc_is 1
  has "moved after phase 1"
  gate gate "$w2/app" --test "test -f two.txt"
  rc_is 0
  [ "$(cover_head "$w2/app")" != "$old" ]; check "phase 1 again made a new sha" $?
  in_session sess-1 gate --merge "$w2/app" "$(cover_head "$w2/app")"
  rc_is 0
  has "merged: $(cover_head "$w2/app") into developer"
}

test_usage() {
  fixture
  gate --help
  rc_is 0
  has "gate --merge <work>/<clone> <sha>"
  has "gate --end-order"
  has "checkpoint <repo>"
  hasnt_out "release <repo>"
  hasnt_out "hotfix"
  has "bugfix publish <work>"
  gate bring onlyone
  rc_is 2
  gate developer app --bogus
  rc_is 2
  gate gate
  rc_is 2
  gate gate --merge "$W/app"
  rc_is 2
  gate gate --end-order now
  rc_is 2
  gate nope
  rc_is 2
}

only=""
[ "${1:-}" != "--only" ] || only="${2:-}"
tests="$(declare -F | awk '{print $3}' | grep '^test_')"
[ -z "$only" ] || tests="$only"
for t in $tests; do
  CURRENT="$t"
  "$t"
  COUNT=$((COUNT + 1))
done
if [ "$FAILED" -eq 0 ]; then echo "ok: $COUNT tests"; else echo "failed: $FAILED checks"; exit 1; fi

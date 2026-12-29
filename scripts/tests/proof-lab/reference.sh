#!/usr/bin/env bash
# The reference request of the proof lab (request-speed BR-2): a small fixed request, run end to end by a headless
# Claude Code session in a throwaway copy of this repository whose only remote is a local bare repository, so the time
# and the cost of the request flow are compared on the same input before and after a change. It writes the record under
# tmp/proof-lab/ref-<timestamp>/ of this repository (git-ignored) and the lab (the bare repository and the copy) in a
# temporary folder outside it; Claude Code writes the transcripts of the sessions in the user's config folder. It reads
# this repository and never commits, pushes or changes a branch in it.
set -uo pipefail

usage() {
  cat <<'USAGE'
Usage: bash scripts/tests/proof-lab/reference.sh [options] [--help]

Runs the reference request (scripts/tests/proof-lab/reference/status-no-fetch.md) end to end, headless, in a throwaway
copy of this repository, and records its time and cost in tmp/proof-lab/ref-<timestamp>/run.json. The steps:
  1. the lab, <lab>/ref-<timestamp>/: remote.git, a bare repository whose developer is the commit under test (--ref,
     default HEAD: what is not committed here is not part of it), with the main, qa and tags this repository knows
     of its origin (its tracking refs: no network), and claude-cli-agents-workspace/, a clone of it on developer.
     <lab> is $PROOF_LAB_DIR, else ${TMPDIR:-/tmp}/caw-proof-lab: never inside this repository or a work clone,
     where the session would read the CLAUDE.md of the folders above the copy and not the copy's own (the
     claudeMdExcludes of .claude/settings.json), and where the git facade of a session refuses a developer branch;
     refused when a folder above the lab holds a CLAUDE.md or the copy's own is excluded;
  2. the reference request committed on developer and pushed to the bare repository: on a tree with the index of
     maintainers/, into maintainers/requests/to-do/ with its entry (workspace/scripts/index.py add request, ready
     true); on an older tree, into maintainers/requests/ with its README row (Status pending); refused when the tree
     under test already holds what the request asks for;
  3. the questions of the session start answered in the copy: the language (english, .claude/settings.local.json),
     the question format (root, .claude/ask-question-format.local), the pilot mode (auto,
     .claude/pilot-mode.local.md); then the start hooks are run by hand to check they ask nothing;
  4. the only remote of the copy is the bare repository, or nothing runs;
  5. claude -p "/caw-request status-no-fetch.md" with the copy as the current folder;
  6. the work clone the session opened, found under the copy's .work/clones/: exactly one, its only remote checked too;
  7. claude -p "/caw-merge" in the same session (--resume);
  8. the outcome read from the bare repository, the record run.json, then the lab deleted (the record stays).
Each session runs with no permission prompt: --permission-mode, and the prompts that mode still shows (an ask rule of
.claude/settings.json such as the push of developer by /caw-merge, an ask of the root guard) are answered allow by
scripts/tests/proof-lab/reference/approve.py (--permission-prompt-tool), which records each one; the deny rules and the
hooks of the copy still hold. One instruction is added to its system prompt: nobody answers, so wherever the
procedure would ask the owner, take the recommended option and go on. Its environment loses the variables of the
session that started this script, git over ssh is turned off (GIT_SSH_COMMAND) and gh gets an empty config folder,
so nothing of it reaches the real remote.

Options:
  --dry-run               print every step and command; build nothing, run nothing
  --smoke                 steps 1 to 4, then two cheap headless prompts in the copy instead of steps 5 to 7 (a git
                          status and a dry-run push of developer, then the same session resumed): it proves that
                          the copy, its hooks and the answers of step 3 start cleanly, that the approver answers
                          the push prompt, and that a session resumes as step 7 needs
  --keep                  keep the lab; without it the lab is deleted at the end of a run that finished (a run that
                          failed keeps it, to be read); the record always stays
  --ref <rev>             the commit under test, a revision of this repository (default: HEAD)
  --model <model>         the model of the sessions (default: claude-opus-5-5, the one the two skills name)
  --smoke-model <model>   the model of the smoke prompt (default: haiku)
  --permission-mode <m>   the permission mode of the sessions (default: bypassPermissions)
  --merge-session <how>   resume (default): /caw-merge in the session of /caw-request; clone: a new session started
                          in the work clone
  --request-timeout <s>   seconds for /caw-request (default: 3600)
  --merge-timeout <s>     seconds for /caw-merge (default: 5400)
  --max-budget-usd <n>    the spending limit of each session (claude --max-budget-usd; default: none)

run.json: the mode, the commit under test, the options, and per session (steps): the session id, start, end, the
seconds it took, the exit code (124: out of time), the cost, duration and turns of claude's JSON output (reported;
kept whole in <step>.json, its stderr in <step>.stderr.log), the step's own cost and API time (cost_usd, api_ms: a
resumed session reports them summed over the session, so the step before is subtracted), the prompts the approver
answered and the folder of its transcripts; then the outcome read from the bare repository (developer moved, the
request merged: in maintainers/requests/dev/ on a tree with the index, qa/ on an older one; the work clone) and the
totals.

Exit codes: 0 the run finished (full: the request is merged into developer of the bare repository; smoke: the prompt
answered and left the copy clean; --dry-run); 1 a step failed or ran out of time, or the request was not merged;
2 usage error.

Examples:
  bash scripts/tests/proof-lab/reference.sh --dry-run
  bash scripts/tests/proof-lab/reference.sh --smoke --keep
  bash scripts/tests/proof-lab/reference.sh --keep --max-budget-usd 40
USAGE
}

die() {
  printf 'error: %s\n' "$2" >&2
  exit "$1"
}

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
clone_name="claude-cli-agents-workspace"
request_name="status-no-fetch.md"
request_src="$here/reference/$request_name"
request_indexed_src="$here/reference/${request_name%.md}.indexed.md"
approver="$here/reference/approve.py"
# shellcheck disable=SC2016 # backticks of Markdown, never expanded
request_note='The reference request of the proof lab (`scripts/tests/proof-lab/reference.sh`): `status --no-fetch` in'
# shellcheck disable=SC2016 # backticks of Markdown, never expanded
request_note+=' the work branch component (`components/scripts/workbranch/`), one test, one line of its help (effort'
# shellcheck disable=SC2016 # backticks of Markdown, never expanded
request_note+=' medium)'
# What the request asks for: found in the tree under test, the request would have nothing to do.
marker='--no-fetch'
marker_file='components/scripts/workbranch/workbranch.py'
# The variables of the Claude Code session that started this script: the headless session is a session of its own.
session_vars=(CLAUDECODE CLAUDE_CODE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_CODE_SESSION_ATTENDED
  CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_CHILD_NOTES_DIR
  CLAUDE_CODE_STARTER_READS_FOLDER_SETTINGS CLAUDE_CODE_EXECPATH CLAUDE_CODE_PLUGIN_DIRS CLAUDE_PID CLAUDE_EFFORT
  CLAUDE_PROJECT_DIR CLAUDE_ENV_FILE AI_AGENT GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN)
unattended="Unattended reference run (scripts/tests/proof-lab/reference.sh): this repository is a throwaway copy whose \
only remote is a local bare repository, and the owner is not present: nobody answers a question. Wherever the \
procedure would ask the owner something or stop for the owner's decision (AskUserQuestion, a confirmation, a warnings \
board, a choice between options), do not ask and do not stop: take the recommended option (for a warning with no \
recommendation: accept), say in one line what was decided, and go on to the end of the procedure. A hard rule still \
refuses. Never call AskUserQuestion."
smoke_prompt="Smoke test of a headless session. Do exactly this and nothing else. 1. Run these two Bash commands at \
the repository root, each once and alone in its call: git status --short --branch ; then: git push --dry-run origin \
developer 2. Reply with five lines and nothing else: 'status: <ran, and what git printed | refused, by what and \
why>'; 'push-dry-run: <ran, and what git printed | refused, by what and why>'; 'claude-md: <the first heading of the \
project CLAUDE.md in your context, or none>'; 'pilot: <the pilot mode your instructions give, or none>'; 'questions: \
<each question your start instructions tell you to ask the person before anything else, or none>'."

dry=0
smoke=0
keep=0
ref="HEAD"
model="claude-opus-5-5"
smoke_model="haiku"
perm_mode="bypassPermissions"
merge_session="resume"
request_timeout=3600
merge_timeout=5400
budget=""

# The value of an option, or a usage error when it is missing.
value_of() {
  [ $# -ge 2 ] && [ -n "$2" ] || die 2 "$1 needs a value (--help)"
  printf '%s' "$2"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --help | -h) usage; exit 0 ;;
    --dry-run) dry=1 ;;
    --smoke) smoke=1 ;;
    --keep) keep=1 ;;
    --ref) ref="$(value_of "$@")" || exit 2; shift ;;
    --model) model="$(value_of "$@")" || exit 2; shift ;;
    --smoke-model) smoke_model="$(value_of "$@")" || exit 2; shift ;;
    --permission-mode) perm_mode="$(value_of "$@")" || exit 2; shift ;;
    --merge-session) merge_session="$(value_of "$@")" || exit 2; shift ;;
    --request-timeout) request_timeout="$(value_of "$@")" || exit 2; shift ;;
    --merge-timeout) merge_timeout="$(value_of "$@")" || exit 2; shift ;;
    --max-budget-usd) budget="$(value_of "$@")" || exit 2; shift ;;
    *) die 2 "unknown option: $1 (--help)" ;;
  esac
  shift
done
case "$merge_session" in resume | clone) ;; *) die 2 "--merge-session takes resume or clone" ;; esac
case "$request_timeout$merge_timeout" in *[!0-9]* | "") die 2 "a timeout is a number of seconds" ;; esac
case "$budget" in *[!0-9.]*) die 2 "--max-budget-usd takes a number" ;; esac

stamp="$(date +%Y%m%d-%H%M%S)"
ref_dir="$repo/tmp/proof-lab/ref-$stamp"
lab_base="${PROOF_LAB_DIR:-${TMPDIR:-/tmp}/caw-proof-lab}"
lab_dir="${lab_base%/}/ref-$stamp"
bare="$lab_dir/remote.git"
copy="$lab_dir/$clone_name"
step_no=0

step() {
  step_no=$((step_no + 1))
  printf '\n== %s. %s\n' "$step_no" "$1"
}

note() {
  printf '   %s\n' "$*"
}

# Prints a command, quoted so it can be pasted.
show() {
  printf '   $'
  printf ' %q' "$@"
  printf '\n'
}

# Prints a command and, outside --dry-run, runs it.
run() {
  show "$@"
  [ "$dry" -eq 1 ] || "$@"
}

# Records a fact of the run for run.json (key, value), one per line, the last one of a key wins.
meta() {
  [ "$dry" -eq 1 ] || printf '%s\t%s\n' "$1" "$2" >>"$ref_dir/meta.tsv"
}

now_iso() {
  date -u +%Y-%m-%dT%H:%M:%SZ
}

new_uuid() {
  python3 -I -c 'import uuid; print(uuid.uuid4())'
}

# Writes run.json from the facts (meta.tsv), the sessions (steps.tsv) and the JSON output of each one.
write_record() {
  [ "$dry" -eq 0 ] || return 0
  python3 -I - "$ref_dir" <<'PY' || echo "attention: run.json was not written" >&2
import glob
import json
import os
import re
import sys

REF = sys.argv[1]
STEP_FIELDS = ("name", "session_id", "cwd", "start", "end", "wall_seconds", "exit_code", "timeout_seconds", "model")
NUMBERS = ("wall_seconds", "exit_code", "timeout_seconds")


def lines_of(name):
    """Return the lines of a file of the run folder, or none when it is missing."""
    try:
        with open(os.path.join(REF, name), encoding="utf-8") as handle:
            return handle.read().splitlines()
    except OSError:
        return []


def facts():
    """Return the facts of meta.tsv as a dict, the last value of a key winning."""
    found = {}
    for line in lines_of("meta.tsv"):
        key, _, value = line.partition("\t")
        found[key] = value
    return found


def result_of(name):
    """Return the result object of claude's JSON output of a step (the last result of a list), or None."""
    try:
        with open(os.path.join(REF, name + ".json"), encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    if isinstance(data, list):
        results = [item for item in data if isinstance(item, dict) and item.get("type") == "result"]
        data = results[-1] if results else None
    return data if isinstance(data, dict) else None


def transcripts_of(cwd, session_ids):
    """Return where Claude Code keeps the transcripts of a session started in cwd: the folder that holds
    <session id>.jsonl when one does, else the folder its name rule gives (every other character than a letter or
    a digit becomes a hyphen)."""
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    projects = os.path.join(config, "projects")
    for session_id in session_ids:
        if not session_id:
            continue
        found = glob.glob(os.path.join(glob.escape(projects), "*", session_id + ".jsonl"))
        if found:
            return {"folder": os.path.dirname(found[0]), "transcript": found[0], "found": True}
    guess = os.path.join(projects, re.sub(r"[^A-Za-z0-9]", "-", cwd))
    return {"folder": guess, "transcript": None, "found": False}


def step_of(line):
    """Return the record of one session: what the script measured, then what claude reported."""
    step = dict(zip(STEP_FIELDS, line.split("\t")))
    for key in NUMBERS:
        try:
            step[key] = int(step[key])
        except (KeyError, ValueError):
            step[key] = None
    step["timed_out"] = step["exit_code"] == 124
    step["output"] = step["name"] + ".json"
    step["stderr"] = step["name"] + ".stderr.log"
    result = result_of(step["name"])
    step["reported"] = None
    reported_id = None
    if result is not None:
        reported_id = result.get("session_id")
        step["reported"] = {
            key: result.get(key)
            for key in (
                "session_id", "subtype", "is_error", "total_cost_usd", "duration_ms", "duration_api_ms", "num_turns",
                "usage", "modelUsage", "permission_denials",
            )
        }
    step["transcripts"] = transcripts_of(step["cwd"], (reported_id, step["session_id"]))
    step["prompts_answered"] = prompts_of(step["name"])
    return step


def prompts_of(name):
    """Return the permission prompts the approver answered in a step: the tool, its command and the answer."""
    found = []
    for line in lines_of(name + ".approvals.jsonl"):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        tool_input = entry.get("input") if isinstance(entry.get("input"), dict) else {}
        found.append({"tool": entry.get("tool"), "command": tool_input.get("command"), "answer": entry.get("answer")})
    return found


def own_numbers(steps):
    """Give each step its own cost and API time. A resumed session reports total_cost_usd and duration_api_ms summed
    over the whole session (its duration_ms and num_turns are the call's own), so a step that resumes one gets the
    difference from the step before it in that session."""
    before = {}
    for step in steps:
        reported = step["reported"] or {}
        session = reported.get("session_id") or step["session_id"]
        step["resumed"] = session in before
        for own, key in (("cost_usd", "total_cost_usd"), ("api_ms", "duration_api_ms")):
            value = reported.get(key)
            if not isinstance(value, (int, float)):
                step[own] = None
                continue
            step[own] = round(value - before.get(session, {}).get(key, 0), 6)
            before.setdefault(session, {})[key] = value
        before.setdefault(session, {})


def total(steps, key, reported):
    """Return the sum of a number over the sessions, None when no session has it."""
    values = [(step["reported"] or {}).get(key) if reported else step.get(key) for step in steps]
    values = [value for value in values if isinstance(value, (int, float))]
    return round(sum(values), 6) if values else None


def main():
    """Write run.json."""
    meta = facts()
    steps = [step_of(line) for line in lines_of("steps.tsv") if line.strip()]
    own_numbers(steps)
    flag = {"yes": True, "no": False}
    record = {
        "runner": "scripts/tests/proof-lab/reference.sh",
        "mode": meta.get("mode"),
        "request": meta.get("request"),
        "started": meta.get("started"),
        "ended": meta.get("ended"),
        "claude_version": meta.get("claude_version"),
        "source": {
            "ref": meta.get("source_ref"),
            "commit": meta.get("source_commit"),
            "branch": meta.get("source_branch"),
            "uncommitted_files": meta.get("source_uncommitted"),
        },
        "lab": {
            "folder": meta.get("lab"),
            "remote": meta.get("remote"),
            "copy": meta.get("copy"),
            "kept": flag.get(meta.get("kept")),
        },
        "options": {
            key: meta.get(key)
            for key in (
                "model", "smoke_model", "permission_mode", "merge_session", "request_timeout", "merge_timeout",
                "max_budget_usd",
            )
        },
        "steps": steps,
        "outcome": {
            "status": meta.get("status"),
            "work_clone": meta.get("work_clone"),
            "work_branch": meta.get("work_branch"),
            "developer_before": meta.get("developer_before"),
            "developer_after": meta.get("developer_after"),
            "request_in_qa": flag.get(meta.get("request_in_qa")),
            "merged": flag.get(meta.get("merged")),
            "copy_clean": flag.get(meta.get("copy_clean")),
        },
        "totals": {
            "wall_seconds": total(steps, "wall_seconds", False),
            "cost_usd": total(steps, "cost_usd", False),
            "duration_ms": total(steps, "duration_ms", True),
            "api_ms": total(steps, "api_ms", False),
            "num_turns": total(steps, "num_turns", True),
        },
    }
    path = os.path.join(REF, "run.json")
    with open(path + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    os.replace(path + ".tmp", path)


main()
PY
}

# Adds the row of the reference request, Status pending, to the first pending table of the requests README that has
# the columns Request and Status (the tables scripts/caw-work.sh start reads).
add_readme_row() {
  python3 -I - "$1" "$request_name" "$request_note" <<'PY'
import sys

path, name, note = sys.argv[1:4]


def cells(line):
    """Return the cells of a table row, or None for a line that is not one."""
    text = line.strip()
    if len(text) < 2 or not text.startswith("|") or not text.endswith("|"):
        return None
    return [cell.strip() for cell in text[1:-1].split("|")]


def main():
    """Insert the row after the last row of the table, or exit 1 saying why not."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().split("\n")
    pending = False
    header = None
    for index, line in enumerate(lines):
        if line.startswith("## "):
            pending = line.rstrip() == "## Pending"
            header = None
            continue
        row = cells(line)
        if not pending or row is None:
            header = None
            continue
        if header is None:
            header = row
        if "Request" in header and "Status" in header:
            end = index
            while end + 1 < len(lines) and cells(lines[end + 1]) is not None:
                end += 1
            values = {"Request": "`" + name + "`", "Status": "pending", "Round": "1"}
            filled = [values.get(column, note) for column in header]
            lines.insert(end + 1, "| " + " | ".join(filled) + " |")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(lines))
            return 0
    print('no table with the columns Request and Status in the section "Pending" of ' + path)
    return 1


sys.exit(main())
PY
}

# Returns 1, naming the pattern, when the claudeMdExcludes of the copy's settings exclude the copy's own CLAUDE.md.
own_claude_md_read() {
  python3 -I - "$1" <<'PY'
import fnmatch
import json
import os
import sys

copy = sys.argv[1]
try:
    with open(os.path.join(copy, ".claude", "settings.json"), encoding="utf-8") as handle:
        patterns = json.load(handle).get("claudeMdExcludes") or []
except (OSError, ValueError, AttributeError):
    patterns = []
target = os.path.join(os.path.realpath(copy), "CLAUDE.md")
for pattern in patterns:
    if isinstance(pattern, str) and fnmatch.fnmatchcase(target, pattern):
        print(f"claudeMdExcludes {pattern} matches {target}")
        sys.exit(1)
PY
}

# Refuses to go on unless the only remote of a repository is the bare repository of the lab, for fetch and for push.
only_remote_is_lab() {
  local repo_dir="$1" remotes url push
  remotes="$(git -C "$repo_dir" remote)" || die 1 "$repo_dir: not a git repository"
  [ "$remotes" = "origin" ] ||
    die 1 "$repo_dir: its remotes are not origin alone: $(printf '%s' "$remotes" | tr '\n' ' ')"
  url="$(git -C "$repo_dir" remote get-url --all origin)"
  push="$(git -C "$repo_dir" remote get-url --push --all origin)"
  [ "$url" = "$bare" ] || die 1 "$repo_dir: origin fetches from $url, not from the bare repository of the lab"
  [ "$push" = "$bare" ] || die 1 "$repo_dir: origin pushes to $push, not to the bare repository of the lab"
  [ -z "$(git --git-dir="$bare" remote)" ] || die 1 "$bare has a remote of its own"
  note "ok: the only remote of ${repo_dir#"$lab_dir"/} is $bare"
}

# Runs one headless session: <step name> <current folder> <seconds> <model> <claude arguments: the prompt first>.
# Its JSON output goes to <step>.json, its stderr to <step>.stderr.log, and what the script measured to steps.tsv.
headless() {
  local name="$1" cwd="$2" secs="$3" use_model="$4" session_id="$5" start end started ended rc
  shift 5
  local cmd=(claude -p "$@" --output-format json --permission-mode "$perm_mode" --append-system-prompt "$unattended")
  [ -z "$use_model" ] || cmd+=(--model "$use_model")
  [ -z "$budget" ] || cmd+=(--max-budget-usd "$budget")
  # The prompts the permission mode still shows (an ask rule, an ask of the root guard) are answered by the approver.
  local servers
  servers="$(python3 -I -c 'import json, sys
server = {"command": "python3", "args": ["-I", sys.argv[1]], "env": {"PROOF_LAB_APPROVALS": sys.argv[2]}}
print(json.dumps({"mcpServers": {"prooflab": server}}))' "$approver" "$ref_dir/$name.approvals.jsonl")" ||
    die 1 "the configuration of the approver was not built"
  cmd+=(--mcp-config "$servers" --permission-prompt-tool mcp__prooflab__approve)
  local wrap=()
  if command -v timeout >/dev/null 2>&1; then wrap=(timeout --kill-after=30 "$secs"); fi
  local unset_args=() name_var
  for name_var in "${session_vars[@]}"; do unset_args+=(-u "$name_var"); done
  note "current folder: $cwd"
  note "environment: without ${session_vars[*]}"
  note "environment: GIT_SSH_COMMAND=false GH_CONFIG_DIR=$ref_dir/gh-config (empty)"
  note "output: $ref_dir/$name.json, $name.stderr.log"
  show "${wrap[@]}" "${cmd[@]}"
  [ "$dry" -eq 0 ] || return 0
  mkdir -p "$ref_dir/gh-config"
  started="$(now_iso)"
  start="$(date +%s)"
  (
    cd "$cwd" || exit 97
    exec env "${unset_args[@]}" GIT_SSH_COMMAND=false GH_CONFIG_DIR="$ref_dir/gh-config" "${wrap[@]}" "${cmd[@]}"
  ) </dev/null >"$ref_dir/$name.json" 2>"$ref_dir/$name.stderr.log"
  rc=$?
  end="$(date +%s)"
  ended="$(now_iso)"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$name" "$session_id" "$cwd" "$started" "$ended" "$((end - start))" \
    "$rc" "$secs" "$use_model" >>"$ref_dir/steps.tsv"
  note "exit code $rc after $((end - start)) seconds"
  write_record
  return "$rc"
}

# Prints the text of the reply of a session, from its JSON output.
reply_of() {
  python3 -I - "$ref_dir/$1.json" <<'PY'
import json
import sys

try:
    with open(sys.argv[1], encoding="utf-8") as handle:
        data = json.load(handle)
except (OSError, ValueError):
    sys.exit(1)
if isinstance(data, list):
    data = ([item for item in data if isinstance(item, dict) and item.get("type") == "result"] or [None])[-1]
if not isinstance(data, dict):
    sys.exit(1)
print(data.get("result") or "")
sys.exit(1 if data.get("is_error") else 0)
PY
}

# Prints the first lines of the reply of a session, outside --dry-run.
show_reply() {
  [ "$dry" -eq 0 ] || return 0
  echo "--- reply of $1 (its first 60 lines; whole in $ref_dir/$1.json)"
  reply_of "$1" | head -n 60
  echo "---"
}

# Ends the run: the outcome, the record, and the lab deleted when the run finished and --keep was not given.
finish() {
  local status="$1" code="$2" kept=yes
  meta status "$status"
  meta ended "$(now_iso)"
  if [ "$dry" -eq 0 ] && [ "$keep" -eq 0 ] && [ "$code" -eq 0 ]; then
    chmod -R u+rwX "$lab_dir" 2>/dev/null
    rm -rf "$lab_dir"
    rmdir "$lab_base" 2>/dev/null
    kept=no
  fi
  meta kept "$kept"
  write_record
  if [ "$dry" -eq 0 ]; then
    printf '\nrecord: %s\n' "$ref_dir/run.json"
    if [ "$kept" = yes ]; then echo "lab kept: $lab_dir"; else echo "lab deleted: $lab_dir"; fi
  fi
  echo "result: $status"
  exit "$code"
}

command -v git >/dev/null 2>&1 || die 1 "git is missing"
command -v python3 >/dev/null 2>&1 || die 1 "python3 is missing"
[ -f "$request_src" ] || die 1 "the reference request is missing: $request_src"
[ -f "$request_indexed_src" ] || die 1 "the reference request is missing: $request_indexed_src"
[ -f "$approver" ] || die 1 "the approver is missing: $approver"
commit="$(git -C "$repo" rev-parse --verify --quiet "$ref^{commit}")" || die 2 "--ref $ref is not a commit of $repo"
case "$lab_dir" in /*) ;; *) die 2 "the lab folder must be an absolute path: $lab_dir" ;; esac
# A CLAUDE.md in a folder above the lab would be read by the session, over the copy's own instructions.
above="$lab_dir"
while [ "$above" != "/" ] && [ -n "$above" ]; do
  above="$(dirname "$above")"
  for memory in CLAUDE.md CLAUDE.local.md; do
    [ ! -e "$above/$memory" ] ||
      die 1 "the lab $lab_dir sits under $above/$memory, which the session would read: set PROOF_LAB_DIR elsewhere"
  done
done
if [ "$dry" -eq 0 ]; then
  command -v claude >/dev/null 2>&1 || die 1 "claude is missing"
  [ ! -e "$ref_dir" ] || die 1 "$ref_dir already exists"
  [ ! -e "$lab_dir" ] || die 1 "$lab_dir already exists"
  mkdir -p "$ref_dir" || die 1 "cannot create $ref_dir"
  mkdir -p "$lab_dir" || die 1 "cannot create $lab_dir"
fi
uncommitted="$(git -C "$repo" status --porcelain | grep -c . || true)"

echo "reference request: $request_name, on $commit ($ref)"
[ "$dry" -eq 0 ] || echo "dry run: nothing below is run"
[ "$uncommitted" -eq 0 ] || echo "attention: $uncommitted file(s) not committed in $repo are not part of what is tested"
meta mode "$([ "$smoke" -eq 1 ] && echo smoke || echo full)"
meta request "$request_name"
meta started "$(now_iso)"
meta claude_version "$(claude --version 2>/dev/null | head -n 1)"
meta source_ref "$ref"
meta source_commit "$commit"
meta source_branch "$(git -C "$repo" rev-parse --abbrev-ref HEAD)"
meta source_uncommitted "$uncommitted"
meta lab "$lab_dir"
meta remote "$bare"
meta copy "$copy"
meta model "$model"
meta smoke_model "$smoke_model"
meta permission_mode "$perm_mode"
meta merge_session "$merge_session"
meta request_timeout "$request_timeout"
meta merge_timeout "$merge_timeout"
meta max_budget_usd "$budget"

step "The lab: a bare remote whose developer is the commit under test, and a copy cloned from it"
run git init -q --bare --initial-branch=developer "$bare" || die 1 "the bare repository was not made"
run git --git-dir="$bare" fetch -q --no-tags "$repo" '+refs/heads/*:refs/lab/heads/*' \
  '+refs/remotes/origin/*:refs/lab/origin/*' '+refs/tags/*:refs/tags/*' || die 1 "the fetch from $repo failed"
if [ "$dry" -eq 0 ]; then
  git --git-dir="$bare" cat-file -e "$commit^{commit}" 2>/dev/null ||
    die 1 "$commit is on no branch, tracking ref or tag of $repo: nothing brought it into the lab"
fi
run git --git-dir="$bare" update-ref refs/heads/developer "$commit" || die 1 "developer was not set"
for branch in main qa; do
  if git -C "$repo" rev-parse --verify --quiet "refs/remotes/origin/$branch^{commit}" >/dev/null; then
    run git --git-dir="$bare" update-ref "refs/heads/$branch" "refs/lab/origin/$branch" || die 1 "$branch was not set"
  else
    note "no origin/$branch here: the remote of the lab has no $branch"
  fi
done
note "the refs of the fetch (refs/lab/) deleted: the remote keeps developer, main, qa and the tags"
if [ "$dry" -eq 0 ]; then
  git --git-dir="$bare" for-each-ref --format='delete %(refname)' refs/lab |
    git --git-dir="$bare" update-ref --stdin || die 1 "the refs of the fetch were not deleted"
fi
run git clone -q "$bare" "$copy" || die 1 "the copy was not cloned"
note "refused when the claudeMdExcludes of the copy's .claude/settings.json exclude its own CLAUDE.md"
if [ "$dry" -eq 0 ]; then
  [ "$(git -C "$copy" rev-parse --abbrev-ref HEAD)" = "developer" ] || die 1 "the copy is not on developer"
  [ "$(git -C "$copy" rev-parse HEAD)" = "$commit" ] || die 1 "the copy is not on $commit"
  own_claude_md_read "$copy" ||
    die 1 "the session would not read the copy's CLAUDE.md: set PROOF_LAB_DIR to another folder"
fi

# The tree under test keeps its requests on the index of maintainers/ (index-json) or in the older folders and README.
indexed=no
git -C "$repo" cat-file -e "$commit:maintainers/requests/index.json" 2>/dev/null && indexed=yes
merged_folder=qa/
[ "$indexed" = no ] || merged_folder=dev/
if [ "$indexed" = yes ]; then
  step "The reference request on developer of the lab, in to-do with its entry of the index"
else
  step "The reference request on developer of the lab, with its README row (Status pending)"
fi
if [ "$dry" -eq 0 ]; then
  if grep -q -e "$marker" "$copy/$marker_file" 2>/dev/null; then
    die 1 "$marker_file of $commit already holds $marker: the reference request has nothing to do on this tree"
  fi
  for folder in "" to-do/ doing/ dev/ qa/ main/ done/; do
    [ ! -e "$copy/maintainers/requests/$folder$request_name" ] ||
      die 1 "maintainers/requests/$folder$request_name already exists on $commit"
  done
fi
note "refused when $marker_file already holds $marker, or the request file exists"
if [ "$indexed" = yes ]; then
  # The same request in the format of the index (no conversion commit before its work), with its fields there.
  run cp "$request_indexed_src" "$copy/maintainers/requests/to-do/$request_name" || die 1 "the request was not copied"
  note "request:${request_name%.md} recorded in the index of maintainers/ (to-do, ready true), by the product's script"
  run python3 -I -B "$copy/workspace/scripts/index.py" --root "$copy/maintainers" add request "${request_name%.md}" \
    ready=true type=feat 'keywords=["workbranch","status","fetch"]' "summary=status --no-fetch of workbranch" ||
    die 1 "the request was not recorded in the index"
  run python3 -I -B "$copy/workspace/scripts/request-format.py" --root "$copy/maintainers" --no-focus \
    "${request_name%.md}" || die 1 "the reference request is not in the format of the index"
  run git -C "$copy" add -A -- maintainers/requests || die 1 "git add failed"
else
  run cp "$request_src" "$copy/maintainers/requests/$request_name" || die 1 "the request was not copied"
  note "the row of \`$request_name\`, Status pending, added to the first pending table of maintainers/requests/README.md"
  if [ "$dry" -eq 0 ]; then
    add_readme_row "$copy/maintainers/requests/README.md" || die 1 "the README row was not added"
  fi
  run git -C "$copy" add "maintainers/requests/$request_name" maintainers/requests/README.md || die 1 "git add failed"
fi
run git -C "$copy" -c user.name="Proof Lab" -c user.email="proof-lab@example.com" commit -q \
  -m "docs(requests): the reference request of the proof lab" || die 1 "the commit failed"
run git -C "$copy" push -q origin developer || die 1 "the push to the bare repository failed"
if [ "$dry" -eq 0 ]; then
  developer_before="$(git --git-dir="$bare" rev-parse refs/heads/developer)"
  [ "$developer_before" = "$(git -C "$copy" rev-parse HEAD)" ] || die 1 "developer of the lab is not the copy's HEAD"
  meta developer_before "$developer_before"
fi

step "The questions of the session start, answered in the copy"
note "$copy/.claude/settings.local.json: {\"language\": \"english\"}"
note "$copy/.claude/ask-question-format.local: root"
note "$copy/.claude/pilot-mode.local.md: Pilot mode: \`auto\`."
if [ "$dry" -eq 0 ]; then
  printf '{\n  "language": "english"\n}\n' >"$copy/.claude/settings.local.json" ||
    die 1 "settings.local.json not written"
  printf 'root\n' >"$copy/.claude/ask-question-format.local" || die 1 "ask-question-format.local not written"
  # shellcheck disable=SC2016 # backticks of Markdown, never expanded
  printf 'Pilot mode: `auto`.\n' >"$copy/.claude/pilot-mode.local.md" || die 1 "pilot-mode.local.md not written"
fi
note "the checks, with no model: the language hook prints nothing, the question format is root, git sees no new file"
# The root hooks of the copy: in scripts/, or in tests/ for a --ref from before the move of the maintenance's scripts.
hooks="scripts"
[ -f "$copy/scripts/caw-language.py" ] || [ ! -f "$copy/tests/caw-language.py" ] || hooks="tests"
show env CLAUDE_PROJECT_DIR="$copy" python3 -I -B "$copy/$hooks/caw-language.py"
show python3 -I -B "$copy/$hooks/caw-ask-question-format.py" show
show git -C "$copy" status --porcelain
if [ "$dry" -eq 0 ]; then
  if [ -f "$copy/$hooks/caw-language.py" ]; then
    asked="$(CLAUDE_PROJECT_DIR="$copy" python3 -I -B "$copy/$hooks/caw-language.py" </dev/null 2>&1)"
    [ -z "$asked" ] || die 1 "the language hook still asks: $(printf '%s' "$asked" | head -c 200)"
  fi
  if [ -f "$copy/$hooks/caw-ask-question-format.py" ]; then
    chosen="$(python3 -I -B "$copy/$hooks/caw-ask-question-format.py" show 2>&1)"
    case "$chosen" in *root*) ;; *) die 1 "the question format is not root: $chosen" ;; esac
  fi
  [ -z "$(git -C "$copy" status --porcelain)" ] || die 1 "the copy has files git does not ignore: start would refuse"
  note "ok"
fi

step "The only remote of the copy is the bare repository of the lab"
show git -C "$copy" remote get-url --all origin
show git -C "$copy" remote get-url --push --all origin
[ "$dry" -eq 1 ] || only_remote_is_lab "$copy"

if [ "$smoke" -eq 1 ]; then
  step "Smoke: two cheap headless prompts in the copy"
  smoke_id="$(new_uuid)"
  headless smoke "$copy" 300 "$smoke_model" "$smoke_id" "$smoke_prompt" --session-id "$smoke_id"
  rc=$?
  note "then the same session resumed, as step 7 resumes the session of the request"
  resume_rc=0
  if [ "$dry" -eq 1 ] || [ "$rc" -eq 0 ]; then
    headless smoke-resume "$copy" 300 "$smoke_model" "$smoke_id" "Reply with exactly one word: resumed" \
      --resume "$smoke_id"
    resume_rc=$?
  fi
  [ "$dry" -eq 0 ] || finish "dry run" 0
  echo "--- reply"
  reply_of smoke
  reply_rc=$?
  echo "--- reply of the resumed session"
  resumed="$(reply_of smoke-resume)" || resume_rc=1
  printf '%s\n' "$resumed"
  echo "---"
  case "$resumed" in *resumed*) ;; *) resume_rc=1 ;; esac
  clean=yes
  [ -z "$(git -C "$copy" status --porcelain)" ] || clean=no
  meta copy_clean "$clean"
  [ "$rc" -eq 0 ] || finish "smoke failed: claude exit code $rc (see smoke.stderr.log)" 1
  [ "$reply_rc" -eq 0 ] || finish "smoke failed: the session reported an error, or its output is not JSON" 1
  [ "$resume_rc" -eq 0 ] || finish "smoke failed: the session did not resume (see smoke-resume.stderr.log)" 1
  [ "$clean" = yes ] || finish "smoke failed: the session left files git does not ignore in the copy" 1
  finish "smoke ok" 0
fi

step "The request: /caw-request $request_name, headless, in the copy"
request_id="$(new_uuid)"
headless request "$copy" "$request_timeout" "$model" "$request_id" "/caw-request $request_name" \
  --session-id "$request_id"
request_rc=$?
show_reply request

step "The work clone the session opened, and its only remote"
show ls -d "$copy/.work/clones/"'*'"/$clone_name"
work_clone=""
if [ "$dry" -eq 0 ]; then
  found=0
  for entry in "$copy"/.work/clones/*/"$clone_name"; do
    [ -e "$entry/.git" ] || continue
    found=$((found + 1))
    work_clone="$entry"
  done
  [ "$found" -eq 1 ] || {
    meta developer_after "$(git --git-dir="$bare" rev-parse refs/heads/developer)"
    finish "the request opened $found work clone(s) under .work/clones/ (claude exit code $request_rc): no merge" 1
  }
  only_remote_is_lab "$work_clone"
  meta work_clone "${work_clone#"$copy"/}"
  meta work_branch "$(git -C "$work_clone" rev-parse --abbrev-ref HEAD)"
  [ "$request_rc" -eq 0 ] || finish "the request ended with claude exit code $request_rc (124: out of time): no merge" 1
else
  work_clone="$copy/.work/clones/<work>/$clone_name"
  note "exactly one, with the bare repository as its only remote, or the run stops here"
fi

step "The merge: /caw-merge, headless"
if [ "$merge_session" = resume ]; then
  merge_id="$request_id"
  headless merge "$copy" "$merge_timeout" "$model" "$merge_id" "/caw-merge" --resume "$request_id"
else
  merge_id="$(new_uuid)"
  headless merge "$work_clone" "$merge_timeout" "$model" "$merge_id" "/caw-merge" --session-id "$merge_id"
fi
merge_rc=$?
show_reply merge

step "The outcome, read from the bare repository, and the record"
show git --git-dir="$bare" rev-parse refs/heads/developer
show git --git-dir="$bare" cat-file -e "refs/heads/developer:maintainers/requests/$merged_folder$request_name"
[ "$dry" -eq 0 ] || finish "dry run" 0
developer_after="$(git --git-dir="$bare" rev-parse refs/heads/developer)"
meta developer_after "$developer_after"
in_qa=no
git --git-dir="$bare" cat-file -e "refs/heads/developer:maintainers/requests/$merged_folder$request_name" 2>/dev/null && in_qa=yes
meta request_in_qa "$in_qa"
merged=no
[ "$in_qa" = yes ] && [ "$developer_after" != "$developer_before" ] && merged=yes
meta merged "$merged"
note "developer: $developer_before -> $developer_after; the request in $merged_folder: $in_qa"
[ "$merge_rc" -eq 0 ] || finish "the merge ended with claude exit code $merge_rc (124: out of time); merged: $merged" 1
[ "$merged" = yes ] || finish "the sessions ended, but the request is not merged into developer of the lab" 1
finish "merged" 0

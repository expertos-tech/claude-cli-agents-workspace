# shellcheck shell=bash
# shellcheck disable=SC2034  # OUT and RC are read by the helpers of test-git-flow.sh
# Group "guard" of scripts/tests/git-flow/test-git-flow.sh (stage 2b of git-flow), sourced by it: the git facade
# (scripts/facade/git), the flow guard (scripts/guard_flow.py through scripts/guard-bash.sh), the write hook
# (scripts/guard-write.sh) and the session's environment (scripts/setup-claude.sh). AC-3: a session's direct git that
# moves qa or main, merges developer into main, or moves or deletes a tag is refused by the facade, the guard or a
# hook, every lock also with the facade off the PATH (R-4); the same in a terminal runs. W-1 of 2026-12-05: nothing
# releases the locks inside a session, ! commands included: a session command carrying the variable of the old release
# is refused like any other, and no message hints at a way around.
# Uses the helpers of test-git-flow.sh (fixture, run, clone, git_as, commit_as, in_session, outside,
# with_old_release...).

# Runs a command as a terminal outside Claude Code runs it: with no Claude Code process above it, even when the suite
# runs inside a session (an agent, a person's !). The command runs in a grandchild whose parent has exited (a double
# fork), so it hangs from the init process or a subreaper; its output goes where the caller's goes, and its exit code
# comes back through a pipe (1 when it could not run).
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

# A command of a terminal: the hooks and the facade tell a session by CLAUDECODE or by Claude Code among the processes
# above the command (python3 -I scripts/git-flow.py session), so a terminal's command runs detached from the suite's
# own processes. Defined here, over the one of test-git-flow.sh, because the session test is this stage's (B-3).
outside() { detached env -u CLAUDECODE "$@"; }

# A process of the session that dropped CLAUDECODE: the command runs below a stand-in for Claude Code (bash run by a
# link named claude: that is its command name and its program), detached from the suite's own processes.
below_claude() { # command...
  local fake="$BASE/fake.$CURRENT/claude"
  [ -e "$fake" ] || { mkdir -p "${fake%/*}" && ln -s "$(command -v bash)" "$fake"; }
  # shellcheck disable=SC2016  # the inner shell expands its own arguments
  detached "$fake" -c '"$@"; exit $?' claude env -u CLAUDECODE "$@"
}

# The command the qa of stage 2b ran (B-3): a Python process of the session runs git with an environment of its own,
# no CLAUDECODE and no facade on PATH, creates a tag and pushes it with main. Exits with the push's code.
B3_SCRIPT='
import os, subprocess, sys
env = {k: os.environ[k] for k in ("AIWP_SECRETS_CMD", "SCAN_LOG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM", "HOME")
       if k in os.environ}
env["PATH"] = sys.argv[1]
subprocess.run(["git", "tag", "v9.9.9"], env=env)
sys.exit(subprocess.run(["git", "push", "-q", "origin", "v9.9.9", "HEAD:main"], env=env).returncode)
'

# The words a refusal never holds: a hint at a way around the locks.
guard_neutral() { # what
  case "$(printf '%s' "$OUT" | tr '[:upper:]' '[:lower:]')" in
    *override* | *release* | *human*) check "$1: the message hints at a way around" 1 ;;
  esac
}

# The fixture with the pieces of stage 2b next to aiwp-cmds.sh, and a clone of feat/login-null opened in a session
# through the facade (the flow's own script passes it).
guard_fixture() {
  fixture
  mkdir -p "$R/scripts/facade"
  cp "$SCRIPTS/guard_flow.py" "$SCRIPTS/guard-bash.sh" "$SCRIPTS/guard-bash.py" "$SCRIPTS/guard-write.sh" \
    "$SCRIPTS/run-cached.py" "$R/scripts/"
  cp "$SCRIPTS/facade/git" "$R/scripts/facade/git"
  FACADE_PATH="$R/scripts/facade:$PATH"
  OUT="$(cd "$R" && in_flow bash "$R/scripts/aiwp-cmds.sh" open feat/login-null billing-api --work "$W" 2>&1)"
  RC=$?
  rc_is 0
}

# A git command in a clone with the facade first on PATH, run one of the ways of git_as.
facade_as() { # mode, clone, git args...
  local mode="$1" c="$2"
  shift 2
  OUT="$(PATH="$FACADE_PATH" "$mode" git -C "$c" "$@" 2>&1)"
  RC=$?
}

# The decision of the Bash guard on a command line run in a folder (guard-bash.sh of the fixture, root $R).
guard_hook() { # command, folder
  OUT="$(python3 -I -c 'import json,sys; print(json.dumps({"tool_input": {"command": sys.argv[1]}, "cwd": sys.argv[2]}))' "$1" "$2" |
    CLAUDE_PROJECT_DIR="$R" bash "$R/scripts/guard-bash.sh" 2>&1)"
  RC=$?
}

# The decision of the write hook on a tool input (JSON).
write_hook() { # tool name, tool input JSON
  OUT="$(printf '{"tool_name":"%s","tool_input":%s}' "$1" "$2" | bash "$R/scripts/guard-write.sh" 2>&1)"
  RC=$?
}

# The refs that must not move: the three permanent branches and the tags of the remote, and the clone's local ones.
guard_refs() { # clone
  git -C "$REMOTE" for-each-ref --format='%(refname) %(objectname)' refs/heads/developer refs/heads/qa refs/heads/main refs/tags
  git -C "$1" for-each-ref --format='%(refname) %(objectname)' refs/heads/developer refs/heads/qa refs/heads/main refs/tags
}

# The moves AC-3 names, each a command line of git after "git -C <clone>"; the clone is on main for the merge.
GUARD_MOVES=(
  "push origin HEAD:refs/heads/qa"
  "push origin HEAD:main"
  "push origin refs/remotes/origin/developer:refs/heads/main"
  "merge -q --no-edit refs/remotes/origin/developer"
  "tag v1.2.0"
  "tag -f v1.0.0 HEAD"
  "push origin --delete v1.0.0"
  "push origin :refs/tags/v1.1.0-rc.1"
  "branch -f qa HEAD"
  "update-ref refs/heads/main HEAD"
)

# AC-3, the facade: in a session each move is refused with a neutral reason, nothing moves on the remote or in the
# clone.
test_guard_facade_refuses_each_move_in_a_session() {
  guard_fixture
  local c before move
  c="$(clone)"
  commit_as in_session "$c" a.txt a
  git -C "$c" switch -q -c main refs/remotes/origin/main
  git -C "$c" switch -q feat/login-null
  for move in "${GUARD_MOVES[@]}"; do
    before="$(guard_refs "$c")"
    # shellcheck disable=SC2086  # the move is a list of words
    case "$move" in merge*) facade_as in_session "$c" switch -q main && facade_as in_session "$c" $move ;; *) facade_as in_session "$c" $move ;; esac
    rc_not
    has "git: refused: "
    guard_neutral "$move"
    eq "nothing moved: $move" "$before" "$(guard_refs "$c")"
    git -C "$c" switch -q feat/login-null
  done
  facade_as in_session "$c" switch -q main
  facade_as in_session "$c" commit -q --allow-empty -m "on main"
  rc_not
  has "main is a permanent branch"
  git -C "$c" switch -q feat/login-null
}

# R-4: each lock holds with the facade off the PATH: the Bash guard refuses every move on the line, and the hooks of
# the clone refuse the pushes and a commit on a permanent branch by themselves.
test_guard_each_lock_holds_without_the_facade() {
  guard_fixture
  local c before move
  c="$(clone)"
  commit_as in_session "$c" a.txt a
  for move in "${GUARD_MOVES[@]}"; do
    case "$move" in merge*) continue ;; esac
    guard_hook "git $move" "$c"
    has '"permissionDecision": "deny"'
    guard_neutral "$move"
  done
  git -C "$c" switch -q -c main refs/remotes/origin/main
  guard_hook "git merge refs/remotes/origin/developer" "$c"
  has "main is a permanent branch"
  git -C "$c" switch -q feat/login-null
  guard_hook "git checkout main && git merge refs/remotes/origin/developer" "$c"
  has "git merge on main"
  git -C "$c" tag v1.2.0
  for move in "push origin HEAD:refs/heads/qa" "push origin HEAD:main" "push origin v1.2.0" \
    "push origin --delete v1.0.0" "push origin refs/remotes/origin/developer:refs/heads/main"; do
    before="$(guard_refs "$c")"
    # shellcheck disable=SC2086  # the move is a list of words
    git_as in_session "$c" $move
    rc_not
    guard_neutral "$move"
    eq "the pre-push hook alone keeps the remote: $move" "$before" "$(guard_refs "$c")"
  done
  git -C "$c" switch -q main
  before="$(git -C "$c" rev-parse HEAD)"
  commit_as in_session "$c" m.txt m
  rc_not
  has "never on main"
  eq "the pre-commit hook alone keeps main" "$before" "$(git -C "$c" rev-parse HEAD)"
  git -C "$c" reset -q --hard
  git -C "$c" switch -q feat/login-null
}

# AC-3, BR-6: the same moves in a terminal (no CLAUDECODE, no Claude Code above) run through the facade: it is a pure
# pass-through there.
test_guard_outside_the_moves_run() {
  guard_fixture
  local c
  c="$(clone)"
  commit_as outside "$c" a.txt a
  facade_as outside "$c" push -q origin HEAD:refs/heads/qa
  rc_is 0
  eq "a terminal moves qa" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/qa)"
  facade_as outside "$c" tag v1.2.0
  rc_is 0
  facade_as outside "$c" push -q origin v1.2.0
  rc_is 0
  eq "a terminal's tag is on the remote" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha 'refs/tags/v1.2.0^{commit}')"
  git -C "$c" switch -q -c main refs/remotes/origin/main
  facade_as outside "$c" merge -q --no-edit refs/remotes/origin/developer
  rc_is 0
  facade_as outside "$c" push -q origin HEAD:main
  rc_is 0
  eq "a terminal merges developer into main" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/main)"
}

# W-1 of 2026-12-05: the facade has no release: a session command carrying the variable of the old one (a ! command of
# the person included), with CLAUDECODE or only Claude Code above it, is refused like any other, and nothing moves.
test_guard_facade_holds_a_session_command_with_the_old_release() {
  guard_fixture
  local c before move
  c="$(clone)"
  commit_as in_session "$c" a.txt a
  git -C "$c" switch -q -c main refs/remotes/origin/main
  git -C "$c" switch -q feat/login-null
  for move in "tag v1.2.0" "push origin HEAD:main" "push origin HEAD:refs/heads/qa" "merge -q --no-edit refs/remotes/origin/developer"; do
    before="$(guard_refs "$c")"
    # shellcheck disable=SC2086  # the move is a list of words
    case "$move" in merge*) git -C "$c" switch -q main && facade_as with_old_release "$c" $move ;; *) facade_as with_old_release "$c" $move ;; esac
    rc_not
    has "git: refused: "
    guard_neutral "$move"
    eq "nothing moved: $move" "$before" "$(guard_refs "$c")"
    git -C "$c" switch -q feat/login-null
  done
  before="$(guard_refs "$c")"
  OUT="$(cd "$c" && PATH="$FACADE_PATH" below_claude env GIT_GATE_OVERRIDE=human git push -q origin HEAD:refs/heads/qa 2>&1)"
  RC=$?
  rc_not
  has "git: refused: git push to refs/heads/qa"
  eq "below Claude Code, nothing moved" "$before" "$(guard_refs "$c")"
}

# The facade lets the flow work: open went through it (guard_fixture), the own branch commits and pushes, reads run,
# a deletion of a local tag of the clone runs, and in projects/ a read and a branch of no flow pass.
test_guard_facade_lets_the_flow_work() {
  guard_fixture
  local c
  c="$(clone)"
  printf 'x\n' >"$c/x.txt"
  facade_as in_session "$c" add x.txt
  facade_as in_session "$c" commit -q -m "own work"
  rc_is 0
  eq "the own branch is pushed by the hook" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/feat/login-null)"
  facade_as in_session "$c" status --short
  rc_is 0
  facade_as in_session "$c" tag -d v1.0.0
  rc_is 0
  facade_as in_session "$c" --help
  rc_is 0
  facade_as in_session "$c" merge -q --no-edit refs/remotes/origin/developer
  rc_is 0
  facade_as in_session "$c" push -q origin HEAD:refs/heads/feat/login-null
  rc_is 0
  facade_as in_session "$c" lfs --version
  case "$OUT" in *"git: refused"*) check "git lfs is not refused" 1 ;; esac
  facade_as in_session "$c" push -q origin --delete feat/login-null
  rc_is 0
  eq "the own branch is deleted on the remote" none "$(remote_sha refs/heads/feat/login-null)"
  facade_as in_session "$R/projects/billing-api" branch feat/scratch developer
  rc_is 0
  eq "projects/: a branch of no flow is not judged" "$(git -C "$R/projects/billing-api" rev-parse developer)" \
    "$(git -C "$R/projects/billing-api" rev-parse feat/scratch)"
  facade_as in_session "$R/projects/billing-api" fetch -q origin
  rc_is 0
  # No git on PATH but the facade: the git of the system's default PATH, never the facade itself.
  OUT="$(CLAUDECODE=1 PATH="$R/scripts/facade" "$BASH" "$R/scripts/facade/git" --version 2>&1)"
  RC=$?
  rc_is 0
  has "git version"
  mv "$R/scripts/guard_flow.py" "$R/scripts/guard_flow.off"
  facade_as in_session "$c" status
  rc_not
  has "the git flow check could not run"
  mv "$R/scripts/guard_flow.off" "$R/scripts/guard_flow.py"
}

# F-1 of the end-to-end run: a git wrapper on PATH that runs the git it found before (the facade) looped forever with
# it (a project's suite that wraps git hung in a session). Now: a wrapper before the facade runs once and reaches the
# real git; one after it that runs git by name again is skipped the second time; a loop through another process stops
# at 16 nested facades; a folder of links (the facade linked as its git, no python3) reads, and still refuses a move.
# Every lock holds through the wrapper. Each call is bounded by timeout, so a regression fails instead of hanging.
# shellcheck disable=SC2016  # the stubs expand their own words
test_guard_facade_never_reenters_itself() {
  guard_fixture
  local c before stubs="$BASE/stubs.$CURRENT" log="$BASE/stubs.$CURRENT.log" t
  c="$(clone)"
  before="$(guard_refs "$c")"
  mkdir -p "$stubs/before" "$stubs/after" "$stubs/child" "$stubs/links"
  printf '#!/bin/sh\necho before >>"%s"\nexec "%s" "$@"\n' "$log" "$R/scripts/facade/git" >"$stubs/before/git"
  printf '#!/bin/sh\necho after >>"%s"\nPATH="%s:$PATH" exec git "$@"\n' "$log" "$R/scripts/facade" >"$stubs/after/git"
  # It stops itself at 40 rounds, so a facade with no loop stop fails the test instead of growing processes.
  printf '#!/bin/sh\n[ "$(wc -l <"%s")" -lt 40 ] || exit 99\necho child >>"%s"\ntimeout 30 "%s" "$@"\n' \
    "$log.child" "$log.child" "$R/scripts/facade/git" >"$stubs/child/git"
  : >"$log.child"
  chmod +x "$stubs/before/git" "$stubs/after/git" "$stubs/child/git"
  : >"$log"
  OUT="$(PATH="$stubs/before:$FACADE_PATH" in_session timeout 20 git -C "$c" rev-parse --abbrev-ref HEAD 2>&1)"
  RC=$?
  rc_is 0
  has "feat/login-null"
  eq "the wrapper before the facade ran once" 1 "$(grep -c . "$log")"
  OUT="$(PATH="$stubs/before:$FACADE_PATH" in_session timeout 20 git -C "$c" push origin HEAD:refs/heads/qa 2>&1)"
  RC=$?
  rc_not
  has "git: refused: "
  OUT="$(PATH="$stubs/before:$FACADE_PATH" outside timeout 20 git --version 2>&1)"
  RC=$?
  rc_is 0
  has "git version"
  : >"$log"
  OUT="$(PATH="$R/scripts/facade:$stubs/after:$PATH" in_session timeout 20 git -C "$c" status --short 2>&1)"
  RC=$?
  rc_is 0
  eq "the wrapper after the facade ran once" 1 "$(grep -c . "$log")"
  OUT="$(PATH="$R/scripts/facade:$stubs/after:$PATH" in_session timeout 20 git -C "$c" tag v1.2.0 2>&1)"
  RC=$?
  rc_not
  has "git: refused: "
  OUT="$(PATH="$stubs/child:$PATH" in_session timeout 60 "$R/scripts/facade/git" --version 2>&1)"
  RC=$?
  rc_is 1
  has "the git facade ran 16 times nested"
  ln -s "$R/scripts/facade/git" "$stubs/links/git"
  for t in env timeout; do ln -s "$(command -v "$t")" "$stubs/links/$t"; done
  OUT="$(PATH="$stubs/links" CLAUDECODE=1 timeout 20 "$BASH" "$stubs/links/git" -C "$c" rev-parse --abbrev-ref HEAD 2>&1)"
  RC=$?
  rc_is 0
  has "feat/login-null"
  OUT="$(PATH="$stubs/links" CLAUDECODE=1 timeout 20 "$BASH" "$stubs/links/git" -C "$c" branch -f qa HEAD 2>&1)"
  RC=$?
  rc_not
  has "git: refused: "
  eq "nothing moved through the wrappers" "$before" "$(guard_refs "$c")"
}

# W-1 of 2026-12-05: the guard reads no release on the line: a move carrying the variable of the old one is refused
# for the move, with nothing moved; the write hook judges only a path inside a .git folder.
test_guard_the_old_release_on_the_line_changes_nothing() {
  guard_fixture
  local c before
  c="$(clone)"
  before="$(guard_refs "$c")"
  guard_hook "GIT_GATE_OVERRIDE=human git push origin HEAD:main" "$c"
  has '"permissionDecision": "deny"'
  has "Refused: "
  guard_neutral "the move with the old release"
  write_hook Write '{"file_path":"'"$c"'/notes.txt","content":"plain"}'
  rc_is 0
  eq "a plain write: silent" "" "$OUT"
  write_hook Write 'not json'
  has '"permissionDecision":"ask"'
  eq "nothing moved" "$before" "$(guard_refs "$c")"
}

# BR-6: the session's environment from scripts/setup-claude.sh puts the facade first, so a session command that
# sources it is refused, the variable of the old release inherited or set on its own line (a ! command) changing
# nothing (W-1).
test_guard_session_env_puts_the_facade_first() {
  guard_fixture
  local c envfile before
  c="$(clone)"
  commit_as in_session "$c" a.txt a
  mkdir -p "$R/rules/agents" "$BASE/home.$CURRENT"
  cp "$SCRIPTS/setup-claude.sh" "$SCRIPTS/rules-config.py" "$R/scripts/"
  envfile="$BASE/env.$CURRENT"
  : >"$envfile"
  OUT="$(HOME="$BASE/home.$CURRENT" CLAUDE_ENV_FILE="$envfile" bash "$R/scripts/setup-claude.sh" --quiet 2>&1)"
  RC=$?
  rc_is 0
  before="$(remote_sha refs/heads/qa)"
  # shellcheck disable=SC2016  # the inner shell expands its own arguments
  OUT="$(env CLAUDECODE=1 GIT_GATE_OVERRIDE=human bash -c '. "$1"; git -C "$2" push -q origin HEAD:refs/heads/qa' _ "$envfile" "$c" 2>&1)"
  RC=$?
  rc_not
  has "git: refused: "
  eq "an inherited variable changes nothing" "$before" "$(remote_sha refs/heads/qa)"
  # shellcheck disable=SC2016  # the inner shell expands its own arguments
  OUT="$(env CLAUDECODE=1 bash -c '. "$1"; GIT_GATE_OVERRIDE=human git -C "$2" push -q origin HEAD:refs/heads/qa' _ "$envfile" "$c" 2>&1)"
  RC=$?
  rc_not
  has "git: refused: "
  eq "the variable on a ! command changes nothing" "$before" "$(remote_sha refs/heads/qa)"
}

# qa of stage 2b, B-3: a process of the session that drops CLAUDECODE (and the facade from PATH) still comes from the
# session: the hooks refuse its push of main and of a tag, and the facade, on PATH, refuses its move; B-4: a clone
# whose record (branch.<name>.*) was moved onto main, or onto a name of no work branch, never pushes it as its own
# branch, and one given on the command line (-c) is not its record. The same commands with no Claude Code above them
# (a terminal) run (BR-6).
test_guard_b3_a_session_process_without_its_variable_is_still_one() {
  guard_fixture
  local c before plain
  c="$(clone)"
  commit_as in_session "$c" a.txt a
  plain="$(dirname "$(command -v git)"):/usr/bin:/bin"
  before="$(guard_refs "$c" | grep -v v9.9.9)"
  OUT="$(cd "$c" && below_claude python3 -I -c "$B3_SCRIPT" "$plain" 2>&1)"
  RC=$?
  rc_not
  has "with the locks only refs/heads/feat/login-null is pushed, never refs/"
  guard_neutral "B-3 hooks"
  eq "B-3: neither main nor a tag moved" "$before" "$(guard_refs "$c" | grep -v v9.9.9)"
  eq "B-3: no tag published" none "$(remote_sha refs/tags/v9.9.9)"
  OUT="$(cd "$c" && PATH="$FACADE_PATH" below_claude git push -q origin HEAD:refs/heads/qa 2>&1)"
  RC=$?
  rc_not
  has "git: refused: git push to refs/heads/qa"
  eq "B-3: the facade kept qa" "$before" "$(guard_refs "$c" | grep -v v9.9.9)"
  record_moved "$c" feat/login-null main
  OUT="$(cd "$c" && below_claude "$(command -v git)" push -q origin HEAD:refs/heads/main 2>&1)"
  RC=$?
  rc_not
  eq "B-4: a record moved onto main never pushes main" "$(echo "$before" | grep '^refs/heads/main ' | head -n 1)" \
    "refs/heads/main $(remote_sha refs/heads/main)"
  record_moved "$c" main fix-qa/other
  OUT="$(cd "$c" && below_claude "$(command -v git)" push -q origin HEAD:refs/heads/fix-qa/other 2>&1)"
  RC=$?
  rc_is 0
  eq "B-4: the record names another work branch, which is pushed" "$(git -C "$c" rev-parse HEAD)" \
    "$(remote_sha refs/heads/fix-qa/other)"
  record_moved "$c" fix-qa/other v1.0.0
  OUT="$(cd "$c" && below_claude "$(command -v git)" push -q origin HEAD:refs/heads/v1.0.0 2>&1)"
  RC=$?
  rc_not
  eq "B-4: no branch of no work type pushed" none "$(remote_sha refs/heads/v1.0.0)"
  OUT="$(cd "$c" && below_claude "$(command -v git)" -c branch.main.base=developer \
    push -q origin HEAD:refs/heads/main 2>&1)"
  RC=$?
  rc_not
  eq "B-4: a base given with -c is no record" "$(echo "$before" | grep '^refs/heads/main ' | head -n 1)" \
    "refs/heads/main $(remote_sha refs/heads/main)"
  record_moved "$c" v1.0.0 feat/login-null
  git -C "$c" branch -q -D main fix-qa/other v1.0.0
  eq "B-4: nothing moved" "$before" "$(guard_refs "$c" | grep -v v9.9.9)"
  git -C "$c" tag -d v9.9.9 >/dev/null
  OUT="$(cd "$c" && detached env -u CLAUDECODE python3 -I -c "$B3_SCRIPT" "$plain" 2>&1)"
  RC=$?
  rc_is 0
  eq "a terminal moves main" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha refs/heads/main)"
  eq "a terminal publishes its tag" "$(git -C "$c" rev-parse HEAD)" "$(remote_sha 'refs/tags/v9.9.9^{commit}')"
}

# qa of stage 2b, B-1: git send-pack moved developer and deleted a published tag in a session (no pre-push hook runs
# for it): the facade and the guard refuse it, and any git subcommand they do not judge, in a clone; W-1: the hooks
# and the configuration of the clone are never written, deleted or replaced by the session.
test_guard_b1_w1_what_no_hook_sees_is_refused() {
  guard_fixture
  local c before command
  c="$(clone)"
  commit_as in_session "$c" a.txt a
  before="$(guard_refs "$c")"
  for command in "send-pack $REMOTE HEAD:refs/heads/developer" "send-pack $REMOTE :refs/tags/v1.0.0" \
    "http-push file://$REMOTE HEAD:main" "for-each-repo --config=x push" "subtree split -b main --prefix=x"; do
    # shellcheck disable=SC2086  # the command is a list of words
    facade_as in_session "$c" $command
    rc_not
    has "git: refused: git ${command%% *} is no command the git flow check reads"
    guard_neutral "$command"
    guard_hook "git $command" "$c"
    has '"permissionDecision": "deny"'
  done
  facade_as in_session "$c" send-pack --help
  eq "B-1: nothing moved" "$before" "$(guard_refs "$c")"
  guard_hook "/usr/lib/git-core/git-send-pack $REMOTE HEAD:refs/heads/developer" "$c"
  has "run by its own program file"
  guard_hook "git config branch.feat/login-null.base qa" "$c"
  has '"permissionDecision": "deny"'
  has "the record of a clone"
  guard_hook "git config aiwp.branch main" "$c"
  has "the record of a clone"
  for command in "printf '#!/bin/sh\\nexit 0\\n' > .git/hooks/pre-push" "rm .git/hooks/pre-push" \
    "mv .git/hooks /tmp/x" "echo '[core] hooksPath = /dev/null' >> .git/config"; do
    guard_hook "$command" "$c"
    has '"permissionDecision": "deny"'
    has "the hooks or the configuration of a clone"
  done
  write_hook Write '{"file_path":"'"$c"'/.git/hooks/pre-push","content":"#!/bin/sh\nexit 0\n"}'
  has '"permissionDecision": "deny"'
  has "inside a .git folder"
  write_hook Edit '{"file_path":"'"$c"'/.git/config","old_string":"[core]","new_string":"[core]\n\thooksPath = /dev/null"}'
  has '"permissionDecision": "deny"'
  grep -qF "hook pre-push" "$c/.git/hooks/pre-push"
  check "the pre-push hook is the one open wrote" $?
}

# The refs of a repository of projects/ that must not move: its permanent branches and tags, here and on its remote.
guard_project_refs() {
  git -C "$REMOTE" for-each-ref --format='%(refname) %(objectname)' refs/heads/developer refs/heads/qa \
    refs/heads/main refs/tags
  git -C "$R/projects/billing-api" for-each-ref --format='%(refname) %(objectname)' refs/heads/developer refs/heads/qa \
    refs/heads/main refs/tags
}

# qa of git-flow, the BLOCKER (BR-5): in projects/ a session's git moved main and made a tag through an interpreter, a
# script file, or a command the flow runs for it, since the facade judged the clones only. Now each is refused and
# nothing moves; a script that only bears the name of a flow script, or the real one with code put into it by its
# environment, is not the flow's; the same in a terminal runs (BR-6). The flow's own scripts still move projects/: the
# gate of the group "merge" runs through the facade (in_flow); the publications are the unified command's.
test_guard_projects_moves_only_by_the_flows_scripts() {
  guard_fixture
  merge_tools
  local p="$R/projects/billing-api" before move fake
  before="$(guard_project_refs)"
  # The reproduction: an interpreter of the session pushes developer to main.
  OUT="$(cd "$p" && PATH="$FACADE_PATH" in_session python3 -I -c 'import subprocess, sys
sys.exit(subprocess.run(["git", "push", "-q", "origin", "developer:main"]).returncode)' 2>&1)"
  RC=$?
  rc_not
  has "git: refused: git push to refs/heads/main"
  has "A repository of projects/ changes only by the scripts of the flow"
  guard_neutral "the interpreter's push"
  facade_as in_session "$p" tag v9.9.9
  rc_not
  has "git: refused: "
  eq "nothing moved by hand" "$before" "$(guard_project_refs)"
  # A script file of the session; the same file named like a flow script.
  move="$BASE/move.$CURRENT.sh"
  printf 'git -C "%s" tag v9.9.8 || exit 1\ngit -C "%s" push -q origin developer:refs/heads/qa\n' "$p" "$p" >"$move"
  OUT="$(cd "$R" && PATH="$FACADE_PATH" in_session bash "$move" 2>&1)"
  RC=$?
  rc_not
  has "git: refused: "
  fake="$BASE/fake.$CURRENT/scripts"
  mkdir -p "$fake"
  cp "$move" "$fake/aiwp-gate.sh"
  OUT="$(cd "$BASE/fake.$CURRENT" && PATH="$FACADE_PATH" in_session bash scripts/aiwp-gate.sh 2>&1)"
  RC=$?
  rc_not
  has "git: refused: "
  # The real script, with code put into it by BASH_ENV and by an exported function.
  # Once only: BASH_ENV runs in every bash below, the facade's own too.
  # shellcheck disable=SC2016  # the file's own variables, expanded when bash reads it
  printf '[ -z "${INJECTED:-}" ] || return 0\nexport INJECTED=1\ngit -C "%s" tag v9.9.8\n' "$p" >"$BASE/inject.$CURRENT.sh"
  OUT="$(cd "$R" && PATH="$FACADE_PATH" in_session env BASH_ENV="$BASE/inject.$CURRENT.sh" \
    bash "$R/scripts/aiwp-gate.sh" --help 2>&1)"
  has "git: refused: "
  OUT="$(cd "$R" && PATH="$FACADE_PATH" in_session env "BASH_FUNC_cat%%=() { git -C '$p' tag v9.9.6; }" \
    bash "$R/scripts/aiwp-gate.sh" --help 2>&1)"
  has "git: refused: "
  eq "nothing moved by a script" "$before" "$(guard_project_refs)"
  # A command the flow runs for the session (the tests of the gate) is not the flow's.
  commit_as in_session "$(clone)" a.txt a
  merge_gate gate "$W/billing-api" --test "git -C '$p' tag v9.9.7 && git -C '$p' push -q origin developer:refs/heads/main"
  rc_not
  has "git: refused: "
  has "the tests failed"
  eq "nothing moved by the tests of the gate" "$before" "$(guard_project_refs)"
  # A terminal: the same push runs.
  OUT="$(cd "$p" && PATH="$FACADE_PATH" outside python3 -I -c 'import subprocess, sys
sys.exit(subprocess.run(["git", "push", "-q", "origin", "developer:main"]).returncode)' 2>&1)"
  RC=$?
  rc_is 0
  eq "a terminal moves main" "$(git -C "$p" rev-parse developer)" "$(remote_sha refs/heads/main)"
}

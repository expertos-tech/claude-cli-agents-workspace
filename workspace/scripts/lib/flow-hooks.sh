# shellcheck shell=bash
# The hooks folder of a work clone (W-16 of git-flow): open writes the git hooks of a clone (the commit lock, the scans
# before each push, the pushes after a commit) into the clone's own <git dir>/hooks and points the clone's
# core.hooksPath at that folder, so a core.hooksPath of the global configuration never takes them away. Open of a
# clone already open does it again, so a clone opened before a hook existed, or one whose hooks were removed, gets them
# back. Sourced by the maintenance's old command, kept (tests/caw-work-legacy.sh open); the unified command writes
# the hooks of its own clones (workbranch).
#
# The trusted path: the git facade refuses a session's git config of core.hooksPath in a clone, the scripts' own
# included (they run in the session). This writes the clone's own configuration file by path (git config --file, run
# outside any repository), and only ever the value <the clone's git dir>/hooks: it can restore the hooks of a clone,
# never move them elsewhere.

# flow_hooks_dir <clone>
# Prints the hooks folder of a clone (<its git dir>/hooks, made when missing) after pointing its core.hooksPath at it
# (one value, replacing any other the clone's configuration held). Returns 1, saying why on stderr, when it cannot.
flow_hooks_dir() {
  local clone="$1" gitdir hooks
  gitdir="$(git -C "$clone" rev-parse --absolute-git-dir 2>/dev/null)" || {
    echo "not a git repository: $clone" >&2
    return 1
  }
  hooks="$gitdir/hooks"
  mkdir -p "$hooks" || return 1
  if [ "$(git config --file "$gitdir/config" --get-all core.hooksPath 2>/dev/null)" != "$hooks" ]; then
    (cd / && git config --file "$gitdir/config" --replace-all core.hooksPath "$hooks") || {
      echo "core.hooksPath of $clone could not be set to $hooks" >&2
      return 1
    }
  fi
  printf '%s\n' "$hooks"
}

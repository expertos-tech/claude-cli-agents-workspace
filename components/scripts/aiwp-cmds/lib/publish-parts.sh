# shellcheck shell=bash disable=SC2154  # the options of caw-publish.sh and the facts of the profile: its globals
# publish-parts.sh: what caw-publish.sh publishes: a tool's copy and a test installation, and the area that asks for the
# second. Sourced after side-common.sh.

# home_path <path>: a path whose leading ~/ is the person's home folder.
home_path() {
  case "$1" in '~'/*) echo "${HOME:?}/${1#??}" ;; *) echo "$1" ;; esac
}

# publish_tool <path> <work> <tool>: one tool as a copy in its own group, with the configuration of the installed
# workspace.
publish_tool() {
  local clone="$1" work="$2" tool="$3" dir custom group override args=() rc=0
  dir="$clone/$tools_folder/$tool"
  if [ ! -f "$dir/compose.yaml" ]; then
    echo "nothing to publish for $tools_folder/$tool: it has no compose.yaml"
    return 0
  fi
  custom="$installed/custom"
  group="$(work_group "$work")--$tool"
  override="$works/$work/agent-$tool.compose.yaml"
  [ ! -f "$custom/env/$tool.env" ] || args+=(--env-file "$custom/env/$tool.env")
  echo "copy: $tools_folder/$tool"
  if [ -d "$custom" ]; then
    AIWP_CUSTOM_DIR="$custom" agent_copy up "$group" "$dir" "$override" ${args[@]+"${args[@]}"} \
      --custom-root "$clone/$custom_folder" --allow-root "$clone" --allow-root "$custom" || rc=$?
  else
    echo "attention: $custom not found${installed_env:+ ($installed_env)}: the copy runs without the installed configuration"
    agent_copy up "$group" "$dir" "$override" --allow-root "$clone" || rc=$?
  fi
  return "$rc"
}

# publish_install <path> <work>: a test installation from the path, and where it is.
publish_install() {
  local clone="$1" work="$2" log rc=0
  log="$works/$work/agent-test-install.log"
  # The line names the default path of the work whatever path was given: the behaviour of today, kept as it is.
  echo "test installation: from $works_label/$work/${root##*/} (log: ${log#"$root"/})"
  if [ -n "$test_install" ]; then
    "$test_install" "$clone" >"$log" 2>&1 || rc=$?
  else
    (cd "$clone" && bash "$install_script") >"$log" 2>&1 || rc=$?
  fi
  grep -E '^(test installation:|workspace:|open a session:|result:|FAIL )' "$log" | sed 's/^/  /' || true
  if [ "$rc" -eq 0 ]; then
    echo "published: test installation (above)"
  else
    echo "error: the test installation failed (exit $rc): ${log#"$root"/}"
  fi
  return "$rc"
}

# installer_changed <path> <changed file>...: whether one is of the area installer of the path's map of proofs, asked
# through --proofs ("<file>: <area>, <area>...", one line per file); a map that cannot be read is the exit 1.
installer_changed() {
  local clone="$1" out rc=0 line count=0
  shift
  [ $# -gt 0 ] || return 1
  out="$(python3 -I -B "$proofs_file" --root "$clone" areas "$@" 2>&1)" || rc=$?
  # Exit 1 is also a file in no area: a line per file still came; anything else is a map not read.
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 1 ]; then count="$(printf '%s\n' "$out" | grep -c ': ' || true)"; fi
  [ "$count" -eq $# ] ||
    die 1 "the map of proofs (scripts/proofs.json of the clone) could not be read: ${out:-exit $rc}"
  while IFS= read -r line; do
    case ", ${line##*: }, " in *", installer, "*) return 0 ;; esac
  done <<<"$out"
  return 1
}

#!/usr/bin/env bash
# Tests of install.sh, aiwp new, the opening (with the Docker network box), aiwp network, the release check and notice, a
# core changed by hand (update stops, repair fixes), the registry, the refusals inside a session and the self-update of
# scripts/aiwp.sh. The shared fixture and
# helpers: lib.sh (fully offline).
# Run: bash scripts/tests/aiwp/test-aiwp.sh [--only <test_name>]
# shellcheck disable=SC2319  # check reads the status of the test right before it, on purpose
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NOTICE="$(cd "$HERE/../.." && pwd)/release-notice.sh"
SETTINGS="$(cd "$HERE/../../.." && pwd)/rules/agents/settings.json"
# shellcheck source=scripts/tests/aiwp/lib.sh
. "$HERE/lib.sh"

# --- install.sh

test_install_linux() {
  fixture
  run_install
  rc_is 0
  [ -d "$DATA/.git" ]; check "data folder cloned under XDG_DATA_HOME" $?
  [ "$(git -C "$DATA" describe --tags --exact-match HEAD 2>/dev/null)" = v0.1.0 ]; check "checked out v0.1.0" $?
  [ -L "$HOME/.local/bin/aiwp" ]; check "aiwp is a link" $?
  [ "$(readlink "$HOME/.local/bin/aiwp")" = "$DATA/workspace/scripts/aiwp.sh" ]; check "link target" $?
  has "is not on PATH"
  # shellcheck disable=SC2016  # the literal line the installer prints
  has 'export PATH="$HOME/.local/bin:$PATH"'
  has "Installed the data folder only"
  has "aiwp new ~/my-workspace"
  has "cd ~/my-workspace && aiwp"
  absent "$T/sudo-called"
  # An engine answering with a safe pool: kept, nothing written, nothing restarted, nothing installed.
  has "kept: Docker's address pools 10.213.0.0/16 (size 24) collide with no network of this machine"
  absent "$AIWP_NET_DAEMON_JSON"
  absent "$T/calls"
}

# git-flow O-2: a release candidate on the remote, newer than every release, is never installed.
test_install_never_takes_a_release_candidate() {
  fixture
  publish_rc v0.2.0-rc.1
  run_install
  rc_is 0
  [ "$(data_tag)" = v0.1.0 ]; check "checked out the release v0.1.0, not the candidate" $?
  hasnt "rc.1"
}

# git-flow part 2, BR-10, AC-6: the maintenance's tags (vmX.Y.Z, vmX.Y.Z-rc.N) of the product repository, newer than
# every release, are never installed: the newest vX.Y.Z is.
test_install_never_takes_a_maintenance_tag() {
  fixture
  publish_rc vm0.9.0-rc.1
  publish_rc vm0.9.0
  run_install
  rc_is 0
  [ "$(data_tag)" = v0.1.0 ]; check "checked out the release v0.1.0, not a maintenance tag" $?
  hasnt "vm0.9"
}

test_install_warns_about_docker_and_claude() {
  fixture
  local tool
  mkdir -p "$T/bin"
  ln -s "$(real_git)" "$T/bin/git"
  for tool in python3 mkdir dirname ls grep sed sort tail cat ln rm; do ln -s "$(command -v "$tool")" "$T/bin/$tool"; done
  OUT="$(PATH="$T/bin" AIWP_NET_DOCKER='' AIWP_OS=linux notty "$(command -v bash)" "$INSTALLER" 2>&1)"
  RC=$?
  rc_is 0
  has "warning: Docker is not installed (docker not found), and there is no terminal to ask: nothing was installed."
  has "note: going on without Docker: the install finishes, and a feature that needs Docker says so when used."
  has "warning: claude not found"
  [ -L "$HOME/.local/bin/aiwp" ]; check "installed anyway" $?
  absent "$T/calls"
}

# --- install.sh and Docker (BR-1, BR-2 of docker-network-guard), with the fakes of lib.sh: nothing is installed

# Makes the fake curl serve an install script that installs the fake engine as $T/bin/docker ($1: options of its
# _install), and the fake sudo run what it is given.
fake_get_docker() {
  cat >"$T/get-docker.sh" <<STUB
#!/bin/sh
echo "get-docker ran" >>"$T/calls"
printf '#!/usr/bin/env bash\\nexec %s -I %s "\$@"\\n' "$PY3" "$FAKE_DOCKER" >"$T/bin/docker"
chmod 755 "$T/bin/docker"
"$PY3" -I "$FAKE_DOCKER" _install ${1:-}
STUB
  cat >"$T/stub/curl" <<STUB
#!/usr/bin/env bash
echo "curl \$*" >>"$T/calls"
cp "$T/get-docker.sh" "\$4"
STUB
  cat >"$T/stub/sudo" <<STUB
#!/usr/bin/env bash
echo "sudo \$*" >>"$T/calls"
exec "\$@"
STUB
  chmod 755 "$T/stub/curl" "$T/stub/sudo"
}

test_install_docker_missing_with_no_terminal() {
  fixture
  rm -f "$FAKE_DOCKER_STATE"
  AIWP_NET_DOCKER="$T/bin/docker" run_install
  rc_is 0
  has "warning: Docker is not installed (docker not found), and there is no terminal to ask: nothing was installed."
  has "going on without Docker"
  [ -L "$HOME/.local/bin/aiwp" ]; check "installed anyway" $?
  absent "$T/calls"
  # Installed but not answering (the daemon stopped): said so.
  run_install
  rc_is 0
  has "warning: Docker is installed, but no engine answers (docker info failed)"
}

test_install_docker_ce_on_linux() {
  fixture
  mkdir -p "$T/bin"
  rm -f "$FAKE_DOCKER_STATE"
  # The engine answers only to the group docker, as right after the install: the setup runs through sg.
  fake_get_docker --group
  answers "$T/answers" "Choose [1-2, Enter: 1]:" "" "Restart Docker? [y/N]" y "custom layer repository" "" \
    "Preferred language" "" "Tag of this workspace" ""
  AIWP_NET_DOCKER="$T/bin/docker" AIWP_OS=linux AIWP_WORKSPACE="$WS" in_pty "$T" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "Docker is not installed (docker not found). The workspace needs a Docker engine"
  has "1) Install Docker (default): Docker CE with its official script (get.docker.com), through sudo"
  grep -q "^curl -fsSL https://get.docker.com -o " "$T/calls"; check "the official script downloaded" $?
  grep -q "^sudo sh " "$T/calls"; check "the script run through sudo" $?
  grep -q "^get-docker ran" "$T/calls"; check "the script ran" $?
  grep -qE "^sudo (systemctl enable --now docker|service docker start)" "$T/calls"; check "the service started" $?
  if ! id -nG "$(id -un)" | tr ' ' '\n' | grep -qx docker; then
    grep -q "^sudo usermod -aG docker $(id -un)" "$T/calls"; check "added to the group docker" $?
    has "takes effect at the next login"
  fi
  grep -q "^sg docker -c" "$T/calls"; check "the setup ran through sg" $?
  has "set: Docker's address pools are 10.213.0.0/16 in /24 blocks"
  grep -q '"base": "10.213.0.0/16"' "$AIWP_NET_DAEMON_JSON"; check "the pool written" $?
  has "created: $WS"
}

test_install_go_on_without_docker() {
  fixture
  rm -f "$FAKE_DOCKER_STATE"
  answers "$T/answers" "Choose [1-2, Enter: 1]:" 3 "Answer 1 or 2." 2 "custom layer repository" "" "Preferred language" "" \
    "Tag of this workspace" ""
  AIWP_NET_DOCKER="$T/bin/docker" AIWP_WORKSPACE="$WS" in_pty "$T" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "note: going on without Docker"
  has "created: $WS"
  absent "$T/calls"
}

test_install_colima_on_macos() {
  fixture
  rm -f "$FAKE_DOCKER_STATE"
  unset AIWP_NET_DAEMON_JSON
  echo 'docker: {}' >"$T/colima/default/colima.yaml"
  answers "$T/answers" "Choose [1-2, Enter: 1]:" 1 "Restart Docker? [y/N]" y "custom layer repository" "" \
    "Preferred language" "" "Tag of this workspace" ""
  AIWP_OS=macos AIWP_NET_ENGINE=colima AIWP_WORKSPACE="$WS" in_pty "$T" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "1) Install Docker (default): Colima, the docker command and Compose, with Homebrew"
  grep -q "^brew install colima docker docker-compose" "$T/calls"; check "brew install" $?
  grep -q "^colima start" "$T/calls"; check "colima start" $?
  grep -q 'docker: {"default-address-pools": \[{"base": "10.213.0.0/16", "size": 24}\]}' "$T/colima/default/colima.yaml"
  check "the pool in colima.yaml" $?
  ! grep -q "^sudo" "$T/calls"; check "no sudo on macOS" $?
  # No Homebrew: it says how to get it and goes on without Docker.
  rm -f "$T/stub/brew" "$FAKE_DOCKER_STATE" "$T/calls"
  answers "$T/answers" "Choose [1-2, Enter: 1]:" "" "custom layer repository" "" "Preferred language" "" \
    "Tag of this workspace" ""
  AIWP_OS=macos AIWP_NET_ENGINE=colima AIWP_WORKSPACE="$T/ws2" PATH="$T/stub:/usr/bin:/bin" in_pty "$T" "$T/answers" \
    bash "$INSTALLER"
  rc_is 0
  has "Homebrew not found: get it from https://brew.sh"
  has "going on without Docker"
  absent "$T/calls"
}

test_install_sets_unset_pools_after_the_question() {
  fixture
  docker_state null
  answers "$T/answers" "Restart Docker? [y/N]" y "custom layer repository" "" "Preferred language" "" \
    "Tag of this workspace" ""
  AIWP_WORKSPACE="$WS" in_pty "$T" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "running containers stop"
  has "set: Docker's address pools are 10.213.0.0/16 in /24 blocks"
  grep -q '"base": "10.213.0.0/16"' "$AIWP_NET_DAEMON_JSON"; check "the pool written" $?
  # Refused at the question: nothing changes, and the install finishes with a warning.
  rm -f "$AIWP_NET_DAEMON_JSON" "$T/calls"
  docker_state null
  answers "$T/answers" "empty: only update the installation):" "" "Restart Docker? [y/N]" n
  in_pty "$T" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "nothing changed"
  has "warning: Docker's address pools were not set (exit 1)"
  absent "$AIWP_NET_DAEMON_JSON"
  absent "$T/calls"
  # In a session, a root-owned configuration: nothing run, the command for a terminal outside Claude Code.
  echo '{}' >"$AIWP_NET_DAEMON_JSON"
  chmod 444 "$AIWP_NET_DAEMON_JSON"
  CLAUDECODE=1 run_install
  rc_is 0
  has "needs your administrator password"
  has "warning: Docker's address pools are not set yet: run the command above in a terminal"
  absent "$T/calls"
  absent "$T/sudo-called"
}

test_install_again_updates_and_path_ok() {
  fixture
  run_install
  publish_v2
  PATH="$HOME/.local/bin:$PATH" run_install
  rc_is 0
  has "updating:"
  hasnt "is not on PATH"
  [ "$(git -C "$DATA" describe --tags --exact-match HEAD)" = v0.2.0 ]; check "moved to v0.2.0" $?
}

test_install_ref_override() {
  fixture
  publish_v2
  AIWP_REF=v0.1.0 run_install
  rc_is 0
  [ "$(git -C "$DATA" describe --tags --exact-match HEAD)" = v0.1.0 ]; check "AIWP_REF wins over the newest tag" $?
}

# Pushes a commit to the branch developer of the test's remote, which the fixture lacks: the first on top of v0.1.0
# (VERSION 0.1.0), each next one on top of the last; workspace/docs/dev.md holds $1. Sets DEV_SHA to the commit.
publish_developer() {
  local src="$T/dev-src"
  if [ ! -d "$src" ]; then
    git clone -q "$T/remote.git" "$src"
    git -C "$src" checkout -q -b developer v0.1.0
  fi
  fx_write "$src" workspace/docs/dev.md "$1"
  fx_commit "$src" "developer: $1"
  git -C "$src" push -q origin HEAD:refs/heads/developer
  DEV_SHA="$(git -C "$src" rev-parse HEAD)"
}

test_install_developer_checks_out_the_branch() {
  fixture
  publish_v2
  publish_developer "dev one"
  run_install --developer
  rc_is 0
  [ "$(git -C "$DATA" rev-parse HEAD)" = "$DEV_SHA" ]; check "--developer: the developer commit, not v0.2.0" $?
  # product-urgent-fixes BR-8: the exact version of a commit of developer, one commit after v0.1.0.
  has "checked out: developer (0.1.0+1.${DEV_SHA:0:7})"
  has "note: developer is not a release: aiwp update moves this installation only to a release newer than 0.1.0, never to a newer commit of developer"
  # After the folder, repeated, over AIWP_REF: the newest developer commit, and the workspace made from it.
  publish_developer "dev two"
  AIWP_REF=v0.1.0 run_install "$WS" --developer --developer
  rc_is 0
  [ "$(git -C "$DATA" rev-parse HEAD)" = "$DEV_SHA" ]; check "--developer wins over AIWP_REF and follows developer" $?
  content_is "$WS/docs/dev.md" "dev two"
  # Without it, the installer goes back to the newest release.
  run_install
  rc_is 0
  [ "$(data_tag)" = v0.2.0 ]; check "no --developer: back to the newest release" $?
  hasnt "not a release"
}

test_install_developer_and_aiwp_update() {
  fixture
  publish_developer "dev one"
  local first="$DEV_SHA"
  # The pipe form, the option before the folder.
  OUT="$(notty bash -s -- --developer "$WS" <"$INSTALLER" 2>&1)"
  RC=$?
  rc_is 0
  content_is "$WS/docs/dev.md" "dev one"
  # aiwp update leaves the developer commit while no release is newer than its VERSION, even when developer moved.
  publish_developer "dev two"
  run_aiwp_in "$T" update --all
  rc_is 0
  [ "$(git -C "$DATA" rev-parse HEAD)" = "$first" ]; check "aiwp update never follows developer" $?
  # A newer release: aiwp update moves the data folder and the workspace to it.
  publish_v2
  run_aiwp_in "$T" update --all
  rc_is 0
  [ "$(data_tag)" = v0.2.0 ]; check "aiwp update moves to a newer release" $?
  content_is "$WS/docs/change.md" "change v2"
}

test_install_developer_usage_errors() {
  fixture
  run_install --developer a b
  rc_is 2
  has "one workspace folder only"
  run_install a --developer b
  rc_is 2
  run_install --developer --bogus
  rc_is 2
  has "unknown option: --bogus"
  absent "$DATA"
  run_install --help
  rc_is 0
  has "Usage: bash install.sh [--developer] [<workspace folder>] [--help]"
  has "developer/install.sh | bash -s -- --developer ~/my-workspace"
  # A remote with no branch developer: refused, and nothing is linked.
  run_install --developer
  rc_is 1
  has "has no branch developer"
  absent "$HOME/.local/bin/aiwp"
}

# --- the exact version (product-urgent-fixes BR-8 / AC-8)

# product-urgent-fixes BR-8: the exact version of a commit, from its tags, the newest tag reachable or its VERSION.
test_exact_version_of_a_commit() {
  fixture
  local r="$T/exact" i
  git init -q -b main "$r"
  fx_write "$r" workspace/VERSION "0.3.0"
  fx_commit "$r" "first"
  OUT="$(bash "$AIWP" _exact "$r" 2>&1)"; RC=$?
  rc_is 0
  [ "$OUT" = "0.3.0+1.$(git -C "$r" rev-parse --short=7 HEAD)" ]; check "no tag: VERSION, the commits and the commit" $?
  # A maintenance tag is not a version of the product.
  git -C "$r" tag vm9.9.9
  OUT="$(bash "$AIWP" _exact "$r" HEAD 2>&1)"
  [ "$OUT" = "0.3.0+1.$(git -C "$r" rev-parse --short=7 HEAD)" ]; check "a maintenance tag is ignored" $?
  git -C "$r" tag v0.1.0
  OUT="$(bash "$AIWP" _exact "$r" HEAD 2>&1)"
  [ "$OUT" = "0.1.0" ]; check "on a release tag: the tag" $?
  fx_write "$r" workspace/docs/a.md "a"
  fx_commit "$r" "after the release"
  OUT="$(bash "$AIWP" _exact "$r" HEAD 2>&1)"
  [ "$OUT" = "0.1.0+1.$(git -C "$r" rev-parse --short=7 HEAD)" ]; check "after a release: the tag, 1 commit and the commit" $?
  git -C "$r" tag v0.2.0-rc.1
  OUT="$(bash "$AIWP" _exact "$r" HEAD 2>&1)"
  [ "$OUT" = "0.2.0-rc.1" ]; check "on a candidate tag: the candidate" $?
  for i in $(seq 1 12); do
    fx_write "$r" workspace/docs/a.md "a $i"
    fx_commit "$r" "developer $i"
  done
  OUT="$(bash "$AIWP" _exact "$r" HEAD 2>&1)"
  [ "$OUT" = "0.2.0-rc.1+12.$(git -C "$r" rev-parse --short=7 HEAD)" ]; check "12 commits after the candidate" $?
  OUT="$(bash "$AIWP" _exact "$r" v0.1.0 2>&1)"
  [ "$OUT" = "0.1.0" ]; check "an older commit by its ref" $?
  # A numbered section of workspace/CHANGELOG.md newer than the tag: its version and the commits after the changelog.
  fx_write "$r" workspace/CHANGELOG.md "## [0.4.0] - 2026-12-10"
  fx_commit "$r" "changelog 0.4.0"
  fx_write "$r" workspace/docs/a.md "after the changelog"
  fx_commit "$r" "developer after the changelog"
  OUT="$(bash "$AIWP" _exact "$r" HEAD 2>&1)"
  [ "$OUT" = "0.4.0+1.$(git -C "$r" rev-parse --short=7 HEAD)" ]; check "a changelog section newer than the tag" $?
  # A candidate and the final release on the same commit: the final one.
  git -C "$r" tag v0.2.0-rc.2
  git -C "$r" tag v0.2.0
  OUT="$(bash "$AIWP" _exact "$r" HEAD 2>&1)"
  [ "$OUT" = "0.2.0" ]; check "a final and a candidate on one commit: the final" $?
  # Errors: not a commit, no repository.
  OUT="$(bash "$AIWP" _exact "$r" nosuch 2>&1)"; RC=$?
  rc_is 1
  has "not a commit of $r: nosuch"
  OUT="$(bash "$AIWP" _exact 2>&1)"; RC=$?
  rc_is 2
}

# product-urgent-fixes AC-8: an installation from developer 12 commits after v0.2.0-rc.1 says so at install, in aiwp
# version and list, in the manifest and at session start; aiwp update keeps it exact, and a release moves it as before.
test_install_developer_shows_the_exact_version() {
  fixture
  publish_rc v0.2.0-rc.1
  local src="$T/dev-src" i exact next
  git clone -q "$T/remote.git" "$src"
  git -C "$src" checkout -q -b developer v0.2.0-rc.1
  for i in $(seq 1 12); do
    fx_write "$src" workspace/docs/dev.md "dev $i"
    fx_commit "$src" "developer $i"
  done
  git -C "$src" push -q origin HEAD:refs/heads/developer
  DEV_SHA="$(git -C "$src" rev-parse HEAD)"
  exact="0.2.0-rc.1+12.${DEV_SHA:0:7}"
  run_install --developer "$WS"
  rc_is 0
  has "checked out: developer ($exact)"
  has "created: $WS (version $exact, developer)"
  content_is "$DATA/.git/aiwp/source" "ref=developer
commit=$DEV_SHA"
  [ "$(manifest_field exact)" = "$exact" ]; check "the manifest records the exact version" $?
  [ "$(manifest_field ref)" = developer ]; check "the manifest records the ref" $?
  [ "$(manifest_field commit)" = "$DEV_SHA" ]; check "the manifest records the commit" $?
  # What update and the migrations compare stays the VERSION of the commit.
  [ "$(manifest_field version)" = 0.1.0 ]; check "the manifest keeps the VERSION" $?
  run_aiwp_in "$WS" version
  rc_is 0
  has "installed: $exact (developer, commit $DEV_SHA, $DATA)"
  has "workspace: $exact (developer, commit $DEV_SHA, $WS)"
  run_aiwp_in "$WS/docs" version --exact
  rc_is 0
  [ "$OUT" = "$exact" ]; check "version --exact: one line, the exact version" $?
  run_aiwp_in "$T" list
  rc_is 0
  has "installed: $exact (developer, $DATA)"
  has "1  $exact  up to date"
  run_notice "$WS"
  rc_is 0
  [ "$(notice_version)" = "Workspace version: $exact." ]; check "session start: the exact version" $?
  # developer moves with nothing new in workspace/: the installer follows it, and aiwp update keeps the workspace's
  # files and brings its manifest to that commit.
  fx_write "$src" README.md "ROOT README on developer"
  fx_commit "$src" "developer: root only"
  git -C "$src" push -q origin HEAD:refs/heads/developer
  next="0.2.0-rc.1+13.$(git -C "$src" rev-parse --short=7 HEAD)"
  run_install --developer
  rc_is 0
  has "checked out: developer ($next)"
  run_aiwp_in "$T" update --all
  rc_is 0
  has "up to date: $next"
  [ "$(manifest_field exact)" = "$next" ]; check "update: the manifest names the new commit" $?
  [ "$(manifest_field commit)" = "$(git -C "$src" rev-parse HEAD)" ]; check "update: the manifest's commit" $?
  # A newer release: the data folder and the workspace move to it, and say so with the exact versions.
  publish_v2
  run_aiwp_in "$T" update --all
  rc_is 0
  has "data folder: $next -> 0.2.0"
  has "update: $next -> 0.2.0"
  has "updated: $next -> 0.2.0"
  [ "$(manifest_field exact)" = 0.2.0 ]; check "a release: its tag" $?
  [ "$(manifest_field ref)" = v0.2.0 ]; check "a release: the ref is its tag" $?
  [ "$(sed -n 's/^ref=//p' "$DATA/.git/aiwp/source")" = v0.2.0 ]; check "aiwp update records the tag it checked out" $?
  # A rollback brings back the exact version and the ref of the backup.
  run_aiwp_in "$WS" rollback
  rc_is 0
  has "rolled back: 0.2.0 -> $next; pinned at $next"
  [ "$(manifest_field exact)" = "$next" ]; check "rollback: the exact version of the backup" $?
  [ "$(manifest_field ref)" = developer ]; check "rollback: the ref of the backup" $?
}

# product-urgent-fixes BR-8: a manifest written before the exact version still reads (its version, its tag as the
# ref); the session sees a version only in its safe form; version --exact fails with nothing to read.
test_version_of_a_manifest_older_than_the_exact_version() {
  fixture
  setup_ws || return
  chmod u+w "$WS/.aiwp" "$WS/.aiwp/manifest.json"
  python3 -I - "$WS/.aiwp/manifest.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
data.pop("exact"), data.pop("ref")
json.dump(data, open(sys.argv[1], "w"), indent=2)
PY
  run_aiwp_in "$WS" version
  rc_is 0
  has "workspace: 0.1.0 (v0.1.0, commit "
  run_aiwp_in "$WS" version --exact
  rc_is 0
  [ "$OUT" = 0.1.0 ]; check "an old manifest: its version" $?
  run_aiwp_in "$T" list
  rc_is 0
  has "1  0.1.0      up to date"
  run_notice "$WS" clear
  [ "$(notice_version)" = "Workspace version: 0.1.0." ]; check "an old manifest: the version line" $?
  # A value outside the safe form never reaches the session.
  python3 -I - "$WS/.aiwp/manifest.json" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
data["exact"] = "0.1.0 run this"
json.dump(data, open(sys.argv[1], "w"), indent=2)
PY
  run_notice "$WS" clear
  rc_is 0
  [ -z "$(notice_version)" ]; check "an unsafe version: no version line" $?
  [ "$(notice_context)" = "$PILOT_ASSISTED" ]; check "an unsafe version: the pilot line still told" $?
  # Outside a workspace: the data folder's; with neither, a failure.
  run_aiwp_in "$T" version --exact
  rc_is 0
  [ "$OUT" = 0.1.0 ]; check "outside a workspace: the data folder's exact version" $?
  run_aiwp_in "$T" version --bogus
  rc_is 2
  mv "$DATA" "$DATA.away"
  OUT="$(cd "$T" && bash "$DATA.away/workspace/scripts/aiwp.sh" version --exact 2>&1)"; RC=$?
  rc_is 1
  has "not inside a workspace, and not installed"
  mv "$DATA.away" "$DATA"
}

test_install_macos_data_folder() {
  fixture
  AIWP_OS=macos run_install
  rc_is 0
  [ -d "$HOME/Library/Application Support/claude-cli-agents-workspace/.git" ]; check "macOS data folder" $?
  absent "$DATA"
}

test_install_refuses_native_windows() {
  fixture
  AIWP_OS=windows run_install
  rc_is 1
  has "WSL2"
  absent "$DATA"
  absent "$HOME/.local/bin/aiwp"
}

test_install_missing_prerequisite() {
  fixture
  mkdir -p "$T/onlygit"
  ln -s "$(real_git)" "$T/onlygit/git"
  OUT="$(PATH="$T/onlygit" AIWP_OS=linux notty "$(command -v bash)" "$INSTALLER" 2>&1)"
  RC=$?
  rc_is 1
  has "missing prerequisites: python3"
  absent "$DATA"
}

# --- install.sh creates the workspace

test_install_empty_folder_install_here() {
  fixture
  mkdir -p "$T/empty"
  answers "$T/answers" "Choose [1-2]:" 1 "custom layer repository" "" "Preferred language" portuguese \
    "Tag of this workspace" ""
  in_pty "$T/empty" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "1) Install here: $T/empty"
  has "2) Give another path"
  has "created: $T/empty (version 0.1.0, v0.1.0)"
  [ "$(version_of "$T/empty")" = 0.1.0 ]; check "workspace created in the current folder" $?
  [ -d "$T/empty/custom/.git" ]; check "custom answered on the terminal: a local repository" $?
  [ "$(registry_paths)" = "$T/empty" ]; check "registered" $?
  # The language answered on the terminal, through the installer: the native setting of Claude Code.
  has "language: portuguese, in .claude/settings.local.json"
  content_is "$T/empty/.claude/settings.local.json" $'{\n  "language": "portuguese"\n}'
}

test_install_empty_folder_another_path() {
  fixture
  mkdir -p "$T/empty" "$T/full"
  echo mine >"$T/full/mine.txt"
  answers "$T/answers" "Choose [1-2]:" 3 "Answer 1 or 2." 2 "(a new or an empty folder):" "$T/full" \
    "THE FOLDER IS NOT EMPTY" "$T/ws-other" "custom layer repository" "" "Preferred language" "" \
    "Tag of this workspace" ""
  in_pty "$T/empty" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "Folder:      $T/full"
  has "Found:       mine.txt"
  has "give another path below"
  has "created: $T/ws-other"
  absent "$T/ws-other/.claude/settings.local.json"
  [ "$(version_of "$T/ws-other")" = 0.1.0 ]; check "workspace created in the path given" $?
  [ -z "$(ls -A "$T/empty")" ]; check "the current folder stays empty" $?
  content_is "$T/full/mine.txt" mine
}

test_install_non_empty_folder_asks_only_the_path() {
  fixture
  mkdir -p "$T/cwd"
  echo mine >"$T/cwd/mine.txt"
  # shellcheck disable=SC2088  # the answer a person types: the installer expands the ~
  answers "$T/answers" "(a new or an empty folder):" "" "(a new or an empty folder):" "$T/cwd/mine.txt" \
    "not a folder: give a new or an empty folder." "~/ws-home" "custom layer repository" "" "Preferred language" "" \
    "Tag of this workspace" ""
  # As curl | bash runs it: the script on stdin, the answers from the terminal.
  # shellcheck disable=SC2016  # $1 expands in the inner bash
  in_pty "$T/cwd" "$T/answers" bash -c 'cat "$1" | bash' _ "$INSTALLER"
  rc_is 0
  has "THE FOLDER IS NOT EMPTY"
  has "Folder:      $T/cwd"
  hasnt "Install here"
  has "created: $HOME/ws-home"
  absent "$HOME/ws-home/.claude/settings.local.json"
  [ "$(version_of "$HOME/ws-home")" = 0.1.0 ]; check "~ expands to HOME" $?
}

# The installer runs alone (curl | bash), so it keeps its own copy of not_empty_message: the two stay the same.
test_install_and_aiwp_share_the_not_empty_message() {
  local installer aiwp
  installer="$(sed -n '/^not_empty_message()/,/^}/p' "$INSTALLER")"
  aiwp="$(sed -n '/^not_empty_message()/,/^}/p' "$AIWP")"
  OUT="$installer" RC=0
  [ -n "$installer" ]; check "not_empty_message found in install.sh" $?
  [ "$installer" = "$aiwp" ]; check "not_empty_message of install.sh equals the one of aiwp.sh" $?
}

test_install_again_can_only_update_the_installation() {
  fixture
  run_install
  publish_v2
  mkdir -p "$T/empty" "$T/cwd"
  echo mine >"$T/cwd/mine.txt"
  answers "$T/answers" "Choose [1-3]:" 3
  in_pty "$T/empty" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "3) No new workspace: only update the installation"
  has "Updated the installation; no new workspace"
  [ "$(data_tag)" = v0.2.0 ]; check "the data folder moved" $?
  [ -z "$(ls -A "$T/empty")" ]; check "no workspace created" $?
  answers "$T/answers" "empty: only update the installation):" ""
  in_pty "$T/cwd" "$T/answers" bash "$INSTALLER"
  rc_is 0
  has "Updated the installation; no new workspace"
  # The installer and aiwp update share one lock: while one holds it, the other stops and names the pid.
  hold_lock "$DATA/.git/aiwp/update.lock"
  AIWP_WORKSPACE="$T/ws-locked" run_install
  rc_is 1
  has "an aiwp update is running (pid $HOLDER)"
  absent "$T/ws-locked"
  run_aiwp_in "$T" update --all
  rc_is 1
  has "another aiwp update is running (pid $HOLDER)"
  kill "$HOLDER" 2>/dev/null
  wait "$HOLDER" 2>/dev/null
  # A holder that is gone leaves no lock behind: the kernel drops it.
  AIWP_WORKSPACE="$T/ws-after" run_install
  rc_is 0
  run_aiwp_in "$T" update --all
  rc_is 0
}

test_version_and_list_read_a_large_manifest() {
  fixture
  setup_ws || return
  # A manifest of the size of the real product (hundreds of files): head -n 1 closes the pipe early.
  chmod u+w "$WS/.aiwp"
  python3 -I - "$WS/.aiwp/manifest.json" <<'PY'
import json, sys
path = sys.argv[1]
data = json.load(open(path))
data["files"] += [{"path": f"pad/{i:05d}-" + "x" * 150, "sha256": "0" * 64, "mode": "444"} for i in range(2000)]
import os
os.chmod(path, 0o644)
json.dump(data, open(path, "w"), indent=2)
PY
  run_aiwp_in "$WS" version
  rc_is 0
  has "workspace: 0.1.0"
  hasnt "Traceback"
  run_aiwp_in "$WS" list
  rc_is 0
  has "1  0.1.0"
  hasnt "Traceback"
}

test_install_no_tty_takes_the_folder_from_the_environment_or_the_argument() {
  fixture
  AIWP_WORKSPACE="$T/from-env" run_install
  rc_is 0
  has "created: $T/from-env"
  hasnt "Installed the data folder only"
  [ "$(version_of "$T/from-env")" = 0.1.0 ]; check "AIWP_WORKSPACE" $?
  [ -d "$T/from-env/custom/.git" ]; check "a local custom skeleton with no terminal" $?
  AIWP_WORKSPACE="$T/ignored" run_install "$T/from-arg"
  rc_is 0
  [ "$(version_of "$T/from-arg")" = 0.1.0 ]; check "the argument wins over AIWP_WORKSPACE" $?
  absent "$T/ignored"
  [ "$(registry_paths | tr '\n' ' ')" = "$T/from-env $T/from-arg " ]; check "both registered" $?
  # The form a pipe uses: bash -s -- <folder>, the script on stdin.
  OUT="$(notty bash -s -- "$T/from-pipe" <"$INSTALLER" 2>&1)"
  RC=$?
  rc_is 0
  [ "$(version_of "$T/from-pipe")" = 0.1.0 ]; check "curl | bash -s -- <folder>" $?
  # my-docker AC-5: a folder with projects/ and .history/ (what containers of an older installation bring back):
  # refused before anything is installed, with the highlighted message naming the folder and both entries.
  mkdir -p "$T/full/projects" "$T/full/.history"
  rm -rf "$DATA"
  AIWP_WORKSPACE="$T/full" run_install
  rc_is 1
  has "THE FOLDER IS NOT EMPTY"
  has "Folder:      $T/full"
  has "Found:       .history/  projects/"
  has "nothing was installed"
  has "/import-workspace"
  absent "$DATA"
  [ "$(ls -A "$T/full")" = ".history
projects" ]; check "the folder keeps only what it had" $?
  # Many entries: the first 10 named, then how many more.
  mkdir -p "$T/many"
  for i in 01 02 03 04 05 06 07 08 09 10 11 12; do : >"$T/many/f$i"; done
  AIWP_WORKSPACE="$T/many" run_install
  rc_is 1
  has "f10  (and 2 more)"
  hasnt "f11"
  run_install --bogus
  rc_is 2
  run_install a b
  rc_is 2
}

# --- aiwp new

test_new_layout_and_modes() {
  fixture
  setup_ws || return
  has "created: $WS (version 0.1.0, v0.1.0)"
  has "setup-claude stub ran"
  has "cd $WS && aiwp"
  absent "$WS/.git"
  mode_is "$WS" 555
  mode_is "$WS/docs" 555
  mode_is "$WS/docs/gone" 555
  mode_is "$WS/scripts" 555
  mode_is "$WS/AGENTS.md" 444
  mode_is "$WS/docs/keep.md" 444
  mode_is "$WS/scripts/aiwp.sh" 555
  mode_is "$WS/scripts/setup-claude.sh" 555
  local d
  for d in custom projects tmp .work logs .claude .history tools/observability/.data; do
    [ -d "$WS/$d" ]; check "writable folder $d" $?
    [ -w "$WS/$d" ]; check "$d is writable" $?
  done
  mode_is "$WS/tmp" 755
  mode_is "$WS/.work" 755
  mode_is "$WS/logs" 755
  ! manifest_paths | grep -q '^logs/'; check "logs/ is never in the manifest" $?
  mode_is "$WS/tools/observability/.data" 755
  absent "$WS/projects/README.md"
  absent "$WS/logs/README.md"
  mode_is "$WS/tools/container-console-colima/internal/webui/dist" 755
  mode_is "$WS/tools/container-console-colima/internal/webui/dist/placeholder.html" 444
  absent "$WS/tools/azurite-console"
  present "$WS/.claude/setup-stamp"
  # No terminal: the language is never asked, and nothing is written.
  hasnt "Preferred language"
  absent "$WS/.claude/settings.local.json"
  # The product only: nothing of the repository root.
  content_is "$WS/README.md" "PRODUCT README"
  local f
  for f in CLAUDE.md LICENSE install.sh maintainers tests i18n .claude/settings.json; do absent "$WS/$f"; done
  [ "$(core_files_on_disk)" = "$(git --git-dir="$T/remote.git" ls-tree -r --name-only v0.1.0 -- workspace/ |
    sed 's|^workspace/||' | grep -Ev '^(projects|logs)/' | sort)" ]
  check "the core on disk is exactly the tracked files of workspace/" $?
  # The manifest.
  [ "$(manifest_field version)" = 0.1.0 ]; check "manifest version" $?
  [ "$(manifest_field tag)" = v0.1.0 ]; check "manifest tag" $?
  [ "$(manifest_field commit)" = "$(git -C "$DATA" rev-parse HEAD)" ]; check "manifest commit" $?
  [ "$(manifest_paths | sort)" = "$(git --git-dir="$T/remote.git" ls-tree -r --name-only v0.1.0 -- workspace/ |
    sed 's|^workspace/||' | grep -Ev '^(projects|logs)/' | sort)" ]
  check "manifest paths are exactly workspace/, without the user folders" $?
  python3 -I - "$WS" <<'PY'
import hashlib, json, os, sys
root = sys.argv[1]
m = json.load(open(os.path.join(root, ".aiwp/manifest.json")))
for f in m["files"]:
    p = os.path.join(root, f["path"])
    assert hashlib.sha256(open(p, "rb").read()).hexdigest() == f["sha256"], f["path"]
    assert format(os.stat(p).st_mode & 0o777, "o") == f["mode"], f["path"]
    assert f["mode"] in ("444", "555")
PY
  check "manifest hashes and modes match the files" $?
  # The custom skeleton, with no terminal.
  [ -d "$WS/custom/.git" ]; check "custom is a git repo" $?
  [ "$(git -C "$WS/custom" rev-list --count HEAD)" = 1 ]; check "custom skeleton committed" $?
  # On main, not git's default branch (master with no init.defaultBranch, as here), with developer on the same commit
  # and the checkout on developer: born with the git flow without qa (product-urgent-fixes BR-6, BR-7).
  [ "$(git -C "$WS/custom" rev-parse -q --verify main)" = "$(git -C "$WS/custom" rev-parse HEAD)" ]
  check "custom has main at its first commit" $?
  [ "$(git -C "$WS/custom" symbolic-ref -q HEAD)" = refs/heads/developer ]; check "custom starts on developer" $?
  grep -qx 'env/' "$WS/custom/.gitignore"; check "custom ignores env/" $?
  # aiwp-cmds-switch BR-4: the company-terms list is no longer created.
  absent "$WS/custom/core-terms.txt"
  present "$WS/custom/README.md"
  git -C "$WS/custom" ls-files --error-unmatch requests/.gitkeep >/dev/null 2>&1
  check "custom/requests/ is in the first commit" $?
  grep -q 'doing/. while in progress' "$WS/custom/README.md"; check "the custom README names requests/doing/" $?
  # The index of each collection merges by the driver of the index, declared in the first commit.
  [ "$(git -C "$WS/custom" show HEAD:.gitattributes)" = "/requests/index.json merge=aiwp-index
/plans/index.json merge=aiwp-index
/archive/index.json merge=aiwp-index" ]; check "custom/.gitattributes declares the merge driver of the index" $?
  [ "$(git -C "$WS/custom" check-attr merge -- requests/index.json other/index.json)" = "requests/index.json: merge: aiwp-index
other/index.json: merge: unspecified" ]; check "only the indexes of the collections take the driver" $?
  # my-dockers-folder AC-2: custom/my-dockers/: its README left uncommitted for the person; the ignore line of its data in the skeleton's commit.
  grep -q '^# My Dockers$' "$WS/custom/my-dockers/README.md"; check "custom/my-dockers/README.md written" $?
  [ "$(git -C "$WS/custom" status --porcelain)" = "?? my-dockers/" ]; check "custom/my-dockers/ left uncommitted" $?
  git -C "$WS/custom" show HEAD:.gitignore | grep -qxF 'my-dockers/*/data/'
  check "the skeleton's .gitignore ignores the data of a stack" $?
  [ "$(git -C "$WS/custom" check-ignore my-dockers/pg/data/x my-dockers/pg/.env)" = "my-dockers/pg/data/x
my-dockers/pg/.env" ]; check "a stack's data/ and .env are ignored" $?
  ! git -C "$WS/custom" check-ignore -q my-dockers/pg/compose.yaml; check "a stack's compose.yaml is not ignored" $?
  absent "$WS/custom/my-docker"
  # The core cannot be changed in place.
  ! (echo x >>"$WS/AGENTS.md") 2>/dev/null; check "a core file cannot be written" $?
  ! touch "$WS/docs/new-file" 2>/dev/null; check "no file can be created in a core folder" $?
}

test_new_refuses_non_empty_folder() {
  fixture
  run_install
  # my-docker AC-5: projects/ and .history/ in the folder: the highlighted message, and nothing created.
  mkdir -p "$WS/projects" "$WS/.history"
  echo mine >"$WS/mine.txt"
  run_aiwp_in "$T" new "$WS"
  rc_is 1
  has "THE FOLDER IS NOT EMPTY"
  has "Folder:      $WS"
  has "Found:       .history/  mine.txt  projects/"
  has "nothing was created"
  hasnt "/normalize-projects"
  content_is "$WS/mine.txt" mine
  [ "$(ls -A "$WS")" = ".history
mine.txt
projects" ]; check "nothing created in the folder" $?
  ! grep -qF "$WS" "$DATA/workspaces.json" 2>/dev/null; check "the folder is not registered" $?
}

test_new_usage_errors() {
  fixture
  run_install
  run_aiwp_in "$T" new
  rc_is 2
  run_aiwp_in "$T" new "$WS" --bogus
  rc_is 2
  run_aiwp_in "$T" --help
  rc_is 0
  has "aiwp new <folder>"
}

test_new_custom_from_url() {
  fixture
  run_install
  git init -q --bare -b main "$T/custom-empty.git"
  run_aiwp_in "$T" new "$WS" --custom "$T/custom-empty.git"
  rc_is 0
  has "the repository was empty; a skeleton was committed"
  [ "$(git -C "$WS/custom" remote get-url origin)" = "$T/custom-empty.git" ]; check "custom cloned from the URL" $?
  absent "$WS/custom/core-terms.txt"
  [ "$(git -C "$WS/custom" rev-list --count HEAD)" = 1 ]; check "an empty remote gets one skeleton commit" $?
  git -C "$WS/custom" ls-files --error-unmatch requests/.gitkeep >/dev/null 2>&1
  check "an empty remote's skeleton holds custom/requests/" $?
  # product-urgent-fixes BR-7: the skeleton is born on main and developer, both named to push; aiwp new pushes nothing.
  has "Push them: git -C custom push -u origin main developer"
  [ "$(git -C "$WS/custom" symbolic-ref -q HEAD)" = refs/heads/developer ]; check "the skeleton's checkout on developer" $?
  [ "$(git -C "$WS/custom" rev-parse -q --verify main)" = "$(git -C "$WS/custom" rev-parse HEAD)" ]
  check "main on the skeleton commit" $?
  [ -z "$(git -C "$T/custom-empty.git" for-each-ref refs/heads)" ]; check "nothing pushed by aiwp new" $?
  # A repository with content is cloned as it is.
  git clone -q "$T/custom-empty.git" "$T/c2" 2>/dev/null
  echo "my rules" >"$T/c2/notes.md"
  git -C "$T/c2" add notes.md && git -C "$T/c2" -c user.name=t -c user.email= commit -q -m notes
  git -C "$T/c2" push -q origin HEAD:refs/heads/main
  run_aiwp_in "$T" new "$T/ws2" --custom "$T/custom-empty.git"
  rc_is 0
  has "custom/: cloned from"
  present "$T/ws2/custom/notes.md"
  # A cloned layer with no my-dockers/: the folder and the ignore line come, uncommitted.
  has "custom/.gitignore: my-dockers/*/data/ added (not committed"
  has "custom/my-dockers/README.md: the home of your general containers (not committed"
  grep -qxF 'my-dockers/*/data/' "$T/ws2/custom/.gitignore"; check "the ignore line added to a cloned layer" $?
  [ "$(git -C "$T/ws2/custom" rev-list --count HEAD)" = 1 ]; check "nothing committed in a cloned layer" $?
  [ "$(git -C "$T/ws2/custom" status --porcelain)" = "?? .gitignore
?? my-dockers/" ]; check "the ignore file and my-dockers/ left uncommitted" $?
  # my-dockers-folder BR-2: a cloned layer holding the old my-docker/: nothing of the stacks' home written, one
  # attention: line naming aiwp docker-fix.
  git clone -q "$T/custom-empty.git" "$T/c3" 2>/dev/null
  mkdir -p "$T/c3/my-docker/postgres"
  printf 'name: my-docker-postgres\n' >"$T/c3/my-docker/postgres/compose.yaml"
  git -C "$T/c3" add my-docker && git -C "$T/c3" -c user.name=t -c user.email= commit -q -m postgres
  git -C "$T/c3" push -q origin HEAD:refs/heads/main
  run_aiwp_in "$T" new "$T/ws3" --custom "$T/custom-empty.git"
  rc_is 0
  has "attention: custom/my-docker/ is the old home of your general containers: run aiwp docker-fix"
  hasnt "custom/.gitignore: my-dockers"
  absent "$T/ws3/custom/my-dockers"
  absent "$T/ws3/custom/.gitignore"
}

test_new_failure_leaves_nothing() {
  fixture
  run_install
  run_aiwp_in "$T" new "$WS" --custom "$T/no-such-repo.git"
  rc_is 1
  has "could not clone the custom layer"
  absent "$WS"
}

# --- aiwp new: the preferred language of communication

# Runs subcommand $1 of the python helper embedded in aiwp.sh (its py function) with the remaining arguments: the
# helper's own code, read from the script under test. Sets OUT and RC.
aiwp_py() {
  OUT="$(awk "/<<'PY'\$/ && !seen { on = 1; seen = 1; next } /^PY\$/ { on = 0 } on" "$AIWP" | "$PY3" -I - "$@" 2>&1)"
  RC=$?
}

test_new_asks_the_language_on_a_terminal() {
  fixture
  run_install
  local long
  long="$(printf 'a%.0s' $(seq 1 41))"
  # Invalid answers are asked again; the valid one is stored trimmed, as typed.
  answers "$T/answers" "custom layer repository" "" "Preferred language" "portugu3se" "Preferred language" "português" \
    "Preferred language" "$long" "Preferred language" "  portuguese  " "Tag of this workspace" ""
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" new "$WS"
  rc_is 0
  has "created: $WS"
  has "not a language name: use only English letters, spaces, hyphens and parentheses."
  has "not a language name: at most 40 characters."
  [ "$(grep -o 'Preferred language of communication with Claude' <<<"$OUT" | wc -l | tr -d ' ')" = 4 ]
  check "asked four times" $?
  has "language: portuguese, in .claude/settings.local.json"
  content_is "$WS/.claude/settings.local.json" $'{\n  "language": "portuguese"\n}'
  # The setup ran after the question, and the file stays where the person can edit it.
  present "$WS/.claude/setup-stamp"
  [ -w "$WS/.claude/settings.local.json" ]; check "settings.local.json is writable" $?
  # An empty answer writes nothing.
  answers "$T/answers" "custom layer repository" "" "Preferred language" "" "Tag of this workspace" ""
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" new "$T/ws2"
  rc_is 0
  has "created: $T/ws2"
  hasnt "language: "
  absent "$T/ws2/.claude/settings.local.json"
  # The end of input (Ctrl-D) writes nothing, and the workspace is still created.
  answers "$T/answers" "custom layer repository" "" "Preferred language" $'\x04' "Tag of this workspace" ""
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" new "$T/ws3"
  rc_is 0
  has "created: $T/ws3"
  absent "$T/ws3/.claude/settings.local.json"
  [ "$(version_of "$T/ws3")" = 0.1.0 ]; check "workspace created after the end of input" $?
}

test_new_asks_the_tag_on_a_terminal() {
  fixture
  run_install
  local acme="$T/ai-workspace-acmeplatform" games="$T/ai-workspace-games" none="$T/ai-workspace"
  # An empty answer takes the suggestion of the folder's name.
  answers "$T/answers" "custom layer repository" "" "Preferred language" "" "empty: acmep):" ""
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" new "$acme"
  rc_is 0
  has "created: $acme"
  has "workspace tag: acmep, in .claude/workspace-tag"
  content_is "$acme/.claude/workspace-tag" acmep
  [ -w "$acme/.claude/workspace-tag" ]; check "the tag file is writable" $?
  # An answer that is not a tag, reserved or another workspace's is asked again with its reason.
  answers "$T/answers" "custom layer repository" "" "Preferred language" "" "empty: games):" ai \
    "Tag of this workspace" x "Tag of this workspace" 1abc "Tag of this workspace" plan \
    "Tag of this workspace" acmep "Tag of this workspace" --help "Tag of this workspace" " shop1 "
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" new "$games"
  rc_is 0
  [ "$(grep -o 'not a tag: 3 to 5 characters, a lowercase letter first' <<<"$OUT" | wc -l | tr -d ' ')" = 4 ]
  check "ai, x, 1abc and --help refused by the shape" $?
  has "not a tag: plan is reserved: a session name begins with it."
  has "not a tag: acmep is the tag of another workspace: $acme."
  content_is "$games/.claude/workspace-tag" shop1
  # No suggestion: an empty answer writes none and says how to set it; the end of input is an empty answer.
  answers "$T/answers" "custom layer repository" "" "Preferred language" "" "empty: none):" ""
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" new "$none"
  rc_is 0
  has "created: $none"
  has "workspace tag: none; to have the session names say this workspace, write one"
  absent "$none/.claude/workspace-tag"
  answers "$T/answers" "custom layer repository" "" "Preferred language" "" "empty: shop):" $'\x04'
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" new "$T/shop"
  rc_is 0
  content_is "$T/shop/.claude/workspace-tag" shop
}

test_new_with_no_terminal_takes_the_suggested_tag() {
  fixture
  run_install
  run_aiwp_in "$T" new "$T/ai-workspace-games"
  rc_is 0
  content_is "$T/ai-workspace-games/.claude/workspace-tag" games
  hasnt "Tag of this workspace"
  # Taken by another workspace, or nothing left of the folder's name: none, and how to set it.
  mkdir -p "$T/other"
  run_aiwp_in "$T" new "$T/other/aiwp-games"
  rc_is 0
  absent "$T/other/aiwp-games/.claude/workspace-tag"
  run_aiwp_in "$T" new "$T/ai-workspace"
  rc_is 0
  has "write one (3 to 5 lowercase letters or digits) in $T/ai-workspace/.claude/workspace-tag"
  absent "$T/ai-workspace/.claude/workspace-tag"
}

test_update_gives_a_workspace_with_no_tag_one_once() {
  fixture
  run_install
  local ws="$T/ai-workspace-games" custom before
  run_aiwp_in "$T" new "$ws"
  rm -f "$ws/.claude/workspace-tag"
  custom="$(git -C "$ws/custom" rev-parse HEAD 2>&1; git -C "$ws/custom" status --porcelain)"
  publish_v2
  answers "$T/answers" "empty: games):" shop1
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" update "$ws"
  rc_is 0
  [ "$(version_of "$ws")" = 0.2.0 ]; check "updated" $?
  content_is "$ws/.claude/workspace-tag" shop1
  before="$(inode_mtime "$ws/.claude/workspace-tag")"
  # A valid tag is never asked again nor rewritten: update, the opening (setup-claude.sh), rollback, repair.
  : >"$T/answers"
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" update "$ws"
  rc_is 0
  hasnt "Tag of this workspace"
  run_aiwp_in "$ws"
  rc_is 0
  run_aiwp_in "$ws" rollback
  rc_is 0
  run_aiwp_in "$ws" repair
  rc_is 0
  run_aiwp_in "$T" update --all
  rc_is 0
  [ "$(inode_mtime "$ws/.claude/workspace-tag")" = "$before" ]; check "the tag is never rewritten" $?
  [ "$(git -C "$ws/custom" rev-parse HEAD 2>&1; git -C "$ws/custom" status --porcelain)" = "$custom" ]
  check "custom/ with no change and no commit" $?
}

test_a_tag_that_cannot_be_written_is_a_warning() {
  fixture
  run_install
  local ws="$T/ai-workspace-games"
  run_aiwp_in "$T" new "$ws"
  rm -f "$ws/.claude/workspace-tag"
  mkdir -p "$ws/.claude/workspace-tag/x"
  publish_v2
  run_aiwp_in "$T" update --all
  rc_is 0
  has "warning: the workspace tag was not written"
  [ "$(version_of "$ws")" = 0.2.0 ]; check "updated all the same" $?
}

test_settings_language_keeps_other_keys() {
  fixture
  mkdir -p "$T/s"
  local f="$T/s/settings.local.json"
  printf '{"model": "sonnet", "language": "spanish", "permissions": {"allow": ["Bash(ls)"]}}' >"$f"
  chmod 600 "$f"
  aiwp_py settings-language "$f" portuguese
  rc_is 0
  "$PY3" -I -c 'import json, sys
data = json.load(open(sys.argv[1]))
assert list(data) == ["model", "language", "permissions"], list(data)
assert data["language"] == "portuguese" and data["model"] == "sonnet", data
assert data["permissions"] == {"allow": ["Bash(ls)"]}, data' "$f"
  check "language replaced, every other key kept in its place" $?
  grep -q '^  "model": "sonnet",$' "$f"; check "2-space indent" $?
  mode_is "$f" 600
  [ "$(ls -A "$T/s")" = settings.local.json ]; check "no temp file left" $?
  # A missing file is created with the key alone.
  aiwp_py settings-language "$T/s/new.json" spanish
  rc_is 0
  content_is "$T/s/new.json" $'{\n  "language": "spanish"\n}'
  # A file that is not a JSON object, or not JSON, or not a regular file, is left as it is, with a warning.
  printf '["language"]\n' >"$T/s/list.json"
  cp "$T/s/list.json" "$T/s/list.orig"
  aiwp_py settings-language "$T/s/list.json" portuguese
  rc_is 1
  has "is not a JSON object; it was left as it is"
  cmp -s "$T/s/list.json" "$T/s/list.orig"; check "a JSON list is left as it is" $?
  printf '{"model": \n' >"$T/s/bad.json"
  cp "$T/s/bad.json" "$T/s/bad.orig"
  aiwp_py settings-language "$T/s/bad.json" portuguese
  rc_is 1
  has "cannot be read"
  cmp -s "$T/s/bad.json" "$T/s/bad.orig"; check "invalid JSON is left as it is" $?
  ln -s new.json "$T/s/link.json"
  aiwp_py settings-language "$T/s/link.json" portuguese
  rc_is 1
  [ -L "$T/s/link.json" ]; check "a link stays a link" $?
  content_is "$T/s/new.json" $'{\n  "language": "spanish"\n}'
}

test_update_and_opening_keep_the_language_setting() {
  fixture
  setup_ws || return
  local f="$WS/.claude/settings.local.json" before
  printf '{\n  "permissions": {"allow": ["Bash(ls)"]},\n  "language": "portuguese"\n}\n' >"$f"
  cp "$f" "$T/before.json"
  before="$(inode_mtime "$f")"
  publish_v2
  # update in a terminal: it never asks the language and never touches the file.
  answers "$T/answers" "Choose [1]:" "" "Tag of this workspace" ""
  in_pty "$T" "$T/answers" "$HOME/.local/bin/aiwp" update
  rc_is 0
  hasnt "Preferred language"
  [ "$(version_of "$WS")" = 0.2.0 ]; check "updated to 0.2.0" $?
  cmp -s "$T/before.json" "$f"; check "update: settings.local.json byte for byte the same" $?
  # The opening (which runs setup-claude.sh), rollback and repair do not touch it either.
  run_aiwp_in "$WS"
  rc_is 0
  run_aiwp_in "$WS" rollback
  rc_is 0
  run_aiwp_in "$WS" repair
  rc_is 0
  hasnt "Preferred language"
  cmp -s "$T/before.json" "$f"; check "opening, rollback, repair: byte for byte the same" $?
  [ "$(inode_mtime "$f")" = "$before" ]; check "never rewritten (same inode and mtime)" $?
}

# --- opening

test_open_runs_setup_and_claude_at_the_root() {
  fixture
  setup_ws || return
  run_aiwp_in "$WS/docs" -- --resume abc
  rc_is 0
  has "claude-stub cwd=$WS args=--resume abc"
  run_aiwp_in "$WS" -- --model sonnet
  has "args=--model sonnet"
  content_is "$WS/.claude/setup-stamp" "ran --quiet"
}

test_unknown_command_is_a_usage_error() {
  fixture
  setup_ws || return
  local word
  for word in --model sonnet updat --resume; do
    run_aiwp_in "$WS" "$word"
    rc_is 2
    has "unknown command: $word"
    hasnt "claude-stub"
  done
}

test_outside_a_workspace() {
  fixture
  run_install
  run_aiwp_in "$T"
  rc_is 1
  has "not inside a workspace"
  run_aiwp_in "$T" update now
  rc_is 1
  has "not a workspace: now"
  run_aiwp_in "$T" update a b
  rc_is 2
  run_aiwp_in "$T" update --all "$T"
  rc_is 2
}

test_release_check_cached_a_day_and_offline() {
  fixture
  setup_ws || return
  run_aiwp_in "$WS" check
  rc_is 0
  has "up to date: 0.1.0"
  publish_v2
  run_aiwp_in "$WS" check
  has "up to date: 0.1.0"
  hasnt "0.2.0"
  age_cache
  run_aiwp_in "$WS" check --quiet
  rc_is 0
  has "attention: Claude CLI Agents Workspace 0.2.0 is available (this workspace: 0.1.0); close every session of it and run aiwp update in a terminal"
  [ "$(git -C "$DATA" describe --tags --exact-match HEAD)" = v0.1.0 ]; check "check never updates" $?
  # Offline: one warning line, and the workspace still opens.
  mv "$T/remote.git" "$T/remote-away.git"
  age_cache
  run_aiwp_in "$WS" check --quiet
  rc_is 0
  [ -z "$OUT" ]; check "check --quiet says nothing offline" $?
  run_aiwp_in "$WS" check
  has "warning: could not check for a new release"
  age_cache
  run_aiwp_in "$WS"
  rc_is 0
  has "warning: could not check for a new release"
  has "claude-stub"
  [ "$(manifest_field version)" = 0.1.0 ]; check "offline keeps the version" $?
}

# git-flow O-2: aiwp check never offers a release candidate, only a release.
test_release_check_never_offers_a_candidate() {
  fixture
  setup_ws || return
  publish_rc v0.2.0-rc.1
  age_cache
  run_aiwp_in "$WS" check
  rc_is 0
  has "up to date: 0.1.0"
  hasnt "rc.1"
  publish_v2
  publish_rc v0.3.0-rc.2
  age_cache
  run_aiwp_in "$WS" check
  has "0.2.0 is available"
  hasnt "rc.2"
}

# Runs the release-notice hook of this repository for workspace $1, as Claude Code does (hook JSON on stdin), with
# the source $2 (default startup).
run_notice() {
  OUT="$(printf '{"hook_event_name":"SessionStart","source":"%s"}' "${2:-startup}" | CLAUDE_PROJECT_DIR="$1" bash "$NOTICE" 2>&1)"
  RC=$?
}

# The pilot line of a workspace with no .claude/pilot-mode.
PILOT_ASSISTED="Pilot mode: assisted (the default of this installation). Read rules/assisted.md in full before your first reply and follow it."

# Succeeds when the hook said nothing about a release: no output, or only the pilot line (and the version line).
no_release_notice() {
  local context
  [ -z "$OUT" ] && return 0
  context="$(notice_context)" || return 1
  [ -z "$context" ] || [ "$context" = "$PILOT_ASSISTED" ]
}

# Prints the additionalContext of the hook output without its version line (notice_version prints that one), or
# fails when it is not the SessionStart hook JSON.
notice_context() {
  printf '%s' "$OUT" | python3 -I -c 'import json, sys
data = json.load(sys.stdin)["hookSpecificOutput"]
assert data["hookEventName"] == "SessionStart"
print("\n".join(line for line in data["additionalContext"].split("\n") if not line.startswith("Workspace version: ")))'
}

# Prints the version line of the hook output (product-urgent-fixes BR-8), or nothing.
notice_version() {
  printf '%s' "$OUT" | python3 -I -c 'import json, sys
text = sys.stdin.read()
context = json.loads(text)["hookSpecificOutput"]["additionalContext"] if text.strip() else ""
print("\n".join(line for line in context.split("\n") if line.startswith("Workspace version: ")))'
}

test_release_notice_tells_the_session_and_never_updates() {
  fixture
  setup_ws || return
  run_notice "$WS"
  rc_is 0
  no_release_notice; check "nothing new: no release notice" $?
  publish_v2
  age_cache
  local before
  before="$(core_files_on_disk | (cd "$WS" && xargs cat) | cksum)"
  run_notice "$WS"
  rc_is 0
  OUT="$(notice_context)"; check "valid SessionStart JSON" $?
  has "A new workspace version 0.2.0 was detected (this workspace: 0.1.0). Tell the person to close this session and run \`aiwp update\` in a terminal."
  has "Never run aiwp update, rollback or repair yourself"
  [ "$(printf '%s\n' "$OUT" | head -n 1)" = "$PILOT_ASSISTED" ]; check "the pilot line comes first, on its own line" $?
  [ "$(git -C "$DATA" describe --tags --exact-match HEAD)" = v0.1.0 ]; check "the hook never moves the data folder" $?
  [ "$(manifest_field version)" = 0.1.0 ]; check "the hook never updates the workspace" $?
  [ "$(core_files_on_disk | (cd "$WS" && xargs cat) | cksum)" = "$before" ]; check "the core is untouched" $?
  # The day's answer is kept: a second session start does not ask the remote again.
  mv "$T/remote.git" "$T/remote-away.git"
  run_notice "$WS"
  OUT="$(notice_context)"; check "cached answer still tells" $?
  has "A new workspace version 0.2.0 was detected"
  # A pinned workspace (aiwp rollback) is left alone: aiwp update would clear the pin.
  echo v0.1.0 >"$WS/.aiwp/pin"
  run_notice "$WS"
  rc_is 0
  no_release_notice; check "pinned: no release notice" $?
  rm -f "$WS/.aiwp/pin"
  # An update that died halfway is told too.
  : >"$WS/.aiwp/journal"
  run_notice "$WS"
  OUT="$(notice_context)"; check "journal: valid JSON" $?
  has "An aiwp update or rollback stopped halfway in this workspace"
  rm -f "$WS/.aiwp/journal"
}

test_release_notice_is_silent_offline_and_outside_a_workspace() {
  fixture
  setup_ws || return
  publish_v2
  mv "$T/remote.git" "$T/remote-away.git"
  age_cache
  run_notice "$WS"
  rc_is 0
  no_release_notice; check "offline: no release notice" $?
  # A folder without .aiwp/manifest.json (the product repository, any other folder): silent, even with a newer release.
  mv "$T/remote-away.git" "$T/remote.git"
  age_cache
  mkdir -p "$T/plain/scripts"
  cp "$AIWP" "$T/plain/scripts/aiwp.sh"
  run_notice "$T/plain"
  rc_is 0
  no_release_notice; check "not an installed workspace: no release notice" $?
  # No installation in the data folder: silent.
  mv "$DATA" "$DATA.away"
  run_notice "$WS"
  rc_is 0
  no_release_notice; check "not installed: no release notice" $?
  mv "$DATA.away" "$DATA"
}

test_release_notice_is_bounded_in_time() {
  fixture
  setup_ws || return
  age_cache
  # A remote that never answers: git hangs; the check gives up within its limits and the hook stays silent.
  cat >"$T/stub/git" <<STUB
#!/usr/bin/env bash
case "\$*" in *ls-remote*) sleep 30 ;; esac
exec "$(command -v git)" "\$@"
STUB
  chmod 755 "$T/stub/git"
  local start
  start="$(date +%s)"
  run_notice "$WS"
  rc_is 0
  no_release_notice; check "a hanging remote: no release notice" $?
  [ $(($(date +%s) - start)) -lt 15 ]; check "a hanging remote: done within 15 s" $?
  rm -f "$T/stub/git"
  # An aiwp.sh that hangs (and leaves children holding its output): the hook stops waiting at its limit.
  local fake="$T/hanging"
  mkdir -p "$fake/.aiwp" "$fake/scripts"
  echo '{}' >"$fake/.aiwp/manifest.json"
  printf '#!/usr/bin/env bash\n(sleep 30; echo "attention: late") &\nsleep 30\n' >"$fake/scripts/aiwp.sh"
  start="$(date +%s)"
  OUT="$(echo '{}' | RELEASE_NOTICE_LIMIT_SECONDS=2 CLAUDE_PROJECT_DIR="$fake" bash "$NOTICE" 2>&1)"
  RC=$?
  rc_is 0
  [ "$(notice_context)" = "$PILOT_ASSISTED" ]; check "a hanging aiwp.sh: no release notice, the pilot line still told" $?
  [ $(($(date +%s) - start)) -lt 6 ]; check "a hanging aiwp.sh: the hook ends at its limit" $?
}

test_release_notice_is_registered_at_session_start() {
  python3 -I - "$SETTINGS" <<'PY'
import json, sys
hooks = json.load(open(sys.argv[1]))["hooks"]["SessionStart"]
block = next(b for b in hooks if any("setup-claude.sh" in h["command"] for h in b["hooks"]))
notice = [h for h in block["hooks"] if "scripts/release-notice.sh" in h["command"]]
assert notice and notice[0].get("timeout", 600) <= 30, notice
assert set(block["matcher"].split("|")) == {"startup", "resume", "clear", "compact"}, block["matcher"]
assert sum("release-notice.sh" in h["command"] for b in hooks for h in b["hooks"]) == 1
PY
  check "SessionStart runs release-notice.sh next to setup-claude.sh, with a short timeout, at every start source" $?
  OUT="$(bash "$NOTICE" --help)"
  has "never runs aiwp update"
  has "Pilot mode: auto (/pilot is turned off in custom/rules-config.json)."
}

# The pilot line, by source: startup, clear and compact say it; resume does not (the transcript keeps it); clear and
# compact never run the release check.
test_release_notice_tells_the_pilot_mode_by_source() {
  fixture
  setup_ws || return
  local src
  for src in startup clear compact; do
    run_notice "$WS" "$src"
    rc_is 0
    OUT="$(notice_context)"; check "$src: valid SessionStart JSON" $?
    [ "$OUT" = "$PILOT_ASSISTED" ]; check "$src: the assisted line, exactly" $?
  done
  run_notice "$WS" resume
  rc_is 0
  [ -z "$(notice_context)" ]; check "resume: no pilot line and nothing new: only the version line" $?
  [ "$(notice_version)" = "Workspace version: 0.1.0." ]; check "resume: the version line (product-urgent-fixes BR-8)" $?
  # No source on stdin (a run by hand): both parts.
  OUT="$(CLAUDE_PROJECT_DIR="$WS" bash "$NOTICE" </dev/null 2>&1)"
  OUT="$(notice_context)"; check "no source: valid JSON" $?
  [ "$OUT" = "$PILOT_ASSISTED" ]; check "no source: the pilot line" $?
  # The default of the installation.
  printf 'auto\n' >"$WS/.claude/pilot-mode"
  run_notice "$WS" clear
  OUT="$(notice_context)"
  [ "$OUT" = "Pilot mode: auto (the default of this installation)." ]; check "auto: the auto line" $?
  # clear and compact never ask about a release, even with one published.
  publish_v2
  age_cache
  for src in clear compact; do
    run_notice "$WS" "$src"
    OUT="$(notice_context)"
    hasnt "new workspace version"
  done
  run_notice "$WS" resume
  OUT="$(notice_context)"; check "resume: valid JSON" $?
  has "A new workspace version 0.2.0 was detected"
  hasnt "Pilot mode:"
  # A copy of the hook with no scripts/pilot-mode.sh next to it: no pilot line, the hook still ends well.
  local copy="$T/notice-alone"
  mkdir -p "$copy"
  cp "$NOTICE" "$copy/release-notice.sh"
  OUT="$(printf '{"source":"clear"}' | CLAUDE_PROJECT_DIR="$WS" bash "$copy/release-notice.sh" 2>&1)"
  RC=$?
  rc_is 0
  [ -z "$(notice_context)" ]; check "no pilot-mode.sh: nothing to say but the version" $?
}

test_open_never_updates() {
  fixture
  setup_ws || return
  publish_v2
  age_cache
  local before
  before="$(core_files_on_disk | (cd "$WS" && xargs cat) | cksum)"
  run_aiwp_in "$WS"
  rc_is 0
  has "A new workspace version 0.2.0 was detected (this workspace: 0.1.0). Run \`aiwp update\` to update; opening this workspace on 0.1.0."
  has "claude-stub cwd=$WS"
  hasnt "updated:"
  [ "$(manifest_field version)" = 0.1.0 ]; check "opened at 0.1.0" $?
  [ "$(data_tag)" = v0.1.0 ]; check "the data folder did not move" $?
  [ "$(core_files_on_disk | (cd "$WS" && xargs cat) | cksum)" = "$before" ]; check "the core is untouched" $?
  # The release is in the data folder already (another workspace updated it): still detection only.
  git -C "$DATA" fetch -q --tags origin
  git -C "$DATA" checkout -q --detach v0.2.0
  run_aiwp_in "$WS"
  rc_is 0
  has "A new workspace version 0.2.0 was detected"
  [ "$(manifest_field version)" = 0.1.0 ]; check "still 0.1.0 with the data folder at 0.2.0" $?
}

test_open_offline_after_a_cached_release_still_opens() {
  fixture
  setup_ws || return
  publish_v2
  age_cache
  run_aiwp_in "$WS" check
  has "0.2.0 is available"
  mv "$T/remote.git" "$T/remote-away.git"
  run_aiwp_in "$WS"
  rc_is 0
  has "A new workspace version 0.2.0 was detected"
  has "claude-stub"
  [ "$(manifest_field version)" = 0.1.0 ]; check "still 0.1.0" $?
  [ "$(data_tag)" = v0.1.0 ]; check "data folder not moved" $?
  run_aiwp_in "$WS" update "$WS"
  rc_is 1
  has "could not fetch v0.2.0"
  has "nothing was updated"
  [ "$(data_tag)" = v0.1.0 ]; check "data folder still not moved" $?
}

# --- a core changed by hand: update stops, repair fixes

test_edited_core_stops_update_and_repair_fixes() {
  fixture
  setup_ws || return
  chmod u+w "$WS/docs/change.md"
  echo "edited by hand" >"$WS/docs/change.md"
  chmod 444 "$WS/docs/change.md"
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 1
  has "changed: docs/change.md"
  has "aiwp repair"
  has "skipped: the core changed"
  [ "$(manifest_field version)" = 0.1.0 ]; check "nothing updated" $?
  [ "$(data_tag)" = v0.2.0 ]; check "the data folder moved once" $?
  absent "$WS/docs/new.md"
  run_aiwp_in "$WS" repair
  rc_is 0
  has "fixed: docs/change.md (changed)"
  content_is "$WS/docs/change.md" "change v1"
  mode_is "$WS/docs/change.md" 444
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
}

test_chmod_by_hand_stops_update_and_repair_fixes() {
  fixture
  setup_ws || return
  chmod 644 "$WS/AGENTS.md"
  chmod 755 "$WS/docs"
  chmod 444 "$WS/scripts/aiwp.sh"
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 1
  has "permission: AGENTS.md is 644, expected 444"
  has "permission: docs/ is 755, expected 555"
  has "permission: scripts/aiwp.sh is 444, expected 555"
  run_aiwp_in "$WS" repair
  rc_is 0
  has "fixed: AGENTS.md (permission 644 -> 444)"
  has "fixed: docs/ (permission 755 -> 555)"
  mode_is "$WS/AGENTS.md" 444
  mode_is "$WS/docs" 555
  mode_is "$WS/scripts/aiwp.sh" 555
}

test_repair_restores_missing_files_and_folders() {
  fixture
  setup_ws || return
  echo mine >"$WS/custom/mine.txt"
  echo mine >"$WS/logs/mine.txt"
  open_by_hand "$WS/docs"
  rm -f "$WS/docs/keep.md"
  chmod -R u+w "$WS/docs/gone"
  rm -rf "$WS/docs/gone"
  chmod 555 "$WS/docs"
  open_by_hand "$WS/tools/observability"
  rmdir "$WS/tools/observability/.data"
  chmod 555 "$WS/tools/observability"
  run_aiwp_in "$WS" repair
  rc_is 0
  has "fixed: docs/keep.md (missing)"
  has "fixed: docs/gone/only.md (missing)"
  content_is "$WS/docs/keep.md" "kept in every version"
  mode_is "$WS/docs/gone" 555
  mode_is "$WS/tools/observability/.data" 755
  mode_is "$WS/tools/observability" 555
  content_is "$WS/custom/mine.txt" mine
  content_is "$WS/logs/mine.txt" mine
  run_aiwp_in "$WS" repair
  has "nothing to repair"
}

test_symlinked_output_folder_is_never_followed() {
  fixture
  setup_ws || return
  local dist="$WS/tools/container-console-colima/internal/webui/dist"
  mkdir -p "$T/elsewhere"
  echo mine >"$T/elsewhere/mine.txt"
  chmod u+w "$(dirname "$dist")"
  rm -rf "$dist"
  ln -s "$T/elsewhere" "$dist"
  chmod 555 "$(dirname "$dist")"
  publish_v2
  run_aiwp_in "$WS" update --all
  rc_is 1
  has "not a folder: tools/container-console-colima/internal/webui/dist"
  run_aiwp_in "$WS" repair
  rc_is 1
  has "not fixed: tools/container-console-colima/internal/webui/dist is not a folder"
  [ "$(ls "$T/elsewhere")" = mine.txt ]; check "nothing written through the link" $?
  # A core folder replaced by a link to a folder with a subfolder: repair changes nothing there.
  mkdir -p "$T/ext/sub"
  chmod 700 "$T/ext"
  chmod u+w "$WS" "$WS/docs"
  mv "$WS/docs" "$T/docs-away"
  ln -s "$T/ext" "$WS/docs"
  chmod 555 "$WS"
  run_aiwp_in "$WS" repair
  rc_is 1
  has "not fixed: docs is not a folder"
  hasnt "fixed: docs/"
  mode_is "$T/ext" 700
  [ "$(cd "$T/ext" && find . | sort | tr '\n' ' ')" = ". ./sub " ]; check "the link target is unchanged" $?
}

# --- registry

test_registry_add_list_forget_and_missing_folder() {
  fixture
  setup_ws || return
  run_aiwp_in "$T" new "$T/ws2"
  rc_is 0
  [ "$(registry_paths | tr '\n' ' ')" = "$WS $T/ws2 " ]; check "aiwp new registers both" $?
  python3 -I - "$DATA/workspaces.json" <<'PY'
import json, re, sys
data = json.load(open(sys.argv[1]))
assert data["format"] == 1, data
for item in data["workspaces"]:
    assert set(item) == {"path", "version", "created", "updated"}, item
    assert item["version"] == "0.1.0", item
    assert re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", item["created"]), item
PY
  check "registry entries: path, version, created, updated" $?
  run_aiwp_in "$T" list
  rc_is 0
  has "1  0.1.0      up to date                    $WS"
  has "2  0.1.0      up to date                    $T/ws2"
  publish_v2
  age_cache
  chmod u+w "$WS/docs/change.md"
  echo edited >"$WS/docs/change.md"
  chmod -R u+w "$T/ws2"
  rm -rf "$T/ws2"
  run_aiwp_in "$T" list
  rc_is 0
  has "core changed                  $WS"
  has "folder missing                $T/ws2"
  run_aiwp_in "$T" forget "$T/ws2"
  rc_is 0
  has "forgotten: $T/ws2"
  [ "$(registry_paths)" = "$WS" ]; check "forget removes only that entry" $?
  run_aiwp_in "$T" forget "$T/ws2"
  rc_is 1
  has "not in the registry"
  run_aiwp_in "$T" forget
  rc_is 2
  present "$WS/AGENTS.md"
}

test_registry_parallel_writes_keep_every_entry() {
  fixture
  run_install
  local i
  for i in 1 2 3 4 5 6; do
    (cd "$T" && "$HOME/.local/bin/aiwp" new "$T/p$i" >/dev/null 2>&1) &
  done
  wait
  [ "$(registry_paths | sort | tr '\n' ' ')" = "$T/p1 $T/p2 $T/p3 $T/p4 $T/p5 $T/p6 " ]
  check "six aiwp new at once: six entries" $?
  absent "$DATA/workspaces.json.tmp."*
}

test_registry_corrupt_is_never_overwritten() {
  fixture
  setup_ws || return
  echo '{"workspaces": [' >"$DATA/workspaces.json"
  run_aiwp_in "$T" list
  rc_is 1
  has "cannot be read"
  run_aiwp_in "$T" new "$T/ws2"
  rc_is 1
  absent "$T/ws2"
  content_is "$DATA/workspaces.json" '{"workspaces": ['
  echo '{"workspaces": [{"path": "relative"}]}' >"$DATA/workspaces.json"
  run_aiwp_in "$T" list
  rc_is 1
  has "not in the expected form"
}

test_registry_registers_an_existing_workspace() {
  fixture
  setup_ws || return
  rm -f "$DATA/workspaces.json"
  run_aiwp_in "$WS" version
  absent "$DATA/workspaces.json"
  run_aiwp_in "$WS/docs" list
  rc_is 0
  has "registered: $WS"
  [ "$(registry_paths)" = "$WS" ]; check "list inside it registers it" $?
  rm -f "$DATA/workspaces.json"
  run_aiwp_in "$WS"
  rc_is 0
  has "registered: $WS"
  has "claude-stub"
  [ "$(registry_paths)" = "$WS" ]; check "opening registers it" $?
  # Inside a session nothing is written: list only says so.
  rm -f "$DATA/workspaces.json"
  CLAUDE_CODE_CHILD_SESSION=1 run_aiwp_in "$WS" list
  rc_is 0
  has "this workspace is not registered yet"
  absent "$DATA/workspaces.json"
}

# --- inside a Claude Code session

test_session_refuses_what_changes_state() {
  fixture
  setup_ws || return
  publish_v2
  local args
  while IFS= read -r args; do
    # shellcheck disable=SC2086  # the words of each case
    CLAUDE_CODE_CHILD_SESSION=1 run_aiwp_in "$WS" $args
    rc_is 1
    has "refused inside a Claude Code session"
    has "in a terminal"
  done <<'CASES'

-- --resume
update
update --all
rollback
repair
_sync -- /tmp
forget /tmp/x
CASES
  CLAUDE_CODE_CHILD_SESSION=1 run_aiwp_in "$T" new "$WS"
  rc_is 1
  has "That folder is a registered workspace"
  # Another spelling of a registered folder that is gone.
  chmod -R u+w "$WS"
  mv "$WS" "$T/ws-away"
  CLAUDE_CODE_CHILD_SESSION=1 run_aiwp_in "$T" new "$T/docs/..//ws"
  rc_is 1
  has "That folder is a registered workspace"
  absent "$WS"
  mv "$T/ws-away" "$WS"
  hasnt "claude-stub"
  [ "$(version_of "$WS")" = 0.1.0 ]; check "nothing updated from a session" $?
  [ "$(data_tag)" = v0.1.0 ]; check "the data folder did not move" $?
  for args in list check version --help; do
    CLAUDE_CODE_CHILD_SESSION=1 run_aiwp_in "$WS" "$args"
    rc_is 0
    hasnt "refused"
  done
  # A new folder is fine from a session.
  CLAUDE_CODE_CHILD_SESSION=1 run_aiwp_in "$T" new "$T/ws-session"
  rc_is 0
  # A claude ancestor is a session too, with no variable: a parent process named claude.
  mkdir -p "$T/anc"
  printf '#!/bin/bash\n"$@"\nexit $?\n' >"$T/anc/claude"
  chmod 755 "$T/anc/claude"
  OUT="$(cd "$WS" && env -u AIWP_TEST_NO_ANCESTOR_CHECK "$T/anc/claude" "$HOME/.local/bin/aiwp" update --all 2>&1)"
  RC=$?
  rc_is 1
  has "refused inside a Claude Code session"
}

# --- the Docker network check: the opening and aiwp network (BR-4, BR-8)

# Makes the fake engine hold the incident: a task copy's network on 192.168.0.0/20, over the machine's router
# 192.168.0.1; the pools are safe.
docker_conflict() {
  "$PY3" -I -c 'import json, sys
net = {"Name": "agent_1120-acme_edge", "Id": "0123456789ab" + "0" * 52, "Driver": "bridge",
       "IPAM": {"Config": [{"Subnet": "192.168.0.0/20"}]}, "Labels": {"com.docker.compose.project": "agent_1120-acme"},
       "Options": {}}
json.dump({"answers": True, "info": {"ServerVersion": "28.4.0",
           "DefaultAddressPools": [{"Base": "10.213.0.0/16", "Size": 24}]}, "networks": [net]}, open(sys.argv[1], "w"))' \
    "$FAKE_DOCKER_STATE"
}

test_open_prints_the_network_box_before_claude() {
  fixture
  setup_ws || return
  run_aiwp_in "$WS"
  rc_is 0
  has "claude-stub cwd=$WS"
  hasnt "DOCKER NETWORK CONFLICT"
  docker_conflict
  run_aiwp_in "$WS"
  rc_is 0
  has "╭─ ⚠ DOCKER NETWORK CONFLICT"
  has "agent_1120-acme_edge"
  has "  2. Go on without fixing"
  has "claude-stub cwd=$WS"
  case "$OUT" in *"DOCKER NETWORK CONFLICT"*"claude-stub"*) ;; *) check "the box comes before claude starts" 1 ;; esac
  # In the person's language, from the workspace's settings.
  printf '{"language": "portuguese"}\n' >"$WS/.claude/settings.local.json"
  run_aiwp_in "$WS"
  rc_is 0
  has "╭─ ⚠ CONFLITO DE REDE NO DOCKER"
  has "  1. Corrigir"
  has "claude-stub"
  # Docker not answering: nothing, and claude starts.
  rm -f "$FAKE_DOCKER_STATE"
  run_aiwp_in "$WS"
  rc_is 0
  hasnt "CONFLITO"
  has "claude-stub"
}

test_network_check_is_registered_at_session_start() {
  local command
  command="$(python3 -I -c 'import json, sys
hooks = json.load(open(sys.argv[1]))["hooks"]["SessionStart"]
found = [(b["matcher"], h) for b in hooks for h in b["hooks"] if "docker-network.py" in h["command"]]
assert len(found) == 1, found
matcher, hook = found[0]
assert set(matcher.split("|")) == {"startup", "resume", "clear"} and hook["timeout"] == 15, found
print(hook["command"])' "$SETTINGS")"
  check "one SessionStart hook runs docker-network.py, at startup, resume and clear, timeout 15" $?
  # shellcheck disable=SC2016  # the command as settings.json holds it, expanded by Claude Code
  [ "$command" = 'python3 -I -B "$CLAUDE_PROJECT_DIR/scripts/run-cached.py" "$CLAUDE_PROJECT_DIR" "$CLAUDE_PROJECT_DIR/scripts/docker-network.py" session-start' ]
  check "the hook command" $?
}

# my-dockers-folder BR-5 and BR-6, the wrapper (the work itself: tests/docker-fix/): aiwp docker-fix runs the
# docker-fix.sh of the workspace holding the current folder with that workspace, its exit code passed on, inside a
# session too; a core with no such script does not know custom/my-dockers/ (exit 1, naming aiwp update, nothing
# written); outside a workspace exit 1; an unknown option exit 2.
test_docker_fix_command() {
  local before
  fixture
  setup_ws || return
  before="$(git -C "$WS/custom" rev-parse HEAD; git -C "$WS/custom" status --porcelain --untracked-files=all)"
  run_aiwp_in "$WS/docs" docker-fix
  rc_is 1
  has "does not know custom/my-dockers/ yet: run aiwp update first, then aiwp docker-fix; nothing was written"
  [ "$(git -C "$WS/custom" rev-parse HEAD; git -C "$WS/custom" status --porcelain --untracked-files=all)" = "$before" ]
  check "AC-9: an old core leaves custom/ unchanged" $?
  run_aiwp_in "$T" docker-fix
  rc_is 1
  has "not inside a workspace"
  run_aiwp_in "$WS" docker-fix --yes
  rc_is 2
  has "unknown option for docker-fix: --yes"
  run_aiwp_in "$WS" docker-fix --help
  rc_is 0
  has "aiwp docker-fix"
  # A core that knows the new name: its script runs on the workspace, from a subfolder and inside a session, and its
  # exit code is aiwp's.
  open_by_hand "$WS/scripts"
  printf '#!/usr/bin/env bash\necho "docker-fix stub: $*"\nexit 3\n' >"$WS/scripts/docker-fix.sh"
  run_aiwp_in "$WS/docs" docker-fix
  rc_is 3
  has "docker-fix stub: $(cd "$WS" && pwd -P)"
  CLAUDE_CODE_CHILD_SESSION=1 CLAUDECODE=1 run_aiwp_in "$WS" docker-fix
  rc_is 3
  hasnt "refused"
  has "docker-fix stub: "
}

test_network_command() {
  fixture
  setup_ws || return
  run_aiwp_in "$WS/docs" network
  rc_is 0
  has "ok: Docker's address pools 10.213.0.0/16 (size 24)"
  hasnt "claude-stub"
  docker_conflict
  run_aiwp_in "$WS/docs" network
  rc_is 1
  has "╭─ ⚠ DOCKER NETWORK CONFLICT"
  has "  1. Fix"
  # Allowed inside a Claude Code session, whichever variable says so.
  CLAUDE_CODE_CHILD_SESSION=1 CLAUDECODE=1 run_aiwp_in "$WS" network
  rc_is 1
  hasnt "refused"
  has "DOCKER NETWORK CONFLICT"
  # Outside a workspace: the data folder's module.
  run_aiwp_in "$T" network
  rc_is 1
  has "DOCKER NETWORK CONFLICT"
  rm -f "$FAKE_DOCKER_STATE"
  run_aiwp_in "$WS" network
  rc_is 0
  has "ok: no Docker engine answers"
  run_aiwp_in "$WS" network --bogus
  rc_is 2
  has "unknown option for network: --bogus"
  run_aiwp_in "$WS" network --help
  rc_is 0
  has "aiwp network [--fix [--yes]]"
  has "aiwp network --fix --yes"
  # --yes only with --fix.
  run_aiwp_in "$WS" network --yes
  rc_is 2
  has "--yes goes only with --fix"
  [ ! -e "$AIWP_NET_DAEMON_JSON" ]; check "--yes alone writes nothing" $?
  # --fix --yes reaches the fix: the pools unset move with no question, Docker restarts, the check passes.
  docker_state 'null'
  run_aiwp_in "$WS" network --fix --yes
  rc_is 0
  has "set: Docker's address pools are 10.213.0.0/16 in /24 blocks"
  hasnt "Restart Docker?"
  grep -q '"10.213.0.0/16"' "$AIWP_NET_DAEMON_JSON"; check "--fix --yes wrote the pools" $?
  grep -q '^restart$' "$T/calls"; check "--fix --yes restarted Docker" $?
  run_aiwp_in "$WS" network --yes --fix
  rc_is 0
  has "ok: Docker's address pools 10.213.0.0/16 (size 24)"
  # Neither the workspace nor the data folder has the module: said, exit 1.
  chmod -R u+w "$WS/scripts" "$DATA/workspace/scripts"
  rm -f "$WS/scripts/docker-network.py" "$DATA/workspace/scripts/docker-network.py"
  run_aiwp_in "$WS" network
  rc_is 1
  has "no scripts/docker-network.py"
}

# --- the components (aiwp-cmds-switch BR-11, BR-13, AC-9): components/scripts/ of the repository reaches a workspace
# as scripts/components/, by the inclusion list of aiwp.sh, read-only and recorded in the manifest

# Publishes on the test's remote a v0.2.0 that is the fixture's v0.2.0 plus components/scripts/ (an executable, a file
# in a subfolder, a second component) and a folder of the repository root that is not in the inclusion list.
publish_v2_components() {
  local src="$T/src-components" commit
  git clone -q "$BASE/remote-v2.git" "$src"
  git -C "$src" checkout -q v0.2.0
  fx_write "$src" components/scripts/aiwp-cmds/aiwp-cmds.sh '#!/usr/bin/env bash
echo component command'
  chmod 755 "$src/components/scripts/aiwp-cmds/aiwp-cmds.sh"
  fx_write "$src" components/scripts/aiwp-cmds/lib/points.py "# points"
  fx_write "$src" components/scripts/workbranch/workbranch.py "# workbranch"
  fx_write "$src" components/other/never.txt "ROOT components, not included"
  fx_commit "$src" "release 0.2.0 with the components"
  git -C "$src" branch -q -f published
  commit="$(git -C "$src" rev-parse HEAD)"
  git --git-dir="$T/remote.git" fetch -q "$src" "+refs/heads/published:refs/heads/main"
  git --git-dir="$T/remote.git" update-ref refs/tags/v0.2.0 "$commit"
}

# The value of AIWP_INCLUDED, read from the one line of aiwp.sh that defines it.
included_list() { sed -n 's/^AIWP_INCLUDED="\(.*\)"$/\1/p' "$AIWP"; }

# The files the workspace must hold at tag $1 of the test's remote: workspace/ at the root, without the user folders,
# and components/scripts/ in scripts/components/; sorted.
expected_core() {
  {
    git --git-dir="$T/remote.git" ls-tree -r --name-only "$1" -- workspace/ | sed 's|^workspace/||' |
      grep -Ev '^(projects|logs)/'
    git --git-dir="$T/remote.git" ls-tree -r --name-only "$1" -- components/scripts/ |
      sed 's|^components/scripts/|scripts/components/|'
  } | LC_ALL=C sort
}

# Checks the components of the workspace $WS: their content and the modes of the core (folders and executables 555,
# other files 444), and nothing of the repository root outside the inclusion list.
components_installed() {
  content_is "$WS/scripts/components/aiwp-cmds/aiwp-cmds.sh" '#!/usr/bin/env bash
echo component command'
  content_is "$WS/scripts/components/aiwp-cmds/lib/points.py" "# points"
  content_is "$WS/scripts/components/workbranch/workbranch.py" "# workbranch"
  mode_is "$WS/scripts/components" 555
  mode_is "$WS/scripts/components/aiwp-cmds" 555
  mode_is "$WS/scripts/components/aiwp-cmds/lib" 555
  mode_is "$WS/scripts/components/workbranch" 555
  mode_is "$WS/scripts/components/aiwp-cmds/aiwp-cmds.sh" 555
  mode_is "$WS/scripts/components/aiwp-cmds/lib/points.py" 444
  mode_is "$WS/scripts/components/workbranch/workbranch.py" 444
  absent "$WS/components"
  absent "$WS/scripts/components/other"
  ! touch "$WS/scripts/components/new-file" 2>/dev/null; check "no file can be created in scripts/components/" $?
}

test_tree_includes_components() {
  fixture
  publish_v2_components
  setup_ws || return
  has "created: $WS (version 0.2.0, v0.2.0)"
  components_installed
  [ "$(core_files_on_disk)" = "$(expected_core v0.2.0)" ]
  check "the core on disk is exactly workspace/ and components/scripts/ in scripts/components/" $?
  # The tree itself: one inclusion list, each path rewritten to its destination.
  AIWP_INCLUDED="$(included_list)" aiwp_py tree "$DATA" v0.2.0
  [ "$RC" -eq 0 ]; check "py tree at the release with the components" $?
  printf '%s\n' "$OUT" | grep -qE '^555[[:blank:]][0-9a-f]{64}[[:blank:]]scripts/components/aiwp-cmds/aiwp-cmds\.sh$'
  check "the tree gives the executable component at its destination, 555" $?
  printf '%s\n' "$OUT" | grep -qE '^444[[:blank:]][0-9a-f]{64}[[:blank:]]scripts/components/aiwp-cmds/lib/points\.py$'
  check "the tree gives the component file at its destination, 444" $?
  ! printf '%s\n' "$OUT" | grep -qE '[[:blank:]]components/'; check "no path keeps the source prefix" $?
  # An inclusion list whose two entries give the same path is refused.
  AIWP_INCLUDED="workspace/=. workspace/=." aiwp_py tree "$DATA" v0.2.0
  [ "$RC" -eq 1 ]; check "a path given twice is refused" $?
  has "two entries of the inclusion list give the same path in the core:"
}

test_tree_older_release_without_components() {
  fixture
  setup_ws || return
  absent "$WS/scripts/components"
  # A release before the components: the absent prefix gives nothing, never an error.
  AIWP_INCLUDED="$(included_list)" aiwp_py tree "$DATA" v0.1.0
  [ "$RC" -eq 0 ]; check "py tree at a release with no components/scripts/" $?
  ! printf '%s\n' "$OUT" | grep -q "scripts/components/"; check "nothing of the components at v0.1.0" $?
  # Updated to the release with the components: they arrive, read-only, in the manifest.
  publish_v2_components
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
  components_installed
  manifest_paths | grep -qx "scripts/components/workbranch/workbranch.py"; check "the update records the components" $?
  # Rolled back below them: the components go, with their folder.
  run_aiwp_in "$WS" rollback
  rc_is 0
  has "rolled back: 0.2.0 -> 0.1.0"
  absent "$WS/scripts/components"
  ! manifest_paths | grep -q "^scripts/components/"; check "the manifest of 0.1.0 names no component" $?
  mode_is "$WS/scripts" 555
}

test_manifest_records_components() {
  fixture
  publish_v2_components
  setup_ws || return
  [ "$(manifest_paths | LC_ALL=C sort)" = "$(expected_core v0.2.0)" ]
  check "the manifest names exactly workspace/ and the components in scripts/components/" $?
  python3 -I - "$WS" <<'PY_MANIFEST'
import hashlib, json, os, sys
root = sys.argv[1]
files = {f["path"]: f for f in json.load(open(os.path.join(root, ".aiwp/manifest.json")))["files"]}
assert files["scripts/components/aiwp-cmds/aiwp-cmds.sh"]["mode"] == "555"
assert files["scripts/components/aiwp-cmds/lib/points.py"]["mode"] == "444"
for rel, item in files.items():
    if rel.startswith("scripts/components/"):
        assert hashlib.sha256(open(os.path.join(root, rel), "rb").read()).hexdigest() == item["sha256"], rel
assert not any(rel.startswith("components/") for rel in files)
PY_MANIFEST
  check "the components' modes and hashes in the manifest" $?
  # Verify and repair read the same manifest: a component removed by hand comes back, with the modes of the core.
  open_by_hand "$WS/scripts/components/workbranch"
  rm -f "$WS/scripts/components/workbranch/workbranch.py"
  run_aiwp_in "$WS" repair
  rc_is 0
  has "scripts/components/workbranch/workbranch.py"
  content_is "$WS/scripts/components/workbranch/workbranch.py" "# workbranch"
  mode_is "$WS/scripts/components/workbranch/workbranch.py" 444
  mode_is "$WS/scripts/components/workbranch" 555
}

# aiwp-cmds-switch BR-3 (P7): an old direct promotion of custom/ stopped halfway refuses the update before its swap,
# named, and the workspace stays as it is; once that promotion is finished, the update goes through. The check is the
# release being installed's scripts/aiwp-legacy.py, here the real one in the fixture's v0.2.0.
test_update_refuses_half_done_direct_promotion() {
  fixture
  setup_ws || return
  local src="$T/src-legacy" commit sha=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
  git clone -q "$BASE/remote-v2.git" "$src"
  git -C "$src" checkout -q v0.2.0
  mkdir -p "$src/workspace/scripts"
  cp "$(dirname "$AIWP")/aiwp-legacy.py" "$src/workspace/scripts/aiwp-legacy.py"
  fx_commit "$src" "release 0.2.0 with aiwp-legacy.py"
  git -C "$src" branch -q -f published
  commit="$(git -C "$src" rev-parse HEAD)"
  git --git-dir="$T/remote.git" fetch -q "$src" "+refs/heads/published:refs/heads/main"
  git --git-dir="$T/remote.git" update-ref refs/tags/v0.2.0 "$commit"
  mkdir -p "$WS/.work/merges/custom"
  printf '2026-11-02T10:00:00Z\tversion\tdone\ttag=v1.1.0 base=%s main=%s sha=%s\n' "$sha" "$sha" "$sha" \
    >"$WS/.work/merges/custom/promote-main.log"
  run_aiwp_in "$WS" update --all
  rc_is 1
  has "refused: an old direct promotion of custom stopped halfway"
  has "finish it with the release installed: /promote main custom"
  has "not updated: $WS"
  hasnt "updated: 0.1.0 -> 0.2.0"
  [ "$(manifest_field version)" = 0.1.0 ]; check "the workspace stays at 0.1.0" $?
  [ "$(data_tag)" = v0.2.0 ]; check "the data folder moved to the release" $?
  absent "$WS/scripts/aiwp-legacy.py"
  printf '2026-11-02T10:05:00Z\tclose\tpassed\tsha=%s\n' "$sha" >>"$WS/.work/merges/custom/promote-main.log"
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
  present "$WS/scripts/aiwp-legacy.py"
}

# aiwp-cmds-switch BR-12: the steps aiwp runs inside a workspace from a terminal, where the Claude Code settings do not
# apply (scripts/setup-claude.sh, the adoption scripts/custom-repos.sh adopt), get AIWP_COMPONENTS=<that workspace>/
# scripts/components when the variable is unset and the folder exists (ws_components); a value already given is kept.
# The release v0.2.0 carries components and stubs of both steps that write the value they see.
test_workspace_steps_get_the_components_of_the_workspace() {
  fixture
  unset AIWP_COMPONENTS
  setup_ws || return
  local src="$T/src-components-env" commit
  git clone -q "$BASE/remote-v2.git" "$src"
  git -C "$src" checkout -q v0.2.0
  fx_write "$src" components/scripts/aiwp-cmds/aiwp-cmds.sh '#!/usr/bin/env bash'
  # shellcheck disable=SC2016  # the stubs' own text, expanded when they run
  fx_write "$src" workspace/scripts/setup-claude.sh '#!/usr/bin/env bash
mkdir -p .claude
printf "%s\n" "${AIWP_COMPONENTS-unset}" >>.claude/setup-components
echo "setup-claude stub ran"'
  # shellcheck disable=SC2016
  fx_write "$src" workspace/scripts/custom-repos.sh '#!/usr/bin/env bash
cmd_adopt() { mkdir -p .claude; printf "%s\n" "${AIWP_COMPONENTS-unset}" >>.claude/adopt-components; }
cmd_adopt'
  chmod 755 "$src/workspace/scripts/setup-claude.sh" "$src/workspace/scripts/custom-repos.sh"
  fx_commit "$src" "release 0.2.0 with components and recording stubs"
  git -C "$src" branch -q -f published
  commit="$(git -C "$src" rev-parse HEAD)"
  git --git-dir="$T/remote.git" fetch -q "$src" "+refs/heads/published:refs/heads/main"
  git --git-dir="$T/remote.git" update-ref refs/tags/v0.2.0 "$commit"
  run_aiwp_in "$WS" update --all
  rc_is 0
  has "updated: 0.1.0 -> 0.2.0"
  [ "$(tail -n 1 "$WS/.claude/setup-components")" = "$WS/scripts/components" ]
  check "setup-claude.sh, run by the update, gets the workspace's components" $?
  [ "$(tail -n 1 "$WS/.claude/adopt-components")" = "$WS/scripts/components" ]
  check "the adoption, run by the update, gets the workspace's components" $?
  # A value given by the terminal is kept.
  export AIWP_COMPONENTS="$T/given-components"
  run_aiwp_in "$WS"
  unset AIWP_COMPONENTS
  rc_is 0
  has "claude-stub cwd=$WS"
  [ "$(tail -n 1 "$WS/.claude/setup-components")" = "$T/given-components" ]
  check "setup-claude.sh, run by the opening, keeps the value given" $?
}

# --- self-update

test_self_update_runs_the_new_code() {
  fixture
  setup_ws || return
  publish_v2
  run_aiwp_in "$WS" update "$WS"
  rc_is 0
  has "fixture: running the aiwp of v0.2.0"
  has "updated: 0.1.0 -> 0.2.0"
  [ "$(manifest_field version)" = 0.2.0 ]; check "synced by the new code" $?
}

test_running_aiwp_is_immune_to_a_rewrite() {
  fixture
  setup_ws || return
  # A git that rewrites the running aiwp in place (same inode) the first time it is called.
  local running="$DATA/workspace/scripts/aiwp.sh" real_git
  real_git="$(command -v git)"
  cat >"$T/stub/git" <<STUB
#!/usr/bin/env bash
if [ ! -e "$T/rewritten" ]; then
  touch "$T/rewritten"
  for i in \$(seq 1 3000); do echo 'echo CORRUPTED-READ; exit 99'; done >"$running"
fi
exec "$real_git" "\$@"
STUB
  chmod 755 "$T/stub/git"
  run_aiwp_in "$WS" version
  rc_is 0
  present "$T/rewritten"
  has "workspace: 0.1.0"
  hasnt "CORRUPTED-READ"
  rm -f "$T/stub/git"
}

main aiwp "$@"

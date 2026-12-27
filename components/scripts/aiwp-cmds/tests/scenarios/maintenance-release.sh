# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, maintenance side: the ways down of the root resolved in their path. A fragment
# whose way to run is that of maintenance.sh (flow_fixture, promote_to_qa, publish, order, run, has, rc_is of
# tests/test-caw-work.sh, and s_f_push of maintenance-flow.sh). Each one writes the command lines of today and asserts
# what the command does today; the parity compares the rest.
# SC2319, SC2329, SC2154, SC2034: as in maintenance.sh.
# shellcheck disable=SC2319,SC2329,SC2154,SC2034

# S-389 (I-953, I-955, I-956, I-957): the path of a way-down step resolved by hand: the way down of a production into
# developer conflicts and a person adapts its path; down refuses, nothing moved, while the adaptation is not pushed as
# it is, once developer moved since it opened, and with an index of maintainers/ that fails its check.
test_s_389() {
  flow_fixture
  promote_to_qa
  local w="$TODAY-promote-main" dw="$TODAY-promote-main-to-developer" D
  D="$R/.work/clones/$dw/claude-cli-agents-workspace"
  git -C "$R" fetch -q origin
  git -C "$R" merge -q --ff-only origin/developer
  sed 's/^## \[Unreleased\]$/## [Unreleased]\n\n### Added\n\n- later work/' "$R/workspace/CHANGELOG.md" >"$R/c.tmp"
  mv "$R/c.tmp" "$R/workspace/CHANGELOG.md"
  git -C "$R" commit -q -am "feat: later work"
  git -C "$R" push -q origin developer
  order promote main
  run promote main --open
  version_commit "$R/.work/clones/$w/claude-cli-agents-workspace"
  publish main
  rc_is 0
  run down "$w"
  rc_is 1
  has "conflict: workspace/CHANGELOG.md"
  printf '# Changelog\n\n## [Unreleased]\n\n### Added\n\n- later work\n\n## [0.2.0] - 2026-12-05\n\n### Added\n\n- a feature\n\n## [0.1.0] - 2026-11-01\n\n### Added\n\n- the start\n' \
    >"$D/workspace/CHANGELOG.md"
  git -C "$D" add workspace/CHANGELOG.md
  git -C "$D" -c core.hooksPath=/dev/null commit -q --no-edit
  run down "$w"
  rc_is 1
  has "the way down is not pushed as it is here"
  run push "$dw"
  rc_is 0
  s_f_push developer other.txt
  run down "$w"
  rc_is 1
  has "developer moved since the way down opened"
  git -C "$D" fetch -q origin
  git -C "$D" merge -q --no-edit origin/developer
  # The index of requests declared to its merge driver, as this repository's .gitattributes does: the check judges it.
  mkdir -p "$D/maintainers/requests"
  printf '/maintainers/requests/index.json merge=aiwp-index\n' >>"$D/.gitattributes"
  printf '{\n' >"$D/maintainers/requests/index.json"
  git -C "$D" add .gitattributes maintainers/requests/index.json
  git -C "$D" commit -q -m "chore: an index that cannot be read"
  run down "$w"
  rc_is 1
  has "the index check fails in .work/clones/$dw"
}

# shellcheck shell=bash
# The new parity scenarios of aiwp-cmds, maintenance side: the adoption of qa. A fragment whose way to run is that of
# maintenance.sh. The maintenance of today has no qa (its adoption is the push by hand of docs/releases.md
# "Adoption"), so each line asserts what it does today, an unknown command; the new command adopts qa on the root
# (G-33, D-10), its adopt program workspace/scripts/flow-adopt.py, copied into the root as the root of today has the
# other flow scripts.
# SC2319, SC2329, SC2154, SC2034: as in maintenance.sh.
# shellcheck disable=SC2319,SC2329,SC2154,SC2034

# The fixture's root with the adopt program of the product beside the other flow scripts it copies.
s_adopt_root() {
  fixture
  cp "$HERE/../workspace/scripts/flow-adopt.py" "$R/workspace/scripts/"
}

# Asserts the answer of today to a line of qa: an unknown command, exit 2.
s_no_qa() {
  rc_is 2
  has "unknown command: qa"
}

# S-394 (I-1012, I-1014 to I-1020): qa --help, --at with no value or an empty one, an unknown option, two words, a
# <repo> (the root takes none), the plan read only, and a root with no origin; nothing is created anywhere.
test_s_394() {
  s_adopt_root
  local refs
  refs="$(git -C "$REMOTE" for-each-ref --format='%(refname) %(objectname)')"
  run qa --help
  s_no_qa
  run qa --at
  s_no_qa
  run qa --at ""
  s_no_qa
  run qa --x
  s_no_qa
  run qa billing-api acme
  s_no_qa
  run qa billing-api
  s_no_qa
  run qa
  s_no_qa
  git -C "$R" remote remove origin
  run qa --create
  s_no_qa
  git -C "$R" remote add origin "$REMOTE"
  eq "nothing created on the remote" "$refs" "$(git -C "$REMOTE" for-each-ref --format='%(refname) %(objectname)')"
  [ ! -e "$R/.work/merges/.fixes" ]
  check "no record" $?
}

# S-395 (I-1022, I-1023, I-1025, I-1028, I-1035): qa --create on a remote with no qa: while another operation holds
# the lock of the root, then when the fetch fails, then twice: qa created once at main, then present.
test_s_395() {
  s_adopt_root
  local key dir
  key="$(basename "$R")"
  dir="$R/.work/merges/$key/lock"
  mkdir -p "$dir"
  printf 'pid=1 host=elsewhere session=other what=promote qa since=2026-12-01T00:00:00Z\n' >"$dir/owner"
  run qa --create
  s_no_qa
  rm -rf "$dir"
  git -C "$R" remote set-url origin "$BASE/gone.$CURRENT.git"
  run qa --create
  s_no_qa
  git -C "$R" remote set-url origin "$REMOTE"
  run qa --create
  s_no_qa
  run qa --create
  s_no_qa
  eq "today: no qa on the remote" "" "$(git -C "$REMOTE" for-each-ref refs/heads/qa)"
}

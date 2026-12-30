#!/usr/bin/env bash
# Scenarios of scripts/execute-before-commit.sh on one throwaway git repository.
# Run: bash scripts/tests/execute-before-commit/test-execute-before-commit.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$(cd "$HERE/../.." && pwd)/execute-before-commit.sh"
HOME="$(mktemp -d "${TMPDIR:-/tmp}/ebc-home.XXXXXX")"
export LC_ALL=C GIT_CONFIG_NOSYSTEM=1 HOME
REPO="$HOME/repo"
trap 'rm -rf "$HOME"' EXIT
FAILED=0

ok() { # description, condition status
  if [ "$2" -eq 0 ]; then echo "ok $1"; else echo "FAIL $1"; FAILED=$((FAILED + 1)); fi
}

git init -q -b feat/x "$REPO"
git -C "$REPO" -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m init

out="$(bash "$SCRIPT" "$REPO" feat/x)"
ok "a clean branch has nothing to test" "$(case "$out" in *"Nothing to test"*) echo 0 ;; *) echo 1 ;; esac)"

echo a > "$REPO/a.txt"
echo ignored.txt > "$REPO/.gitignore"
echo x > "$REPO/ignored.txt"
out="$(bash "$SCRIPT" "$REPO" feat/x)"
ok "a new file is in the diff" "$(case "$out" in *"+++ b/a.txt"*) echo 0 ;; *) echo 1 ;; esac)"
ok "an ignored file is left out" "$(case "$out" in *ignored.txt\ \|*) echo 1 ;; *) echo 0 ;; esac)"
ok "the real index is not touched" "$([ -z "$(git -C "$REPO" diff --cached --name-only)" ] && echo 0 || echo 1)"

out="$(bash "$SCRIPT" "$REPO" main)"
rc=$?
ok "main prints nothing and exits 0" "$([ "$rc" -eq 0 ] && [ -z "$out" ] && echo 0 || echo 1)"

bash "$SCRIPT" "$REPO" feat/y > /dev/null 2>&1
rc=$?
ok "another branch is refused with 1" "$([ "$rc" -eq 1 ] && echo 0 || echo 1)"

bash "$SCRIPT" "$REPO" > /dev/null 2>&1
rc=$?
ok "a missing argument exits 2" "$([ "$rc" -eq 2 ] && echo 0 || echo 1)"

git -C "$REPO" branch developer
git -C "$REPO" add -A
git -C "$REPO" -c user.name=t -c user.email=t@example.com commit -q -m work
echo b > "$REPO/b.txt"
out="$(bash "$SCRIPT" "$REPO" feat/x)"
ok "a committed change leaves the local diff" "$(case "$out" in *"b/a.txt"*) echo 1 ;; *"+++ b/b.txt"*) echo 0 ;; *) echo 1 ;; esac)"
out="$(bash "$SCRIPT" "$REPO" feat/x developer)"
ok "the merge diff holds the commits and the local changes" "$(case "$out" in *"+++ b/a.txt"*"+++ b/b.txt"*) echo 0 ;; *) echo 1 ;; esac)"

bash "$SCRIPT" "$REPO" feat/x no-such-branch > /dev/null 2>&1
rc=$?
ok "a base not found is refused with 1" "$([ "$rc" -eq 1 ] && echo 0 || echo 1)"

git -C "$REPO" checkout -q --detach
bash "$SCRIPT" "$REPO" HEAD > /dev/null 2>&1
rc=$?
ok "a detached HEAD that is no release path is refused with 1" "$([ "$rc" -eq 1 ] && echo 0 || echo 1)"
git -C "$REPO" config release.kind release
out="$(bash "$SCRIPT" "$REPO" HEAD developer)"
ok "a release path is named HEAD" "$(case "$out" in *"Work branch: HEAD"*"+++ b/b.txt"*) echo 0 ;; *) echo 1 ;; esac)"
bash "$SCRIPT" "$REPO" feat/x > /dev/null 2>&1
rc=$?
ok "a release path is no work branch" "$([ "$rc" -eq 1 ] && echo 0 || echo 1)"

[ "$FAILED" -eq 0 ] || { echo "failed: $FAILED"; exit 1; }
echo "ok: all"

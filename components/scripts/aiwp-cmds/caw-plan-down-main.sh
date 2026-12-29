#!/usr/bin/env bash
# caw-plan-down-main.sh: the plan of the proof of a step of a production's cycle close resolved in its path, where the
# repository is the root of the maintenance: the validations of the difference against the branch below, then the
# proofs of the areas of scripts/proofs.json that the files adapted by the person fall in (those that differ from git's
# own merge of the two parents, the migration folder left out), never a suite of an area nothing adapted touches. The
# program the profile names as caller.publication.plans.down-main; publication.py runs it as
# <plan> <worktree> <base> <commit>, <base> the tip of the branch the step goes into.
#
# Usage: caw-plan-down-main.sh <worktree> <base> <commit>
# Exit: the first command that fails, its own code; 0 every one passed; 2 a usage error, 1 the areas unreadable.
# Example: caw-plan-down-main.sh /tmp/publication-x/tree 0123abc 4567def
set -euo pipefail

[ $# -eq 3 ] || { echo "error: usage: caw-plan-down-main.sh <worktree> <base> <commit>" >&2; exit 2; }
cd "$1"
# The maintenance's scripts: scripts/, or tests/ in a tree from before their move (a fix of qa or main cut before
# the promotion that carries it; until the request remove-tests-stubs).
dir=scripts
[ -f scripts/check.sh ] || [ ! -f tests/check.sh ] || dir=tests
bash "$dir/check.sh" --validations --base "$2" --i18n-pending
files=()
if tree="$(git merge-tree --write-tree --no-messages HEAD^1 HEAD^2 2>/dev/null | head -n 1)" &&
  git cat-file -e "$tree^{tree}" 2>/dev/null; then
  while IFS= read -r file; do files+=("$file"); done < <(git diff --name-only "$tree" HEAD -- . ':(exclude)migration')
fi
[ "${#files[@]}" -gt 0 ] || exit 0
proofs="$(python3 -I -B "$dir/proofs.py" --root . list --json | PROOFS="$dir/proofs.py" python3 -I -c '
import json, os, subprocess, sys
data = json.load(sys.stdin)
out = subprocess.run([sys.executable, "-I", "-B", os.environ["PROOFS"], "--root", ".", "areas", *sys.argv[1:]],
                     capture_output=True, text=True, check=False)
names = set()
for line in out.stdout.splitlines():
    names.update(name.strip() for name in line.rpartition(": ")[2].split(","))
seen = []
for area in data["areas"]:
    if area["name"] in names:
        for proof in area["proofs"]:
            if proof["command"] not in seen:
                seen.append(proof["command"])
print(json.dumps(seen))
' "${files[@]}")" || { echo "error: the areas of $dir/proofs.json could not be read" >&2; exit 1; }
while IFS= read -r line; do
  [ -n "$line" ] || continue
  words=()
  while IFS= read -r word; do words+=("$word"); done < <(printf '%s' "$line" | python3 -I -c 'import json, sys; print("\n".join(json.load(sys.stdin)))')
  echo "plan: ${words[*]}" >&2
  "${words[@]}"
done < <(printf '%s' "$proofs" | python3 -I -c 'import json, sys; [print(json.dumps(c)) for c in json.load(sys.stdin)]')

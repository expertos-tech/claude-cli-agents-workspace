# shellcheck shell=bash
# The one scenario of the migration records of a fix that the product's suite (scripts/tests/git-flow/groups/
# bugfix.sh, test_bugfix_migration_parity_fix_of_main) and the flow rehearsal of the maintenance of this product
# (tests/flow-lab.sh, step fix-main) both run, each through its own flow (AC-13 of bugfix-migration): a fix of main
# with one correction of each situation. Each flow takes the same steps with the same text: the lower branch (qa)
# holds a commit of its own first (parity_lower); the fix makes three corrections (parity_correction), each with its
# section of the guide (parity_section), suggested and recorded with its summary and situation; the step into qa
# conflicts on the file to adapt, which the session adapts (parity_adapt), then records each outcome (parity_outcome,
# its notes parity_notes); the step into developer is a clean merge, merged recorded by the flow. Each one then prints
# its records normalized (parity_normal) and compares them with migration-parity.expected, beside this file: the same
# suggestions, outcomes, history and guide, whatever the paths, keys, shas and times. Sourced; every location an
# input; names invented.

# The folder of the scenario's files, relative to the repository (under workspace/ so the maintenance's fix makes a
# product version).
PARITY_DIR="workspace/flow-lab-parity"
# The expected result, normalized.
# shellcheck disable=SC2034  # read by the suites that source this file
PARITY_EXPECTED="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)/migration-parity.expected"
# The subject of the lower branch's own commit, and of each correction's commit (index n, from 1).
# shellcheck disable=SC2034
PARITY_LOWER_SUBJECT="fix: the parity scenario, the lower side"
# shellcheck disable=SC2034  # read by the suites that source this file
PARITY_SUBJECTS=("" "fix: the parity scenario, merged as it is" "fix: the parity scenario, already on the lower branch"
  "fix: the parity scenario, to adapt")
# shellcheck disable=SC2034
PARITY_SUMMARIES=("" "Merged as it is" "Already on the lower branch" "To adapt on the lower branch")
# shellcheck disable=SC2034
PARITY_SITUATIONS=("" merge already-fixed adapt)

# parity_lower <tree>: writes the files of the lower branch's own commit (one file the fix makes already-fixed, one it
# makes to adapt, one more so that commit is no patch of the fix).
parity_lower() {
  mkdir -p "$1/$PARITY_DIR"
  printf 'the line of the lower branch\n' >"$1/$PARITY_DIR/adapt.txt"
  printf 'fixed on both sides\n' >"$1/$PARITY_DIR/fixed.txt"
  printf 'a note of the lower branch\n' >"$1/$PARITY_DIR/note.txt"
}

# parity_correction <tree> <n>: writes the files of correction C-<n>: 1 merge, 2 already-fixed, 3 adapt.
parity_correction() {
  mkdir -p "$1/$PARITY_DIR"
  case "$2" in
    1) printf 'merged as it is\n' >"$1/$PARITY_DIR/merge.txt" ;;
    2) printf 'fixed on both sides\n' >"$1/$PARITY_DIR/fixed.txt" ;;
    3) printf 'the line of the fix\n' >"$1/$PARITY_DIR/adapt.txt" ;;
  esac
}

# parity_section <n>: prints the section of the guide of C-<n> the session writes (none for merge).
parity_section() {
  case "$1" in
    2) printf '\n## C-2: %s\n\n- %s/fixed.txt: the lower branch holds the same line.\n' "${PARITY_SUMMARIES[2]}" "$PARITY_DIR" ;;
    3) printf '\n## C-3: %s\n\n- %s/adapt.txt: keep the line of the lower branch, the line of the fix after it.\n' \
      "${PARITY_SUMMARIES[3]}" "$PARITY_DIR" ;;
  esac
}

# parity_adapt <tree>: the session's adaptation of the file in conflict on the step into qa, as its section says.
parity_adapt() {
  printf 'the line of the lower branch\nthe line of the fix\n' >"$1/$PARITY_DIR/adapt.txt"
}

# parity_outcome <n>: the outcome the session records for C-<n> on the step it adapted.
parity_outcome() {
  case "$1" in
    1) echo merged ;;
    2) echo synchronized ;;
    *) echo adapted ;;
  esac
}

# parity_notes <step>: prints the notes of a step the session adapted, under the last section of the guide.
parity_notes() {
  printf '\n### Step %s\n\nThe line of %s kept, the line of the fix after it.\n' "$1" "$1"
}

# parity_normal <index.json> <guide> <work>
# Prints the record of the fix normalized: its entry of the index as JSON with the branch's slug, the repository's
# key, folder, guide and base, every sha and every time replaced by a placeholder; then the guide with the work, the
# branch and the key replaced the same way.
parity_normal() {
  python3 -I - "$@" <<'PY'
import json
import re
import sys

index, guide, work = sys.argv[1:4]
with open(index, encoding='utf-8') as handle:
    fix = json.load(handle)['fixes'][work]
key = next(iter(fix['repos']))
branch = fix['branch']
sha = re.compile(r'\b[0-9a-f]{40}\b|\b[0-9a-f]{12}\b')


def text(value):
    """A string with its shas, the work and the key replaced."""
    return sha.sub('<sha>', value).replace(work, '<work>').replace(key, '<key>')


def walk(value):
    """The value with every string normalized and every time a placeholder."""
    if isinstance(value, dict):
        return {k: '<time>' if k in ('at', 'recordedAt') else walk(v) for k, v in value.items()}
    if isinstance(value, list):
        return [walk(v) for v in value]
    return text(value) if isinstance(value, str) else value


fix['branch'] = branch.split('/', 1)[0] + '/<slug>'
fix['repos'] = {'<key>': {'folder': '<folder>', 'base': '<sha>', 'guide': '<guide>'}}
print(json.dumps(walk(fix), indent=2, sort_keys=True))
print('--- the guide')
with open(guide, encoding='utf-8') as handle:
    print(text(handle.read().replace(branch, fix['branch'])), end='')
PY
}

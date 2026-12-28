"""Tests of the worlds of the parity harness with git: one lab for the whole class, a suite whose fixture makes a bare
remote and a local repository, and scenarios run whole in the areas of its slots, with stand-ins of both commands.
The fixture runs as written only the first time its key is met in an area; every later case gets its repositories
back by git.

Run (needs git, outside a Claude Code session: the session's git refuses new repositories):
  python3 -I -B components/scripts/aiwp-cmds/tests/test_world.py [<TestCase>[.<test>]...]
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COMMAND = os.path.dirname(HERE)
MARKS = os.path.join(os.path.dirname(COMMAND), 'repo-marks')
SCRIPT = os.path.join(HERE, 'parity.py')
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

import scratch  # noqa: E402, F401  (TMPDIR, required: scratch.py)
from parity import compare, lab, matrix, report, runs, suite, trees, world  # noqa: E402

SUITE = """#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
CURRENT=""
FAILED=0
OUT=""
RC=0
R=""
REMOTE=""
check() {
  if [ "$2" -ne 0 ]; then
    FAILED=$((FAILED + 1))
    echo "FAIL $CURRENT: $1"
  fi
}
fixture() {
  R="$BASE/ws.$CURRENT"
  REMOTE="$BASE/remote.$CURRENT.git"
  rm -rf "$R" "$REMOTE"
  echo "init $CURRENT" >>"$INIT_LOG"
  git init -q --bare -b main "$REMOTE"
  git init -q -b main "$R"
  mkdir -p "$R/scripts" "$R/custom"
  cp "$HERE/x.sh" "$R/scripts/x.sh"
  printf 'one\\n' >"$R/file.txt"
  git -C "$R" add -A
  git -C "$R" commit -q -m base
  git -C "$R" remote add origin "$REMOTE"
  git -C "$R" push -q origin main
  export FIXTURE_DONE=1
}
calling_fixture() {
  fixture
  bash "$R/scripts/x.sh" say hello >/dev/null 2>&1
}
the_case() {
  [ "$(cat "$R/file.txt")" = one ]; check "file.txt as built" $?
  [ -z "$(git -C "$REMOTE" for-each-ref refs/heads/stray)" ]; check "no stray branch" $?
  [ "${FIXTURE_DONE:-}" = 1 ]; check "the fixture's export" $?
  OUT="$(bash "$R/scripts/x.sh" say "two words" 2>&1)"
  RC=$?
  [ "$OUT $RC" = "said two words 3" ] || check "[$OUT] $RC" 1
  printf 'two\\n' >"$R/file.txt"
  git -C "$R" commit -qam change
  git -C "$R" push -q origin main
  git -C "$R" switch -q -c case-branch
  git -C "$R" push -q origin case-branch
}
test_one() {
  fixture
  the_case
}
test_two() {
  fixture
  the_case
}
test_gone() {
  fixture
  the_case
  rm -rf "$REMOTE"
}
test_refused() {
  calling_fixture
  the_case
}
only=""
while [ $# -gt 0 ]; do
  case "$1" in --only) only="$2"; shift ;; esac
  shift
done
"$only"
exit "$FAILED"
"""
OLD = '#!/usr/bin/env bash\necho "said $2" >&2\ntouch "$(dirname "$0")/../made"\nexit 3\n'
NEW = """#!/usr/bin/env bash
root="$(sed -n 's/^  "root": "\\(.*\\)",$/\\1/p' "$2")"
echo "said $4" >&2
touch "$root/made"
exit 3
"""
FUNCTIONS = {'S-001': 'test_one', 'S-002': 'test_two', 'S-003': 'test_gone', 'S-004': 'test_refused'}


def write(path, text, mode=0o644):
    """Writes a file and its folders."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    os.chmod(path, mode)


def git(*words):
    """The output of git."""
    return subprocess.run(['git', *words], capture_output=True, text=True, check=True).stdout.strip()


class WorldTest(unittest.TestCase):
    """One lab for the class: S-001 builds the world of each area, S-002 gets it back by git."""

    @classmethod
    def setUpClass(cls):
        """The lab laid out by hand, then S-001 and S-002 in slot 0."""
        cls.top = os.path.realpath(tempfile.mkdtemp())
        cls.lab = os.path.join(cls.top, 'lab')
        cls.inits = os.path.join(cls.top, 'inits.log')
        cls.saved = os.environ.get('INIT_LOG')
        os.environ['INIT_LOG'] = cls.inits
        lab.own(cls.lab)
        os.makedirs(os.path.join(cls.lab, 'harness'))
        trees.copied(os.path.join(HERE, 'parity'), os.path.join(cls.lab, 'harness', 'parity'), ('__pycache__',))
        shutil.copy2(SCRIPT, os.path.join(cls.lab, 'harness', 'parity.py'))
        trees.copied(MARKS, os.path.join(cls.lab, 'components', 'repo-marks'), ('tests', '__pycache__'))
        argv = trees.harness_argv(cls.lab)
        for variant, text in (('old', suite.instrumented(OLD, argv)), ('new', suite.stand_in(argv))):
            write(os.path.join(cls.lab, variant, 's', 'suite.sh'), SUITE)
            write(os.path.join(cls.lab, variant, 's', 'x.sh'), text, 0o755)
        write(os.path.join(cls.lab, 'bin', 'docker'), trees.DOCKER, 0o755)
        write(os.path.join(cls.lab, 'command', 'aiwp-cmds.sh'), NEW, 0o755)
        write(os.path.join(cls.lab, 'command', 'profiles', 'product.json'),
              trees.read_text(os.path.join(COMMAND, 'profiles', 'product.json')))  # fmt: skip
        data = lab.read_json(os.path.join(HERE, 'parity', 'matrix.json'))
        data['sides'] = {'P': {**data['sides']['P'], 'script': 's/x.sh', 'suites': ['s'],
                               'worlds': {'s/suite.sh': ['fixture', 'calling_fixture']}}}  # fmt: skip
        data['scenarios'] = {name: {'title': 't', 'sources': {'P': {'suite': 's/suite.sh', 'function': function}},
                                    'rows': ['I-001']} for name, function in FUNCTIONS.items()}  # fmt: skip
        cls.held = matrix.Matrix(data)
        cls.verdicts = {name: cls.ran(name) for name in ('S-001', 'S-002')}
        cls.built = cls.init_lines()

    @classmethod
    def tearDownClass(cls):
        """The lab goes; the environment as it was."""
        if cls.saved is None:
            os.environ.pop('INIT_LOG', None)
        else:
            os.environ['INIT_LOG'] = cls.saved
        lab.remove(cls.top)

    @classmethod
    def ran(cls, name, slot=0):
        """Runs a scenario whole in a slot; returns its verdict."""
        scenario = runs.Scenario(cls.lab, cls.held, name, 'P', 'made-of')
        text = scenario.text('')
        scenario.run(text, scenario.key(text), 120, runs.Groups(), slot)
        return report.judge(scenario, cls.held)

    @classmethod
    def init_lines(cls):
        """How many times the fixture ran as written."""
        return len(lab.read(cls.inits).splitlines()) if os.path.exists(cls.inits) else 0

    def area(self, variant, slot=0):
        """The area of the suite in a slot."""
        return world.Area(self.lab, slot, variant, 's/suite.sh', 'tmp', 'git')

    def assert_parked(self, slot=0):
        """BASE empty and t/ holding only it, the world parked as built: the case's commit, branch and file gone."""
        for variant in runs.VARIANTS:
            area = self.area(variant, slot)
            self.assertEqual((os.listdir(area.t), os.listdir(area.roots['base'])), (['tmp.parityworld'], []))
            parked = os.path.join(area.parked, 'base')
            self.assertEqual(sorted(os.listdir(parked)), ['remote.test_parityworld.git', 'ws.test_parityworld'])
            remote = os.path.join(parked, 'remote.test_parityworld.git')
            self.assertEqual(git('--git-dir', remote, 'for-each-ref', '--format=%(refname)'), 'refs/heads/main')
            ws = os.path.join(parked, 'ws.test_parityworld')
            self.assertEqual(trees.read_text(os.path.join(ws, 'file.txt')), 'one\n')
            self.assertEqual(git('-C', ws, 'log', '--format=%s'), 'base')
            self.assertEqual(area.load()['counters']['failures'], 0)

    def test_built_once_then_brought_back(self):
        """S-001 misses and builds one world per area; S-002 is a hit in both: no repository made again; both pass."""
        self.assertEqual([one['status'] for one in self.verdicts.values()], ['passed', 'passed'],
                         [report.scenario_text(runs.Scenario(self.lab, self.held, name, 'P', ''), one)
                          for name, one in self.verdicts.items()])  # fmt: skip
        self.assertEqual(self.built, 2)
        for variant in runs.VARIANTS:
            state = self.area(variant).load()
            self.assertGreaterEqual(state['counters']['hits'], 1)
            self.assertEqual([entry['builder'] for entry in state['keys'].values() if 'never' not in entry],
                             ['fixture'])  # fmt: skip
        self.assert_parked()

    def test_the_same_body_leaves_the_same_state(self):
        """S-002's state after its call, normalized, is S-001's: the same world, brought back."""
        self.assertEqual(self.state_after('S-001'), self.state_after('S-002'))

    def state_after(self, name, variant='old'):
        """The normalized state after the first call of a scenario's variant, its function's name written alike."""
        folder = os.path.join(self.lab, 'runs', f'{name}.P', variant)
        done = lab.read_json(os.path.join(self.lab, 'runs', f'{name}.P', 'done.json'))
        run = compare.Run(folder, done['runs'][variant], (), False)
        return run.text(json.dumps(run.commands[0]['state'], sort_keys=True)).replace(FUNCTIONS[name], '<function>')

    def test_a_remote_the_case_deleted_is_made_again_once(self):
        """S-003 deletes the remote; the next hit makes it again from the store, once, and the builder never runs."""
        before = {variant: self.area(variant).load()['counters']['remade'] for variant in runs.VARIANTS}
        inits = self.init_lines()
        self.assertEqual(self.ran('S-003')['status'], 'passed')
        self.assertEqual(self.ran('S-001')['status'], 'passed')
        for variant in runs.VARIANTS:
            self.assertEqual(self.area(variant).load()['counters']['remade'] - before[variant], 1)
        self.assertEqual(self.init_lines(), inits)
        self.assert_parked()

    def test_a_write_into_a_parked_world_is_brought_back(self):
        """A file changed and a branch made in the parked copies: the next hit's check finds them and brings them
        back, so the case sees the world as built."""
        for variant in runs.VARIANTS:
            parked = os.path.join(self.area(variant).parked, 'base')
            write(os.path.join(parked, 'ws.test_parityworld', 'file.txt'), 'dirty\n')
            remote = os.path.join(parked, 'remote.test_parityworld.git')
            git('--git-dir', remote, 'update-ref', 'refs/heads/stray', 'refs/heads/main')
        self.assertEqual(self.ran('S-002')['status'], 'passed')
        self.assert_parked()

    def test_a_builder_that_runs_the_command_is_never_kept(self):
        """calling_fixture records a call: refused, the case still runs as written, and the summary says it."""
        totals = world.totals(self.lab)
        self.assertEqual(self.ran('S-004')['status'], 'passed')
        for variant in runs.VARIANTS:
            refused = [entry for entry in self.area(variant).load()['keys'].values() if 'never' in entry]
            self.assertEqual([(one['builder'], one['never']) for one in refused],
                             [('calling_fixture', 'it ran a call the harness records')])  # fmt: skip
        facts = {'base': 'a' * 40, 'started': 0, 'seconds': 1, 'sides': ['P'],
                 'worlds': world.summary_line(totals, world.totals(self.lab))}  # fmt: skip
        os.makedirs(os.path.join(self.lab, 'results'), exist_ok=True)
        said = report.summary(os.path.join(self.lab, 'results'), self.held, {}, facts)
        self.assertIn('never kept: calling_fixture (it ran a call the harness records)', said)
        self.assert_parked()

    def test_the_same_key_builds_the_same_world_elsewhere(self):
        """Slot 1, whose area never ran a case, builds the key again: its state, normalized, is the one of slot 0's
        world after all its cases."""
        inits = self.init_lines()
        self.assertEqual(self.ran('S-002', slot=1)['status'], 'passed')
        self.assertEqual(self.init_lines() - inits, 2)
        self.assertEqual(self.state_after('S-002'), self.state_after('S-001'))
        self.assert_parked(slot=1)


class ProbeTest(unittest.TestCase):
    """The probe of the lab: its repository made once, main put back by git after each commit."""

    def test_a_second_probe_makes_no_repository(self):
        """Two probes pass; the second finds the repository of the first (no new init), with main at the sha the first
        left and its file as committed."""
        folder = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        environment = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}

        def main_of():
            """The sha of main, and the inode of the probe's .git folder."""
            done = subprocess.run(['git', 'rev-parse', 'refs/heads/main'], cwd=os.path.join(folder, 'probe'),
                                  env=environment, capture_output=True, text=True, check=True)  # fmt: skip
            sha = done.stdout.strip()
            return sha, os.stat(os.path.join(folder, 'probe', '.git')).st_ino

        self.assertEqual(lab.probe(folder, environment), '')
        first = main_of()
        self.assertEqual(lab.probe(folder, environment), '')
        self.assertEqual(main_of(), first)
        status = subprocess.run(['git', 'status', '--porcelain'], cwd=os.path.join(folder, 'probe'), env=environment,
                                capture_output=True, text=True, check=True).stdout  # fmt: skip
        self.assertEqual(status, '')
        self.assertEqual(os.listdir(folder), ['probe'])


if __name__ == '__main__':
    unittest.main()

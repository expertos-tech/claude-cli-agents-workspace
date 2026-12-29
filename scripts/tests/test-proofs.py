"""Scenarios of scripts/proofs.py, in-process, on throwaway trees (a map and a git repository of their own); one case on
the real map of this repository. Also the judge of scripts/tests/proof-lab/defects.py run --expect-caught, with made-up
results. Run: python3 -I -B scripts/tests/test-proofs.py
"""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
# The scripts folder (proofs.py) and the repository root, one and two levels above this suite.
SCRIPTS = os.path.dirname(HERE)
ROOT = os.path.dirname(SCRIPTS)
SPEC = importlib.util.spec_from_file_location('proofs_under_test', os.path.join(SCRIPTS, 'proofs.py'))
proofs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(proofs)

MAP = {
    'areas': [
        {
            'name': 'flow',
            'about': 'The flow.',
            'paths': ['scripts/lib/sample.sh', 'workspace/scripts/flow-*.py', 'scripts/facade/'],
            'proofs': [
                {
                    'name': 'replay',
                    'command': ['bash', 'tests/lab.sh', 'replay'],
                    'accepts': 'prefix',
                    'refuses': ['--from', '--allow-suites'],
                    'about': 'The chain once.',
                },
                {'name': 'guard', 'command': ['bash', 'scripts/tests/test-caw-guard.sh'], 'about': 'The guard.'},
            ],
        },
        {
            'name': 'guard',
            'about': 'The root guard.',
            'paths': ['scripts/facade/', 'scripts/caw-guard.sh'],
            'proofs': [
                {'name': 'guard', 'command': ['bash', 'scripts/tests/test-caw-guard.sh'], 'about': 'The guard.'}
            ],
        },
    ],
    'no_proof': {'about': 'Documents.', 'paths': ['docs/', '.claude/*.md', 'README.md']},
}


def run(root, *argv):
    """Runs proofs.main on root with argv; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = proofs.main(['--root', root, *argv])
    return code, out.getvalue(), err.getvalue()


def make_tree(folder, files, data=MAP):
    """Writes the map and the files (empty) under folder, then commits them in a git repository of its own."""
    os.makedirs(os.path.join(folder, 'scripts'), exist_ok=True)
    with open(os.path.join(folder, 'scripts', 'proofs.json'), 'w', encoding='utf-8') as handle:
        json.dump(data, handle)
    for name in files:
        path = os.path.join(folder, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('x\n')
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    subprocess.run(['git', 'init', '-q', folder], check=True, env=env)
    subprocess.run(['git', '-C', folder, 'add', '-A'], check=True, env=env)


class Match(unittest.TestCase):
    """The patterns: a folder covers what is under it, fnmatch on the whole path, several areas, no-proof, unmapped."""

    def test_folder_pattern_covers_paths_under_it(self):
        """A pattern ending in / covers every path under it, never a sibling with the same prefix."""
        self.assertTrue(proofs.covers('scripts/facade/', 'scripts/facade/git'))
        self.assertFalse(proofs.covers('scripts/facade/', 'tests/facade-old/git'))

    def test_star_stays_in_one_folder(self):
        """* and ? never cross /; **/ is any number of folders, none included; ** elsewhere crosses /; [ is plain."""
        self.assertTrue(proofs.covers('.claude/*.md', '.claude/assisted.md'))
        self.assertFalse(proofs.covers('.claude/*.md', '.claude/skills/caw-merge/SKILL.md'))
        self.assertFalse(proofs.covers('.claude/*.md', '.claude/settings.json'))
        self.assertFalse(proofs.covers('workspace/scripts/flow-*.py', 'workspace/scripts/flow-x/a.py'))
        self.assertFalse(proofs.covers('a/?.md', 'a/b/c.md'))
        self.assertTrue(proofs.covers('a/?.md', 'a/b.md'))
        for path in ('.claude/a.md', '.claude/skills/caw-merge/SKILL.md'):
            self.assertTrue(proofs.covers('.claude/**/*.md', path), path)
        self.assertFalse(proofs.covers('.claude/**/*.md', '.claude/skills/x.json'))
        self.assertTrue(proofs.covers('docs/**', 'docs/a/b.txt'))
        self.assertFalse(proofs.covers('docs/[ab].md', 'docs/a.md'))
        self.assertTrue(proofs.covers('docs/[ab].md', 'docs/[ab].md'))

    def test_path_in_several_areas(self):
        """A path of two areas names both, in the order of the map."""
        self.assertEqual(proofs.classify(MAP, 'scripts/facade/git'), ['flow', 'guard'])

    def test_area_wins_over_no_proof(self):
        """A path in an area and in no_proof is in the area only."""
        data = json.loads(json.dumps(MAP))
        data['no_proof']['paths'].append('tests/')
        self.assertEqual(proofs.classify(data, 'scripts/caw-guard.sh'), ['guard'])

    def test_no_proof_and_unmapped(self):
        """A document is no-proof; a path of nothing is unmapped; ./ is ignored."""
        self.assertEqual(proofs.classify(MAP, './docs/a.md'), ['no-proof'])
        self.assertEqual(proofs.classify(MAP, 'tests/other.sh'), ['unmapped'])


class Accepts(unittest.TestCase):
    """A recorded command counts as a run of a proof: exact, or with more words when it accepts a prefix."""

    def test_exact_only_without_prefix(self):
        """Without accepts, more words do not count."""
        proof = MAP['areas'][0]['proofs'][1]
        self.assertTrue(proofs.proof_matches(proof, ['bash', 'scripts/tests/test-caw-guard.sh']))
        self.assertFalse(proofs.proof_matches(proof, ['bash', 'scripts/tests/test-caw-guard.sh', '--only', 'x']))

    def test_prefix_accepts_more_words(self):
        """With accepts prefix, the command followed by more words counts; a shorter or other one does not."""
        proof = MAP['areas'][0]['proofs'][0]
        self.assertTrue(proofs.proof_matches(proof, ['bash', 'tests/lab.sh', 'replay']))
        self.assertTrue(proofs.proof_matches(proof, ['bash', 'tests/lab.sh', 'replay', 'w']))
        self.assertTrue(proofs.proof_matches(proof, ['bash', 'tests/lab.sh', 'replay', 'w', '--verbose']))
        self.assertFalse(proofs.proof_matches(proof, ['bash', 'tests/lab.sh']))
        self.assertFalse(proofs.proof_matches(proof, ['bash', 'tests/lab.sh', 'open', 'w']))

    def test_refused_words_are_no_run(self):
        """A word of refuses after the prefix, with =<value> or shortened, is no run of the proof; a longer option
        that only starts like it, or the refused word inside the prefix, is not refused."""
        proof = MAP['areas'][0]['proofs'][0]
        replay = ['bash', 'tests/lab.sh', 'replay', 'w']
        for more in (['--from', 'production'], ['--allow-suites'], ['--from=production'], ['--fro', 'x'], ['--al']):
            self.assertFalse(proofs.proof_matches(proof, replay + more), more)
        self.assertTrue(proofs.proof_matches(proof, [*replay, '--expect-no-suites']))
        self.assertTrue(proofs.proof_matches(proof, [*replay, '--fromage']))
        self.assertTrue(proofs.proof_matches(proof, [*replay, '-', '--']))
        only = {
            'name': 'u',
            'command': ['bash', 'u.sh', '--only'],
            'accepts': 'prefix',
            'refuses': ['--only'],
            'about': 'a',
        }
        self.assertTrue(proofs.proof_matches(only, ['bash', 'u.sh', '--only', 'x']))
        self.assertFalse(proofs.proof_matches(only, ['bash', 'u.sh', '--only', 'x', '--only']))


class Commands(unittest.TestCase):
    """list, areas and unmapped on a throwaway tree, and the refusals."""

    def setUp(self):
        """A throwaway folder for the tree."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        """Removes the throwaway folder."""
        self.tmp.cleanup()

    def test_unmapped_empty_on_a_mapped_tree(self):
        """Every tracked file mapped (the map itself in no_proof here): nothing printed, exit 0."""
        data = json.loads(json.dumps(MAP))
        data['no_proof']['paths'].append('scripts/proofs.json')
        make_tree(self.root, ['scripts/lib/sample.sh', 'docs/a.md', 'README.md'], data)
        self.assertEqual(run(self.root, 'unmapped'), (0, '', ''))

    def test_unmapped_names_each_file(self):
        """A tracked file of nothing is printed, exit 1; an untracked one is not."""
        make_tree(self.root, ['scripts/lib/sample.sh', 'tools/new.sh'])
        with open(os.path.join(self.root, 'loose.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        code, out, _ = run(self.root, 'unmapped')
        self.assertEqual(code, 1)
        self.assertEqual(out.split(), ['scripts/proofs.json', 'tools/new.sh'])

    def test_areas_lines_and_exit(self):
        """One line per path; exit 1 when one is unmapped, 0 otherwise."""
        make_tree(self.root, [])
        self.assertEqual(
            run(self.root, 'areas', 'docs/a.md', 'scripts/facade/git'),
            (0, 'docs/a.md: no-proof\nscripts/facade/git: flow, guard\n', ''),
        )
        code, out, _ = run(self.root, 'areas', 'x/y')
        self.assertEqual((code, out), (1, 'x/y: unmapped\n'))

    def test_list_human_and_json(self):
        """list names each area, its paths and its proofs, then the paths with no proof; --json is the map."""
        make_tree(self.root, [])
        code, out, _ = run(self.root, 'list')
        self.assertEqual(code, 0)
        for piece in (
            'flow\n',
            'paths: scripts/lib/sample.sh',
            'replay: bash tests/lab.sh replay ... (more words after it count), but not --from, --allow-suites',
            'guard: bash scripts/tests/test-caw-guard.sh\n',
            'no proof\n',
            'paths: docs/, .claude/*.md',
        ):
            self.assertIn(piece, out)
        code, out, _ = run(self.root, 'list', '--json')
        self.assertEqual((code, json.loads(out)), (0, MAP))

    def test_old_tree_reads_its_map(self):
        """A tree from before the move to scripts/ (a clone opened before it, a fix cut before a promotion): its map
        tests/proofs.json is read when scripts/proofs.json is not there; the new place wins when both are."""
        make_tree(self.root, [])
        os.makedirs(os.path.join(self.root, 'tests'))
        os.rename(os.path.join(self.root, 'scripts', 'proofs.json'), os.path.join(self.root, 'tests', 'proofs.json'))
        self.assertEqual(run(self.root, 'areas', 'docs/a.md'), (0, 'docs/a.md: no-proof\n', ''))
        data = json.loads(json.dumps(MAP))
        data['no_proof']['paths'] = ['README.md']
        with open(os.path.join(self.root, 'scripts', 'proofs.json'), 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
        self.assertEqual(run(self.root, 'areas', 'docs/a.md'), (1, 'docs/a.md: unmapped\n', ''))

    def test_bad_map_fails(self):
        """A map that is not JSON, or misses a field, or has a wrong accepts: exit 1 with the field named."""
        make_tree(self.root, [])
        path = os.path.join(self.root, 'scripts', 'proofs.json')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('{')
        self.assertEqual(run(self.root, 'list')[0], 1)
        for change, field in (
            (lambda d: d['areas'][0].pop('proofs'), 'areas[0].proofs'),
            (lambda d: d['areas'][1]['proofs'][0].update(accepts='any'), 'accepts'),
            (lambda d: d['areas'][1]['proofs'][0].update(refuses=['--only']), 'refuses needs'),
            (lambda d: d['areas'][0]['proofs'][0].update(refuses='--from'), 'refuses must'),
            (lambda d: d['areas'][0]['proofs'][0].update(refuses=[]), 'refuses must'),
            (lambda d: d['areas'][1].update(name='flow'), 'repeated'),
            (lambda d: d.pop('no_proof'), 'no_proof'),
        ):
            data = json.loads(json.dumps(MAP))
            change(data)
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(data, handle)
            code, _, err = run(self.root, 'list')
            self.assertEqual(code, 1)
            self.assertIn(field, err)

    def test_usage_errors(self):
        """No command, an unknown one, areas with no path, a --root that does not exist: exit 2; --help: exit 0."""
        self.assertEqual(run(self.root)[0], 2)
        self.assertEqual(run(self.root, 'nope')[0], 2)
        self.assertEqual(run(self.root, 'areas')[0], 2)
        self.assertEqual(proofs.main(['--root', os.path.join(self.root, 'missing'), 'list']), 2)
        code, out, _ = run(self.root, '--help')
        self.assertEqual(code, 0)
        self.assertIn('Exit codes', out)


CHECK_MAP = {
    'areas': [
        {
            'name': 'flow',
            'about': 'The flow.',
            'paths': ['scripts/lib/sample.sh', 'scripts/facade/'],
            'proofs': [
                {
                    'name': 'replay',
                    'command': ['python3', 'tests/ok.py', 'replay'],
                    'accepts': 'prefix',
                    'about': 'The chain once.',
                },
                {'name': 'unit', 'command': ['python3', 'tests/ok.py'], 'about': 'The units.'},
            ],
        },
        {
            'name': 'guard',
            'about': 'The guard.',
            'paths': ['scripts/facade/', 'tests/guard.sh'],
            'proofs': [{'name': 'unit', 'command': ['python3', 'tests/ok.py'], 'about': 'The units, shared.'}],
        },
        {
            'name': 'broken',
            'about': 'An area whose proof fails.',
            'paths': ['tests/broken.sh'],
            'proofs': [{'name': 'bad', 'command': ['python3', 'tests/bad.py'], 'about': 'Always fails.'}],
        },
    ],
    'no_proof': {
        'about': 'Documents and the scaffolding of the scenarios.',
        'paths': ['docs/', 'README.md', 'scripts/proofs.json', 'tests/ok.py', 'tests/bad.py', 'workspace/'],
    },
}
GIT_ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
IDENT = 'abcdef123456'


def git(folder, *args):
    """Runs git in folder with a throwaway identity; returns its output stripped."""
    command = ['git', '-C', folder, '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false']
    done = subprocess.run([*command, *args], capture_output=True, text=True, env=GIT_ENV, check=True)
    return done.stdout.strip()


class Check(unittest.TestCase):
    """check: the proofs of the difference read from a fabricated execution record of a work clone laid out as
    <main>/.work/clones/<work>/claude-cli-agents-workspace (the main root holding scripts/caw-work.sh, the shape
    scripts/lib/caw_common.py tells), on a git repository of its own whose branch base is the merge base."""

    def setUp(self):
        """A main root, a work clone in it with the map, two proof scripts, a first commit and the branch base."""
        self.tmp = tempfile.TemporaryDirectory()
        self.main = os.path.realpath(self.tmp.name)
        self.clone = os.path.join(self.main, '.work', 'clones', '2026-12-07-w', 'claude-cli-agents-workspace')
        os.makedirs(os.path.join(self.clone, 'tests'))
        os.makedirs(os.path.join(self.main, 'scripts'))
        with open(os.path.join(self.main, 'scripts', 'caw-work.sh'), 'w', encoding='utf-8') as handle:
            handle.write('# the marker of a main root\n')
        git(self.main, 'init', '-q', self.clone)
        self.write('scripts/proofs.json', json.dumps(CHECK_MAP))
        self.write('tests/ok.py', 'import sys\nsys.exit(0)\n')
        self.write('tests/bad.py', 'import sys\nsys.exit(1)\n')
        for name in ('scripts/lib/sample.sh', 'tests/guard.sh', 'tests/broken.sh', 'docs/a.md'):
            self.write(name, 'start\n')
        with open(os.path.join(self.clone, '.git', 'info', 'exclude'), 'a', encoding='utf-8') as handle:
            handle.write('/.work-branch-hash\n')
        self.commit('start')
        git(self.clone, 'branch', 'base')

    def tearDown(self):
        """Removes the throwaway folders."""
        self.tmp.cleanup()

    def write(self, name, body):
        """Writes a file of the clone."""
        path = os.path.join(self.clone, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(body)

    def commit(self, message, *names):
        """Changes each named file, commits everything and returns the new HEAD."""
        for name in names:
            self.write(name, message + '\n')
        git(self.clone, 'add', '-A')
        git(self.clone, 'commit', '-q', '-m', message)
        return git(self.clone, 'rev-parse', 'HEAD')

    def record(self, *steps):
        """Writes the identity of the clone and a record of steps: (command, commit, result, dirty) each, its end
        state the same as its start."""
        with open(os.path.join(self.clone, '.work-branch-hash'), 'w', encoding='utf-8') as handle:
            handle.write(IDENT + '\nbranch: w\n')
        folder = os.path.join(self.main, '.work', 'logs', IDENT)
        os.makedirs(folder, exist_ok=True)
        entries = [
            {
                'n': n,
                'command': command,
                'commit': sha,
                'result': result,
                'dirty': dirty,
                'end_commit': sha,
                'end_dirty': dirty,
                'end': f'2026-12-07 0{n}',
            }
            for n, (command, sha, result, dirty) in enumerate(steps, 1)
        ]
        with open(os.path.join(folder, 'request-steps.json'), 'w', encoding='utf-8') as handle:
            json.dump({'id': IDENT, 'steps': entries}, handle)

    def check(self, *more):
        """Runs check --base base on the clone; returns (exit code, stdout)."""
        code, out, _ = run(self.clone, 'check', '--base', 'base', *more)
        return code, out

    def test_the_main_root_and_the_identity_are_the_shared_ones(self):
        """T-7, T-10 of maintainer-layer-conflicts: the main root is the shape scripts/caw-work.sh open makes
        (scripts/lib/caw_common.py: the product's work-name pattern, the marker scripts/caw-work.sh); the identity is
        read by the product's run-record.py, whose id has its length (12), not a wider copy."""
        self.assertEqual(proofs.find_main_root(self.clone), self.main)
        odd = os.path.join(self.main, '.work', 'clones', 'w', 'claude-cli-agents-workspace')
        os.makedirs(odd)
        self.assertIsNone(proofs.find_main_root(odd))
        os.remove(os.path.join(self.main, 'scripts', 'caw-work.sh'))
        self.assertIsNone(proofs.find_main_root(self.clone))
        self.assertIsNone(proofs.read_identity(self.clone))
        self.record()
        self.assertEqual(proofs.read_identity(self.clone)['id'], IDENT)
        with open(os.path.join(self.clone, '.work-branch-hash'), 'w', encoding='utf-8') as handle:
            handle.write('abcdef\n')
        with self.assertRaises(proofs.Failed):
            proofs.read_identity(self.clone)

    def test_recorded_pass_on_the_area_last_commit_counts_and_a_later_document_asks_nothing(self):
        """AC-3: passes recorded on the commit that changed the area count; a later commit of a document only asks
        nothing new. The replay counts with more words after it (accepts prefix)."""
        area = self.commit('flow', 'scripts/lib/sample.sh')
        self.record(
            (['python3', 'tests/ok.py', 'replay', 'w'], area, 'pass', False),
            (['python3', 'tests/ok.py'], area, 'pass', False),
        )
        self.commit('a document', 'docs/a.md')
        code, out = self.check('--dry-run')
        self.assertEqual(code, 0, out)
        self.assertIn(f'proof flow/replay: recorded pass on {area[:12]} (2026-12-07 01)', out)
        self.assertIn(f'proof flow/unit: recorded pass on {area[:12]}', out)
        self.assertIn('area(s): flow\n', out)
        self.assertIn('proofs: passed', out)

    def test_a_later_commit_in_the_area_asks_again(self):
        """AC-3: a commit of the area after the recorded pass makes the proof missing, naming that commit."""
        first = self.commit('flow', 'scripts/lib/sample.sh')
        self.record(
            (['python3', 'tests/ok.py', 'replay'], first, 'pass', False),
            (['python3', 'tests/ok.py'], first, 'pass', False),
        )
        later = self.commit('flow again', 'scripts/lib/sample.sh')
        code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn(
            f'missing (the last pass, on {first[:12]}, comes before {later[:12]}, which changed the area)', out
        )
        self.assertIn('would run: python3 tests/ok.py replay\nwould run: python3 tests/ok.py\n', out)

    def test_a_difference_of_documents_runs_nothing(self):
        """AC-1: only paths with no proof changed: no area, nothing runs, exit 0."""
        self.commit('a document', 'docs/a.md', 'README.md')
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn('no area touched', out)
        self.assertNotIn('running:', out)

    def test_exact_command_without_prefix(self):
        """A proof with no accepts counts only its exact words: more words after it are no run of it."""
        area = self.commit('guard', 'tests/guard.sh')
        self.record((['python3', 'tests/ok.py', '--only', 'x'], area, 'pass', False))
        code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn('proof guard/unit: missing (no recorded pass): python3 tests/ok.py', out)

    def test_dirty_passes_and_uncommitted_changes_do_not_count(self):
        """A pass recorded on uncommitted changes never counts; an area with uncommitted changes has no pass."""
        area = self.commit('guard', 'tests/guard.sh')
        self.record((['python3', 'tests/ok.py'], area, 'pass', True))
        code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn('missing (its last pass was recorded on uncommitted changes)', out)
        self.record((['python3', 'tests/ok.py'], area, 'pass', False))
        self.assertEqual(self.check('--dry-run')[0], 0)
        self.write('tests/guard.sh', 'not committed\n')
        code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn('proof guard/unit: missing (uncommitted changes in the area)', out)

    def test_a_proof_whose_clone_changed_while_it_ran_says_so_and_does_not_count(self):
        """maintenance-speed-part-1-1 AC-5: a recorded proof during which a file of the clone is written, with a level
        or in the form this map's commands are recorded in (no level), ends with a line naming that file and saying
        the pass does not count, and check still reports the proof missing."""
        self.write('tests/ok.py', "open('docs/a.md', 'w').write('written while it ran\\n')\n")
        self.commit('guard', 'tests/guard.sh')
        recorder = os.path.join(ROOT, 'workspace', 'scripts', 'run-record.py')
        for level in (['--level', '1'], []):
            git(self.clone, 'checkout', '-q', '--', 'docs/a.md')
            done = subprocess.run(
                [sys.executable, '-I', '-B', recorder, 'run', '--root', self.main, '--clone', self.clone, *level,
                 '--', 'python3', 'tests/ok.py'],
                capture_output=True, text=True, env=GIT_ENV, check=False,
            )  # fmt: skip
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('the clone changed while this command ran, so its result is no proof: docs/a.md;',
                          done.stderr.splitlines()[-1])  # fmt: skip
            code, out = self.check('--dry-run')
            self.assertEqual(code, 1, out)
            self.assertIn('proof guard/unit: missing (its last pass was recorded on uncommitted changes)', out)

    def test_a_pass_on_a_commit_head_does_not_hold_does_not_count(self):
        """A pass on a commit of another history (an amended or rebased one) is no proof of HEAD."""
        self.commit('guard', 'tests/guard.sh')
        git(self.clone, 'checkout', '-q', '-b', 'other', 'base')
        elsewhere = self.commit('elsewhere', 'tests/guard.sh')
        git(self.clone, 'checkout', '-q', '-')
        self.record((['python3', 'tests/ok.py'], elsewhere, 'pass', False))
        code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn('recorded on commits HEAD does not hold', out)

    def test_an_unmapped_path_fails_named(self):
        """AC-4: a changed path in no area and not among the paths with no proof fails the check, named, and
        nothing runs; unmapped --base names it too."""
        self.commit('new tool', 'tools/new.sh', 'tests/guard.sh')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn('unmapped: tools/new.sh\n', out)
        self.assertNotIn('running:', out)
        self.assertEqual(run(self.clone, 'unmapped', '--base', 'base'), (1, 'tools/new.sh\n', ''))

    def test_missing_proofs_run_once_and_are_recorded(self):
        """A missing proof runs there, through the execution record; a command two areas call runs once; the next
        check reads the record and runs nothing."""
        recorder = os.path.join(ROOT, 'workspace', 'scripts', 'run-record.py')
        os.makedirs(os.path.join(self.clone, 'workspace', 'scripts'))
        with open(recorder, encoding='utf-8') as source:
            self.write('workspace/scripts/run-record.py', source.read())
        head = self.commit('facade', 'scripts/facade/git')
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count('running: python3 tests/ok.py\n'), 1, out)
        self.assertIn('proof guard/unit: ran: pass (above)', out)
        with open(os.path.join(self.clone, '.work-branch-hash'), encoding='utf-8') as handle:
            ident = handle.readline().strip()
        with open(os.path.join(self.main, '.work', 'logs', ident, 'request-steps.json'), encoding='utf-8') as handle:
            steps = json.load(handle)['steps']
        self.assertEqual(
            [(s['command'], s['commit'], s['result'], s['dirty'], s['end_commit'], s['end_dirty']) for s in steps],
            [
                (['python3', 'tests/ok.py', 'replay'], head, 'pass', False, head, False),
                (['python3', 'tests/ok.py'], head, 'pass', False, head, False),
            ],
        )
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertNotIn('running:', out)
        self.assertIn(f'proof guard/unit: recorded pass on {head[:12]}', out)

    def test_run_proof_init_takes_the_base_from_the_record(self):
        """aiwp-cmds-switch BR-6: a clone with no identity gets one whose base is its record's, read through the
        clone's own bash scripts/caw-work.sh --dry-run record <work> base (nothing written); a command that fails or a
        clone with none gives no base."""
        recorder = os.path.join(ROOT, 'workspace', 'scripts', 'run-record.py')
        os.makedirs(os.path.join(self.clone, 'workspace', 'scripts'))
        with open(recorder, encoding='utf-8') as source:
            self.write('workspace/scripts/run-record.py', source.read())
        said = os.path.join(self.main, 'record-args.txt')
        self.assertEqual(proofs.recorded_base(self.clone), '')
        self.write('scripts/caw-work.sh', f'printf "%s\\n" "$*" >>"{said}"\nprintf "base=base\\n"\n')
        self.assertEqual(proofs.run_proof(self.clone, self.main, ['python3', 'tests/ok.py'], 0), 0)
        with open(said, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '--dry-run record 2026-12-07-w base\n')
        self.assertEqual(proofs.read_identity(self.clone)['base'], 'base')
        self.write('scripts/caw-work.sh', 'echo "error: AIWP_COMPONENTS is not set" >&2\nexit 2\n')
        self.assertEqual(proofs.recorded_base(self.clone), '')

    def test_a_failing_proof_fails_the_check(self):
        """A missing proof that fails makes the check fail; outside a work clone it runs with no record."""
        self.commit('broken', 'tests/broken.sh')
        alone = os.path.join(self.main, 'alone')
        git(self.main, 'clone', '-q', self.clone, alone)
        git(alone, 'branch', 'base', 'origin/base')
        code, out, _ = run(alone, 'check', '--base', 'base')
        self.assertEqual(code, 1, out)
        self.assertIn('no record: not a work clone', out)
        self.assertIn('proof broken/bad: ran: fail', out)
        self.assertFalse(os.path.exists(os.path.join(alone, '.work-branch-hash')))

    def test_refusals(self):
        """A base with no merge base: exit 2; a check inside a proof inside a proof: exit 1; no --base: exit 2."""
        self.assertEqual(self.check()[0], 0)
        code, _, err = run(self.clone, 'check', '--base', 'nope')
        self.assertEqual(code, 2, err)
        self.assertEqual(run(self.clone, 'check')[0], 2)
        os.environ['CAW_PROOF_CHECK'] = '2'
        try:
            code, _, err = run(self.clone, 'check', '--base', 'base')
        finally:
            del os.environ['CAW_PROOF_CHECK']
        self.assertEqual(code, 1)
        self.assertIn('would call itself', err)

    def test_merge_commits(self):
        """A clean merge changed nothing: it asks no proof again. A merge whose tree differs from git's own merge (a
        resolved conflict, an edit in the merge) changed those paths: only their area asks again, naming the merge,
        and a pass on the merge counts."""
        area = self.commit('flow', 'scripts/lib/sample.sh')
        units = (['python3', 'tests/ok.py'], area, 'pass', False)
        self.record((['python3', 'tests/ok.py', 'replay'], area, 'pass', False), units)
        git(self.clone, 'checkout', '-q', '-b', 'side', 'base')
        self.commit('side guard', 'tests/guard.sh', 'docs/a.md')
        git(self.clone, 'checkout', '-q', '-')
        git(self.clone, 'merge', '-q', '--no-ff', '-m', 'clean merge', 'side')
        clean = git(self.clone, 'rev-parse', 'HEAD')
        self.assertEqual(proofs.branch_commits(self.clone, git(self.clone, 'rev-parse', 'base'))[0], (clean, []))
        self.record((['python3', 'tests/ok.py', 'replay'], area, 'pass', False), units[:1] + (clean, 'pass', False))
        code, out = self.check('--dry-run')
        self.assertEqual(code, 0, out)
        self.assertIn(f'proof flow/replay: recorded pass on {area[:12]}', out)
        git(self.clone, 'checkout', '-q', '-b', 'side2', 'side')
        self.commit('side flow', 'scripts/lib/sample.sh')
        git(self.clone, 'checkout', '-q', '-')
        done = subprocess.run(
            ['git', '-C', self.clone, '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'merge', '-q', 'side2'],
            capture_output=True,
            env=GIT_ENV,
            check=False,
        )
        self.assertEqual(done.returncode, 1, 'the merge of scripts/lib/sample.sh conflicts')
        merge = self.commit('resolved', 'scripts/lib/sample.sh')
        commits = proofs.branch_commits(self.clone, git(self.clone, 'rev-parse', 'base'))
        self.assertEqual(commits[0], (merge, ['scripts/lib/sample.sh']))
        # What git merge-tree cannot judge (here three parents) changed what differs from the first parent.
        side = git(self.clone, 'rev-parse', 'side')
        self.assertEqual(proofs.merge_changes(self.clone, clean, [area, side, side]), ['docs/a.md', 'tests/guard.sh'])
        code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn(f'proof flow/replay: missing (the last pass, on {area[:12]}, comes before {merge[:12]}', out)
        self.assertIn(f'proof flow/unit: missing (the last pass, on {clean[:12]}, comes before {merge[:12]}', out)
        self.assertIn(f'proof guard/unit: recorded pass on {clean[:12]}', out)
        self.record(
            (['python3', 'tests/ok.py', 'replay', 'w'], merge, 'pass', False),
            (['python3', 'tests/ok.py'], merge, 'pass', False),
        )
        self.assertEqual(self.check('--dry-run')[0], 0)

    def test_only_the_area_touched_again_asks(self):
        """Two areas proven on one commit, a later commit in one of them: that one asks again, the other's pass still
        counts. An area no commit changed needs a pass on HEAD."""
        first = self.commit('both', 'scripts/lib/sample.sh', 'tests/guard.sh')
        self.record(
            (['python3', 'tests/ok.py', 'replay'], first, 'pass', False),
            (['python3', 'tests/ok.py'], first, 'pass', False),
        )
        self.assertEqual(self.check('--dry-run')[0], 0)
        later = self.commit('guard again', 'tests/guard.sh')
        code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn(f'proof flow/replay: recorded pass on {first[:12]}', out)
        self.assertIn(f'proof flow/unit: recorded pass on {first[:12]}', out)
        self.assertIn(f'proof guard/unit: missing (the last pass, on {first[:12]}, comes before {later[:12]}', out)
        with mock.patch.object(proofs, 'branch_commits', return_value=[]):
            code, out = self.check('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn(f'proof flow/unit: missing (the last pass, on {first[:12]}, comes before {later[:12]}', out)


class Settled(unittest.TestCase):
    """A pass counts only when its tree was clean and did not move while it ran (run-record.py end_commit, end_dirty),
    with made-up steps and ancestry."""

    def step(self, **change):
        """A made-up pass on commit c1, clean at its start and its end, with the fields of change."""
        step = {'result': 'pass', 'commit': 'c1', 'dirty': False, 'end_commit': 'c1', 'end_dirty': False}
        step.update(change)
        return {k: v for k, v in step.items() if v is not ...}

    def test_counts_and_why(self):
        """Settled: counts. Dirty at its start or its end, moved while it ran, no end state (an older record, a step
        still running or killed), or a state git could not tell: no count, each said."""
        ancestor = lambda older, newer: True  # noqa: E731
        self.assertTrue(proofs.counts(self.step(), 'c1', ['c1'], ancestor))
        for change, why in (
            ({'dirty': True}, 'on uncommitted changes'),
            ({'end_dirty': True}, 'on uncommitted changes'),
            ({'end_commit': 'c2'}, 'on a commit that moved while it ran'),
            ({'end_commit': ..., 'end_dirty': ...}, 'with no end state'),
            ({'end_dirty': ...}, 'with no end state'),
            ({'end_commit': None, 'end_dirty': None}, 'on a tree whose state git could not tell'),
            ({'end_dirty': None}, 'on a tree whose state git could not tell'),
            ({'dirty': None}, 'on a tree whose state git could not tell'),
            ({'commit': None, 'end_commit': None}, 'on a tree whose state git could not tell'),
        ):
            step = self.step(**change)
            self.assertFalse(proofs.counts(step, 'c1', ['c1'], ancestor), change)
            self.assertIn(why, proofs.why_missing([step], 'c1', ['c1'], ancestor), change)
        running = self.step(result='running', end_commit=None, end_dirty=None)
        self.assertFalse(proofs.counts(running, 'c1', ['c1'], ancestor))
        self.assertEqual(proofs.why_missing([running], 'c1', ['c1'], ancestor), 'no recorded pass, only failures')


DEFECTS_SPEC = importlib.util.spec_from_file_location(
    'defects_under_test', os.path.join(HERE, 'proof-lab', 'defects.py')
)
defects = importlib.util.module_from_spec(DEFECTS_SPEC)
DEFECTS_SPEC.loader.exec_module(defects)


def defect(ident, control=False):
    """A made-up defect as read_defect returns it: only the fields the judge reads matter."""
    return {'id': ident, 'class': 'logic', 'file': 'x', 'control': control, 'edits': [], 'patch': None}


def records(**results):
    """Made-up records of a run's defects: each keyword an id (underscores for dashes), its value the result."""
    return [{'id': ident.replace('_', '-'), 'result': result} for ident, result in results.items()]


class ExpectCaught(unittest.TestCase):
    """The judge of defects.py run --expect-caught (not_caught), with made-up results, and the control field."""

    def test_every_defect_caught_and_the_control_missed_passes(self):
        """Every defect that is not a control caught, the control missed: nothing to name."""
        chosen = [defect('a-1'), defect('b-2'), defect('c-3', control=True)]
        self.assertEqual(defects.not_caught(chosen, records(a_1='caught', b_2='caught', c_3='missed')), [])

    def test_a_caught_control_is_no_failure(self):
        """A control the proof catches is no failure."""
        chosen = [defect('a-1'), defect('c-3', control=True)]
        self.assertEqual(defects.not_caught(chosen, records(a_1='caught', c_3='caught')), [])

    def test_missed_timeout_and_absent_are_named_in_order(self):
        """A defect that is not a control and was missed, timed out or did not run is named, in the order of the
        defects; the control is never named."""
        chosen = [defect('a-1'), defect('b-2'), defect('c-3', control=True), defect('d-4'), defect('e-5')]
        found = defects.not_caught(chosen, records(e_5='missed', a_1='timeout', b_2='caught', c_3='missed'))
        self.assertEqual(found, ['a-1', 'd-4', 'e-5'])

    def test_option_and_control_field(self):
        """run takes --expect-caught (off by default); control must be true or false, false when left out."""
        argv = ['run', '--proof', 'true']
        self.assertFalse(defects.parse(argv).expect_caught)
        self.assertTrue(defects.parse([*argv, '--expect-caught']).expect_caught)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, '01-x.json')
            raw = {
                'id': '01-x',
                'class': 'logic',
                'file': 'a.sh',
                'description': 'd',
                'expect': 'e',
                'edits': [{'find': 'a', 'replace': 'b'}],
            }
            for value, wanted in ((None, False), (True, True), (False, False)):
                data = dict(raw) if value is None else dict(raw, control=value)
                with open(path, 'w', encoding='utf-8') as handle:
                    json.dump(data, handle)
                self.assertIs(defects.read_defect(path)['control'], wanted)
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(dict(raw, control='yes'), handle)
            with self.assertRaisesRegex(defects.Refused, 'control must be true or false'):
                defects.read_defect(path)

    def test_run_exit_code(self):
        """cmd_run with the copies and the proofs stubbed: --expect-caught exits 1 when a defect that is not a control
        is missed, 0 when only the control is; without it, a miss is no failure."""
        chosen = defects.load_defects()
        jobs = [(None, 'clean')] + [(d, d['id']) for d in chosen]

        def results(missed):
            """The records of a run whose clean copy passed and where the defect missed is the one not caught."""
            records = [{'id': 'clean', 'class': '-', 'file': '-', 'result': 'pass'}]
            for d in chosen:
                result = 'missed' if d['id'] == missed else 'caught'
                records.append({'id': d['id'], 'class': d['class'], 'file': d['file'], 'result': result})
                records[-1]['caught'] = result == 'caught'
            for record in records:
                record.update(exit=0, seconds=0.0, tail='')
            return records

        control = next(d['id'] for d in chosen if d['control'])
        other = next(d['id'] for d in chosen if not d['control'])
        with tempfile.TemporaryDirectory() as folder:
            out = os.path.join(folder, 'results.json')
            for flags, missed, wanted in (
                (['--expect-caught'], other, 1),
                (['--expect-caught'], control, 0),
                ([], other, 0),
            ):
                args = defects.parse(['run', '--proof', 'true', '--out', out, *flags])
                with (
                    mock.patch.object(defects, 'LAB', folder),
                    mock.patch.object(defects, 'base_commits', return_value={'developer': 'x'}),
                    mock.patch.object(defects, 'prepare', return_value=jobs),
                    mock.patch.object(defects, 'run_jobs', return_value=results(missed)),
                    contextlib.redirect_stdout(io.StringIO()) as printed,
                ):
                    self.assertEqual(defects.cmd_run(args), wanted, (flags, missed, printed.getvalue()))
                if flags and wanted:
                    self.assertIn(f'NOT CAUGHT, expected caught: {other}', printed.getvalue())

    def test_real_set_has_the_rule_defect_as_its_one_control(self):
        """The defects of scripts/tests/proof-lab/defects/: the rule defect is the one control."""
        controls = [d['id'] for d in defects.load_defects() if d['control']]
        self.assertEqual(controls, ['08-rule-contradiction'])


class RealMap(unittest.TestCase):
    """The map of this repository loads, and every file git tracks here is mapped."""

    def test_real_map_maps_every_tracked_file(self):
        """unmapped on the repository prints nothing."""
        root = ROOT
        data = proofs.load(root)
        missing = [p for p in proofs.tracked(root) if proofs.classify(data, p) == ['unmapped']]
        self.assertEqual(missing, [])

    def test_real_map_rows(self):
        """The git-flow row (.claude/rules/git.md "Proofs"): the unit tests of the flow guard and the suite of the root
        guard; the maintenance's entry proven by its suite, the components by their runners, the flow lab with no
        proof; what the review and the session index read is in their areas; the other rules, skills and agents need
        no proof."""
        data = proofs.load(ROOT)
        flow = next(a for a in data['areas'] if a['name'] == 'git-flow')
        self.assertEqual(
            [p['command'] for p in flow['proofs']],
            [
                ['python3', '-m', 'unittest', 'discover', '-s', 'workspace/scripts/tests', '-p', 'test_guard_flow.py'],
                ['bash', 'scripts/tests/test-caw-guard.sh'],
            ],
        )
        work = next(p for a in data['areas'] if a['name'] == 'work-clones' for p in a['proofs'])
        self.assertTrue(proofs.proof_matches(work, ['bash', 'scripts/tests/test-caw-entry.sh']))
        self.assertTrue(
            proofs.proof_matches(
                work, ['bash', 'scripts/tests/test-caw-entry.sh', '--only', 'test_help_names_the_variable']
            )
        )
        components = next(a for a in data['areas'] if a['name'] == 'components')
        flow_runner = next(p for p in components['proofs'] if p['name'] == 'flow')
        self.assertTrue(
            proofs.proof_matches(flow_runner, ['bash', 'components/scripts/flow/test-flow.sh', '--tmp', 'x'])
        )
        gate = next(a for a in data['areas'] if a['name'] == 'gate')
        defect_run = next(p for p in gate['proofs'] if p['name'] == 'planted-defects')
        self.assertIn('--jobs', defect_run['command'])
        self.assertTrue(proofs.proof_matches(defect_run, [*defect_run['command'], '--tail', '5']))
        self.assertFalse(proofs.proof_matches(defect_run, [*defect_run['command'], '--jobs', '1']))
        self.assertTrue(proofs.proof_matches(defect_run, [*defect_run['command'], '--only', '01']))
        self.assertFalse(proofs.proof_matches(defect_run, [*defect_run['command'], '--proof', 'true']))
        for path, areas in (
            ('workspace/scripts/lib/flow-merge.sh', ['git-flow', 'product-scripts']),
            ('workspace/scripts/check-ledger.sh', ['git-flow', 'product-scripts']),
            ('workspace/scripts/lib/aiwp-entry.sh', ['work-clones', 'product-scripts']),
            ('scripts/caw-work.sh', ['work-clones']),
            ('tests/caw-work.sh', ['work-clones']),
            ('tests/caw-guard.sh', ['root-guard']),
            ('tests/facade/git', ['root-guard']),
            ('tests/caw-guard.py', ['root-guard']),
            ('tests/caw-language.py', ['hook-language']),
            ('tests/caw-session-index.py', ['hook-session-index']),
            ('tests/caw-order.py', ['root-guard']),
            ('tests/caw-session-name.py', ['hook-session-name']),
            ('tests/caw-ask-question-format.py', ['hook-ask-question-format']),
            ('scripts/flow-lab.sh', ['no-proof']),
            ('components/scripts/aiwp-cmds/profiles/maintenance.json', ['components']),
            ('.gitattributes', ['components']),
            ('workspace/scripts/run-cached.py', ['root-guard', 'installer', 'product-scripts']),
            ('workspace/rules/security.md', ['review-fixtures']),
            ('workspace/rules/review.md', ['review-fixtures']),
            ('workspace/rules/agents/reviewer.md', ['review-fixtures']),
            ('.claude/agents/reviewer.md', ['review-fixtures']),
            ('workspace/AGENTS.md', ['hook-session-index']),
            ('.claude/session-index.md', ['hook-session-index']),
            ('.claude/rules/git.md', ['hook-session-index']),
            ('workspace/rules/git.md', ['no-proof']),
            ('workspace/rules/skills/merge/SKILL.md', ['no-proof']),
            ('.claude/skills/caw-merge/SKILL.md', ['no-proof']),
            ('.claude/agents/developer.md', ['no-proof']),
        ):
            self.assertEqual(proofs.classify(data, path), areas, path)


if __name__ == '__main__':
    unittest.main()

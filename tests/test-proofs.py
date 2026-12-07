"""Scenarios of tests/proofs.py, in-process, on throwaway trees (a map and a git repository of their own); one case on
the real map of this repository. Run: python3 -I -B tests/test-proofs.py
"""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location('proofs_under_test', os.path.join(HERE, 'proofs.py'))
proofs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(proofs)

MAP = {
    'areas': [
        {
            'name': 'flow',
            'about': 'The flow.',
            'paths': ['tests/lib/flow.sh', 'workspace/scripts/flow-*.py', 'tests/facade/'],
            'proofs': [
                {
                    'name': 'rehearsal',
                    'command': ['bash', 'tests/flow-lab.sh', 'rehearse'],
                    'accepts': 'prefix',
                    'about': 'The chain once.',
                },
                {'name': 'guard', 'command': ['bash', 'tests/test-caw-guard.sh'], 'about': 'The guard.'},
            ],
        },
        {
            'name': 'guard',
            'about': 'The root guard.',
            'paths': ['tests/facade/', 'tests/caw-guard.sh'],
            'proofs': [{'name': 'guard', 'command': ['bash', 'tests/test-caw-guard.sh'], 'about': 'The guard.'}],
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
    os.makedirs(os.path.join(folder, 'tests'), exist_ok=True)
    with open(os.path.join(folder, 'tests', 'proofs.json'), 'w', encoding='utf-8') as handle:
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
        self.assertTrue(proofs.covers('tests/facade/', 'tests/facade/git'))
        self.assertFalse(proofs.covers('tests/facade/', 'tests/facade-old/git'))

    def test_star_crosses_slash(self):
        """fnmatch on the whole path: a * may cross /."""
        self.assertTrue(proofs.covers('.claude/*.md', '.claude/skills/caw-merge/SKILL.md'))
        self.assertFalse(proofs.covers('.claude/*.md', '.claude/settings.json'))

    def test_path_in_several_areas(self):
        """A path of two areas names both, in the order of the map."""
        self.assertEqual(proofs.classify(MAP, 'tests/facade/git'), ['flow', 'guard'])

    def test_area_wins_over_no_proof(self):
        """A path in an area and in no_proof is in the area only."""
        data = json.loads(json.dumps(MAP))
        data['no_proof']['paths'].append('tests/')
        self.assertEqual(proofs.classify(data, 'tests/caw-guard.sh'), ['guard'])

    def test_no_proof_and_unmapped(self):
        """A document is no-proof; a path of nothing is unmapped; ./ is ignored."""
        self.assertEqual(proofs.classify(MAP, './docs/a.md'), ['no-proof'])
        self.assertEqual(proofs.classify(MAP, 'tests/other.sh'), ['unmapped'])


class Accepts(unittest.TestCase):
    """A recorded command counts as a run of a proof: exact, or with more words when it accepts a prefix."""

    def test_exact_only_without_prefix(self):
        """Without accepts, more words do not count."""
        proof = MAP['areas'][0]['proofs'][1]
        self.assertTrue(proofs.proof_matches(proof, ['bash', 'tests/test-caw-guard.sh']))
        self.assertFalse(proofs.proof_matches(proof, ['bash', 'tests/test-caw-guard.sh', '--only', 'x']))

    def test_prefix_accepts_more_words(self):
        """With accepts prefix, the command followed by more words counts; a shorter or other one does not."""
        proof = MAP['areas'][0]['proofs'][0]
        self.assertTrue(proofs.proof_matches(proof, ['bash', 'tests/flow-lab.sh', 'rehearse', 'w']))
        self.assertFalse(proofs.proof_matches(proof, ['bash', 'tests/flow-lab.sh']))
        self.assertFalse(proofs.proof_matches(proof, ['bash', 'tests/flow-lab.sh', 'open', 'w']))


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
        data['no_proof']['paths'].append('tests/proofs.json')
        make_tree(self.root, ['tests/lib/flow.sh', 'docs/a.md', 'README.md'], data)
        self.assertEqual(run(self.root, 'unmapped'), (0, '', ''))

    def test_unmapped_names_each_file(self):
        """A tracked file of nothing is printed, exit 1; an untracked one is not."""
        make_tree(self.root, ['tests/lib/flow.sh', 'tools/new.sh'])
        with open(os.path.join(self.root, 'loose.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        code, out, _ = run(self.root, 'unmapped')
        self.assertEqual(code, 1)
        self.assertEqual(out.split(), ['tests/proofs.json', 'tools/new.sh'])

    def test_areas_lines_and_exit(self):
        """One line per path; exit 1 when one is unmapped, 0 otherwise."""
        make_tree(self.root, [])
        self.assertEqual(
            run(self.root, 'areas', 'docs/a.md', 'tests/facade/git'),
            (0, 'docs/a.md: no-proof\ntests/facade/git: flow, guard\n', ''),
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
            'paths: tests/lib/flow.sh',
            'rehearsal: bash tests/flow-lab.sh rehearse ...',
            'guard: bash tests/test-caw-guard.sh\n',
            'no proof\n',
            'paths: docs/, .claude/*.md',
        ):
            self.assertIn(piece, out)
        code, out, _ = run(self.root, 'list', '--json')
        self.assertEqual((code, json.loads(out)), (0, MAP))

    def test_bad_map_fails(self):
        """A map that is not JSON, or misses a field, or has a wrong accepts: exit 1 with the field named."""
        make_tree(self.root, [])
        path = os.path.join(self.root, 'tests', 'proofs.json')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('{')
        self.assertEqual(run(self.root, 'list')[0], 1)
        for change, field in (
            (lambda d: d['areas'][0].pop('proofs'), 'areas[0].proofs'),
            (lambda d: d['areas'][1]['proofs'][0].update(accepts='any'), 'accepts'),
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


class RealMap(unittest.TestCase):
    """The map of this repository loads, and every file git tracks here is mapped."""

    def test_real_map_maps_every_tracked_file(self):
        """unmapped on the repository prints nothing."""
        root = os.path.dirname(HERE)
        data = proofs.load(root)
        missing = [p for p in proofs.tracked(root) if proofs.classify(data, p) == ['unmapped']]
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()

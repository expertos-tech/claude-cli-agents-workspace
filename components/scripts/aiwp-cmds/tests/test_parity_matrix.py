"""Tests of parity/matrix.py that need no repository with commits: the matrix that is delivered, checked against the
plan, and the suites of a run taken from the base commit (parity_support.py).

Run: python3 -I components/scripts/aiwp-cmds/tests/test_parity_matrix.py [--plan <file>] [<TestCase>[.<test>]...]
--plan: the plan the matrix is checked against (default: PLAN of parity_support.py, from the root of the
repository; not there: that test is skipped).
"""

import itertools
import os
import re
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parity import matrix, trees  # noqa: E402
from parity_support import GUIDE, HERE, PLAN, REPOSITORY, Temporary, write  # noqa: E402


class MatrixTest(unittest.TestCase):
    """The matrix that is delivered."""

    plan = PLAN

    def setUp(self):
        """Reads it."""
        self.held = matrix.load(os.path.join(HERE, 'parity', 'matrix.json'))

    def test_every_row_of_the_plan_has_its_proof(self):
        """The rows of every step and the scenarios, both ways: each row proven by a scenario of the run list or
        explained by what proves it (elsewhere)."""
        if not os.path.isfile(self.plan):
            self.skipTest(f'no plan at {self.plan}')
        with open(self.plan, encoding='utf-8') as handle:
            rows = matrix.plan_rows(handle.read())
        self.assertEqual(matrix.coverage(self.held, rows), [])

    def test_the_worlds_of_a_side(self):
        """An object of the side's suites, each a list of function names; anything else is refused."""
        self.assertEqual([said for letter, facts in self.held.sides.items()
                          for said in matrix.worlds_wrong(letter, facts)], [])  # fmt: skip
        facts = {'suites': ['tests/test-caw-work.sh', 'workspace/scripts/tests']}
        for worlds, said in (([], 'is not an object'), ({'other.sh': ['fixture']}, 'not one of its suites'),
                             ({'workspace/scripts/tests/a/t.sh': 'fixture'}, 'not a list of function names'),
                             ({'tests/test-caw-work.sh': ['Fixture']}, 'not a list of function names')):  # fmt: skip
            self.assertIn(said, ' '.join(matrix.worlds_wrong('M', {**facts, 'worlds': worlds})))

    def test_every_scenario_is_held_or_left_out(self):
        """No scenario is in both, each one left out says a step or that it calls no command, and the guide gives the
        count of each group."""
        self.assertEqual({*self.held.entries} & {*self.held.left_out}, set())
        groups = self.held.left_groups()
        self.assertEqual(sum(groups.values()), len(self.held.left_out))
        self.assertEqual([group for group in groups if not re.fullmatch(r'step[5-7]|calls no command', group)], [])
        self.assertEqual([name for name, left in self.held.left_out.items() if not left['why'].partition(': ')[2]], [])
        guide = ' '.join(trees.read_text(GUIDE).split())
        held = f'{len(self.held.entries)} are in it, {len(self.held.left_out)} are left out'
        self.assertIn(held, guide)
        for group, many in groups.items():
            self.assertIn(f'{group} ({many})', guide)

    def test_a_row_with_no_proof_fails(self):
        """A scenario of any step the matrix does not know, a row of any step only a left out scenario proves, one it
        claims wrongly, and an explanation of a row the plan lacks."""
        name = next(iter(self.held.left_out))
        rows = {'I-9001': ('step4', ['S-999']), 'I-9002': ('step4', [name]), 'I-9003': ('step6', ['S-998']),
                'I-9004': ('step3', [name]), 'I-9005': ('step7', [name])}  # fmt: skip
        problems = matrix.coverage(self.held, rows)
        self.assertIn('I-9001: the matrix does not know S-999', problems)
        self.assertIn('I-9003: the matrix does not know S-998', problems)
        for row in ('I-9002', 'I-9003', 'I-9004', 'I-9005'):
            self.assertIn(f'{row}: no scenario proves it and nothing says what does', problems)
        self.assertTrue(any('the plan does not give it' in one for one in problems))
        held = matrix.Matrix({**self.held.data, 'elsewhere': {**self.held.elsewhere, 'I-9004': 'its own suite'}})
        problems = matrix.coverage(held, rows)
        self.assertNotIn('I-9004: no scenario proves it and nothing says what does', problems)
        self.assertIn('I-9005: no scenario proves it and nothing says what does', problems)
        self.assertIn('I-9006: elsewhere explains a row the plan does not have',
                      matrix.coverage(matrix.Matrix({**self.held.data, 'elsewhere': {'I-9006': 'its own suite'}}),
                                      rows))  # fmt: skip
        self.assertIn('the plan has no row', matrix.coverage(self.held, {}))

    def test_a_refusal_no_longer_made_names_what_the_old_command_said(self):
        """An admission of an exit 1 that became 0 says which refusal it is about."""
        every = [('the bank', one) for one in self.held.data['admissions'].values()]
        every += [(name, one) for name, entry in self.held.entries.items() for one in entry.get('admits', ())
                  if isinstance(one, dict)]  # fmt: skip
        gone = [(name, one) for name, one in every if 'exit' in one['what'] and re.search(one.get('old', '.'), '1')
                and re.search(one.get('new', '.'), '0') and '--help|-h' not in one.get('call', '')]  # fmt: skip
        self.assertTrue(gone)
        self.assertEqual([(name, one['why']) for name, one in gone if not {'said', 'no_longer_refused'} & {*one}], [])

    def test_the_way_down_of_a_fix_never_admits_a_missing_tag(self):
        """O-6 puts the way down in the fix's one push: a tag the new run makes there that the old one has not made
        yet is admitted, and so is one both hold on other content; a tag the old run holds that the new one lacks (a
        fix's own tag left off the remote) is no way down, and no O-6 admission takes it, on the remote or in the
        repository of the work, at the fix's publication or at a down."""
        keys = ('tmp.<x>/remotes.t/billing-sdk.git:refs/tags/v1.0.1',
                'tmp.<x>/ws.t/projects/billing-sdk:refs/tags/v1.0.1', 'tmp.<x>/remote.t.git:refs/tags/v0.2.1-rc.1',
                'tmp.<x>/root.t/claude-cli-agents-workspace:refs/tags/down/vm0.2.1-rc.1')  # fmt: skip
        calls = ('command bugfix publish 2026-12-05-total-cents --untested billing-sdk',
                 'command bugfix 2026-12-05-login v0.2.1-rc.1 vm0.2.1-rc.1',
                 'command down 2026-12-05-login')  # fmt: skip
        o6 = [one for one in self.held.bank.values() if one.decision == 'O-6']
        self.assertTrue(o6)
        made = 0
        for key, argv in itertools.product(keys, calls):
            missing = {'what': 'ref', 'key': key, 'old': 'chore(release): v1.0.1\nfix: cents.txt',
                       'new': '(not there)', 'argv': argv, 'many': [2, 0]}  # fmt: skip
            self.assertEqual([one.name for one in o6 if one.admits(missing)], [], (key, argv))
            new = {**missing, 'old': '(not there)', 'new': 'chore(release): v1.1.0-rc.2', 'many': [0, 1]}
            made += any(one.admits(new) for one in o6)
        self.assertTrue(made)

    def test_a_decision_of_the_owner_is_of_its_scenarios(self):
        """What the owner decided on 2026-12-22: a transition of custom/ whose push fails stays local, and a close that
        cannot read the remote is refused. An admission names that day only in a scenario of one of the two."""
        used = {name for name, entry in self.held.entries.items() for one in self.held.admissions_of(entry, None)
                if one.decision == 'owner 2026-12-22'}  # fmt: skip
        self.assertEqual(used, {'S-308'})

    def test_the_functions_of_the_existing_suites(self):
        """Every existing scenario is a function of its suite as the matrix's base holds it."""
        scenarios, base = os.path.join(HERE, 'scenarios'), self.held.data['base']
        found = matrix.missing_functions(self.held, REPOSITORY, scenarios, base)
        self.assertEqual([one for one in found.items() if 'the files of the new scenarios' not in one[1]], [])

    def test_the_files_of_the_new_scenarios(self):
        """The side's file first, then its parts, whatever they are named."""
        with tempfile.TemporaryDirectory() as folder:
            for name in ('product-b.sh', 'product.sh', 'product-a.sh', 'maintenance.sh', 'product-c.txt'):
                write(os.path.join(folder, name), name)
            self.assertEqual(matrix.scenario_text(folder, 'product').split(),
                             ['product.sh', 'product-a.sh', 'product-b.sh'])  # fmt: skip


class SuitesAtTheBaseTest(Temporary):
    """The suites of a run are those of the base commit, the one of the old command, never the work tree's."""

    def test_the_suites_of_the_base(self):
        """A suite and its groups/ changed after the base: the matrix reads the base's, and the trees of a run hold
        it in place of what they had at its path."""
        repo = os.path.join(self.top, 'repo')

        def git(*words):
            """The output of a git command in the repository."""
            done = subprocess.run(['git', '-C', repo, *words], capture_output=True, text=True, check=True)
            return done.stdout.strip()

        os.makedirs(repo)
        git('init', '-q', '-b', 'work')
        git('config', 'user.name', 'acme')
        git('config', 'user.email', 'acme@example.com')
        write(os.path.join(repo, 'tests', 'suite.sh'), 'test_kept() {\n  :\n}\n')
        write(os.path.join(repo, 'tests', 'groups', 'a.sh'), 'helper_kept() { :; }\n')
        git('add', '-A')
        git('commit', '-qm', 'base')
        base = git('rev-parse', 'HEAD')
        write(os.path.join(repo, 'tests', 'suite.sh'), 'test_later() {\n  :\n}\n')
        write(os.path.join(repo, 'tests', 'groups', 'a.sh'), 'helper_later() { :; }\n')
        git('commit', '-qam', 'later')
        text, groups = matrix.suite_files(repo, base, 'tests/suite.sh')
        self.assertEqual((text, groups), ('test_kept() {\n  :\n}\n', 'helper_kept() { :; }\n'))
        self.assertIsNone(matrix.suite_files(repo, base, 'tests/none.sh')[0])
        source = {'suite': 'tests/suite.sh', 'function': 'test_later'}
        held = SimpleNamespace(entries={'S-001': {'sources': {'M': source}}}, sides={'M': {'profile': 'maintenance'}})
        self.assertEqual(matrix.missing_functions(held, repo, self.top, base),
                         {('S-001', 'M'): f'test_later is not in tests/suite.sh at {base[:12]}'})  # fmt: skip
        self.assertEqual(matrix.missing_functions(held, repo, self.top, git('rev-parse', 'HEAD')), {})
        lab_folder = os.path.join(self.top, 'lab')
        for variant in ('old', 'new'):
            write(os.path.join(lab_folder, variant, 'tests', 'suite.sh'), 'stale\n')
        trees.refresh(lab_folder, repo, base, {'M': {'suites': ['tests/suite.sh', 'tests/groups']}})
        for variant in ('old', 'new'):
            self.assertEqual(trees.read_text(os.path.join(lab_folder, variant, 'tests', 'suite.sh')),
                             'test_kept() {\n  :\n}\n')  # fmt: skip
            self.assertEqual(trees.read_text(os.path.join(lab_folder, variant, 'tests', 'groups', 'a.sh')),
                             'helper_kept() { :; }\n')  # fmt: skip
        self.assertEqual(sorted(os.listdir(lab_folder)), ['new', 'old'])


if __name__ == '__main__':
    if '--plan' in sys.argv:
        at = sys.argv.index('--plan')
        MatrixTest.plan = os.path.abspath(sys.argv[at + 1])
        del sys.argv[at : at + 2]
    unittest.main()

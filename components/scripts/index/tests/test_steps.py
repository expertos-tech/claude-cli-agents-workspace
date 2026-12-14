"""Tests of index/steps.py through the entry: set --step, steps-left, steps-reset and move --repair, their output and
exit codes."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

STEPS = ('[{"id": "s1", "status": "done", "base": [{"name": "billing-api", "sha": "a1"}], '
         '"sha": [{"name": "billing-api", "sha": "b1"}]}, {"id": "s2", "status": "doing"}, '
         '{"id": "s3", "status": "to-do"}]')  # fmt: skip


class StepsTest(support.Case):
    """The steps of a request, set, listed, reset and repaired."""

    def test_set_step(self):
        """set --step sets the fields of that step only; show --json keeps printing the steps."""
        self.place('request:a', steps=STEPS)
        sha = 'sha=[{"name": "billing-api", "sha": "c2"}]'
        out = self.ok_more('set', 'request:a', '--step', 's2', 'status=done', sha)
        self.assertEqual(out, 'set: request:a step s2 sha, status\n')
        steps = self.item('request:a')['steps']
        self.assertEqual(steps[1], {'id': 's2', 'status': 'done', 'sha': [{'name': 'billing-api', 'sha': 'c2'}]})
        self.assertEqual(steps[2], {'id': 's3', 'status': 'to-do'})
        self.assertEqual(steps[0]['status'], 'done')

    def test_set_step_errors(self):
        """An unknown step, a status that is no step status, the id, no field, no configuration: exit 2."""
        self.place('request:a', steps=STEPS)
        self.fails(2, 'request:a has no step s9', 'set', 'request:a', '--step', 's9', 'status=done')
        self.fails(2, 'busy is not a step status', 'set', 'request:a', '--step', 's1', 'status=busy')
        self.fails(2, 'the id of a step is never set', 'set', 'request:a', '--step', 's1', 'id=x')
        self.fails(2, 'wrong arguments for set --step', 'set', 'request:a', '--step', 's1')
        self.fails(2, 'the configuration has no steps for plan', 'set', 'plan:p', '--step', 's1', 'status=done')
        done = self.run_index('set', 'request:a', '--step', 's1', 'status=done', config=None)
        self.assertEqual(done.returncode, 2)
        self.assertIn('set needs --config', done.stderr)

    def test_set_step_dry_run(self):
        """set --step --dry-run writes nothing."""
        self.place('request:a', steps=STEPS)
        before = self.read_index()
        self.assertEqual(self.ok_more('--dry-run', 'set', 'request:a', '--step', 's3', 'status=doing'),
                         'would be set: request:a step s3 status\n')  # fmt: skip
        self.assertEqual(self.read_index(), before)

    def test_steps_left(self):
        """steps-left: "<id> <status>" of each step not done, exit 1; none left or no steps: exit 0, nothing printed;
        the steps hint after the lines when given."""
        self.place('request:a', steps=STEPS)
        done = self.more('steps-left', 'request:a')
        self.assertEqual((done.returncode, done.stdout), (1, 's2 doing\ns3 to-do\n'))
        done = self.more('--hint', 'steps=/request {name}', 'steps-left', 'request:a')
        self.assertEqual(done.stdout, 's2 doing\ns3 to-do\nhint: /request a\n')
        self.place('request:b', steps='[{"id": "s1", "status": "done"}]')
        self.assertEqual(self.ok_more('--hint', 'steps=/request {name}', 'steps-left', 'request:b'), '')
        self.place('request:c')
        self.assertEqual(self.ok_more('steps-left', 'request:c'), '')
        self.fails(2, 'no request:none in the index', 'steps-left', 'request:none')
        self.fails(2, '--hint: <key>=<command>', '--hint', 'bogus=x', 'steps-left', 'request:a')

    def test_steps_reset(self):
        """steps-reset puts back every done step not kept, base and sha removed; nothing to reset; an unknown kept id:
        exit 2."""
        steps = STEPS.replace('"id": "s2", "status": "doing"', '"id": "s2", "status": "done", "sha": []')
        self.place('request:a', steps=steps)
        self.assertEqual(self.ok_more('steps-reset', 'request:a', '--keep', 's1'),
                         'reset: request:a s2 done -> to-do\n')  # fmt: skip
        got = self.item('request:a')['steps']
        self.assertEqual(got[1], {'id': 's2', 'status': 'to-do'})
        self.assertEqual(got[0]['status'], 'done')
        self.assertEqual(self.ok_more('steps-reset', 'request:a', '--keep', 's1'), 'reset: request:a nothing\n')
        before = self.read_index()
        self.assertEqual(self.ok_more('steps-reset', 'request:a', '--dry-run'),
                         'would be reset: request:a s1 done -> to-do\n')  # fmt: skip
        self.assertEqual(self.read_index(), before)
        self.assertEqual(self.ok_more('steps-reset', 'request:a'), 'reset: request:a s1 done -> to-do\n')
        self.assertNotIn('base', self.item('request:a')['steps'][0])
        self.fails(2, 'request:a has no step s9', 'steps-reset', 'request:a', '--keep', 's9')

    def test_repair(self):
        """move --repair --reason: the repair move of an item with a step not done, its history entry and lines."""
        self.place('request:a', 'dev', steps=STEPS)
        out = self.ok_more('move', 'request:a', 'doing', '--repair', '--reason', 'step s2 not done')
        self.assertEqual(out, 'repair: step s2 not done\nmoved: request:a dev -> doing (data/requests/doing/a.md)\n')
        self.assertEqual(self.item('request:a')['history'][-1],
                         {'from': 'dev', 'to': 'doing', 'reason': 'step s2 not done', 'repair': True})  # fmt: skip
        self.assertTrue(os.path.isfile(os.path.join(self.data, 'requests/doing/a.md')))

    def test_repair_refusals(self):
        """A repair of an item with no step left, from or to another status: exit 1; no reason, with --start-anyway,
        --reason alone, a kind with no repair: exit 2."""
        self.place('request:a', 'dev', steps='[{"id": "s1", "status": "done"}]')
        self.fails(1, 'request:a has no step left', 'move', 'request:a', 'doing', '--repair', '--reason', 'r')
        self.place('request:b', 'qa', steps=STEPS)
        self.fails(1, 'a repair moves request from dev to doing, not qa to doing',
                   'move', 'request:b', 'doing', '--repair', '--reason', 'r')  # fmt: skip
        self.fails(2, 'move --repair needs --reason', 'move', 'request:b', 'doing', '--repair')
        self.fails(2, 'not both', 'move', 'request:b', 'doing', '--repair', '--reason', 'r', '--start-anyway')
        self.fails(2, 'move --reason goes with --repair', 'move', 'request:b', 'doing', '--reason', 'r')
        self.place('plan:p')
        self.fails(2, 'the configuration has no repair for plan', 'move', 'plan:p', 'promoted', '--repair',
                   '--reason', 'r')  # fmt: skip


if __name__ == '__main__':
    unittest.main()

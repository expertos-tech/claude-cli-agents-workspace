"""Tests of the fixtures of the work branch tests, helpers.py: the programs given (the stand-ins, or the product's own
components with --real), the configuration of the index given to the index program, and the reading of the execution
records whatever their names. Invented data only (billing-api)."""

import json
import os

import helpers

STANDIN_NAMES = ('git_flow.py', 'bash_guard.py', 'run_record.py', 'index_store.py', 'index_driver.sh')
REAL_PATHS = (('shell-line', 'shell-line.py'), ('run-record', 'run-record.py'), ('index', 'index.py'),
              ('index', 'index-driver.sh'))  # fmt: skip


class ProgramsTest(helpers.RepoCase):
    """The programs and the index configuration helpers gives."""

    def test_the_programs_of_the_mode(self):
        """Every program is a file; the stand-ins by default, the product's components with --real, the flow then a
        launcher bound outside the product's folders."""
        programs = (helpers.GIT_FLOW, helpers.GUARD_BASH, helpers.RUN_RECORD, helpers.INDEX_PY, helpers.INDEX_DRIVER_LIB)
        for program in programs:
            self.assertTrue(os.path.isfile(program), program)
        if helpers.REAL:
            self.assertEqual(programs[1:], tuple(os.path.join(helpers.PRODUCT, *p) for p in REAL_PATHS))
            self.assertFalse(helpers.GIT_FLOW.startswith(helpers.STANDINS + os.sep))
        else:
            self.assertEqual(programs, tuple(os.path.join(helpers.STANDINS, n) for n in STANDIN_NAMES))

    def test_the_index_is_given_its_configuration(self):
        """index() passes the configuration: add and move work on a data root, the configuration's statuses."""
        data = os.path.join(self.base, 'data')
        path = os.path.join(data, 'requests', 'to-do', 'sample.md')
        os.makedirs(os.path.dirname(path))
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('# sample of billing-api\n')
        self.assertEqual(helpers.INDEX_ARGS, ('--config', helpers.INDEX_CONFIG))
        for args in (('add', 'request', 'sample', 'ready=true'), ('move', 'request:sample', 'doing')):
            done = helpers.index(data, *args)
            self.assertEqual(done.returncode, 0, done.stderr)
        item = json.loads(helpers.index(data, 'show', 'request:sample', '--json').stdout)['item']
        self.assertEqual((item['status'], item['path']), ('doing', 'data/requests/doing/sample.md'))


class StepsTest(helpers.RepoCase):
    """steps(): the steps of every record under a root."""

    def test_records_of_any_name(self):
        """No record: none; the steps of each record file, whatever its name, in the order of the names."""
        self.assertEqual(helpers.steps(self.base), [])
        folder = os.path.join(self.base, 'run-record')
        os.makedirs(folder)
        for name, step in (('billing-api-0a1b2c3d4e5f.json', {'exit_code': 0}), ('acme.json', {'exit_code': 3})):
            with open(os.path.join(folder, name), 'w', encoding='utf-8') as handle:
                json.dump({'steps': [step]}, handle)
        with open(os.path.join(folder, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('not a record\n')
        self.assertEqual(helpers.steps(self.base), [{'exit_code': 3}, {'exit_code': 0}])

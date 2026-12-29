"""Tests of scripts/aiwp-legacy.py, in-process, on a throwaway workspace: the old command's TSV logs and adoption
record written as the old command's adoption and direct promotion wrote them, and the components of this
repository (components/scripts, the folder an installation holds in scripts/components/), never copied. The names are
invented (billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
COMPONENTS = SCRIPTS.parent.parent / 'components' / 'scripts'
# A copy of workspace/ alone (the container of the product's checks) holds no components: those tests skip there.
NO_COMPONENTS = 'the components of this repository are not beside this copy of workspace/'
SPEC = importlib.util.spec_from_file_location('aiwp_legacy', SCRIPTS / 'aiwp-legacy.py')
al = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(al)

SHA = 'a' * 40
OTHER = 'b' * 40
WORK = '2026-11-02-adopt-billing-api'


class Base(unittest.TestCase):
    """A throwaway workspace with its .work/merges/."""

    def setUp(self):
        """Makes the workspace."""
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = os.path.join(os.path.realpath(self.tmp.name), 'ws')
        self.locks = os.path.join(self.ws, '.work', 'merges')
        os.makedirs(self.locks)

    def tearDown(self):
        """Removes the workspace (the rendered profile is read-only, so the modes go first)."""
        for folder, _dirs, files in os.walk(self.tmp.name):
            os.chmod(folder, 0o700)
            for name in files:
                os.chmod(os.path.join(folder, name), 0o600)
        self.tmp.cleanup()

    def write(self, rel, text):
        """Writes text into the file rel of the workspace, its folders made."""
        path = os.path.join(self.ws, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return path

    def run_main(self, *argv):
        """(exit code, stdout, stderr) of aiwp-legacy.py main with argv."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = al.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def snapshot(self):
        """Every file of .work/merges/ with its content, to tell that nothing was written."""
        found = {}
        for folder, _dirs, files in os.walk(self.locks):
            for name in files:
                path = os.path.join(folder, name)
                with open(path, 'rb') as handle:
                    found[os.path.relpath(path, self.locks)] = handle.read()
        return found


class Migrate(Base):
    """migrate: the way down an old adoption left pending, recorded in the components' form."""

    def old_adoption(self, repo='billing-api', work=WORK, target='qa', lines=None):
        """The old command's record and log of an adoption's way down, as its adopt_record_down wrote them."""
        os.makedirs(os.path.join(self.ws, 'projects', repo), exist_ok=True)
        self.write(f'.work/merges/.fixes/{work}', f'projects/{repo}\tfix-{target}/adoption\t{target}\n')
        body = lines or [f'2026-11-02T10:00:00Z\tpublished\tdone\ttag=- sha={SHA} destination={target}']
        self.write(f'.work/merges/{repo}/fix-{target}_adoption.log', '\n'.join(body) + '\n')

    def migrate(self):
        """Runs migrate on the workspace with the components of this repository."""
        return self.run_main('migrate', '--root', self.ws, '--components', str(COMPONENTS))

    @unittest.skipUnless(COMPONENTS.is_dir(), NO_COMPONENTS)
    def test_migrate_writes_component_record(self):
        """The old way down gets the components' record: what the fix decided (its commit, the adoption) and the
        pushed step of its log; the components' own reader of a recorded fix then finds it, and the old files stay."""
        self.old_adoption()
        before = self.snapshot()
        code, out, err = self.migrate()
        self.assertEqual(code, 0, err)
        self.assertIn(f'the fix {WORK}: bugfix down {WORK} takes it down', out)
        folder = os.path.join(self.locks, 'billing-api')
        with open(os.path.join(folder, f'bugfix-{WORK}.json'), encoding='utf-8') as handle:
            state = json.load(handle)
        self.assertEqual((state['commit'], state['target'], state['branch'], state['adoption']),
                         (SHA, 'qa', 'fix-qa/adoption', True))  # fmt: skip
        with open(os.path.join(folder, f'bugfix-{WORK}.log'), encoding='utf-8') as handle:
            entries = [json.loads(line) for line in handle if line.strip()]
        self.assertEqual(
            [(e['step'], e['run'], e['sha'], e['target']) for e in entries], [('pushed', 'fix qa', SHA, 'qa')]
        )
        for rel, content in before.items():
            with open(os.path.join(self.locks, rel), 'rb') as handle:
                self.assertEqual(handle.read(), content, rel)
        parts = al.Components(self.ws, str(COMPONENTS))
        try:
            found = parts.fix_work.recorded_fix(parts.ctx, WORK)
        finally:
            parts.close()
        self.assertIsNotNone(found)
        self.assertEqual(found[:2], ('fix-qa/adoption', 'qa'))

    @unittest.skipUnless(COMPONENTS.is_dir(), NO_COMPONENTS)
    def test_migrate_is_idempotent(self):
        """A second run writes nothing; a way down the old command closed, and a log with nothing published, are never
        migrated; nothing to migrate needs no components."""
        self.old_adoption()
        self.old_adoption(repo='acme-web', work='2026-11-03-adopt-acme-web', target='main', lines=[
            f'2026-11-03T10:00:00Z\tpublished\tdone\ttag=- sha={OTHER} destination=main',
            f'2026-11-04T10:00:00Z\tclose\tpassed\tsha={OTHER}',
        ])  # fmt: skip
        self.write('.work/merges/acme-api/fix-qa_adoption.log', '2026-11-03T10:00:00Z\tdown\tdone\tlower=developer\n')
        code, out, err = self.migrate()
        self.assertEqual(code, 0, err)
        self.assertEqual(out.count('migrated:'), 1, out)
        self.assertFalse(os.path.exists(os.path.join(self.locks, 'acme-web', 'bugfix-2026-11-03-adopt-acme-web.json')))
        after = self.snapshot()
        code, out, err = self.migrate()
        self.assertEqual((code, out, err), (0, '', ''))
        self.assertEqual(self.snapshot(), after)
        empty = os.path.join(os.path.realpath(self.tmp.name), 'empty')
        os.makedirs(os.path.join(empty, '.work', 'merges'))
        code, out, err = self.run_main('migrate', '--root', empty, '--components', self.tmp.name)
        self.assertEqual((code, out, err), (0, '', ''))


class PendingDirect(Base):
    """pending-direct: an old direct promotion of custom/ stopped halfway."""

    def test_pending_direct_refuses_half_done(self):
        """A version commit made and pushed, never closed: exit 1, the operation and the command that finishes it
        named."""
        self.write('.work/merges/custom--pocs/promote-main.log', ''.join([
            f'2026-11-01T09:00:00Z\tclose\tpassed\tsha={OTHER}\n',
            f'2026-11-02T10:00:00Z\tversion\tdone\ttag=cache/v1.1.0 base={OTHER} main={OTHER} sha={SHA}\n',
            f'2026-11-02T10:01:00Z\tpushed\tdone\ttag=cache/v1.1.0 sha={SHA}\n',
        ]))  # fmt: skip
        code, out, err = self.run_main('pending-direct', '--root', self.ws)
        self.assertEqual((code, out), (1, ''))
        self.assertIn('an old direct promotion of custom/pocs stopped halfway', err)
        self.assertIn('pushed done tag=cache/v1.1.0', err)
        self.assertIn('finish it with the release installed: /promote main custom/pocs', err)
        self.write('.work/merges/custom/promote-main.log', f'2026-11-02T10:00:00Z\tclose\tfailed\tsha={SHA}\n')
        code, _out, err = self.run_main('pending-direct', '--root', self.ws)
        self.assertEqual(code, 1)
        self.assertIn('finish it with the release installed: /promote main custom\n', err)

    def test_pending_direct_passes_finished(self):
        """Closed, taken over by the unified command (a JSON line after it), a project's production or no log at all:
        exit 0, nothing said."""
        self.assertEqual(self.run_main('pending-direct', '--root', self.ws), (0, '', ''))
        self.write('.work/merges/custom/promote-main.log', ''.join([
            f'2026-11-02T10:00:00Z\tversion\tdone\ttag=v1.1.0 base={OTHER} main={OTHER} sha={SHA}\n',
            f'2026-11-02T10:01:00Z\tpushed\tdone\ttag=v1.1.0 sha={SHA}\n',
            f'2026-11-02T10:01:01Z\ttagged\tdone\ttag=v1.1.0 sha={SHA}\n',
            f'2026-11-02T10:01:02Z\tclose\tpassed\tsha={SHA}\n',
        ]))  # fmt: skip
        self.write('.work/merges/custom--tools/promote-main.log', ''.join([
            f'2026-11-02T10:00:00Z\tversion\tdone\ttag=x/v1.0.0 base={OTHER} main={OTHER} sha={SHA}\n',
            json.dumps({'step': 'tagged', 'sha': SHA, 'run': 'promote main', 'target': 'main'}) + '\n',
        ]))  # fmt: skip
        self.write('.work/merges/billing-api/promote-main.log', f'2026-11-02T10:00:00Z\tversion\tdone\tsha={SHA}\n')
        self.assertEqual(self.run_main('pending-direct', '--root', self.ws), (0, '', ''))
        self.assertEqual(self.run_main('pending-direct')[0], 2)


if __name__ == '__main__':
    unittest.main()

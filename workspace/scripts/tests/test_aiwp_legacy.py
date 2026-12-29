"""Tests of scripts/aiwp-legacy.py, in-process, on a throwaway workspace: the old command's TSV logs and adoption
record written as the old command's adoption and direct promotion wrote them, and the components of this
repository (components/scripts, the folder an installation holds in scripts/components/), never copied; where that
folder is not beside workspace/ (the container of the product's checks), a stand-in components folder written in the
test's temp dir, holding exactly what aiwp-legacy.py calls, measures migrate. The names are invented (billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import sys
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

    def old_adoption(self, repo='billing-api', work=WORK, target='qa', lines=None):
        """The old command's record and log of an adoption's way down, as its adopt_record_down wrote them."""
        os.makedirs(os.path.join(self.ws, 'projects', repo), exist_ok=True)
        self.write(f'.work/merges/.fixes/{work}', f'projects/{repo}\tfix-{target}/adoption\t{target}\n')
        body = lines or [f'2026-11-02T10:00:00Z\tpublished\tdone\ttag=- sha={SHA} destination={target}']
        self.write(f'.work/merges/{repo}/fix-{target}_adoption.log', '\n'.join(body) + '\n')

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


# The stand-in components: exactly what aiwp-legacy.py calls of <components>/aiwp-cmds/lib, with the contract of the
# real ones (their names, arguments and results); plan.json beside them says what the test asks (a refusal).
STAND_IN = {
    'caller': '''"""Stand-in of caller: the rendered profile, read as the components read it."""
import json
import os

PLAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plan.json')


class Usage(Exception):
    """A usage error."""


class Refused(Exception):
    """A refusal."""


def plan():
    """What the test asks of the stand-in: {} when nothing."""
    try:
        with open(PLAN, encoding='utf-8') as handle:
            return json.load(handle)
    except OSError:
        return {}


class Profile:
    """The profile file given: its root and the paths against it."""

    def __init__(self, file):
        with open(file, encoding='utf-8') as handle:
            self.data = json.load(handle)
        if plan().get('profile') == 'refused':
            raise Refused('the profile names no publication')
        self.file, self.root = file, self.data['root']

    def path(self, rel):
        return os.path.join(self.root, rel)
''',
    'release_context': '''"""Stand-in of release_context: the context of one call."""
import os


class CallContext:
    """The profile, its publication, the lock folder of a repository and a path as said."""

    def __init__(self, profile, session, dry_run, held):
        self.profile, self.root = profile, profile.root
        self.publication = profile.data['caller']['publication']
        self.call = (session, dry_run, held)

    def close(self):
        self.closed = True

    def lock_dir(self, src):
        projects = os.path.realpath(self.profile.path('projects'))
        key = os.path.relpath(os.path.realpath(src), projects).replace(os.sep, '--')
        return os.path.join(self.profile.path(self.publication['locks']), key)

    def shown(self, path):
        return os.path.relpath(os.path.realpath(path), os.path.realpath(self.root))
''',
    'fix_record': '''"""Stand-in of fix_record: the records of the fixes, <locks>/.fixes/<work>."""
import os

BRANCHES = ('fix-main/adoption', 'fix-qa/adoption')


def folder(locks):
    return os.path.join(locks, '.fixes')


def read(locks, work):
    try:
        with open(os.path.join(folder(locks), work), encoding='utf-8') as handle:
            lines = [line.rstrip('\\n') for line in handle if line.strip()]
    except OSError:
        return None
    fields = lines[0].split('\\t') if lines else []
    return tuple(fields) if len(fields) == 3 else None
''',
    'fix_work': '''"""Stand-in of fix_work: what a fix decided and its log."""
import json
import os


def fix_state(ctx, src, work):
    try:
        with open(os.path.join(ctx.lock_dir(src), f'bugfix-{work}.json'), encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def fix_log(ctx, src, work):
    return os.path.join(ctx.lock_dir(src), f'bugfix-{work}.log')
''',
    'release_log': '''"""Stand-in of release_log: the newest entry of a step of a log of JSON lines."""
import json


def logged(path, step, test):
    try:
        with open(path, encoding='utf-8') as handle:
            entries = [json.loads(line) for line in handle if line.strip()]
    except OSError:
        return None
    return next((entry for entry in reversed(entries) if entry.get('step') == step and test(entry)), None)
''',
    'release_basics': '''"""Stand-in of release_basics: the exit of a refusal."""


class Exit(Exception):
    """A refusal with its exit code."""
''',
    'adoption': '''"""Stand-in of adoption: the way down an adoption left pending, recorded as a published fix."""
import json
import os


def adoption_down(ctx, src, target, sha, tag):
    import caller
    import fix_record
    import fix_work
    import release_basics

    asked = caller.plan().get('down')
    if asked == 'exit':
        raise release_basics.Exit('exit 1: the log cannot be written')
    if asked == 'refused':
        raise caller.Refused('the record names no target')
    locks, shown = ctx.profile.path(ctx.publication['locks']), ctx.shown(src)
    try:
        names = sorted(os.listdir(fix_record.folder(locks)))
    except OSError:
        names = []
    records = [(name, fix_record.read(locks, name) or ('', '', '')) for name in names]
    work = next((name for name, found in records if found[0] == shown and found[1] in fix_record.BRANCHES), None)
    if work is None:
        work = 'adopt-' + os.path.basename(ctx.lock_dir(src))
        os.makedirs(fix_record.folder(locks), exist_ok=True)
        with open(os.path.join(fix_record.folder(locks), work), 'w', encoding='utf-8') as handle:
            handle.write(f'{shown}\\tfix-{target}/adoption\\t{target}\\n')
    os.makedirs(ctx.lock_dir(src), exist_ok=True)
    with open(os.path.join(ctx.lock_dir(src), f'bugfix-{work}.json'), 'w', encoding='utf-8') as handle:
        json.dump({'commit': sha, 'tag': tag, 'target': target, 'adoption': True}, handle)
    with open(fix_work.fix_log(ctx, src, work), 'a', encoding='utf-8') as handle:
        handle.write(json.dumps({'step': 'pushed', 'run': f'fix {target}', 'sha': sha, 'target': target}) + '\\n')
    return work
''',
}
STAND_IN_PROFILE = {'root': '../..', 'caller': {'scripts': '../components', 'publication': {'locks': '.work/merges'}}}


class StandIn(Base):
    """migrate on the stand-in components, so it is measured where the components of this repository are absent."""

    def setUp(self):
        """Makes the workspace and keeps sys.modules and sys.path as they are, put back after the test."""
        super().setUp()
        self.components = os.path.join(os.path.realpath(self.tmp.name), 'components')
        saved, path = {name: sys.modules.get(name) for name in STAND_IN}, list(sys.path)
        self.addCleanup(self.restore, saved, path)

    @staticmethod
    def restore(saved, path):
        """Puts back the modules of the components' names and sys.path, so no stand-in reaches another test."""
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
        sys.path[:] = path

    def stand_in(self, without=(), broken=(), profile=True, plan=None):
        """Writes the stand-in components: without, modules left out; broken, modules that fail on import; profile
        False, no product profile; plan, what the stand-in is asked (plan.json)."""
        lib = os.path.join(self.components, 'aiwp-cmds', 'lib')
        os.makedirs(lib, exist_ok=True)
        for name, text in STAND_IN.items():
            if name not in without:
                with open(os.path.join(lib, f'{name}.py'), 'w', encoding='utf-8') as handle:
                    handle.write("raise ImportError('acme')\n" if name in broken else text)
        if profile:
            os.makedirs(os.path.join(self.components, 'aiwp-cmds', 'profiles'), exist_ok=True)
            path = os.path.join(self.components, 'aiwp-cmds', 'profiles', 'product.json')
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(STAND_IN_PROFILE, handle)
        if plan is not None:
            with open(os.path.join(lib, 'plan.json'), 'w', encoding='utf-8') as handle:
                json.dump(plan, handle)

    def migrate(self):
        """Runs migrate on the workspace with the stand-in components."""
        return self.run_main('migrate', '--root', self.ws, '--components', self.components)

    def state(self, key, work):
        """What the fix of work decided for the repository of key, read back ({} when nothing)."""
        try:
            with open(os.path.join(self.locks, key, f'bugfix-{work}.json'), encoding='utf-8') as handle:
                return json.load(handle)
        except OSError:
            return {}

    def test_standin_migrate_records_then_writes_nothing(self):
        """The old way down is handed to the components with its record's work, commit and tag; the old files stay;
        a second run finds it recorded and writes nothing."""
        self.stand_in()
        self.old_adoption()
        before = self.snapshot()
        code, out, err = self.migrate()
        self.assertEqual((code, err), (0, ''))
        self.assertIn(f'the way down the adoption of projects/billing-api left pending (qa, {SHA[:12]}), the fix '
                      f'{WORK}: bugfix down {WORK} takes it down', out)  # fmt: skip
        self.assertEqual(self.state('billing-api', WORK), {'commit': SHA, 'tag': '', 'target': 'qa', 'adoption': True})
        for rel, content in before.items():
            with open(os.path.join(self.locks, rel), 'rb') as handle:
                self.assertEqual(handle.read(), content, rel)
        after = self.snapshot()
        self.assertEqual(self.migrate(), (0, '', ''))
        self.assertEqual(self.snapshot(), after)

    def test_standin_migrate_reads_the_key_back(self):
        """No record of the repository: projects/<key with -- as /> is its folder, the tag is kept, and the record the
        components write makes a second run write nothing; a record of another branch or repository is passed by."""
        self.stand_in()
        os.makedirs(os.path.join(self.ws, 'projects', 'acme', 'web'))
        self.write('.work/merges/.fixes/2026-11-01-feature', 'projects/acme/web\tfix-qa/feature\tqa\n')
        self.write('.work/merges/.fixes/2026-11-01-other', 'projects/billing-api\tfix-qa/adoption\tqa\n')
        self.write('.work/merges/.fixes/2026-11-01-empty', '\n')
        self.write('.work/merges/acme--web/fix-main_adoption.log',
                   f'2026-11-02T10:00:00Z\tpublished\tdone\ttag=v1.2.0 sha={OTHER} destination=main\n')  # fmt: skip
        code, out, err = self.migrate()
        self.assertEqual((code, err), (0, ''))
        self.assertIn('the fix adopt-acme--web: bugfix down adopt-acme--web takes it down', out)
        self.assertEqual(self.state('acme--web', 'adopt-acme--web')['tag'], 'v1.2.0')
        after = self.snapshot()
        self.assertEqual(self.migrate(), (0, '', ''))
        self.assertEqual(self.snapshot(), after)

    def test_standin_migrate_hands_on_a_fix_not_yet_pushed(self):
        """What the fix decided names another commit, or that commit with no pushed step in its log: not recorded, so
        the components get it again."""
        self.stand_in()
        self.old_adoption()
        self.write(f'.work/merges/billing-api/bugfix-{WORK}.json', json.dumps({'commit': OTHER}))
        code, out, _err = self.migrate()
        self.assertEqual((code, out.count('migrated:')), (0, 1))
        self.assertEqual(self.state('billing-api', WORK)['commit'], SHA)
        os.unlink(os.path.join(self.locks, 'billing-api', f'bugfix-{WORK}.log'))
        code, out, _err = self.migrate()
        self.assertEqual((code, out.count('migrated:')), (0, 1))

    def test_standin_migrate_names_what_it_leaves(self):
        """A log of a key no record names and projects/ does not hold, and a fix the components refuse: exit 1, each
        named and left as it is, the others migrated."""
        self.stand_in()
        self.old_adoption()
        self.write('.work/merges/ghost/fix-qa_adoption.log',
                   f'2026-11-02T10:00:00Z\tpublished\tdone\ttag=- sha={OTHER} destination=qa\n')  # fmt: skip
        code, out, err = self.migrate()
        self.assertEqual(code, 1)
        self.assertIn('error: .work/merges/ghost/fix-qa_adoption.log: no adoption record names its repository', err)
        self.assertIn(f'bugfix down {WORK} takes it down', out)
        for asked in ('exit', 'refused'):
            self.write(f'.work/merges/billing-api/bugfix-{WORK}.json', '{}')
            self.stand_in(plan={'down': asked})
            code, out, err = self.migrate()
            self.assertEqual((code, out), (1, ''))
            self.assertIn('fix-qa_adoption.log: the components refused it (', err)
            self.assertIn('; left as it is', err)
            self.assertEqual(self.state('billing-api', WORK), {})

    def test_standin_migrate_refuses_unreadable_components(self):
        """A module missing, one that fails on import, no product profile, a profile the components refuse: exit 1,
        named, and nothing written in .work/merges/."""
        self.old_adoption()
        before = self.snapshot()
        cases = [
            ({'without': ('fix_work',)}, 'the components hold no '),
            ({'broken': ('adoption',)}, 'adoption.py cannot be imported: acme'),
            ({'profile': False}, 'the profile cannot be rendered: '),
            ({'plan': {'profile': 'refused'}}, 'the profile cannot be read: the profile names no publication'),
        ]
        for index, (given, said) in enumerate(cases):
            with self.subTest(said=said):
                self.components = os.path.join(os.path.realpath(self.tmp.name), f'components-{index}')
                self.stand_in(**given)
                code, out, err = self.migrate()
                self.assertEqual((code, out), (1, ''))
                self.assertIn(said, err)
                self.assertEqual(self.snapshot(), before)


class NothingToMigrate(Base):
    """migrate with nothing an old adoption left pending: the components are never read."""

    def test_migrate_reads_no_components_without_a_pending_log(self):
        """No .work/merges/, a log with nothing published, one closed since, a broken sha, broken and unreadable lines,
        a hidden folder: exit 0, nothing said, with components that hold nothing."""
        empty = os.path.join(os.path.realpath(self.tmp.name), 'empty')
        os.makedirs(empty)
        self.assertEqual(self.run_main('migrate', '--root', empty, '--components', empty), (0, '', ''))
        self.write('.work/merges/acme-api/fix-qa_adoption.log', ''.join([
            'not a line of the old command\n',
            '2026-11-02T10:00:00Z\tpublished\n',
            '2026-11-02T10:00:00Z\tdown\tdone\n',
            '2026-11-02T10:00:00Z\tpublished\tdone\ttag=v1.0.0 sha=not-a-sha\n',
            '{"step": "pushed"}\n',
        ]))  # fmt: skip
        self.write('.work/merges/acme-web/fix-main_adoption.log', ''.join([
            f'2026-11-02T10:00:00Z\tpublished\tdone\ttag=v1.0.0 sha={SHA}\n',
            f'2026-11-03T10:00:00Z\tclose\tpassed\tsha={OTHER}\n',
            f'2026-11-03T10:00:00Z\tpublished\tdone\ttag=v1.0.1 sha={OTHER}\n',
            f'2026-11-04T10:00:00Z\tclose\tpassed\tsha={OTHER}\n',
        ]))  # fmt: skip
        with open(self.write('.work/merges/acme-ui/fix-qa_adoption.log', ''), 'wb') as handle:
            handle.write(b'\xff\xfe2026-11-02T10:00:00Z\tpublished\tdone\n')
        self.write('.work/merges/.hidden/fix-qa_adoption.log', f'2026-11-02T10:00:00Z\tpublished\tdone\tsha={SHA}\n')
        self.assertEqual(self.run_main('migrate', '--root', self.ws, '--components', empty), (0, '', ''))

    def test_published_keeps_the_newest_open_way_down(self):
        """The newest published commit whose way down was not closed, its tag as given (- for none)."""
        path = self.write('.work/merges/acme-web/fix-main_adoption.log', ''.join([
            f'2026-11-02T10:00:00Z\tpublished\tdone\ttag=v1.0.0 sha={SHA}\n',
            f'2026-11-03T10:00:00Z\tclose\tpassed\tsha={OTHER}\n',
        ]))  # fmt: skip
        self.assertEqual(al.published(path), (SHA, 'v1.0.0'))
        self.assertIsNone(al.published(os.path.join(self.locks, 'none.log')))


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

    def test_pending_direct_sees_past_foreign_lines(self):
        """No .work/merges/, or a custom folder with no log: exit 0; a broken JSON line or a step of another operation
        after a step does not hide it."""
        empty = os.path.join(os.path.realpath(self.tmp.name), 'empty')
        os.makedirs(empty)
        self.assertEqual(self.run_main('pending-direct', '--root', empty), (0, '', ''))
        os.makedirs(os.path.join(self.locks, 'custom--acme'))
        self.assertEqual(self.run_main('pending-direct', '--root', self.ws), (0, '', ''))
        self.write('.work/merges/custom--acme/promote-main.log', ''.join([
            f'2026-11-02T10:00:00Z\tversion\tdone\ttag=acme/v2.0.0 sha={SHA}\n',
            '{"step": "tagged", broken\n',
            f'2026-11-02T10:01:00Z\tmerge\tdone\tsha={SHA}\n',
        ]))  # fmt: skip
        code, out, err = self.run_main('pending-direct', '--root', self.ws)
        self.assertEqual((code, out), (1, ''))
        self.assertIn('custom/acme stopped halfway (its last step: version done tag=acme/v2.0.0', err)


class CommandLine(Base):
    """The command line: --help and the usage errors."""

    def test_help(self):
        """--help and -h print the module's docstring, exit 0."""
        for word in ('--help', '-h'):
            code, out, err = self.run_main(word)
            self.assertEqual((code, out, err), (0, al.__doc__, ''))

    def test_usage_errors(self):
        """No command or another, an argument the command does not take, a value missing or empty, an argument
        missing, a root or components that are not folders: exit 2, named."""
        none = os.path.join(self.ws, 'none')
        cases = [
            ([], 'the command is migrate or pending-direct (--help)'),
            (['promote'], 'the command is migrate or pending-direct (--help)'),
            (['pending-direct', '--root', self.ws, '--components', self.ws], 'unknown argument: --components'),
            (['migrate', '--root'], '--root needs a value'),
            (['migrate', '--root', '', '--components', self.ws], '--root needs a value'),
            (['migrate', '--root', self.ws], 'migrate needs --components (--help)'),
            (['pending-direct', '--root', none], '--root is not a folder: '),
            (['migrate', '--root', self.ws, '--components', none], '--components is not a folder: '),
        ]
        for argv, said in cases:
            with self.subTest(argv=argv):
                code, out, err = self.run_main(*argv)
                self.assertEqual((code, out), (2, ''))
                self.assertIn(f'error: {said}', err)


if __name__ == '__main__':
    unittest.main()

"""Tests of the stand-ins of standins/: each answers the calls the package makes as the product's own component does,
so a test that passes with a stand-in says what the real component would. The index stand-in (index_store.py) against
./index/index.py, the command-line parser stand-in (bash_guard.py) against ./shell-line/shell-line.py on the home
folder, given as input. Invented data only (billing-api)."""

import importlib.util
import json
import os
import subprocess
import sys

import helpers

INDEX_STANDIN = os.path.join(helpers.STANDINS, 'index_store.py')
INDEX_REAL = os.path.join(helpers.PRODUCT, 'index', 'index.py')
GUARD_STANDIN = os.path.join(helpers.STANDINS, 'bash_guard.py')
GUARD_REAL = os.path.join(helpers.PRODUCT, 'shell-line', 'shell-line.py')
# The calls of the package on a data root, in order: (arguments, given the configuration).
CALLS = (
    (('add', 'request', 'sample', 'ready=true'), True),
    (('add', 'request', 'other', 'ready=true', 'after={"sample": "required"}'), True),
    (('add', 'request', 'later', 'ready=true'), False),
    (
        (
            'add',
            'request',
            'third',
            'ready=true',
            'notWith={"sample": "suggested"}',
            'after={"request:sample": "required"}',
        ),
        True,
    ),
    (('show', 'request:other', '--json'), False),
    (('show', 'request:none', '--json'), False),
    (('eligible', 'request:sample'), True),
    (('eligible', 'request:other'), True),
    (('eligible', 'request:other'), False),
    (('move', 'request:other', 'doing'), False),
    (('move', 'request:other', 'doing', '--start-anyway'), True),
    (('move', 'request:other', 'doing'), True),
    (('eligible', 'request:other'), True),
    (('move', 'request:sample', 'nowhere'), True),
    (('set', 'request:other', 'repos=[{"name": "billing-api", "sha": "abc123"}]'), False),
    (('move', 'request:other', 'dev'), True),
    (('set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}, {"id": "s2", "status": "to-do"}]'), False),
    (('set', 'request:sample', '--step', 's1', 'status=done', 'sha=[{"name": "billing-api", "sha": "abc"}]'), True),
    (('set', 'request:sample', '--step', 's9', 'status=done'), True),
    (('steps-left', 'request:sample'), True),
    (('steps-reset', 'request:sample', '--keep', 's2'), True),
    (('steps-left', 'request:sample'), True),
    (('show', 'request:sample', '--json'), False),
    (('set', 'request:other', 'steps=[{"id": "step1", "status": "done"}, {"id": "step2", "status": "to-do"}]'), False),
    (('steps-left', 'request:other'), True),
    (('move', 'request:other', 'doing', '--repair'), True),
    (('move', 'request:other', 'doing', '--repair', '--reason', 'step2 not done'), True),
    (('move', 'request:other', 'dev'), True),
    (('set', 'request:other', 'steps=[{"id": "step1", "status": "done"}]'), False),
    (('steps-left', 'request:other'), True),
    (('move', 'request:other', 'doing', '--repair', '--reason', 'r'), True),
    (('drop', 'request:sample'), False),
    (('drop', 'request:sample', '--reason', 'replaced', '--by', 'other'), True),
    (('drop', 'request:sample'), True),
    (('show', 'request:sample', '--json'), False),
    (('show', 'request:third', '--json'), False),
    (('archive',), False),
    (('archive', '--requests'), True),
    (('move', 'request:other', 'main'), True),
    (('archive', '--requests'), True),
    (('show', 'request:other', '--json'), False),
)


def load(path, name):
    """The module of a Python file loaded from its path, as the judge of place loads its parser."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class IndexStandinTest(helpers.RepoCase):
    """The index stand-in answers the package's calls as ./index/index.py does."""

    def answers(self, program):
        """(exit code, the first word of each line on stderr, the lines the package reads) of each call, on a data
        root of its own: the item of show, the eligible, ask and accepted lines."""
        data = os.path.join(self.base, os.path.basename(os.path.dirname(program)), 'data')
        for name in ('sample', 'other', 'later', 'third'):
            path = os.path.join(data, 'requests', 'to-do', f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name} of billing-api\n')
        found = []
        for args, configured in CALLS:
            extra = helpers.INDEX_ARGS if configured else ()
            done = subprocess.run([sys.executable, '-I', '-B', program, '--root', data, *extra, *args],
                                  capture_output=True, text=True, check=False)  # fmt: skip
            lines = (done.stdout + done.stderr).splitlines()
            read = [line for line in lines if line.startswith(('eligible: ', 'ask: ', 'accepted: ', 'repair: '))]
            if args[0] == 'steps-left':
                read += done.stdout.splitlines()
            if args[0] in ('archive', 'drop'):
                read += [line for line in done.stdout.splitlines() if line.startswith(('moved: ', 'archived: '))]
            if args[0] == 'show' and done.returncode == 0:
                item = json.loads(done.stdout)['item']
                read.append({key: item.get(key) for key in ('kind', 'name', 'status', 'path', 'after', 'notWith',
                                                            'steps')})  # fmt: skip
            if args[0] == 'steps-left':
                read += done.stdout.splitlines()
            said = sorted({line.split(' ')[0] for line in done.stderr.splitlines()})
            found.append((args, configured, done.returncode, said, read))
        return found

    def test_the_same_answers(self):
        """Exit codes, the kind of each refusal or error and the lines the package reads are the same."""
        self.assertEqual(self.answers(INDEX_STANDIN), self.answers(INDEX_REAL))

    def merged(self, program, sides):
        """(exit code, the start of the first line, the items of ours after it) of merge-driver on three index files."""
        paths = []
        for name, items in zip(('base', 'ours', 'theirs'), sides, strict=True):
            paths.append(os.path.join(self.base, name))
            with open(paths[-1], 'w', encoding='utf-8') as handle:
                json.dump({'items': items}, handle)
        done = subprocess.run([sys.executable, '-I', '-B', program, '--root', self.base, 'merge-driver', *paths],
                              capture_output=True, text=True, check=False)  # fmt: skip
        with open(paths[1], encoding='utf-8') as handle:
            return done.returncode, (done.stdout + done.stderr)[:19], json.load(handle)['items']

    def test_merge_driver_the_same(self):
        """Another item, another field and a new item are merged; one field changed on both sides and an item deleted
        on one are conflicts, ours as it was."""

        def item(name, **fields):
            """An item of the index."""
            return {'kind': 'request', 'name': name, 'path': f'data/requests/to-do/{name}.md', 'status': 'to-do',
                    **fields}  # fmt: skip

        base, theirs = [item('a', note='1'), item('b')], [item('a', note='2'), item('b')]
        for ours, code in (
            ([item('a', note='1'), item('b', note='mine')], 0),
            ([item('a', note='1', ready=True), item('b')], 0),
            ([item('a', note='1'), item('b'), item('c')], 0),
            ([item('a', note='3'), item('b')], 1),
            ([item('b')], 1),
        ):
            real = self.merged(INDEX_REAL, (base, ours, theirs))
            self.assertEqual(self.merged(INDEX_STANDIN, (base, ours, theirs)), real)
            self.assertEqual(real[0], code)
            self.assertEqual(real[2] == ours, code == 1)

    def reached(self, program):
        """The answers of reached --left --json (the items' kind:name and the left lines), with --in and not, on a
        data root in a repository with sample (held) and other (not held) in dev, then sample moved to qa."""
        label = os.path.basename(os.path.dirname(program))
        code, _ = self.repo(f'billing-api-{label}')
        held = helpers.git(code, 'rev-parse', 'HEAD')
        later = self.commit(code, 'invoice.txt', 'total\n')
        data = os.path.join(code, 'data')
        for name, sha in (('sample', held), ('other', later), ('third', None)):
            path = os.path.join(data, 'requests', 'to-do', f'{name}.md')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(f'# {name}\n')
            calls = [('add', 'request', name), ('move', f'request:{name}', 'dev')]
            calls += [('set', f'request:{name}', f'repos=[{{"name":"tax","sha":"{sha}"}}]')] if sha else []
            for args in calls:
                subprocess.run([sys.executable, '-I', '-B', program, '--root', data, *helpers.INDEX_ARGS, *args],
                               capture_output=True, text=True, check=True)  # fmt: skip
        helpers.git(code, 'add', '-A')
        helpers.git(code, 'commit', '-q', '-m', 'chore: the requests')
        tax = os.path.join(self.base, label, 'tax')
        helpers.git(self.base, 'clone', '-q', code, tax)
        found = []
        for extra in ((), ('--in', 'HEAD'), ('--in', 'nowhere')):
            done = subprocess.run([sys.executable, '-I', '-B', program, '--root', data, *helpers.INDEX_ARGS, 'reached',
                                   'qa', '--at', f'{tax}={held}', '--left', '--json', *extra],
                                  capture_output=True, text=True, check=False)  # fmt: skip
            if done.returncode:
                found.append(done.returncode)
                continue
            got = json.loads(done.stdout)
            found.append(
                (
                    [f'{i["kind"]}:{i["name"]}' for i in got['items']],
                    [entry['item'] for entry in got['left']],
                    [
                        ' '.join(w for w in entry['why'].split() if not all(c in '0123456789abcdef' for c in w))
                        for entry in got['left']
                    ],
                )
            )
        return found

    def test_reached_the_same(self):
        """reached --left --json, with --in or not, gives the same items, the same left and the same kind of reason."""
        self.assertEqual(self.reached(INDEX_STANDIN), self.reached(INDEX_REAL))


class GuardStandinTest(helpers.RepoCase):
    """The parser stand-in takes the home folder from its input, as ./shell-line/shell-line.py does."""

    def test_the_home_given(self):
        """~ is the home given, unknown with none, never the HOME of the environment."""
        place = os.path.join(self.base, 'billing-api')
        home = os.path.join(self.base, 'home')
        for path, name in ((GUARD_STANDIN, 'standin_guard'), (GUARD_REAL, 'real_guard')):
            guard = load(path, name)
            with self.subTest(path=path):
                self.assertEqual(guard.resolve_folder(place, '~/src', {}, home), os.path.join(home, 'src'))
                self.assertIsNone(guard.resolve_folder(place, '~/src', {}, None))
                self.assertFalse(guard.word_stays('~/x', place, place, None))
                self.assertTrue(guard.word_stays('~/x', place, place, place))
                for shared_home, want in ((home, home), (None, None)):
                    shared = {'texts': guard.MAX_TEXTS, 'home': shared_home}
                    entries = list(guard.walk('cd ~ && ls', place, shared=shared))
                    self.assertEqual(entries[-1]['folder'], want)

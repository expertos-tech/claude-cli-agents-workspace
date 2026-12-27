"""Unit tests of scripts/index.py, in-process so the coverage gate measures them, on a throwaway data root.

The end-to-end scenarios, each call a new process, are scripts/tests/index/test-index.sh. The requests and plans are
invented (billing-api, invoice-export).
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('index_script', SCRIPTS / 'index.py')
ix = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ix)

NOW = '2026-12-06T10:00:00Z'
# The base and sha of a step of a request with several steps (multi-step-requests BR-2): one entry per repository.
BASE_SHA = '[{"name": "billing-api", "sha": "' + 'a' * 40 + '"}]'
DONE_SHA = '[{"name": "billing-api", "sha": "' + 'b' * 40 + '"}]'
EM = '\u2014'


def steps_of(*statuses, **fields):
    """Steps step1..stepN in those statuses, with the fields given on each."""
    return [{'id': f'step{n}', 'profile': ['developer'], 'model': 'm', 'effort': 'medium', 'status': status, **fields}
            for n, status in enumerate(statuses, 1)]  # fmt: skip


def request_text(count, *stopped):
    """A request's file with the headings of count steps, and a Stopped section per (step id, date) given."""
    heads = ''.join(f'### step{n}: part {n}\n\n' for n in range(1, count + 1))
    tail = ''.join(f'## Stopped {EM} {step} {EM} {date}\n\nWhere it stopped.\n\n' for step, date in stopped)
    return f'# r\n\n## 11. Steps and effort\n\n{heads}{tail}'


PATHS = {
    'to-do': [None, 'to-do'],
    'doing': [None, 'to-do', 'doing'],
    'dev': [None, 'to-do', 'dev'],
    'qa': [None, 'to-do', 'dev', 'qa'],
    'main': [None, 'to-do', 'dev', 'qa', 'main'],
    'planning': [None, 'planning'],
    'promoted': [None, 'planning', 'promoted'],
}


def path_of(kind, status):
    """The statuses an item went through to reach a status."""
    if status == 'archived':
        return PATHS['main' if kind == 'request' else 'promoted'] + ['archived']
    if status == 'dropped':
        return [None, ix.INITIAL[kind], 'dropped']
    return PATHS[status]


def entry(kind, name, status, since='2026-12-01', **fields):
    """A valid entry of an item in a status, its history the path to it."""
    trail = path_of(kind, status)
    history = [{'at': '2026-12-01T09:00:00Z', 'event': 'status', 'from': a, 'to': b} for a, b in zip(trail, trail[1:])]
    folder = ix.folder_of(kind, status)
    item = {'kind': kind, 'name': name, 'path': f'maintainers/{folder}/{name}.md', 'status': status,
            'summary': f'the {name} {kind}', 'created': '2026-12-01', 'since': since, 'history': history}  # fmt: skip
    item.update(fields)
    return item


class Base(unittest.TestCase):
    """A throwaway data root maintainers/ under a temporary folder, the clock fixed."""

    def setUp(self):
        """Creates the data root and fixes the clock."""
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.root = self.base / 'maintainers'
        self.root.mkdir()
        patcher = mock.patch.dict(os.environ, {'AIWP_INDEX_NOW': NOW})
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        """Removes the folder."""
        self.tmp.cleanup()

    def ix(self, *argv, aliases=()):
        """Runs main in-process on the data root; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        extra = [a for pair in aliases for a in ('--group-alias', pair)]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ix.main(['--root', str(self.root), *extra, *argv])
        return code, out.getvalue(), err.getvalue()

    def ok(self, *argv, aliases=()):
        """Runs a command that must exit 0; returns its stdout."""
        code, out, err = self.ix(*argv, aliases=aliases)
        self.assertEqual(code, 0, out + err)
        return out

    def put(self, *items, files=True, content=None):
        """Writes the entries into their indexes (kept with the ones there) and, with files, each file."""
        for item in items:
            coll = ix.collection_of(item['kind'], item['status'])
            index = self.root / coll / 'index.json'
            data = json.loads(index.read_text()) if index.exists() else {'version': 1, 'items': []}
            data['items'].append(item)
            index.parent.mkdir(parents=True, exist_ok=True)
            index.write_text(ix.dump(data['items']))
            if files:
                self.write(item['path'], content if content is not None else f'# {item["name"]}\n')

    def write(self, rel, text):
        """Writes a file under the folder above the data root."""
        target = self.base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        return target

    def index(self, coll):
        """The entries of an index."""
        return json.loads((self.root / coll / 'index.json').read_text())['items']

    def item(self, coll, name):
        """One entry of an index."""
        return next(i for i in self.index(coll) if i['name'] == name)

    def raw(self, coll):
        """The bytes of an index, None when it does not exist."""
        path = self.root / coll / 'index.json'
        return path.read_bytes() if path.exists() else None

    def exists(self, rel):
        """True when the file exists under the folder above the data root."""
        return (self.base / rel).exists()


class Helpers(unittest.TestCase):
    """The pure helpers."""

    def setUp(self):
        """Loads the schema."""
        self.schema = ix.load_schema()

    def errors(self, value, rule):
        """The errors of a value against a rule."""
        return ix.validate(value, rule, self.schema, 'x')

    def test_validate_subset(self):
        """Every keyword of the subset."""
        self.assertEqual(self.errors(1, {'type': 'integer', 'minimum': 0}), [])
        self.assertTrue(self.errors(True, {'type': 'integer'}))
        self.assertTrue(self.errors(-1, {'type': 'integer', 'minimum': 0}))
        self.assertTrue(self.errors(1, {'enum': [True]}))
        self.assertEqual(self.errors(None, {'type': ['string', 'null']}), [])
        self.assertTrue(self.errors('a', {'type': 'number'}))
        self.assertTrue(self.errors('ab', {'pattern': '^a$'}))
        self.assertTrue(self.errors([1, 2], {'maxItems': 1}))
        self.assertTrue(self.errors([], {'minItems': 1}))
        self.assertEqual(self.errors([1], {'minItems': 1}), [])
        self.assertTrue(self.errors([1, 'a'], {'items': {'type': 'integer'}}))
        self.assertEqual(self.errors({'a': 1}, {'required': ['a'], 'properties': {'a': {'type': 'integer'}}}), [])
        self.assertTrue(self.errors({}, {'required': ['a']}))
        self.assertTrue(self.errors({'b': 1}, {'additionalProperties': False}))
        self.assertTrue(self.errors({'b': 'x'}, {'additionalProperties': {'type': 'integer'}}))
        self.assertEqual(self.errors('step1', {'$ref': '#/$defs/stepId'}), [])
        self.assertTrue(self.errors('x.md', {'$ref': '#/$defs/name'}))
        with self.assertRaises(ix.Refused):
            self.errors(1, {'$ref': 'other.json#/a'})

    def test_load_schema(self):
        """A missing or broken schema fails."""
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp, 's.json')
            for text in (None, '{', '[]', '{"$defs": 1}'):
                if text is not None:
                    bad.write_text(text)
                with self.assertRaises(ix.Refused):
                    ix.load_schema(str(bad))

    def test_steps_of_file(self):
        """The step headings of section 11 only."""
        text = ('# R\n### step9: not here\n## 11. Steps and effort\n\n### step1: the script\ntext\n### step2: more\n'
                '#### detail\n## 12. Next\n### step3: after\n')  # fmt: skip
        self.assertEqual(ix.steps_of_file(text), ['step1', 'step2'])
        self.assertEqual(ix.steps_of_file('# nothing\n'), [])
        self.assertEqual(ix.steps_of_file(request_text(2, ('step1', '2026-12-06'))), ['step1', 'step2'])

    def test_stopped_steps(self):
        """The steps with a section "## Stopped — <step id> — <date>": em dashes, a real date, level 2 only."""
        text = (f'## Stopped {EM} step1 {EM} 2026-12-06\n## Stopped {EM} step2 {EM} 2026-02-30\n## Stopped\n'
                f'## Stopped {EM} 2026-12-06\n## Stopped - step3 - 2026-12-06\n### Stopped {EM} step4 {EM} 2026-12-06\n'
                f'## Stopped {EM} step5 {EM} 2026-12-06  \n')  # fmt: skip
        self.assertEqual(ix.stopped_steps(text), {'step1', 'step5'})
        self.assertEqual(ix.stopped_steps(None), set())

    def test_parse_name_and_values(self):
        """Names with or without .md and kind; values as JSON or text."""
        self.assertEqual(ix.parse_name('request:x.md'), ('request', 'x'))
        self.assertEqual(ix.parse_name('x'), (None, 'x'))
        for bad in ('task:x', 'a/b', '../x', '', 'plan:'):
            with self.assertRaises(ix.Usage):
                ix.parse_name(bad)
        self.assertEqual(ix.parse_pairs(['a=1', 'b=x y', 'c=["k"]', 'd=null', 'e=']),
                         [('a', 1), ('b', 'x y'), ('c', ['k']), ('d', None), ('e', '')])  # fmt: skip
        for bad in ('a', '=1'):
            with self.assertRaises(ix.Usage):
                ix.parse_pairs([bad])

    def test_dump_orders_items_and_fields(self):
        """Items by kind and name, fields in the file's order, UTF-8 kept, a final newline."""
        text = ix.dump([
            {'name': 'b', 'kind': 'request', 'summary': 'ação', 'zeta': 1, 'history': [{'to': 'x', 'at': 'y'}, 3]},
            {'kind': 'plan', 'name': 'z', 'steps': [{'status': 's', 'id': 'step1'}]},
        ])  # fmt: skip
        data = json.loads(text)
        self.assertEqual([i['name'] for i in data['items']], ['z', 'b'])
        self.assertEqual(list(data['items'][1]), ['kind', 'name', 'summary', 'history', 'zeta'])
        self.assertEqual(list(data['items'][1]['history'][0]), ['at', 'to'])
        self.assertEqual(list(data['items'][0]['steps'][0]), ['id', 'status'])
        self.assertIn('ação', text)
        self.assertTrue(text.endswith('}\n'))

    def test_order_group(self):
        """The one order: round, criticality, priority, never before a request it comes after (required or
        suggested; a cycle broken by the key order), created, name."""

        def req(name, **fields):
            """A bare eligible request."""
            return {'kind': 'request', 'name': name, 'created': fields.pop('created', '2026-12-01'), **fields}

        items = [
            req('e', round=2),
            req('d'),
            req('c', priority='high', round=1),
            req('b', round=1, created='2026-11-01'),
            req('a', round=1, after=[{'name': 'b'}]),
            req('f', round=1, priority='low'),
        ]
        self.assertEqual([i['name'] for i in ix.order_group(items)], ['c', 'b', 'a', 'f', 'e', 'd'])
        loop = [req('x', after=[{'name': 'y'}]), req('y', after=[{'name': 'x', 'order': 'suggested'}])]
        self.assertEqual([i['name'] for i in ix.order_group(loop)], ['x', 'y'])
        required = [req('p', after=[{'name': 'q', 'order': 'required'}]), req('q', created='2026-12-02')]
        self.assertEqual([i['name'] for i in ix.order_group(required)], ['q', 'p'])

    def test_clock(self):
        """AIWP_INDEX_NOW replaces the clock; a wrong one is a usage error."""
        with mock.patch.dict(os.environ, {'AIWP_INDEX_NOW': NOW}):
            self.assertEqual(ix.clock(), NOW)
        with mock.patch.dict(os.environ, {'AIWP_INDEX_NOW': '2026-12-06'}), self.assertRaises(ix.Usage):
            ix.clock()
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertRegex(ix.clock(), ix.NOW_RE.pattern)


class CommandLine(Base):
    """Help, usage errors and the global options."""

    def test_help_and_usage(self):
        """--help prints the reference; no argument, no root, no command, a bad option: exit 2."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(ix.main(['--help']), 0)
            self.assertEqual(ix.main([]), 2)
            self.assertEqual(ix.main(['list']), 2)
            self.assertEqual(ix.main(['--root']), 2)
            self.assertEqual(ix.main(['--root', str(self.base / 'nope'), 'list']), 2)
        for command in ('list [--status', 'show <name>', 'find <word>', 'next [<group>]', 'add <kind> <name>',
                        'set <name>', 'move <name> <status>', 'drop <name>', 'archive [--plans|--requests]',
                        'history <name> [--git]', 'status [--doing', 'check', 'Examples:'):  # fmt: skip
            self.assertIn(command, out.getvalue())
        for argv in (['nope'], [], ['list', 'x'], ['list', '--bogus'], ['list', '--json', '--json'], ['show'],
                     ['list', '--status'], ['list', '--json=1'], ['--group-alias', 'x', 'list'],
                     ['--root', str(self.root), 'list']):  # fmt: skip
            self.assertEqual(self.ix(*argv)[0], 2, argv)
        self.assertEqual(self.ix('list', '--status=to-do')[0], 0)
        self.assertEqual(self.ix('show', '--', 'x')[0], 2)

    def test_a_broken_schema_or_index_fails(self):
        """A schema that cannot be read and an index that is not one exit 1."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ix.main(['--root', str(self.root), 'list'], schema_file=str(self.base / 'none.json'))
        self.assertEqual(code, 1)
        for text in ('{', '[]', '{"version": 1, "items": [1]}'):
            self.write('maintainers/requests/index.json', text)
            code, _, err = self.ix('list')
            self.assertEqual(code, 1)
            self.assertIn('run check', err)


class Queries(Base):
    """list, show, find, next and history (AC-1)."""

    def fixture(self):
        """Items in every status of both kinds and the archive."""
        self.put(
            entry('request', 'to-do-a', 'to-do', ready=True, focus='caw', keywords=['ledger', 'csv']),
            entry('request', 'doing-b', 'doing', focus='all'),
            entry('request', 'dev-c', 'dev'),
            entry('request', 'qa-d', 'qa'),
            entry('request', 'main-e', 'main'),
            entry('plan', 'plan-f', 'planning'),
            entry('plan', 'plan-g', 'promoted', request='dev-c'),
            entry('request', 'old-h', 'archived'),
            entry('request', 'gone-i', 'dropped', reason='absorbed'),
        )

    def test_list(self):
        """Every active item; the archive with --archive; the filters; --json."""
        self.fixture()
        out = self.ok('list')
        self.assertIn('request:to-do-a  to-do  maintainers/requests/to-do/to-do-a.md  the to-do-a request', out)
        self.assertIn('plan:plan-g  promoted  maintainers/plans/promoted/plan-g.md', out)
        self.assertNotIn('old-h', out)
        self.assertEqual(out.splitlines()[0].split()[0], 'plan:plan-f')
        self.assertIn('old-h', self.ok('list', '--archive'))
        self.assertEqual(self.ok('list', '--status', 'dropped').split()[0], 'request:gone-i')
        self.assertEqual(len(self.ok('list', '--status', 'dev,qa').splitlines()), 2)
        self.assertEqual(len(self.ok('list', '--kind', 'plan').splitlines()), 2)
        self.assertEqual(self.ok('list', '--group', 'caw').split()[0], 'request:to-do-a')
        self.assertIn('doing-b', self.ok('list', '--group', 'all', aliases=['all=prod']))
        self.assertEqual(self.ok('list', '--group', 'nope').strip(), 'items: none')
        self.assertIn('doing-b', self.ok('list', '--group', 'prod', aliases=['all=prod']))
        self.assertEqual(len(self.ok('list', '--group', '-').splitlines()), 5)
        data = json.loads(self.ok('list', '--json', '--kind', 'request', '--status', 'to-do'))
        self.assertEqual([i['name'] for i in data], ['to-do-a'])
        self.assertEqual(self.ix('list', '--status', 'done')[0], 2)
        self.assertEqual(self.ix('list', '--status', ',')[0], 2)
        self.assertEqual(self.ix('list', '--kind', 'task')[0], 2)

    def test_show(self):
        """The fields, then the file; archived items; --json; a missing file exits 1."""
        self.fixture()
        out = self.ok('show', 'plan-g.md')
        self.assertIn('kind: plan\nname: plan-g\npath: maintainers/plans/promoted/plan-g.md\nstatus: promoted\n', out)
        self.assertIn('request: dev-c\n---\n# plan-g\n', out)
        self.assertIn('keywords: ["ledger", "csv"]', self.ok('show', 'request:to-do-a'))
        self.assertIn('reason: absorbed', self.ok('show', 'gone-i'))
        data = json.loads(self.ok('show', 'old-h', '--json'))
        self.assertEqual((data['item']['status'], data['content']), ('archived', '# old-h\n'))
        os.remove(self.base / 'maintainers/requests/qa/qa-d.md')
        code, out, _ = self.ix('show', 'qa-d')
        self.assertEqual(code, 1)
        self.assertIn('(no file maintainers/requests/qa/qa-d.md)', out)
        self.assertEqual(self.ix('show', 'nope')[0], 2)
        self.assertEqual(self.ix('show', 'plan:dev-c')[0], 2)

    def test_names_need_the_kind_when_both_exist(self):
        """A plan and a request of the same name: the kind is asked, then each is found."""
        self.put(entry('request', 'billing', 'to-do'), entry('plan', 'billing', 'planning'))
        code, _, err = self.ix('show', 'billing')
        self.assertEqual(code, 2)
        self.assertIn('say plan:billing or request:billing', err)
        self.assertIn('status: planning', self.ok('show', 'plan:billing'))
        self.assertIn('status: to-do', self.ok('show', 'request:billing.md'))

    def test_show_notes_two_entries(self):
        """An item in two indexes is shown with a note."""
        self.put(entry('request', 'twice', 'to-do'))
        self.put(entry('request', 'twice', 'dropped'), files=False)
        code, _, err = self.ix('show', 'twice')
        self.assertEqual(code, 0)
        self.assertIn('2 entries', err)

    def test_find(self):
        """Every word in name, summary or keywords; else the content, with its first matching line."""
        self.fixture()
        self.assertEqual(self.ok('find', 'LEDGER', 'to-do').split()[0], 'request:to-do-a')
        self.assertEqual(self.ok('find', 'plan-g', 'promoted').strip(), 'no match in name, summary or keywords; '
                         'searching the content of the indexed files\nno match in the content either')  # fmt: skip
        self.write('maintainers/requests/dev/dev-c.md', '# dev\n\nExport the invoices.\nMore invoices.\n')
        out = self.ok('find', 'invoices')
        self.assertIn('searching the content', out)
        self.assertIn('request:dev-c  dev', out)
        self.assertIn('    3: Export the invoices.', out)
        self.assertNotIn('old-h', self.ok('find', 'old-h'))
        self.assertIn('request:old-h', self.ok('find', 'old-h', '--archive'))

    def test_history_and_git(self):
        """The history lines; --git outside a work tree says so."""
        self.fixture()
        self.write('maintainers/requests/to-do/to-do-a.md', '## 11. Steps and effort\n### step1: x\n')
        self.ok('set', 'to-do-a', 'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", '
                '"status": "pending"}]')  # fmt: skip
        self.ok('set', 'to-do-a', '--step', 'step1', 'status=doing')
        out = self.ok('history', 'to-do-a')
        self.assertEqual(out.splitlines(), ['2026-12-01T09:00:00Z  status  - -> to-do',
                                            f'{NOW}  step step1  pending -> doing'])  # fmt: skip
        with mock.patch.object(ix, 'git', return_value=None):
            out = self.ok('history', 'to-do-a', '--git')
        self.assertIn('is not in a git work tree', out)
        self.assertIn('(not committed)', out)
        self.put(entry('plan', 'bare', 'planning', history=[]))
        self.assertIn('history: none', self.ix('history', 'bare')[1])

    def test_history_git_in_a_repository(self):
        """--git names the commit that first held each entry, across the move to the archive."""
        git = shutil.which('git')
        if git is None:
            self.skipTest('no git')
        people = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
                  (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
        env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **people}

        def run(*args):
            """Runs git in the folder."""
            subprocess.run([git, '-C', str(self.base), *args], check=True, capture_output=True, env=env)

        run('init', '-q')
        self.write('maintainers/plans/planning/p.md', '# p\n')
        self.ok('add', 'plan', 'p', 'summary=P')
        run('add', '-A')
        run('commit', '-q', '-m', 'add p')
        with mock.patch.dict(os.environ, {'AIWP_INDEX_NOW': '2026-12-07T10:00:00Z'}):
            self.ok('drop', 'p')
        run('add', '-A')
        run('commit', '-q', '-m', 'drop p')
        sha = subprocess.run([git, '-C', str(self.base), 'log', '--format=%h', '--reverse'], capture_output=True,
                             text=True, env=env, check=True).stdout.split()  # fmt: skip
        with mock.patch.dict(os.environ, env):
            lines = self.ok('history', 'p', '--git').splitlines()
        self.assertTrue(lines[0].endswith(f'  {sha[0]} ' + lines[0][-10:]), lines)
        self.assertIn(f'planning -> dropped  {sha[1]} ', lines[1])

    def requests(self, *items):
        """Writes requests and returns the lines of next --all."""
        self.put(*items)
        return self.ok('next', '--all', aliases=['all=prod'])

    def test_next_eligibility(self):
        """ready, required satisfied (dev, qa, main, archived; not dropped, missing or to-do), notWith both ways."""
        out = self.requests(
            entry('request', 'not-ready', 'to-do'),
            entry('request', 'ok', 'to-do', ready=True),
            entry('request', 'after-dev', 'to-do', ready=True, after=[{'name': 'd', 'order': 'required'}]),
            entry('request', 'after-arch', 'to-do', ready=True, after=[{'name': 'arch', 'order': 'required'}]),
            entry('request', 'after-drop', 'to-do', ready=True, after=[{'name': 'gone', 'order': 'required'}]),
            entry('request', 'after-todo', 'to-do', ready=True, after=[{'name': 'ok', 'order': 'required'}]),
            entry('request', 'after-sugg', 'to-do', ready=True, after=[{'name': 'not-ready'}]),
            entry('request', 'mine', 'to-do', ready=True, notWith=['busy']),
            entry('request', 'theirs', 'to-do', ready=True),
            entry('request', 'busy', 'doing', notWith=['theirs'], focus='caw'),
            entry('request', 'd', 'dev'),
            entry('request', 'arch', 'archived'),
            entry('request', 'gone', 'dropped'),
        )
        names = [line.split()[1] for line in out.splitlines()]
        self.assertEqual(names, ['request:after-arch', 'request:after-dev', 'request:after-sugg', 'request:ok'])
        self.write('maintainers/requests/to-do/missing.md', '# m\n')
        self.ok('add', 'request', 'missing', 'summary=m', 'ready=true')
        item = self.item('requests', 'missing')
        self.assertEqual(ix.eligibility(ix.load_state(self.ctx()), {**item, 'after': [{'name': 'x', 'order':
                         'required'}]}), ['required x not found'])  # fmt: skip

    def ctx(self):
        """A context of the data root."""
        return ix.Context(str(self.root), {}, NOW, ix.load_schema())

    def test_next_per_group_and_alias(self):
        """The first of each group, of one group (aliases too), --all, --json, none."""
        self.assertTrue(self.ok('next').startswith('no index at maintainers/'))
        self.put(
            entry('request', 'caw-2', 'to-do', ready=True, focus='caw', created='2026-11-02'),
            entry('request', 'caw-1', 'to-do', ready=True, focus='caw', created='2026-11-01'),
            entry('request', 'prod-1', 'to-do', ready=True, focus='prod', priority='low'),
            entry('request', 'all-1', 'to-do', ready=True, focus='all', priority='high'),
            entry('request', 'idea', 'to-do', focus='poc'),
        )
        out = self.ok('next', aliases=['all=prod']).splitlines()
        folder = 'maintainers/requests/to-do'
        self.assertEqual(out, [f'caw  request:caw-1  to-do  {folder}/caw-1.md  the caw-1 request', 'poc  none',
                               f'prod  request:all-1  to-do  {folder}/all-1.md  the all-1 request'])  # fmt: skip
        self.assertEqual(self.ok('next', 'all', aliases=['all=prod']).split()[1], 'request:all-1')
        self.assertEqual(self.ok('next', 'all').split()[1], 'request:all-1')
        self.assertEqual(self.ok('next', 'nope').strip(), 'nope  none')
        out = self.ok('next', 'prod', '--all', aliases=['all=prod'])
        self.assertEqual([x.split()[1] for x in out.splitlines()], ['request:all-1', 'request:prod-1'])
        data = json.loads(self.ok('next', '--json', '--all'))
        self.assertEqual([(g['group'], [i['name'] for i in g['items']]) for g in data][0], ('all', ['all-1']))

    def test_next_one_order(self):
        """status-panel-next-and-none: next orders by round, then criticality (an inferred one as its level), then
        priority, never before a request it comes after, then created and name."""
        out = self.requests(
            entry('request', 'base-none', 'to-do', ready=True),
            entry('request', 'dep-high', 'to-do', ready=True, criticality='high',
                  after=[{'name': 'base-none', 'order': 'suggested'}]),
            entry('request', 'crit-high', 'to-do', ready=True, criticality='high', priority='low'),
            entry('request', 'prio-high', 'to-do', ready=True, criticality='low', priority='high'),
            entry('request', 'inferred-medium', 'to-do', ready=True, criticality='medium', criticalityInferred=True),
            entry('request', 'r0-low', 'to-do', ready=True, round=0, criticality='low'),
        )  # fmt: skip
        names = [line.split()[1] for line in out.splitlines()]
        self.assertEqual(names, ['request:r0-low', 'request:crit-high', 'request:inferred-medium',
                                 'request:prio-high', 'request:base-none', 'request:dep-high'])  # fmt: skip

    def test_eligible(self):
        """/request refuses a required pending, naming it, and warns of a suggested one out of order (part 2 AC-3)."""
        self.put(
            entry('request', 'base', 'to-do', ready=True),
            entry('request', 'part-2', 'to-do', ready=True, after=[{'name': 'base', 'order': 'required'}]),
            entry('request', 'later', 'to-do', ready=True, after=[{'name': 'base'}, {'name': 'd'}]),
            entry('request', 'd', 'dev'),
            entry('request', 'busy', 'doing'),
        )
        code, out, _ = self.ix('eligible', 'part-2')
        self.assertEqual(code, 3)
        self.assertEqual(out.splitlines(), ['ask: request:part-2: required base is to-do'])
        out = self.ok('eligible', 'later.md')
        self.assertEqual(out.splitlines(), [
            'warning: suggested base is to-do: later runs out of that order',
            'eligible: request:later',
        ])  # fmt: skip
        self.assertEqual(self.ok('eligible', 'request:base').strip(), 'eligible: request:base')
        self.assertIn('status is doing, not to-do', self.ix('eligible', 'busy')[1])
        self.put(entry('request', 'old', 'archived'), entry('plan', 'p', 'planning'))
        self.assertIn('archived in the archive', self.ix('eligible', 'old')[2])
        self.assertEqual(self.ix('eligible', 'plan:p')[0], 2)

    def test_eligible_asks_the_person(self):
        """order-is-a-question AC-1: a required after or a notWith in doing is the person's decision (exit 3, the
        last line ask:); ready not true or a status other than to-do refuse (exit 1, every reason); a suggested after
        only warns."""
        self.put(
            entry('request', 'b', 'doing'),
            entry('request', 'a', 'to-do', ready=True, after=[{'name': 'b', 'order': 'required'}]),
        )
        code, out, _ = self.ix('eligible', 'a')
        self.assertEqual(code, 3, out)
        self.assertEqual(out.splitlines()[-1], 'ask: request:a: required b is doing')
        self.put(entry('request', 'c', 'doing'))
        data = json.loads(self.raw('requests'))
        for item in data['items']:
            if item['name'] == 'a':
                item['notWith'] = ['c']
        self.write('maintainers/requests/index.json', ix.dump(data['items']))
        code, out, _ = self.ix('eligible', 'a')
        self.assertEqual(code, 3, out)
        self.assertEqual(out.splitlines(), ['ask: request:a: required b is doing; notWith c, which is doing'])
        self.put(
            entry('request', 'idea', 'to-do', after=[{'name': 'b', 'order': 'required'}]),
            entry('request', 'gone', 'to-do', ready=True, after=[{'name': 'nope', 'order': 'required'}]),
            entry('request', 'late', 'to-do', ready=True, after=[{'name': 'b', 'order': 'suggested'}]),
        )
        code, out, _ = self.ix('eligible', 'idea')
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines()[-1], 'not eligible: request:idea: ready is not true; required b is doing')
        code, out, _ = self.ix('eligible', 'gone')
        self.assertEqual((code, out.splitlines()[-1]), (3, 'ask: request:gone: required nope not found'))
        self.assertEqual(self.ok('eligible', 'late').splitlines(), [
            'warning: suggested b is doing: late runs out of that order',
            'eligible: request:late',
        ])  # fmt: skip
        # The callers read the last line (tail -n 1): a suggested warning always comes before it.
        self.put(
            entry('request', 'mixed', 'to-do', ready=True,
                  after=[{'name': 'c', 'order': 'suggested'}, {'name': 'b', 'order': 'required'}]),
            entry('request', 'mixed-idea', 'to-do',
                  after=[{'name': 'c', 'order': 'suggested'}, {'name': 'b', 'order': 'required'}]),
        )  # fmt: skip
        code, out, _ = self.ix('eligible', 'mixed')
        self.assertEqual((code, out.splitlines()), (3, [
            'warning: suggested c is doing: mixed runs out of that order',
            'ask: request:mixed: required b is doing',
        ]))  # fmt: skip
        code, out, _ = self.ix('eligible', 'mixed-idea')
        self.assertEqual((code, out.splitlines()), (1, [
            'warning: suggested c is doing: mixed-idea runs out of that order',
            'not eligible: request:mixed-idea: ready is not true; required b is doing',
        ]))  # fmt: skip
        code, out, _ = self.ix('eligible', 'b')
        self.assertEqual(
            (code, out.splitlines()[-1]), (1, 'not eligible: request:b: status is doing, not to-do; ready is not true')
        )
        state = ix.load_state(ix.Context(str(self.root), {}, NOW, ix.load_schema()))
        item = next(i for _c, i in ix.entries(state) if i.get('name') == 'idea')
        self.assertEqual(ix.eligibility_reasons(state, item), (['ready is not true'], ['required b is doing']))

    def test_next_and_status_leave_a_decision_out(self):
        """order-is-a-question AC-5: next --all and status print what they printed before the change, a request
        blocked only by the person's decision left out of next and of the Requests table."""
        self.put(
            entry('request', 'b', 'doing'),
            entry('request', 'c', 'doing'),
            entry('request', 'a', 'to-do', ready=True, after=[{'name': 'b', 'order': 'required'}], notWith=['c']),
            entry('request', 'n', 'to-do', ready=True, after=[{'name': 'gone', 'order': 'required'}]),
            entry('request', 'd', 'to-do', ready=True),
            entry('request', 'e', 'to-do', after=[{'name': 'b', 'order': 'required'}]),
            entry('request', 'f', 'to-do', ready=True, after=[{'name': 'b'}]),
        )
        self.assertEqual(self.ok('next', '--all'), (
            '-  request:d  to-do  maintainers/requests/to-do/d.md  the d request\n'
            '-  request:f  to-do  maintainers/requests/to-do/f.md  the f request\n'
        ))  # fmt: skip
        self.assertEqual(self.ok('status'), (
            'Index: not in a git repository · 🔵 running · 🔴 high · 🟡 medium · 🟢 low · ⚪ no criticality\n\n'
            '**Requests (group -)**\n\n| | Order | Criticality | Path | Summary |\n| --- | --- | --- | --- | --- |\n'
            '| 🔵 | 1 | — | b running: unknown (no --works given) | the b request |\n'
            '| 🔵 | 2 | — | c running: unknown (no --works given) | the c request |\n'
            '| ⚪ | 3 | — | maintainers/requests/to-do/d.md | the d request |\n'
            '| ⚪ | 4 | — | maintainers/requests/to-do/f.md | the f request — depends on b (doing) |\n\n'
            '**Blocked and pending without a request (group -)**\n\n'
            '| | Order | Criticality | Path | Summary |\n| --- | --- | --- | --- | --- |\n'
            '| ⚪ | 1 | — | maintainers/requests/to-do/a.md | the a request — depends on b (doing); to decide: '
            'nothing, it waits for b (doing); to decide: nothing, it waits for c to leave doing |\n'
            '| ⚪ | 2 | — | maintainers/requests/to-do/e.md | the e request — depends on b (doing); to decide: its '
            'open decisions, by you; to decide: nothing, it waits for b (doing) |\n'
            '| ⚪ | 3 | — | maintainers/requests/to-do/n.md | the n request — depends on gone (not found); to decide: '
            'nothing, it waits for gone (not found) |\n\n'
            '**With you**\n\n- maintainers/requests/to-do/e.md — the e request (asked 2026-12-01)\n\n'
            '**Dead sessions**\n\n- unknown (no --works given)\n\n'
            '**Next to run**\n\n- `b running: unknown (no --works given)`\n'
            '- `c running: unknown (no --works given)`\n- Request: `/request d`, in a new session\n'
            '- Plan: none in planning\n'
        ))  # fmt: skip

    def test_progress(self):
        """Percent by effort weights, time running and the forecast from history; no step done: no basis yet."""

        def step(n, effort, status):
            """A step of the index."""
            return {'id': f'step{n}', 'profile': ['developer'], 'model': 'claude-opus-5-5', 'effort': effort,
                    'status': status}  # fmt: skip

        def event(at, n, source, target):
            """A step event of history."""
            return {'at': f'2026-12-06T{at}:00Z', 'event': 'step', 'from': source, 'to': target, 'step': f'step{n}'}

        fresh = entry('request', 'fresh', 'doing', steps=[step(1, 'high', 'doing'), step(2, 'low', 'pending')])
        fresh['history'].append(event('09:30', 1, 'pending', 'doing'))
        busy = entry('request', 'busy', 'doing', steps=[step(1, 'medium', 'done'), step(2, 'high', 'doing'),
                                                       step(3, 'low', 'pending')])  # fmt: skip
        busy['history'] += [event('07:00', 1, 'pending', 'doing'), event('08:00', 1, 'doing', 'done'),
                            event('09:00', 2, 'pending', 'doing')]  # fmt: skip
        self.put(fresh, busy, entry('request', 'empty', 'to-do'))
        out = self.ok('progress', 'fresh')
        self.assertIn('step1  doing  high  claude-opus-5-5  30m so far', out)
        self.assertIn('step2  pending  low  claude-opus-5-5\n', out)
        self.assertIn('current: step1', out)
        self.assertIn('done: 0 of 4 effort units, 0%', out)
        self.assertIn('running: 30m', out)
        self.assertIn('forecast: no basis yet', out)
        out = self.ok('progress', 'busy')
        self.assertIn('step1  done  medium  claude-opus-5-5  1h00m', out)
        self.assertIn('step2  doing  high  claude-opus-5-5  1h00m so far', out)
        self.assertIn('current: step2', out)
        self.assertIn('done: 2 of 6 effort units, 33%', out)
        self.assertIn('running: 2h00m', out)
        self.assertIn('forecast: 2h00m for the 4 units left (30m per unit, from the 2 units done)', out)
        data = json.loads(self.ok('progress', 'busy', '--json'))
        self.assertEqual((data['percent'], data['runningSeconds'], data['forecastSeconds']), (33, 7200, 7200))
        out = self.ok('progress', 'empty')
        self.assertIn('steps: none in the index', out)
        self.assertIn('forecast: no basis yet', out)
        finished = entry('request', 'over', 'doing', steps=[step(1, 'low', 'done')])
        self.put(finished)
        self.assertIn('forecast: nothing left', self.ok('progress', 'over'))

    def test_progress_weighs_the_ladder(self):
        """xhigh and max weigh more than high, in the order of the ladder: a step the ladder raises never lowers the
        total (W-7)."""

        def steps(*efforts):
            """Steps pending at those efforts."""
            return [{'id': f'step{n}', 'profile': ['developer'], 'model': 'claude-opus-5-5', 'effort': effort,
                     'status': 'pending'} for n, effort in enumerate(efforts, 1)]  # fmt: skip

        self.assertEqual([ix.EFFORT_WEIGHT[e] for e in ('low', 'medium', 'high', 'xhigh', 'max')], [1, 2, 3, 4, 5])
        self.put(entry('request', 'r', 'doing', steps=steps('high', 'medium')))
        self.assertIn('done: 0 of 5 effort units', self.ok('progress', 'r'))
        self.ok('set', 'r', '--step', 'step1', 'effort=xhigh')
        out = self.ok('progress', 'r')
        self.assertIn('done: 0 of 6 effort units, 0% (weights low 1, medium 2, high 3, xhigh 4, max 5)', out)
        self.ok('set', 'r', '--step', 'step1', 'effort=max')
        self.assertEqual(json.loads(self.ok('progress', 'r', '--json'))['totalUnits'], 7)

    def test_no_index_at_the_data_root(self):
        """A data root with no index file at all (not migrated yet) is named as such by list, next, find and reached,
        never shown as an index with no request; exit 0, --json unchanged; one index file is an index (W-14)."""
        said = 'no index at maintainers/: none of requests/, plans/ or archive/ has its index.json yet'
        for argv in (('list',), ('next',), ('next', 'caw'), ('find', 'invoice'), ('reached', 'qa')):
            code, out, err = self.ix(*argv)
            self.assertEqual(code, 0, err)
            self.assertTrue(out.startswith(said), (argv, out))
            self.assertNotIn('none', out.replace('none of', ''), argv)
        self.assertEqual(json.loads(self.ok('list', '--json')), [])
        self.assertEqual(json.loads(self.ok('next', '--json')), [])
        self.put(entry('plan', 'p', 'planning'))
        self.assertEqual(self.ok('list', '--kind', 'request').strip(), 'items: none')
        self.assertEqual(self.ok('next').strip(), 'next: none (no request in to-do)')
        self.assertEqual(self.ok('reached', 'qa').strip(), 'requests in dev: none')


class Writes(Base):
    """add, set, move, drop, archive and the refusals (AC-2, AC-6)."""

    def test_add_in_place_and_by_file(self):
        """add creates the entry with its creation in history; --file moves the file; already; refusals."""
        self.write('maintainers/requests/to-do/invoice-export.md', '# r\n')
        out = self.ok('add', 'request', 'invoice-export.md', 'summary=Export invoices', 'ready=true', 'round=1',
                      'keywords=["csv"]', 'focus=null')  # fmt: skip
        self.assertEqual(
            out.strip(), 'added: request:invoice-export to-do maintainers/requests/to-do/invoice-export.md'
        )
        item = self.item('requests', 'invoice-export')
        self.assertEqual(item['history'], [{'at': NOW, 'event': 'status', 'from': None, 'to': 'to-do'}])
        self.assertEqual(
            (item['created'], item['since'], item['ready'], item['round']), ('2026-12-06',) * 2 + (True, 1)
        )
        self.assertNotIn('focus', item)
        self.assertIn('already', self.ok('add', 'request', 'invoice-export', 'summary=Export invoices'))
        code, _, err = self.ix('add', 'request', 'invoice-export', 'summary=Other')
        self.assertEqual(code, 1)
        self.assertIn('set changes it', err)
        draft = self.write('maintainers/drafts/plan.md', '# plan\n')
        self.ok('add', 'plan', 'plan:billing', '--file', str(draft), 'summary=Billing', 'request=invoice-export')
        self.assertFalse(draft.exists())
        self.assertTrue(self.exists('maintainers/plans/planning/billing.md'))
        self.assertTrue(self.exists('maintainers/plans/index.json'))

    def test_add_refusals(self):
        """Usage errors and refusals write nothing."""
        outside = self.write('elsewhere/x.md', '# x\n')
        self.write('maintainers/requests/to-do/kw.md', '# kw\n')
        link = self.root / 'link.md'
        link.symlink_to(outside)
        text = self.write('maintainers/drafts/x.txt', 'x')
        folder = self.root / 'drafts' / 'd.md'
        folder.mkdir(parents=True)
        cases = [
            (2, ['add', 'task', 'x']),
            (2, ['add', 'request', 'plan:x']),
            (2, ['add', 'request', 'x', 'request=y']),
            (1, ['add', 'request', 'x', 'summary=x']),
            (1, ['add', 'request', 'x', '--file', str(outside), 'summary=x']),
            (1, ['add', 'request', 'x', '--file', str(link), 'summary=x']),
            (1, ['add', 'request', 'x', '--file', str(text), 'summary=x']),
            (1, ['add', 'request', 'x', '--file', str(folder), 'summary=x']),
            (1, ['add', 'request', 'x', '--file', str(self.root / 'drafts' / 'none.md'), 'summary=x']),
            (1, ['add', 'request', 'kw', 'summary=x', 'keywords=' + json.dumps([str(n) for n in range(11)])]),
            (1, ['add', 'request', 'kw']),
        ]
        for code, argv in cases:
            got, out, err = self.ix(*argv)
            self.assertEqual(got, code, (argv, out, err))
        self.assertIsNone(self.raw('requests'))
        code, _, err = self.ix('add', 'request', 'kw', 'summary=x', 'keywords=' + json.dumps(list('abcdefghijk')))
        self.assertIn('FAIL schema: ', err)
        self.assertIn('more than 10 items', err)
        self.write('maintainers/drafts/kw.md', '# again\n')
        code, _, err = self.ix('add', 'request', 'kw', '--file', str(self.root / 'drafts' / 'kw.md'), 'summary=x')
        self.assertEqual(code, 1)
        self.assertIn('exists already', err)

    def test_add_interrupted_before_the_file_moved(self):
        """The index written and the --file not moved: the same add moves it."""
        draft = self.write('maintainers/drafts/r.md', '# r\n')
        entry_ = entry('request', 'r', 'to-do', created='2026-12-06', since='2026-12-06')
        self.put(entry_, files=False)
        self.assertEqual(self.ix('add', 'request', 'r', 'summary=the r request')[0], 1)
        out = self.ok('add', 'request', 'r', '--file', str(draft), 'summary=the r request')
        self.assertIn('completed', out)
        self.assertTrue(self.exists('maintainers/requests/to-do/r.md'))
        self.assertEqual(len(self.item('requests', 'r')['history']), 1)
        self.assertIn('already', self.ok('add', 'request', 'r', '--file', str(draft)))

    def test_set(self):
        """Fields change, null removes; moved and fixed fields refused; the archive takes reason and by only."""
        self.put(entry('request', 'r', 'to-do', focus='caw'), entry('request', 's', 'to-do'))
        self.put(entry('plan', 'gone', 'dropped'))
        self.assertIn('set: request:r priority, focus', self.ok('set', 'r', 'priority=high', 'focus=null'))
        item = self.item('requests', 'r')
        self.assertEqual(item['priority'], 'high')
        self.assertNotIn('focus', item)
        self.assertIn('already', self.ok('set', 'r', 'priority=high'))
        for field in ('status=doing', 'path=x', 'since=2026-01-01', 'history=[]', 'kind=plan', 'name=x', 'created=x'):
            self.assertEqual(self.ix('set', 'r', field)[0], 1, field)
        self.assertEqual(self.ix('set', 'r', 'colour=red')[0], 2)
        self.assertEqual(self.ix('set', 'r', 'request=x')[0], 2)
        before = self.raw('requests')
        code, _, err = self.ix('set', 'r', 'after=[{"name": "nope"}]')
        self.assertEqual(code, 1)
        self.assertIn('FAIL reference: request:r: after request:nope not found', err)
        self.assertEqual(self.raw('requests'), before)
        self.ok('set', 'gone', 'reason=absorbed', 'by=gone')
        self.assertEqual(self.item('archive', 'gone')['reason'], 'absorbed')
        self.assertEqual(self.ix('set', 'gone', 'summary=x')[0], 2)

    def test_target(self):
        """target, on a request and on a plan: written by add and set, shown by show (--json too); any other value
        refused, writing nothing."""
        self.write('maintainers/requests/to-do/r.md', '# r\n')
        self.write('maintainers/plans/planning/p.md', '# p\n')
        self.ok('add', 'request', 'r', 'summary=the r request', 'target=product')
        self.ok('add', 'plan', 'p', 'summary=the p plan')
        self.assertEqual(self.item('requests', 'r')['target'], 'product')
        self.assertIn('set: request:r target', self.ok('set', 'request:r', 'target=both'))
        self.assertIn('set: plan:p target', self.ok('set', 'plan:p', 'target=maintenance'))
        self.assertEqual(json.loads(self.ok('show', 'request:r', '--json'))['item']['target'], 'both')
        self.assertEqual(json.loads(self.ok('show', 'plan:p', '--json'))['item']['target'], 'maintenance')
        self.assertIn('target: both\n', self.ok('show', 'request:r'))
        before = (self.raw('requests'), self.raw('plans'))
        for argv in (('set', 'request:r', 'target=other'), ('set', 'plan:p', 'target=Both'),
                     ('set', 'request:r', 'target=["both"]')):  # fmt: skip
            code, _, err = self.ix(*argv)
            self.assertEqual(code, 1, argv)
            self.assertIn('FAIL schema: ', err)
        self.write('maintainers/requests/to-do/s.md', '# s\n')
        code, _, err = self.ix('add', 'request', 's', 'summary=x', 'target=other')
        self.assertEqual(code, 1)
        self.assertIn('FAIL schema: ', err)
        self.assertEqual((self.raw('requests'), self.raw('plans')), before)
        self.assertIn('set: request:r target', self.ok('set', 'request:r', 'target=null'))
        self.assertNotIn('target', self.item('requests', 'r'))

    def test_set_steps(self):
        """--step changes status and effort, each change one history entry."""
        steps = [{'id': 'step1', 'profile': ['developer'], 'model': 'm', 'effort': 'medium', 'status': 'pending'}]
        self.put(entry('request', 'r', 'doing', steps=steps), content='## 11. Steps and effort\n### step1: it\n')
        self.put(entry('plan', 'p', 'planning'))
        out = self.ok('set', 'r', '--step', 'step1', 'status=doing', 'effort=high')
        self.assertIn('step1 status, step1 effort', out)
        history = self.item('requests', 'r')['history'][-2:]
        self.assertEqual(history, [
            {'at': NOW, 'event': 'step', 'from': 'pending', 'to': 'doing', 'step': 'step1'},
            {'at': NOW, 'event': 'effort', 'from': 'medium', 'to': 'high', 'step': 'step1'},
        ])  # fmt: skip
        self.assertIn('already', self.ok('set', 'r', '--step', 'step1', 'status=doing'))
        self.assertEqual(self.ix('set', 'r', '--step', 'step2', 'status=done')[0], 2)
        self.assertEqual(self.ix('set', 'r', '--step', 'step1', 'model=x')[0], 2)
        self.assertEqual(self.ix('set', 'p', '--step', 'step1', 'status=done')[0], 1)
        self.assertEqual(self.ix('set', 'r', '--step', 'step1', 'status=finished')[0], 1)

    def test_move_allowed(self):
        """The file in the folder of its status; path, since and one history entry follow (AC-2)."""
        self.put(entry('request', 'r', 'to-do', ready=True))
        out = self.ok('move', 'r', 'doing')
        self.assertEqual(out.strip(), 'moved: request:r to-do -> doing maintainers/requests/doing/r.md')
        item = self.item('requests', 'r')
        self.assertEqual((item['status'], item['path'], item['since']),
                         ('doing', 'maintainers/requests/doing/r.md', '2026-12-06'))  # fmt: skip
        self.assertEqual(item['history'][-1], {'at': NOW, 'event': 'status', 'from': 'to-do', 'to': 'doing'})
        self.assertTrue(self.exists('maintainers/requests/doing/r.md'))
        self.assertFalse(self.exists('maintainers/requests/to-do/r.md'))
        self.assertEqual(self.ok('move', 'r', 'doing').strip(),
                         'already: request:r doing maintainers/requests/doing/r.md')  # fmt: skip
        self.assertEqual(len(self.item('requests', 'r')['history']), 2)
        self.ok('move', 'r', 'to-do')
        self.ok('move', 'r', 'dev')
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_move_refused_writes_nothing(self):
        """A transition not allowed, a status of the archive, an ineligible start: refused, byte-identical."""
        self.put(
            entry('request', 'r', 'to-do'),
            entry('request', 'q', 'to-do', ready=True, after=[{'name': 'r', 'order': 'required'}]),
            entry('plan', 'p', 'planning'),
        )
        before = (self.raw('requests'), self.raw('plans'))
        cases = [
            (1, ['move', 'r', 'qa'], 'cannot go from to-do to qa; allowed: doing, dev, dropped'),
            (1, ['move', 'r', 'dropped'], 'use drop'),
            (1, ['move', 'r', 'archived'], 'use archive'),
            (2, ['move', 'r', 'done'], 'unknown status'),
            (1, ['move', 'r', 'doing'], 'ready is not true'),
            (1, ['move', 'q', 'doing'], 'required r is to-do'),
            (2, ['move', 'p', 'promoted'], '--request <request>'),
            (2, ['move', 'p', 'promoted', '--request', 'nope'], 'unknown request'),
            (2, ['move', 'r', 'dev', '--request', 'p'], '--request goes only'),
        ]
        for code, argv, text in cases:
            got, _out, err = self.ix(*argv)
            self.assertEqual(got, code, argv)
            self.assertIn(text, err, argv)
        self.assertEqual((self.raw('requests'), self.raw('plans')), before)
        self.assertTrue(self.exists('maintainers/requests/to-do/r.md'))

    def test_move_not_with_both_ways(self):
        """notWith refuses a start whichever side lists the other."""
        self.put(
            entry('request', 'busy', 'doing', notWith=['b']),
            entry('request', 'a', 'to-do', ready=True, notWith=['busy']),
            entry('request', 'b', 'to-do', ready=True),
            entry('request', 'c', 'to-do', ready=True),
        )
        for name in ('a', 'b'):
            code, _, err = self.ix('move', name, 'doing')
            self.assertEqual(code, 1)
            self.assertIn('notWith busy, which is doing', err)
        self.ok('move', 'c', 'doing')

    def test_move_start_anyway(self):
        """order-is-a-question AC-2: a start held only by the person's decision is refused without --start-anyway,
        naming the reasons and the option; with it the move is made and its status entry keeps what was accepted;
        a refusal stays a refusal; an eligible start records nothing; the option elsewhere is a usage error."""
        self.put(
            entry('request', 'b', 'doing'),
            entry('request', 'a', 'to-do', ready=True, after=[{'name': 'b', 'order': 'required'}]),
            entry('request', 'idea', 'to-do', after=[{'name': 'b', 'order': 'required'}]),
            entry('request', 'free', 'to-do', ready=True),
            entry('plan', 'p', 'planning'),
        )
        before = self.raw('requests')
        code, _out, err = self.ix('move', 'a', 'doing')
        self.assertEqual(code, 1, err)
        self.assertIn('required b is doing', err)
        self.assertIn('--start-anyway', err)
        self.assertEqual(self.raw('requests'), before)
        self.assertTrue(self.exists('maintainers/requests/to-do/a.md'))
        code, _out, err = self.ix('move', 'idea', 'doing', '--start-anyway')
        self.assertEqual(code, 1, err)
        self.assertIn('ready is not true', err)
        self.assertEqual(self.raw('requests'), before)
        for argv in (['move', 'a', 'dev', '--start-anyway'], ['move', 'p', 'promoted', '--start-anyway'],
                     ['move', 'b', 'to-do', '--start-anyway']):  # fmt: skip
            self.assertEqual(self.ix(*argv)[0], 2, argv)
        self.assertEqual(self.raw('requests'), before)
        out = self.ok('move', 'a', 'doing', '--start-anyway')
        self.assertEqual(out.splitlines(), [
            'moved: request:a to-do -> doing maintainers/requests/doing/a.md',
            'accepted: required b is doing',
        ])  # fmt: skip
        self.assertEqual(
            self.item('requests', 'a')['history'][-1],
            {'at': NOW, 'event': 'status', 'from': 'to-do', 'to': 'doing', 'accepted': ['required b is doing']},
        )
        self.assertTrue(self.exists('maintainers/requests/doing/a.md'))
        self.assertEqual(self.ok('move', 'a', 'doing', '--start-anyway').split()[0], 'already:')
        self.assertEqual(self.ok('move', 'free', 'doing', '--start-anyway').splitlines(),
                         ['moved: request:free to-do -> doing maintainers/requests/doing/free.md'])  # fmt: skip
        self.assertNotIn('accepted', self.item('requests', 'free')['history'][-1])
        self.assertEqual(self.ok('check').strip(), 'OK')
        self.assertIn(f'{NOW}  status  to-do -> doing  accepted: required b is doing', self.ok('history', 'a'))
        self.assertIn('\naccepted: required b is doing\n', self.ok('show', 'a'))
        self.assertNotIn('accepted:', self.ok('show', 'free'))
        self.assertIn('current:', self.ok('progress', 'a'))

    def test_move_plan_promoted(self):
        """planning -> promoted stores the request."""
        self.put(entry('plan', 'p', 'planning'), entry('request', 'r', 'to-do'))
        self.ok('move', 'p', 'promoted', '--request', 'request:r')
        self.assertEqual(self.item('plans', 'p')['request'], 'r')

    def test_move_interrupted_both_orders(self):
        """The index written and the file not moved, and the other way: the same move completes (AC-6)."""
        self.put(entry('request', 'r', 'dev'))
        (self.root / 'requests' / 'qa').mkdir()
        os.rename(self.root / 'requests' / 'dev' / 'r.md', self.root / 'requests' / 'qa' / 'r.md')
        out = self.ok('move', 'r', 'qa')
        self.assertIn('moved: request:r dev -> qa', out)
        self.assertEqual([h['to'] for h in self.item('requests', 'r')['history']].count('qa'), 1)
        self.put(entry('request', 's', 'qa'), files=False)
        self.write('maintainers/requests/dev/s.md', '# s\n')
        self.assertIn('completed: request:s file moved', self.ok('move', 's', 'qa'))
        self.assertTrue(self.exists('maintainers/requests/qa/s.md'))
        self.assertEqual(len(self.item('requests', 's')['history']), 3)
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_move_file_problems(self):
        """Both files, no file, an archived item."""
        self.put(entry('request', 'r', 'to-do'))
        self.write('maintainers/requests/dev/r.md', '# r\n')
        self.assertIn('both', self.ix('move', 'r', 'dev')[2])
        os.remove(self.base / 'maintainers/requests/dev/r.md')
        os.remove(self.base / 'maintainers/requests/to-do/r.md')
        self.assertIn('no file', self.ix('move', 'r', 'dev')[2])
        self.put(entry('request', 's', 'dev'), files=False)
        self.assertIn('nor one other file', self.ix('move', 's', 'dev')[2])
        self.put(entry('request', 'old', 'archived'))
        self.assertIn('in the archive', self.ix('move', 'old', 'dev')[2])
        self.put(entry('request', 'two', 'to-do'))
        self.put(entry('request', 'two', 'to-do'), files=False)
        self.assertIn('2 entries', self.ix('move', 'two', 'dev')[2])
        self.assertIn('2 entries', self.ix('set', 'two', 'ready=true')[2])

    def test_compare_and_swap(self):
        """An index changed by another session between the read and the write: refused, nothing written."""
        self.put(entry('request', 'r', 'to-do'))
        real = ix.check_state
        calls = []

        def meddle(ctx, state, files):
            """Changes the index on disk once, as another session would, while the write is checked."""
            if not calls:
                calls.append(1)
                self.put(entry('request', 'other', 'to-do'))
            return real(ctx, state, files)

        with mock.patch.object(ix, 'check_state', meddle):
            code, _, err = self.ix('move', 'r', 'dev')
        self.assertEqual(code, 1)
        self.assertIn('changed since it was read', err)
        self.assertEqual(self.item('requests', 'r')['status'], 'to-do')
        self.assertTrue(self.exists('maintainers/requests/to-do/r.md'))
        col = ix.read_collection(self.ctx(), 'requests')
        self.write('maintainers/requests/index.json', '{}\n')
        with self.assertRaisesRegex(ix.Refused, 'changed since it was read'):
            ix.write_index(self.ctx(), col, [])

    def ctx(self):
        """A context of the data root."""
        return ix.Context(str(self.root), {}, NOW, ix.load_schema())

    def test_drop(self):
        """to-do to archive/dropped/ with reason and by; the references are printed and moved to by."""
        self.put(
            entry('request', 'old', 'to-do'),
            entry('request', 'new', 'to-do', after=[{'name': 'old'}]),
            entry(
                'request',
                'x',
                'to-do',
                after=[{'name': 'old', 'order': 'required'}, {'name': 'new'}],
                notWith=['old', 'new'],
            ),  # fmt: skip
            entry('request', 'y', 'to-do', notWith=['old']),
            entry('plan', 'p', 'planning', request='old'),
        )
        out = self.ok('drop', 'old', '--reason', 'absorbed', '--by', 'new')
        self.assertIn('dropped: request:old to-do -> dropped maintainers/archive/dropped/old.md', out)
        self.assertIn('referenced by: request:x (after), now new', out)
        self.assertIn('referenced by: plan:p (request)', out)
        gone = self.item('archive', 'old')
        self.assertEqual((gone['status'], gone['reason'], gone['by']), ('dropped', 'absorbed', 'new'))
        self.assertEqual(gone['history'][-1], {'at': NOW, 'event': 'status', 'from': 'to-do', 'to': 'dropped'})
        self.assertNotIn('old', [i['name'] for i in self.index('requests')])
        self.assertEqual(self.item('requests', 'x')['after'], [{'name': 'new', 'order': 'required'}])
        self.assertEqual(self.item('requests', 'x')['notWith'], ['new'])
        self.assertEqual(self.item('requests', 'new')['after'], [])
        self.assertEqual(self.item('requests', 'y')['notWith'], ['new'])
        self.assertTrue(self.exists('maintainers/archive/dropped/old.md'))
        self.assertIn('already', self.ok('drop', 'old'))
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_drop_then_reason_and_by_in_a_write_of_their_own(self):
        """drop alone moves; set reason= by= on the dropped request then moves the references (part 2 BR-6, AC-5)."""
        self.put(
            entry('request', 'old', 'to-do'),
            entry('request', 'new', 'to-do'),
            entry('request', 'x', 'to-do', after=[{'name': 'old', 'order': 'required'}], notWith=['old']),
            entry('plan', 'gone', 'dropped'),
        )
        out = self.ok('drop', 'old')
        self.assertIn('referenced by: request:x (after)\n', out)
        self.assertEqual(self.item('requests', 'x')['after'], [{'name': 'old', 'order': 'required'}])
        requests = self.raw('requests')
        out = self.ok('set', 'old', 'reason=absorbed', 'by=new.md')
        self.assertIn('set: request:old reason, by', out)
        self.assertIn('referenced by: request:x (after), now new', out)
        self.assertIn('referenced by: request:x (notWith), now new', out)
        self.assertEqual(self.item('archive', 'old')['by'], 'new')
        self.assertEqual(self.item('requests', 'x')['after'], [{'name': 'new', 'order': 'required'}])
        self.assertEqual(self.item('requests', 'x')['notWith'], ['new'])
        self.assertNotEqual(self.raw('requests'), requests)
        self.assertIn('already', self.ok('set', 'old', 'by=new'))
        self.assertEqual(self.ix('set', 'old', 'by=nope')[0], 2)
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_drop_refusals(self):
        """Not to-do or planning, an archived item, a wrong --by, no file."""
        self.put(entry('request', 'd', 'dev'), entry('request', 'old', 'archived'), entry('plan', 'p', 'promoted'))
        self.put(entry('request', 'r', 'to-do'))
        self.assertIn('only a request in to-do', self.ix('drop', 'd')[2])
        self.assertIn('only a request in to-do', self.ix('drop', 'p')[2])
        self.assertIn('archived in the archive', self.ix('drop', 'old')[2])
        self.assertEqual(self.ix('drop', 'r', '--by', 'r')[0], 2)
        self.assertEqual(self.ix('drop', 'r', '--by', 'plan:p')[0], 2)
        self.write('maintainers/archive/dropped/r.md', '# r\n')
        self.assertIn('both', self.ix('drop', 'r')[2])
        os.remove(self.base / 'maintainers/archive/dropped/r.md')
        os.remove(self.base / 'maintainers/requests/to-do/r.md')
        self.assertIn('no file', self.ix('drop', 'r')[2])

    def test_drop_plan_and_interrupted(self):
        """A plan in planning drops; an entry in both indexes and a file left behind complete (AC-6)."""
        self.put(entry('plan', 'p', 'planning'))
        self.ok('drop', 'plan:p', '--reason', 'old')
        self.put(entry('request', 'r', 'to-do'))
        self.put(entry('request', 'r', 'dropped'), files=False)
        out = self.ok('drop', 'r')
        self.assertIn('completed', out)
        self.assertNotIn('r', [i['name'] for i in self.index('requests')])
        self.assertTrue(self.exists('maintainers/archive/dropped/r.md'))
        self.assertEqual(len(self.item('archive', 'r')['history']), 2)
        self.put(entry('request', 's', 'dropped'), files=False)
        self.write('maintainers/requests/to-do/s.md', '# s\n')
        self.assertIn('completed', self.ok('drop', 's'))
        self.assertTrue(self.exists('maintainers/archive/dropped/s.md'))
        self.assertFalse(self.exists('maintainers/requests/to-do/s.md'))
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_archive(self):
        """main and promoted older than N days; --plans, --requests, --days; nothing to archive."""
        self.put(
            entry('request', 'old', 'main', since='2026-11-20'),
            entry('request', 'new', 'main', since='2026-12-01'),
            entry('request', 'dev', 'dev', since='2026-01-01'),
            entry('plan', 'p-old', 'promoted', since='2026-11-01'),
            entry('plan', 'p-bad', 'promoted', since='later'),
        )
        before = self.raw('requests')
        self.assertEqual(self.ix('archive', '--plans', '--requests')[0], 2)
        self.assertEqual(self.ix('archive', '--days', 'x')[0], 2)
        self.assertEqual(self.raw('requests'), before)
        out = self.ok('archive', '--requests')
        self.assertEqual(out.strip(), 'archived: request:old maintainers/archive/requests/old.md')
        self.assertTrue(self.exists('maintainers/archive/requests/old.md'))
        self.assertEqual(self.item('archive', 'old')['history'][-1]['to'], 'archived')
        self.assertIn('archived: plan:p-old maintainers/archive/plans/p-old.md', self.ok('archive', '--plans'))
        self.assertEqual(self.ok('archive').strip(), 'nothing to archive')
        self.assertIn('request:new', self.ok('archive', '--days', '4'))
        archive = self.raw('archive')
        self.assertEqual(self.ok('archive', '--days', '0').strip(), 'nothing to archive')
        self.assertEqual(self.raw('archive'), archive)

    def test_archive_interrupted(self):
        """An entry in both indexes, and an archived entry whose file did not move, complete."""
        self.put(entry('request', 'a', 'main', since='2026-11-01'))
        self.put(entry('request', 'a', 'archived'), files=False)
        self.put(entry('plan', 'b', 'archived'), files=False)
        self.write('maintainers/plans/promoted/b.md', '# b\n')
        out = self.ok('archive')
        self.assertIn('archived: request:a', out)
        self.assertIn('archived: plan:b', out)
        self.assertEqual(self.index('requests'), [])
        self.assertTrue(self.exists('maintainers/archive/requests/a.md'))
        self.assertTrue(self.exists('maintainers/archive/plans/b.md'))
        self.assertEqual(len(self.item('archive', 'a')['history']), 5)
        self.assertEqual(self.ok('check').strip(), 'OK')


class MultiStep(Base):
    """multi-step-requests: the base and sha of a step, its summary, the next step, the steps changed while a request
    runs, their reset, the repair of a request in dev and the list of the repairs."""

    def running(self, *statuses, status='doing', name='r', text=None, **fields):
        """A request in status with steps in those statuses and its file; returns its entry."""
        item = entry('request', name, status, steps=steps_of(*statuses), **fields)
        self.put(item, content=text if text is not None else request_text(len(statuses)))
        return item

    def step(self, number, name='r', status='doing'):
        """One step of the entry of a request."""
        coll = ix.collection_of('request', status)
        return self.item(coll, name)['steps'][number - 1]

    def test_base_and_sha_of_a_step(self):
        """BR-2: a step of a request with several steps goes to doing with its base and to done with its sha, set with
        no history entry; base and sha alone change too; a value that is not a list of {name, sha} is refused."""
        self.running('pending', 'pending')
        before = self.raw('requests')
        code, _out, err = self.ix('set', 'r', '--step', 'step1', 'status=doing')
        self.assertEqual(code, 1, err)
        self.assertIn('step1 goes to doing with its base', err)
        self.assertEqual(self.raw('requests'), before)
        out = self.ok('set', 'r', '--step', 'step1', 'status=doing', f'base={BASE_SHA}')
        self.assertIn('set: request:r step1 base, step1 status', out)
        self.assertEqual(self.step(1)['base'], json.loads(BASE_SHA))
        self.assertEqual(self.item('requests', 'r')['history'][-1],
                         {'at': NOW, 'event': 'step', 'from': 'pending', 'to': 'doing', 'step': 'step1'})  # fmt: skip
        count = len(self.item('requests', 'r')['history'])
        self.ok('set', 'r', '--step', 'step1', f'sha={DONE_SHA}')
        self.assertEqual(self.step(1)['sha'], json.loads(DONE_SHA))
        self.assertEqual(len(self.item('requests', 'r')['history']), count)
        self.assertEqual(list(self.step(1)), ['id', 'profile', 'model', 'effort', 'status', 'base', 'sha'])
        code, _out, err = self.ix('set', 'r', '--step', 'step2', 'base="abc"')
        self.assertEqual(code, 1, err)
        self.assertIn('the result would fail check', err)
        code, _out, err = self.ix('set', 'r', '--step', 'step2', 'base=[{"name": "billing-api", "sha": "nope"}]')
        self.assertEqual(code, 1, err)
        self.ok('set', 'r', '--step', 'step1', 'base=null')
        self.assertNotIn('base', self.step(1))
        self.assertEqual(self.ix('set', 'r', '--step', 'step1', 'model=x')[0], 2)
        self.assertIn('OK', self.ok('check'))

    def test_a_step_is_done_with_its_summary(self):
        """BR-5 and AC-6: done needs the section "## Stopped — <step id> — <yyyy-mm-dd>" of that step in the request's
        file; the older forms, another step's or a date that is not one do not count; then show and progress name the
        next step not done."""
        self.running('doing', 'pending', 'pending')
        self.ok('set', 'r', '--step', 'step1', f'base={BASE_SHA}')
        before = self.raw('requests')
        code, _out, err = self.ix('set', 'r', '--step', 'step1', 'status=done')
        self.assertEqual(code, 1, err)
        self.assertIn('step1 goes to done with its sha', err)
        texts = [
            request_text(3) + '## Stopped\n\nx\n',
            request_text(3) + f'## Stopped {EM} 2026-12-06\n\nx\n',
            request_text(3, ('step2', '2026-12-06')),
            request_text(3, ('step1', '2026-13-40')),
            request_text(3) + '## Stopped - step1 - 2026-12-06\n',
            request_text(3) + f'### Stopped {EM} step1 {EM} 2026-12-06\n',
        ]
        for text in texts:
            with self.subTest(text=text[-60:]):
                self.write('maintainers/requests/doing/r.md', text)
                code, _out, err = self.ix('set', 'r', '--step', 'step1', 'status=done', f'sha={DONE_SHA}')
                self.assertEqual(code, 1, err)
                self.assertIn(f'a section "## Stopped {EM} step1 {EM} <yyyy-mm-dd>" of maintainers/requests/doing/r.md',
                              err)  # fmt: skip
                self.assertEqual(self.raw('requests'), before)
        self.write('maintainers/requests/doing/r.md', request_text(3, ('step1', '2026-12-06')))
        self.ok('set', 'r', '--step', 'step1', 'status=done', f'sha={DONE_SHA}')
        self.assertEqual(self.step(1)['status'], 'done')
        self.assertIn('next: step2\n', self.ok('show', 'r'))
        self.assertEqual(json.loads(self.ok('show', 'r', '--json'))['next'], 'step2')
        out = self.ok('progress', 'r')
        self.assertIn('current: step2\nnext: step2\n', out)
        self.assertEqual(json.loads(self.ok('progress', 'r', '--json'))['next'], 'step2')
        self.assertIn('OK', self.ok('check'))
        done = self.raw('requests')
        for pair in ('sha=null', f'sha={BASE_SHA}', 'sha=[]', 'base=null', f'base={DONE_SHA}'):
            with self.subTest(pair=pair):
                code, _out, err = self.ix('set', 'r', '--step', 'step1', pair)
                self.assertEqual(code, 1, err)
                self.assertIn(f'step1 is done: its {pair.split("=")[0]} never changes', err)
                self.assertEqual(self.raw('requests'), done)
        code, _out, err = self.ix('set', 'r', '--step', 'step1', 'status=pending', 'sha=null')
        self.assertEqual(code, 1, err)
        self.assertEqual(self.raw('requests'), done)

    def test_next_step(self):
        """The next step is the first one not done, computed: a step pending before one doing is next; every step
        done: none; no steps: no next line in show, null in --json; a plan has no next."""
        self.running('done', 'pending', 'doing', name='a')
        self.running('done', 'done', name='b')
        self.put(entry('request', 'c', 'to-do'), entry('plan', 'p', 'planning'))
        self.assertIn('next: step2\n', self.ok('show', 'a'))
        out = self.ok('progress', 'a')
        self.assertIn('current: step3\nnext: step2\n', out)
        self.assertIn('next: none (every step done)\n', self.ok('show', 'b'))
        self.assertIn('next: none (every step done)\n', self.ok('progress', 'b'))
        self.assertIsNone(json.loads(self.ok('show', 'b', '--json'))['next'])
        self.assertNotIn('next:', self.ok('show', 'c'))
        self.assertNotIn('next:', self.ok('progress', 'c'))
        self.assertIsNone(json.loads(self.ok('show', 'c', '--json'))['next'])
        self.assertNotIn('next', json.loads(self.ok('show', 'p', '--json')))
        self.assertNotIn('next', self.index('requests')[0])

    def test_one_step_or_none_as_before(self):
        """AC-9: a request with one step needs no base, no sha and no summary; set steps= on a request in to-do adds no
        history entry, as before."""
        self.running('pending', text='## 11. Steps and effort\n### step1: it\n')
        self.ok('set', 'r', '--step', 'step1', 'status=doing')
        self.ok('set', 'r', '--step', 'step1', 'status=done')
        self.assertEqual(self.step(1)['status'], 'done')
        self.assertNotIn('base', self.step(1))
        self.put(entry('request', 't', 'to-do'), content=request_text(2))
        history = self.item('requests', 't')['history']
        self.ok('set', 't', f'steps={json.dumps(steps_of("pending", "pending"))}')
        self.assertEqual(self.item('requests', 't')['history'], history)
        self.ok('set', 't', f'steps={json.dumps(steps_of("done", "doing"))}')
        self.ok('set', 'r', '--step', 'step1', f'sha={DONE_SHA}')
        self.ok('set', 'r', '--step', 'step1', 'sha=null')
        self.running('pending', name='o', text='## 11. Steps and effort\n### step1: it\n')
        self.ok('set', 'o', f'steps={json.dumps(steps_of("done"))}')
        self.assertEqual(self.step(1, name='o')['status'], 'done')
        self.put(entry('request', 'n', 'doing'), content='## 11. Steps and effort\n### step1: it\n')
        self.ok('set', 'n', f'steps={json.dumps(steps_of("doing"))}')

    def test_set_resolves_a_request_by_its_step_fields(self):
        """A plan and a request of the same name: set --step and set of fields only a request has resolve the request;
        a field both have still needs the kind."""
        self.running('pending', name='billing', text='## 11. Steps and effort\n### step1: it\n')
        self.put(entry('plan', 'billing', 'planning'))
        self.assertIn('set: request:billing step1 status', self.ok('set', 'billing', '--step', 'step1', 'status=doing'))
        self.ok('set', 'billing', 'ready=true')
        self.assertTrue(self.item('requests', 'billing')['ready'])
        code, _out, err = self.ix('set', 'billing', 'summary=x')
        self.assertEqual(code, 2)
        self.assertIn('say plan:billing or request:billing', err)
        self.assertEqual(self.ix('set', 'nope', '--step', 'step1', 'status=done')[0], 2)

    def test_steps_change_while_running(self):
        """BR-8 and AC-10: a running request with no steps gains them, one history entry steps (from null); a step
        splits in two, one entry of the ids before and after; the fields of a step not done change with no entry; a
        step done that changes or leaves is refused, writing nothing."""
        self.put(entry('request', 'r', 'doing'), content='# r\n')
        self.write('maintainers/requests/doing/r.md', request_text(2))
        self.ok('set', 'r', f'steps={json.dumps(steps_of("pending", "pending"))}')
        self.assertEqual(self.item('requests', 'r')['history'][-1],
                         {'at': NOW, 'event': 'steps', 'from': None, 'to': 'step1,step2'})  # fmt: skip
        self.assertIn('OK', self.ok('check'))
        done = steps_of('done', 'pending')
        done[0].update(base=json.loads(BASE_SHA), sha=json.loads(DONE_SHA))
        pending = self.raw('requests')
        for new, why in (
            (done, 'step1 (from pending to done)'),
            (steps_of('pending', 'doing'), 'step2 (from pending to doing)'),
            (steps_of('pending', 'pending', 'done'), 'step3 (a new step, done and not pending)'),
            ([*steps_of('pending', 'pending'), steps_of('pending', 'pending', 'doing')[2]], 'step3 (a new step, doing'),
        ):
            with self.subTest(why=why):
                code, _out, err = self.ix('set', 'r', f'steps={json.dumps(new)}')
                self.assertEqual(code, 1, err)
                self.assertIn(f'steps= changes the status of {why}', err)
                self.assertEqual(self.raw('requests'), pending)
        self.ok('set', 'r', '--step', 'step1', 'status=doing', f'base={BASE_SHA}')
        self.write('maintainers/requests/doing/r.md', request_text(2, ('step1', '2026-12-06')))
        self.ok('set', 'r', '--step', 'step1', 'status=done', f'sha={DONE_SHA}')
        self.assertEqual(self.item('requests', 'r')['steps'], done)
        before = self.raw('requests')
        for new, why in (
            ([{**done[0], 'effort': 'high'}, done[1]], 'changes step1'),
            ([{**done[0], 'sha': json.loads(BASE_SHA)}, done[1]], 'changes step1'),
            (done[1:], 'removes step1'),
            (None, 'removes step1'),
        ):
            with self.subTest(why=why):
                code, _out, err = self.ix('set', 'r', f'steps={json.dumps(new)}')
                self.assertEqual(code, 1, err)
                self.assertIn(f'the new steps {why}, a step done', err)
                self.assertEqual(self.raw('requests'), before)
        count = len(self.item('requests', 'r')['history'])
        self.ok('set', 'r', f'steps={json.dumps([done[0], {**done[1], "effort": "high"}])}')
        self.assertEqual(len(self.item('requests', 'r')['history']), count)
        self.write('maintainers/requests/doing/r.md', request_text(3, ('step1', '2026-12-06')))
        split = [done[0], {**done[1], 'effort': 'high'}, steps_of('pending', 'pending', 'pending')[2]]
        self.ok('set', 'r', f'steps={json.dumps(split)}')
        self.assertEqual(self.item('requests', 'r')['history'][-1],
                         {'at': NOW, 'event': 'steps', 'from': 'step1,step2', 'to': 'step1,step2,step3'})  # fmt: skip
        self.assertEqual(ix.history_line(self.item('requests', 'r')['history'][-1]),
                         f'{NOW}  steps  step1,step2 -> step1,step2,step3')  # fmt: skip
        self.assertIn('OK', self.ok('check'))

    def test_repair(self):
        """BR-10 and AC-12: a request in dev with a step not done comes back to doing, the reason in its status entry
        and check content; every step done, no reason, another status or another target: refused."""
        self.running('done', 'done', 'pending', 'pending', status='dev', name='r')
        self.running('done', 'done', status='dev', name='all')
        self.running('done', 'pending', status='qa', name='q')
        self.running('pending', 'pending', status='to-do', name='t', ready=True)
        self.put(entry('plan', 'p', 'planning'))
        before = self.raw('requests')
        for argv, code, text in (
            (('move', 'r', 'doing'), 1, 'cannot go from dev to doing'),
            (('move', 'r', 'doing', '--repair'), 2, '--repair needs --reason'),
            (('move', 'r', 'doing', '--repair', '--reason', '  '), 2, '--repair needs --reason'),
            (('move', 'r', 'doing', '--reason', 'x'), 2, '--reason goes only with --repair'),
            (('move', 'r', 'qa', '--repair', '--reason', 'x'), 2, '--repair brings a request back to doing only'),
            (('move', 'p', 'promoted', '--repair', '--reason', 'x'), 2, '--repair brings a request back'),
            (('move', 'all', 'doing', '--repair', '--reason', 'x'), 1, 'every step is done'),
            (('move', 'q', 'doing', '--repair', '--reason', 'x'), 1, 'is qa: --repair brings back to doing a request'),
            (('move', 't', 'doing', '--repair', '--reason', 'x'), 1, 'is to-do: --repair'),
        ):
            with self.subTest(argv=argv):
                got, _out, err = self.ix(*argv)
                self.assertEqual(got, code, err)
                self.assertIn(text, err)
                self.assertEqual(self.raw('requests'), before)
        out = self.ok('move', 'r', 'doing', '--repair', '--reason', 'merged after step2 by mistake')
        self.assertIn('moved: request:r dev -> doing maintainers/requests/doing/r.md (repair; pending: step3, step4)',
                      out)  # fmt: skip
        item = self.item('requests', 'r')
        self.assertEqual(item['history'][-1], {'at': NOW, 'event': 'status', 'from': 'dev', 'to': 'doing',
                                               'reason': 'merged after step2 by mistake'})  # fmt: skip
        self.assertEqual(list(item['history'][-1]), ['at', 'event', 'from', 'to', 'reason'])
        self.assertTrue(self.exists('maintainers/requests/doing/r.md'))
        self.assertIn('OK', self.ok('check'))
        self.assertIn('already: request:r doing', self.ok('move', 'r', 'doing', '--repair', '--reason', 'again'))
        self.assertIn('dev -> doing  (reason: merged after step2 by mistake)', self.ok('history', 'r'))

    def test_check_of_a_repair(self):
        """check: a repair's status entry is an allowed transition; a reason anywhere else is a schema failure, and
        dev -> doing with no reason is not allowed."""
        item = entry('request', 'r', 'dev', steps=steps_of('done', 'pending'))
        item.update(status='doing', path='maintainers/requests/doing/r.md')
        item['history'].append({'at': NOW, 'event': 'status', 'from': 'dev', 'to': 'doing', 'reason': 'x'})
        other = entry('request', 's', 'to-do')
        other['history'][-1]['reason'] = 'y'
        self.put(item, other, content=request_text(2))
        code, out, _err = self.ix('check')
        self.assertEqual(code, 1, out)
        self.assertNotIn('request:r', out)
        self.assertIn('request:s.history[0]: reason goes only with the status entry of a repair', out)
        del item['history'][-1]['reason']
        self.assertIn('request:r: dev -> doing is not an allowed transition',
                      '\n'.join(ix.fail_lines(ix.transition_failures([('requests', item)]))))  # fmt: skip

    def test_repairs(self):
        """BR-11 and AC-13: each request in dev with a step not done, its pending steps and the command of its
        repair, by name; --json; none; the command of another root."""
        self.assertIn('no index at maintainers/', self.ok('repairs'))
        self.running('done', 'done', status='dev', name='all')
        self.running('done', 'pending', status='qa', name='q')
        self.running('pending', 'doing', status='doing', name='d')
        self.put(entry('request', 'none', 'dev'))
        self.assertEqual(self.ok('repairs'), 'repairs: none\n')
        self.running('done', 'pending', 'pending', status='dev', name='b')
        self.running('pending', 'done', status='dev', name='a')
        self.assertEqual(self.ok('repairs'), (
            'request:a  dev  maintainers/requests/dev/a.md  pending: step1\n'
            '  repair: bash scripts/aiwp-cmds.sh index move a doing --repair --reason "<why>"\n'
            'request:b  dev  maintainers/requests/dev/b.md  pending: step2, step3\n'
            '  repair: bash scripts/aiwp-cmds.sh index move b doing --repair --reason "<why>"\n'
        ))  # fmt: skip
        rows = json.loads(self.ok('repairs', '--json'))
        self.assertEqual([(r['name'], r['pending']) for r in rows], [('a', ['step1']), ('b', ['step2', 'step3'])])
        code, out, _err = self.ix('--index-command', 'bash tests/caw-work.sh index', 'repairs')
        self.assertEqual(code, 0)
        self.assertIn('  repair: bash tests/caw-work.sh index move a doing --repair', out)
        self.assertEqual(self.ix('--index-command', 'a;b', 'repairs')[0], 2)

    def test_steps_left(self):
        """BR-1, AC-1, AC-2 and AC-9: steps-left refuses (exit 1) a request with more than one step and a step not
        done, naming the steps left and the next one; every step done, one step (done or not) or none: exit 0; --json
        with the same exit; read only."""
        self.running('done', 'done', 'pending', name='a')
        self.running('done', 'pending', 'doing', name='b')
        self.running('done', 'done', name='c')
        self.running('pending', name='d', text='## 11. Steps and effort\n### step1: it\n')
        self.put(entry('request', 'e', 'doing'), entry('plan', 'p', 'planning'))
        self.running('done', 'pending', status='dev', name='f')
        before = self.raw('requests')
        code, out, _err = self.ix('steps-left', 'a')
        self.assertEqual((code, out), (1, 'steps left: request:a: step3 pending (medium); next: step3 (medium)\n'))
        code, out, _err = self.ix('steps-left', 'b')
        self.assertEqual(code, 1)
        self.assertEqual(out, 'steps left: request:b: step2 pending (medium), step3 doing (medium); next: step2 '
                              '(medium)\n')  # fmt: skip
        self.assertEqual(self.ok('steps-left', 'c'), 'steps left: none: request:c (every step done)\n')
        self.assertEqual(self.ok('steps-left', 'd'), 'steps left: none: request:d (one step or none)\n')
        self.assertEqual(self.ok('steps-left', 'request:e'), 'steps left: none: request:e (one step or none)\n')
        self.assertEqual(self.ix('steps-left', 'f')[0], 1)
        code, out, _err = self.ix('steps-left', 'a', '--json')
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out), {'name': 'a', 'status': 'doing', 'multiStep': True,
                                           'left': [{'id': 'step3', 'status': 'pending', 'effort': 'medium'}],
                                           'next': 'step3'})  # fmt: skip
        self.assertEqual(json.loads(self.ok('steps-left', 'd', '--json'))['left'], [])
        self.assertEqual(self.ix('steps-left', 'p')[0], 2)
        self.assertEqual(self.ix('steps-left', 'nope')[0], 2)
        self.assertEqual(self.raw('requests'), before)

    def test_steps_reset_in_a_repository(self):
        """BR-8 and AC-10: a step done whose sha is not an ancestor of HEAD of the clone of its repository goes back
        to pending, its base and sha removed, one history entry; an ancestor, a step done with no sha and a repository
        not given stay; run again: already; refused with no --at or a path that is no repository."""
        git = shutil.which('git')
        if git is None:
            self.skipTest('no git')
        people = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
                  (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
        env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **people}
        clone = self.base / 'billing-api'

        def run(*args):
            """Runs git in the clone; returns its output."""
            done = subprocess.run([git, '-C', str(clone), *args], check=True, capture_output=True, env=env, text=True)
            return done.stdout.strip()

        clone.mkdir()
        run('init', '-q', '-b', 'developer')
        run('commit', '-q', '--allow-empty', '-m', 'base')
        kept = run('rev-parse', 'HEAD')
        run('switch', '-q', '-c', 'feat/old')
        run('commit', '-q', '--allow-empty', '-m', 'discarded')
        lost = run('rev-parse', 'HEAD')
        run('switch', '-q', 'developer')
        steps = steps_of('done', 'done', 'done', 'done', 'pending')
        steps[0].update(base=[{'name': 'billing-api', 'sha': kept}], sha=[{'name': 'billing-api', 'sha': kept}])
        steps[1].update(base=[{'name': 'billing-api', 'sha': kept}], sha=[{'name': 'billing-api', 'sha': lost}])
        steps[3]['sha'] = [{'name': 'acme-web', 'sha': lost}]
        self.put(entry('request', 'r', 'doing', steps=steps), content=request_text(5))
        self.assertEqual(self.ix('steps-reset', 'r')[0], 2)
        self.assertEqual(self.ix('steps-reset', 'r', '--at', 'billing-api')[0], 2)
        code, _out, err = self.ix('steps-reset', 'r', '--at', f'billing-api={self.base / "nowhere"}')
        self.assertEqual(code, 1, err)
        self.assertIn('not a git repository', err)
        with mock.patch.dict(os.environ, env):
            out = self.ok('steps-reset', 'request:r', '--at', f'billing-api={clone}')
        self.assertEqual(out, f'reset: request:r step2 done -> pending: billing-api {lost[:12]} not in the work '
                              'branch\n')  # fmt: skip
        got = self.item('requests', 'r')['steps']
        self.assertEqual([s['status'] for s in got], ['done', 'pending', 'done', 'done', 'pending'])
        self.assertEqual(got[1], steps_of('pending')[0] | {'id': 'step2'})
        self.assertEqual(got[0], steps[0])
        self.assertEqual(self.item('requests', 'r')['history'][-1],
                         {'at': NOW, 'event': 'step', 'from': 'done', 'to': 'pending', 'step': 'step2'})  # fmt: skip
        with mock.patch.dict(os.environ, env):
            self.assertEqual(self.ok('steps-reset', 'r', '--at', f'billing-api={clone}'),
                             'already: no step to reset\n')  # fmt: skip
        self.assertIn('OK', self.ok('check'))


class TwoIndexes(Base):
    """The compare and swap of a write that changes two indexes at once (W-13): another writer changes the one not
    written yet; the write is refused and the one written is put back, so neither is half written."""

    def fixture(self):
        """A request in to-do referenced by another, and its substitute: drop --by writes requests and archive."""
        self.put(
            entry('request', 'old', 'to-do'),
            entry('request', 'new', 'to-do'),
            entry('request', 'x', 'to-do', after=[{'name': 'old', 'order': 'required'}]),
        )
        return {coll: self.raw(coll) for coll in ix.COLLECTIONS}

    def meddle(self, again=False):
        """write_index that, after its first real write, lets another session change the other index of the
        operation (a request added to requests, a dropped plan to the archive); again: the one written changes too."""
        real = ix.write_index
        written = []

        def write(ctx, col, items):
            """The real write, then the other session's change, once."""
            done = real(ctx, col, items)
            if not written:
                written.append(os.path.basename(os.path.dirname(col['file'])))
                if written[0] == 'archive':
                    self.put(entry('request', 'other', 'to-do'))
                else:
                    self.put(entry('plan', 'gone', 'dropped'))
                if again:
                    self.put(entry('plan', 'gone-too', 'dropped') if written[0] == 'archive'
                             else entry('request', 'other-too', 'to-do'))  # fmt: skip
            return done

        return mock.patch.object(ix, 'write_index', write), written

    def test_drop_by_refused_and_put_back(self):
        """drop --by: refused, the index written first restored, the file in place; run again, it completes."""
        before = self.fixture()
        patch, written = self.meddle()
        with patch:
            code, _out, err = self.ix('drop', 'old', '--reason', 'absorbed', '--by', 'new')
        self.assertEqual(code, 1, err)
        self.assertIn('changed since it was read', err)
        self.assertIn('nothing written', err)
        self.assertEqual(written, ['archive'])
        self.assertEqual(self.raw('archive'), before['archive'])
        self.assertEqual(self.item('requests', 'old')['status'], 'to-do')
        self.assertEqual(self.item('requests', 'x')['after'], [{'name': 'old', 'order': 'required'}])
        self.assertIn('other', [i['name'] for i in self.index('requests')])
        self.assertTrue(self.exists('maintainers/requests/to-do/old.md'))
        self.assertEqual(self.ok('check').strip(), 'OK')
        self.ok('drop', 'old', '--reason', 'absorbed', '--by', 'new')
        self.assertEqual(self.item('archive', 'old')['by'], 'new')
        self.assertEqual(self.item('requests', 'x')['after'], [{'name': 'new', 'order': 'required'}])
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_the_archive_is_written_first(self):
        """Put back impossible (the index written changed again): the archive was written first, so the entry is in
        both indexes, never in neither, and the same drop run again completes it."""
        self.fixture()
        patch, _written = self.meddle(again=True)
        with patch:
            code, _out, err = self.ix('drop', 'old', '--by', 'new')
        self.assertEqual(code, 1, err)
        self.assertIn('changed again since', err)
        self.assertEqual(self.item('archive', 'old')['status'], 'dropped')
        self.assertEqual(self.item('requests', 'old')['status'], 'to-do')
        self.ok('drop', 'old')
        self.assertNotIn('old', [i['name'] for i in self.index('requests')])
        self.assertTrue(self.exists('maintainers/archive/dropped/old.md'))
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_archive_refused_and_put_back(self):
        """archive writes the archive and requests: the same refusal, nothing left written."""
        self.put(entry('request', 'old', 'main', since='2026-11-01'))
        before = {coll: self.raw(coll) for coll in ix.COLLECTIONS}
        patch, _written = self.meddle()
        with patch:
            self.assertEqual(self.ix('archive')[0], 1)
        self.assertEqual(self.raw('archive'), before['archive'])
        self.assertEqual(self.item('requests', 'old')['status'], 'main')
        self.assertTrue(self.exists('maintainers/requests/main/old.md'))


class Links(Base):
    """add, move, drop and archive never follow a symbolic link: the item file or a folder below the data root
    (W-15); refused, nothing written."""

    def link(self, rel, target):
        """A symbolic link at rel (under the folder above the data root) to target."""
        path = self.base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
        return path

    def refused(self, *argv, link):
        """Runs a command that must be refused naming the link, writing no index."""
        before = {coll: self.raw(coll) for coll in ix.COLLECTIONS}
        code, out, err = self.ix(*argv)
        self.assertEqual(code, 1, out + err)
        self.assertIn(f'{link} is a symbolic link', err)
        self.assertEqual({coll: self.raw(coll) for coll in ix.COLLECTIONS}, before)

    def test_add(self):
        """The item file a link, its status folder a link, --file a link or through a folder link."""
        outside = self.write('elsewhere/r.md', '# r\n')
        self.link('maintainers/requests/to-do/r.md', outside)
        self.refused('add', 'request', 'r', link='maintainers/requests/to-do/r.md')
        self.write('maintainers/drafts/s.md', '# s\n')
        self.link('maintainers/inbox', self.root / 'drafts')
        self.refused('add', 'request', 's', '--file', str(self.root / 'inbox' / 's.md'),
                     link='maintainers/inbox')  # fmt: skip
        self.link('maintainers/drafts/t.md', self.root / 'drafts' / 's.md')
        self.assertIn('not a file inside', self.ix('add', 'request', 't', '--file', str(self.root / 'drafts/t.md'))[2])
        os.remove(self.root / 'requests/to-do/r.md')
        os.rmdir(self.root / 'requests/to-do')
        self.link('maintainers/requests/to-do', self.base / 'elsewhere')
        self.refused('add', 'request', 'r', link='maintainers/requests/to-do')
        self.assertTrue((self.base / 'elsewhere/r.md').is_file())
        self.assertTrue((self.root / 'drafts/s.md').is_file())

    def test_move(self):
        """The item file a link, or the folder of the target status a link out of the data root."""
        self.put(entry('request', 'r', 'to-do'), files=False)
        self.link('maintainers/requests/to-do/r.md', self.write('elsewhere/r.md', '# r\n'))
        self.refused('move', 'r', 'dev', link='maintainers/requests/to-do/r.md')
        self.assertTrue((self.root / 'requests/to-do/r.md').is_symlink())
        self.put(entry('request', 's', 'to-do'))
        (self.base / 'outside').mkdir()
        self.link('maintainers/requests/dev', self.base / 'outside')
        self.refused('move', 's', 'dev', link='maintainers/requests/dev')
        self.assertTrue(self.exists('maintainers/requests/to-do/s.md'))
        self.assertEqual(list((self.base / 'outside').iterdir()), [])
        self.put(entry('request', 'u', 'dev'), files=False)
        self.write('outside/u.md', '# u\n')
        self.refused('move', 'u', 'qa', link='maintainers/requests/dev')

    def test_drop_and_archive(self):
        """drop and archive refuse an item file that is a link, and a link in place of the archive's folder."""
        self.put(entry('request', 'd', 'to-do'), files=False)
        self.link('maintainers/requests/to-do/d.md', self.write('elsewhere/d.md', '# d\n'))
        self.refused('drop', 'd', link='maintainers/requests/to-do/d.md')
        self.put(entry('request', 'm', 'main', since='2026-11-01'), files=False)
        self.link('maintainers/requests/main/m.md', self.write('elsewhere/m.md', '# m\n'))
        self.refused('archive', link='maintainers/requests/main/m.md')
        os.remove(self.root / 'requests/main/m.md')
        self.write('maintainers/requests/main/m.md', '# m\n')
        (self.base / 'outside').mkdir()
        self.link('maintainers/archive', self.base / 'outside')
        self.refused('archive', link='maintainers/archive')
        self.assertTrue(self.exists('maintainers/requests/main/m.md'))


class Check(Base):
    """One hand-broken index per invariant (AC-3)."""

    def broken(self, fid, text=None):
        """Asserts check fails naming the invariant (and the text)."""
        code, out, _ = self.ix('check')
        self.assertEqual(code, 1, out)
        self.assertIn(f'FAIL {fid}: ', out)
        if text:
            self.assertIn(text, out)
        return out

    def test_ok(self):
        """A consistent root, a README at a collection root and an empty one pass."""
        self.assertEqual(self.ok('check').strip(), 'OK')
        self.write('maintainers/requests/README.md', '# r\n')
        steps = [{'id': 'step1', 'profile': ['qa', 'developer'], 'model': 'm', 'effort': 'max', 'status': 'done'}]
        self.put(entry('request', 'r', 'doing', steps=steps, repos=[{'name': 'billing-api', 'sha': 'abc1234'}]),
                 content='## 11. Steps and effort\n### step1: x\n')  # fmt: skip
        self.assertEqual(self.ok('check').strip(), 'OK')

    def test_entry_file(self):
        """An entry with no file."""
        self.put(entry('request', 'r', 'to-do'), files=False)
        self.broken('entry-file', 'request:r: no file maintainers/requests/to-do/r.md')

    def test_file_entry(self):
        """A file with no entry, in a status folder and in the archive."""
        self.write('maintainers/requests/doing/x.md', '# x\n')
        self.write('maintainers/archive/dropped/y.md', '# y\n')
        out = self.broken('file-entry', 'maintainers/requests/doing/x.md has no entry')
        self.assertIn('maintainers/archive/dropped/y.md has no entry', out)

    def test_folder_status(self):
        """A path that is not the folder of the status."""
        item = entry('request', 'r', 'dev')
        item['path'] = 'maintainers/requests/qa/r.md'
        self.put(item)
        self.broken('folder-status', 'path maintainers/requests/qa/r.md is not maintainers/requests/dev/r.md')

    def test_unique(self):
        """A name twice for a kind, across the collections, and a path twice."""
        self.put(entry('request', 'r', 'to-do'))
        self.put(entry('request', 'r', 'dropped'))
        self.broken('unique', 'request:r is in 2 entries (requests, archive)')
        self.tearDown()
        self.setUp()
        self.put(entry('request', 'r', 'dropped'), entry('plan', 'r', 'dropped'))
        self.broken('unique', 'maintainers/archive/dropped/r.md is the path of')

    def test_reference(self):
        """plan, request, after, notWith and by that resolve nowhere; an archived one resolves."""
        self.put(entry('request', 'arch', 'archived'))
        self.put(entry('request', 'r', 'to-do', plan='nope', after=[{'name': 'arch'}, {'name': 'x'}], notWith=['y']))
        self.put(entry('plan', 'p', 'planning', request='z'), entry('plan', 'g', 'dropped', by='w'))
        out = self.broken('reference')
        for text in ('plan plan:nope', 'after request:x', 'notWith request:y', 'request request:z', 'by plan:w'):
            self.assertIn(text, out)
        self.assertNotIn('arch not found', out)

    def test_schema(self):
        """A wrong field, an unknown one, a kind in the wrong index, a step on a status event, a bad index."""
        self.put(entry('request', 'r', 'to-do', priority='urgent', colour='red'))
        item = entry('request', 's', 'to-do')
        item['history'][0]['step'] = 'step1'
        self.put(item)
        out = self.broken('schema', '"urgent" is not one of "high", "medium", "low"')
        self.assertIn('colour is not a field here', out)
        self.assertIn('request:s.history[0]: step goes with the events step and effort only', out)
        data = json.loads(self.raw('requests'))
        data['items'].append({**entry('plan', 'p', 'planning')})
        data['items'].append({'name': 'nokind'})
        data['items'].append(7)
        data['extra'] = 1
        self.write('maintainers/requests/index.json', json.dumps(data))
        out = self.broken('schema', 'a plan in the requests index')
        self.assertIn('item 3: kind must be request or plan', out)
        self.assertIn('extra is not a field here', out)
        self.write('maintainers/plans/index.json', '{')
        self.assertIn('maintainers/plans/index.json: not valid JSON', self.broken('schema'))
        os.remove(self.root / 'plans' / 'index.json')
        os.symlink(self.root / 'requests' / 'index.json', self.root / 'plans' / 'index.json')
        self.assertIn('maintainers/plans/index.json: is a link', self.broken('schema'))

    def test_accepted_only_on_a_start(self):
        """order-is-a-question AC-3: accepted, a list of texts, on the status entry to-do -> doing passes; on another
        transition, another event, or empty or not texts, it fails."""
        good = entry('request', 'g', 'doing')
        good['history'][-1]['accepted'] = ['required b is doing']
        self.put(good)
        self.assertEqual(self.ok('check').strip(), 'OK')
        late = entry('request', 'l', 'dev')
        late['history'][-1]['accepted'] = ['required b is doing']
        empty = entry('request', 'e', 'doing')
        empty['history'][-1]['accepted'] = []
        blank = entry('request', 'k', 'doing')
        blank['history'][-1]['accepted'] = ['']
        self.put(late, empty, blank)
        out = self.broken('schema', 'request:l.history[1]: accepted goes only with the status change to-do -> doing')
        self.assertIn('request:e.history[1].accepted: fewer than 1 items', out)
        self.assertIn('request:k.history[1].accepted[0]', out)
        self.assertNotIn('request:g', out)

    def test_transition(self):
        """A last status event not allowed, one that does not reach the status, none at all."""
        item = entry('request', 'r', 'qa')
        item['history'] = item['history'][:1] + [{'at': NOW, 'event': 'status', 'from': 'to-do', 'to': 'qa'}]
        other = entry('request', 's', 'dev')
        other['history'] = other['history'][:1]
        self.put(item, other, entry('plan', 'p', 'planning', history=[]))
        out = self.broken('transition', 'request:r: to-do -> qa is not an allowed transition')
        self.assertIn('request:s: the last status event goes to to-do, status is dev', out)
        self.assertIn('plan:p: no status event in history', out)

    def test_cycle(self):
        """A cycle of required afters, named once; a suggested one is no cycle."""
        self.put(
            entry('request', 'a', 'to-do', after=[{'name': 'b', 'order': 'required'}]),
            entry('request', 'b', 'to-do', after=[{'name': 'c', 'order': 'required'}]),
            entry('request', 'c', 'to-do', after=[{'name': 'a', 'order': 'required'}]),
            entry('request', 'd', 'to-do', after=[{'name': 'e'}]),
            entry('request', 'e', 'to-do', after=[{'name': 'd'}]),
        )
        out = self.broken('cycle', 'required afters: a -> b -> c -> a')
        self.assertEqual(out.count('FAIL cycle'), 1)

    def test_steps(self):
        """The step ids of the file and of the index differ for a request not delivered; delivered: not checked."""
        steps = [{'id': 'step1', 'profile': ['developer'], 'model': 'm', 'effort': 'high', 'status': 'pending'}]
        self.put(entry('request', 'r', 'to-do', steps=steps), content='## 11. Steps and effort\n### step2: x\n')
        self.put(entry('request', 'd', 'dev', steps=steps))
        self.broken('steps', 'request:r: the file has step2, the index step1')
        self.write('maintainers/requests/to-do/r.md', '# no section\n')
        self.broken('steps', 'the file has no step, the index step1')


def moved(item, target, at='2026-12-06T10:00:00Z'):
    """A copy of an entry moved to the target status, as move writes it."""
    new = json.loads(json.dumps(item))
    new['history'].append({'at': at, 'event': 'status', 'from': item['status'], 'to': target})
    new['status'] = target
    new['path'] = f'maintainers/{ix.folder_of(item["kind"], target)}/{item["name"]}.md'
    new['since'] = at[:10]
    return new


def changed(item, **fields):
    """A copy of an entry with fields set (None removes one)."""
    new = json.loads(json.dumps(item))
    for key, value in fields.items():
        if value is None:
            new.pop(key, None)
        else:
            new[key] = value
    return new


def step_event(item, step, to, at='2026-12-06T09:00:00Z'):
    """A copy of a request with one step status change appended to its history, as set --step writes it."""
    new = json.loads(json.dumps(item))
    old = next(s for s in new['steps'] if s['id'] == step)
    new['history'].append({'at': at, 'event': 'step', 'from': old['status'], 'to': to, 'step': step})
    old['status'] = to
    return new


class MergeDriver(unittest.TestCase):
    """merge-driver: the three states of one index, in-process."""

    def setUp(self):
        """A folder for the three files."""
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        """Removes the folder."""
        self.tmp.cleanup()

    def merge(self, base, ours, theirs, rel='maintainers/requests/index.json'):
        """Writes the three states (a list of entries, or the text of the file), runs the driver; returns (exit code,
        the entries of ours after it, stderr, the text of ours)."""
        files = []
        for name, value in (('base', base), ('ours', ours), ('theirs', theirs)):
            path = self.dir / name
            path.write_text(value if isinstance(value, str) else ix.dump(value))
            files.append(str(path))
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = ix.main(['merge-driver', *files, rel])
        text = Path(files[1]).read_text()
        try:
            items = json.loads(text)['items']
        except (ValueError, KeyError):
            items = None
        return code, items, err.getvalue(), text

    def clean(self, *args, **kwargs):
        """A merge that must succeed; returns {name: entry} of its result, which is written as every write."""
        return self.resolved(*args, **kwargs)[0]

    def resolved(self, *args, **kwargs):
        """A merge that must succeed; returns ({name: entry} of its result, stderr)."""
        code, items, err, text = self.merge(*args, **kwargs)
        self.assertEqual(code, 0, err)
        self.assertEqual(text, ix.dump(items))
        return {i['name']: i for i in items}, err

    def stops(self, base, ours, theirs, *needles, rel='maintainers/requests/index.json'):
        """A merge that must stop, ours left as it was, naming each needle on stderr; returns stderr."""
        before = ours if isinstance(ours, str) else ix.dump(ours)
        code, _items, err, text = self.merge(base, ours, theirs, rel=rel)
        self.assertEqual(code, 1, err)
        self.assertEqual(text, before)
        self.assertIn('STOPPED, a side is not a valid index', err)
        for needle in needles:
            self.assertIn(needle, err)
        return err

    def test_different_items(self):
        """Each side changed or added another item: both in."""
        a, b = entry('request', 'a', 'to-do'), entry('request', 'b', 'to-do')
        got = self.clean([a, b], [changed(a, priority='high')], [a, b, entry('request', 'c', 'to-do')])
        self.assertEqual(sorted(got), ['a', 'c'])
        self.assertEqual(got['a']['priority'], 'high')

    def test_a_start_with_accepted(self):
        """order-is-a-question BR-4: a start whose status entry holds accepted merges with a change of another item."""
        a, b = entry('request', 'a', 'to-do', ready=True), entry('request', 'b', 'to-do')
        started = moved(a, 'doing')
        started['history'][-1]['accepted'] = ['required b is doing']
        got = self.clean([a, b], [started, b], [a, changed(b, priority='high')])
        self.assertEqual(got['a']['history'][-1]['accepted'], ['required b is doing'])
        self.assertEqual(got['b']['priority'], 'high')

    def test_different_fields_of_one_item(self):
        """Different fields of one item, a field removed on one side: both changes in."""
        a = entry('request', 'a', 'to-do', ready=True, focus='billing')
        got = self.clean([a], [changed(a, priority='high', ready=False)], [changed(a, summary='new', focus=None)])
        self.assertEqual((got['a']['priority'], got['a']['ready'], got['a']['summary']), ('high', False, 'new'))
        self.assertNotIn('focus', got['a'])

    def test_the_same_change_enters_once(self):
        """A change both sides made alike enters once, beside one only a side made."""
        a = entry('request', 'a', 'to-do')
        got = self.clean([a], [changed(a, priority='high', ready=True)], [changed(a, priority='high')])
        self.assertEqual((got['a']['priority'], got['a']['ready']), ('high', True))
        self.assertEqual(len(got['a']['history']), 1)

    def test_a_transition_with_the_step_changes_of_the_other_side(self):
        """One side moves the item, the other changes a step and a field: the move whole, the histories merged by at."""
        steps = [{'id': 'step1', 'profile': ['developer'], 'model': 'm', 'effort': 'high', 'status': 'pending'}]
        a = entry('request', 'a', 'doing', steps=steps)
        ours = moved(a, 'dev', at='2026-12-06T10:00:00Z')
        theirs = changed(step_event(a, 'step1', 'done', at='2026-12-06T09:00:00Z'), priority='low')
        got = self.clean([a], [ours], [theirs])['a']
        self.assertEqual((got['status'], got['path'], got['since']), ('dev', ours['path'], '2026-12-06'))
        self.assertEqual([h['to'] for h in got['history']], ['to-do', 'doing', 'done', 'dev'])
        self.assertEqual((got['steps'][0]['status'], got['priority']), ('done', 'low'))

    def test_the_same_transition_on_both_sides(self):
        """The same move on both sides, to the second: once."""
        a = entry('request', 'a', 'to-do')
        got = self.clean([a], [moved(a, 'doing')], [changed(moved(a, 'doing'), priority='high')])['a']
        self.assertEqual([h['to'] for h in got['history']], ['to-do', 'doing'])

    def test_a_missing_base(self):
        """Both sides added the index (add/add, an empty base): the items of both; one added alike once."""
        a, b, c = entry('request', 'a', 'to-do'), entry('request', 'b', 'to-do'), entry('request', 'c', 'to-do')
        got = self.clean('', [a, c], [b, c])
        self.assertEqual(sorted(got), ['a', 'b', 'c'])

    def test_the_same_field_two_ways(self):
        """index-moves-in-branch BR-6: the same field changed two ways takes theirs, named on stderr."""
        a = entry('request', 'a', 'to-do')
        got, err = self.resolved([a], [changed(a, priority='high')], [changed(a, priority='low')])
        self.assertEqual(got['a']['priority'], 'low')
        self.assertIn('resolved with no question', err)
        self.assertIn('request:a: field priority changed two ways ((none) -> high in ours, -> low in theirs): theirs '
                      'kept', err)  # fmt: skip

    def test_changed_and_archived(self):
        """BR-6: a record changed on one side and gone from this index on the other (archived) stays removed."""
        a, b = entry('request', 'a', 'main'), entry('request', 'b', 'to-do')
        got, err = self.resolved([a, b], [changed(a, summary='new'), b], [b])
        self.assertEqual(sorted(got), ['b'])
        self.assertIn('request:a: changed in ours and removed from this index in theirs (deleted, or moved to another '
                      'collection: archived or dropped): removed', err)  # fmt: skip
        got, err = self.resolved([a, b], [b], [changed(a, summary='new'), b])
        self.assertEqual(sorted(got), ['b'])
        self.assertIn('request:a: changed in theirs and removed from this index in ours', err)

    def test_two_different_transitions(self):
        """BR-6, AC-5: two moves of one item keep theirs' record whole; theirs delivered (dev): said so."""
        steps = [{'id': 'step1', 'profile': ['developer'], 'model': 'm', 'effort': 'high', 'status': 'pending'}]
        a = entry('request', 'a', 'to-do', steps=steps)
        ours = changed(step_event(moved(a, 'doing', at='2026-12-06T08:00:00Z'), 'step1', 'doing'), priority='high')
        theirs = moved(moved(a, 'doing', at='2026-12-05T08:00:00Z'), 'dev', at='2026-12-06T12:00:00Z')
        got, err = self.resolved([a], [ours], [theirs])
        self.assertEqual(got['a'], theirs)
        self.assertIn('request:a: moved two ways (to-do -> doing in ours, -> dev in theirs): theirs kept whole, '
                      'delivered by the other work (dev)', err)  # fmt: skip
        got, err = self.resolved([a], [moved(a, 'dev')], [moved(a, 'doing')])
        self.assertEqual(got['a']['status'], 'doing')
        self.assertNotIn('delivered', err)

    def test_the_same_start_at_two_times(self):
        """BR-6, D-2: the same move on both sides at different times is one result: theirs' since and status entry,
        the other entries of both sides kept; nothing said."""
        steps = [{'id': 'step1', 'profile': ['developer'], 'model': 'm', 'effort': 'high', 'status': 'pending'}]
        a = entry('request', 'a', 'to-do', steps=steps)
        ours = step_event(moved(a, 'doing', at='2026-12-07T10:00:00Z'), 'step1', 'doing', at='2026-12-07T11:00:00Z')
        theirs = moved(a, 'doing', at='2026-12-06T10:00:00Z')
        got, err = self.resolved([a], [ours], [theirs])
        history = got['a']['history']
        self.assertEqual([(h['event'], h['at']) for h in history[1:]],
                         [('status', '2026-12-06T10:00:00Z'), ('step', '2026-12-07T11:00:00Z')])  # fmt: skip
        self.assertEqual((got['a']['since'], got['a']['steps'][0]['status']), ('2026-12-06', 'doing'))
        self.assertEqual(err, '')

    def test_a_status_change_on_each_side_that_is_no_same_move(self):
        """BR-6: one side moved, the other went and came back (its own status entries, no move): theirs whole."""
        a = entry('request', 'a', 'to-do')
        back = moved(moved(a, 'doing', at='2026-12-05T10:00:00Z'), 'to-do', at='2026-12-05T11:00:00Z')
        got, err = self.resolved([a], [moved(a, 'doing')], [back])
        self.assertEqual(got['a'], back)
        self.assertIn('request:a: moved two ways (to-do -> doing in ours, -> to-do in theirs): theirs kept whole', err)

    def test_every_resolution_is_named(self):
        """Several records and fields: every one on its own line, theirs kept in each."""
        a, b = entry('request', 'a', 'to-do'), entry('request', 'b', 'to-do')
        ours = [changed(a, priority='high'), changed(b, summary='x', focus='f')]
        got, err = self.resolved([a, b], ours, [changed(a, priority='low'), changed(b, summary='y', focus='g')])
        self.assertEqual(err.count('changed two ways'), 3)
        for needle in ('request:a: field priority', 'request:b: field summary', 'request:b: field focus'):
            self.assertIn(needle, err)
        self.assertEqual((got['a']['priority'], got['b']['summary'], got['b']['focus']), ('low', 'y', 'g'))

    def test_a_rewritten_history(self):
        """BR-6: a side that changed the entries of the base history: theirs whole (ours rewrote it, then theirs)."""
        a = entry('request', 'a', 'to-do')
        rewritten = changed(moved(a, 'doing'), history=[dict(a['history'][0], at='2026-11-30T09:00:00Z')])
        rewritten['history'].append(moved(a, 'doing')['history'][-1])
        got, err = self.resolved([a], [rewritten], [changed(a, priority='high')])
        self.assertEqual(got['a'], changed(a, priority='high'))
        self.assertIn('theirs kept whole', err)
        got, _err = self.resolved([a], [changed(a, priority='high')], [rewritten])
        self.assertEqual(got['a'], rewritten)

    def test_the_order_of_the_items_is_no_criterion(self):
        """BR-6: the same items in another order on one side, with a change on the other: merged, written sorted."""
        a, b = entry('request', 'a', 'to-do'), entry('request', 'b', 'to-do')
        reordered = json.dumps({'version': 1, 'items': [b, a]}, indent=2) + '\n'
        got, err = self.resolved([a, b], reordered, [a, changed(b, priority='high')])
        self.assertEqual((sorted(got), got['b']['priority'], err), (['a', 'b'], 'high', ''))

    def test_the_result_must_pass_what_its_file_shows_of_check(self):
        """A merge whose result breaks the schema, uniqueness or the last transition: stops, with the FAIL lines."""
        a = entry('request', 'a', 'to-do')
        self.stops([a], [changed(a, status='dev', path='maintainers/requests/dev/a.md')], [changed(a, priority='high')],
                   'the merged index would fail check', 'FAIL transition: request:a: the last status event goes to '
                   'to-do, status is dev')  # fmt: skip
        self.stops([a], [changed(a, priority='urgent')], [a], 'FAIL schema')
        b = entry('request', 'b', 'to-do')
        self.stops(
            [a], [a, changed(b, path=a['path'])], [a], 'FAIL unique: maintainers/requests/to-do/a.md is the path'
        )
        self.stops([], [entry('plan', 'p', 'planning')], [], 'FAIL schema', 'a plan in the requests index')

    def test_sides_that_are_no_index(self):
        """Not JSON, not an index, an item with no name, a record twice, or a path of no collection: stops."""
        a = entry('request', 'a', 'to-do')
        self.stops([a], '{', [a], 'ours: not valid JSON')
        self.stops([a], [a], '{"version": 2, "items": []}', 'theirs: not an index')
        self.stops('{"version": 1, "items": [{"kind": "request"}]}', [a], [a], 'base: item 0 has no kind and name')
        self.stops([a], [a, a], [a], 'ours: request:a is there twice')
        self.stops([a], [changed(a, priority='high')], [a], 'not the index of a collection', rel='other/index.json')

    def test_usage(self):
        """Four arguments, never with --root: a usage error (exit 2), nothing written."""
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(ix.main(['merge-driver', 'a', 'b']), 2)
            self.assertEqual(ix.main(['--root', str(self.dir), 'merge-driver', 'a', 'b', 'c', 'd']), 2)
        self.assertIn('merge-driver takes no --root', err.getvalue())


class Paths(unittest.TestCase):
    """The folders of the statuses."""

    def test_folder_of(self):
        """Every status of each kind, and an unknown one."""
        self.assertEqual(ix.folder_of('request', 'qa'), 'requests/qa')
        self.assertEqual(ix.folder_of('plan', 'archived'), 'archive/plans')
        self.assertEqual(ix.folder_of('plan', 'dropped'), 'archive/dropped')
        self.assertIsNone(ix.folder_of('plan', 'qa'))
        self.assertIsNone(ix.folder_of('task', 'qa'))
        self.assertEqual(len(ix.status_folders()), 10)


class Shape(Base):
    """shape: a commit of a git repository holding the data root, against its parent, is the operation alone."""

    def setUp(self):
        """A git repository at the folder above the data root, a request r and a request o committed in to-do."""
        super().setUp()
        self.git_bin = shutil.which('git')
        if self.git_bin is None:
            self.skipTest('no git')
        people = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
                  (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
        self.env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **people}
        self.run_git('init', '-q')
        self.write('maintainers/README.md', '# maintainers\n')
        self.commit('base')
        for name in ('r', 'o'):
            self.write(f'maintainers/requests/to-do/{name}.md', f'# {name}\n')
            self.ok('add', 'request', name, f'summary={name}', 'ready=true')
        self.commit('add r and o')

    def run_git(self, *args):
        """Runs git in the folder; returns its stdout."""
        done = subprocess.run([self.git_bin, '-C', str(self.base), *args], check=True, capture_output=True,
                              text=True, env=self.env)  # fmt: skip
        return done.stdout.strip()

    def commit(self, message):
        """Commits everything; returns the sha."""
        self.run_git('add', '-A')
        self.run_git('commit', '-q', '--allow-empty', '-m', message)
        return self.run_git('rev-parse', 'HEAD')

    def shape(self, *argv):
        """Runs shape on HEAD with the arguments; returns (exit code, stdout + stderr)."""
        with mock.patch.dict(os.environ, self.env):
            code, out, err = self.ix('shape', 'HEAD', *argv)
        return code, out + err

    def refused(self, *argv, expect):
        """shape must refuse, naming expect."""
        code, out = self.shape(*argv)
        self.assertEqual(code, 1, out)
        self.assertIn('is not that operation alone', out)
        self.assertIn(expect, out)

    def test_a_move_alone(self):
        """A move by move, committed alone: ok, to the status given; another status or a name not moved: refused."""
        self.ok('move', 'r', 'doing')
        self.commit('start r')
        code, out = self.shape('request:r', '--to', 'doing')
        self.assertEqual(code, 0, out)
        self.assertIn('shape: ok', out)
        self.assertEqual(self.shape('r.md')[0], 0)
        self.refused('r', '--to', 'dev', expect='request:r: moved to doing, not dev')
        self.refused('r', 'o', expect='request:o: its status did not change: not a move')

    def test_a_start_by_the_persons_decision(self):
        """order-is-a-question AC-3: a start with accepted on its status entry is the move alone; accepted on another
        transition, an empty one, or another extra key, is not."""
        self.write('maintainers/requests/to-do/b.md', '# b\n')
        self.ok('add', 'request', 'b', 'summary=b', 'ready=true')
        self.ok('set', 'r', 'after=[{"name": "b", "order": "required"}]')
        self.ok('move', 'b', 'doing')
        self.commit('b started, r after it')
        self.ok('move', 'r', 'doing', '--start-anyway')
        self.commit('start r anyway')
        code, out = self.shape('request:r', '--to', 'doing')
        self.assertEqual(code, 0, out)
        started = self.run_git('rev-parse', 'HEAD')
        for change, expect in ((['x'], None), ([], 'history must gain exactly one entry'),
                               (None, 'history must gain exactly one entry')):  # fmt: skip
            with self.subTest(change=change):
                data = json.loads((self.root / 'requests' / 'index.json').read_text())
                last = next(i for i in data['items'] if i['name'] == 'r')['history'][-1]
                if change is None:
                    last['note'] = 'x'
                else:
                    last['accepted'] = change
                (self.root / 'requests' / 'index.json').write_text(json.dumps(data))
                self.run_git('commit', '-q', '--amend', '-a', '--no-edit')
                if expect is None:
                    self.assertEqual(self.shape('r', '--to', 'doing')[0], 0)
                else:
                    self.refused('r', '--to', 'doing', expect=expect)
                self.run_git('reset', '-q', '--hard', started)
        self.ok('move', 'b', 'dev')
        self.commit('b merged')
        self.ok('move', 'r', 'dev')
        data = json.loads((self.root / 'requests' / 'index.json').read_text())
        next(i for i in data['items'] if i['name'] == 'r')['history'][-1]['accepted'] = ['required b is doing']
        (self.root / 'requests' / 'index.json').write_text(json.dumps(data))
        self.commit('r to dev, with accepted')
        self.refused('r', '--to', 'dev', expect='history must gain exactly one entry')

    def test_an_extra_file_an_extra_field_another_entry(self):
        """The move with a file beside it, a field of the entry no move changes, another entry: each named."""
        self.ok('move', 'r', 'doing')
        self.write('maintainers/notes.md', 'x\n')
        data = json.loads((self.root / 'requests' / 'index.json').read_text())
        for item in data['items']:
            if item['name'] == 'r':
                item['priority'] = 'low'
            else:
                item['summary'] = 'changed'
        (self.root / 'requests' / 'index.json').write_text(json.dumps(data))
        self.commit('start r, and more')
        code, out = self.shape('r', '--to', 'doing')
        self.assertEqual(code, 1, out)
        self.assertIn('FAIL shape: maintainers/notes.md: changed by the commit, and not a file of this operation', out)
        self.assertIn('FAIL shape: request:r: field priority changed ((none) -> low)', out)
        self.assertIn('FAIL shape: request:o: its entry changed, and it is not an item of this operation', out)

    def test_a_changed_content_or_a_file_not_moved(self):
        """The file renamed with its content changed: not a pure rename, unless --edited; the entry moved and the
        file not: named."""
        self.ok('move', 'r', 'doing')
        self.write('maintainers/requests/doing/r.md', '# r\n\n## Execution\n')
        self.commit('start r, edited')
        self.refused('r', '--to', 'doing', expect='is not a pure rename: its content changed')
        self.assertEqual(self.shape('r', '--to', 'doing', '--edited')[0], 0)
        self.run_git('mv', 'maintainers/requests/doing/r.md', 'maintainers/requests/to-do/r.md')
        self.commit('the file back alone')
        self.refused('r', expect='maintainers/requests/to-do/r.md: changed by the commit, and not a file of this')

    def test_history_since_path_and_transition(self):
        """History rewritten or two entries, a path outside its folder, a since not a date, a transition not allowed,
        the entry in another collection."""
        self.ok('move', 'r', 'doing')
        self.commit('start r')
        base = json.loads(self.run_git('show', 'HEAD~1:maintainers/requests/index.json'))
        before = next(i for i in base['items'] if i['name'] == 'r')
        cases = [
            (dict(history=before['history'] + [moved(before, 'doing')['history'][-1]] * 2), 'must gain exactly'),
            (dict(history=[]), 'history must gain exactly'),
            (dict(since='today'), 'since today is not a date'),
            (dict(path='maintainers/requests/dev/r.md'), 'path maintainers/requests/dev/r.md in the commit'),
        ]
        for fields, expect in cases:
            with self.subTest(expect=expect):
                self.run_git('reset', '-q', '--hard', 'HEAD')
                data = json.loads((self.root / 'requests' / 'index.json').read_text())
                for item in data['items']:
                    if item['name'] == 'r':
                        item.update(fields)
                (self.root / 'requests' / 'index.json').write_text(json.dumps(data))
                self.run_git('commit', '-q', '--amend', '-a', '--no-edit')
                self.refused('r', expect=expect)
                self.run_git('reset', '-q', '--hard', 'HEAD@{1}')
        data = json.loads((self.root / 'requests' / 'index.json').read_text())
        for item in data['items']:
            if item['name'] == 'r':
                item.update(moved(before, 'main'))
        (self.root / 'requests' / 'index.json').write_text(json.dumps(data))
        (self.root / 'requests' / 'main').mkdir()
        self.run_git('mv', 'maintainers/requests/doing/r.md', 'maintainers/requests/main/r.md')
        self.run_git('commit', '-q', '--amend', '-a', '--no-edit')
        self.refused('r', expect='to-do -> main is not an allowed transition')

    def test_dev_to_main_for_a_request_of_custom_alone(self):
        """product-urgent-fixes BR-3 (step3 defect): a request whose repos are all of the kind custom of the git flow
        (a POC, a tool) has no qa: move, shape --to main and check take it from dev straight to main; a request with a
        project in its repos is refused that move, by move and by shape."""
        self.ok('move', 'r', 'dev')
        self.ok('move', 'o', 'dev')
        poc = '{"name": "custom/pocs/cache-test", "sha": "3f9c2e1"}'
        self.ok('set', 'r', f'repos=[{poc}, {{"name": "custom", "sha": "4a1b2c3"}}]')
        self.ok('set', 'o', f'repos=[{poc}, {{"name": "billing-api", "sha": "5d2e7f0"}}]')
        self.commit('merged r and o')
        self.assertEqual(ix.promotion_branch(self.item('requests', 'r')), 'main')
        self.assertEqual(ix.promotion_branch(self.item('requests', 'o')), 'qa')
        self.assertIn('moved: request:r dev -> main', self.ok('move', 'r', 'main'))
        self.commit('promote r')
        code, out = self.shape('request:r', '--to', 'main')
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ok('check'), 'OK\n')
        code, out, _err = self.ix('move', 'o', 'main')
        self.assertEqual(code, 1, out)
        with mock.patch.object(ix, 'direct_request', return_value=True):
            self.ok('move', 'o', 'main')
        self.commit('promote o by hand')
        self.refused('request:o', '--to', 'main', expect='request:o: dev -> main is not an allowed transition')

    def test_set_fields_and_no_status_change(self):
        """--set lets the fields named change, with the move or alone; a status field changed with no move: named."""
        self.ok('move', 'r', 'dev')
        self.ok('set', 'r', 'repos=[{"name": "billing-api", "sha": "3f9c2e1"}]')
        self.commit('merged r')
        self.refused('r', '--to', 'dev', expect='field repos changed')
        self.assertEqual(self.shape('r', '--to', 'dev', '--set', 'repos')[0], 0)
        self.ok('set', 'r', 'repos=[{"name": "billing-api", "sha": "a71d0b4"}]')
        self.commit('merged r again')
        self.assertEqual(self.shape('r', '--to', 'dev', '--set', 'repos')[0], 0)
        self.refused('r', '--to', 'qa', '--set', 'repos', expect='request:r: is dev, not qa')
        data = json.loads((self.root / 'requests' / 'index.json').read_text())
        next(i for i in data['items'] if i['name'] == 'r')['since'] = '2026-01-01'
        (self.root / 'requests' / 'index.json').write_text(json.dumps(data))
        self.commit('since by hand')
        self.refused('r', '--set', 'repos', expect='request:r: since changed with no status change')

    def test_an_addition(self):
        """--add: the file and the entry added; already in the parent, a history beyond the creation, the file not
        added: named."""
        self.write('maintainers/requests/to-do/n.md', '# n\n')
        self.ok('add', 'request', 'n', 'summary=n', 'ready=true')
        self.commit('add n')
        self.assertEqual(self.shape('n', '--add')[0], 0)
        self.refused('n', expect='no entry in the parent: an addition is shape --add')
        self.refused('r', '--add', expect='request:r: already in the indexes of the parent')
        self.ok('move', 'n', 'doing')
        self.commit('start n')
        self.run_git('reset', '-q', '--soft', 'HEAD~2')
        self.run_git('commit', '-q', '-m', 'add and start n')
        code, out = self.shape('n', '--add')
        self.assertEqual(code, 1, out)
        self.assertIn('an addition is to-do, not doing', out)
        self.assertIn('the history of an addition is its creation alone', out)
        self.assertIn('is not the folder of to-do', out)
        self.assertEqual(self.shape('n', '--add', '--to', 'doing')[0], 0)

    def test_an_addition_born_in_doing(self):
        """index-moves-in-branch BR-3 (open --new): --add --to doing, a request added and started in one commit, its
        file added in doing/ and its history its creation and its start alone; a plain addition in to-do, a plan, a
        history with one more entry, and another --to with --add: refused."""
        self.write('maintainers/requests/to-do/n.md', '# n\n')
        self.ok('add', 'request', 'n', 'summary=n', 'ready=true')
        self.ok('move', 'n', 'doing')
        self.commit('add n born in doing')
        code, out = self.shape('n', '--add', '--to', 'doing')
        self.assertEqual(code, 0, out)
        self.assertEqual(self.run_git('log', '--format=', '--name-only', '--', 'maintainers/requests/to-do/n.md'), '')
        self.write('maintainers/requests/to-do/m.md', '# m\n')
        self.ok('add', 'request', 'm', 'summary=m', 'ready=true')
        self.commit('add m')
        code, out = self.shape('m', '--add', '--to', 'doing')
        self.assertEqual(code, 1, out)
        self.assertIn('an addition born in doing is doing, not to-do', out)
        self.assertIn('the history of an addition born in doing is its creation and its start alone', out)
        self.write('maintainers/plans/planning/p.md', '# p\n')
        self.ok('add', 'plan', 'p', 'summary=p')
        self.commit('add p')
        code, out = self.shape('plan:p', '--add', '--to', 'doing')
        self.assertEqual(code, 1, out)
        self.assertIn('only a request is born in doing', out)
        self.write('maintainers/requests/to-do/k.md', '# k\n')
        self.ok('add', 'request', 'k', 'summary=k', 'ready=true')
        self.ok('move', 'k', 'doing')
        self.ok('move', 'k', 'to-do')
        self.ok('move', 'k', 'doing')
        self.commit('add k with a put back')
        code, out = self.shape('k', '--add', '--to', 'doing')
        self.assertEqual(code, 1, out)
        self.assertIn('is its creation and its start alone', out)
        self.assertEqual(self.shape('k', '--add', '--to', 'dev')[0], 2)

    def test_an_index_that_is_not_one(self):
        """An index of the commit that is not JSON, not an index, with an item twice or one with no name: named."""
        index = self.root / 'requests' / 'index.json'
        good = json.loads(index.read_text())
        cases = [
            ('{', 'not valid JSON'),
            ('[]', 'not an index'),
            (json.dumps({**good, 'items': good['items'] + good['items'][:1]}), 'is there twice'),
            (json.dumps({**good, 'items': good['items'] + [{'kind': 'request'}]}), 'an item with no kind and name'),
            (json.dumps({**good, 'version': 2}), 'its fields besides items changed'),
        ]
        for text, expect in cases:
            with self.subTest(expect=expect):
                index.write_text(text)
                self.commit(expect)
                self.refused('r', '--edited', expect=expect)
                self.run_git('reset', '-q', '--hard', 'HEAD~1')

    def test_usage_and_refusals(self):
        """Options that do not go together, an unknown field or status, no commit, a merge commit, outside git."""
        for argv in (('r', '--add', '--to', 'dev'), ('r', '--set', 'status'), ('r', '--set', 'bogus'),
                     ('r', '--to', 'nowhere'), ('nope',)):  # fmt: skip
            with self.subTest(argv=argv):
                self.assertEqual(self.shape(*argv)[0], 2)
        with mock.patch.dict(os.environ, self.env):
            self.assertEqual(self.ix('shape', 'not-a-commit', 'r')[0], 2)
        self.run_git('checkout', '-q', '-b', 'side')
        self.commit('side')
        self.run_git('checkout', '-q', '-')
        self.commit('main')
        self.run_git('merge', '-q', '--no-edit', 'side')
        code, out = self.shape('r', '--edited')
        self.assertEqual(code, 1, out)
        self.assertIn('has 2 parents', out)
        outside = Path(self.tmp.name) / 'outside' / 'maintainers'
        outside.mkdir(parents=True)
        err = io.StringIO()
        with mock.patch.dict(os.environ, {**self.env, 'GIT_CEILING_DIRECTORIES': str(outside.parent)}):
            with contextlib.redirect_stderr(err):
                code = ix.main(['--root', str(outside), 'shape', 'HEAD', 'r'])
        self.assertEqual(code, 1)
        self.assertIn('is not in a git work tree', err.getvalue())


class Promotions(Base):
    """reached and the repository lines of show (index-json part 3, BR-3): where the code of a request is, read from git
    in a throwaway workspace (the folder above the data root) with projects/acme/api of the git flow."""

    def setUp(self):
        """projects/acme/api with main, qa and developer at one commit, then one commit on developer (self.sha)."""
        super().setUp()
        self.git_bin = shutil.which('git')
        if self.git_bin is None:
            self.skipTest('no git')
        people = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
                  (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
        self.env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **people}
        patcher = mock.patch.dict(os.environ, self.env)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = self.base / 'projects' / 'acme' / 'api'
        self.repo.mkdir(parents=True)
        self.git('init', '-q', '-b', 'main')
        self.git('commit', '-q', '--allow-empty', '-m', 'first')
        self.git('branch', 'qa')
        self.git('switch', '-q', '-c', 'developer')
        self.git('commit', '-q', '--allow-empty', '-m', 'feat: login')
        self.sha = self.git('rev-parse', 'HEAD')

    def git(self, *args):
        """Runs git in the repository; returns its stdout."""
        done = subprocess.run([self.git_bin, '-C', str(self.repo), *args], check=True, capture_output=True,
                              text=True, env=self.env)  # fmt: skip
        return done.stdout.strip()

    def test_reached_and_show(self):
        """A request in dev reaches qa once its sha is in qa; show names the missing repository, then the oldest tag;
        a request with no repos stays; a name that leaves the workspace is never looked up."""
        repos = [{'name': 'acme/api', 'sha': self.sha}]
        self.put(entry('request', 'login', 'dev', repos=repos), entry('request', 'bare', 'dev'))
        out = self.ok('reached', 'qa')
        self.assertEqual(
            out, 'request:bare  stays: no repos recorded\nrequest:login  stays: acme/api (not in qa yet)\n'
        )
        out = self.ok('show', 'login')
        self.assertIn(f'repo: acme/api {self.sha[:12]} no tag yet\n', out)
        self.assertIn('missing: acme/api (not in qa yet): it stays in dev until every one is in qa\n', out)
        self.git('update-ref', 'refs/heads/qa', self.sha)
        self.git('tag', 'v1.1.0-rc.1', self.sha)
        self.git('tag', 'checkpoint', self.sha)
        self.assertIn('request:login  reached qa\n', self.ok('reached', 'qa'))
        out = self.ok('show', 'login', '--json')
        self.assertEqual(json.loads(out)['repos'], [{'name': 'acme/api', 'sha': self.sha, 'tag': 'v1.1.0-rc.1',
                                                     'state': 'in'}])  # fmt: skip
        self.assertEqual(self.ok('reached', 'main'), 'requests in qa: none\n')
        self.assertIsNone(ix.repo_location(str(self.base), '../acme/api'))
        self.assertIsNone(ix.repo_location(str(self.base), None))
        self.assertIsNone(ix.oldest_tag(str(self.repo), 'f' * 40))

    def test_reached_main_at_a_candidate_and_outside_the_flow(self):
        """--at reads the revision given for a repository; one with no qa is outside the git flow and holds nothing
        back, but a request needs one of the flow; a repository with no such commit is not found; usage errors."""
        self.put(entry('request', 'login', 'qa', repos=[{'name': 'acme/api', 'sha': self.sha}]))
        self.assertEqual(self.ok('reached', 'main'), 'request:login  stays: acme/api (not in main yet)\n')
        self.assertEqual(self.ok('reached', 'main', '--at', f'acme/api={self.sha}'), 'request:login  reached main\n')
        (self.base / 'custom' / '.git').mkdir(parents=True)
        custom = {'repos': [{'name': 'custom', 'sha': self.sha}]}
        self.assertEqual(ix.repo_states(str(self.base), custom, 'main')[0]['state'], 'not found')
        self.git('branch', '-D', 'qa')
        self.assertEqual(self.ok('reached', 'main'), 'request:login  stays: every repository is outside the git flow\n')
        self.assertFalse(ix.reach_of([{'state': 'outside'}]))
        self.assertTrue(ix.reach_of([{'state': 'outside'}, {'state': 'in'}]))
        for argv in (('reached', 'prod'), ('reached', 'qa', '--at', 'x'), ('reached', 'qa', '--workspace', '/no/such')):
            self.assertEqual(self.ix(*argv)[0], 2, argv)

    def test_reached_main_from_dev_for_a_request_of_custom_alone(self):
        """product-urgent-fixes BR-3 (step3 defect): a POC of its own (developer and main, no qa) holds a request of
        custom/ alone in dev until its sha is in main, then reached main names it; reached qa names it as having no qa;
        a request with the POC and a project waits for qa, the POC outside, as before."""
        poc = self.base / 'custom' / 'pocs' / 'cache-test'
        poc.mkdir(parents=True)

        def run(*args):
            """Runs git in the POC; returns its stdout."""
            done = subprocess.run([self.git_bin, '-C', str(poc), *args], check=True, capture_output=True, text=True,
                                  env=self.env)  # fmt: skip
            return done.stdout.strip()

        run('init', '-q', '-b', 'main')
        run('commit', '-q', '--allow-empty', '-m', 'first')
        run('switch', '-q', '-c', 'developer')
        run('commit', '-q', '--allow-empty', '-m', 'feat: cache hit')
        hit = run('rev-parse', 'HEAD')
        self.put(entry('request', 'hit', 'dev', repos=[{'name': 'custom/pocs/cache-test', 'sha': hit}]),
                 entry('request', 'mixed', 'dev', repos=[{'name': 'custom/pocs/cache-test', 'sha': hit},
                                                         {'name': 'acme/api', 'sha': self.sha}]))  # fmt: skip
        self.assertEqual(self.ok('reached', 'qa'), 'request:hit  stays: no qa, its repositories of custom/ go to main\n'
                                                   'request:mixed  stays: acme/api (not in qa yet)\n')  # fmt: skip
        self.assertEqual(self.ok('reached', 'main'), 'request:hit  stays: custom/pocs/cache-test (not in main yet)\n')
        self.assertIn('missing: custom/pocs/cache-test (not in main yet): it stays in dev until every one is in main\n',
                      self.ok('show', 'hit'))  # fmt: skip
        run('update-ref', 'refs/heads/main', hit)
        self.assertEqual(self.ok('reached', 'main'), 'request:hit  reached main\n')
        self.git('update-ref', 'refs/heads/qa', self.sha)
        self.assertIn('request:mixed  reached qa\n', self.ok('reached', 'qa'))

    def test_reached_through_the_map_of_a_poc_brought_into_its_type(self):
        """pocs-tools-type-repos BR-6: once custom/pocs is one repository, a request recorded on the POC's own
        repository (custom/pocs/cache-test, a sha of that older repository) is looked up in custom/pocs through the map
        the migration kept in .work/item-repos/ (here its -2 file): it stays in dev until main holds the mapped commit,
        then reaches main; show keeps the sha recorded. Its tag: the oldest <item>/<version> of that POC; for an entry
        of custom/pocs, every version tag on the commit of the nearest promotion."""
        pocs = self.base / 'custom' / 'pocs'
        pocs.mkdir(parents=True)

        def run(*args):
            """Runs git in the repository of the POCs; returns its stdout."""
            done = subprocess.run([self.git_bin, '-C', str(pocs), *args], check=True, capture_output=True, text=True,
                                  env=self.env)  # fmt: skip
            return done.stdout.strip()

        run('init', '-q', '-b', 'main')
        run('commit', '-q', '--allow-empty', '-m', 'first')
        run('switch', '-q', '-c', 'developer')
        run('commit', '-q', '--allow-empty', '-m', 'feat: cache hit')
        new, old = run('rev-parse', 'HEAD'), 'a' * 40
        kept = self.base / '.work' / 'item-repos'
        kept.mkdir(parents=True)
        (kept / 'pocs-cache-test.map').write_text(f'# custom/pocs/cache-test\n{"b" * 40} {"c" * 40}\n')
        (kept / 'pocs-cache-test-2.map').write_text(f'# custom/pocs/cache-test\n{old} {new}\n')
        self.assertEqual(ix.repo_location(str(self.base), 'custom/pocs/cache-test'), str(pocs))
        self.assertIsNone(ix.repo_location(str(self.base), 'custom/tools/log-viewer'))
        self.put(entry('request', 'hit', 'dev', repos=[{'name': 'custom/pocs/cache-test', 'sha': old[:12]}]))
        self.assertEqual(self.ok('reached', 'main'), 'request:hit  stays: custom/pocs/cache-test (not in main yet)\n')
        run('update-ref', 'refs/heads/main', new)
        self.assertEqual(self.ok('reached', 'main'), 'request:hit  reached main\n')
        self.assertIn(f'repo: custom/pocs/cache-test {old[:12]} no tag yet\n', self.ok('show', 'hit'))
        run('switch', '-q', 'main')
        run('commit', '-q', '--allow-empty', '-m', 'chore(release): cache-test/v0.1.0 log-viewer/v0.2.0')
        for tag in ('cache-test/v0.1.0', 'log-viewer/v0.2.0', 'v0.1.0', 'checkpoint'):
            run('tag', tag)
        run('commit', '-q', '--allow-empty', '-m', 'chore(release): cache-test/v0.2.0')
        run('tag', 'cache-test/v0.2.0')
        self.assertIn(f'repo: custom/pocs/cache-test {old[:12]} tag cache-test/v0.1.0\n', self.ok('show', 'hit'))
        self.put(entry('request', 'pocs', 'dev', repos=[{'name': 'custom/pocs', 'sha': new}]))
        self.assertIn(f'repo: custom/pocs {new[:12]} tag cache-test/v0.1.0 log-viewer/v0.2.0 v0.1.0\n',
                      self.ok('show', 'pocs'))  # fmt: skip
        self.put(entry('request', 'view', 'dev', repos=[{'name': 'custom/pocs/log-viewer', 'sha': new}]))
        self.assertIn(f'repo: custom/pocs/log-viewer {new[:12]} tag log-viewer/v0.2.0\n', self.ok('show', 'view'))


class MiniGit:
    """A small model of the git reads of index.py (history --git, show, reached, shape and --self-repo), answering
    them as git would from commits held in memory, so the coverage gate, whose image has no git, measures that code.
    A commit is {sha, parents, tree {path: (mode, bytes)}, date}; refs map full ref names to shas."""

    def __init__(self, top):
        """An empty repository at top: no commit, no ref, every path tracked."""
        self.top = str(top)
        self.commits, self.refs, self.tracked, self.head = {}, {}, True, 'developer'

    def commit(self, tree, *parents, date='2026-12-01', ref='refs/heads/developer'):
        """Adds a commit of the tree over its parents, moves ref to it, and returns its sha."""
        tree = {path: (mode, data.encode() if isinstance(data, str) else data) for path, (mode, data) in tree.items()}
        seed = json.dumps([sorted((p, m, d.hex()) for p, (m, d) in tree.items()), parents, date, len(self.commits)])
        sha = hashlib.sha1(seed.encode()).hexdigest()
        self.commits[sha] = {'sha': sha, 'parents': list(parents), 'tree': tree, 'date': date}
        if ref:
            self.refs[ref] = sha
        return sha

    def resolve(self, rev):
        """The sha of a revision (a sha, a full ref, a short ref name, with ^{commit}), or None."""
        rev = rev[: -len('^{commit}')] if rev.endswith('^{commit}') else rev
        rev = f'refs/heads/{self.head}' if rev == 'HEAD' and 'HEAD' not in self.refs else rev
        if rev in self.commits:
            return rev
        for ref in (rev, f'refs/heads/{rev}', f'refs/tags/{rev}', f'refs/remotes/{rev}'):
            if ref in self.refs:
                return self.refs[ref]
        return None

    def ancestors(self, sha):
        """The commits reachable from sha, itself included."""
        seen, todo = set(), [sha]
        while todo:
            current = todo.pop()
            if current not in seen:
                seen.add(current)
                todo += self.commits[current]['parents']
        return seen

    @staticmethod
    def blob_id(data):
        """The id of a blob, as git names it."""
        return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()

    def __call__(self, args, _cwd):
        """The text of a read, as index.git gives it; None for a failure."""
        out = self.raw(args, _cwd)
        return None if out is None else out.decode('utf-8', 'replace')

    def raw(self, args, _cwd):
        """The bytes of a read, as index.git_raw gives it; None for a failure."""
        verb = args[0]
        if args == ['rev-parse', '--show-toplevel']:
            return f'{self.top}\n'.encode()
        if args == ['ls-files', '--', '.']:
            return b'maintainers/README.md\n' if self.tracked else b''
        if args[:3] == ['rev-parse', '-q', '--verify'] or args[:2] == ['cat-file', '-e']:
            sha = self.resolve(args[-1])
            return None if sha is None else (b'' if verb == 'cat-file' else f'{sha}\n'.encode())
        if args[:2] == ['cat-file', 'blob']:
            rev, _sep, path = args[2].partition(':')
            sha = self.resolve(rev)
            found = self.commits[sha]['tree'].get(path) if sha else None
            return None if found is None else found[1]
        if args[:2] == ['merge-base', '--is-ancestor']:
            sha, tip = self.resolve(args[2]), self.resolve(args[3])
            return b'' if sha and tip and sha in self.ancestors(tip) else None
        if args[:2] == ['rev-parse', '--short=7']:
            sha = self.resolve(f'refs/heads/{self.head}' if args[2] == 'HEAD' else args[2])
            return None if sha is None else f'{sha[:7]}\n'.encode()
        if args[:3] == ['rev-parse', '--abbrev-ref', '--symbolic-full-name']:
            return None
        if args == ['symbolic-ref', '-q', '--short', 'HEAD']:
            return f'{self.head}\n'.encode()
        if args[:2] == ['for-each-ref', '--format=%(refname)']:
            return ''.join(f'{r}\n' for r in sorted(self.refs) if r.startswith(args[2])).encode()
        if args[:2] == ['for-each-ref', '--contains']:
            sha = self.resolve(args[2])
            tags = [r[len('refs/tags/') :] for r, s in sorted(self.refs.items())
                    if r.startswith('refs/tags/') and sha in self.ancestors(s)]  # fmt: skip
            return ''.join(f'{t}\n' for t in tags).encode()
        if args[:2] == ['rev-list', '--count']:
            low, _sep, high = args[2].partition('..')
            return f'{len(self.ancestors(self.resolve(high)) - self.ancestors(self.resolve(low)))}\n'.encode()
        if args[:2] == ['rev-list', '--parents']:
            sha = self.resolve(args[4])
            return None if sha not in self.commits else (' '.join([sha, *self.commits[sha]['parents']]) + '\n').encode()
        if verb == 'log':
            return self.log(args)
        if verb == 'diff-tree':
            return self.diff_tree(
                self.commits[self.resolve(args[-2])]['tree'], self.commits[self.resolve(args[-1])]['tree']
            )
        raise AssertionError(f'MiniGit does not answer git {" ".join(args)}')

    def log(self, args):
        """git log --reverse --format=%H %h %ad --date=short -- <paths>: the commits of HEAD (developer) that change
        one of the paths against their first parent, oldest first."""
        paths = args[args.index('--') + 1 :]
        head = self.refs['refs/heads/developer']
        lines = []
        for sha in [s for s in self.commits if s in self.ancestors(head)]:
            commit = self.commits[sha]
            before = self.commits[commit['parents'][0]]['tree'] if commit['parents'] else {}
            if any(before.get(p) != commit['tree'].get(p) for p in paths):
                lines.append(f'{sha} {sha[:7]} {commit["date"]}\n')
        return ''.join(lines).encode()

    def diff_tree(self, old, new):
        """git diff-tree -r -z --no-renames --raw: one record per path that differs."""
        out = b''
        for path in sorted(set(old) | set(new)):
            if old.get(path) == new.get(path):
                continue
            (om, ob), (nm, nb) = old.get(path, ('000000', None)), new.get(path, ('000000', None))
            ids = [self.blob_id(b) if b is not None else '0' * 40 for b in (ob, nb)]
            status = 'A' if ob is None else 'D' if nb is None else 'M'
            out += f':{om} {nm} {ids[0]} {ids[1]} {status}\0{path}\0'.encode()
        return out


class WithoutGit(Base):
    """history --git, show, reached, --self-repo and shape on MiniGit, with no git binary: the coverage gate's image."""

    def setUp(self):
        """The model at the folder above the data root, patched in for git and git_raw."""
        super().setUp()
        self.mini = MiniGit(self.base)
        for name, target in (('git', self.mini), ('git_raw', self.mini.raw)):
            patcher = mock.patch.object(ix, name, target)
            patcher.start()
            self.addCleanup(patcher.stop)

    def tree(self):
        """The tree of the folder above the data root, as files on disk: {path: (mode, bytes)}."""
        return {str(p.relative_to(self.base)).replace(os.sep, '/'): ('100644', p.read_bytes())
                for p in sorted(self.base.rglob('*')) if p.is_file()}  # fmt: skip

    def snap(self, *parents, date='2026-12-01', ref='refs/heads/developer'):
        """Commits the files on disk over the parents given (default: developer's tip); returns the sha."""
        if not parents and 'refs/heads/developer' in self.mini.refs:
            parents = (self.mini.refs['refs/heads/developer'],)
        return self.mini.commit(self.tree(), *parents, date=date, ref=ref)

    def test_mapped_sha_reads_the_kept_map(self):
        """pocs-tools-type-repos BR-6: mapped_sha reads .work/item-repos/<type>-<name>.map (or -2...) of a POC or tool
        that was a repository of its own; a short sha matches the start of an old one; any other name, no map, a map
        without the sha or a line that is a comment give the sha back."""
        kept = self.base / '.work' / 'item-repos'
        workspace = str(self.base)
        self.assertEqual(ix.mapped_sha(workspace, 'custom/tools/log-viewer', 'abc'), 'abc')
        kept.mkdir(parents=True)
        (kept / 'tools-log-viewer.map').write_text('# custom/tools/log-viewer\n' + 'a' * 40 + ' ' + 'b' * 40 + '\n')
        (kept / 'tools-log-viewer-x.map').write_text('a' * 40 + ' ' + 'c' * 40 + '\n')
        self.assertEqual(ix.mapped_sha(workspace, 'custom/tools/log-viewer', 'a' * 12), 'b' * 40)
        self.assertEqual(ix.mapped_sha(workspace, 'custom/tools/log-viewer', 'd' * 12), 'd' * 12)
        self.assertEqual(ix.mapped_sha(workspace, 'custom/tools/other', 'a' * 12), 'a' * 12)
        self.assertEqual(ix.mapped_sha(workspace, 'acme/api', 'a' * 12), 'a' * 12)
        self.assertEqual(ix.mapped_sha(workspace, 'custom/tools/log-viewer', ''), '')
        self.assertEqual(ix.mapped_sha(workspace, 'custom/tools/log-viewer', '#'), '#')

    def test_the_git_runners(self):
        """git and git_raw: the output of a command that succeeds, None when it fails or git is missing."""
        mock.patch.stopall()
        done = subprocess.CompletedProcess([], 0, stdout=b'ok\n')
        with mock.patch.object(ix.subprocess, 'run', return_value=done):
            self.assertEqual((ix.git(['status'], '.'), ix.git_raw(['status'], '.')), ('ok\n', b'ok\n'))
        failed = subprocess.CompletedProcess([], 1, stdout=b'')
        with mock.patch.object(ix.subprocess, 'run', return_value=failed):
            self.assertEqual((ix.git(['status'], '.'), ix.git_raw(['status'], '.')), (None, None))
        with mock.patch.object(ix.subprocess, 'run', side_effect=FileNotFoundError('git')):
            self.assertEqual((ix.git(['status'], '.'), ix.git_raw(['status'], '.')), (None, None))

    def on_branch(self, branch, *items, drop=()):
        """Commits on refs/remotes/origin/<branch>, over developer's tip, the files on disk with the requests index
        holding the entries given in place of those of the same name (and without the names of drop)."""
        tree = self.tree()
        rel = 'maintainers/requests/index.json'
        held = [i for i in json.loads(tree[rel][1])['items'] if i['name'] not in drop]
        names = {i['name'] for i in items}
        tree[rel] = ('100644', ix.dump([i for i in held if i['name'] not in names] + list(items)))
        return self.mini.commit(tree, self.mini.refs['refs/heads/developer'], ref=f'refs/remotes/origin/{branch}')

    def test_in_progress_on_a_work_branch(self):
        """index-moves-in-branch BR-5, AC-4: a request a work branch of origin holds in doing is doing for next,
        eligible (its notWith too), the start and the drop, and running with its branch in the panel; this index is
        never written."""
        a = entry('request', 'a', 'to-do', ready=True)
        b = entry('request', 'b', 'to-do', ready=True, notWith=['a'])
        self.put(a, b, entry('request', 'c', 'to-do', ready=True))
        self.snap()
        self.on_branch('feat/a', moved(a, 'doing'))
        before = self.raw('requests')
        out = self.ok('next', '--all')
        self.assertIn('request:c', out)
        self.assertNotIn('request:a', out)
        self.assertNotIn('request:b', out)
        self.assertEqual(self.ix('eligible', 'b')[:2], (3, 'ask: request:b: notWith a, which is doing\n'))
        self.assertEqual(self.ix('eligible', 'a')[:2], (1, 'not eligible: request:a: status is doing, not to-do\n'))
        code, _out, err = self.ix('move', 'a', 'doing')
        self.assertEqual(code, 1)
        self.assertIn('request:a is doing on the work branch feat/a (origin/feat/a): in progress there', err)
        code, _out, err = self.ix('drop', 'a')
        self.assertEqual(code, 1)
        self.assertIn('a request in progress is not dropped', err)
        panel = self.ok('status', '--works', '[]')
        self.assertIn('a running: no open work, branch feat/a', panel)
        self.assertIn('a (maintainers/requests/doing/a.md): in doing on the work branch feat/a, with no open work '
                      'here', panel)  # fmt: skip
        self.assertNotIn('index out of date', panel)
        self.assertIn('em doing no branch de trabalho feat/a, sem trabalho aberto aqui',
                      self.ok('status', '--works', '[]', '--language', 'portuguese'))  # fmt: skip
        self.assertIn('branch feat/a', self.ok('status', '--doing', '--works', '[]'))
        self.assertEqual(self.raw('requests'), before)
        self.assertIn('request:a  to-do', self.ok('list'))

    def test_in_progress_reads_only_the_work_branches(self):
        """BR-5: qa, main and the branch checked out are not read, developer is from a work clone; a request in dev
        here keeps dev; one born in a branch, not here, is doing, one archived here is not; a branch with no index or
        an unreadable one holds none."""
        a = entry('request', 'a', 'to-do', ready=True)
        d = entry('request', 'd', 'dev')
        self.put(a, d)
        self.snap()
        self.on_branch('qa', moved(a, 'doing'))
        self.on_branch('feat/d', changed(d, status='doing', path='maintainers/requests/doing/d.md'))
        self.on_branch('feat/z', moved(entry('request', 'z', 'to-do'), 'doing'))
        self.put(entry('request', 'old', 'archived'))
        self.on_branch('feat/old', moved(entry('request', 'old', 'to-do'), 'doing'))
        tree = self.tree()
        tree['maintainers/requests/index.json'] = ('100644', '{')
        self.mini.commit(tree, self.mini.refs['refs/heads/developer'], ref='refs/remotes/origin/feat/broken')
        self.assertIn('request:a', self.ok('next'))
        doing = self.ok('status', '--doing', '--works', '[]')
        self.assertIn('branch feat/z', doing)
        self.assertNotIn('feat/d', doing)
        self.assertNotIn('feat/old', doing)
        self.mini.refs['refs/heads/feat/a'] = self.on_branch('feat/a', moved(a, 'doing'))
        self.mini.head = 'feat/a'
        self.assertIn('request:a', self.ok('next'))
        self.mini.head = 'developer'
        self.assertNotIn('request:a', self.ok('next'))
        self.mini.commit(self.tree(), ref='refs/remotes/origin/feat/a')
        self.assertIn('request:a', self.ok('next'))
        self.mini.head = 'feat/w'
        self.on_branch('developer', moved(a, 'doing'))
        self.assertNotIn('request:a', self.ok('next'))

    def test_in_progress_reads_the_checked_out_branch_when_its_remote_is_ahead(self):
        """index-moves-in-branch: the checkout of custom/, behind developer of its remote (the moves are pushed from a
        clone of custom/), reads origin/developer too: a request started there is doing; at the same commit as HEAD,
        or with no such ref, it is not read; a failing case: the start counted twice never happens."""
        a = entry('request', 'a', 'to-do', ready=True)
        self.put(a)
        self.snap()
        self.assertIn('request:a', self.ok('next'))
        self.mini.refs['refs/remotes/origin/developer'] = self.mini.refs['refs/heads/developer']
        self.assertIn('request:a', self.ok('next'))
        self.on_branch('developer', moved(a, 'doing'))
        self.assertNotIn('request:a', self.ok('next'))
        code, _out, err = self.ix('move', 'a', 'doing')
        self.assertEqual(code, 1)
        self.assertIn('request:a is doing on the work branch developer (origin/developer): in progress there', err)
        self.mini.refs['refs/heads/developer'] = self.mini.refs['refs/remotes/origin/developer']
        self.assertIn('request:a', self.ok('next'))

    def test_in_progress_a_put_back_after_the_start_makes_the_branch_stale(self):
        """BR-5: a request put back here after a branch started it (close --discard) is to-do again; started again in
        another branch after that, it is doing there."""
        a = entry('request', 'a', 'to-do', ready=True)
        started = moved(a, 'doing', at='2026-12-05T10:00:00Z')
        self.put(moved(started, 'to-do', at='2026-12-05T12:00:00Z'))
        self.snap()
        self.on_branch('feat/old', started)
        self.assertIn('request:a', self.ok('next'))
        self.on_branch('feat/new', moved(moved(started, 'to-do', at='2026-12-05T12:00:00Z'), 'doing',
                                         at='2026-12-05T13:00:00Z'))  # fmt: skip
        self.assertNotIn('request:a', self.ok('next'))
        self.assertIn('branch feat/new', self.ok('status', '--doing', '--works', '[]'))

    def test_in_progress_with_a_data_root_outside_its_repository(self):
        """BR-5: a repository whose top does not hold the data root reads no branch."""
        a = entry('request', 'a', 'to-do', ready=True)
        self.put(a)
        self.snap()
        self.on_branch('feat/a', moved(a, 'doing'))
        self.mini.top = str(self.base / 'elsewhere')
        self.assertIn('request:a', self.ok('next'))

    def test_the_permanent_branches_of_the_flow(self):
        """BR-5: the permanents of git-flow.json, read once; developer, qa and main without the table."""
        self.assertIn('developer', ix.permanent_branches())
        self.assertEqual(ix.permanent_branches(str(self.base / 'none.json')), ix.PERMANENT_DEFAULT)
        self.assertEqual(ix.index_items(b'{"items": 3}'), [])

    def test_history_git(self):
        """--git names the commit that first held each entry; an index that is not JSON in a commit is skipped."""
        self.write('maintainers/plans/planning/p.md', '# p\n')
        self.ok('add', 'plan', 'p', 'summary=P')
        first = self.snap(date='2026-12-02')
        index = self.root / 'plans' / 'index.json'
        good = index.read_bytes()
        index.write_text('{')
        self.snap(date='2026-12-03')
        index.write_bytes(good)
        with mock.patch.dict(os.environ, {'AIWP_INDEX_NOW': '2026-12-07T10:00:00Z'}):
            self.ok('drop', 'p')
        second = self.snap(date='2026-12-07')
        lines = self.ok('history', 'p', '--git').splitlines()
        self.assertEqual(lines[0], f'{NOW}  status  - -> planning  {first[:7]} 2026-12-02')
        self.assertEqual(lines[1], f'2026-12-07T10:00:00Z  status  planning -> dropped  {second[:7]} 2026-12-07')

    def flow(self, repo):
        """A repository of the git flow at repo (a .git folder; its refs in the model): main and qa at one commit,
        then developer one commit ahead; returns that commit."""
        (repo / '.git').mkdir(parents=True, exist_ok=True)
        start = self.mini.commit({}, date='2026-11-01', ref='refs/heads/main')
        self.mini.refs['refs/heads/qa'] = start
        return self.mini.commit({'a': ('100644', 'a')}, start, date='2026-11-02', ref='refs/heads/developer')

    def test_show_and_reached(self):
        """A request of projects/acme/api in dev: not in qa yet, then reached with its oldest version tag; --at; a
        repository outside the flow; a name that leaves the workspace; one not found."""
        sha = self.flow(self.base / 'projects' / 'acme' / 'api')
        repos = [{'name': 'acme/api', 'sha': sha}]
        self.put(entry('request', 'login', 'dev', repos=repos), entry('request', 'bare', 'dev'),
                 entry('request', 'ghost', 'dev', repos=[{'name': 'acme/gone', 'sha': sha}]))  # fmt: skip
        self.assertEqual(self.ok('reached', 'qa'), 'request:bare  stays: no repos recorded\nrequest:ghost  stays: '
                         'acme/gone (no such repository or commit here)\nrequest:login  stays: acme/api (not in qa '
                         'yet)\n')  # fmt: skip
        out = self.ok('show', 'login')
        self.assertIn(f'repo: acme/api {sha[:12]} no tag yet\n', out)
        self.assertIn('missing: acme/api (not in qa yet): it stays in dev until every one is in qa\n', out)
        self.mini.refs['refs/remotes/origin/qa'] = sha
        self.mini.refs['refs/tags/v1.1.0-rc.1'] = sha
        self.mini.refs['refs/tags/v1.1.0'] = self.mini.commit({}, sha, date='2026-11-03', ref=None)
        self.mini.refs['refs/tags/checkpoint'] = sha
        rows = {row['name']: row['reached'] for row in json.loads(self.ok('reached', 'qa', '--json'))}
        self.assertEqual(rows, {'bare': False, 'ghost': False, 'login': True})
        self.assertIn('request:login  reached qa\n', self.ok('reached', 'qa'))
        self.assertEqual(json.loads(self.ok('show', 'login', '--json'))['repos'],
                         [{'name': 'acme/api', 'sha': sha, 'tag': 'v1.1.0-rc.1', 'state': 'in'}])  # fmt: skip
        self.assertEqual(self.ok('reached', 'main', '--at', f'acme/api={sha}'), 'requests in qa: none\n')
        del self.mini.refs['refs/heads/qa'], self.mini.refs['refs/remotes/origin/qa']
        self.assertEqual(self.ok('reached', 'qa').splitlines()[-1],
                         'request:login  stays: every repository is outside the git flow')  # fmt: skip
        self.assertIsNone(ix.repo_location(str(self.base), '../acme/api'))

    def test_self_repo(self):
        """--self-repo: the repository holding the data root answers for its name, whatever its folder is called;
        without it, or untracked there, the name is looked up in the workspace and not found."""
        sha = self.flow(self.base)
        self.mini.refs['refs/remotes/origin/qa'] = sha
        repos = [{'name': 'claude-cli-agents-workspace', 'sha': sha}]
        self.put(entry('request', 'merged', 'dev', repos=repos))
        self.assertIn('missing: claude-cli-agents-workspace (no such repository or commit here)',
                      self.ok('show', 'merged'))  # fmt: skip
        own = ('--self-repo', 'claude-cli-agents-workspace')
        out = self.ok(*own, 'show', 'merged')
        self.assertIn(f'repo: claude-cli-agents-workspace {sha[:12]} no tag yet\n', out)
        self.assertNotIn('missing:', out)
        self.assertEqual(self.ok(*own, 'reached', 'qa'), 'request:merged  reached qa\n')
        self.mini.tracked = False
        self.assertIn('stays: claude-cli-agents-workspace (no such', self.ok(*own, 'reached', 'qa'))
        for argv in (('--self-repo', '../x', 'list'), ('--self-repo', 'a.md', 'list'), (*own, *own, 'list')):
            with self.subTest(argv=argv):
                self.assertEqual(self.ix(*argv)[0], 2)

    def shape(self, *argv):
        """Runs shape on developer's tip; returns (exit code, stdout + stderr)."""
        code, out, err = self.ix('shape', 'developer', *argv)
        return code, out + err

    def test_shape(self):
        """A move alone: ok; the same move with its content changed, a file beside it, another entry changed, a
        changed mode, an index that is not JSON or not an index: each named; a merge commit and no commit refused."""
        self.write('maintainers/README.md', '# maintainers\n')
        for name in ('r', 'o'):
            self.write(f'maintainers/requests/to-do/{name}.md', f'# {name}\n')
            self.ok('add', 'request', name, f'summary={name}', 'ready=true')
        base = self.snap()
        self.ok('move', 'r', 'doing')
        moved_tree = self.tree()
        self.snap()
        self.assertEqual(
            self.shape('r', '--to', 'doing'),
            (0, f'shape: ok {self.mini.refs["refs/heads/developer"][:12]} (request:r)\n'),
        )
        self.assertEqual(self.shape('nope')[0], 2)
        cases = [
            ({'maintainers/requests/doing/r.md': ('100644', b'# r, edited\n')}, 'is not a pure rename'),
            ({'maintainers/notes.md': ('100644', b'x\n')}, 'maintainers/notes.md: changed by the commit'),
            ({'maintainers/requests/doing/r.md': ('100755', b'# r\n')}, 'is not a regular file on both sides'),
            ({'maintainers/requests/index.json': ('100644', b'{')}, 'not valid JSON'),
            ({'maintainers/requests/index.json': ('100644', b'[]')}, 'not an index'),
            (
                {'maintainers/requests/index.json': ('120000', moved_tree['maintainers/requests/index.json'][1])},
                'maintainers/requests/index.json: not a regular file',
            ),
        ]
        for extra, expect in cases:
            with self.subTest(expect=expect):
                self.mini.commit({**moved_tree, **extra}, base)
                code, out = self.shape('r', '--to', 'doing')
                self.assertEqual(code, 1, out)
                self.assertIn(expect, out)
        other = json.loads(moved_tree['maintainers/requests/index.json'][1])
        for item in other['items']:
            if item['name'] == 'o':
                item['summary'] = 'changed'
        self.mini.commit({**moved_tree, 'maintainers/requests/index.json': ('100644', json.dumps(other))}, base)
        self.assertIn('request:o: its entry changed', self.shape('r')[1])
        self.mini.commit(moved_tree, base, base)
        self.assertIn('has 2 parents', self.shape('r')[1])
        self.mini.refs['refs/heads/developer'] = 'f' * 40
        self.assertEqual(self.shape('r')[0], 2)

    def test_shape_step(self):
        """product-urgent-fixes BR-3: a step record alone (set --step) is ok; another field, another step, a field of
        the step that is not status or effort, a history entry that is not the step's, a change with no entry, its
        file changed and no change at all: each named; --step with another option or a second name: usage."""
        self.write('maintainers/requests/to-do/r.md', '## 11. Steps and effort\n### step1: a\n### step2: b\n')
        self.ok('add', 'request', 'r', 'summary=r', 'ready=true',
                'steps=[{"id": "step1", "profile": ["developer"], "model": "m", "effort": "high", '
                '"status": "pending"}, {"id": "step2", "profile": ["developer"], "model": "m", "effort": "low", '
                '"status": "pending"}]')  # fmt: skip
        base = self.snap()
        self.ok('set', 'r', '--step', 'step1', 'status=doing', 'effort=xhigh', f'base={BASE_SHA}')
        recorded = self.tree()
        self.snap()
        code, out = self.shape('r', '--step', 'step1')
        self.assertEqual(code, 0, out)
        self.assertIn('shape: ok', out)
        self.assertIn('step step1 changed, not step step2', self.shape('r', '--step', 'step2')[1])
        index = 'maintainers/requests/index.json'

        def changed(edit):
            """The recorded tree with the entry of r edited."""
            data = json.loads(recorded[index][1])
            edit(next(item for item in data['items'] if item['name'] == 'r'))
            return {**recorded, index: ('100644', json.dumps(data).encode())}

        cases = [
            (changed(lambda item: item.update(summary='x')), 'field summary changed'),
            (changed(lambda item: item['steps'][1].update(status='done')), 'step step2 changed, not step step1'),
            (changed(lambda item: item['steps'][0].update(model='other')), 'field model of step step1 changed'),
            (
                changed(lambda item: item['history'].append({'at': NOW, 'event': 'status', 'from': 'a', 'to': 'b'})),
                'not an entry of step step1',
            ),
            (changed(lambda item: item['history'].pop()), 'the change of effort of step step1 has no history entry'),
            (
                changed(lambda item: item['steps'][0].update(effort='high')),
                'history records a change of effort of step step1 the step does not hold',
            ),
            (
                {**recorded, 'maintainers/requests/to-do/r.md': ('100644', b'# edited\n')},
                'its file maintainers/requests/to-do/r.md changed',
            ),
        ]
        for tree, expect in cases:
            with self.subTest(expect=expect):
                self.mini.commit(tree, base)
                code, out = self.shape('r', '--step', 'step1')
                self.assertEqual(code, 1, out)
                self.assertIn(expect, out)
        self.mini.commit({**self.mini.commits[base]['tree'], 'maintainers/x.md': ('100644', b'x\n')}, base)
        code, out = self.shape('r', '--step', 'step1')
        self.assertEqual(code, 1, out)
        self.assertIn('history must keep its entries and gain those of the step record', out)
        self.assertIn('maintainers/x.md: changed by the commit', out)
        for argv in (('r', '--step', 'step1', '--to', 'doing'), ('r', 'x', '--step', 'step1')):
            with self.subTest(argv=argv):
                self.assertEqual(self.shape(*argv)[0], 2)

    def test_shape_step_base_and_sha(self):
        """multi-step-requests BR-2: a step record that sets base or sha alone has no history entry and is ok; base
        changed on another step, or a history entry with no change of status or effort, is named."""
        self.write('maintainers/requests/doing/r.md', request_text(2))
        self.put(entry('request', 'r', 'doing', steps=steps_of('doing', 'pending')), files=False)
        base = self.snap()
        self.ok('set', 'r', '--step', 'step1', f'sha={DONE_SHA}', f'base={BASE_SHA}')
        recorded = self.tree()
        self.snap()
        code, out = self.shape('r', '--step', 'step1')
        self.assertEqual(code, 0, out)
        index = 'maintainers/requests/index.json'
        data = json.loads(recorded[index][1])
        data['items'][0]['steps'][1]['base'] = json.loads(BASE_SHA)
        self.mini.commit({**recorded, index: ('100644', json.dumps(data).encode())}, base)
        self.assertIn('step step2 changed, not step step1', self.shape('r', '--step', 'step1')[1])
        data = json.loads(recorded[index][1])
        data['items'][0]['history'].append({'at': NOW, 'event': 'effort', 'from': 'medium', 'to': 'high',
                                            'step': 'step1'})  # fmt: skip
        self.mini.commit({**recorded, index: ('100644', json.dumps(data).encode())}, base)
        self.assertIn('history records a change of effort of step step1 the step does not hold',
                      self.shape('r', '--step', 'step1')[1])  # fmt: skip
        done = json.loads(recorded[index][1])
        done['items'][0]['steps'][0]['status'] = 'done'
        parent = self.mini.commit({**recorded, index: ('100644', json.dumps(done).encode())}, base)
        for field, value in (('sha', None), ('sha', json.loads(BASE_SHA)), ('base', None)):
            with self.subTest(field=field, value=value):
                data = json.loads(json.dumps(done))
                if value is None:
                    del data['items'][0]['steps'][0][field]
                else:
                    data['items'][0]['steps'][0][field] = value
                self.mini.commit({**recorded, index: ('100644', json.dumps(data).encode())}, parent)
                code, out = self.shape('r', '--step', 'step1')
                self.assertEqual(code, 1, out)
                self.assertIn(f'{field} of step step1 changed, and the step is done', out)

    def test_shape_steps(self):
        """multi-step-requests BR-8: a steps change of a running request (set steps=) with its file's headings is ok;
        another field, a step done changed, a history entry missing or extra, another file, a request not in doing:
        each named; --steps with another option or name: usage."""
        self.write('maintainers/requests/doing/r.md', request_text(2))
        done = steps_of('done', 'pending')
        done[0]['sha'] = json.loads(DONE_SHA)
        self.put(entry('request', 'r', 'doing', steps=done), files=False)
        base = self.snap()
        self.write('maintainers/requests/doing/r.md', request_text(3))
        self.ok('set', 'r', f'steps={json.dumps(done + steps_of("pending", "pending", "pending")[2:])}')
        recorded = self.tree()
        self.snap()
        code, out = self.shape('r', '--steps')
        self.assertEqual(code, 0, out)
        index = 'maintainers/requests/index.json'

        def edited(edit):
            """The recorded tree with the entry of r edited."""
            data = json.loads(recorded[index][1])
            edit(data['items'][0])
            return {**recorded, index: ('100644', json.dumps(data).encode())}

        cases = [
            (edited(lambda item: item.update(summary='x')), 'field summary changed'),
            (edited(lambda item: item['steps'][0].update(effort='high')), 'step step1 is done in the parent and'),
            (edited(lambda item: item['steps'].pop(0)), 'step step1 is done in the parent and'),
            (edited(lambda item: item['steps'][1].update(status='done')), 'step step2 changed its status (from'),
            (edited(lambda item: item['steps'][2].update(status='done')), 'step step3 changed its status (a new'),
            (edited(lambda item: item['history'].pop()), 'history must gain one entry {"at", "event": "steps"'),
            (
                edited(lambda item: item['history'].append({'at': NOW, 'event': 'steps', 'from': 'a', 'to': 'b'})),
                'history must gain one entry',
            ),
            (edited(lambda item: item['history'].pop(0)), 'history must keep its entries as they were'),
            ({**recorded, 'maintainers/x.md': ('100644', b'x\n')}, 'maintainers/x.md: changed by the commit'),
            (
                {**recorded, 'maintainers/requests/doing/r.md': ('100755', b'x\n')},
                'is not edited in place as a regular file',
            ),
            (self.mini.commits[base]['tree'], 'its steps did not change'),
        ]
        for tree, expect in cases:
            with self.subTest(expect=expect):
                self.mini.commit(tree, base)
                code, out = self.shape('r', '--steps')
                self.assertEqual(code, 1, out)
                self.assertIn(expect, out)
        same_ids = edited(lambda item: (item['steps'].pop(), item['history'].pop(), item['steps'][1].update(
            effort='high')))  # fmt: skip
        self.mini.commit({**same_ids, 'maintainers/requests/doing/r.md': ('100644', request_text(2).encode())}, base)
        code, out = self.shape('r', '--steps')
        self.assertEqual(code, 0, out)
        for argv in (('r', '--steps', '--step', 'step1'), ('r', 'x', '--steps'), ('r', '--steps', '--to', 'doing')):
            with self.subTest(argv=argv):
                self.assertEqual(self.shape(*argv)[0], 2)

    def test_shape_steps_of_a_request_not_running(self):
        """A steps change is of a request in doing: one in to-do is named."""
        self.write('maintainers/requests/to-do/r.md', request_text(1))
        self.put(entry('request', 'r', 'to-do', steps=steps_of('pending')), files=False)
        self.snap()
        self.write('maintainers/requests/to-do/r.md', request_text(2))
        self.ok('set', 'r', f'steps={json.dumps(steps_of("pending", "pending"))}')
        self.snap()
        code, out = self.shape('r', '--steps')
        self.assertEqual(code, 1, out)
        self.assertIn('is to-do: a steps change is of a request in doing', out)

    def test_steps_reset_and_its_shape(self):
        """multi-step-requests BR-8: steps-reset on the model of git (an ancestor of HEAD kept, a sha the clone lacks
        reset), its commit ok by shape --reset; base kept, a step pending changed, a history entry missing, its file
        changed and no reset at all: each named."""
        self.write('maintainers/requests/doing/r.md', request_text(3))
        clone = self.base / 'billing-api'
        clone.mkdir()
        kept = self.mini.commit({'a': ('100644', 'a')}, date='2026-11-01', ref='refs/heads/feat/x')
        self.mini.refs['HEAD'] = kept
        steps = steps_of('done', 'done', 'pending')
        steps[0].update(base=[{'name': 'billing-api', 'sha': kept}], sha=[{'name': 'billing-api', 'sha': kept}])
        steps[1].update(base=[{'name': 'billing-api', 'sha': kept}], sha=json.loads(DONE_SHA))
        self.put(entry('request', 'r', 'doing', steps=steps), files=False)
        base = self.snap()
        out = self.ok('steps-reset', 'r', '--at', f'billing-api={clone}')
        self.assertEqual(
            out, f'reset: request:r step2 done -> pending: billing-api {"b" * 12} not in the work branch\n'
        )
        recorded = self.tree()
        self.snap()
        code, out = self.shape('r', '--reset')
        self.assertEqual(code, 0, out)
        index = 'maintainers/requests/index.json'

        def edited(edit):
            """The recorded tree with the entry of r edited."""
            data = json.loads(recorded[index][1])
            edit(data['items'][0])
            return {**recorded, index: ('100644', json.dumps(data).encode())}

        cases = [
            (
                edited(lambda item: item['steps'][1].update(base=steps[1]['base'])),
                'step step2 changed, not a step done',
            ),
            (edited(lambda item: item['steps'][2].update(effort='high')), 'step step3 changed, not a step done'),
            (edited(lambda item: item['history'].pop()), 'history must gain one entry'),
            (edited(lambda item: item.update(summary='x')), 'field summary changed'),
            (edited(lambda item: item['steps'].pop()), 'its steps changed their ids, number or order'),
            (edited(lambda item: item['history'].pop(0)), 'history must keep its entries as they were'),
            ({**recorded, 'maintainers/requests/doing/r.md': ('100644', b'x\n')}, 'its file'),
            (self.mini.commits[base]['tree'], 'no step went back to pending'),
        ]
        for tree, expect in cases:
            with self.subTest(expect=expect):
                self.mini.commit(tree, base)
                code, out = self.shape('r', '--reset')
                self.assertEqual(code, 1, out)
                self.assertIn(expect, out)
        self.assertEqual(self.shape('r', '--reset', '--steps')[0], 2)

    def test_shape_repair(self):
        """multi-step-requests BR-10: the commit of a repair is ok by shape --to doing --repair; with no --repair it is
        not an allowed transition; the reason taken out, every step done, the request not from dev: each named;
        --repair with no --to doing, with --add or two names: usage."""
        self.write('maintainers/requests/dev/r.md', request_text(2))
        self.put(entry('request', 'r', 'dev', steps=steps_of('done', 'pending')), files=False)
        base = self.snap()
        self.ok('move', 'r', 'doing', '--repair', '--reason', 'merged after step1')
        recorded = self.tree()
        self.snap()
        code, out = self.shape('r', '--to', 'doing', '--repair')
        self.assertEqual(code, 0, out)
        self.assertIn('dev -> doing is not an allowed transition', self.shape('r', '--to', 'doing')[1])
        index = 'maintainers/requests/index.json'

        def edited(edit):
            """The recorded tree with the entry of r edited."""
            data = json.loads(recorded[index][1])
            edit(data['items'][0])
            return {**recorded, index: ('100644', json.dumps(data).encode())}

        cases = [
            (edited(lambda item: item['history'][-1].pop('reason')), 'holds its reason, and this one has none'),
            (edited(lambda item: item['steps'][1].update(status='done')), 'every step is done'),
        ]
        for tree, expect in cases:
            with self.subTest(expect=expect):
                self.mini.commit(tree, base)
                code, out = self.shape('r', '--to', 'doing', '--repair')
                self.assertEqual(code, 1, out)
                self.assertIn(expect, out)
        self.write('maintainers/requests/to-do/t.md', request_text(2))
        self.put(entry('request', 't', 'to-do', ready=True, steps=steps_of('pending', 'pending')), files=False)
        start = self.snap()
        self.ok('move', 't', 'doing')
        self.mini.commit(self.tree(), start)
        self.assertIn('to-do -> doing is not a repair', self.shape('t', '--to', 'doing', '--repair')[1])
        for argv in (('r', '--repair'), ('r', '--to', 'dev', '--repair'), ('r', 't', '--to', 'doing', '--repair'),
                     ('r', '--to', 'doing', '--repair', '--add')):  # fmt: skip
            with self.subTest(argv=argv):
                self.assertEqual(self.shape(*argv)[0], 2)


LEGEND = '🔵 running · 🔴 high · 🟡 medium · 🟢 low · ⚪ no criticality'
NO_GIT = f'Index: not in a git repository · {LEGEND}'
DECIDE = 'to decide: its open decisions, by you'
TAX_REPORT_ROW = (
    '| ⚪ | 3 | — | maintainers/requests/to-do/tax-report.md | the tax-report request — to decide: nothing, it waits '
    'for billing-sync to leave doing |'
)
REFUND_ROW = (
    '| 🟡 | 2 | medium | maintainers/requests/to-do/refund-flow.md | the refund-flow request — depends on audit-trail '
    f'(to-do); {DECIDE}; to decide: nothing, it waits for audit-trail (to-do) |'
)
BILLING_SYNC_RUNNING = 'billing-sync running: session rq-billing-sync, step2, branch feat/billing-sync'
BILLING_SYNC_ROW = (
    '| 🔵 | billing-sync | maintainers/requests/doing/billing-sync.md | the billing-sync request | '
    '2026-12-05-billing-sync; branch feat/billing-sync; clones billing-api, custom; '
    'step2, 2 of 5 effort units, 40% |'
)
LOGIN_SSO_ROW = (
    '| 🔵 | login-sso | maintainers/requests/doing/login-sso.md | the login-sso request | '
    'no open work; branch -; clones none; no steps in the index |'
)
PAY_API_ROW = (
    '| ⚪ | pay-api | maintainers/requests/dev/pay-api.md | the pay-api request | '
    'repo acme/api abc1234 no tag yet; '
    'missing: acme/api (no such repository or commit here): it stays in dev until every one is in qa |'
)
GONE_Z_ROW = (
    '| ⚪ | gone-z | maintainers/archive/dropped/gone-z.md | the gone-z request | since 2026-12-05; '
    'reason absorbed; by invoice-export |'
)


class Status(Base):
    """status: the pending panel and the views by status of /new-request --status, byte for byte, in the person's
    language, --json, and the refusals (new-request-status-script AC-1 to AC-5, status-panel-layout AC-1 to AC-3)."""

    WORKS = json.dumps([
        {'work': '2026-12-05-billing-sync', 'request': 'maintainers/requests/doing/billing-sync.md',
         'clones': ['billing-api', 'custom'], 'session': 'rq-billing-sync', 'running': True},
        {'work': '2026-12-06-stale', 'request': 'maintainers/requests/doing/gone-work.md', 'clones': []},
    ])  # fmt: skip
    NAMES = ('/caw-request', 'caw-work.sh status', '/caw-new-request')

    def fixture(self):
        """Requests in every status, eligible and not, two groups, a doing with an open work and one with none, every
        criticality and none, an eligible one whose order of next is not the order of the names (archive-csv, low
        priority, after ledger-csv), plans per status (three in planning, one with no criticality whose name sorts
        first), and an archive with a recent drop, a recent archive and an old one."""
        steps = [{'id': 'step1', 'profile': ['developer'], 'model': 'claude-opus-5-5', 'effort': 'medium',
                  'status': 'done'},
                 {'id': 'step2', 'profile': ['developer'], 'model': 'claude-opus-5-5', 'effort': 'high',
                  'status': 'doing'}]  # fmt: skip
        self.put(
            entry('request', 'invoice-export', 'to-do', ready=True, focus='billing', priority='high', round=1,
                  criticality='high'),
            entry('request', 'ledger-csv', 'to-do', ready=True, focus='billing', criticality='low'),
            entry('request', 'archive-csv', 'to-do', ready=True, focus='billing', priority='low'),
            entry('request', 'login-audit', 'to-do', ready=True),
            entry('request', 'audit-trail', 'to-do'),
            entry('request', 'refund-flow', 'to-do', focus='billing', criticality='medium',
                  after=[{'name': 'audit-trail', 'order': 'required'}]),
            entry('request', 'tax-report', 'to-do', ready=True, focus='billing', notWith=['billing-sync']),
            entry('request', 'billing-sync', 'doing', focus='billing', branch='feat/billing-sync', steps=steps,
                  criticality='high'),
            entry('request', 'login-sso', 'doing'),
            entry('request', 'pay-api', 'dev', repos=[{'name': 'acme/api', 'sha': 'abc1234'}]),
            entry('request', 'pay-ui', 'qa'),
            entry('request', 'pay-db', 'main'),
            entry('plan', 'plan-a', 'planning', criticality='low'),
            entry('plan', 'plan-c', 'planning', focus='billing', criticality='high'),
            entry('plan', 'plan-0', 'planning', focus='billing'),
            entry('plan', 'plan-b', 'promoted', request='pay-api'),
            entry('request', 'old-x', 'archived', since='2026-11-01'),
            entry('request', 'new-y', 'archived', since='2026-12-04'),
            entry('request', 'gone-z', 'dropped', since='2026-12-05', reason='absorbed', by='invoice-export'),
        )  # fmt: skip

    def status(self, *argv, names=NAMES, works=WORKS):
        """Runs status with the names a wrapper passes and the open works; returns (exit code, stdout, stderr)."""
        extra = []
        if names:
            extra = ['--run-command', names[0], '--works-source', names[1], '--plan-command', names[2]]
        out, err = io.StringIO(), io.StringIO()
        tail = ['--works', works] if works is not None else []
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ix.main(['--root', str(self.root), *extra, 'status', *tail, *argv])
        return code, out.getvalue(), err.getvalue()

    PANEL = f"""\
{NO_GIT}

**Requests (group -)**

| | Order | Criticality | Path | Summary |
| --- | --- | --- | --- | --- |
| 🔵 | 1 | — | login-sso running: no open work, branch - | the login-sso request |
| ⚪ | 2 | — | maintainers/requests/to-do/login-audit.md | the login-audit request |

**Blocked and pending without a request (group -)**

| | Order | Criticality | Path | Summary |
| --- | --- | --- | --- | --- |
| 🟢 | 1 | low | maintainers/plans/planning/plan-a.md | the plan-a plan — no request |
| ⚪ | 2 | — | maintainers/requests/to-do/audit-trail.md | the audit-trail request — {DECIDE} |

**Requests (group billing)**

| | Order | Criticality | Path | Summary |
| --- | --- | --- | --- | --- |
| 🔵 | 1 | high | {BILLING_SYNC_RUNNING} | the billing-sync request |
| 🔴 | 2 | high | maintainers/requests/to-do/invoice-export.md | the invoice-export request |
| 🟢 | 3 | low | maintainers/requests/to-do/ledger-csv.md | the ledger-csv request |
| ⚪ | 4 | — | maintainers/requests/to-do/archive-csv.md | the archive-csv request |

**Blocked and pending without a request (group billing)**

| | Order | Criticality | Path | Summary |
| --- | --- | --- | --- | --- |
| 🔴 | 1 | high | maintainers/plans/planning/plan-c.md | the plan-c plan — no request |
{REFUND_ROW}
{TAX_REPORT_ROW}
| ⚪ | 4 | — | maintainers/plans/planning/plan-0.md | the plan-0 plan — no request |

**With you**

- maintainers/requests/to-do/audit-trail.md — the audit-trail request (asked 2026-12-01)
- maintainers/requests/to-do/refund-flow.md — the refund-flow request (asked 2026-12-01)

**Dead sessions**

- login-sso (maintainers/requests/doing/login-sso.md): in doing with no open work (index out of date)
- 2026-12-06-stale (gone-work): its request is not in the index (index out of date)

**Next to run**

- `login-sso running: no open work, branch -`
- `{BILLING_SYNC_RUNNING}`
- Request: `/caw-request invoice-export`, in a new session
- Plan: `/caw-new-request plan-c` turns it into a request (or the architect)
"""

    EXPECTED = {
        (): PANEL,
        ('--open',): PANEL,
        ('--doing',): f"""\
{NO_GIT}

**In progress**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
{BILLING_SYNC_ROW}
{LOGIN_SSO_ROW}

Other statuses: requests to-do 7, dev 1, qa 1, main 1; plans planning 3, promoted 1
""",
        ('--done',): f"""\
{NO_GIT}

**dev**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
{PAY_API_ROW}

**qa**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
| ⚪ | pay-ui | maintainers/requests/qa/pay-ui.md | the pay-ui request | no sha recorded |

**main**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
| ⚪ | pay-db | maintainers/requests/main/pay-db.md | the pay-db request | no sha recorded |

Other statuses: requests to-do 7, doing 2; plans planning 3, promoted 1
""",
        ('--archive', '7'): f"""\
{NO_GIT}

The last 7 days (since 2026-11-29 or later)

**Archived**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
| ⚪ | new-y | maintainers/archive/requests/new-y.md | the new-y request | since 2026-12-04 |

**Dropped**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
{GONE_Z_ROW}

Other statuses: requests to-do 7, doing 2, dev 1, qa 1, main 1; plans planning 3, promoted 1
""",
    }  # fmt: skip

    def test_each_view_twice_byte_for_byte(self):
        """status-panel-layout AC-1: each view, run twice, prints the same bytes, the expected ones; --open is the
        panel of --status; the clock moves only --archive."""
        self.fixture()
        for argv, expected in self.EXPECTED.items():
            with self.subTest(view=argv):
                first, second = self.status(*argv), self.status(*argv)
                self.assertEqual(first, second)
                self.assertEqual(first, (0, expected, ''))
        with mock.patch.dict(os.environ, {'AIWP_INDEX_NOW': '2026-12-20T10:00:00Z'}):
            for argv in ((), ('--doing',), ('--open',), ('--done',)):
                self.assertEqual(self.status(*argv)[1], self.EXPECTED[argv], argv)
            self.assertIn('\n\nNothing to show.\n\n', self.status('--archive', '7')[1])

    def test_labels_in_the_language_given(self):
        """status-panel-layout AC-2, BR-5, status-panel AC-24: --language portuguese turns every label, title and
        text of the views into Portuguese, and Spanish into Spanish (the tails, the running word, the criticality
        words, the work, the step, the Detail cells, the missing of --done, the line of a data root with no index);
        the statuses, the summaries, names, paths and shas stay as they are; any other language, or none, is
        English."""
        self.fixture()
        code, out, err = self.status('--language', 'portuguese')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(
            out.splitlines()[:6],
            [
                'Índice: fora de um repositório git · 🔵 em execução · 🔴 alta · 🟡 média · 🟢 baixa · ⚪ sem '
                'criticidade',
                '',
                '**Requests (grupo -)**',
                '',
                '| | Ordem | Criticidade | Caminho | Sumário |',
                '| --- | --- | --- | --- | --- |',
            ],
        )
        for line in (
            '**Bloqueios e pendências sem request (grupo billing)**',
            '| 🔴 | 1 | alta | maintainers/plans/planning/plan-c.md | the plan-c plan — sem request |',
            '| 🟡 | 2 | média | maintainers/requests/to-do/refund-flow.md | the refund-flow request — depende de '
            'audit-trail (to-do); a decidir: as decisões em aberto, por você; a decidir: nada, espera audit-trail '
            '(to-do) |',
            '| ⚪ | 3 | — | maintainers/requests/to-do/tax-report.md | the tax-report request — a decidir: nada, '
            'espera billing-sync sair de doing |',
            '| 🔵 | 1 | — | login-sso em execução: nenhum trabalho aberto, branch - | the login-sso request |',
            '| 🔵 | 1 | alta | billing-sync em execução: sessão rq-billing-sync, step2, branch '
            'feat/billing-sync | the billing-sync request |',
            '**Com você**',
            '- maintainers/requests/to-do/audit-trail.md — the audit-trail request (perguntado em 2026-12-01)',
            '**Sessões mortas**',
            '- login-sso (maintainers/requests/doing/login-sso.md): em doing sem trabalho aberto (índice '
            'desatualizado)',
            '**Próximo a rodar**',
            '- Request: `/caw-request invoice-export`, numa sessão nova',
        ):
            self.assertIn(f'\n{line}\n', out)
        doing = self.status('--doing', '--language', 'portuguese')[1]
        done = self.status('--done', '--language', 'portuguese')[1]
        archive = self.status('--archive', '7', '--language', 'portuguese')[1]
        cases = (
            (doing, '| 🔵 | billing-sync | maintainers/requests/doing/billing-sync.md | the billing-sync request | '
                    '2026-12-05-billing-sync; branch feat/billing-sync; clones billing-api, custom; step2, 2 de 5 '
                    'unidades de esforço, 40% |'),
            (doing, '| 🔵 | login-sso | maintainers/requests/doing/login-sso.md | the login-sso request | nenhum '
                    'trabalho aberto; branch -; clones nenhum; sem steps no índice |'),
            (done, '| ⚪ | pay-api | maintainers/requests/dev/pay-api.md | the pay-api request | repo acme/api abc1234 '
                   'sem tag ainda; falta: acme/api (repositório ou commit inexistente aqui): fica em dev até todos '
                   'estarem em qa |'),
            (done, '| ⚪ | pay-ui | maintainers/requests/qa/pay-ui.md | the pay-ui request | nenhum sha registrado |'),
            (archive, 'Os últimos 7 dias (desde 2026-11-29)'),
            (archive, '| ⚪ | gone-z | maintainers/archive/dropped/gone-z.md | the gone-z request | desde 2026-12-05; '
                      'motivo absorbed; por invoice-export |'),
        )  # fmt: skip
        for view, line in cases:
            self.assertIn(f'\n{line}\n', view)
        self.assertTrue(
            out.endswith(
                '\n\n**Próximo a rodar**\n\n- `login-sso em execução: nenhum trabalho aberto, '
                'branch -`\n- `billing-sync em execução: sessão rq-billing-sync, step2, branch '
                'feat/billing-sync`\n- Request: `/caw-request invoice-export`, numa sessão nova\n- '
                'Plano: `/caw-new-request plan-c` o transforma em request (ou o architect)\n'
            )
        )
        for english in ('Order', 'Criticality', 'Path', 'Summary', 'Blocked', 'Next to run', 'Other statuses',
                        'in a new session', 'no request', 'no criticality', 'to decide', 'depends on', 'running',
                        'With you', 'Dead sessions', 'out of date', 'asked', 'high', 'medium', ' low',
                        'no open work', 'effort units', 'no steps', 'no tag yet', 'no sha', 'missing:',
                        'it stays in', 'since ', 'reason ', 'by invoice', 'The last'):  # fmt: skip
            for view in (out, doing, done, archive):
                self.assertNotIn(english, view)
        self.assertEqual(self.status('--language', 'pt-BR')[1], out)
        self.assertEqual(self.status('--language', 'Português (Brasil)')[1], out)
        spanish = self.status('--doing', '--language', 'español')[1]
        self.assertIn('**En curso**\n\n| | Nombre | Ruta | Resumen | Detalle |\n', spanish)
        self.assertTrue(spanish.endswith('Otros status: requests to-do 7, dev 1, qa 1, main 1; planes planning 3, '
                                         'promoted 1\n'))  # fmt: skip
        for other in ('english', 'japanese', '', 'esperanto'):
            self.assertEqual(self.status('--language', other)[1], self.PANEL, other)
        self.assertEqual(
            [ix.language_code(v) for v in ('Portuguese', 'pt', 'pt_br', 'Spanish', 'es-AR', 'castellano', 'Estonian',
                                           'ptx', None)],
            ['pt', 'pt', 'pt', 'es', 'es', 'es', 'en', 'en', 'en'],
        )  # fmt: skip

    def test_json_holds_every_item_and_ignores_the_language(self):
        """new-request-status-script AC-2, status-panel-layout AC-3: one document with version and every item of
        the view, with its group, order, reason and source; the run of the first of next; --language changes none
        of it."""
        self.fixture()
        counts = {(): 7, ('--doing',): 2, ('--open',): 9, ('--done',): 3, ('--archive', '7'): 2}
        for argv, expected in self.EXPECTED.items():
            with self.subTest(view=argv):
                code, out, err = self.status(*argv, '--json')
                self.assertEqual((code, err), (0, ''))
                self.assertEqual(self.status(*argv, '--json', '--language', 'portuguese')[1], out)
                document = json.loads(out)
                self.assertEqual((document['version'], len(document['items'])), (1, counts[argv]))
                for item in document['items']:
                    self.assertTrue({'section', 'group', 'order', 'reason', 'source'} <= set(item), item)
                    self.assertIn(item['name'], expected)
        document = json.loads(self.status('--json')[1])
        self.assertEqual(document['view'], 'status')
        self.assertEqual(document['run'], '/caw-request invoice-export')
        self.assertEqual(
            [(i['section'], i['group'], i['order'], i['name']) for i in document['items']],
            [('next', '-', 1, 'login-audit'), ('next', 'billing', 1, 'invoice-export'),
             ('next', 'billing', 2, 'ledger-csv'), ('next', 'billing', 3, 'archive-csv'),
             ('left out', '-', 1, 'audit-trail'),
             ('left out', 'billing', 1, 'refund-flow'), ('left out', 'billing', 2, 'tax-report')],
        )  # fmt: skip
        refund = next(i for i in document['items'] if i['name'] == 'refund-flow')
        self.assertEqual(refund['reason'], ['ready is not true', 'required audit-trail is to-do'])
        self.assertEqual(refund['source'], ['index list', 'index eligible'])
        self.assertEqual(document['counts'], {'request': {'doing': 2, 'dev': 1, 'qa': 1, 'main': 1},
                                              'plan': {'planning': 3, 'promoted': 1}})  # fmt: skip
        self.assertEqual(
            set(document['items'][0]),
            {'section', 'group', 'order', 'kind', 'name', 'status', 'summary', 'reason', 'source', 'next', 'priority',
             'round'},
        )  # fmt: skip
        doing = json.loads(self.status('--doing', '--json')[1])['items']
        self.assertEqual([(i['name'], i['work'], i['clones'], i['source']) for i in doing],
                         [('billing-sync', '2026-12-05-billing-sync', ['billing-api', 'custom'],
                           ['index list', 'caw-work.sh status', 'index progress']),
                          ('login-sso', 'no open work', [],
                           ['index list', 'caw-work.sh status', 'index progress'])])  # fmt: skip
        self.assertIsNone(json.loads(self.status('--doing', '--json')[1])['run'])
        opened = json.loads(self.status('--open', '--json')[1])
        self.assertEqual((opened['view'], opened['counts']['request']), ('open', {'dev': 1, 'qa': 1, 'main': 1}))
        archive = json.loads(self.status('--archive', '7', '--json')[1])
        self.assertEqual((archive['days'], [i['name'] for i in archive['items']]), (7, ['gone-z', 'new-y']))
        self.assertEqual((archive['items'][0]['dropReason'], archive['items'][0]['by']), ('absorbed', 'invoice-export'))

    def test_left_out_reasons_and_the_commands_of_each_root(self):
        """new-request-status-script AC-3, status-panel BR-14, BR-19, BR-20: the ones next leaves out end their
        summary with what is left to decide per reason of eligible; Next to run names the first free request and the
        plan of the highest criticality, and Dead sessions the close command, with the commands each root passes, the
        product's by default."""
        self.fixture()
        out = self.status()[1]
        waits = 'to decide: nothing, it waits for billing-sync to leave doing'
        for name, tail, code in (('audit-trail', DECIDE, 1), ('tax-report', waits, 3)):
            self.assertEqual(self.ix('eligible', name)[0], code)
            self.assertRegex(
                out, rf'(?m)^\| ⚪ \| [0-9] \| .*/{name}\.md \| the {name} request — {re.escape(tail)} \|$'
            )
        works = json.dumps([{'work': 'w1', 'request': 'login-sso', 'clones': [], 'running': False}])
        product = self.status(names=('/request', 'aiwp-cmds.sh status', '/new-request'), works=works)[1]
        self.assertIn('\n- Request: `/request invoice-export`, in a new session\n- Plan: `/new-request plan-c` '
                      'turns it into a request (or the architect)\n', product)  # fmt: skip
        self.assertIn('\n- w1 (login-sso): session unknown is not running — resume: /request login-sso, in a new '
                      'session; end: bash scripts/aiwp-cmds.sh close w1 --discard\n', product)  # fmt: skip
        self.assertEqual(self.status(names=(), works=works)[1], product)
        caw = self.ix('--run-command', '/caw-request', '--close-command', 'bash tests/caw-work.sh close', 'status',
                      '--works', works)[1]  # fmt: skip
        self.assertIn('resume: /caw-request login-sso, in a new session; end: bash tests/caw-work.sh close w1 '
                      '--discard\n', caw)  # fmt: skip
        self.assertEqual(self.ok('next').splitlines()[0].split()[1], 'request:login-audit')

    def test_doing_is_never_offered_to_run(self):
        """new-request-status-script AC-4, status-panel BR-13: a request in doing is named "running" with
        its work and step, and no line offers to run it; with no --works the view says the works were not given."""
        self.fixture()
        for argv in (('--doing',), ('--open',), ()):
            out = self.status(*argv)[1]
            self.assertNotIn('/caw-request login-sso', out)
            self.assertNotIn('/caw-request billing-sync', out)
        self.assertIn('| login-sso running: no open work, branch - |', self.status()[1])
        self.assertIn('| login-sso running: unknown (no --works given) |', self.status(works=None)[1])
        self.assertIn('| unknown (no --works given); branch -;', self.status('--doing', works=None)[1])
        self.assertIn('billing-sync running: no open work, step2, branch feat/billing-sync', self.status(works='[]')[1])

    def test_steps_of_a_request_in_doing(self):
        """The step of a request in doing: an id other than stepN reads "step <id>", every step done says so, and
        no steps adds nothing after the work."""
        done = [{'id': 'step1', 'profile': ['developer'], 'model': 'm', 'effort': 'low', 'status': 'done'}]
        odd = [{'id': 'build', 'profile': ['developer'], 'model': 'm', 'effort': 'low', 'status': 'doing'}]
        self.put(entry('request', 'a', 'doing', steps=done), entry('request', 'b', 'doing', steps=odd),
                 entry('request', 'c', 'doing'))  # fmt: skip
        out = self.status(works='[]')[1]
        for cell in ('a running: no open work, every step done, branch -', 'b running: no open work, step build, '
                     'branch -', 'c running: no open work, branch - |'):  # fmt: skip
            self.assertIn(f'| {cell}', out)
        self.assertIn('; every step done, 1 of 1 effort units, 100% |', self.status('--doing', works='[]')[1])
        self.assertIn('- Request: none eligible\n- Plan: none in planning\n', out)

    def test_a_cell_never_breaks_its_table(self):
        """A summary with a pipe or a line break stays one cell: the pipe escaped, the break a space."""
        self.put(entry('request', 'x', 'to-do', ready=True, summary='a | b\n  c'))
        self.assertIn('| maintainers/requests/to-do/x.md | a \\| b c |\n', self.status()[1])

    def test_the_index_line_reads_git_with_no_fetch(self):
        """status-panel-layout BR-1: the branch of the index and its short sha, its upstream (else origin/<branch>)
        and that short sha as git holds them; no remote branch: remote none; a detached HEAD: detached."""
        git_bin = shutil.which('git')
        if git_bin is None:
            self.skipTest('no git')
        people = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
                  (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
        env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **people}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

        def run(*args):
            done = subprocess.run([git_bin, '-C', str(self.base), *args], check=True, capture_output=True, text=True,
                                  env=env)  # fmt: skip
            return done.stdout.strip()

        run('init', '-q', '-b', 'developer')
        self.put(entry('request', 'x', 'to-do', ready=True))
        run('add', '-A')
        run('commit', '-q', '-m', 'first')
        first = run('rev-parse', '--short=7', 'HEAD')
        self.assertEqual(self.status()[1].splitlines()[0], f'Index: developer {first} · remote none · {LEGEND}')
        for language, header in (('portuguese', 'Índice: developer {sha} · remoto nenhum · '),
                                 ('spanish', 'Índice: developer {sha} · remoto ninguno · ')):  # fmt: skip
            self.assertTrue(self.status('--language', language)[1].startswith(header.format(sha=first)), language)
        run('update-ref', 'refs/remotes/origin/developer', 'HEAD')
        run('commit', '-q', '--allow-empty', '-m', 'second')
        second = run('rev-parse', '--short=7', 'HEAD')
        self.assertEqual(self.status()[1].splitlines()[0],
                         f'Index: developer {second} · remote origin/developer {first} · {LEGEND}')  # fmt: skip
        run('update-ref', 'refs/remotes/up/main', 'HEAD')
        run('config', 'remote.up.url', 'https://example.com/acme.git')
        run('config', 'remote.up.fetch', '+refs/heads/*:refs/remotes/up/*')
        run('config', 'branch.developer.remote', 'up')
        run('config', 'branch.developer.merge', 'refs/heads/main')
        self.assertEqual(self.status()[1].splitlines()[0],
                         f'Index: developer {second} · remote up/main {second} · {LEGEND}')  # fmt: skip
        run('switch', '-q', '--detach', 'HEAD')
        self.assertTrue(self.status('--doing')[1].startswith(f'Index: detached {second} · remote none · '))

    def test_refusals(self):
        """new-request-status-script AC-5, BR-6: --archive with no days or days that are not a whole number, two
        views, an unknown option, a --works that is not the list, --language with no value, and a bad name: one
        line on stderr, nothing on stdout, exit 2."""
        self.fixture()
        cases = [
            (('--archive',), {}, '--archive needs the days, a whole number'),
            (('--archive', 'x'), {}, "--archive needs the days, a whole number, got 'x'"),
            (('--archive', '-1'), {}, 'a whole number'),
            (('--archive', '7', '--json'), {'works': None}, None),
            (('--doing', '--done'), {}, 'one view at a time, not --doing and --done'),
            (('--bogus',), {}, 'status: unknown option --bogus'),
            (('extra',), {}, 'wrong number of arguments'),
            (('--json', '--language'), {'works': None}, '--language needs the Claude Code setting language'),
            ((), {'works': '{}'}, '--works needs a JSON list'),
            ((), {'works': '[{"work": "w"}]'}, '--works item 0 is not'),
            ((), {'works': 'nope'}, '--works needs a JSON list'),
            ((), {'names': ('caw-request', 'x', '/p')}, "--run-command: 'caw-request' is not a /command"),
            ((), {'names': ('/caw-request', 'a]b', '/p')}, "--works-source: 'a]b' is not a short label"),
            ((), {'names': ('/caw-request', 'x', 'p p')}, "--plan-command: 'p p' is not a /command"),
        ]
        for argv, kw, said in cases:
            with self.subTest(argv=argv, kw=kw):
                code, out, err = self.status(*argv, **kw)
                if said is None:
                    self.assertEqual(code, 0, err)
                    continue
                self.assertEqual((code, out), (2, ''))
                self.assertEqual(len(err.splitlines()), 1, err)
                self.assertIn(said, err)
        for option in ('--run-command', '--plan-command'):
            code, out, err = self.ix(option, '/a', option, '/b', 'status')
            self.assertEqual((code, out), (2, ''))
            self.assertIn(f'{option} given twice', err)

    def tagged_repo(self):
        """projects/acme/api in the folder above the data root: main and qa at a commit tagged v1.0.0, developer one
        commit after it, untagged; returns (tagged sha, untagged sha)."""
        git_bin = shutil.which('git')
        if git_bin is None:
            self.skipTest('no git')
        people = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
                  (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
        env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **people}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        repo = self.base / 'projects' / 'acme' / 'api'
        repo.mkdir(parents=True)

        def run(*args):
            done = subprocess.run([git_bin, '-C', str(repo), *args], check=True, capture_output=True, text=True,
                                  env=env)  # fmt: skip
            return done.stdout.strip()

        run('init', '-q', '-b', 'main')
        run('commit', '-q', '--allow-empty', '-m', 'first')
        run('tag', 'v1.0.0')
        run('branch', 'qa')
        run('switch', '-q', '-c', 'developer')
        run('commit', '-q', '--allow-empty', '-m', 'feat: login')
        return run('rev-parse', 'main'), run('rev-parse', 'HEAD')

    def test_done_names_the_version_tag_of_each_repo(self):
        """--done: a sha held by a version tag reads "tag <tag>", text and JSON; one no tag holds yet reads "no tag
        yet" and, in dev, names what it waits for."""
        tagged, untagged = self.tagged_repo()
        self.put(
            entry('request', 'pay-api', 'dev', repos=[{'name': 'acme/api', 'sha': untagged}], criticality='medium'),
            entry('request', 'pay-ui', 'qa', repos=[{'name': 'acme/api', 'sha': tagged}]),
            entry('request', 'pay-db', 'main', repos=[{'name': 'acme/api', 'sha': tagged}]),
        )
        code, out, err = self.status('--done')
        self.assertEqual((code, err), (0, ''))
        pay_api = (
            f'| 🟡 | pay-api | maintainers/requests/dev/pay-api.md | the pay-api request | repo acme/api '
            f'{untagged[:12]} no tag yet; missing: acme/api (not in qa yet): it stays in dev until every one is in qa |'
        )
        self.assertEqual(
            out,
            f"""\
{NO_GIT}

**dev**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
{pay_api}

**qa**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
| ⚪ | pay-ui | maintainers/requests/qa/pay-ui.md | the pay-ui request | repo acme/api {tagged[:12]} tag v1.0.0 |

**main**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
| ⚪ | pay-db | maintainers/requests/main/pay-db.md | the pay-db request | repo acme/api {tagged[:12]} tag v1.0.0 |

Other statuses: requests to-do 0, doing 0; plans planning 0, promoted 0
""",
        )  # fmt: skip
        items = json.loads(self.status('--done', '--json')[1])['items']
        self.assertEqual(
            [(i['name'], i['repos']) for i in items],
            [('pay-api', [{'name': 'acme/api', 'sha': untagged, 'tag': None}]),
             ('pay-ui', [{'name': 'acme/api', 'sha': tagged, 'tag': 'v1.0.0'}]),
             ('pay-db', [{'name': 'acme/api', 'sha': tagged, 'tag': 'v1.0.0'}])],
        )  # fmt: skip

    def test_archive_bounds_and_order(self):
        """--archive <days>: an item exactly <days> days old is listed, one <days>+1 old and one dated after today
        are not; items of the same since follow kind, then name, whatever the order of the index file; an empty
        status table is left out."""
        items = [
            entry('request', 'zz-same', 'archived', since='2026-12-02'),
            entry('request', 'aa-same', 'dropped', since='2026-12-02', reason='absorbed'),
            entry('plan', 'mm-same', 'archived', since='2026-12-02'),
            entry('request', 'future', 'archived', since='2026-12-07'),
            entry('request', 'too-old', 'archived', since='2026-11-28'),
            entry('request', 'edge', 'dropped', since='2026-11-29'),
        ]
        self.put(*items)
        index = self.root / 'archive' / 'index.json'
        data = json.loads(index.read_text())
        data['items'].sort(key=lambda i: (i['kind'], i['name']), reverse=True)
        index.write_text(json.dumps(data, indent=2) + '\n')
        code, out, err = self.status('--archive', '7')
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(
            out,
            f"""\
{NO_GIT}

The last 7 days (since 2026-11-29 or later)

**Archived**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
| ⚪ | mm-same | maintainers/archive/plans/mm-same.md | the mm-same plan | since 2026-12-02 |
| ⚪ | zz-same | maintainers/archive/requests/zz-same.md | the zz-same request | since 2026-12-02 |

**Dropped**

| | Name | Path | Summary | Detail |
| --- | --- | --- | --- | --- |
| ⚪ | aa-same | maintainers/archive/dropped/aa-same.md | the aa-same request | since 2026-12-02; reason absorbed |
| ⚪ | edge | maintainers/archive/dropped/edge.md | the edge request | since 2026-11-29 |

Other statuses: requests to-do 0, doing 0, dev 0, qa 0, main 0; plans planning 0, promoted 0
""",
        )
        document = json.loads(self.status('--archive', '7', '--json')[1])
        self.assertEqual([i['name'] for i in document['items']], ['mm-same', 'aa-same', 'zz-same', 'edge'])
        self.assertEqual(
            document['counts'],
            {'request': {'to-do': 0, 'doing': 0, 'dev': 0, 'qa': 0, 'main': 0}, 'plan': {'planning': 0, 'promoted': 0}},
        )
        self.assertNotIn('**Dropped**', self.status('--archive', '3')[1])

    def test_works_out_of_order_print_the_same(self):
        """--works with works and clones out of order reads as in order: the same bytes, the same parse."""
        self.fixture()
        ordered = [
            {'work': '2026-12-01-billing-sync', 'request': 'billing-sync', 'clones': ['api', 'custom']},
            {'work': '2026-12-05-billing-sync', 'request': 'maintainers/requests/doing/billing-sync.md',
             'clones': ['billing-api', 'custom', 'web']},
        ]  # fmt: skip
        shuffled = [{**w, 'clones': list(reversed(w['clones']))} for w in reversed(ordered)]
        for argv in (('--doing',), ('--doing', '--json'), ('--open',)):
            with self.subTest(view=argv):
                first = self.status(*argv, works=json.dumps(ordered))
                self.assertEqual(self.status(*argv, works=json.dumps(shuffled)), first)
        self.assertIn('billing-sync running: session unknown, step2, branch feat/billing-sync', first[1])
        expected = {
            'billing-sync': [
                {'work': '2026-12-01-billing-sync', 'clones': ['api', 'custom']},
                {'work': '2026-12-05-billing-sync', 'clones': ['billing-api', 'custom', 'web']},
            ]
        }
        self.assertEqual(ix.parse_works(json.dumps(shuffled)), expected)

    def test_no_index_and_no_items(self):
        """A data root with no index says so below the index line; each view with nothing to show says so."""
        code, out, err = self.status(works='[]')
        self.assertEqual((code, err), (0, ''))
        self.assertTrue(out.startswith(f'{NO_GIT}\n\nno index at maintainers/'), out)
        self.assertIn('\n\nNothing to show.\n\n**With you**\n\n- none\n\n**Dead sessions**\n\n- none\n\n'
                      '**Next to run**\n\n- Request: none eligible\n- Plan: none in planning\n', out)  # fmt: skip
        for argv in (('--doing',), ('--open',), ('--done',), ('--archive', '0')):
            self.assertEqual(self.status(*argv)[1].count('\n\nNothing to show.\n\n'), 1, argv)
        self.assertEqual(json.loads(self.status('--json')[1])['items'], [])
        portuguese = self.status('--language', 'portuguese')[1]
        self.assertIn('\n\nsem índice em maintainers/: nenhum de requests/, plans/ ou archive/ tem seu index.json ',
                      portuguese)  # fmt: skip
        self.assertIn('\n\nNada a mostrar.\n\n', portuguese)


GROUPS = [
    {'id': 'flow', 'title': {'en': 'Flow and merge', 'pt': 'Fluxo e merge', 'es': 'Flujo y merge'}},
    {'id': 'rules', 'title': {'en': 'Rules', 'pt': 'Regras', 'es': 'Reglas'}},
    {'id': 'tools', 'title': {'en': 'Tools', 'pt': 'Ferramentas', 'es': 'Herramientas'}},
]
STEPS = [{'id': 'step1', 'profile': ['developer'], 'model': 'm', 'effort': 'low', 'status': 'done'},
         {'id': 'step2', 'profile': ['developer'], 'model': 'm', 'effort': 'low', 'status': 'doing'}]  # fmt: skip


class Panel(Base):
    """status: the pending panel in the owner's layout (status-panel AC-1 to AC-22, AC-24 to AC-27): the groups of
    the groups file, the two tables, the order, the criticality written or inferred, the running requests, the tails,
    With you, Dead sessions and Next to run; the fields subject and criticalityInferred."""

    def groups(self, data=GROUPS):
        """Writes the groups file of the data root (a text as it is, anything else as JSON)."""
        text = data if isinstance(data, str) else json.dumps(data)
        (self.root / 'groups.json').write_text(text)

    def status(self, *argv, works=None):
        """Runs status; returns its stdout (exit 0 and no stderr asserted)."""
        tail = ['--works', works] if works is not None else []
        code, out, err = self.ix('status', *tail, *argv)
        self.assertEqual((code, err), (0, ''), out)
        return out

    def table(self, out, title):
        """The rows of the table under a bold title: [[cell, ...], ...]."""
        block = out.split(f'\n**{title}**\n\n', 1)[1].split('\n\n', 1)[0]
        return [[c.strip() for c in row.split(' | ')] for row in block.splitlines()[2:]]

    def test_read_only_and_the_same_bytes_in_git(self):
        """AC-1: in a git repository, two runs change no index, ref or work tree file, fetch nothing, and print the
        same bytes."""
        git_bin = shutil.which('git')
        if git_bin is None:
            self.skipTest('no git')
        env = {
            **os.environ,
            'GIT_CONFIG_GLOBAL': os.devnull,
            'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_AUTHOR_NAME': 't',
            'GIT_AUTHOR_EMAIL': 't@example.com',
            'GIT_COMMITTER_NAME': 't',
            'GIT_COMMITTER_EMAIL': 't@example.com',
        }

        def run(*args):
            return subprocess.run([git_bin, '-C', str(self.base), *args], check=True, capture_output=True, text=True,
                                  env=env).stdout  # fmt: skip

        run('init', '-q', '-b', 'developer')
        self.groups()
        self.put(entry('request', 'invoice-export', 'to-do', ready=True, subject='flow'),
                 entry('request', 'acme-sso', 'doing', subject='tools'))  # fmt: skip
        run('add', '-A')
        run('commit', '-q', '-m', 'first')
        run('remote', 'add', 'origin', str(self.base / 'nowhere.git'))
        works = json.dumps([{'work': 'w', 'request': 'acme-sso', 'clones': [], 'session': 's', 'running': False}])

        def snapshot():
            files = {p: p.read_bytes() for p in sorted(self.base.rglob('*')) if p.is_file() and '.git' not in p.parts}
            return files, run('for-each-ref'), run('status', '--porcelain', '--ignored')

        before = snapshot()
        with mock.patch.dict(os.environ, env):
            first, second = self.status(works=works), self.status(works=works)
        self.assertEqual(first, second)
        self.assertEqual(snapshot(), before)
        self.assertFalse((self.base / '.git' / 'FETCH_HEAD').exists())

    def test_only_the_active_statuses(self):
        """AC-2: only to-do, doing and planning appear, with no Other statuses line; --doing and --done keep theirs."""
        self.put(entry('request', 'a-todo', 'to-do', ready=True), entry('request', 'b-doing', 'doing'),
                 entry('request', 'c-dev', 'dev'), entry('request', 'd-qa', 'qa'), entry('request', 'e-main', 'main'),
                 entry('plan', 'f-planning', 'planning'),
                 entry('plan', 'g-promoted', 'promoted', request='c-dev'))  # fmt: skip
        out = self.status(works='[]')
        for name in ('a-todo', 'b-doing', 'f-planning'):
            self.assertIn(name, out)
        for name in ('c-dev', 'd-qa', 'e-main', 'g-promoted'):
            self.assertNotIn(name, out)
        self.assertNotRegex(out, r'(?m)^Other statuses')
        for view in ('--doing', '--done'):
            self.assertRegex(self.status(view).splitlines()[-1], r'^Other statuses: ')

    def test_header_and_the_order_of_the_blocks(self):
        """AC-3: the first line is the index line with the legend; With you, Dead sessions, then Next to run last;
        no Changed since last time."""
        self.put(entry('request', 'invoice-export', 'to-do', ready=True))
        out = self.status()
        first = out.splitlines()[0]
        self.assertTrue(first.startswith('Index: '))
        self.assertIn('🔵 running · 🔴 high · 🟡 medium · 🟢 low · ⚪ no criticality', first)
        places = [out.index(f'\n**{t}**\n') for t in ('With you', 'Dead sessions', 'Next to run')]
        self.assertEqual(places, sorted(places))
        self.assertEqual(out.rsplit('\n\n', 2)[-2], '**Next to run**')
        self.assertNotIn('Changed since last time', out)

    def test_groups_in_the_order_of_the_file(self):
        """AC-4: the headings follow the groups file, an empty group has none; Portuguese titles with Portuguese."""
        self.groups()
        self.put(entry('request', 'acme-sso', 'to-do', ready=True, subject='tools'),
                 entry('request', 'invoice-export', 'to-do', ready=True, subject='flow'))  # fmt: skip
        out = self.status()
        self.assertLess(out.index('\n### Flow and merge\n'), out.index('\n### Tools\n'))
        self.assertNotIn('### Rules', out)
        portuguese = self.status('--language', 'portuguese')
        self.assertLess(portuguese.index('\n### Fluxo e merge\n'), portuguese.index('\n### Ferramentas\n'))
        self.assertIn('\n### Herramientas\n', self.status('--language', 'spanish'))

    def test_items_with_no_subject_come_after_by_focus(self):
        """AC-5: a subject item under its heading in **Requests**; one with no subject after every subject group, in
        **Requests (group billing)**."""
        self.groups()
        self.put(entry('request', 'invoice-export', 'to-do', ready=True, subject='flow'),
                 entry('request', 'billing-api-retry', 'to-do', ready=True, focus='billing'))  # fmt: skip
        out = self.status()
        flow = out.index('\n### Flow and merge\n\n**Requests**\n')
        self.assertLess(flow, out.index('invoice-export'))
        self.assertLess(out.index('invoice-export'), out.index('\n**Requests (group billing)**\n'))
        self.assertLess(out.index('\n**Requests (group billing)**\n'), out.index('billing-api-retry'))

    def test_no_groups_file_groups_by_focus(self):
        """AC-6: with no groups file the tables carry (group <focus>) in today's order and no heading."""
        self.put(entry('request', 'invoice-export', 'to-do', ready=True, focus='billing'),
                 entry('request', 'acme-sso', 'to-do', ready=True))  # fmt: skip
        out = self.status()
        self.assertLess(out.index('**Requests (group -)**'), out.index('**Requests (group billing)**'))
        self.assertNotIn('### ', out)

    def test_an_invalid_groups_file(self):
        """AC-7, BR-7: a groups file that is not valid JSON, or has a duplicate id: the second line names it and the
        problem, the panel groups by focus, check fails; a valid one passes check."""
        self.put(entry('request', 'invoice-export', 'to-do', ready=True, focus='billing'))
        for text, problem in (('[nope', 'not valid JSON'), (json.dumps(GROUPS + GROUPS[:1]), 'id flow is given twice'),
                              (json.dumps([{'id': 'Flow', 'title': {}}]), 'is not kebab-case'),
                              (json.dumps([{'id': 'flow', 'title': {'en': 'F'}}]), 'needs a text for each of'),
                              ('{}', 'not a JSON list')):  # fmt: skip
            with self.subTest(problem=problem):
                self.groups(text)
                lines = self.status().splitlines()
                self.assertTrue(lines[2].startswith('maintainers/groups.json: '), lines[2])
                self.assertIn(problem, lines[2])
                self.assertIn('**Requests (group billing)**', '\n'.join(lines))
                code, out, _err = self.ix('check')
                self.assertEqual(code, 1)
                self.assertIn('FAIL groups: maintainers/groups.json: ', out)
        self.groups()
        self.assertEqual(self.ok('check'), 'OK\n')

    def test_a_group_shows_only_its_tables_with_rows(self):
        """AC-8: a group of blocked items alone shows only the blocked table; a group with no item, nothing."""
        self.groups()
        self.put(entry('request', 'invoice-export', 'to-do', subject='rules'),
                 entry('plan', 'retry-plan', 'planning', subject='rules'),
                 entry('request', 'acme-sso', 'to-do', ready=True, subject='flow'))  # fmt: skip
        out = self.status()
        rules = out.split('\n### Rules\n', 1)[1].split('\n**With you**', 1)[0]
        self.assertIn('**Blocked and pending without a request**', rules)
        self.assertNotIn('**Requests**', rules)
        self.assertNotIn('### Tools', out)

    def test_columns_and_order_count(self):
        """AC-9: the header row, the Order cells 1, 2, 3; Portuguese headers."""
        self.put(*(entry('request', n, 'to-do', ready=True) for n in ('acme-sso', 'billing-api', 'invoice-export')))
        out = self.status()
        self.assertIn('\n**Requests (group -)**\n\n| | Order | Criticality | Path | Summary |\n', out)
        self.assertEqual([r[1] for r in self.table(out, 'Requests (group -)')], ['1', '2', '3'])
        self.assertIn('\n| | Ordem | Criticidade | Caminho | Sumário |\n', self.status('--language', 'portuguese'))

    def test_traffic_lights(self):
        """AC-10: doing first and blue, then high, medium, low and none."""
        self.put(entry('request', 'e-none', 'to-do', ready=True),
                 entry('request', 'd-low', 'to-do', ready=True, criticality='low'),
                 entry('request', 'c-medium', 'to-do', ready=True, criticality='medium'),
                 entry('request', 'b-high', 'to-do', ready=True, criticality='high'),
                 entry('request', 'z-doing', 'doing'))  # fmt: skip
        rows = self.table(self.status(works='[]'), 'Requests (group -)')
        self.assertEqual([r[0] for r in rows], ['| 🔵', '| 🔴', '| 🟡', '| 🟢', '| ⚪'])
        self.assertTrue(rows[0][3].startswith('z-doing running: '))

    def test_order_of_the_free_requests(self):
        """AC-11: one never comes before a request of the table it comes after, whatever names and priorities; a
        higher criticality before a higher priority."""
        self.put(entry('request', 'billing-api-retry', 'to-do', ready=True, priority='high', created='2026-11-01',
                       after=[{'name': 'invoice-export', 'order': 'suggested'}]),
                 entry('request', 'invoice-export', 'to-do', ready=True, priority='low'))  # fmt: skip
        names = [r[3].rsplit('/', 1)[-1] for r in self.table(self.status(), 'Requests (group -)')]
        self.assertEqual(names, ['invoice-export.md', 'billing-api-retry.md'])

    def test_criticality_before_priority(self):
        """AC-11: low criticality with high priority comes after high criticality with low priority."""
        self.put(entry('request', 'a-low', 'to-do', ready=True, criticality='low', priority='high', round=1),
                 entry('request', 'b-high', 'to-do', ready=True, criticality='high', priority='low',
                       round=1))  # fmt: skip
        names = [r[3].rsplit('/', 1)[-1] for r in self.table(self.status(), 'Requests (group -)')]
        self.assertEqual(names, ['b-high.md', 'a-low.md'])

    def test_order_of_the_blocked_table(self):
        """AC-12: by criticality, the requests before the plans at the same one."""
        self.put(entry('plan', 'a-plan-low', 'planning', criticality='low'),
                 entry('request', 'b-req-low', 'to-do', criticality='low'),
                 entry('request', 'c-req-medium', 'to-do', criticality='medium'),
                 entry('plan', 'd-plan-high', 'planning', criticality='high'))  # fmt: skip
        rows = self.table(self.status(), 'Blocked and pending without a request (group -)')
        self.assertEqual([r[3].rsplit('/', 1)[-1] for r in rows],
                         ['d-plan-high.md', 'c-req-medium.md', 'b-req-low.md', 'a-plan-low.md'])  # fmt: skip

    def test_criticality_cells(self):
        """AC-13: medium* inferred, low written, — with none; their lights; Portuguese words."""
        self.put(entry('request', 'a', 'to-do', ready=True, criticality='medium', criticalityInferred=True),
                 entry('request', 'b', 'to-do', ready=True, criticality='low'),
                 entry('request', 'c', 'to-do', ready=False))  # fmt: skip
        out = self.status()
        cells = {r[3].rsplit('/', 1)[-1]: (r[0], r[2]) for t in ('Requests (group -)',
                 'Blocked and pending without a request (group -)') for r in self.table(out, t)}  # fmt: skip
        self.assertEqual(cells, {'a.md': ('| 🟡', 'medium*'), 'b.md': ('| 🟢', 'low'), 'c.md': ('| ⚪', '—')})
        portuguese = self.status('--language', 'portuguese')
        self.assertIn('| 🟡 | 1 | média* | maintainers/requests/to-do/a.md |', portuguese)
        self.assertIn('| 🟢 | 2 | baixa | maintainers/requests/to-do/b.md |', portuguese)

    def test_a_running_request(self):
        """AC-14, AC-15: the Path cell of a request in doing, with its session, step and branch, never a run command;
        no --works, no open work, a work with no session."""
        self.put(entry('request', 'acme-sso', 'doing', branch='feat/acme-sso', steps=STEPS))
        self.write('maintainers/requests/doing/acme-sso.md', '# acme-sso\n')
        works = json.dumps([{'work': '2026-12-09-acme-sso', 'request': 'acme-sso', 'clones': [],
                             'session': 'rq-acme-sso', 'running': True}])  # fmt: skip
        row = self.table(self.status(works=works), 'Requests (group -)')[0]
        self.assertEqual(row[3], 'acme-sso running: session rq-acme-sso, step2, branch feat/acme-sso')
        self.assertNotIn('/request', ' '.join(row))
        self.assertIn('| acme-sso em execução: sessão rq-acme-sso, step2, branch feat/acme-sso |',
                      self.status('--language', 'portuguese', works=works))  # fmt: skip
        self.assertIn('| acme-sso running: unknown (no --works given) |', self.status())
        self.assertIn('| acme-sso running: no open work, step2, branch feat/acme-sso |', self.status(works='[]'))
        bare = json.dumps([{'work': '2026-12-09-acme-sso', 'request': 'acme-sso', 'clones': []}])
        self.assertIn('| acme-sso running: session unknown, step2,', self.status(works=bare))

    def test_summary_tails(self):
        """AC-16, AC-17, AC-18: depends on with the status; what is left to decide and who decides; no request."""
        self.put(entry('request', 'acme-sso', 'dev'),
                 entry('request', 'invoice-export', 'to-do', ready=True, summary='Export invoices as CSV',
                       after=[{'name': 'acme-sso', 'order': 'required'}]),
                 entry('request', 'acme-audit', 'to-do', ready=True, summary='Audit'),
                 entry('request', 'idea', 'to-do', summary='An idea'),
                 entry('request', 'billing-api-retry', 'to-do', ready=True, summary='Retry'),
                 entry('request', 'billing-api-ui', 'to-do', ready=True, summary='UI',
                       after=[{'name': 'billing-api-retry', 'order': 'required'}]),
                 entry('request', 'busy', 'doing', notWith=['invoice-csv']),
                 entry('request', 'invoice-csv', 'to-do', ready=True, summary='CSV'),
                 entry('plan', 'retry-plan', 'planning', summary='Retry billing-api calls'))  # fmt: skip
        out = self.status(works='[]')
        for cell in ('| maintainers/requests/to-do/invoice-export.md | Export invoices as CSV — depends on acme-sso '
                     '(dev) |',
                     '| maintainers/requests/to-do/acme-audit.md | Audit |',
                     '| maintainers/requests/to-do/idea.md | An idea — to decide: its open decisions, by you |',
                     '| UI — depends on billing-api-retry (to-do); to decide: nothing, it waits for billing-api-retry '
                     '(to-do) |',
                     '| CSV — to decide: nothing, it waits for busy to leave doing |',
                     '| maintainers/plans/planning/retry-plan.md | Retry billing-api calls — no '
                     'request |'):  # fmt: skip
            self.assertIn(cell, out)

    def test_with_you(self):
        """AC-19: the requests with ready false by created, with the date asked; none: - none."""
        self.put(entry('request', 'b-later', 'to-do', created='2026-12-01', summary='Later'),
                 entry('request', 'a-sooner', 'to-do', created='2026-12-01', summary='Sooner'),
                 entry('request', 'z-first', 'to-do', created='2026-11-02', summary='First'))  # fmt: skip
        block = self.status().split('\n**With you**\n\n', 1)[1].split('\n\n', 1)[0]
        self.assertEqual(block.splitlines(), [
            '- maintainers/requests/to-do/z-first.md — First (asked 2026-11-02)',
            '- maintainers/requests/to-do/a-sooner.md — Sooner (asked 2026-12-01)',
            '- maintainers/requests/to-do/b-later.md — Later (asked 2026-12-01)',
        ])  # fmt: skip
        self.tmp.cleanup()
        self.setUp()
        self.put(entry('request', 'x', 'to-do', ready=True))
        self.assertIn('\n**With you**\n\n- none\n', self.status())

    def test_dead_sessions(self):
        """AC-20, AC-21: a work of a request in doing whose session does not run, with the commands shown; running
        or unknown: no line; a request in doing with no work and a work of a request not in doing: out of date."""
        self.put(entry('request', 'acme-sso', 'doing'), entry('request', 'billing-api', 'doing'),
                 entry('request', 'invoice-export', 'doing'),
                 entry('request', 'csv-export', 'to-do', ready=True))  # fmt: skip
        works = json.dumps([
            {'work': '2026-12-09-acme-sso', 'request': 'acme-sso', 'clones': [], 'session': 'rq-acme-sso',
             'running': False},
            {'work': '2026-12-09-billing-api', 'request': 'billing-api', 'clones': [], 'session': 'rq-b',
             'running': True},
            {'work': '2026-12-08-csv', 'request': 'csv-export', 'clones': []},
        ])  # fmt: skip
        block = self.status(works=works).split('\n**Dead sessions**\n\n', 1)[1].split('\n\n', 1)[0]
        self.assertEqual(block.splitlines(), [
            '- 2026-12-09-acme-sso (acme-sso): session rq-acme-sso is not running — resume: /request acme-sso, in a '
            'new session; end: bash scripts/aiwp-cmds.sh close 2026-12-09-acme-sso --discard',
            '- invoice-export (maintainers/requests/doing/invoice-export.md): in doing with no open work (index out '
            'of date)',
            '- 2026-12-08-csv (csv-export): its request is to-do, not doing (index out of date)',
        ])  # fmt: skip
        self.assertIn('\n**Dead sessions**\n\n- unknown (no --works given)\n', self.status())
        quiet = json.dumps([{'work': f'w-{n}', 'request': n, 'clones': []} for n in
                            ('acme-sso', 'billing-api', 'invoice-export')])  # fmt: skip
        self.assertIn('\n**Dead sessions**\n\n- none\n', self.status(works=quiet))

    def test_next_to_run(self):
        """AC-22, status-panel-next-and-none: the running ones first, the request of index next (a-tools, high,
        before z-flow, low, though z-flow's subject group comes first), the plan of the highest criticality (or the
        architect); none free and no plan: said."""
        self.groups()
        self.put(entry('request', 'acme-sso', 'doing', subject='tools'),
                 entry('request', 'a-tools', 'to-do', ready=True, subject='tools', criticality='high'),
                 entry('request', 'z-flow', 'to-do', ready=True, subject='flow', criticality='low'),
                 entry('plan', 'a-plan', 'planning', criticality='low', subject='flow'),
                 entry('plan', 'z-plan', 'planning', criticality='high', subject='tools'))  # fmt: skip
        out = self.status(works='[]')
        self.assertTrue(out.endswith('\n**Next to run**\n\n- `acme-sso running: no open work, branch -`\n'
                                     '- Request: `/request a-tools`, in a new session\n'
                                     '- Plan: `/new-request z-plan` turns it into a request (or the '
                                     'architect)\n'))  # fmt: skip
        self.tmp.cleanup()
        self.setUp()
        self.put(entry('request', 'x', 'to-do'))
        self.assertTrue(self.status().endswith('\n- Request: none eligible\n- Plan: none in planning\n'))

    def test_next_to_run_is_the_request_of_index_next(self):
        """status-panel-next-and-none AC-1: on the same index, Next to run offers the request index next prints, the
        first of the firsts of every group in the one order, whatever subject group it sits in."""
        cases = {
            'criticality across groups': ('b-high', [
                entry('request', 'a-low', 'to-do', ready=True, subject='flow', focus='alpha', criticality='low'),
                entry('request', 'b-high', 'to-do', ready=True, subject='tools', focus='beta', criticality='high')]),
            'round before criticality': ('c-round', [
                entry('request', 'b-high', 'to-do', ready=True, subject='flow', focus='beta', criticality='high'),
                entry('request', 'c-round', 'to-do', ready=True, subject='tools', focus='beta', round=0,
                      criticality='low')]),
            'criticality before priority': ('q-crit', [
                entry('request', 'p-prio', 'to-do', ready=True, subject='flow', criticality='low', priority='high'),
                entry('request', 'q-crit', 'to-do', ready=True, subject='tools', criticality='high',
                      priority='low')]),
            'never before what it comes after': ('d-first', [
                entry('request', 'd-later', 'to-do', ready=True, subject='flow', criticality='high',
                      after=[{'name': 'd-first', 'order': 'suggested'}]),
                entry('request', 'd-first', 'to-do', ready=True, subject='tools', criticality='low')]),
            'one group, as the maintenance': ('m-high', [
                entry('request', 'm-low', 'to-do', ready=True, criticality='low', created='2026-11-01'),
                entry('request', 'm-high', 'to-do', ready=True, criticality='high', created='2026-12-01')]),
        }  # fmt: skip
        for case, (expected, items) in cases.items():
            with self.subTest(case):
                self.tmp.cleanup()
                self.setUp()
                self.groups()
                self.put(*items)
                printed = [line.split()[1].split(':', 1)[1] for line in self.ok('next').splitlines()
                           if line.split()[1] != 'none']  # fmt: skip
                offered = re.search(r'\n- Request: `/request (\S+)`, in a new session\n', self.status(works='[]'))
                self.assertIsNotNone(offered)
                self.assertIn(offered.group(1), printed)
                self.assertEqual(offered.group(1), expected)

    def test_empty_lines_agree_with_their_section(self):
        """status-panel-next-and-none AC-2: With you and Dead sessions with nothing to list say none in English and
        the word that agrees with their section in Portuguese and Spanish."""
        self.put(entry('request', 'ready-one', 'to-do', ready=True))
        for language, with_you, dead in (
            ('english', '**With you**\n\n- none\n', '**Dead sessions**\n\n- none\n'),
            ('portuguese', '**Com você**\n\n- nenhuma decisão\n', '**Sessões mortas**\n\n- nenhuma sessão\n'),
            ('spanish', '**Contigo**\n\n- ninguna decisión\n', '**Sesiones muertas**\n\n- ninguna sesión\n'),
        ):  # fmt: skip
            with self.subTest(language):
                out = self.status('--language', language, works='[]')
                self.assertIn(with_you, out)
                self.assertIn(dead, out)

    def test_portuguese_and_spanish_labels(self):
        """AC-24: the titles, the blocks, the running word and the tails in Portuguese (and Spanish); summaries, names
        and paths unchanged."""
        self.put(entry('request', 'acme-sso', 'doing'), entry('request', 'idea', 'to-do', summary='An idea'),
                 entry('plan', 'retry-plan', 'planning', summary='Retry calls'))  # fmt: skip
        out = self.status('--language', 'portuguese', works='[]')
        for text in ('**Requests (grupo -)**', '**Bloqueios e pendências sem request (grupo -)**', '**Com você**',
                     '**Sessões mortas**', 'acme-sso em execução: nenhum trabalho aberto, branch -',
                     'An idea — a decidir: as decisões em aberto, por você', 'Retry calls — sem request',
                     'maintainers/requests/to-do/idea.md'):  # fmt: skip
            self.assertIn(text, out)
        self.assertEqual(out.rsplit('\n\n', 2)[-2], '**Próximo a rodar**')
        spanish = self.status('--language', 'spanish', works='[]')
        for text in ('**Bloqueos y pendientes sin request (grupo -)**', '**Contigo**', '**Sesiones muertas**',
                     '**Siguiente a ejecutar**', 'acme-sso en ejecución: ningún trabajo abierto',
                     '| | Orden | Criticidad | Ruta | Resumen |'):  # fmt: skip
            self.assertIn(text, spanish)

    def test_subject_written_and_refused(self):
        """AC-25: add and set write a subject of the groups file and show it; any other, or any with no groups file,
        is refused with the ids named and nothing written; subject=null removes it."""
        (self.root / 'groups.json').write_text(json.dumps(GROUPS[:1] + GROUPS[2:]))
        self.write('maintainers/requests/to-do/x.md', '# x\n')
        self.ok('add', 'request', 'x', 'summary=X', 'subject=flow')
        self.assertIn('\nsubject: flow\n', self.ok('show', 'x'))
        self.assertEqual(json.loads(self.ok('show', 'x', '--json'))['item']['subject'], 'flow')
        self.assertEqual(json.loads(self.ok('list', '--json'))[0]['subject'], 'flow')
        self.assertIn('request:x', self.ok('find', 'flow'))
        before = self.raw('requests')
        code, _out, err = self.ix('set', 'x', 'subject=nope')
        self.assertEqual(code, 1)
        self.assertIn('one of flow, tools', err)
        self.assertEqual(self.raw('requests'), before)
        (self.root / 'groups.json').unlink()
        code, _out, err = self.ix('set', 'x', 'subject=tools')
        self.assertEqual(code, 1)
        self.assertIn('there is no maintainers/groups.json', err)
        self.assertEqual(self.raw('requests'), before)
        self.ok('set', 'x', 'subject=null')
        self.assertNotIn('subject', self.item('requests', 'x'))
        self.write('maintainers/plans/planning/p.md', '# p\n')
        code, _out, err = self.ix('add', 'plan', 'p', 'summary=P', 'subject=flow')
        self.assertEqual(code, 1)
        self.assertIsNone(self.raw('plans'))

    def test_criticality_inferred(self):
        """AC-26: the flag needs a criticality; written with one; a criticality set alone removes it; criticality=null
        removes both."""
        self.write('maintainers/requests/to-do/x.md', '# x\n')
        self.ok('add', 'request', 'x', 'summary=X')
        before = self.raw('requests')
        code, _out, err = self.ix('set', 'x', 'criticalityInferred=true')
        self.assertEqual(code, 1)
        self.assertIn('needs a criticality', err)
        self.assertEqual(self.raw('requests'), before)
        self.ok('set', 'x', 'criticality=medium', 'criticalityInferred=true')
        shown = self.ok('show', 'x')
        self.assertIn('\ncriticality: medium\ncriticalityInferred: true\n', shown)
        self.ok('set', 'x', 'criticality=high')
        self.assertNotIn('criticalityInferred', self.item('requests', 'x'))
        self.ok('set', 'x', 'criticality=low', 'criticalityInferred=true')
        self.ok('set', 'x', 'criticality=null')
        self.assertFalse({'criticality', 'criticalityInferred'} & set(self.item('requests', 'x')))
        self.write('maintainers/requests/to-do/y.md', '# y\n')
        self.assertEqual(self.ix('add', 'request', 'y', 'summary=Y', 'criticalityInferred=true')[0], 1)
        self.ok('add', 'request', 'y', 'summary=Y', 'criticality=low', 'criticalityInferred=true')
        self.assertIs(self.item('requests', 'y')['criticalityInferred'], True)

    def test_check_fails_on_the_new_fields(self):
        """AC-27: an active entry whose subject is not in the groups file, or with the flag and no criticality: one
        FAIL line naming it, exit 1; a delivered item keeps an old subject."""
        self.groups()
        self.put(entry('request', 'acme-sso', 'to-do', subject='gone'),
                 entry('request', 'billing-api', 'to-do', criticalityInferred=True),
                 entry('request', 'invoice-export', 'dev', subject='gone'))  # fmt: skip
        code, out, _err = self.ix('check')
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines(), [
            'FAIL groups: request:acme-sso: subject gone is not a group of maintainers/groups.json (one of flow, '
            'rules, tools)',
            'FAIL inferred: request:billing-api: criticalityInferred is true with no criticality',
        ])  # fmt: skip

    def names(self, out, title):
        """The file names of the Path cells of a table, in its order."""
        return [r[3].rsplit('/', 1)[-1] for r in self.table(out, title)]

    def test_free_requests_by_round_then_priority(self):
        """BR-11: at the same criticality a request with a round comes before one with none, a lower round first;
        at the same round, a priority none counts as medium: after high, before low."""
        self.put(entry('request', 'a-no-round', 'to-do', ready=True, criticality='medium'),
                 entry('request', 'b-round-two', 'to-do', ready=True, criticality='medium', round=2),
                 entry('request', 'c-low', 'to-do', ready=True, criticality='medium', round=1, priority='low'),
                 entry('request', 'd-none', 'to-do', ready=True, criticality='medium', round=1),
                 entry('request', 'e-high', 'to-do', ready=True, criticality='medium', round=1,
                       priority='high'))  # fmt: skip
        self.assertEqual(self.names(self.status(), 'Requests (group -)'),
                         ['e-high.md', 'd-none.md', 'c-low.md', 'b-round-two.md', 'a-no-round.md'])  # fmt: skip

    def test_blocked_never_before_what_it_depends_on(self):
        """BR-11: in the blocked table a request of higher criticality with an after (suggested or required) on a
        blocked item of the same table comes after it."""
        for order in ('suggested', 'required'):
            with self.subTest(order=order):
                self.tmp.cleanup()
                self.setUp()
                self.put(entry('request', 'acme-sso', 'to-do', ready=order == 'required', criticality='high',
                               after=[{'name': 'billing-api', 'order': order}]),
                         entry('request', 'billing-api', 'to-do', criticality='low'))  # fmt: skip
                out = self.status()
                self.assertNotIn('**Requests (group -)**', out)
                self.assertEqual(self.names(out, 'Blocked and pending without a request (group -)'),
                                 ['billing-api.md', 'acme-sso.md'])  # fmt: skip

    def test_a_running_request_with_every_step_done(self):
        """BR-13: a request in doing whose steps are all done says every step done in its Path cell, in English and
        in Portuguese."""
        done = [{**s, 'status': 'done'} for s in STEPS]
        self.put(entry('request', 'invoice-export', 'doing', branch='feat/invoice-export', steps=done))
        works = json.dumps([{'work': '2026-12-09-invoice-export', 'request': 'invoice-export', 'clones': [],
                             'session': 'rq-invoice-export', 'running': True}])  # fmt: skip
        row = self.table(self.status(works=works), 'Requests (group -)')[0]
        self.assertEqual(row[3], 'invoice-export running: session rq-invoice-export, every step done, branch '
                                 'feat/invoice-export')  # fmt: skip
        self.assertIn('| invoice-export em execução: sessão rq-invoice-export, todos os steps concluídos, branch '
                      'feat/invoice-export |', self.status('--language', 'portuguese', works=works))  # fmt: skip

    def test_summary_tail_of_a_missing_after_and_of_two(self):
        """BR-14: an after naming no request shows (not found); two afters are joined by a comma and a space, each
        with its status."""
        self.put(entry('request', 'acme-sso', 'dev'),
                 entry('request', 'invoice-export', 'to-do', ready=True, summary='Export invoices',
                       after=[{'name': 'billing-api', 'order': 'suggested'},
                              {'name': 'acme-sso', 'order': 'suggested'}]))  # fmt: skip
        self.assertIn('| maintainers/requests/to-do/invoice-export.md | Export invoices — depends on billing-api (not '
                      'found), acme-sso (dev) |', self.status())  # fmt: skip

    def test_next_plan_ties_by_group_order_then_name(self):
        """BR-19: two plans of the highest criticality: the one of the earlier group of the groups file, whatever
        its name; in the same group, by name."""
        self.groups()
        self.put(entry('plan', 'a-tools-plan', 'planning', criticality='high', subject='tools'),
                 entry('plan', 'z-flow-plan', 'planning', criticality='high', subject='flow'),
                 entry('plan', 'm-flow-plan', 'planning', criticality='high', subject='flow'),
                 entry('plan', 'b-flow-plan', 'planning', criticality='medium', subject='flow'))  # fmt: skip
        self.assertTrue(self.status().endswith('\n- Plan: `/new-request m-flow-plan` turns it into a request (or '
                                               'the architect)\n'))  # fmt: skip


if __name__ == '__main__':
    unittest.main()

"""Tests of the bridges of lib/ (the flow, the session names, the scan, the points, the index) and of the index in the
terms workbranch asks it (the shape of each transition, the lines, the names, reached), with the profile's programs by
stand-ins (command_support.py). Everything runs in temporary folders.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command_bridges.py [<TestCase>[.<test>]...]
"""

import json
import os
import subprocess
import sys
import unittest
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import caller  # noqa: E402
import index_bridge  # noqa: E402
import scan_bridge  # noqa: E402

# isort: split
from command_support import COMMAND, HERE, PROFILES, Lab, run, run_with  # noqa: E402


class Bridges(Lab):
    """What stands between workbranch and the programs of a side."""

    def bridge(self, name, *words, **options):
        """Runs a bridge of lib/ with the profile."""
        return run([sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', name), '--profile', self.profile, *words],
                   **options)  # fmt: skip

    def test_flow(self):
        """Every command but check-push is the side's program; check-push is the flow component."""
        self.assertEqual(json.loads(self.bridge('flow_bridge.py', 'type', 'feat/x').stdout), ['type', 'feat/x'])
        self.data['caller']['scripts'] = os.path.dirname(COMMAND)
        self.save()
        zero, sha = '0' * 40, 'a' * 40
        ask = ['check-push', '--repo', HERE, 'feat/x', 'refs/heads/feat/x', zero, sha]
        self.assertEqual(self.bridge('flow_bridge.py', *ask).returncode, 0)
        other = ['check-push', '--repo', HERE, '--locks', 'feat/x', 'refs/heads/feat/y', zero, sha]
        done = self.bridge('flow_bridge.py', *other)
        self.assertEqual(done.returncode, 1)
        self.assertIn('only refs/heads/feat/x is pushed, never refs/heads/feat/y', done.stderr)
        self.assertEqual(self.bridge('flow_bridge.py', 'check-push', 'x').returncode, 2)

    def test_a_start_from_before_the_adoption(self):
        """Refused, naming the branch and the base, only where the profile says so; any other start is the program's."""
        self.write(
            'root/bin/flow.py',
            'import sys\nw = sys.argv\n'
            'print("developer" if w[1] == "base" else "main " + "a" * 40 + (" tip" if "fix/x" in w else '
            '" pre-adoption"))\nprint("a note", file=sys.stderr)\nsys.exit(4 if "fix/y" in w else 0)\n',
        )
        self.data['caller']['programs']['git_flow'] = 'bin/flow.py'
        ask = ['start', '--repo', self.root, '--remote', '', '--kind', 'repo']
        given = f'main {"a" * 40} pre-adoption\n'
        for refuse, branch, expected in ((False, 'feat/x', (0, given, 'a note\n')),
                                         (True, 'fix/x', (0, given.replace('pre-adoption', 'tip'), 'a note\n')),
                                         (True, 'fix/y', (4, given, 'a note\n')),
                                         (True, 'feat/x', (1, '', 'refused: feat/x starts from developer, and the '
                                                                  'repository has no developer\n'))):  # fmt: skip
            self.data['caller'].update({'pre_adoption': 'refuse'} if refuse else {})
            self.save()
            done = self.bridge('flow_bridge.py', *ask, branch)
            self.assertEqual((done.returncode, done.stdout, done.stderr), expected)
        self.data['caller']['pre_adoption'] = 'accept'
        self.save()
        self.fails(2, "the caller's pre_adoption is refuse, or absent", 'status')

    def test_flow_never_forces(self):
        """A remote sha the pushed one does not hold is refused; read from the repository holding this test."""
        found = run(['git', '-C', HERE, 'rev-list', '--max-count=2', '--first-parent', 'HEAD']).stdout.split()
        if len(found) < 2:
            self.skipTest('the repository of this test has no two commits')
        new, old = found
        self.data['caller']['scripts'] = os.path.dirname(COMMAND)
        self.save()
        for remote, local, code, said in ((old, new, 0, ''), (new, old, 1, 'a force push'),
                                          ('a' * 40, new, 1, 'fetch it first')):  # fmt: skip
            done = self.bridge('flow_bridge.py', 'check-push', '--repo', HERE, 'feat/x', 'refs/heads/feat/x', remote,
                               local)  # fmt: skip
            self.assertEqual(done.returncode, code, done.stderr)
            self.assertIn(said, done.stderr)

    def test_session_names(self):
        """The works on stdin are the argument of the side's program."""
        done = run([sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', 'names_bridge.py'), '--profile',
                    self.profile])  # fmt: skip
        self.assertEqual(json.loads(done.stdout), ['works', ''])
        given = '[{"work": "w", "request": "request:r", "clones": ["/works/w/api"]}]'
        bridge = os.path.join(COMMAND, 'lib', 'names_bridge.py')
        done = run_with(given, [sys.executable, '-I', '-B', bridge, '--profile', self.profile])
        self.assertEqual(json.loads(json.loads(done.stdout)[1]), [{'work': 'w', 'request': 'r', 'clones': ['api']}])
        self.assertEqual(index_bridge.with_plain_works(['status', '--works', given, '--json'])[2:],
                         ['[{"work": "w", "request": "r", "clones": ["api"]}]', '--json'])  # fmt: skip
        self.assertEqual(index_bridge.with_plain_works(['list', '--works', given]), ['list', '--works', given])

    def test_scan(self):
        """A program of the profile gets the repository and the range; gitleaks gets them below the mount."""
        self.data['caller']['secret_scan'] = {'command': ['python3', '{root}/bin/echo.py']}
        self.save()
        done = self.bridge('scan_bridge.py', '/x', 'a --not b')
        self.assertEqual((done.returncode, done.stdout, json.loads(done.stderr)), (0, '', ['/x', 'a --not b']))
        self.data['caller']['secret_scan'] = {'command': [os.path.join(self.root, 'bin/none')]}
        self.save()
        self.assertEqual(self.bridge('scan_bridge.py', '/x', 'a').returncode, 2)
        compose = {'compose': 'c.yaml', 'config': 'bin/g.toml', 'mount': '.'}
        for wrong in ({}, {'inside': 'work', 'mount_env': 'ROOT_DIR'}, {'inside': '/scan', 'mount_env': 'a b'}):
            self.data['caller']['secret_scan'] = {**compose, **wrong}
            self.save()
            with self.assertRaises(caller.Usage):
                caller.Profile(self.profile)
        self.data['caller']['secret_scan'] = {**compose, 'inside': '/scan', 'mount_env': 'ROOT_DIR'}
        self.save()
        profile = caller.Profile(self.profile)
        words, env = scan_bridge.words_of(profile, os.path.join(self.root, 'works/w/api'), 'a --not b')
        self.assertEqual(env['ROOT_DIR'], self.root)
        self.assertIn('/scan/works/w/api', words)
        self.assertIn('/scan/bin/g.toml', words)
        with self.assertRaises(caller.Usage):
            scan_bridge.words_of(profile, self.top, 'a')
        for said, code in (('Finding:     REDACTED', 1), ('leaks found: 1', 1), ('image pull failed', 2)):
            done = mock.Mock(returncode=1, stdout=f'{said}\n')
            with mock.patch.object(scan_bridge.subprocess, 'run', return_value=done), mock.patch('sys.stderr') as err:
                got = scan_bridge.main(['--profile', self.profile, os.path.join(self.root, 'works/w/api'), 'a'])
            self.assertEqual(got, code, said)
            self.assertIn(f'{said}\n', [call.args[0] for call in err.write.call_args_list])

    def test_points(self):
        """The programs of a point run in order, one failing not stopping the next; none is a pass."""
        self.assertEqual(self.bridge('points.py', 'status', 'w').returncode, 0)
        self.data['caller']['points'] = {'status': [['python3', '-c', 'raise SystemExit(4)'],
                                                    ['python3', '{root}/bin/echo.py']]}  # fmt: skip
        self.save()
        done = self.bridge('points.py', 'status', 'w', '/p', 'feat/x')
        self.assertEqual((done.returncode, json.loads(done.stdout)), (1, ['w', '/p', 'feat/x']))
        self.assertEqual(self.bridge('points.py', 'other', 'w').returncode, 2)

    def test_index_plain(self):
        """A person's call: the options of its command, the language of status, nothing else changed."""
        self.data['caller'].update(index={'status': ['--run-command', '/go']}, language='settings.json')
        self.save()
        self.write('root/settings.json', '{"language": " pt-BR "}')
        ask = ['--root', self.root, '--plain']
        got = json.loads(self.bridge('index_bridge.py', *ask, 'status', '--doing').stdout)
        self.assertEqual(got[2:], ['--run-command', '/go', 'status', '--doing', '--language', 'pt-BR'])
        self.assertEqual(json.loads(self.bridge('index_bridge.py', *ask, 'status', '--language', 'en').stdout)[-2:],
                         ['--language', 'en'])  # fmt: skip
        self.assertEqual(json.loads(self.bridge('index_bridge.py', *ask, 'next').stdout), ['--root', self.root, 'next'])
        self.assertEqual(json.loads(self.bridge('index_bridge.py', 'merge-driver', 'a', 'b', 'c', 'd').stdout),
                         ['merge-driver', 'a', 'b', 'c', 'd'])  # fmt: skip

    def test_index_merge(self):
        """workbranch's merge of three files gets the path the side's program asks; a conflict is told in its terms."""
        self.write('root/bin/echo.py', 'import json, sys\nprint(json.dumps(sys.argv[1:]), file=sys.stderr)\n'
                   'print("index merge: x: CONFLICT\\n  request:a: status\\n  ours (HEAD) is left as it was in x",\n'
                   '      file=sys.stderr)\nsys.exit(1)\n')  # fmt: skip
        words = [f'{self.top}/copy/requests/index.json', '/m', '/n']
        done = self.bridge('index_bridge.py', '--root', f'{self.top}/copy', 'merge-driver', *words)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (1, '', 'conflict: request:a: status\n'))
        self.write('root/bin/echo.py', 'import json, sys\nprint(json.dumps(sys.argv[1:]), file=sys.stderr)\n')
        done = self.bridge('index_bridge.py', '--root', f'{self.top}/copy', 'merge-driver', *words)
        self.assertEqual((done.returncode, json.loads(done.stderr)),
                         (0, ['merge-driver', *words, 'requests/index.json']))  # fmt: skip

    def test_index_merge_in_folders_of_its_own(self):
        """A merge whose files lie in folders named for no collection gets the collection the entries name."""
        self.write('root/bin/echo.py', 'import json, sys\nprint(json.dumps(sys.argv[1:]), file=sys.stderr)\n')
        entry = {'kind': 'plan', 'name': 'p', 'path': 'custom/plans/planning/p.md'}
        words = []
        for side, items in (('base', []), ('ours', [entry]), ('theirs', [])):
            os.makedirs(os.path.join(self.top, side))
            self.write(f'{side}/index.json', json.dumps({'version': 1, 'items': items}))
            words.append(os.path.join(self.top, side, 'index.json'))
        done = self.bridge('index_bridge.py', '--root', self.top, 'merge-driver', *words)
        self.assertEqual(json.loads(done.stderr)[-1], 'plans/index.json')
        self.write('ours/index.json', '{')
        done = self.bridge('index_bridge.py', '--root', self.top, 'merge-driver', *words)
        self.assertEqual(json.loads(done.stderr)[-1], 'base/index.json')

    def test_index_of_a_path(self):
        """The data root of a path is judged by the index program that path holds; the root's own by the root's."""
        self.data['data_root'] = {'in': 'work', 'path': 'data', 'branch': 'developer'}
        self.save()
        data = os.path.join(self.root, 'works/w/api/data')
        os.makedirs(data)
        ask = ['index_bridge.py', '--root', data]
        done = self.bridge(*ask, 'next')
        self.assertEqual((done.returncode, done.stderr), (1, 'refused: bin/echo.py not found in w/api\n'))
        self.assertEqual(json.loads(self.bridge(*ask, 'check').stdout), ['--root', data, 'check'])
        os.makedirs(os.path.join(self.root, 'works/w/api/bin'))
        self.write('root/works/w/api/bin/echo.py', 'print("its own")\n')
        for words in (['next'], ['--plain', 'check']):
            self.assertEqual(self.bridge(*ask, *words).stdout, 'its own\n')
        self.assertEqual(json.loads(self.bridge('index_bridge.py', '--root', self.root, 'next').stdout),
                         ['--root', self.root, 'next'])  # fmt: skip


class IndexTerms(Lab):
    """The translation between the contract of workbranch and the index program of a side."""

    def test_shape(self):
        """The shapes of each transition commit."""
        shape = index_bridge.shape
        self.assertEqual(shape(['abc', 'request:a', '--to', 'doing'], ''), ['abc', 'request:a', '--to', 'doing'])
        self.assertEqual(shape(['abc', 'request:a', '--to', 'dropped', '--set', 'reason', '--set', 'by',
                                '--references', 'b'], ''),
                         ['abc', 'request:a', '--to', 'dropped', '--set', 'reason,by'])  # fmt: skip
        self.assertEqual(shape(['abc', 'plan:a', 'request:b', '--to', 'plan=archived', '--to', 'request=archived',
                                '--new-file', 'archive/README.md'], ''),
                         ['abc', 'plan:a', 'request:b', '--to', 'archived', '--readme'])  # fmt: skip
        self.assertEqual(shape(['abc', 'request:a', '--to', 'dropped', '--set', 'reason', '--set', 'by', '--new-file',
                                'archive/README.md'], ''),
                         ['abc', 'request:a', '--to', 'dropped', '--set', 'reason,by', '--readme'])  # fmt: skip
        for edited in (['--to', 'doing'], ['--to', 'dev', '--set', 'repos']):
            self.assertEqual(shape(['abc', 'request:a', *edited, '--edited'], ''),
                             ['abc', 'request:a', '--edited', *edited])  # fmt: skip
        steps = ['abc', 'request:a', '--set', 'steps']
        self.assertEqual(shape(steps, 'chore(requests): step s2 of a'), ['abc', 'request:a', '--step', 's2'])
        self.assertEqual(shape(steps, 'chore(requests): reset steps of a'), ['abc', 'request:a', '--reset'])
        self.assertEqual(shape(steps, 'chore(requests): steps of a'), ['abc', 'request:a', '--steps'])
        with self.assertRaises(caller.Usage):
            shape(['abc', 'plan:a', '--to', 'plan=archived', '--to', 'request=main'], '')

    def test_shape_of_a_steps_change(self):
        """Steps set with the request's file edited: the program's --steps goes alone, and accepts the file."""
        self.assertEqual(index_bridge.shape(['abc', 'request:a', '--set', 'steps', '--edited'], 'chore: steps of a'),
                         ['abc', 'request:a', '--steps'])  # fmt: skip

    def test_shape_of_a_drop(self):
        """A drop with its reason, its substitute and the references it moves in one commit passes as the program's own
        drop would write it; anything else the program refuses stays refused."""
        asked = 'shape c1 request:old --to dropped --set reason --set by --references new'.split()
        wait = {'kind': 'request', 'name': 'x', 'after': [{'name': 'old'}]}
        old = {'kind': 'request', 'name': 'old', 'status': 'dropped', 'reason': 'text', 'by': 'new'}
        fails = ['request:x: its entry changed, and it is not an item of this operation',
                 'request:old: field by changed ((none) -> new), not a field of this operation',
                 'request:old: field reason changed ((none) -> text), not a field of this operation']  # fmt: skip
        moved = {**wait, 'after': [{'name': 'new'}]}

        def answer(lines, now, again):
            """What the bridge answers when the program names those failures."""
            bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', self.root])
            failed = [f'FAIL shape: {line}' for line in lines]
            said = '\n'.join(['refused: 0123456789ab is not that operation alone:', *failed])
            asks = []

            def ask(words, options=None):
                """The program: every shape refused with those lines, or passed with none."""
                asks.append(words)
                return subprocess.CompletedProcess(words, 1 if lines else 0, '' if lines else 'shape: ok\n',
                                                   said if lines else '')  # fmt: skip

            items = {'requests/index.json': [now], 'archive/index.json': [old]}
            files = {path: json.dumps({'items': held}) for path, held in items.items()}
            with mock.patch.multiple(bridge, ask=ask, index_files=lambda data, commit: files,
                                     drop_again=lambda item, by, before: again):  # fmt: skip
                code, out, err = bridge.answer(list(asked), False)
            self.assertEqual(asks, [['shape', 'c1', 'request:old', '--to', 'dropped']])
            return code, out, err

        good = {'request:x': moved, 'request:old': old}
        self.assertEqual(answer(fails, moved, good), (0, 'shape: ok 0123456789ab (request:old)\n', ''))
        self.assertEqual(answer(fails[1:], moved, {}), (0, 'shape: ok 0123456789ab (request:old)\n', ''))
        self.assertEqual(answer([], moved, {})[:2], (0, 'shape: ok\n'))
        for lines, now in ((fails, {**moved, 'summary': 'other'}), ([*fails, 'notes.md: changed by the commit'], moved),
                           ([*fails, 'request:old: field summary changed (a -> b)'], moved)):  # fmt: skip
            self.assertEqual(answer(lines, now, good)[0], 1)
        self.assertIsNone(index_bridge.drop_of(['shape', 'c1', 'request:old', '--to', 'dropped']))
        self.assertIsNone(index_bridge.drop_of(['shape', 'c1', 'request:old', '--to', 'dev', '--set', 'repos']))

    def test_the_references_a_drop_moves(self):
        """What the product's index program writes when it drops an item replaced by another, on a copy of its files."""
        with open(PROFILES['product'], encoding='utf-8') as handle:
            facts = json.load(handle)
        product = os.path.join(os.path.dirname(PROFILES['product']), facts['root'])
        program = os.path.realpath(os.path.join(product, facts['caller']['programs']['index']))
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', os.path.join(self.root, 'data')], program)

        def entry(name, **more):
            """A request in to-do."""
            return {'kind': 'request', 'name': name, 'path': f'data/requests/to-do/{name}.md', 'status': 'to-do',
                    'summary': name, 'ready': True, 'since': '2026-11-16', 'created': '2026-11-16', **more,
                    'history': [{'at': '2026-11-16T10:00:00Z', 'event': 'status', 'from': None,
                                 'to': 'to-do'}]}  # fmt: skip

        waiting = entry('x', after=[{'name': 'old', 'order': 'required'}], notWith=['old'])
        before = {'requests/index.json': json.dumps({'version': 1, 'items': [entry('old'), entry('new'), waiting]})}
        after = bridge.drop_again('request:old', 'new', before)
        self.assertEqual((after['request:x']['after'], after['request:x']['notWith']),
                         ([{'name': 'new', 'order': 'required'}], ['new']))  # fmt: skip
        self.assertNotIn('request:old', after)
        self.assertEqual(bridge.drop_again('request:none', 'new', before), {})

    def test_lines(self):
        """The lines of archive, drop and steps-left as workbranch reads them."""
        self.assertEqual(index_bridge.archive_lines('archived: plan:a data/archive/plans/a.md\n'),
                         'moved: plan:a promoted -> archived (data/archive/plans/a.md)\n')  # fmt: skip
        self.assertEqual(index_bridge.archive_lines('nothing to archive\n'), 'nothing to archive\n')
        self.assertEqual(index_bridge.drop_lines('dropped: request:a to-do -> dropped p\n'
                                                 'referenced by: request:c (after), now b\n'
                                                 'referenced by: plan:d (request)\n', 'a'),
                         'dropped: request:a to-do -> dropped p\nmoved: request:c after a -> b\n'
                         'referenced by: plan:d (request)\n')  # fmt: skip
        self.assertEqual(index_bridge.left_lines('{"left": [{"id": "s1", "status": "doing", "effort": "low"}]}'),
                         's1 doing\n')  # fmt: skip

    def test_names(self):
        """acme--billing-api in workbranch is acme/billing-api in the index, both ways."""
        self.folder('projects/acme/billing-api')
        self.folder('data/tools/t')
        os.makedirs(os.path.join(self.root, 'data/.git'))
        names = index_bridge.Names(caller.Profile(self.profile))
        self.assertEqual([names.recorded(n) for n in ('acme--billing-api', 'data', 'gone--x')],
                         ['acme/billing-api', 'data', 'gone--x'])  # fmt: skip
        word = names.field('repos=[{"name":"acme--billing-api","sha":"1"}]')
        self.assertEqual(word, 'repos=[{"name":"acme/billing-api","sha":"1"}]')
        self.assertEqual(names.field('summary=[a--b]'), 'summary=[a--b]')
        entry = [{'name': 'acme/billing-api', 'sha': '1'}]
        shown = names.shown(json.dumps({'item': {'repos': entry, 'steps': [{'id': 's', 'sha': entry}]}}))
        self.assertNotIn('acme/billing-api', shown)

    def test_steps_reset(self):
        """--keep becomes the paths of the work that records the request."""
        self.folder('projects/acme/billing-api')
        os.makedirs(os.path.join(self.root, 'works/w/acme--billing-api/.git'))
        self.write('root/works/w/.request', 'data/requests/doing/a.md\n')
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', self.root])
        path = os.path.join(self.root, 'works/w/acme--billing-api')
        self.assertEqual(bridge.reset_words(['steps-reset', 'request:a', '--keep', 's1']),
                         ['steps-reset', 'request:a', '--at', f'acme/billing-api={path}'])  # fmt: skip
        with self.assertRaises(caller.Refused):
            bridge.reset_words(['steps-reset', 'request:b'])

    def test_shape_root_only(self):
        """shape --root-only for the program of today: a commit of no ref holding the commit's data root alone on its
        parent, so a path outside the data root is not judged; the commit itself where the data root is the top."""
        repo = os.path.join(self.root, 'repo')
        os.makedirs(os.path.join(repo, 'data', 'requests'))

        def git(*args):
            return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, check=True).stdout.strip()

        git('init', '-q', '-b', 'work')
        git('config', 'user.name', 'acme')
        git('config', 'user.email', 'acme@example.com')
        for text in ('a', 'b'):
            self.write('root/repo/CHANGELOG.md', f'{text}\n')
            self.write('root/repo/data/requests/index.json', f'{{"{text}": 1}}\n')
            git('add', '-A')
            git('commit', '-qm', f'chore(release): {text}')
        made = index_bridge.root_only(os.path.join(repo, 'data'), 'HEAD')
        self.assertEqual(git('diff-tree', '-r', '--name-only', '--no-commit-id', 'HEAD^', made),
                         'data/requests/index.json')  # fmt: skip
        self.assertEqual(git('log', '-1', '--format=%s', made), 'chore(release): b')
        self.assertEqual(git('status', '--short'), '')
        self.assertEqual(index_bridge.root_only(repo, 'HEAD'), 'HEAD')

    def test_reached(self):
        """reached --left --json: the program's rows as the requests reached and those left, each with why it stays,
        in the words of the program of today; its own call has no --left; an unknown option is a usage error."""
        rows = [{'name': 'a', 'reached': True, 'repos': [{'name': 'r', 'state': 'in'}]},
                {'name': 'b', 'reached': False, 'repos': [{'name': 'r', 'state': 'missing'}]},
                {'name': 'c', 'reached': False, 'repos': []},
                {'name': 'd', 'reached': False, 'repos': [{'name': 'custom', 'state': None}]},
                {'name': 'e', 'reached': False, 'repos': [{'name': 'x', 'state': 'outside'}]}]  # fmt: skip
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', self.root])
        asked = []

        def ask(words, options=None):
            asked.append(words)
            return subprocess.CompletedProcess(words, 0, json.dumps(rows), '')

        bridge.ask = ask
        done = bridge.reached(['reached', 'qa', '--at', 'r=abc', '--left', '--json'])
        self.assertEqual(asked, [['reached', 'qa', '--at', 'r=abc', '--json', '--workspace', self.root]])
        self.assertEqual(json.loads(done.stdout), {
            'items': [{'kind': 'request', 'name': 'a'}],
            'left': [{'item': 'request:b', 'why': 'r (not in qa yet)'},
                     {'item': 'request:c', 'why': 'no repos recorded'},
                     {'item': 'request:d', 'why': 'no qa, its repositories of custom/ go to main'},
                     {'item': 'request:e', 'why': 'every repository is outside the git flow'}],
        })  # fmt: skip
        self.assertNotIn('left', json.loads(bridge.reached(['reached', 'qa', '--json']).stdout))
        with self.assertRaises(caller.Usage):
            bridge.reached(['reached', 'qa', '--fast'])

    def test_reached_reads_the_repositories_of_the_workspace(self):
        """reached finds the repositories a request names from the side's workspace: above the data root of its own
        checkout, even when workbranch gives the data root of a temporary clone of it; above the data root given when
        that root lives in the work repository."""
        asked = []

        def ask(words, options=None):
            asked.append(words[words.index('--workspace') + 1])
            return subprocess.CompletedProcess(words, 0, '[]', '')

        moves = os.path.join(self.top, 'root', 'data', '.git', 'workbranch-moves.x', 'data')
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', moves])
        bridge.ask = ask
        bridge.reached(['reached', 'qa', '--at', 'r=abc', '--left', '--json'])
        self.data['data_root'] = {'in': 'work', 'path': 'maintainers', 'branch': 'developer'}
        self.save()
        work = os.path.join(self.top, 'root', 'works', 'w', 'given', 'maintainers')
        bridge = index_bridge.Bridge(caller.Profile(self.profile), ['--root', work])
        bridge.ask = ask
        bridge.reached(['reached', 'qa', '--json'])
        self.assertEqual(asked, [self.root, os.path.dirname(work)])


if __name__ == '__main__':
    unittest.main()

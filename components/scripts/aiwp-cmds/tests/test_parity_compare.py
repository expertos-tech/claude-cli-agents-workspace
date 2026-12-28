"""Tests of parity/compare.py that need no repository with commits: two canned recordings and the admissions of a matrix
of the test's own, in temporary folders (parity_support.py).

Run: python3 -I components/scripts/aiwp-cmds/tests/test_parity_compare.py [<TestCase>[.<test>]...]
"""

import contextlib
import copy
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parity import compare, lab, matrix  # noqa: E402
from parity_support import HERE, WORK, A, B, Temporary, read_json  # noqa: E402


def blank(**facts):
    """A repository of a state."""
    return {'bare': False, 'head': 'ref: refs/heads/main', 'refs': {}, 'config': [], 'hooks': {}, 'status': [],
            'files': {}, **facts}  # fmt: skip


class CompareTest(Temporary):
    """Two canned recordings and the admissions of a matrix of the test's own."""

    def setUp(self):
        """A matrix with one scenario and one decision of each kind."""
        super().setUp()
        self.entry = {'title': 't', 'sources': {'P': {'suite': 's.sh', 'function': 'test_a'}}, 'rows': ['I-001'],
                      'decisions': ['D-10']}  # fmt: skip
        self.data = {
            'sides': {'P': {'script': 'scripts/x.sh', 'profile': 'product'}},
            'rename': {'pattern': r'\bx\.sh\b|\by\.sh\b', 'with': '<command>', 'decision': 'um-comando', 'why': 'w'},
            'messages': {'open': {'decision': 'D-1', 'why': 'w'}},
            'admissions': {
                'own commits': {'what': ['history'], 'key': 'refs/heads/main$', 'new': '.', 'decision': 'D-10',
                                'why': 'w'},
                'keys': {'what': ['config'], 'key': r'\.kind$', 'new': '.', 'decision': 'Gap 8', 'why': 'w'},
            },
            'always': ['keys'], 'by_decision': {'D-10': ['own commits']},
            'scenarios': {'S-001': self.entry}, 'left_out': {}, 'elsewhere': {},
        }  # fmt: skip
        self.objects = compare.store.Store(os.path.join(self.top, 'objects'))
        for name, text in (('1' * 40, 'one\n'), ('2' * 40, 'two\n')):
            self.objects.write('blob', name, text.encode())

    def commit(self, sha, files, message='m', parents=()):
        """Keeps a commit with the given files ({<path>: <blob>})."""
        tree = lab.digest([(path, blob.encode()) for path, blob in files.items()])
        self.objects.put('tree', tree, {path: ['100644', blob] for path, blob in files.items()})
        self.objects.put('commit', sha, {'parents': list(parents), 'tree': tree, 'message': message})

    def judged(self, old, new):
        """The differences of two lists of calls ({argv, exit, out, state})."""
        results = {}
        for variant, calls in (('old', old), ('new', new)):
            folder = os.path.join(self.top, variant)
            lab.remove(folder)
            os.makedirs(os.path.join(folder, 'calls'))
            legacy = {'section': 'aiwp', 'keys': {'branch': 'branch', 'base': 'base'}}
            lab.write_json(os.path.join(folder, 'run.json'),
                           {'fixtures': f'{folder}/t', 'lab': '/lab', 'legacy': legacy})  # fmt: skip
            for number, call in enumerate([*calls, {'kind': 'end'}], 1):
                lab.write_json(os.path.join(folder, 'calls', f'{number:04d}.json'), {
                    'kind': call.get('kind', 'command'), 'argv': call.get('argv', []), 'exit': call.get('exit', 0),
                    'stdout': call.get('out', ''), 'stderr': '',
                    'state': {'repositories': call.get('state', {}), 'files': call.get('files', {})},
                })  # fmt: skip
            results[variant] = {'exit': 0, 'timeout': False, 'start': 1000.0, 'end': 1001.0}
        held = matrix.Matrix(copy.deepcopy(self.data))
        judge = compare.Judge(self.top, held.entries['S-001'], held.sides['P'], held, results)
        found = [(one['what'], one['key'], one.get('decision')) for one in judge.judge()]
        self.notes = judge.notes
        return found

    def test_the_same(self):
        """Two runs that differ only in shas and places have no difference."""
        self.commit(A, {'a': '1' * 40})
        self.commit(B, {'a': '1' * 40})
        calls = [[{'argv': ['status'], 'out': f'{self.top}/{side}/t/x at {sha}',
                   'state': {'app': blank(refs={'refs/heads/main': sha}, files={'a': '1' * 40})}}]
                 for side, sha in (('old', A), ('new', B))]  # fmt: skip
        self.assertEqual(self.judged(*calls), [])

    def test_exit_and_text(self):
        """An exit is never the text's; a text of a side's program must be the same but for the command's name."""
        found = self.judged([{'argv': ['up', 'w'], 'out': 'one'}], [{'argv': ['up', 'w'], 'out': 'two', 'exit': 1}])
        self.assertEqual(found, [('exit', 'call 1', None), ('text', 'stdout of call 1', None)])
        found = self.judged([{'argv': ['up'], 'out': 'run x.sh up'}], [{'argv': ['up'], 'out': 'run y.sh up'}])
        self.assertEqual(found, [('text', 'call 1', 'um-comando')])

    def test_the_names_a_message_cites(self):
        """A message of the component may say it another way, but not lose a name of the line or of a branch."""
        state = {'app': blank(refs={'refs/heads/feat/add': A})}
        self.commit(A, {})
        old = {'argv': ['open', 'billing-api'], 'out': 'refused: billing-api on feat/add', 'state': state}
        found = self.judged([old], [{**old, 'out': 'no: billing-api, feat/add is open'}])
        self.assertEqual(found, [('text', 'call 1', 'D-1')])
        found = self.judged([old], [{**old, 'out': 'no: billing-api'}])
        self.assertEqual(found, [('names', 'call 1', None), ('text', 'call 1', 'D-1')])
        run = {'argv': ['open', '2026-11-16-add/api'], 'out': 'not found: 2026-11-16-add/api'}
        found = self.judged([run], [{**run, 'out': 'no path api in the work 2026-11-16-add'}])
        self.assertEqual(found, [('text', 'call 1', 'D-1')])
        found = self.judged([run], [{**run, 'out': 'no such path in the work 2026-11-16-add'}])
        self.assertEqual(found, [('names', 'call 1', None), ('text', 'call 1', 'D-1')])
        self.data['messages']['step'] = {'decision': 'D-1', 'why': 'w'}
        step = {'argv': ['step', 'start', 'w'], 'out': 'step start: w is up to date'}
        self.assertEqual(self.judged([step], [{**step, 'out': 'up to date: w'}]), [('text', 'call 1', 'D-1')])
        self.assertEqual(self.judged([step], [{**step, 'out': 'up to date'}])[0], ('names', 'call 1', None))
        level = {'argv': ['open', 'api', '--level', '1'], 'out': 'usage: open api, 1 name'}
        found = self.judged([level], [{**level, 'out': 'usage: open api'}])
        self.assertEqual(found, [('text', 'call 1', 'D-1')])

    def test_the_facts_of_a_status(self):
        """The counts of each path are the same in both forms, or the difference is said; a line the new text lacks
        too."""
        self.data['messages']['status'] = {'decision': 'D-1', 'why': 'w'}
        old = {'argv': ['status', WORK], 'out': (
            f'.work/clones/{WORK}  request=maintainers/requests/doing/a.md\n'
            f'.work/clones/{WORK}/api  branch=feat/add ahead=? not-pushed=2 uncommitted=1 in-developer=no  (origin not '
            f'fetched: as of the last fetch)\n.work/clones/{WORK}/lone  not a clone made by open\n  copy: api\n'
            'stale: maintainers/requests/doing/b.md is in doing\n')}  # fmt: skip
        said = (f'{WORK}: feat/add at /w/{WORK}/api\n  api: base developer, ahead unknown, not pushed 2, uncommitted '
                '1, in origin/developer: no, as of the last fetch\n  api: owner=none\n'
                f'{WORK}/lone  not a work branch path\n  request=maintainers/requests/doing/a.md\n  copy: api\n'
                'stale: maintainers/requests/doing/b.md is in doing and no work records it\n')  # fmt: skip
        same = ('text', 'call 1', 'D-1')
        self.assertEqual(self.judged([old], [{**old, 'out': said}]), [same])
        for change, key in ((('not pushed 2', 'not pushed 0'), f'not pushed of {WORK}/api'),
                            (('ahead unknown', 'ahead 1'), f'ahead of {WORK}/api'),
                            (('uncommitted 1', 'uncommitted 3'), f'uncommitted of {WORK}/api'),
                            ((': no, as', ': yes, as'), f'in its base of {WORK}/api'),
                            ((': feat/add at', ': main at'), f'branch of {WORK}/api'),
                            (('doing/a.md', 'doing/c.md'), f'request of {WORK}'),
                            ((f'{WORK}/lone  not a work branch path\n', ''), f'{WORK}/lone'),
                            (('  copy: api\n', ''), 'a line'),
                            (('doing/b.md', 'doing/c.md'), 'stale requests')):  # fmt: skip
            found = self.judged([old], [{**old, 'out': said.replace(*change)}])
            self.assertEqual(found, [('fact', f'call 1: {key}', None), same], change)
        product = {**old, 'out': f'.work/clones/{WORK}/api  branch=b base=main ahead=0 not-pushed=0 uncommitted=0 '
                                 'owner=s\n'}  # fmt: skip
        said = (f'{WORK}: b at /w/{WORK}/api\n  base main, ahead 0, not pushed 0, uncommitted 0, in origin/main: yes\n'
                '  owner=s\n  request=none\n')  # fmt: skip
        self.assertEqual(self.judged([product], [{**product, 'out': said}]), [same])
        for change, key in ((('base main', 'base qa'), 'base'), (('owner=s', 'owner=none'), 'owner')):
            found = self.judged([product], [{**product, 'out': said.replace(*change)}])
            self.assertEqual(found, [('fact', f'call 1: {key} of {WORK}/api', None), same])

    def test_what_a_run_printed(self):
        """The output of the program that run ran is found in the new one; the lines of the command itself may be said
        another way."""
        self.data['messages']['run'] = {'decision': 'D-1', 'why': 'w'}
        same, lost = ('text', 'call 1', 'D-1'), ('printed', 'call 1', None)
        run = {'argv': ['run', WORK, '--', 'git', 'commit'],
               'out': 'one\ntwo\naiwp: pushed feat/add 1234567\nthree\n'}  # fmt: skip
        for new, found in (('one\ntwo\npushed feat/add 123456789012\nthree\n', [same]),
                           ('warning: no session\none\ntwo\nthree\n', [same]), ('one\nthree\n', [lost, same]),
                           ('two\none\nthree\n', [lost, same]), ('', [lost, same])):  # fmt: skip
            self.assertEqual(self.judged([run], [{**run, 'out': new}]), found, new)
        for out in ('refused: nothing was run:\n  curl: not on the list\n', 'error: usage: run <work> -- <command>\n',
                    'caw-work: refused: a commit on developer\n'):  # fmt: skip
            self.assertEqual(self.judged([{**run, 'out': out}], [{**run, 'out': 'refused: no'}]), [same], out)
        for out in ('error: the build broke\n', 'refused: nothing was run:\n  why\nerror: x\n'):
            self.assertEqual(self.judged([{**run, 'out': out}], [{**run, 'out': 'refused: no'}]), [lost, same], out)

    def test_a_refusal_gone_is_the_one_the_decision_is_about(self):
        """The refusal of a company term is not made any more; a lock or the refusal of a secret that is gone in the
        same command is a failure, in the exit and in what it left."""
        delivered = read_json(os.path.join(HERE, 'parity', 'matrix.json'))['admissions']
        for name in ('a push no company term stops', 'what a push no company term stops left'):
            self.data['admissions'][name] = {**delivered[name], 'side': 'P'}
            self.data['always'].append(name)
        self.data['messages']['push'] = {'decision': 'D-1', 'why': 'w'}
        self.commit(A, {'a': '1' * 40})
        self.commit(B, {'a': '2' * 40})
        states = [{'app': blank(refs={'refs/heads/feat/add': sha})} for sha in (A, B)]
        new = {'argv': ['push', 'w'], 'out': 'pushed', 'state': states[1]}
        for refusal, decision in (
            ('WARNING: a company term in what this push would send (the lines above)', 'BR-9'),
            ('caw-work: refused: the terms scan failed', 'BR-9'),
            ('caw-work: refused: a promotion clone pushes nothing: its publication does', None),
            ('caw-work: refused: developer is a permanent branch', None),
            ('caw-work: refused: a force push', None),
            ('aiwp: refused: a secret in the commits above', None),
            ('caw-work: refused: the remote cannot be read to know what is already there', None),
        ):
            old = {'argv': ['push', 'w'], 'exit': 1, 'out': f'{refusal}\n', 'state': states[0]}
            self.assertEqual(self.judged([old], [new]), [
                ('exit', 'call 1', decision), ('text', 'call 1', 'D-1'), ('ref', 'app:refs/heads/feat/add', decision),
            ], refusal)  # fmt: skip
        # A state is of the calls so far, an exit of its own call.
        term = {'argv': ['push', 'w'], 'out': 'WARNING: a company term in what this push', 'state': states[0]}
        lock = {'argv': ['push', 'w'], 'exit': 1, 'out': 'caw-work: refused: a force push', 'state': states[0]}
        found = self.judged([term, lock], [{**new, 'state': states[0]}, new])
        self.assertEqual(found[1:], [('exit', 'call 2', None), ('text', 'call 2', 'D-1'),
                                     ('ref', 'app:refs/heads/feat/add', 'BR-9')])  # fmt: skip

    def test_refs(self):
        """Other files fail, and so does a ref missing; the same files by other commits only where a decision says."""
        self.commit(A, {'a': '1' * 40}, 'start and move')
        self.commit('c3' * 20, {'a': '2' * 40}, 'start')
        self.commit(B, {'a': '1' * 40}, 'move', ['c3' * 20])
        self.commit('d4' * 20, {'a': '2' * 40}, 'start and move')

        def refs(**held):
            """One call that leaves a repository with refs."""
            return [{'argv': ['x'], 'state': {'app': blank(refs={f'refs/heads/{k}': v for k, v in held.items()})}}]

        self.assertEqual(self.judged(refs(main=A), refs(main=B)), [('history', 'app:refs/heads/main', 'D-10')])
        self.assertEqual(self.judged(refs(other=A), refs(other=B)), [('history', 'app:refs/heads/other', None)])
        self.assertEqual(self.judged(refs(main=A), refs(main='d4' * 20)), [('ref', 'app:refs/heads/main', None)])
        self.assertEqual(self.judged(refs(main=A, x=A), refs(main=A)), [('ref', 'app:refs/heads/x', None)])

    def test_the_record_in_its_new_keys(self):
        """The old record's keys are the new one's; a value that changed and a key that is gone fail."""
        old = {'argv': ['x'], 'state': {'app': blank(config=['aiwp.branch=feat/a', 'aiwp.base=developer'])}}
        new = ['branch.feat/a.base=developer', 'branch.feat/a.kind=project']
        found = self.judged([old], [{'argv': ['x'], 'state': {'app': blank(config=new)}}])
        self.assertEqual(found, [('config', 'app:branch.feat/a.kind', 'Gap 8')])
        found = self.judged([old], [{'argv': ['x'], 'state': {'app': blank(config=['branch.feat/a.base=main'])}}])
        self.assertEqual(found, [('config', 'app:branch.feat/a.base', None)])

    def test_files_status_and_repositories(self):
        """A file, a status and a repository of one side only; the script under test itself is never one."""
        old = blank(files={'a': '1' * 40, 'scripts/x.sh': '1' * 40}, status=['?? a'])
        new = blank(files={'a': '2' * 40, 'scripts/x.sh': '2' * 40})
        found = self.judged([{'argv': ['x'], 'state': {'app': old, 'gone': blank()}, 'files': {'log': '1' * 40}}],
                            [{'argv': ['x'], 'state': {'app': new}}])  # fmt: skip
        self.assertEqual(found, [('file', ':log', None), ('status', 'app', None), ('file', 'app:a', None),
                                 ('repository', 'gone', None)])  # fmt: skip

    def test_lines_of_the_component_in_another_text(self):
        """A gate that prints a line of a hook: only that line may differ."""
        self.data['lines'] = [{'pattern': r'^(old|new): pushed.*\n?', 'decision': 'D-4', 'why': 'w'}]
        old = {'argv': ['gate'], 'out': '== 1\nold: pushed x\n== 2\n'}
        self.assertEqual(self.judged([old], [{**old, 'out': '== 1\nnew: pushed y\n== 2\n'}]),
                         [('text', 'call 1', 'D-4')])  # fmt: skip
        self.assertEqual(self.judged([old], [{**old, 'out': '== 1\nnew: pushed y\n== 3\n'}]),
                         [('text', 'stdout of call 1', None)])  # fmt: skip

    def test_the_stand_ins_of_a_suite(self):
        """The files a suite makes anew for itself are not compared; the others are."""
        self.data['sides']['P']['stubs'] = {'s.sh': '(^|/)fx/'}
        old, new = ({'argv': ['x'], 'files': {'t/fx/key': name * 40, 't/key': name * 40}} for name in '12')
        self.assertEqual(self.judged([old], [new]), [('file', ':t/key', None)])

    def scanned(self, *texts):
        """The calls after which the log of the stand-in of the scan holds each text (None: no log)."""
        calls = []
        for number, text in enumerate(texts):
            name = f'{len(self.logs) + number:040x}'
            self.objects.write('blob', name, (text or '').encode())
            calls.append({'argv': ['push'], 'files': {} if text is None else {'top/scan.test_a.log': name}})
        self.logs += texts
        return calls

    def test_the_scans_of_a_call(self):
        """What counts is that a scan ran after each call: one more, or of other commits, is D-8's; one that is gone is
        a failure, also when another call of the same scenario still scans."""
        delivered = read_json(os.path.join(HERE, 'parity', 'matrix.json'))
        name = 'a secret scan more, or of other commits'
        self.data.update(scans=delivered['scans'], always=[name])
        self.data['admissions'][name] = delivered['admissions'][name]
        self.logs, one, two = [], f'scan {A} --not {B}\n', f'scan {B} --not {A} {A}\n'
        key = ':top/scan.test_a.log'
        for old, new, found, notes in (
            ((one,), (one,), [], 0),
            ((one, one + one), (one, one + one), [], 0),
            ((one,), (one + one,), [('scan', key, 'D-8')], 1),
            ((one,), (one + two,), [('scan', key, 'D-8')], 0),
            ((None, one), (one, one + two), [('scan', key, 'D-8'), ('scan', key, 'D-8')], 0),
            ((one,), (None,), [('scan', key, None)], 0),
            ((one, one + two), (one, one), [('scan', key, None)], 0),
            ((one, one + two), (one + one, one + one), [('scan', key, 'D-8'), ('scan', key, None)], 1),
            ((one, two), (one, two), [], 0),
            ((one + two,), (two,), [('scan', key, None)], 0),
            ((one + one,), (two,), [('scan', key, None)], 0),
            (('other\n',), ('another\n',), [], 0),
        ):
            self.assertEqual((self.judged(self.scanned(*old), self.scanned(*new)), len(self.notes)), (found, notes))

    def delivered(self, *names):
        """Puts admissions of the delivered matrix in the one of the test, for every scenario and its side."""
        held = read_json(os.path.join(HERE, 'parity', 'matrix.json'))
        every, self.data['no_longer_refused'] = held['admissions'], held['no_longer_refused']
        for name in names:
            self.data['admissions'][name] = {**every[name], 'side': 'P'}
            self.data['always'].append(name)

    def test_the_file_of_a_request_that_moved(self):
        """The line that names it after a move is a fact of its own: another wording keeps the path, or the difference
        is said, admitted only by an entry that says what stands in its place."""
        self.data['messages']['close'] = {'decision': 'D-1', 'why': 'w'}
        text, gone = ('text', 'call 1', 'D-1'), ('request', 'call 1', None)
        old = {'argv': ['close', WORK, '--discard', '--start-over'],
               'out': 'closed: w\nrequest: custom/requests/doing/r.md stays in doing/\n'}  # fmt: skip
        for said, found in (
            ('request: custom/requests/doing/r.md (still there)\n', [text]), ('discarded: w\n', [gone, text]),
            ('request: custom/requests/to-do/r.md\n', [gone, text]), ('request:r moved\n', [gone, text]),
        ):  # fmt: skip
            self.assertEqual(self.judged([old], [{**old, 'out': said}]), found, said)
        self.delivered('the request a start over leaves in progress')
        self.entry['admits'] = ['the request a start over leaves in progress']
        stays = f'started over: {WORK}; request:r stays in progress\nnext: open feat/add --request r\n'
        self.assertEqual(self.judged([old], [{**old, 'out': stays}]), [('request', 'call 1', 'D-1'), text])
        self.assertEqual(self.judged([old], [{**old, 'out': f'started over: {WORK}\n'}]), [gone, text])
        self.assertEqual(self.judged([old], [{**old, 'argv': old['argv'], 'out': 'x\n'}])[0], gone)

    def test_what_run_executes_and_did_not(self):
        """A command run refused and now executes is D-7's only for a line of the matrix's closed list, refused by the
        list of the old command alone: not another line, one more reason, or one of the place or of a remote, whatever
        an earlier call said; one it executed and now refuses is admitted by nothing."""
        self.delivered('run judged by the judge of place', 'what a command run no longer refuses did')
        self.data['messages']['run'] = {'decision': 'D-1', 'why': 'w'}
        listed = "not on run's list: run it as a plain command (the permission mode decides)"
        option = "git rebase -i: -i is not on run's list of options for git rebase"
        plain, denied = 'refused: nothing was run:\n  {}\n', 'denied: /x is outside the path\n'
        text, states = ('text', 'call 1', 'D-1'), [{'app': blank(files={'a': name * 40})} for name in '12']
        for line, why, code, decision in (
            ('env true', f'env: {listed}', 0, 'D-7'), ('git', f'git : {listed}', 1, 'D-7'),
            ('git rebase -i HEAD', option, 0, 'D-7'),
            ('git archive --exec=x HEAD', f'git archive: {listed}', 0, 'D-7'),
            ('env true x', f'env: {listed}', 0, None), ('env', f'env: {listed}', 0, None),
            ('env true', '/x: a path outside the clone', 0, None), ('env true', 'chmod on the clone itself', 0, None),
            ('env true', f'/x: a path outside the clone\n  env: {listed}', 0, None),
            ('git rebase -i HEAD', f'git rebase: {listed}', 0, None),
            ('touch marker ../../escape', '../../escape: a path outside the clone', 0, None),
            ('cat /etc/x', '/etc/x: a path outside the clone', 0, None),
            ('cat ~/x', '~/x: a path under ~ is outside the clone', 1, None),
            ('touch .GIT/x', ".GIT/x: a path in the clone's git dir (.git, its hooks and config)", 1, None),
            ('rm -rf .', 'rm on the clone itself', 1, None), ('chmod -R 777 .', 'chmod on the clone itself', 0, None),
            ('git config core.hooksPath x', 'git config: only --get, --get-all, --list or -l', 0, None),
            *((line, f'{name}: {listed}', code, None) for line, name, code in (
                ('curl example.com', 'curl', 0), ('gh pr list', 'gh', 0), ('ssh host ls', 'ssh', 255),
                ('npm publish', 'npm', 1), ('git lfs push origin', 'git lfs', 1),
                ('git send-pack x', 'git send-pack', 1), ('git subtree push -P a o b', 'git subtree', 1),
                ('git maintenance start', 'git maintenance', 0),
            )),
        ):  # fmt: skip
            old = {'argv': ['run', WORK, '--', *line.split()], 'exit': 1, 'out': plain.format(why), 'state': states[0]}
            now = {**old, 'exit': code, 'out': 'its output\n', 'state': states[1]}
            wanted = [('ran', 'call 1', decision), *([('exit', 'call 1', decision)] if code != 1 else []), text,
                      ('file', 'app:a', decision)]  # fmt: skip
            self.assertEqual(self.judged([old], [now]), wanted, (line, why))
        good = {'argv': ['run', WORK, '--', 'env', 'true'], 'exit': 1, 'out': plain.format(f'env: {listed}')}
        bad = {**good, 'argv': ['run', WORK, '--', 'env', 'x'], 'state': states[0]}
        found = self.judged([good, bad], [good, {**bad, 'exit': 0, 'out': 'x\n', 'state': states[1]}])
        self.assertEqual(found, [('ran', 'call 2', None), ('exit', 'call 2', None), ('text', 'call 2', 'D-1'),
                                 ('file', 'app:a', None)])  # fmt: skip
        refused = plain.format(f'grep: {listed}')
        run = {'argv': ['run', WORK, '--', 'grep', 'x', 'a'], 'exit': 1}
        self.assertEqual(self.judged([run], [{**run, 'out': denied}]), [('ran', 'call 1', None), text])
        self.assertEqual(self.judged([{**run, 'out': refused}], [{**run, 'out': denied}]), [text])
        absent = {**run, 'exit': 127, 'out': 'error: cannot run x: [Errno 2] No such file; nothing was run\n'}
        self.assertEqual(self.judged([{**run, 'out': refused}], [absent]), [('exit', 'call 1', None), text])

    def test_a_crash_and_a_failure_that_says_nothing(self):
        """A traceback of the new command fails in every call, one a step leaves out too; so does a failure with no
        reason. No admission may name them."""
        crash = 'Traceback (most recent call last):\n  File "x.py", line 1\nOSError: x\n'
        refused = {'argv': ['open', 'w'], 'exit': 1, 'out': 'refused: w is not eligible\n'}
        found = self.judged([refused], [{**refused, 'out': crash}])
        self.assertIn(('crash', 'call 1', None), found)
        found = self.judged([refused], [{**refused, 'out': 'refused: w is not eligible\n' + crash}])
        self.assertEqual(found, [('crash', 'call 1', None), ('text', 'call 1', 'D-1')])
        for out in ('', 'path: w\n'):
            found = self.judged([refused], [{**refused, 'out': out}])
            self.assertIn(('silent', 'call 1', None), found, out)
        stopped = {'argv': ['step', 'start', WORK], 'exit': 3, 'out': 'conflict: app: a.txt\n'}
        said = 'conflict: /x/app: a.txt\nresolve the conflicts of 1 path(s), commit each\n'
        self.data['messages']['step'] = {'decision': 'D-1', 'why': 'w'}
        self.assertEqual(self.judged([stopped], [{**stopped, 'out': said}]), [('text', 'call 1', 'D-1')])
        self.entry['skip'] = [{'call': '^command later', 'decision': 'O-5', 'why': 'w'}]
        found = self.judged([{'argv': ['later']}], [{'argv': ['later'], 'exit': 1, 'out': crash}])
        self.assertEqual(found, [('crash', 'call 1', None), ('skipped', 'call 1', 'O-5')])
        for what in ('crash', 'silent'):
            data = copy.deepcopy(self.data)
            data['admissions']['never'] = {'what': [what], 'key': '^call 1$', 'decision': 'D-1', 'why': 'w'}
            with self.assertRaises(matrix.Wrong):
                matrix.Matrix(data)

    def test_the_reasons_of_a_refused_close(self):
        """What each path would lose is a fact of it: a reason gone fails, one more does not."""
        self.data['messages']['close'] = {'decision': 'D-1', 'why': 'w'}
        text, head = ('text', 'call 1', 'D-1'), f'refused: closing {WORK} would lose (nothing was closed):\n'
        one = {'argv': ['close', WORK], 'exit': 1, 'out': (
            f'refused: closing .work/clones/{WORK} would lose:\n  api: files changed and not committed\n'
            '  api: a stash\n  notes.txt: not a clone made by open\ncommit, push or merge it first\n')}  # fmt: skip
        lines = ['  - files changed and not committed\n', '  - a stash\n', '  - notes.txt: not a work branch path\n']
        self.assertEqual(self.judged([one], [{**one, 'out': head + ''.join(lines)}]), [text])
        more = ''.join([*lines, '  - commits not on the remote\n'])
        self.assertEqual(self.judged([one], [{**one, 'out': head + more}]), [text])
        for gone, key in enumerate(('api: files not committed', 'api: a stash', 'notes.txt: no work path')):
            left = ''.join(line for number, line in enumerate(lines) if number != gone)
            found = self.judged([one], [{**one, 'out': head + left}])
            self.assertEqual(found, [('loss', f'call 1: {key}', None), text])
        two = {**one, 'out': (f'refused: closing .work/clones/{WORK} would lose:\n  api: a stash\n'
                              '  web: feat/add is not in origin/developer\n'
                              '  web: origin could not be fetched: x\n')}  # fmt: skip
        said = (f'{head}  /w/{WORK}/api:\n    - a stash\n  /w/{WORK}/web:\n    - feat/add is not in '
                'origin/developer\n    - origin could not be fetched: x\n')  # fmt: skip
        self.assertEqual(self.judged([two], [{**two, 'out': said}]), [text])
        moved = said.replace('/api:', '/x:').replace('/web:', '/api:').replace('/x:', '/web:')
        self.assertEqual(
            [one[1] for one in self.judged([two], [{**two, 'out': moved}])[:3]],
            [f'call 1: {key}' for key in ('api: a stash', 'web: not in its base', 'web: the remote not read')],
        )
        other = self.judged([two], [{**two, 'out': f'refused: closing {WORK} is not possible\n'}])
        self.assertEqual([one[0] for one in other], ['loss', 'loss', 'loss', 'text'])

    def test_the_kind_of_a_refusal(self):
        """Two refusals of a call say the same thing in the words of either command, or the difference is said."""
        text = ('text', 'call 1', 'D-1')
        old = {'argv': ['open', 'w'], 'exit': 1}
        for before, after, same in (
            ('error: not found: .work/clones/w', 'refused: no work w in /x/.work/clones', True),
            ('aiwp: refused: a clone never pushes to qa', 'refused: only refs/heads/w is pushed, never qa', True),
            ('error: not found: .work/clones/w', 'refused: w holds a secret (the scan above)', False),
            ('refused: the secret scan of w did not run', 'refused: w holds a secret (the scan above)', False),
            ('fatal: refused by the test\nerror: could not read origin', 'refused: could not read origin', False),
            ('refused: could not read origin', 'fatal: refused by the test\nrefused: could not read origin', True),
            ('error: "path": "a.md", "content": null', 'refused: request:r: its file is gone: a.md', True),
            ('error: refused: w is a promotion clone: /x moves its requests',
             'refused: /x/app is a release path (a checkout where a version commit is made)', True),
            ('error: the index could not say whether request:r has steps left: x',
             'refused: the index could not say whether request:r has waves left: x', True),
            ('error: the commit is not only start a: rolled back, nothing was pushed',
             'refused: the commit of a failed: rolled back; nothing was pushed:\nfatal: no space', True),
            ('error: could not fetch developer', 'refused: could not read origin:\nfatal: no route', True),
            ('error: --at needs a sha', 'error: --at takes <path name>=<sha>,...', True),
            ('error: request:r has one step or none', 'refused: request:r runs as one wave, with no step start', True),
            ('error: --at: app nope is not in the work branch', 'refused: /w/app: nope is not a commit of w', True),
            ('refused: app: main is a base and is never deleted', 'refused: main is no such: never deleted', True),
            ('error: scripts/index.py not found', "refused: can't open file 'index.py': [Errno 2] No file", True),
            ('error: every step of request:r is done: /merge takes it', 'refused: request:r is not one of w', False),
            ('refused: another operation is writing a base of this repository: pid=1 operation=x; it must end first',
             'refused: promote qa is running in /w/.work/merges/app since 2026-12-01T00:00:00Z (pid 1)', True),
            ('error: qa of the remote of app is at abc, not def: someone moved it meanwhile; tell the human',
             'refused: origin/qa is at abc, not at def: someone moved it meanwhile; nothing else changed', True),
            ('error: the moon is behind the hill', 'refused: the moon is still behind the hill', True),
            ('error: the moon is behind the hill', 'refused: another thing', False),
            ('error: refused: a promotion happens only when the person types /promote in this session (no id)',
             'refused: no order: there is no CLAUDE_CODE_SESSION_ID in this environment', True),
            ('error: not found: .work/clones/w/x',
             'error: no fix in w: open it first (open fix-qa/<slug> --work w)', True),
            ('error: .work/clones/w/a is on feat/x, not on a fix of qa or main (fix-qa/<slug>, fix-main/<slug>): '
             '/bugfix',
             'error: w is on feat/x, not on a fix of qa or main (fix-qa/<slug>, fix-main/<slug>): bugfix', True),
            ('error: developer moved since the promotion opened: close it (close w --discard); nothing moved',
             'refused: --ref abc is not built on origin/developer (def): publishing it would drop 1 commit', True),
            ('error: HEAD of the promotion clone is not the version commit "chore(release): v1"; nothing moved',
             'refused: --ref abc is not one commit on origin/developer (def): its parents are 123', True),
            ('error: the remote of x refused main; b is pushed, but the pull request could not be opened: open it',
             'refused: the pull-request program for b: exit 1: the pull request b -> main is not open', True),
            ('error: no fix of w published: bugfix publish w first',
             'error: no fix in w: open it first (open ...)', True),
            ('error: projects/a: qa moved after the gate\'s phase 1 (it is not at abc any more): run the gate again',
             'refused: --base abc is not an ancestor of --commit def: the proof is of the difference from the base',
             True),
            ('error: projects/a: the clone moved or changed after the gate\'s phase 1: run the gate again',
             'error: .work/clones/w/a has files not committed: commit them first; nothing moved', True),
            ('error: app has changes not committed (a merge to finish): commit them in the clone, then step again',
             'error: .work/clones/w/a has files not committed: commit them first; nothing moved', False),
            ('error: no fix of --help published: bugfix publish --help first', 'error: no fix in w: open it first',
             False),
        ):  # fmt: skip
            found = self.judged([{**old, 'out': f'{before}\n'}], [{**old, 'out': f'{after}\n'}])
            self.assertEqual(found, [text] if same else [('reason', 'call 1', None), text], (before, after))

    def test_the_remote_branch_a_close_deletes(self):
        """The close of a merged work takes its branch from the remote (Gap 6): only a close both commands made, of the
        work whose path was on that branch; never one refused, a --discard, or a start over, which both delete."""
        self.delivered('the remote branch deleted by a close')
        self.commit(A, {})
        origin = {'o.git': blank(refs={'refs/heads/feat/add': A})}
        opened = {'argv': ['up']}
        for words, codes, path, decision in (
            ([], (0, 0), f'{WORK}/app', 'Gap 6'), ([], (1, 1), f'{WORK}/app', None), ([], (1, 0), f'{WORK}/app', None),
            ([], (0, 1), f'{WORK}/app', None), ([], (0, 0), '2026-12-22-other/app', None), ([], (0, 0), None, None),
            (['--discard'], (0, 0), f'{WORK}/app', None),
            (['--discard', '--start-over'], (0, 0), f'{WORK}/app', None),
            (['--discard', '--start-over'], (1, 1), f'{WORK}/app', None),
        ):  # fmt: skip
            work = {f'.work/clones/{path}': blank(head='ref: refs/heads/feat/add')} if path else {}
            before = {**opened, 'state': {**origin, **work}}
            calls = [{'argv': ['close', WORK, *words], 'exit': code, 'state': state}
                     for code, state in zip(codes, (origin, {'o.git': blank()}))]  # fmt: skip
            found = self.judged([before, calls[0]], [before, calls[1]])
            found = [one for one in found if one[0] == 'ref']
            self.assertEqual(found, [('ref', 'o.git:refs/heads/feat/add', decision)], (words, codes, path))

    def test_the_hooks_and_the_messages_the_component_writes(self):
        """The text of a hook is admitted only as the call of the component's hook; the body of a transition commit only
        while its title, branch, commits, statuses, reasons and the trailer of an agent stay."""
        self.delivered('the text of a hook', 'the message of a transition commit')
        said = '"$(git rev-parse --show-toplevel)" "$@"'
        text = ('#!/usr/bin/env bash\n# Written by workbranch.hooks.install: x.\n'
                f'exec /usr/bin/python3 -I -B /w/workbranch.py --profile /p.json hook pre-push {said}\n')  # fmt: skip
        for new, decision in ((text, 'D-4'), ('', None), (text.replace('pre-push', 'nope'), None),
                              ('#!/usr/bin/env bash\nexit 0\n', None)):  # fmt: skip
            states = [{'app': blank(hooks={'pre-push': one})} for one in ('the old text', new)]
            found = self.judged(*([{'argv': ['up'], 'state': state}] for state in states))
            self.assertEqual(found, [('hook text', 'app:pre-push', decision)], new)
        old = (f'chore(requests): start r\n\n- in progress: .work/clones/w, branch feat/add, repos app\n- started by a,'
               f' out of: b\n- sha={A}\n\n[#automatic-agent-commit]')  # fmt: skip
        new = (f'chore(requests): start r\n\n- in progress on the branch feat/add\n- started by a, out of: b\n'
               f'- sha={A}\n\n[#automatic-agent-commit]')  # fmt: skip
        self.commit(A, {'a': 'x' * 40}, old)
        for number, (said, decision) in enumerate((
            (new, 'D-10'), (new.replace('feat/add', 'feat/x'), None), (new.replace(A, 'x'), None),
            (new.replace('- started by a, out of: b\n', ''), None),
            (new.replace('[#automatic-agent-commit]', ''), None),
        ), 1):  # fmt: skip
            sha = f'c{number}' * 20
            self.commit(sha, {'a': 'x' * 40}, said)
            states = [{'app': blank(refs={'refs/heads/main': one})} for one in (A, sha)]
            found = self.judged(*([{'argv': ['up'], 'state': state}] for state in states))
            self.assertEqual(found, [('message', 'app:refs/heads/main', decision)], said)

    def test_a_record_kept_under_both_keys(self):
        """The new record's value is the one compared."""
        legacy = {'section': 'aiwp', 'keys': {'branch': 'branch', 'base': 'base'}}
        lines = ['aiwp.branch=b/c', 'aiwp.base=main', 'branch.b/c.base=developer']
        self.assertEqual(compare.configuration(lines, legacy, str), {'branch.b/c.base': ['developer']})

    def test_a_state_is_said_once(self):
        """A difference that stays is the difference of the call that made it."""
        states = [{'app': blank(files={'a': name * 40})} for name in '12']
        old, new = ([{'argv': ['x'], 'state': state}] * 3 for state in states)
        self.assertEqual(self.judged(old, new), [('file', 'app:a', None)])

    def test_calls(self):
        """Another line, a call more, and a call of a later step left out by name."""
        found = self.judged([{'argv': ['a']}], [{'argv': ['b']}, {'argv': ['c']}])
        self.assertEqual([one[0] for one in found], ['call', 'call', 'call'])
        self.entry['skip'] = [{'call': '^command later', 'decision': 'O-5', 'why': 'w'}]
        found = self.judged([{'argv': ['later']}], [{'argv': ['later'], 'exit': 2}])
        self.assertEqual(found, [('skipped', 'call 1', 'O-5')])

    def test_an_admission_needs_a_decision_and_a_pattern(self):
        """An exit or a ref is never admitted everywhere, no admission goes without its decision, a field the matrix
        does not know is refused, never ignored, and a state is admitted only with what the new side holds."""
        for facts in ({'what': ['exit'], 'decision': 'D-1', 'why': 'w'},
                      {'what': ['config'], 'new': '.', 'decision': 'because', 'why': 'w'},
                      {'what': ['exit'], 'key': '^call 1$', 'exit': '^0 -> 0$', 'decision': 'D-1',
                       'why': 'w'},
                      {'what': ['file'], 'key': 'a$', 'decision': 'D-1', 'why': 'w'},
                      {'what': ['ref'], 'key': 'a$', 'old': '^x', 'decision': 'D-1', 'why': 'w'}):  # fmt: skip
            data = copy.deepcopy(self.data)
            data['admissions']['wide'] = facts
            with self.assertRaises(matrix.Wrong):
                matrix.Matrix(data)

    def test_a_decision_is_of_the_plan_or_of_the_owner_on_a_day(self):
        """The names a decision may have; an owner's with no day is none."""
        for name, right in (('D-9', True), ('Gap 5', True), ('owner 2026-12-22', True), ('owner', False),
                            ('owner 2026-12-22 and more', False)):  # fmt: skip
            data = copy.deepcopy(self.data)
            data['admissions']['said'] = {'what': ['config'], 'new': '.', 'decision': name, 'why': 'w'}
            with contextlib.nullcontext() if right else self.assertRaises(matrix.Wrong):
                matrix.Matrix(data)

    def test_what_an_admitted_difference_keeps(self):
        """An admission with keeps admits another text only while what it names is still there, the same way."""
        self.data['admissions']['body'] = {'what': ['text'], 'keeps': r'\[agent\]', 'decision': 'D-10', 'why': 'w'}
        self.data['by_decision']['D-10'].append('body')
        for new, decision in (('two [agent]', 'D-10'), ('two', None), ('one [agent] [agent]', None)):
            found = self.judged([{'argv': ['up'], 'out': 'one [agent]'}], [{'argv': ['up'], 'out': new}])
            self.assertEqual(found, [('text', 'stdout of call 1', decision)])

    def test_a_change_of_lines_needs_a_decision_and_a_suite_of_today(self):
        """The lines of a scenario change only for a reason a decision gives, on a side that has it."""
        given = {'side': 'P', 'old': 'a', 'new': 'b', 'decision': 'D-7', 'why': 'w'}
        for facts, right in (({}, True), ({'decision': 'because'}, False), ({'why': ''}, False), ({'old': ''}, False),
                             ({'side': 'M'}, False)):  # fmt: skip
            data = copy.deepcopy(self.data)
            data['scenarios']['S-001']['changes'] = [{**given, **facts}]
            with contextlib.nullcontext() if right else self.assertRaises(matrix.Wrong):
                matrix.Matrix(data)
        data['scenarios']['S-001'].update(changes=[given])
        data['scenarios']['S-001']['sources']['P']['new'] = True
        with self.assertRaises(matrix.Wrong):
            matrix.Matrix(data)

    def test_a_lab_that_moved(self):
        """A recording names the folders it was made in, wherever the lab is judged."""
        for side in ('old', 'new'):
            facts = {'exit': 0, 'timeout': False, 'start': 1000.0, 'end': 1001.0}
            folder = os.path.join(self.top, side)
            os.makedirs(os.path.join(folder, 'calls'))
            lab.write_json(os.path.join(folder, 'run.json'), {'fixtures': f'/elsewhere/{side}/t', 'lab': '/lab'})
            held = compare.Run(folder, facts, (), False)
            self.assertEqual(held.text(f'/elsewhere/{side}/home/x /elsewhere/{side}/t/y'), '<run>/home/x <tmp>/y')


if __name__ == '__main__':
    unittest.main()

"""Unit tests of scripts/workspace-import.py (/import-workspace), with git and the workspace scripts faked.

Every command the module runs goes through subprocess.run, replaced here by FakeRun: it answers the read-only git
commands from the facts a test gives per folder, and the workspace scripts (aiwp-cmds.sh, validate.sh) and the
commit of custom/ from the codes a test sets. The end-to-end scenarios with real git are
scripts/tests/workspace-import/test-workspace-import.sh.
"""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('workspace_import', SCRIPTS / 'workspace-import.py')
wi = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wi)
ACCOUNTED_SPEC = importlib.util.spec_from_file_location('accounted', SCRIPTS / 'tests/workspace-import/accounted.py')
accounted = importlib.util.module_from_spec(ACCOUNTED_SPEC)
ACCOUNTED_SPEC.loader.exec_module(accounted)

SHA = 'a' * 40
OTHER = 'b' * 40


class Facts:
    """What the fake git answers for one folder."""

    def __init__(self, branch='main', head=SHA, status=None, branches=None, remotes=None, worktrees='', stashes=0):
        """Facts of a clean repository on main with an origin and its branch pushed, unless given."""
        self.status = status if status is not None else []
        self.branch, self.head = branch, head
        self.branches = branches if branches is not None else [('main', SHA, 'refs/remotes/origin/main', '')]
        self.remotes = remotes if remotes is not None else {}
        self.worktrees, self.stashes = worktrees, stashes
        self.count, self.log, self.filters, self.ignored, self.tracked = '1', 'abc1234 change', '', '', ''
        self.untracked, self.ignored_files = '', ''


# The git commands that write in a repository of this workspace (a new project, the custom layer): done, with no output.
WRITES = frozenset({'init', 'symbolic-ref', 'fetch', 'checkout', 'ls-files', 'diff', 'update-ref', 'mktree', 'log'})


class FakeRun:
    """Stands in for subprocess.run: answers git from Facts per folder, and the scripts from codes per command."""

    def __init__(self):
        """No folder known: git fails in it."""
        self.facts, self.calls, self.scripts, self.refs = {}, [], {}, {}
        self.toplevel, self.commit_rc, self.add_rc = None, 0, 0

    def git(self, args):
        """(code, output) of a git command line."""
        path = args[args.index('-C') + 1] if '-C' in args else None
        rest = args[args.index('-C') + 2 :] if '-C' in args else args[1:]
        while rest[0] == '-c':
            rest = rest[2:]
        sub = rest[0]
        if sub == 'rev-parse' and '--show-toplevel' in rest:
            return (0, self.toplevel + '\n') if self.toplevel else (128, '')
        if sub == 'rev-parse':
            sha = self.refs.get((path, rest[-1]))
            return (0, sha + '\n') if sha else (1, '')
        if sub in ('add', 'commit'):
            return (self.add_rc if sub == 'add' else self.commit_rc), ''
        facts = self.facts.get(path)
        if facts is None:
            return (0, '') if sub in WRITES else (128, '')
        return self.answer(facts, sub, rest)

    def answer(self, facts, sub, rest):
        """(code, output) of a read command in a known folder."""
        if sub == 'config' and '--name-only' in rest:
            return (0, facts.filters) if facts.filters else (1, '')
        if sub == 'config':
            lines = [f'remote.{name}.url {url}' for name, url in facts.remotes.items()]
            return (0, '\n'.join(lines) + '\n') if lines else (1, '')
        if sub == 'status':
            head = facts.branch or '(detached)'
            fields = [f'# branch.oid {facts.head or "(initial)"}', f'# branch.head {head}'] + facts.status
            return 0, '\0'.join(fields) + '\0'
        if sub == 'for-each-ref':
            return 0, ''.join(f'refs/heads/{n}\0{s}\0{u}\0{t}\n' for n, s, u, t in facts.branches)
        if sub == 'check-ignore':
            asked = {a.rstrip('/') for a in rest[1:] if a not in ('-q', '--')}
            lines = facts.ignored.splitlines()
            hits = sorted(a for a in asked if any(a == line or a.startswith(line + '/') for line in lines))
            return (0, ''.join(h + '\n' for h in hits)) if hits else (1, '')
        if sub == 'ls-files' and '-o' in rest:
            return 0, facts.ignored_files if '-i' in rest else facts.untracked
        if sub == 'ls-files':
            return 0, facts.tracked
        if sub == 'rev-list':
            return 0, facts.count + '\n'
        if sub == 'log':
            return 0, facts.log + '\n'
        if sub == 'stash':
            return 0, 'x\n' * facts.stashes
        if sub == 'worktree':
            return 0, facts.worktrees
        if sub in ('mktree', 'commit-tree'):
            return 0, OTHER + '\n'
        return 128, ''

    def __call__(self, argv, **kwargs):
        """Records the call and answers it."""
        self.calls.append(argv)
        if argv[0] == 'git':
            code, out = self.git(argv)
        else:
            key = ' '.join(argv[1:3])
            code, out = self.scripts.get(key, (0, f'ran {key}'))
            if callable(code):
                code, out = code(argv)
        return subprocess.CompletedProcess(argv, code, out, '')


class Base(unittest.TestCase):
    """A throwaway workspace and older workspace, with git faked."""

    def setUp(self):
        """Creates both roots and the fake."""
        self.tmp = tempfile.TemporaryDirectory()
        base = os.path.realpath(self.tmp.name)
        self.root, self.old = os.path.join(base, 'ws'), os.path.join(base, 'old')
        for folder in ('projects', 'custom', 'tmp', 'tools/observability'):
            os.makedirs(os.path.join(self.root, folder))
        self.write(self.root, 'tools/observability/panel.js', 'panel')
        self.write(self.root, 'tools/observability/package.json', '{}')
        os.makedirs(self.old)
        self.fake = FakeRun()
        patcher = mock.patch.object(wi.subprocess, 'run', self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        wi.FILTERS.clear()

    def tearDown(self):
        """Removes the roots."""
        self.tmp.cleanup()

    def write(self, base, rel, text):
        """Writes a file, creating its folders."""
        path = os.path.join(base, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        return path

    def repo(self, rel, **facts):
        """A repository of the older workspace: a .git folder and its facts."""
        path = os.path.join(self.old, rel) if rel != '.' else self.old
        os.makedirs(os.path.join(path, '.git'), exist_ok=True)
        self.fake.facts[path] = Facts(**facts)
        return path

    def main(self, *argv):
        """(code, output) of a command of the script on the workspace."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = wi.main(list(argv), root=self.root)
        return code, out.getvalue()

    def state(self):
        """The latest state."""
        with open(wi.state_files(self.root)[-1], encoding='utf-8') as handle:
            return json.load(handle)

    def questions(self):
        """The open questions, as JSON."""
        code, out = self.main('questions', '--json')
        self.assertEqual(code, 0, out)
        return {q['id']: q for q in json.loads(out)}

    def answer(self, *args):
        """Answers, asserting success."""
        code, out = self.main('answer', *args)
        self.assertEqual(code, 0, out)

    def plan_text(self):
        """The latest plan."""
        return Path(self.root, self.state()['plan']).read_text()

    def assert_accounted(self):
        """AC-10: every top folder of the older workspace in exactly one bucket of the plan; no code in none."""
        self.assertEqual(accounted.problems(self.old, os.path.join(self.root, self.state()['plan'])), [])

    def ids(self, kind):
        """{subject: id} of the questions of a kind that are not moot."""
        return {q['subject']: q['id'] for q in self.state()['questions'] if q['kind'] == kind and q['status'] != 'moot'}


def origin(name):
    """An invented remote URL."""
    return f'https://user:token@git.example.com/acme/{name}.git'


class HelpersTest(unittest.TestCase):
    """The helpers that need no git."""

    def test_secret_names(self):
        """.env and its variants, keys and credentials are never opened; .env.example is."""
        for name in ('.env', '.env.local', 'prod.env', 'id_rsa', 'server.pem', 'my-secrets.md', 'local.settings.json'):
            self.assertTrue(wi.secret_name(name), name)
        for name in ('.env.example', 'notes.md', 'package.json'):
            self.assertFalse(wi.secret_name(name), name)

    def test_read_text(self):
        """A regular file under the size limit; never a link, a secret, a big file or one that cannot be opened."""
        with tempfile.TemporaryDirectory() as base:
            plain = os.path.join(base, 'a.md')
            Path(plain).write_text('hello')
            self.assertEqual(wi.read_text(plain), 'hello')
            os.symlink(plain, os.path.join(base, 'link.md'))
            self.assertIsNone(wi.read_text(os.path.join(base, 'link.md')))
            Path(base, '.env').write_text('X=1')
            self.assertIsNone(wi.read_text(os.path.join(base, '.env')))
            self.assertIsNone(wi.read_text(os.path.join(base, 'missing.md')))
            with mock.patch.object(wi, 'MAX_TEXT', 2):
                self.assertIsNone(wi.read_text(plain))
            with mock.patch('builtins.open', side_effect=OSError('denied')):
                self.assertIsNone(wi.read_text(plain))

    def test_first_heading(self):
        """The first heading, else the first line; a secret never."""
        self.assertEqual(wi.first_heading('intro\n## Title\n'), 'Title')
        self.assertEqual(wi.first_heading('\nfirst line\n'), 'first line')
        self.assertEqual(wi.first_heading(''), '')
        self.assertEqual(wi.first_heading('# key AKIA' + 'ABCDEFGHIJKLMNOP'), '[secret removed]')

    def test_kebab_and_paths(self):
        """kebab-case names and paths, relatives, nearest folders."""
        self.assertEqual(wi.kebab('Relatório Mensal_v2'), 'relatorio-mensal-v2')
        self.assertEqual(wi.kebab('***'), 'item')
        self.assertEqual(wi.kebab_path('Acme/Billing API'), 'acme/billing-api')
        self.assertEqual(list(wi.parents('a/b/c')), ['a/b', 'a', '.'])
        self.assertEqual(wi.nearest('a/b/c', {'a', '.'}), 'a')
        self.assertIsNone(wi.nearest('a', set()))
        self.assertEqual(wi.code('a`b'), "`a'b`")
        self.assertEqual(wi.entries('/no/such/folder'), [])

    def test_parse_status(self):
        """Branch, head and changed paths of every kind of entry; a rename's original path is skipped."""
        out = '\0'.join(
            [
                '# branch.oid (initial)', '# branch.head (detached)', '# branch.upstream origin/main',
                '1 .M N... 100644 100644 100644 a a a.txt', '2 R. N... 100644 100644 100644 a a R100 new name.txt',
                'old.txt', 'u UU N... 1 1 1 1 a a a c.txt', '? new dir/',
            ]
        )  # fmt: skip
        self.assertEqual(wi.parse_status(out), (None, None, ['a.txt', 'new name.txt', 'c.txt', 'new dir/']))
        self.assertEqual(wi.parse_status('# branch.oid ' + SHA + '\0# branch.head main\0'), ('main', SHA, []))

    def test_urls(self):
        """A remote URL loses its credentials; the URLs of one repository share a key, whatever the protocol."""
        self.assertEqual(wi.redact(origin('x')), 'https://git.example.com/acme/x.git')
        keys = {
            wi.url_key(u, '/w')
            for u in (origin('x'), 'git@git.example.com:acme/x.git', 'ssh://git@git.example.com:22/acme/x/')
        }
        self.assertEqual(keys, {'git.example.com/acme/x'})
        self.assertEqual(wi.url_key('../remote.git', '/w/repo'), 'local:/w/remote.git')
        self.assertEqual(wi.url_key('file:///srv/remote.git', '/w'), 'local:/srv/remote.git')

    def test_backlog_file(self):
        """Markdown under a backlog folder, not in done/, qa/ or archive/, never a README."""
        self.assertTrue(wi.backlog_file('custom/requests', 'a.md'))
        self.assertTrue(wi.backlog_file('Backlog/2026', 'a.md'))
        self.assertFalse(wi.backlog_file('custom/requests/done/x', 'a.md'))
        self.assertFalse(wi.backlog_file('backlog', 'README.md'))
        self.assertFalse(wi.backlog_file('.', 'a.md'))

    def test_unique_branch_names(self):
        """A branch name never clashes with a taken one, nor with a folder of one."""
        taken = {'import/spike', 'main'}
        self.assertEqual(wi.unique_branch(taken, 'spike', ''), 'import/spike-2')
        self.assertEqual(wi.unique_branch(taken, 'spike', 'main'), 'import/spike-3/main')
        self.assertTrue(wi.clashes({'a/b'}, 'a'))

    def test_state_files_and_load_errors(self):
        """The latest state by date and number; a missing or broken one is refused."""
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(wi.state_files(root), [])
            base = os.path.join(root, wi.STATE_DIR)
            os.makedirs(base)
            for name in ('import-2026-01-02.json', 'import-2026-01-02-10.json', 'import-2026-01-02-2.json', 'x.json'):
                Path(base, name).write_text('{')
            self.assertEqual([os.path.basename(p) for p in wi.state_files(root)][-1], 'import-2026-01-02-10.json')
            with self.assertRaisesRegex(wi.Refused, 'cannot be read'):
                wi.load(root, None)
            with self.assertRaisesRegex(wi.Refused, 'no state file'):
                wi.load(root, os.path.join(root, 'none.json'))

    def test_run_reports_a_command_that_cannot_start(self):
        """A missing program is code 127, never an exception."""
        self.assertEqual(wi.run(['/no/such/program']).returncode, 127)


class SizeTest(unittest.TestCase):
    """The sizes the plan shows."""

    def test_human_size(self):
        """Bytes to B, KB, MB, GB, TB."""
        self.assertEqual(wi.human_size(10), '10 B')
        self.assertEqual(wi.human_size(1536), '1.5 KB')
        self.assertEqual(wi.human_size(5 * 1024**5), '5120.0 TB')

    def test_folder_size_leaves_out_git_skipped_folders_and_inner_repositories(self):
        """Only the files of the folder itself count, by name, links not followed."""
        with tempfile.TemporaryDirectory() as base:
            for rel, size in (('a.txt', 10), ('.git/objects/x', 100), ('node_modules/m.js', 1000), ('inner/b.txt', 7)):
                os.makedirs(os.path.dirname(os.path.join(base, rel)) or base, exist_ok=True)
                Path(base, rel).write_bytes(b'x' * size)
            os.symlink(os.path.join(base, 'a.txt'), os.path.join(base, 'link'))
            inner = os.path.realpath(os.path.join(base, 'inner'))
            self.assertEqual(wi.folder_size(base, {inner}), 10 + len(os.path.join(base, 'a.txt')))
            self.assertEqual(wi.folder_size(os.path.join(base, '.git'), set()), 100)
            with mock.patch.object(wi.os, 'lstat', side_effect=OSError('gone')):
                self.assertEqual(wi.folder_size(base, set()), 0)


class GitReadTest(Base):
    """The read-only git calls."""

    def test_filters_of_the_source_are_emptied(self):
        """Every filter its configuration names is emptied on every call, and git runs with no optional lock."""
        path = self.repo('r')
        self.fake.facts[path].filters = 'filter.lfs.clean\nfilter.lfs.smudge\nfilter.a.b.process\n'
        wi.git(path, 'status')
        call = self.fake.calls[-1]
        self.assertIn('--no-optional-locks', call)
        self.assertIn('filter.lfs.clean=', call)
        self.assertIn('filter.a.b.process=', call)
        self.assertIn('core.fsmonitor=false', call)
        self.assertIsNone(wi.git(os.path.join(self.old, 'unknown'), 'status'))

    def test_branches_pending_or_pushed(self):
        """Ahead is pending; no upstream or gone only with commits no remote holds; even with upstream is not."""
        path = self.repo(
            'r',
            branches=[
                ('main', SHA, 'refs/remotes/origin/main', ''),
                ('ahead', SHA, 'refs/remotes/origin/ahead', 'ahead 2, behind 1'),
                ('gone', SHA, 'refs/remotes/origin/gone', 'gone'),
                ('local', SHA, '', ''),
            ],
        )
        self.fake.facts[path].count = '0'
        self.fake.facts[path].log = 'abc1234 change\ndef5678 use token=' + 'abcdefgh12345678'
        found = {b['name']: b for b in wi.local_branches(path)}
        self.assertFalse(found['main']['pending'])
        self.assertEqual(found['ahead']['ahead'], 2)
        self.assertTrue(found['ahead']['pending'])
        # With no upstream (or a gone one), only commits no remote-tracking ref holds are pending.
        self.assertFalse(found['gone']['pending'] or found['local']['pending'])
        self.assertEqual(found['local']['count'], 0)
        # A count git cannot make (a missing object in the history) is never taken for 0: pending, unread.
        self.fake.facts[path].count = 'x'
        found = {b['name']: b for b in wi.local_branches(path)}
        self.assertTrue(found['local']['pending'] and found['local']['unread'])
        self.assertIsNone(found['local']['count'])
        found = {b['name']: b for b in wi.local_branches(path, ['refs/heads/local', 'refs/remotes/origin/gone'])}
        self.assertNotIn('local', found)
        self.assertTrue(found['gone']['gone'])
        self.fake.facts[path].count = '2'
        found = {b['name']: b for b in wi.local_branches(path)}
        self.assertTrue(found['gone']['pending'] and found['local']['pending'])
        self.assertEqual(found['local']['count'], 2)
        self.assertEqual(found['local']['commits'][0], 'abc1234 change')
        self.assertNotIn('abcdefgh12345678', found['local']['commits'][1])

    def test_worktree_list_skips_the_main_one(self):
        """The linked worktrees with their branch or detached head."""
        path = self.repo(
            'r', worktrees=f'worktree /m\nHEAD {SHA}\nbranch refs/heads/main\n\nworktree /w\nHEAD {SHA}\ndetached\n\n'
        )
        self.assertEqual(wi.worktree_list(path), [{'path': '/w', 'branch': None, 'head': SHA}])


class EmptyTest(Base):
    """An older workspace with nothing to bring."""

    def test_no_project_at_all(self):
        """Only a data repository: the plan has no project, no branch, no pending work and no backlog."""
        self.repo('notes', remotes={'origin': origin('notes')})
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        self.answer('C-1', 'leave')
        self.answer('R-1', 'data')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = Path(self.root, self.state()['plan']).read_text()
        self.assertIn('## Projects\n\nEach project', plan)
        self.assertEqual(plan.count('None.'), 5)
        self.assert_accounted()


class DetectionTest(Base):
    """Folders with no repository of their own, found by names alone: code with no manifest, a project in parts,
    documents judged by the model, and every folder in one bucket."""

    def setUp(self):
        """An older workspace that is a repository of its own, tracking files with 7 commits."""
        super().setUp()
        self.repo('.')
        self.fake.facts[self.old].tracked = 'ops/terraform/main.tf\0ops/terraform/apply.sh\0'
        self.fake.facts[self.old].count = '7'

    def scan(self):
        """Scans, asserting success."""
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        return out

    def test_ac1_terraform_and_shell_with_no_manifest_is_a_candidate_with_its_evidence(self):
        """Only .tf and .sh, no manifest: a candidate with its size, extensions and tracking; a build folder, a
        dependency folder and a folder of other files have no code."""
        for name in ('main.tf', 'network.tf', 'apply.sh'):
            self.write(self.old, f'ops/terraform/{name}', 'x')
        self.write(self.old, 'ops/web/dist/app.js', 'x')
        self.write(self.old, 'ops/web/node_modules/lib/index.js', 'x')
        self.write(self.old, 'ops/web/logo.png', 'x')
        self.write(self.old, 'data/export.csv', 'x')
        self.scan()
        questions = self.questions()
        self.assertEqual(sorted(questions), ['C-1'])
        evidence = questions['C-1']['evidence']
        self.assertEqual(evidence['folder'], os.path.join(self.old, 'ops/terraform'))
        self.assertEqual(evidence['extensions'], [['.tf', 2], ['.sh', 1]])
        self.assertEqual((evidence['manifests'], evidence['files'], evidence['size']), ([], 3, '3 B'))
        self.assertEqual((evidence['tracked'], evidence['commits']), (2, 7))
        self.assertEqual(
            evidence['line'], "3 file(s), 3 B; .tf:2 .sh:1; 2 file(s) tracked by the older workspace's repository, 7 "
            'commit(s)'
        )  # fmt: skip
        self.answer('C-1', 'tool')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = self.plan_text()
        self.assertIn('| `ops/web/` | left behind | no code |', plan)
        self.assertIn('| `data/` | left behind | no code |', plan)
        self.assert_accounted()

    def test_a_count_git_cannot_make_is_said_never_zero(self):
        """A commit count git cannot make, and no repository at all, are said as such."""
        self.write(self.old, 'ops/terraform/main.tf', 'x')
        self.fake.facts[self.old].count = 'fatal'
        self.scan()
        self.assertIn('its commits could not be counted', self.questions()['C-1']['evidence']['line'])
        os.rename(os.path.join(self.old, '.git'), os.path.join(self.old, 'not-git'))
        self.scan()
        evidence = self.questions()['C-1']['evidence']
        self.assertEqual((evidence['tracked'], evidence['commits']), (None, None))
        self.assertNotIn('tracked', evidence['line'])

    def test_ac2_a_project_in_parts_is_one_candidate(self):
        """A compose file, a README, deploy/, docs/ and two parts with a manifest each: one candidate."""
        suite = 'tools/billing-suite'
        for rel in ('docker-compose.yml', 'README.md', 'CHANGELOG.md', 'deploy/install.sh', 'docs/guide.md',
                    'api/go.mod', 'api/main.go', 'web/package.json', 'web/src/app.ts'):  # fmt: skip
            self.write(self.old, f'{suite}/{rel}', 'x')
        self.write(self.old, 'tools/README.md', '# tools')
        self.scan()
        questions = self.questions()
        self.assertEqual(sorted(questions), ['C-1'])
        evidence = questions['C-1']['evidence']
        self.assertEqual(evidence['folder'], os.path.join(self.old, suite))
        self.assertEqual(evidence['parts'], ['api/', 'deploy/', 'docs/', 'web/'])
        self.assertEqual(evidence['manifests'], ['docker-compose.yml', 'api/go.mod', 'web/package.json'])
        self.answer('C-1', 'project')
        self.main('plan')
        self.assertIn(f'| `{suite}/` |', self.plan_text())
        self.assertNotIn(f'`{suite}/api/`', self.plan_text())
        self.assert_accounted()

    def test_ac3_documents_are_judged_from_their_tree_and_never_opened(self):
        """A folder of documents only: a D question with its tree, no file of it opened; candidate makes it a C
        question; leave lists it as left behind with that reason."""
        self.write(self.old, 'guides/onboarding.md', '# Onboarding')
        self.write(self.old, 'guides/setup/steps.pdf', 'pdf')
        self.write(self.old, 'tools/acme-cli/index.js', 'x')
        opened, real_open = [], open

        def spy(path, *args, **kwargs):
            """Records each path opened."""
            opened.append(str(path))
            return real_open(path, *args, **kwargs)

        with mock.patch('builtins.open', spy):
            self.scan()
        self.assertFalse([p for p in opened if '/guides/' in p], opened)
        questions = self.questions()
        self.assertEqual(sorted(questions), ['C-1', 'D-1'])
        self.assertEqual(questions['D-1']['evidence']['tree'], ['onboarding.md (12 B)', 'setup/steps.pdf (3 B)'])
        self.assertEqual(questions['D-1']['allowed'], ['candidate', 'leave'])
        self.assertIn('open none of its files', questions['D-1']['ask'])
        self.answer('D-1', 'candidate')
        guides = self.ids('C')['guides']
        self.assertIn('judged a candidate', self.questions()[guides]['evidence']['documents'])
        self.answer('C-1', 'tool')
        self.answer(guides, 'project')
        self.main('plan')
        self.assertIn('| `guides/` | brought (project) | to `projects/guides`', self.plan_text())
        self.assert_accounted()
        self.answer('D-1', 'leave')
        self.assertNotIn(guides, self.questions())
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        self.assertIn('| `guides/` | left behind | documents, judged neither a project of documents nor a guide |',
                      self.plan_text())  # fmt: skip
        self.assert_accounted()

    def test_ac10_a_folder_with_code_in_no_bucket_fails(self):
        """The scan refuses when a folder with code is in no bucket, and the test helper fails a plan that misses
        one."""
        self.write(self.old, 'ops/terraform/main.tf', 'x')
        found = wi.walk(self.old)
        self.assertEqual(wi.account(self.old, found, set(), [], None)[1], ['ops/terraform'])
        with mock.patch.object(wi, 'account', return_value=([], ['ops/terraform'])):
            code, out = self.main('scan', self.old)
        self.assertEqual(code, 1)
        self.assertIn('a folder with code is in no bucket: ops/terraform', out)
        self.scan()
        self.answer('C-1', 'tool')
        self.main('plan')
        plan = os.path.join(self.root, self.state()['plan'])
        self.assert_accounted()
        text = Path(plan).read_text()
        row = next(line for line in text.splitlines() if line.startswith('| `ops/terraform/` |'))
        Path(plan).write_text(text.replace(row, row.replace('ops/terraform', 'ops/other')))
        self.assertIn('ops/terraform/ has code and is in no bucket', accounted.problems(self.old, plan))
        Path(plan).write_text(text.replace(row, row + '\n| `ops/terraform/` | own | twice |'))
        self.assertIn('ops/terraform is in 2 rows', accounted.problems(self.old, plan))
        Path(plan).write_text(text.replace(row, '| `ops/terraform/` | left behind | no code |'))
        self.assertIn('ops/terraform/ has code and is listed as no code', accounted.problems(self.old, plan))


class RoundsTest(Base):
    """The rounds: POCs, then tools, then projects; what none takes is left behind; adjustments after the plan."""

    NAMES = ('alpha', 'bravo', 'charlie', 'delta', 'echo', 'foxtrot')

    def setUp(self):
        """Six code folders with no repository of their own, and a folder of documents."""
        super().setUp()
        for name in self.NAMES:
            self.write(self.old, f'work/{name}/main.py', 'x')
        self.write(self.old, 'handbook/intro.md', '# Intro')
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        self.c = {os.path.basename(path): qid for path, qid in self.ids('C').items()}

    def ids_of(self, *names):
        """The C ids of folders of work/."""
        return [self.c[name] for name in names]

    def test_ac4_six_candidates_through_three_rounds(self):
        """Two taken as POCs, two of the other four as tools, one of the last two as a project: each has its
        destination and the last is left behind; the round state through questions --json."""
        questions = self.questions()
        rounds = {q['round'] for q in questions.values() if q['kind'] == 'C'}
        self.assertEqual(rounds, {'poc'})
        self.assertEqual(len([q for q in questions.values() if q['kind'] == 'C']), 6)
        self.assertEqual(questions[self.c['alpha']]['line'], '1 file(s), 1 B; .py:1')
        self.assertEqual(questions[self.c['alpha']]['allowed'], ['poc', 'tool', 'project', 'leave'])
        code, out = self.main('answer', '--kind', 'poc', self.c['alpha'])
        self.assertEqual(code, 1)
        self.assertIn('answer the documents first (D-1)', out)
        self.answer('D-1', 'leave')
        code, out = self.main('answer', '--kind', 'tool', self.c['alpha'])
        self.assertIn('the open round is POCs: answer --kind poc', out)
        code, out = self.main('answer', '--kind', 'poc', 'C-99')
        self.assertIn('C-99 is no candidate', out)
        code, out = self.main('answer', '--kind', 'web', self.c['alpha'])
        self.assertIn('--kind is one of poc, tool, project, leave', out)
        code, out = self.main('plan')
        self.assertIn('(the round of POCs is open: answer --kind poc <id>...)', out)
        self.answer('--kind', 'poc', *self.ids_of('alpha', 'bravo'))
        questions = self.questions()
        open_c = sorted(q['evidence']['folder'].rsplit('/', 1)[1] for q in questions.values() if q['kind'] == 'C')
        self.assertEqual(open_c, ['charlie', 'delta', 'echo', 'foxtrot'])
        self.assertEqual({q['round'] for q in questions.values()}, {'tool'})
        code, out = self.main('answer', '--kind', 'tool', self.c['alpha'])
        self.assertIn('is poc already, out of the rounds', out)
        code, out = self.main('answer', '--kind', 'tool', *self.ids_of('charlie', 'delta'))
        self.assertIn('next round: projects (2 open', out)
        self.assertEqual({q['round'] for q in self.questions().values()}, {'project'})
        code, out = self.main('answer', '--kind', 'project', self.c['echo'])
        self.assertIn(f'rounds closed; left behind, taken by no round: {self.c["foxtrot"]}', out)
        self.assertEqual(self.questions(), {})
        code, out = self.main('answer', '--kind', 'tool')
        self.assertIn('the rounds are closed', out)
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = self.plan_text()
        for name, kind, where in (('alpha', 'poc', 'custom/pocs/alpha'), ('bravo', 'poc', 'custom/pocs/bravo'),
                                  ('charlie', 'tool', 'custom/tools/charlie'), ('delta', 'tool', 'custom/tools/delta'),
                                  ('echo', 'project', 'projects/echo')):  # fmt: skip
            self.assertIn(f'| `{self.old}/work/{name}` | {kind} | `{where}` |', plan)
            self.assertIn(f'| `work/{name}/` | brought ({kind}) | to `{where}`', plan)
        self.assertIn('| `work/foxtrot/` | left behind | taken by no round (POCs, tools, projects) |', plan)
        self.assertIn('| `handbook/` | left behind | documents, judged neither', plan)
        self.assertTrue(plan.rstrip().endswith('apply runs only on the plan you confirm.'))
        self.assert_accounted()
        self.assertEqual(self.state()['rounds'], ['poc', 'tool', 'project'])

    def test_a_round_may_take_none_and_a_destination_taken_gets_a_suffix(self):
        """An empty round closes it; a name taken in this workspace gets -2."""
        os.makedirs(os.path.join(self.root, 'custom/tools/alpha'))
        self.answer('D-1', 'candidate')
        self.assertIn('handbook', [os.path.basename(p) for p in self.ids('C')])
        self.answer('--kind', 'poc')
        self.answer('--kind', 'tool', self.c['alpha'])
        self.answer('--kind', 'project')
        self.main('plan')
        plan = self.plan_text()
        self.assertIn('| `work/alpha/` | brought (tool) | to `custom/tools/alpha-2`', plan)
        self.assertIn('| `handbook/` | left behind | taken by no round', plan)
        self.assert_accounted()

    def test_ac9_an_adjustment_after_the_plan_writes_it_again_and_apply_waits(self):
        """The person says foxtrot is a tool after the plan: the plan is written again with it as a tool; apply
        refuses the old plan, and runs on the new one."""
        self.answer('D-1', 'leave')
        self.answer('--kind', 'poc', self.c['alpha'])
        self.answer('--kind', 'tool')
        self.answer('--kind', 'project', self.c['echo'])
        self.main('plan')
        self.assertIn('| `work/foxtrot/` | left behind | taken by no round', self.plan_text())
        self.answer('--kind', 'tool', self.c['foxtrot'], self.c['bravo'])
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 1)
        self.assertIn('no plan for the current answers', out)
        self.answer(self.c['charlie'], 'leave')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = self.plan_text()
        self.assertIn('| `work/foxtrot/` | brought (tool) | to `custom/tools/foxtrot`', plan)
        self.assertIn('| `work/bravo/` | brought (tool) |', plan)
        self.assertIn('| `work/charlie/` | left behind | left by the person |', plan)
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS')
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        code, out = self.main('answer', '--kind', 'poc', self.c['delta'])
        self.assertIn('apply has started', out)

    def test_ac8_the_backlog_comes_after_the_rounds_and_names_the_candidates_taken(self):
        """BR-9: the backlog items are asked once the rounds are closed and accept every candidate taken, by the name
        of its destination; an item about one is an idea request whose **Project:** names it; workspace is dropped;
        one about a candidate an adjustment leaves behind is refused at plan."""
        self.write(self.old, 'backlog/api.md', '# Echo api\n\nPaginate.\n')
        self.write(self.old, 'backlog/spike.md', '# Alpha spike\n')
        self.write(self.old, 'backlog/cli.md', '# Charlie flags\n')
        self.write(self.old, 'backlog/process.md', '# Review process\n')
        os.makedirs(os.path.join(self.root, 'custom/pocs/alpha'))
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        self.c = {os.path.basename(path): qid for path, qid in self.ids('C').items()}
        self.answer('D-1', 'leave')
        self.answer('--kind', 'poc', self.c['alpha'])
        self.assertEqual([q for q in self.questions() if q.startswith('B-')], [])
        self.answer('--kind', 'tool', self.c['charlie'])
        self.assertEqual([q for q in self.questions() if q.startswith('B-')], [])
        self.answer('--kind', 'project', self.c['echo'])
        questions = self.questions()
        self.assertEqual(sorted(questions), ['B-1', 'B-2', 'B-3', 'B-4'])
        self.assertEqual(questions['B-1']['allowed'], ['alpha-2', 'charlie', 'echo', 'workspace'])
        self.assertEqual(questions['B-1']['evidence']['projects'], ['alpha-2', 'charlie', 'echo'])
        b = {os.path.basename(q['evidence']['file']): qid for qid, q in questions.items()}
        code, out = self.main('answer', b['api.md'], 'foxtrot')
        self.assertIn('foxtrot is not an answer', out)
        for name, value in (('api.md', 'echo'), ('spike.md', 'alpha-2'), ('cli.md', 'charlie')):
            self.answer(b[name], value)
        self.answer(b['process.md'], 'workspace')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = self.plan_text()
        self.assertIn(f'| `{self.old}/backlog/api.md` | echo | Echo api |', plan)
        self.assertIn(f'| `{self.old}/backlog/spike.md` | alpha-2 | Alpha spike |', plan)
        self.assertIn(f'`{self.old}/backlog/process.md`: Review process (about the older workspace itself', plan)
        self.assert_accounted()
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS')
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        requests, day = Path(self.root, wi.REQUESTS), wi.today()
        for slug, project in (('echo-api', 'echo'), ('alpha-spike', 'alpha-2'), ('charlie-flags', 'charlie')):
            text = (requests / f'{day}-{slug}.md').read_text()
            self.assertIn(f'**Project:** {project}\n', text)
            self.assertIn('**State:** idea', text)
        self.assertIn('Paginate.', (requests / f'{day}-echo-api.md').read_text())
        self.assertFalse((requests / f'{day}-review-process.md').exists())

    def test_a_backlog_item_about_a_candidate_left_behind_since_is_refused_at_plan(self):
        """An adjustment that leaves behind the candidate an item names: plan refuses it, naming the item."""
        self.write(self.old, 'backlog/api.md', '# Echo api\n')
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        self.c = {os.path.basename(path): qid for path, qid in self.ids('C').items()}
        self.answer('D-1', 'leave')
        self.answer('--kind', 'poc')
        self.answer('--kind', 'tool')
        self.answer('--kind', 'project', self.c['echo'])
        self.answer('B-1', 'echo')
        self.answer(self.c['echo'], 'leave')
        code, out = self.main('plan')
        self.assertEqual(code, 1)
        self.assertIn('B-1: echo is no project of this import: answer it again', out)

    def test_usage_of_answer(self):
        """answer takes an id and a value, or --kind and ids; --title is not for a round."""
        with contextlib.redirect_stderr(io.StringIO()):
            for argv in (['answer', 'C-1'], ['answer', '--kind', 'poc', 'C-1', '--title', 'T']):
                with self.assertRaises(SystemExit) as raised:
                    wi.parse_args(argv)
                self.assertEqual(raised.exception.code, 2)
        code, out = self.main('questions')
        self.assertIn('round of POCs: answer --kind poc <id>...', out)


class RepoCandidateTest(Base):
    """BR-4: a repository outside the projects folder, not in scratch, is a candidate of the rounds."""

    def setUp(self):
        """The older workspace is a repository; lab/acme-poc a repository of its own with a clone; .cache/sdk one in
        scratch."""
        super().setUp()
        self.repo('.')
        self.repo('lab/acme-poc', remotes={'origin': origin('acme-poc')}, branches=[('main', SHA, '', '')])
        self.fake.facts[os.path.join(self.old, 'lab/acme-poc')].count = '3'
        self.write(self.old, 'lab/acme-poc/probe.py', 'x')
        self.repo('tmp/acme-poc-clone', remotes={'origin': origin('acme-poc')})
        self.repo('.cache/sdk', remotes={'origin': origin('sdk')})
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)

    def test_a_repository_is_asked_in_the_rounds_with_its_evidence(self):
        """C-n with its commits, branches and remote; the one in scratch stays R-n with project among its answers."""
        questions = self.questions()
        poc = self.ids('C')['lab/acme-poc']
        self.assertEqual(sorted(questions), sorted([poc, 'R-1']))
        self.assertEqual(questions['R-1']['allowed'], ['project', 'data', 'backlog'])
        self.assertIn('.cache/sdk', questions['R-1']['evidence']['repository'])
        evidence = questions[poc]['evidence']
        self.assertTrue(evidence['repository'])
        self.assertEqual(evidence['branches'], ['main'])
        self.assertEqual(
            questions[poc]['line'],
            'a git repository of its own, 3 commit(s) on main, 1 branch(es): main, remote '
            'https://git.example.com/acme/acme-poc.git; 1 file(s), 1 B; .py:1',
        )

    def test_taken_as_a_poc_it_goes_to_the_custom_layer_with_its_history(self):
        """A POC: custom/pocs/<name>, its history by git subtree add, then its files; its clone is not brought."""
        poc = self.ids('C')['lab/acme-poc']
        self.answer('R-1', 'data')
        self.answer('--kind', 'poc', poc)
        self.answer('--kind', 'tool')
        self.answer('--kind', 'project')
        self.assertEqual(self.questions(), {})
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = self.plan_text()
        self.assertIn('| `lab/acme-poc/` | brought (poc) | a repository, to `custom/pocs/acme-poc` |', plan)
        self.assertIn('| poc | `custom/pocs/acme-poc` | its history (3 commit(s) of its HEAD) under that folder', plan)
        self.assertIn(
            '| `tmp/acme-poc-clone/` | left behind | a work clone of `lab/acme-poc`, which comes as a poc |', plan
        )
        self.assertEqual([s['kind'] for s in self.state()['steps']], ['subtree', 'files', 'commit'])
        self.assert_accounted()

    def test_left_by_the_rounds_it_is_data_or_backlog_and_a_project_is_brought_as_one(self):
        """Taken by no round: R-n with data or backlog only; an adjustment to project opens its destination (P-n)."""
        poc = self.ids('C')['lab/acme-poc']
        self.answer('R-1', 'data')
        for kind in wi.ROUNDS:
            self.answer('--kind', kind)
        questions = self.questions()
        self.assertEqual(questions['R-2']['allowed'], ['data', 'backlog'])
        code, out = self.main('answer', 'R-2', 'project')
        self.assertIn('project is not an answer of R-2', out)
        self.answer('R-2', 'data')
        self.main('plan')
        self.assertIn('| `lab/acme-poc/` | own | data of the older workspace |', self.plan_text())
        self.answer(poc, 'project')
        questions = self.questions()
        self.assertEqual(sorted(questions), ['P-1'])
        self.assertEqual(questions['P-1']['evidence']['proposal'], 'acme-poc')
        self.answer('P-1', 'acme-poc')
        self.main('plan')
        plan = self.plan_text()
        self.assertIn('| `lab/acme-poc/` | brought (project) | a repository, into `projects/acme-poc` |', plan)
        self.assertIn('| `tmp/acme-poc-clone/` | brought (work clone) |', plan)
        self.assertEqual([s['kind'] for s in self.state()['steps']][0], 'bring')
        self.assert_accounted()

    def test_a_destination_the_custom_layer_ignores_is_refused_at_plan(self):
        """custom/pocs/.gitignore keeps excluded POCs out: plan names the question to answer again."""
        poc = self.ids('C')['lab/acme-poc']
        self.answer('R-1', 'data')
        self.answer(poc, 'poc')
        custom = os.path.join(self.root, 'custom')
        self.fake.toplevel = custom
        self.fake.facts[custom] = Facts()
        self.fake.facts[custom].ignored = 'pocs/acme-poc\n'
        code, out = self.main('plan')
        self.assertEqual(code, 1)
        self.assertIn(
            f'custom/pocs/acme-poc is ignored by the custom layer (its .gitignore keeps it out): answer {poc}', out
        )


class SelectionTest(Base):
    """BR-8: the files brought, by names and git listings; what is never brought, never opened."""

    def build(self):
        """A folder with code, a .env, a key, a node_modules, a link, a FIFO and an .env.example."""
        for rel in ('deploy.sh', '.env.example', 'lib/util.py', 'node_modules/m/index.js', 'dist/app.js'):
            self.write(self.old, f'ops/deploy/{rel}', 'x')
        self.write(self.old, 'ops/deploy/.env', 'TOKEN=value')
        self.write(self.old, 'ops/deploy/id_rsa', 'key')
        os.symlink('deploy.sh', os.path.join(self.old, 'ops/deploy/run'))
        os.mkfifo(os.path.join(self.old, 'ops/deploy/pipe'))
        return {'path': 'ops/deploy'}

    def test_with_no_root_repository_every_file_but_the_kinds_never_brought(self):
        """A walk: .env and key named, build folders counted, a FIFO not a file; .env.example and links come."""
        item = self.build()
        state = {'source': self.old, 'root_repo': False}
        chosen = wi.select_files(state, item)
        self.assertEqual(chosen['files'], ['.env.example', 'deploy.sh', 'lib/util.py', 'run'])
        self.assertEqual(chosen['why'], 'the older workspace is no git repository')
        left = chosen['left']
        self.assertEqual(left['env'], {'count': 1, 'names': ['.env']})
        self.assertEqual(left['secret-name'], {'count': 1, 'names': ['id_rsa']})
        self.assertEqual(left['build']['count'], 2)
        self.assertEqual(left['special']['count'], 1)
        self.assertEqual(
            wi.left_text(left), '1 .env file(s) (`.env`); 1 key, certificate or credential file(s) (`id_rsa`); 2 '
            'build, data or dependency folder(s); 1 not a regular file (a pipe, a socket, a device)'
        )  # fmt: skip

    def test_with_a_root_repository_what_it_tracks_plus_what_it_neither_tracks_nor_ignores(self):
        """git lists them; what it ignores is left out (an ignored .env said as a .env); a folder it ignores as a
        whole is walked."""
        item = self.build()
        self.repo('.')
        facts = self.fake.facts[self.old]
        facts.tracked = 'ops/deploy/deploy.sh\0ops/deploy/gone.sh\0'
        facts.untracked = 'ops/deploy/lib/util.py\0ops/deploy/node_modules/m/index.js\0ops/deploy/inner/\0'
        facts.ignored_files = 'ops/deploy/.env\0ops/deploy/debug.log\0ops/deploy/dist/\0'
        state = {'source': self.old, 'root_repo': True}
        chosen = wi.select_files(state, item)
        self.assertEqual(chosen['files'], ['deploy.sh', 'lib/util.py'])
        self.assertIsNone(chosen['why'])
        self.assertEqual(chosen['left']['env']['names'], ['.env'])
        self.assertEqual(chosen['left']['ignored']['count'], 1)
        self.assertEqual(chosen['left']['build']['count'], 2)
        facts.ignored = 'ops\n'
        self.assertEqual(wi.select_files(state, item)['why'], "the older workspace's repository ignores it")

    def test_a_dotenv_and_a_key_are_never_opened_nor_copied(self):
        """AC-7: no open of a .env or a key, from the selection to the copies of the secret scan."""
        item = self.build()
        opened, real_open = [], open

        def spy(path, *args, **kwargs):
            """Records each path opened."""
            opened.append(str(path))
            return real_open(path, *args, **kwargs)

        state = {'source': self.old, 'root_repo': False, 'repos': [], 'steps': []}
        runner = wi.Apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state)
        work = os.path.join(self.root, 'tmp', 'work')
        with mock.patch('builtins.open', spy):
            chosen = wi.select_files(state, item)
            brought, hits, unread = runner.stage(work, os.path.join(self.old, 'ops/deploy'), chosen['files'])
        self.assertFalse([p for p in opened if p.endswith(('/.env', '/id_rsa'))], opened)
        self.assertEqual((brought, hits, unread), (['.env.example', 'deploy.sh', 'lib/util.py', 'run'], [], []))
        self.assertTrue(os.path.islink(os.path.join(work, 'files/run')))
        self.assertFalse(os.path.lexists(os.path.join(work, 'files/.env')))


class BringTest(Base):
    """The steps that bring a candidate, with git faked: the secret scan of its files, the history check, the index
    row, what the plan says."""

    def runner(self):
        """An Apply on a minimal state."""
        state = {'source': self.old, 'root_repo': False, 'repos': [], 'steps': []}
        return wi.Apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state)

    def test_a_file_with_a_secret_is_not_brought_and_is_named(self):
        """The core's patterns, then validate.sh by halves: each file with a secret is found and left out."""
        names = [f'f{n}.txt' for n in range(5)]
        for name in names:
            self.write(self.old, f'src/{name}', 'LEAKED' if name in ('f1.txt', 'f4.txt') else 'clean')
        self.write(self.old, 'src/key.txt', 'id AKIA' + 'ABCDEFGHIJKLMNOP')
        calls = []

        def validate(argv):
            """Fails secrets when a listed file holds LEAKED."""
            listed = Path(argv[argv.index('--files') + 1]).read_text().split()
            calls.append(listed)
            return (1, 'FAIL secrets') if any('LEAKED' in Path(self.root, n).read_text() for n in listed) else (0, '')

        self.fake.scripts['scripts/validate.sh --path'] = (validate, None)
        work = os.path.join(self.root, 'tmp', 'w')
        brought, hits, unread = self.runner().stage(work, os.path.join(self.old, 'src'), [*names, 'key.txt'])
        self.assertEqual(hits, ['f1.txt', 'f4.txt', 'key.txt'])
        self.assertEqual(brought, ['f0.txt', 'f2.txt', 'f3.txt'])
        self.assertEqual(unread, [])
        self.assertFalse(os.path.exists(os.path.join(work, 'files/f1.txt')))
        self.assertEqual(calls[0], [f'tmp/w/files/{n}' for n in names])
        os.chmod(os.path.join(self.old, 'src/f0.txt'), 0)
        if not os.access(os.path.join(self.old, 'src/f0.txt'), os.R_OK):
            self.assertEqual(self.runner().stage(os.path.join(self.root, 'tmp', 'v'), os.path.join(self.old, 'src'),
                                                 ['f0.txt'])[2], ['f0.txt'])  # fmt: skip

    def test_a_history_with_a_file_never_brought_or_a_secret_does_not_come(self):
        """A .env ever held: its name, no scan; the scan of its commits failing: a secret; not running: StepFailed."""
        runner, repo = self.runner(), os.path.join(self.root, 'tmp', 'h')
        os.makedirs(repo)
        self.fake.facts[repo] = Facts()
        self.fake.facts[repo].log = 'app.py\0config/.env\0'
        self.assertIn('its history holds 1 file(s) never brought', runner.history_secret(repo, 'refs/heads/import'))
        self.assertIn('`config/.env`', runner.history_secret(repo, 'refs/heads/import'))
        self.fake.facts[repo].log = 'app.py\0'
        self.fake.refs[(repo, 'refs/heads/import')] = SHA
        self.fake.scripts['scripts/aiwp-cmds.sh _scan-range'] = (0, '')
        self.assertIsNone(runner.history_secret(repo, 'refs/heads/import'))
        self.fake.scripts['scripts/aiwp-cmds.sh _scan-range'] = (1, 'aiwp: refused: a secret in the commits above')
        self.assertEqual(runner.history_secret(repo, 'refs/heads/import'), 'a secret in its history (the secret scan '
                         'of its commits)')  # fmt: skip
        self.fake.scripts['scripts/aiwp-cmds.sh _scan-range'] = (1, 'aiwp: refused: the secret scan did not run')
        with self.assertRaisesRegex(wi.StepFailed, 'could not run'):
            runner.history_secret(repo, 'refs/heads/import')

    def test_the_index_row_as_init_repo_writes_it(self):
        """Made when missing; below the last row of the first table; once per name."""
        runner = self.runner()
        os.makedirs(os.path.join(self.root, 'custom/pocs'))
        self.assertEqual(runner.index_row('poc', 'acme-poc'), 'custom/pocs/README.md')
        runner.index_row('poc', 'acme-poc')
        text = Path(self.root, 'custom/pocs/README.md').read_text()
        self.assertTrue(text.endswith('| --- | --- | --- |\n| acme-poc | poc | |\n'))
        self.write(self.root, 'custom/tools/README.md', '# Tools\n\n| Item | Type | Goal |\n| --- | --- | --- |\n'
                   '| old | tool | x |\n\nNotes after the table.\n')  # fmt: skip
        runner.index_row('tool', 'billing-tool')
        self.assertIn('| old | tool | x |\n| billing-tool | tool | |\n\nNotes after', Path(
            self.root, 'custom/tools/README.md').read_text())  # fmt: skip

    def test_overlay_keeps_a_build_folder_and_a_file_left_out_and_removes_one_gone(self):
        """Over a history: a file gone from the source is removed; one in dist/ or left out stays as committed."""
        dest, staged, source = (os.path.join(self.root, 'tmp', n) for n in ('dest', 'staged', 'source'))
        for rel in ('a.txt', 'gone.txt', 'dist/app.js', 'secret.txt'):
            self.write(dest, rel, 'old')
        self.write(staged, 'a.txt', 'new')
        self.write(staged, 'b.txt', 'new')
        self.write(source, 'secret.txt', 'LEAKED')
        wi.overlay(dest, staged, ['a.txt', 'b.txt'], ['a.txt', 'gone.txt', 'dist/app.js', 'secret.txt'], source)
        self.assertEqual(Path(dest, 'a.txt').read_text(), 'new')
        self.assertTrue(Path(dest, 'b.txt').is_file() and Path(dest, 'dist/app.js').is_file())
        self.assertFalse(Path(dest, 'gone.txt').exists())
        self.assertEqual(Path(dest, 'secret.txt').read_text(), 'old')

    def test_what_the_plan_says_of_each_history(self):
        """The plan's words for each way a history comes, and for what apply did."""
        state = {'source': self.old, 'root_repo': True}
        self.assertEqual(wi.history_plan(state, {'path': 'a', 'repo': True, 'commits': 3}, 'poc')['how'], 'subtree')
        self.assertEqual(wi.history_plan(state, {'path': 'a', 'repo': True, 'damage': True}, 'tool')['how'], 'files')
        self.assertEqual(wi.history_plan(state, {'path': 'a', 'repo': True, 'commits': None}, 'tool')['how'], 'files')
        self.assertEqual(wi.history_plan(state, {'path': 'a', 'tracked': 2, 'commits': 5}, 'tool')['how'], 'files')
        # The older workspace's HEAD on a missing object (a live snapshot): one commit, said before apply.
        self.assertIn('points to a missing object',
                      wi.history_plan(state, {'path': 'a', 'tracked': 2, 'commits': 5}, 'project')['why'])  # fmt: skip
        self.fake.refs[(self.old, 'HEAD^{commit}')] = SHA
        self.assertEqual(wi.history_plan(state, {'path': 'a', 'tracked': 2, 'commits': 5}, 'project'),
                         {'how': 'split', 'commits': 5, 'why': None})  # fmt: skip
        self.assertIn('does not track it', wi.history_plan(state, {'path': 'a', 'tracked': 0}, 'project')['why'])
        self.assertIn('could not be read', wi.history_plan(state, {'path': 'a', 'tracked': None}, 'project')['why'])
        self.assertIn('no git repository', wi.history_plan({'root_repo': False}, {'path': 'a'}, 'project')['why'])
        line = wi.applied_line(self.old, 'a', {'dest': 'projects/a', 'history': 'commit', 'committed': False,
                                               'why': 'x', 'files': 0, 'left': {}})  # fmt: skip
        self.assertIn('no commit, no file, with no history: x; 0 file(s) brought', line)
        line = wi.applied_line(self.old, 'a', {'dest': 'custom/pocs/a', 'history': 'subtree', 'commits': None})
        self.assertIn('commits that could not be counted of its HEAD', line)
        self.assertNotIn('file(s) brought', line)


class Fixture(Base):
    """An older workspace: itself a repository, projects/billing-api with a worktree and a detached one, a nested
    repository, a work clone, a data repository, a code folder with no git, a covered tool, a backlog and rules."""

    def setUp(self):
        """Builds the folders and the facts."""
        super().setUp()
        self.repo('.', worktrees=f'worktree {self.old}\nHEAD {SHA}\nbranch refs/heads/main\n\n')
        wt, spike = os.path.join(self.old, 'worktrees/wt'), os.path.join(self.old, 'worktrees/spike')
        listing = (
            f'worktree {self.old}/projects/billing-api\nHEAD {SHA}\nbranch refs/heads/main\n\n'
            f'worktree {wt}\nHEAD {SHA}\nbranch refs/heads/feat/wt\n\nworktree {spike}\nHEAD {OTHER}\ndetached\n\n'
            f'worktree {self.old}/gone\nHEAD {SHA}\ndetached\nprunable\n\n'
        )
        self.repo(
            'projects/billing-api',
            remotes={'origin': origin('billing-api')},
            branches=[('main', SHA, 'refs/remotes/origin/main', ''), ('feat/wt', SHA, '', '')],
            worktrees=listing,
            stashes=1,
            status=['? nested/', '? notes.txt'],
        )
        self.repo('projects/billing-api/nested', remotes={'origin': origin('nested')})
        for path, facts in ((wt, Facts(branch='feat/wt', status=['? draft.txt'])), (spike, Facts(branch=None))):
            self.write(path, '.git', 'gitdir: x')
            self.fake.facts[path] = facts
        self.write(self.old, 'submodule/.git', 'gitdir: ../.git/modules/x')
        self.repo(
            'tmp/work/fix/billing-api',
            remotes={'origin': 'git@git.example.com:acme/billing-api.git'},
            branches=[
                ('main', SHA, 'refs/remotes/origin/main', ''),
                ('feat/wt', OTHER, '', ''),
                ('fix/totals', OTHER, '', ''),
                ('pushed', OTHER, 'refs/remotes/origin/pushed', ''),
            ],
            branch=None,
            head=OTHER,
        )
        # The older workspace's repository ignores it: scratch, so asked as a repository (R-n), never in the rounds.
        self.repo('Notes Repo', remotes={'origin': origin('notes')})
        self.fake.facts[self.old].ignored = 'Notes Repo\n'
        self.write(self.old, 'Notes Repo/README.md', '# Prompts and notes\n')
        self.write(self.old, 'tools/acme-cli/package.json', '{}')
        self.write(self.old, 'tools/acme-cli/.env', 'TOKEN=value')
        self.write(self.old, 'tools/acme-cli/sub/go.mod', 'module x')
        self.write(self.old, 'tools/observability/package.json', '{}')
        self.write(self.old, 'extras/dash/package.json', '{}')
        self.write(self.old, 'extras/dash/panel.js', 'panel')
        self.write(self.old, '.claude/hooks/package.json', '{}')
        self.write(self.old, 'CLAUDE.md', '# old')
        self.write(self.old, 'rules/review.md', '# review')
        self.write(self.old, 'backlog/export.md', '# Export invoices\n\nAs CSV.\n')
        self.write(self.old, 'backlog/queue.md', '# Session queue\n')
        self.write(self.old, 'backlog/secrets-rotation.md', '# Rotate\n')
        self.write(self.old, 'backlog/leak.md', '# Leak\n\nLEAKED\n')
        self.write(self.old, 'backlog/done/old.md', '# Done\n')
        self.write(self.old, 'projects/billing-api/requests/own.md', '# The project own request\n')

    def scan(self):
        """Scans the older workspace, asserting success."""
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        return out

    def to_plan(self, keep_all=False):
        """Scans, answers every question, writes the plan."""
        self.scan()
        self.answer('R-1', 'data')
        self.answer('C-1', 'project')
        for qid, question in self.questions().items():
            name = os.path.basename(question['evidence']['file'])
            value = 'workspace' if name == 'queue.md' and not keep_all else 'billing-api'
            self.answer(qid, value, *(['--title', 'Export as CSV'] if name == 'export.md' else []))
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        self.assert_accounted()


class ScanTest(Fixture):
    """scan and the questions."""

    def test_inventory(self):
        """Each kind found, nothing opened that may hold a secret, the questions asked in order."""
        out = self.scan()
        self.assertIn('the older workspace itself is a repository', out)
        state = self.state()
        kinds = {r['path']: r['kind'] for r in state['repos']}
        self.assertEqual(kinds['projects/billing-api'], 'project')
        self.assertEqual(kinds['tmp/work/fix/billing-api'], 'clone')
        self.assertEqual(kinds['Notes Repo'], 'candidate')
        billing = next(r for r in state['repos'] if r['path'] == 'projects/billing-api')
        self.assertEqual(billing['changes'], ['notes.txt'])
        self.assertEqual(billing['remotes'], {'origin': 'https://git.example.com/acme/billing-api.git'})
        self.assertEqual(sorted(w['name'] for w in state['worktrees']), ['gone', 'spike', 'wt'])
        self.assertEqual(state['other_git_files'], ['submodule'])
        code = {c['path']: c for c in state['code_folders']}
        self.assertEqual(sorted(code), ['extras/dash', 'tools/acme-cli', 'tools/observability'])
        self.assertEqual(code['tools/observability']['how'], 'name')
        self.assertEqual(code['extras/dash']['how'], 'files')
        self.assertIsNone(code['tools/acme-cli']['covered'])
        backlog = {b['path'] for b in state['backlog']}
        self.assertEqual(
            backlog, {'backlog/export.md', 'backlog/queue.md', 'backlog/secrets-rotation.md', 'backlog/leak.md'}
        )
        self.assertIn('rules/', state['instructions'])
        self.assertIn('.claude/', state['instructions'])
        self.assertNotIn('TOKEN', json.dumps(state))
        self.assertEqual(sorted(self.questions()), ['C-1', 'R-1'])
        self.assertEqual(self.questions()['R-1']['evidence']['readme_heading'], 'Prompts and notes')

    def test_questions_in_text_and_the_backlog_after_the_repositories(self):
        """The backlog is asked once every repository is settled and the rounds are closed; it accepts the candidates
        taken by their destination name; the text form lists evidence and answers."""
        self.scan()
        code, out = self.main('questions')
        self.assertIn('R-1  Is this repository a project', out)
        self.assertIn('allowed: project, data', out)
        self.answer('R-1', 'data')
        self.assertEqual(sorted(self.questions()), ['C-1'])
        for kind in ('poc', 'tool'):
            code, out = self.main('answer', '--kind', kind)
            self.assertEqual(code, 0, out)
            self.assertEqual(sorted(self.questions()), ['C-1'])
        code, out = self.main('answer', '--kind', 'project', 'C-1')
        self.assertEqual(code, 0, out)
        questions = self.questions()
        self.assertEqual(sorted(questions), ['B-1', 'B-2', 'B-3', 'B-4'])
        self.assertEqual(questions['B-1']['allowed'], ['acme-cli', 'billing-api', 'billing-api/nested', 'workspace'])
        for qid in sorted(questions):
            self.answer(qid, 'workspace')
        code, out = self.main('questions')
        self.assertIn('no open question', out)

    def test_refusals_of_scan(self):
        """The workspace itself, a folder inside it or holding it, and a missing folder are refused."""
        for folder in (self.root, os.path.join(self.root, 'projects'), os.path.dirname(self.root), '/no/such'):
            code, out = self.main('scan', folder)
            self.assertEqual(code, 1, folder)
        code, out = self.main('status')
        self.assertIn('no import state', out)

    def test_an_unreadable_repository_is_listed(self):
        """A .git folder git cannot read is not brought and is listed."""
        os.makedirs(os.path.join(self.old, 'projects/broken/.git'))
        self.to_plan()
        plan = Path(self.root, self.state()['plan']).read_text()
        self.assertIn('projects/broken`: git could not read it', plan)


class AnswerTest(Fixture):
    """answer and the destinations."""

    def test_answers_are_validated(self):
        """An unknown id, a value not allowed, a title on another question or too long, are refused."""
        self.scan()
        for args, why in (
            (('X-1', 'data'), 'no question X-1'),
            (('R-1', 'maybe'), 'not an answer of R-1'),
            (('R-1', 'data', '--title', 'T'), 'only for a backlog item'),
        ):
            code, out = self.main('answer', *args)
            self.assertEqual(code, 1, out)
            self.assertIn(why, out)
        self.answer('R-1', 'data')
        self.answer('C-1', 'leave')
        code, out = self.main('answer', 'B-1', 'billing-api', '--title', 'x' * 121)
        self.assertIn('one line of 1 to 120', out)

    def test_a_repository_outside_the_projects_folder_becomes_a_project_where_answered(self):
        """R project opens P with a proposal; the repositories inside it wait for it; skip leaves it out."""
        self.repo('Notes Repo/inner', remotes={'origin': origin('inner')})
        self.repo('Notes Repo/Odd Name', remotes={'origin': origin('odd')})
        self.scan()
        for qid in ('R-1', 'R-2', 'R-3'):
            self.answer(qid, 'project')
        questions = self.questions()
        self.assertEqual(questions['P-1']['evidence']['proposal'], 'notes-repo')
        self.assertNotIn('P-2', questions)
        code, out = self.main('answer', 'P-1', 'Bad')
        self.assertIn('no kebab-case', out)
        os.makedirs(os.path.join(self.root, 'projects/taken'))
        code, out = self.main('answer', 'P-1', 'taken')
        self.assertIn('exists in this workspace', out)
        self.answer('P-1', 'knowledge/notes')
        questions = self.questions()
        self.assertEqual(questions['P-2']['evidence']['inside'], 'knowledge/notes')
        self.assertEqual(questions['P-2']['evidence']['proposal'], 'knowledge/notes/odd-name')
        code, out = self.main('answer', 'P-2', 'elsewhere/odd')
        self.assertIn('not inside knowledge/notes', out)
        self.answer('P-2', 'knowledge/notes/odd')
        self.assertNotIn('B-1', self.questions())
        self.answer('C-1', 'leave')
        self.assertIn('knowledge/notes/inner', self.questions()['B-1']['allowed'])
        self.answer('P-1', 'skip')
        questions = self.questions()
        self.assertEqual(questions['P-3']['evidence']['proposal'], 'inner')
        self.assertNotIn('B-1', questions)

    def test_a_destination_taken_in_the_workspace_is_asked(self):
        """A project whose path exists in projects/ gets a P question; skip leaves it out with its clones."""
        os.makedirs(os.path.join(self.root, 'projects/billing-api'))
        self.scan()
        questions = self.questions()
        self.assertIn('taken', questions['P-1']['evidence'])
        self.answer('P-1', 'skip')
        self.answer('R-1', 'data')
        self.answer('C-1', 'tool')
        for qid in [q for q in self.questions() if q.startswith('B-')]:
            self.answer(qid, 'workspace')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = Path(self.root, self.state()['plan']).read_text()
        self.assertIn('billing-api`: a project not imported (skip)', plan)
        self.assertIn('which is not imported', plan)
        self.assertIn(f'| `{self.old}/tools/acme-cli` | tool | `custom/tools/acme-cli` | its files', plan)

    def test_two_projects_in_one_destination_and_a_backlog_item_about_no_project(self):
        """plan refuses both, naming the question to answer again."""
        self.scan()
        self.answer('R-1', 'project')
        self.answer('P-1', 'billing-api/nested')
        self.answer('C-1', 'tool')
        for qid in [q for q in self.questions() if q.startswith('B-')]:
            self.answer(qid, 'workspace')
        code, out = self.main('plan')
        self.assertEqual(code, 1)
        self.assertIn('both go to projects/billing-api/nested', out)
        state = self.state()
        question = next(q for q in state['questions'] if q['kind'] == 'B')
        question['answer'] = 'nowhere'
        with open(wi.state_files(self.root)[-1], 'w', encoding='utf-8') as handle:
            json.dump(state, handle)
        self.answer('P-1', 'notes')
        code, out = self.main('plan')
        self.assertIn('nowhere is no project of this import', out)


class OlderLayoutTest(Fixture):
    """Worktree trees, scratch, orphan worktrees and a repository answered backlog."""

    def setUp(self):
        """Adds them to the fixture."""
        super().setUp()
        self.write(self.old, 'worktrees/wt/audio-src/package.json', '{}')
        self.write(self.old, '.history/backups/package.json', '{}')
        self.write(self.old, 'scratch/probes/package.json', '{}')
        self.write(self.old, 'projects/no-repo/package.json', '{"name": "no-repo"}')
        # Notes Repo is no scratch here: a candidate of the rounds, left by them, then asked data or backlog.
        self.fake.facts[self.old].ignored = 'scratch/probes\n'
        gitdir = os.path.join(self.old, 'projects/billing-api/.git/worktrees/old')
        self.write(self.old, 'worktrees/old/.git', f'gitdir: {gitdir}\n')
        self.write(self.old, 'worktrees/old/game/package.json', '{}')
        self.write(self.old, 'worktrees/moved/.git', 'gitdir: /elsewhere/projects/billing-api/.git/worktrees/moved\n')
        self.write(self.old, 'worktrees/stray/.git', 'gitdir: /elsewhere/unknown/.git/worktrees/stray\n')
        self.write(self.old, 'worktrees/plain/.git', 'not a gitdir line\n')
        self.write(self.old, 'Notes Repo/drafts/pdf.md', '# Monthly PDF\n')
        self.write(self.old, 'Notes Repo/done/old.md', '# Old\n')
        self.write(self.old, 'Notes Repo/.github/pr.md', '# PR\n')
        self.write(self.old, 'Notes Repo/CLAUDE.md', '# rules\n')
        self.write(self.old, 'Notes Repo/backlog/x.md', '# Already an item\n')
        self.write(self.old, '.history/backups/CLAUDE.md', '# old copy\n')
        self.write(self.old, 'scratch/probes/CLAUDE.md', '# probe\n')
        self.write(self.old, 'projects/no-repo/hooks/run.sh', 'true\n')
        self.write(self.old, 'pocs/observability/plugin/hooks/hooks.json', '{}')
        self.write(self.old, '.history/observability/notes.txt', 'a backup')

    def test_inventory_of_the_layout(self):
        """No code folder in a worktree tree; scratch counted; orphans attributed; a stray .git file listed."""
        self.scan()
        state = self.state()
        paths = {c['path'] for c in state['code_folders']}
        self.assertNotIn('worktrees/wt/audio-src', paths)
        self.assertNotIn('worktrees/old/game', paths)
        self.assertIn('projects/no-repo', paths)
        self.assertEqual(next(c for c in state['code_folders'] if c['path'] == 'projects/no-repo')['instructions'],
                         ['projects/no-repo/hooks/'])  # fmt: skip
        self.assertEqual(sorted(state['instructions']), ['.claude/', 'CLAUDE.md', 'Notes Repo/CLAUDE.md', 'rules/'])
        tool = next(c for c in state['code_folders'] if c['path'] == 'pocs/observability')
        self.assertEqual((tool['covered'], tool['manifests'], tool['instructions']), (
            'observability', [], ['pocs/observability/plugin/hooks/']))  # fmt: skip
        self.assertEqual(state['scratch'], {'count': 2, 'tops': ['.history/', 'scratch/']})
        orphans = {os.path.basename(w['path']): w['main'] for w in state['worktrees'] if w.get('orphan')}
        self.assertEqual(orphans, {'old': 'projects/billing-api', 'moved': 'projects/billing-api'})
        self.assertEqual(sorted(state['other_git_files']), ['submodule', 'worktrees/plain', 'worktrees/stray'])
        notes = next(r for r in state['repos'] if r['path'] == 'Notes Repo')
        # Its own backlog folder is its markdown, asked only once it is answered backlog; never a backlog item now.
        markdown = [m['path'] for m in notes['markdown']]
        self.assertEqual(markdown, ['Notes Repo/backlog/x.md', 'Notes Repo/drafts/pdf.md'])
        self.assertNotIn('Notes Repo/backlog/x.md', {b['path'] for b in state['backlog']})

    def test_a_backlog_repository_and_orphans_in_the_plan(self):
        """R backlog: its markdown files are B questions; the orphans go to the pending work, never fetched."""
        self.scan()
        ids = self.ids('C')
        self.assertNotIn('R-1', self.questions())
        self.answer(ids['tools/acme-cli'], 'tool')
        self.answer(ids['projects/no-repo'], 'project')
        self.answer(ids['Notes Repo'], 'leave')
        self.assertEqual(self.questions()['R-1']['allowed'], ['data', 'backlog'])
        self.answer('R-1', 'backlog')
        files = {q['evidence']['file']: qid for qid, q in self.questions().items() if q['kind'] == 'B'}
        self.assertIn(os.path.join(self.old, 'Notes Repo/drafts/pdf.md'), files)
        self.assertIn(os.path.join(self.old, 'Notes Repo/backlog/x.md'), files)
        for qid in files.values():
            self.answer(qid, 'billing-api')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = Path(self.root, self.state()['plan']).read_text()
        self.assertIn('(orphan worktree): its repository no longer tracks it', plan)
        scratch = 'Scratch of the older workspace: 2 code folder(s) with no git under `.history/`, `scratch/`'
        self.assertIn(scratch, plan)
        self.assertIn('Notes Repo`: the backlog of the older workspace', plan)
        self.assertIn('/projects/no-repo`: its own instruction files come with it, as files: `hooks/`', plan)
        self.assertFalse(any(s.get('source', '').endswith(('/old', '/moved')) for s in self.state()['steps']))
        self.main('skip', 'billing-api')
        self.main('plan')
        plan = Path(self.root, self.state()['plan']).read_text()
        self.assertIn('worktrees/old`: an orphan worktree of', plan)

    def test_no_root_repository_asks_git_for_nothing_ignored(self):
        """Without the older workspace's own repository, nothing is scratch but dot folders."""
        os.rename(os.path.join(self.old, '.git'), os.path.join(self.old, 'not-git'))
        self.scan()
        self.assertEqual(self.state()['scratch']['count'], 1)


class PlanApplyTest(Fixture):
    """plan, apply and status."""

    def test_plan_lists_everything(self):
        """Projects, branches, pending work, backlog and what is not imported."""
        self.to_plan()
        plan = Path(self.root, self.state()['plan']).read_text()
        self.assertIn('| `projects/billing-api` |', plan)
        self.assertIn('`projects/billing-api/nested`', plan)
        self.assertIn('`import/spike`', plan)
        self.assertIn('`fix/totals`', plan)
        self.assertIn('`import/billing-api/feat/wt`', plan)
        self.assertIn('`import/billing-api-2`', plan)
        self.assertIn('`main`, already in the project', plan)
        self.assertIn('`pushed`, on the remote', plan)
        self.assertIn('Stashes: 1', plan)
        self.assertIn('Changed files: `draft.txt`', plan)
        self.assertIn('Dropped', plan)
        self.assertIn(f'| `{self.old}/tools/acme-cli` | project | `projects/acme-cli` | one commit', plan)
        self.assertIn('covered by `tools/observability` of this workspace (its name)', plan)
        self.assertIn('(most of its files)', plan)
        self.assertIn('a .git file of no repository', plan)
        self.assertIn('an instruction file', plan)
        code, out = self.main('status')
        self.assertIn('apply: 0 of', out)
        self.assertIn('next step: bring projects/billing-api', out)

    def test_apply_runs_every_step_once_and_resumes(self):
        """Every step through the scripts; a failure stops it; the next apply resumes; the commit of custom/."""
        self.to_plan(keep_all=True)
        self.fake.toplevel = os.path.join(self.root, 'custom')
        calls = []

        def validate(argv):
            """Fails secrets when a listed file holds LEAKED."""
            listing = argv[argv.index('--files') + 1]
            names = Path(listing).read_text().split()
            calls.append(names)
            leaked = any('LEAKED' in Path(self.root, n).read_text() for n in names)
            return (1, 'FAIL secrets') if leaked else (0, 'PASS secrets')

        self.fake.scripts['scripts/aiwp-cmds.sh bring-branch'] = (1, 'error: refused')
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 1, out)
        self.assertIn('failed: bring-branch', out)
        code, out = self.main('status')
        self.assertIn('(failed: error: refused)', out)
        self.fake.scripts['scripts/aiwp-cmds.sh bring-branch'] = (0, '')
        self.fake.scripts['scripts/validate.sh --path'] = (validate, None)
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        self.assertNotIn('done: bring projects', out)
        self.assertEqual(len(calls), 4)
        requests = Path(self.root, wi.REQUESTS)
        names = sorted(p.name for p in requests.iterdir())
        day = wi.today()
        self.assertIn(f'{day}-billing-api-pending-work.md', names)
        export = (requests / f'{day}-export-as-csv.md').read_text()
        self.assertIn('**Project:** billing-api', export)
        self.assertIn('# Export invoices\n\nAs CSV.', export)
        self.assertIn('looks like a secret', (requests / f'{day}-leak.md').read_text())
        self.assertIn('looks like a secret', (requests / f'{day}-secrets-rotation.md').read_text())
        self.assertIn('**State:** idea', (requests / f'{day}-session-queue.md').read_text())
        commit = [c for c in self.fake.calls if c[:1] == ['git'] and 'commit' in c]
        self.assertTrue(commit and commit[-1][-1].endswith('.md'))
        code, out = self.main('apply', '--yes')
        self.assertIn('import applied', out)
        code, out = self.main('answer', 'C-1', 'tool')
        self.assertIn('apply has started', out)
        code, out = self.main('status')
        self.assertNotIn('next step', out)

    def test_skip_and_include(self):
        """A skipped project is not brought, nor its branches, worktrees, clones or pending work; one inside it goes
        with it unless included; a backlog item about it is dropped."""
        self.scan()
        self.answer('R-1', 'data')
        self.answer('C-1', 'tool')
        code, out = self.main('skip', 'nowhere')
        self.assertEqual(code, 1)
        self.assertIn('one of billing-api, billing-api/nested', out)
        code, out = self.main('skip', 'billing-api')
        self.assertEqual(code, 0, out)
        self.assertIn('billing-api: skip', out)
        code, out = self.main('status')
        self.assertIn('projects: 0 import, 2 skip', out)
        code, out = self.main('include', 'projects/billing-api/nested')
        self.assertIn('billing-api/nested: import', out)
        self.assertEqual(self.state()['included'], ['projects/billing-api/nested'])
        for qid in [q for q in self.questions() if q.startswith('B-')]:
            self.answer(qid, 'billing-api')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = Path(self.root, self.state()['plan']).read_text()
        self.assertIn('| skip |', plan)
        self.assertIn('import (its parent', plan)
        self.assertIn('(its project billing-api is not imported)', plan)
        self.assertIn('a work clone of', plan)
        self.assertIn('worktrees/wt`: a worktree of', plan)
        steps = self.state()['steps']
        self.assertEqual([s['kind'] for s in steps], ['bring', 'files', 'commit'])
        self.assertEqual(steps[0]['dest'], 'billing-api/nested')
        code, out = self.main('include', 'billing-api')
        self.assertEqual(code, 0, out)
        self.assertEqual(self.state()['skipped'], [])
        code, out = self.main('apply', '--yes')
        self.assertIn('no plan for the current answers', out)
        self.main('skip', 'billing-api/nested')
        self.main('plan')
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS')
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        code, out = self.main('include', 'billing-api/nested')
        self.assertIn('apply has started', out)

    def test_apply_refusals(self):
        """Without --yes, with open questions, with no plan, or with the source gone."""
        self.scan()
        code, out = self.main('apply', '--yes')
        self.assertIn('questions are open', out)
        code, out = self.main('plan')
        self.assertIn('questions are open', out)
        code, out = self.main('status')
        self.assertIn('plan: not written', out)
        self.to_plan()
        code, out = self.main('apply')
        self.assertIn('only with --yes', out)
        self.answer('C-1', 'tool')
        code, out = self.main('apply', '--yes')
        self.assertIn('no plan for the current answers', out)
        self.main('plan')
        os.rename(self.old, self.old + '-moved')
        code, out = self.main('apply', '--yes')
        self.assertIn('the source is gone', out)

    def test_steps_already_done_and_failures(self):
        """A project or branch already there is done; one there without its branches, a scan that cannot run, a
        commit that fails and a custom/ that is no repository are reported."""
        self.to_plan()
        dest = os.path.join(self.root, 'projects', 'billing-api')
        os.makedirs(os.path.join(dest, '.git'))
        code, out = self.main('apply', '--yes')
        self.assertIn('exists without the branches of its source', out)
        self.fake.refs[(dest, 'refs/heads/main')] = SHA
        self.fake.refs[(dest, 'refs/heads/feat/wt')] = SHA
        self.fake.refs[(dest, 'refs/heads/import/spike')] = OTHER
        self.fake.scripts['scripts/validate.sh --path'] = (2, 'error: docker')
        code, out = self.main('apply', '--yes')
        self.assertIn('was already brought', out)
        self.assertIn('import/spike was already in', out)
        self.assertIn('the secret scan could not run', out)
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS secrets')
        self.fake.toplevel = os.path.join(self.root, 'custom')
        self.fake.commit_rc = 1
        code, out = self.main('apply', '--yes')
        self.assertIn('the commit of custom/ failed', out)
        self.fake.toplevel = None
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        self.assertIn('custom/ is no git repository', out)

    def test_an_unread_backlog_item_keeps_its_path(self):
        """An item that cannot be read at apply keeps only its path and a note."""
        self.to_plan()
        os.remove(os.path.join(self.old, 'backlog/export.md'))
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS')
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        text = Path(self.root, wi.REQUESTS, f'{wi.today()}-export-as-csv.md').read_text()
        self.assertIn('could not be read', text)

    def test_a_second_scan_the_same_day_and_a_request_name_taken(self):
        """A new state -2; a request never overwrites another."""
        self.scan()
        self.scan()
        self.assertTrue(wi.state_files(self.root)[-1].endswith(f'import-{wi.today()}-2.json'))
        self.write(self.root, f'{wi.REQUESTS}/{wi.today()}-billing-api-pending-work.md', 'other')
        self.to_plan()
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS')
        code, out = self.main('--state', wi.state_files(self.root)[-1], 'apply', '--yes')
        self.assertEqual(code, 0, out)
        self.assertTrue(Path(self.root, wi.REQUESTS, f'{wi.today()}-billing-api-pending-work-2.md').is_file())


if __name__ == '__main__':
    unittest.main()

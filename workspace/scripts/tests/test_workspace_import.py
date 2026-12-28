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
import shutil
import stat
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
# The real subprocess.run, for the tests that need real git (the fake replaces it in every other one).
REAL_RUN = subprocess.run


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
WRITES = frozenset(
    {
        'init', 'symbolic-ref', 'fetch', 'checkout', 'ls-files', 'diff', 'update-ref', 'mktree', 'log', 'reset',
        'worktree', 'repack', 'config',
    }
)  # fmt: skip


class FakeRun:
    """Stands in for subprocess.run: answers git from Facts per folder, and the scripts from codes per command."""

    def __init__(self):
        """No folder known: git fails in it."""
        self.facts, self.calls, self.scripts, self.refs = {}, [], {}, {}
        self.toplevel, self.commit_rc, self.add_rc = None, 0, 0
        # Answers of a git subcommand, by "<subcommand> <first argument>" or "<subcommand>", before any other rule:
        # (code, output), or a function of the arguments that returns it.
        self.gits, self.where = {}, None

    def git(self, args):
        """(code, output) of a git command line."""
        path = args[args.index('-C') + 1] if '-C' in args else None
        rest = args[args.index('-C') + 2 :] if '-C' in args else args[1:]
        while rest[0] == '-c' or rest[0].startswith('--'):
            rest = rest[2:] if rest[0] == '-c' else rest[1:]
        sub = rest[0]
        hook = self.gits.get(' '.join(rest[:2])) or self.gits.get(sub)
        # The folder of the command, for a hook that answers by folder.
        self.where = path
        if hook is not None:
            return hook[0](rest) if callable(hook[0]) else hook
        if sub == 'rev-parse' and '--show-toplevel' in rest:
            return (0, self.toplevel + '\n') if self.toplevel else (128, '')
        if sub == 'rev-parse' and '--absolute-git-dir' in rest:
            return 0, os.path.join(path, '.git') + '\n'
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
        # gitleaks of the toolbox: no finding, unless a test says otherwise.
        self.fake.scripts['compose --progress'] = (0, '[]')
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

    def entry(self, name):
        """The index entry of a request of custom/ (scripts/index.py show), asserting it exists."""
        code, out = wi.run_index(self.root, 'show', f'request:{name}', '--json')
        self.assertEqual(code, 0, out)
        return json.loads(out)['item']

    def assert_index_ok(self):
        """BR-10 of index-json-part-2: the requests the import wrote pass the check of the index."""
        self.assertEqual(wi.run_index(self.root, 'check'), (0, 'OK\n'))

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
        self.assertEqual(plan.count('None.'), 6)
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
        of its destination; an item about one is an idea request whose focus names it; workspace is dropped;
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
        requests, day = Path(self.root, wi.REQUESTS_TO_DO), wi.today()
        for slug, project in (('echo-api', 'echo'), ('alpha-spike', 'alpha-2'), ('charlie-flags', 'charlie')):
            text = (requests / f'{day}-{slug}.md').read_text()
            self.assertNotIn('**Project:**', text)
            entry = self.entry(f'{day}-{slug}')
            self.assertEqual((entry['focus'], entry['ready'], entry['status']), (project, False, 'to-do'))
        self.assert_index_ok()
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
        """A POC: custom/pocs/<name>, its history by git subtree add, every ref, its clone copied, then its files."""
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
            '| `tmp/acme-poc-clone/` | brought (work clone) | a work clone of `lab/acme-poc`, which comes as a poc: '
            'copied whole to `projects/.imported/.custom/pocs/acme-poc/acme-poc-clone`, its branches not in it on '
            'local refs under `refs/imports/poc/acme-poc/clones/acme-poc-clone/` of custom/ |',
            plan,
        )
        self.assertNotIn('acme-poc-clone`: a work clone', plan)
        steps = self.state()['steps']
        self.assertEqual([s['kind'] for s in steps], ['subtree', 'refs', 'work', 'files', 'commit', 'repos'])
        self.assertEqual((steps[2]['of'], steps[2]['refs']), ('lab/acme-poc', []))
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
        self.assertEqual([s['kind'] for s in self.state()['steps']][0], 'copy')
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
            'custom/pocs/acme-poc is ignored by the repository it goes into (its .gitignore keeps it out): '
            f'answer {poc}',
            out,
        )


class SelectionTest(Base):
    """BR-8: the files brought, by names and git listings; what is never brought, never opened."""

    def build(self):
        """A folder with code, a .env, a key, a node_modules, a link, a FIFO, an .env.example and a file whose name
        holds a word of a secret (code all the same)."""
        for rel in ('deploy.sh', '.env.example', 'lib/util.py', 'node_modules/m/index.js', 'dist/app.js'):
            self.write(self.old, f'ops/deploy/{rel}', 'x')
        self.write(self.old, 'ops/deploy/reset_password.py', 'def reset(): pass')
        self.write(self.old, 'ops/deploy/.env', 'TOKEN=value')
        self.write(self.old, 'ops/deploy/id_rsa', 'key')
        os.symlink('deploy.sh', os.path.join(self.old, 'ops/deploy/run'))
        os.mkfifo(os.path.join(self.old, 'ops/deploy/pipe'))
        return {'path': 'ops/deploy'}

    def test_with_no_root_repository_every_file_but_the_kinds_never_committed(self):
        """A walk: .env and key named, build folders named, a FIFO not a file; .env.example, links and a file named
        like a secret are committed (W-1: a word in a name is no reason)."""
        item = self.build()
        state = {'source': self.old, 'root_repo': False}
        chosen = wi.select_files(state, item)
        self.assertEqual(chosen['files'], ['.env.example', 'deploy.sh', 'lib/util.py', 'reset_password.py', 'run'])
        self.assertEqual(chosen['why'], 'the older workspace is no git repository')
        left = chosen['left']
        self.assertEqual(left['env'], {'count': 1, 'names': ['.env']})
        self.assertEqual(left['secret-name'], {'count': 1, 'names': ['id_rsa']})
        self.assertEqual(left['build'], {'count': 2, 'names': ['dist/', 'node_modules/']})
        self.assertEqual(left['special']['names'], ['pipe'])
        self.assertEqual(
            wi.left_text(left), '1 .env file(s) (`.env`); 1 key, certificate or credential file(s) (`id_rsa`); 2 '
            'build, data or dependency folder(s) (`dist/`, `node_modules/`); 1 not a regular file (a pipe, a socket, a '
            'device) (`pipe`)'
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
        self.assertEqual(chosen['left']['ignored'], {'count': 1, 'names': ['debug.log']})
        self.assertEqual(chosen['left']['build']['count'], 2)
        facts.ignored = 'ops\n'
        self.assertEqual(wi.select_files(state, item)['why'], "the older workspace's repository ignores it")

    def test_the_scan_of_the_files_names_what_gitleaks_flags_and_never_copies_a_dotenv(self):
        """BR-8a, BR-8b: copies of the files of the selection only (never a .env nor a key) are scanned in one run,
        each finding read for its file and rule only; a file that cannot be read is named; the copies are removed."""
        item = self.build()
        state = {'source': self.old, 'root_repo': False}
        chosen = wi.select_files(state, item)
        seen = []

        def gitleaks(argv):
            """Lists what the toolbox would scan, and flags reset_password.py with a value it never shows."""
            work = os.path.join(self.root, argv[argv.index('gitleaks') + 2][len('/work/') :])
            seen.extend(sorted(os.path.relpath(os.path.join(t, f), work) for t, _, fs in os.walk(work) for f in fs))
            flagged = f'/work/{os.path.relpath(work, self.root)}/0/reset_password.py'
            found = [{'File': flagged, 'RuleID': 'generic-api-key', 'Commit': '', 'Secret': 'REDACTED'}]
            return 0, json.dumps(found)

        self.fake.scripts['compose --progress'] = (gitleaks, None)
        work = os.path.join(self.root, 'tmp', 'scan')
        flagged, unread = wi.scan_files(self.root, work, {'ops/deploy': (os.path.join(self.old, 'ops/deploy'),
                                                                         chosen['files'] + ['gone.txt'])})  # fmt: skip
        self.assertEqual(flagged, {'ops/deploy': {'reset_password.py': 'generic-api-key'}})
        self.assertEqual(unread, {'ops/deploy': ['gone.txt']})
        self.assertEqual(seen, ['0/.env.example', '0/deploy.sh', '0/lib/util.py', '0/reset_password.py', '0/run'])
        self.assertFalse(os.path.exists(work))
        docker = next(c for c in self.fake.calls if c[0] == 'docker')
        self.assertIn('--redact', docker)
        self.assertIn('/work/docker/config/gitleaks-history.toml', docker)
        self.fake.scripts['compose --progress'] = (1, 'error: docker is not running')
        with self.assertRaisesRegex(wi.StepFailed, 'could not run'):
            wi.scan_files(self.root, work, {'x': (os.path.join(self.old, 'ops/deploy'), ['deploy.sh'])})
        self.assertEqual(wi.scan_files(self.root, work, {'x': (self.old, [])}), ({}, {}))


class BringTest(Base):
    """The steps that bring a candidate, with git faked: the secret scan of its files, the history check, the index
    row, what the plan says."""

    def runner(self):
        """An Apply on a minimal state."""
        state = {'source': self.old, 'root_repo': False, 'repos': [], 'steps': []}
        return wi.Apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state)

    def test_copy_tree_keeps_every_entry_as_it_is(self):
        """BR-8a: every file, .env and keys included, with its bytes, mode and times; a link as a link; a FIFO made
        again, never opened; a folder's mode set last; what cannot be read named; a path skipped left out."""
        source, dest = os.path.join(self.old, 'src'), os.path.join(self.root, 'tmp', 'copy')
        self.write(source, '.env', 'TOKEN=value')
        self.write(source, 'node_modules/m/index.js', 'x')
        self.write(source, 'bin/run.sh', 'echo')
        os.chmod(os.path.join(source, 'bin/run.sh'), 0o750)
        os.symlink('bin/run.sh', os.path.join(source, 'run'))
        os.symlink('/no/such/target', os.path.join(source, 'dangling'))
        os.mkfifo(os.path.join(source, 'pipe'))
        self.write(source, 'inner/.git/HEAD', 'ref: refs/heads/main')
        self.write(source, 'locked.txt', 'x')
        os.chmod(os.path.join(source, 'locked.txt'), 0)
        os.utime(os.path.join(source, 'bin/run.sh'), ns=(10**18, 10**18))
        os.chmod(os.path.join(source, 'bin'), 0o555)
        try:
            made = wi.copy_tree(source, dest, skip={'inner'})
        finally:
            os.chmod(os.path.join(source, 'bin'), 0o755)
        self.assertEqual(Path(dest, '.env').read_text(), 'TOKEN=value')
        self.assertTrue(Path(dest, 'node_modules/m/index.js').is_file())
        self.assertEqual(os.stat(os.path.join(dest, 'bin/run.sh')).st_mode & 0o777, 0o750)
        self.assertEqual(os.stat(os.path.join(dest, 'bin/run.sh')).st_mtime_ns, 10**18)
        self.assertEqual(os.stat(os.path.join(dest, 'bin')).st_mode & 0o777, 0o555)
        self.assertEqual(os.readlink(os.path.join(dest, 'run')), 'bin/run.sh')
        self.assertEqual(os.readlink(os.path.join(dest, 'dangling')), '/no/such/target')
        self.assertTrue(stat.S_ISFIFO(os.lstat(os.path.join(dest, 'pipe')).st_mode))
        self.assertFalse(os.path.lexists(os.path.join(dest, 'inner')))
        if not os.access(os.path.join(source, 'locked.txt'), os.R_OK):
            self.assertEqual(made['unread'], ['locked.txt'])
            self.assertFalse(os.path.lexists(os.path.join(dest, 'locked.txt')))
        wi.remove_tree(dest)
        self.assertFalse(os.path.lexists(dest))

    def test_a_history_names_its_files_never_committed_and_what_gitleaks_finds(self):
        """BR-8c: a .env or a key a commit ever held, by name with its oldest commit; then gitleaks's findings, file,
        commit and rule only; StepFailed when the history cannot be read or gitleaks cannot run."""
        runner, repo = self.runner(), os.path.join(self.root, 'tmp', 'h')
        os.makedirs(repo)
        self.fake.facts[repo] = Facts()
        self.fake.facts[repo].log = (f'\x01{OTHER}\n\napp.py\0config/.env\0\x01{SHA}\n\nconfig/.env\0certs/server.pem'
                                     '\0reset_password.py\0')  # fmt: skip
        self.fake.refs[(repo, 'refs/heads/import')] = OTHER
        found = [{'File': 'app.py', 'Commit': OTHER, 'RuleID': 'github-pat', 'Secret': 'REDACTED'}]
        self.fake.scripts['compose --progress'] = (0, json.dumps(found))
        self.assertEqual(runner.history_findings(repo, 'refs/heads/import'), [
            {'file': 'certs/server.pem', 'commit': SHA[:12], 'rule': 'a key or credential file'},
            {'file': 'config/.env', 'commit': SHA[:12], 'rule': 'a .env file'},
            {'file': 'app.py', 'commit': OTHER[:12], 'rule': 'github-pat'},
        ])  # fmt: skip
        docker = next(c for c in self.fake.calls if c[0] == 'docker')
        self.assertIn(f'--log-opts={OTHER}', docker)
        self.fake.scripts['compose --progress'] = (125, '')
        with self.assertRaisesRegex(wi.StepFailed, 'gitleaks.*could not run'):
            runner.history_findings(repo, 'refs/heads/import')

    def test_exclude_lines_match_one_path_each(self):
        """Each path anchored at the root, its special characters escaped, written once under a comment."""
        self.assertEqual(wi.exclude_line('a/b [1]*.txt'), '/a/b \\[1]\\*.txt')
        self.assertEqual(wi.exclude_line('node_modules/'), '/node_modules/')
        self.assertEqual(wi.exclude_line('trailing '), '/trailing\\ ')
        git_dir = os.path.join(self.root, 'tmp', 'g')
        self.assertEqual(wi.write_exclude(git_dir, 'import', ['.env', 'dist/']), 2)
        self.assertEqual(wi.write_exclude(git_dir, 'import', ['.env', 'key.pem']), 1)
        self.assertEqual(Path(git_dir, 'info/exclude').read_text(), '\n# import\n/.env\n/dist/\n\n# import\n/key.pem\n')

    def test_a_copy_of_a_repository_runs_nothing_of_it(self):
        """BR-8d: in the copy, the hooks are moved aside and every setting that runs a command (a hook path, an
        fsmonitor, a filter, a textconv, a pager, a credential helper, an alias to a shell) moved to
        config.disabled-by-import, the rest kept; the worktree entries point inside the workspace; the source keeps
        all of it."""
        source = os.path.join(self.old, 'repo')
        self.write(source, '.git/config', '[core]\n')
        self.write(source, '.git/hooks/pre-commit', '#!/bin/sh\ntouch marker\n')
        self.write(source, '.git/hooks/pre-push.sample', '')
        self.write(source, '.git/worktrees/wt/gitdir', os.path.join(self.old, 'wt/.git') + '\n')
        self.write(source, '.git/worktrees/wt/config.worktree', '')
        self.write(source, '.git/worktrees/stray', '')
        settings = [
            ('core.hooksPath', '.githooks'),
            ('core.fsmonitor', 'true'),
            ('filter.x.clean', 'cat'),
            ('diff.y.textconv', 'cat'),
            ('core.pager', 'less'),
            ('credential.helper', 'store'),
            ('alias.sh', '!sh -c true'),
            ('alias.st', 'status'),
            ('user.name', 'acme'),
            ('alias.sh', '!true'),
        ]
        listing = ''.join(f'{k}\n{v}\0' for k, v in settings)  # fmt: skip
        configs = {}

        def config(rest):
            """Lists the settings of the main config file; records each write by file."""
            path = rest[rest.index('--file') + 1]
            if '--list' in rest:
                return (0, listing) if path.endswith('/.git/config') else (0, '')
            configs.setdefault(os.path.basename(path), []).append(rest[rest.index('--file') + 2 :])
            return 0, ''

        self.fake.gits['config'] = (config, None)
        facts = wi.runs_commands(os.path.join(source, '.git'))
        self.assertEqual(facts['hooks'], ['pre-commit'])
        self.assertEqual(facts['settings'], ['alias.sh', 'core.fsmonitor', 'core.hooksPath', 'core.pager',
                                             'credential.helper', 'diff.y.textconv', 'filter.x.clean'])  # fmt: skip
        dest = os.path.join(self.root, 'projects', 'repo')
        wi.copy_tree(source, dest)
        state = {'source': self.old, 'repos': [], 'steps': [], 'work': [], 'moved_from': []}
        runner = wi.Apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state)
        done = runner.standalone(dest, source, 'projects/repo')
        self.assertEqual(configs['config.disabled-by-import'][:2], [['--add', 'core.hooksPath', '.githooks'],
                                                                    ['--add', 'core.fsmonitor', 'true']])  # fmt: skip
        self.assertEqual(len(configs['config.disabled-by-import']), 8)
        self.assertIn(['--unset-all', 'alias.sh'], configs['config'])
        self.assertEqual(len(configs['config']), 7)
        self.assertIn('core.pager (.git/config)', done['settings'])
        self.assertEqual(done['hooks'], ['pre-commit'])
        self.assertTrue(Path(dest, '.git/hooks.disabled-by-import/pre-commit').is_file())
        self.assertFalse(Path(dest, '.git/hooks').exists())
        self.assertEqual(done['worktrees'], [{'name': 'wt', 'at': None}])
        self.assertEqual(
            Path(dest, '.git/worktrees/wt/gitdir').read_text(), f'{dest}/.git/worktrees/wt/not-copied/.git\n'
        )
        self.assertTrue(Path(source, '.git/hooks/pre-commit').is_file())
        self.assertEqual(Path(source, '.git/worktrees/wt/gitdir').read_text(), os.path.join(self.old, 'wt/.git') + '\n')
        # No .git folder: nothing to do; a config git cannot read: no setting.
        os.makedirs(os.path.join(self.old, 'empty'))
        self.assertEqual(runner.standalone(os.path.join(self.old, 'empty'), source, 'x')['hooks'], [])
        self.fake.gits['config'] = (1, '')
        self.assertEqual(wi.command_settings(os.path.join(source, '.git/config')), [])

    def test_alternates_are_brought_into_a_copy(self):
        """BR-8d: the folders an alternates file names, read in the source's terms (relative, or under the root the
        older workspace had), packed into the copy by git repack, else their object files copied; a gone one named;
        the file moved aside."""
        dest = os.path.join(self.root, 'projects', 'repo')
        source_git = os.path.join(self.old, 'repo', '.git')
        shared = os.path.join(self.old, 'shared.git', 'objects')
        self.write(shared, 'ab/cdef', 'object')
        self.write(shared, 'pack/pack-1.pack', 'pack')
        self.write(shared, 'info/packs', 'P pack-1.pack')
        self.write(shared, 'multi-pack-index', '')
        os.makedirs(source_git)
        alternates = self.write(
            dest, '.git/objects/info/alternates', '# shared\n../../../shared.git/objects\n/gone/objects\n'
        )
        runner = self.runner()
        repacked = []
        self.fake.gits['repack'] = (lambda rest: repacked.append(Path(alternates).read_text()) or (0, ''), None)
        said = runner.own_objects(dest, source_git)
        self.assertEqual(repacked, [shared + '\n'])
        self.assertEqual(said, 'the objects of its alternates packed into it; its alternates names /gone/objects, '
                               'which is gone: those objects are missing')  # fmt: skip
        self.assertFalse(os.path.exists(alternates))
        self.assertTrue(os.path.isfile(alternates + '.disabled-by-import'))
        self.assertIsNone(runner.own_objects(dest, source_git))
        # git repack cannot run (a missing object): the object files are copied, but derived data.
        os.rename(alternates + '.disabled-by-import', alternates)
        self.fake.gits['repack'] = (128, 'fatal: missing object')
        said = runner.own_objects(dest, source_git)
        self.assertIn('copied into it (git repack could not run on a missing object)', said)
        objects = Path(dest, '.git/objects')
        self.assertEqual((objects / 'ab/cdef').read_text(), 'object')
        self.assertTrue((objects / 'pack/pack-1.pack').is_file())
        self.assertFalse((objects / 'multi-pack-index').exists())
        self.assertFalse((objects / 'info/packs').exists())

    def test_the_index_row_as_init_repo_writes_it(self):
        """Made when missing; below the last row of the first table; once per name."""
        runner = self.runner()
        os.makedirs(os.path.join(self.root, 'custom/pocs'))
        pocs, tools = os.path.join(self.root, 'custom/pocs'), os.path.join(self.root, 'custom/tools')
        self.assertEqual(runner.index_row('poc', 'acme-poc', pocs), os.path.join(pocs, 'README.md'))
        runner.index_row('poc', 'acme-poc', pocs)
        text = Path(self.root, 'custom/pocs/README.md').read_text()
        self.assertTrue(text.endswith('| --- | --- | --- |\n| acme-poc | poc | |\n'))
        self.write(self.root, 'custom/tools/README.md', '# Tools\n\n| Item | Type | Goal |\n| --- | --- | --- |\n'
                   '| old | tool | x |\n\nNotes after the table.\n')  # fmt: skip
        runner.index_row('tool', 'billing-tool', tools)
        self.assertIn('| old | tool | x |\n| billing-tool | tool | |\n\nNotes after', Path(
            self.root, 'custom/tools/README.md').read_text())  # fmt: skip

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
        self.assertIn('no commit, no file, with no history: x; the folder copied whole; 0 file(s) committed', line)
        line = wi.applied_line(self.old, 'a', {'dest': 'custom/pocs/a', 'history': 'subtree', 'commits': None})
        self.assertIn('commits that could not be counted of its HEAD', line)
        self.assertNotIn('file(s) committed', line)


class ApplyStepsTest(Base):
    """The steps of apply one by one, with git faked: the history of a candidate, a POC or a tool, a project made
    over its copy, the copies of worktrees and work clones, the branches."""

    def runner(self, **state):
        """An Apply on a minimal state, with the candidate of the step given by its path."""
        state = {'source': self.old, 'root_repo': False, 'repos': [], 'steps': [], 'worktrees': [], 'work': [],
                 'moved_from': [], **state}  # fmt: skip
        runner = wi.Apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state)
        runner.candidate = lambda item: {'path': item['path'], 'repo': item.get('repo', False)}
        return runner

    def head(self, source, sha=SHA):
        """A source whose HEAD git reads."""
        self.fake.refs[(source, 'HEAD^{commit}')] = sha

    def test_fetch_head_of_a_source(self):
        """The HEAD of a repository of the older workspace into a temporary one: none when its HEAD or an object of
        its history is missing, or the fetch fails; read with no lock and no fsmonitor."""
        runner, work, source = self.runner(), os.path.join(self.root, 'tmp', 'w'), os.path.join(self.old, 'r')
        os.makedirs(work)
        self.assertEqual(runner.fetch_head(work, source, 'r'), (None, wi.HEAD_MISSING.format(label='r')))
        self.head(source)
        missing = (None, 'r misses an object of its history (a missing object)')
        self.assertEqual(runner.fetch_head(work, source, 'r'), missing)
        self.fake.gits['rev-list --objects'] = (0, '')
        self.fake.gits['fetch'] = (128, '')
        self.assertEqual(runner.fetch_head(work, source, 'r'), (None, 'the HEAD of r could not be fetched: exit 128'))
        del self.fake.gits['fetch']
        self.assertEqual(runner.fetch_head(work, source, 'r'), (os.path.join(work, 'history'), None))
        fetch = [c for c in self.fake.calls if 'fetch' in c][-1]
        self.assertIn('--no-optional-locks', fetch)
        self.assertIn('core.fsmonitor=false', fetch)

    def test_ac6_repos_puts_the_pocs_and_tools_in_the_repositories_of_their_types(self):
        """AC-6: after the import's commit, a type with no repository (route custom, also a state of an older apply
        with no route recorded) gets one by scripts/custom-repos.sh apply custom/<type>; a type whose repository exists
        (route clone) gets one commit in its work clone, naming the /merge of the work; the state, the step done, is
        committed by path; a failure of either is reported with the step left to do; with no repository in custom/
        nothing runs."""
        dests = ['custom/pocs/alpha', 'custom/tools/beta']
        item = {'kind': 'repos', 'dests': dests, 'done': False, 'result': ''}
        runner = self.runner(steps=[item])
        self.assertEqual(
            wi.describe(item), f'the POCs and tools in the repositories of their types: {", ".join(dests)}'
        )
        self.assertIn('custom/ is no git repository', runner.step_repos(item))
        self.assertFalse([c for c in self.fake.calls if 'scripts/custom-repos.sh' in c])
        self.fake.toplevel = os.path.join(self.root, 'custom')
        self.fake.scripts['scripts/custom-repos.sh apply'] = (1, 'error: custom/.gitignore has changes not committed')
        with self.assertRaisesRegex(wi.StepFailed, 'custom-repos.sh apply failed: error: custom/.gitignore has'):
            runner.step_repos(item)
        self.fake.scripts['scripts/custom-repos.sh apply'] = (0, 'made custom/pocs')
        self.fake.commit_rc = 1
        with self.assertRaisesRegex(wi.StepFailed, 'the commit of the state in custom/ failed'):
            runner.step_repos(item)
        self.assertFalse(item['done'])
        self.fake.commit_rc = 0
        self.assertEqual(runner.step_repos(item), 'custom/pocs, custom/tools: the repository of its type, ignored by '
                                                  'custom/; nothing pushed')  # fmt: skip
        self.assertTrue(item['done'])
        apply = [c for c in self.fake.calls if 'scripts/custom-repos.sh' in c][-1]
        self.assertEqual(apply, ['bash', 'scripts/custom-repos.sh', 'apply', 'custom/pocs', 'custom/tools'])
        commit = [c for c in self.fake.calls if c[:1] == ['git'] and 'commit' in c][-1]
        self.assertEqual(commit[-2:], ['--', 'migrations/import-x.json'])
        # The repository of the tools existed: its item goes into the work clone, nothing more for custom-repos.sh.
        home = {'route': 'clone', 'work': '2026-12-01-import-old', 'branch': 'feat/import-old'}
        runner.state['homes'] = {'tools': home}
        runner.state['clone_files'] = {'tools': ['beta/run.sh', 'README.md']}
        self.fake.calls.clear()
        result = runner.step_repos(item)
        self.assertIn('.work/clones/2026-12-01-import-old/custom--tools: committed on feat/import-old', result)
        self.assertIn('it enters custom/tools by /merge of the work 2026-12-01-import-old', result)
        apply = [c for c in self.fake.calls if 'scripts/custom-repos.sh' in c][-1]
        self.assertEqual(apply, ['bash', 'scripts/custom-repos.sh', 'apply', 'custom/pocs'])
        clone = os.path.join(self.root, '.work', 'clones', '2026-12-01-import-old', 'custom--tools')
        self.assertTrue([c for c in self.fake.calls if c[:3] == ['git', '-C', clone] and 'commit' in c])

    def test_ac6_the_work_clone_of_a_type_takes_a_free_name_and_a_resume_reuses_it(self):
        """AC-6, route clone: the branch and work of an import are the first free ones (feat/import-<slug>, then -2...;
        taken: a clone in .work/clones/, a branch of the repository of the type), recorded before open runs; a resumed
        apply reuses exactly what is recorded, with --resume; a refused open names its error line."""
        old = os.path.join(os.path.dirname(self.old), 'older')
        os.makedirs(os.path.join(self.root, 'custom/pocs'))
        runner = self.runner(source=old, homes={'pocs': {'route': 'clone'}})
        day = wi.today()
        os.makedirs(os.path.join(self.root, '.work/clones', f'{day}-import-older', 'custom--pocs'))
        self.fake.gits['show-ref --verify'] = (
            lambda rest: (0, '') if rest[-1] == 'refs/heads/feat/import-older-2' else (1, ''),
        )
        self.assertEqual(runner.free_work('pocs'), {'work': f'{day}-import-older-3', 'branch': 'feat/import-older-3'})
        self.fake.scripts['scripts/aiwp-cmds.sh open'] = (1, 'attention: custom/pocs has no remote\nerror: refused x')
        with self.assertRaisesRegex(wi.StepFailed, 'could not be opened: error: refused x'):
            runner.open_clone('pocs')
        home = runner.state['homes']['pocs']
        self.assertEqual((home['work'], home['branch']), (f'{day}-import-older-3', 'feat/import-older-3'))
        saved = json.loads(Path(runner.path).read_text())['homes']['pocs']
        self.assertEqual(saved['branch'], 'feat/import-older-3')
        # The run stopped between the record and the end of open: the next one opens exactly that, with --resume.
        self.fake.scripts['scripts/aiwp-cmds.sh open'] = (0, 'path: x')
        os.makedirs(os.path.join(self.root, '.work/clones', f'{day}-import-older-3', 'custom--pocs'))
        self.fake.calls.clear()
        clone = runner.open_clone('pocs')
        self.assertTrue(clone.endswith(f'{day}-import-older-3/custom--pocs'))
        opened = [c for c in self.fake.calls if c[:3] == ['bash', 'scripts/aiwp-cmds.sh', 'open']]
        self.assertEqual(opened, [['bash', 'scripts/aiwp-cmds.sh', 'open', 'feat/import-older-3', 'custom/pocs',
                                   '--work', f'{day}-import-older-3', '--resume']])  # fmt: skip
        # BR-8: the record of the clone (read by the command, with --dry-run) names its branch: reused, no open.
        record = ['bash', 'scripts/aiwp-cmds.sh', '--dry-run', 'record', f'{day}-import-older-3/custom--pocs']
        self.assertIn(record, self.fake.calls)
        self.fake.scripts['scripts/aiwp-cmds.sh --dry-run'] = (0, 'branch=feat/import-older-3\nbase=developer\n')
        self.fake.calls.clear()
        self.assertEqual(runner.open_clone('pocs'), clone)
        self.assertEqual(self.fake.calls, [record])
        self.fake.scripts['scripts/aiwp-cmds.sh --dry-run'] = (0, 'branch=feat/other\nbase=developer\n')
        self.fake.calls.clear()
        runner.open_clone('pocs')
        self.assertEqual([c[2] for c in self.fake.calls], ['--dry-run', 'open'])

    def test_ac6_a_checkout_folder_made_after_the_plan_is_refused_in_the_clone_route(self):
        """AC-6, route clone: custom/<type>/<name> in the checkout that this import did not make stops the step,
        naming it; one keep_local made (recorded) does not."""
        runner = self.runner()
        os.makedirs(os.path.join(self.root, 'custom/pocs/acme-poc'))
        with self.assertRaisesRegex(wi.StepFailed, 'custom/pocs/acme-poc exists in the checkout of custom/pocs'):
            runner.checkout_free('poc', 'acme-poc', '.work/clones/w/custom--pocs')
        runner.state['local_dirs'] = ['custom/pocs/acme-poc']
        runner.checkout_free('poc', 'acme-poc', '.work/clones/w/custom--pocs')
        # The folder a stopped apply left in the work clone: both steps name it, not the checkout's.
        clone = os.path.join(self.root, '.work/clones/w/custom--pocs')
        dest = os.path.join(clone, 'acme-poc')
        os.makedirs(dest)
        runner.home = lambda take, name: (clone, name, dest, 'clone')
        item = {'path': 'lab/acme-poc', 'dest': 'custom/pocs/acme-poc', 'take': 'poc'}
        for step in (runner.step_subtree, runner.step_files):
            with self.assertRaisesRegex(wi.StepFailed, '^.work/clones/w/custom--pocs/acme-poc exists already'):
                step(item)

    def test_ac6_the_plan_and_applied_say_the_route_of_each_type(self):
        """BR-8: the plan's history cell and the Applied line name the custom layer's repository or the work clone
        of the type; apply refuses a plan written for another route than the type has now."""
        files = {'how': 'files', 'why': 'w'}
        self.assertIn("in the import's commit of custom/", wi.history_text(files))
        self.assertIn('in the commit of the work clone of `custom/pocs`', wi.history_text(files, 'clone', 'pocs'))
        subtree = {'how': 'subtree', 'commits': 2}
        self.assertIn("of the custom layer's repository", wi.history_text(subtree))
        self.assertIn('of the work clone of `custom/tools`', wi.history_text(subtree, 'clone', 'tools'))
        done = {'dest': 'custom/pocs/a', 'kind': 'poc', 'history': 'files', 'why': 'w', 'route': 'clone'}
        self.assertIn('in the commit of the work clone of `custom/pocs`', wi.applied_line(self.old, 'a', done))
        done['route'] = 'custom'
        self.assertIn("in the import's commit of custom/", wi.applied_line(self.old, 'a', done))
        step = {'kind': 'files', 'path': 'a', 'dest': 'custom/pocs/a', 'take': 'poc', 'done': False, 'result': ''}
        state = {'source': self.old, 'questions': [], 'steps': [step], 'places': {}, 'plan_routes': {'pocs': 'custom'}}
        state['plan_key'] = wi.answers_key(state)
        os.makedirs(os.path.join(self.root, 'custom/pocs'))
        self.fake.toplevel = os.path.join(self.root, 'custom/pocs')
        with self.assertRaisesRegex(wi.Refused, 'the plan is out of date: custom/pocs is a repository now'):
            wi.cmd_apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state, True)

    def test_plan_steps_end_with_the_repositories_of_pocs_and_tools(self):
        """The step repos comes last, with every POC and tool taken, and only when there is one."""
        history = {name: {'how': 'files', 'why': 'w'} for name in 'abc'}
        taken = {'a': ('tool', 'custom/tools/a'), 'b': ('poc', 'custom/pocs/b'), 'c': ('project', 'projects/c')}
        model = {'projects': [], 'copies': [], 'branches': [], 'history': history, 'backlog': [], 'pending': [],
                 'taken': taken}  # fmt: skip
        steps = wi.plan_steps(model)
        self.assertEqual(steps[-1]['kind'], 'repos')
        self.assertEqual(steps[-1]['dests'], ['custom/pocs/b', 'custom/tools/a'])
        model['taken'] = {'c': ('project', 'projects/c')}
        self.assertNotIn('repos', [s['kind'] for s in wi.plan_steps(model)])

    def test_split_of_a_folder(self):
        """A folder's history split in a temporary clone: none with why when the older workspace's repository cannot
        be fetched, git subtree is missing or gives nothing; else its commits and findings, whole."""
        runner = self.runner()
        runner.root_history = (None, 'no history')
        self.assertEqual(runner.split('ops/deploy'), (None, None, [], 'no history'))
        repo = os.path.join(self.root, 'tmp', 'h')
        runner.root_history = (repo, None)
        self.fake.gits['subtree'] = (1, "git: 'subtree' is not a git command")
        self.assertEqual(runner.split('ops/deploy')[3], 'git subtree is not available on this machine')
        self.fake.gits['subtree'] = (1, 'fatal: no new revisions')
        why = runner.split('ops/deploy')[3]
        self.assertEqual(why, 'git subtree split gave no history of it: fatal: no new revisions')
        self.fake.gits['subtree'] = (0, f'{OTHER}\n')
        self.fake.gits['rev-list --count'] = (0, '3\n')
        self.fake.gits['rev-parse --verify'] = (0, f'{OTHER}\n')
        self.fake.gits['log'] = (0, f'\x01{OTHER}\n\nops/deploy/.env\0')
        (got, ref), count, findings, why = runner.split('ops/deploy')
        self.assertEqual((got, count, why), (repo, 3, None))
        self.assertTrue(ref.startswith('refs/split/'))
        self.assertEqual(findings, [{'file': 'ops/deploy/.env', 'commit': OTHER[:12], 'rule': 'a .env file'}])
        self.assertTrue(os.path.isdir(os.path.join(repo, 'ops/deploy')))
        self.fake.gits['log'] = (128, '')
        with self.assertRaisesRegex(wi.StepFailed, 'could not be read'):
            runner.split('ops/deploy')

    def subtree_item(self):
        """A POC whose source is a repository of its own, with its HEAD whole."""
        source = os.path.join(self.old, 'lab/acme-poc')
        self.write(source, 'probe.py', 'print(1)')
        self.head(source)
        self.fake.gits['rev-list --objects'] = (0, '')
        self.fake.gits['rev-list --count'] = (0, '2\n')
        self.fake.gits['rev-parse --verify'] = (0, f'{SHA}\n')
        return {'kind': 'subtree', 'path': 'lab/acme-poc', 'dest': 'custom/pocs/acme-poc', 'take': 'poc', 'repo': True}

    def test_the_history_of_a_poc_into_custom(self):
        """git subtree add under its folder; with findings, the local ref refs/imports/poc/<name> instead; its files
        alone when custom/ is no repository, git subtree is missing or the HEAD cannot be fetched; refused when its
        folder exists, custom/ ignores it, or custom/ has changes."""
        item, runner = self.subtree_item(), self.runner()
        self.assertIn('custom/ is no git repository', runner.step_subtree(item))
        self.fake.toplevel = os.path.join(self.root, 'custom')
        self.fake.gits['subtree'] = (0, '')
        self.assertEqual(runner.step_subtree(item), '2 commit(s) into custom/pocs/acme-poc')
        self.assertEqual(runner.state['brought']['lab/acme-poc']['history'], 'subtree')
        self.fake.gits['subtree'] = (1, "git: 'subtree' is not a git command")
        self.assertIn('git subtree is not available', runner.step_subtree(item))
        self.fake.gits['subtree'] = (1, 'Working tree has modifications.  Cannot add.')
        with self.assertRaisesRegex(wi.StepFailed, 'uncommitted changes'):
            runner.step_subtree(item)
        self.fake.gits['subtree'] = (1, '')
        with self.assertRaisesRegex(wi.StepFailed, 'git subtree add failed: exit 1'):
            runner.step_subtree(item)
        self.fake.gits['log'] = (0, f'\x01{SHA}\n\nid_rsa\0')
        self.assertIn('on the local ref refs/imports/poc/acme-poc/HEAD of custom/', runner.step_subtree(item))
        done = runner.state['brought']['lab/acme-poc']
        self.assertEqual((done['history'], done['ref']), ('ref', 'refs/imports/poc/acme-poc/HEAD'))
        fetch = [c for c in self.fake.calls if 'fetch' in c and c[2].endswith('custom')][-1]
        self.assertEqual(fetch[-1], '+refs/heads/import:refs/imports/poc/acme-poc/HEAD')
        self.assertIn('no branch push carries that ref', wi.applied_line(self.old, 'lab/acme-poc', done))
        del self.fake.refs[(os.path.join(self.old, 'lab/acme-poc'), 'HEAD^{commit}')]
        self.assertIn('its files only: the HEAD of its repository has no commit', runner.step_subtree(item))
        self.fake.gits['check-ignore'] = (0, '')
        with self.assertRaisesRegex(wi.StepFailed, 'ignored by the repository it goes into'):
            runner.step_subtree(item)
        del self.fake.gits['check-ignore']
        os.makedirs(os.path.join(self.root, item['dest']))
        with self.assertRaisesRegex(wi.StepFailed, 'exists already'):
            runner.step_subtree(item)
        self.fake.gits['log'] = (0, 'chore(pocs): import acme-poc with its history\n')
        self.assertIn('was already added', runner.step_subtree(item))

    def test_the_files_of_a_poc_over_its_history(self):
        """Its folder copied whole over the files git checked out (but its .git), the selection staged, the rest
        listed in custom/'s .git/info/exclude, its row in the index; refused when it exists with no history."""
        item = self.subtree_item()
        self.write(self.old, 'lab/acme-poc/.env', 'TOKEN=x')
        self.write(self.old, 'lab/acme-poc/.git/HEAD', 'ref: refs/heads/main')
        runner = self.runner()
        runner.record('lab/acme-poc', history='subtree', commits=2)
        custom = os.path.join(self.root, 'custom')
        self.fake.toplevel = custom
        self.fake.gits['rev-parse --absolute-git-dir'] = (0, os.path.join(custom, '.git') + '\n')

        def listing(rest):
            """What git lists: in custom/, the .env untracked and a file its history has and the copy has not; in the
            source, probe.py tracked."""
            if self.fake.where != custom:
                return 0, '' if '-o' in rest else 'probe.py\0'
            return 0, 'pocs/acme-poc/.env\0' if '-o' in rest else 'pocs/acme-poc/gone.py\0'

        self.fake.gits['ls-files'] = (listing, None)
        self.fake.gits['diff --name-only'] = (0, 'pocs/acme-poc/gone.py\0')
        self.write(self.root, 'custom/pocs/acme-poc/checked-out.py', 'x')
        self.assertEqual(runner.step_files(item), 'copied whole into custom/pocs/acme-poc; 1 file(s) to commit')
        dest = Path(self.root, 'custom/pocs/acme-poc')
        self.assertEqual(sorted(p.name for p in dest.iterdir()), ['.env', 'probe.py'])
        self.assertIn('/pocs/acme-poc/.env', Path(custom, '.git/info/exclude').read_text())
        self.assertEqual(runner.state['custom_files'], ['pocs/acme-poc/probe.py', 'pocs/acme-poc/gone.py'])
        self.assertIn('| acme-poc | poc | |', Path(self.root, 'custom/pocs/README.md').read_text())
        done = runner.state['brought']['lab/acme-poc']
        self.assertEqual((done['history'], done['files'], done['modified']), ('subtree', 1, ['pocs/acme-poc/gone.py']))
        runner.state['brought'] = {}
        with self.assertRaisesRegex(wi.StepFailed, 'exists already'):
            runner.step_files(item)

    def test_a_project_over_its_copy_with_its_split_history(self):
        """The folder copied whole, a new repository over it: the split history fetched as main, its index read, the
        selection and the deletions committed; its findings recorded; a failure removes the copy."""
        self.write(self.old, 'ops/deploy/deploy.sh', 'echo')
        self.write(self.old, 'ops/deploy/.env', 'TOKEN=x')
        item = {'kind': 'project', 'path': 'ops/deploy', 'dest': 'projects/deploy', 'how': 'split', 'why': None}
        runner = self.runner()
        repo = os.path.join(self.root, 'tmp', 'h')
        finding = {'file': 'a.sh', 'commit': SHA[:12], 'rule': 'r'}
        runner.split = lambda rel: ((repo, 'refs/split/x'), 3, [finding], None)
        dest = os.path.join(self.root, 'projects/deploy')
        self.fake.gits['rev-parse --absolute-git-dir'] = (0, os.path.join(dest, '.git') + '\n')
        self.fake.gits['ls-files'] = (lambda rest: (0, '.env\0' if '-o' in rest else 'old.sh\0'), None)
        self.fake.gits['diff --cached'] = (1, '')
        result = runner.step_project(item)
        self.assertEqual(result, 'projects/deploy: copied whole; 3 commit(s) split, and one commit beyond them; 1 '
                                 'finding(s) in its history, named in its pending-work request')  # fmt: skip
        commit = [c for c in self.fake.calls if 'commit' in c][-1]
        self.assertIn('--no-verify', commit)
        added = [c for c in self.fake.calls if 'add' in c][-1]
        self.assertIn('--pathspec-from-file=-', added)
        done = runner.state['brought']['ops/deploy']
        self.assertEqual((done['history'], done['commits'], done['committed']), ('split', 3, True))
        self.assertEqual(done['left']['env'], {'count': 1, 'names': ['.env']})
        self.assertIn('/.env', Path(dest, '.git/info/exclude').read_text())
        runner.step_pending({'dest': 'deploy'})
        text = Path(self.root, wi.REQUESTS_TO_DO, f'{wi.today()}-deploy-pending-work.md').read_text()
        self.assertIn('Its history holds 1 finding(s) of the secret scan (gitleaks, values never shown): `a.sh`', text)
        with self.assertRaisesRegex(wi.StepFailed, 'exists already'):
            runner.step_project(item)
        shutil.rmtree(dest)
        self.fake.gits['diff --cached'] = (0, '')
        runner.split = lambda rel: (None, None, [], 'no history')
        self.assertIn('no file to commit (no history)', runner.step_project(item))
        shutil.rmtree(dest)
        self.fake.gits['init'] = (128, 'fatal: cannot init')
        with self.assertRaisesRegex(wi.StepFailed, 'git init failed'):
            runner.step_project(item)
        self.assertFalse(os.path.exists(dest))

    def test_a_candidate_with_nothing_left_has_no_pending_request(self):
        """Its request only when something stays uncommitted or changed, or its history has findings."""
        runner = self.runner(brought={'ops/x': {'dest': 'projects/x', 'left': {}, 'findings': [], 'modified': []}})
        self.assertEqual(runner.step_pending({'dest': 'x'}), 'nothing to review: every file of the copy is committed')
        done = runner.state['brought']['ops/x']
        left = {'env': {'count': 1, 'names': ['.env']}}
        done.update(modified=['a.py'], exclude='projects/x/.git/info/exclude', left=left)
        runner.step_pending({'dest': 'x'})
        text = Path(self.root, wi.REQUESTS_TO_DO, f'{wi.today()}-x-pending-work.md').read_text()
        self.assertIn('Changed and not committed (its history has another version): `a.py`', text)
        self.assertIn('listed in `projects/x/.git/info/exclude` (local files, never shown): 1 .env file(s)', text)

    def test_the_copy_of_a_worktree_and_of_a_work_clone(self):
        """A worktree copied and pointed at the copy of its repository (git worktree repair there); one its repository
        has no entry for is copied, not repaired; a work clone stands alone; a destination taken is refused; a copy
        made is not made again."""
        wt, clone = os.path.join(self.old, 'worktrees/wt'), os.path.join(self.old, 'tmp/work/x/api')
        self.write(wt, 'draft.txt', 'd')
        self.write(wt, '.git', 'gitdir: /old/place/.git/worktrees/wt\n')
        self.write(clone, '.git/hooks/pre-push', '#!/bin/sh\n')
        self.write(clone, 'scratch.txt', 's')
        into = os.path.join(self.root, 'projects/api')
        os.makedirs(os.path.join(into, '.git/worktrees/wt'))
        runner = self.runner()
        item = {'kind': 'work', 'what': 'worktree', 'source': wt, 'dest': 'api', 'into': 'projects/api',
                'at': 'projects/.imported/api/wt', 'admin': 'wt'}  # fmt: skip
        self.assertIn('worktree copied whole (2 entries), its pointers repaired', runner.step_work(item))
        at = os.path.join(self.root, 'projects/.imported/api/wt')
        self.assertEqual(Path(at, '.git').read_text(), f'gitdir: {into}/.git/worktrees/wt\n')
        self.assertEqual(Path(into, '.git/worktrees/wt/gitdir').read_text(), f'{at}/.git\n')
        self.assertIn(['git', '-C', into, 'worktree', 'repair', at], self.fake.calls)
        self.assertEqual(Path(wt, '.git').read_text(), 'gitdir: /old/place/.git/worktrees/wt\n')
        self.assertIn('was already copied', runner.step_work(item))
        other = {**item, 'at': 'projects/.imported/api/wt-2', 'admin': None}
        self.assertIn('its pointers not repaired: its repository has no entry for it', runner.step_work(other))
        work = {'kind': 'work', 'what': 'work clone', 'source': clone, 'dest': 'api', 'repo': 'projects/api',
                'at': 'projects/.imported/api/api'}  # fmt: skip
        self.assertIn('work clone copied whole', runner.step_work(work))
        self.assertIn('1 hook(s) disabled', runner.state['copied']['projects/.imported/api/api'] and
                      runner.facts_text({}, runner.state['copied']['projects/.imported/api/api']))  # fmt: skip
        self.write(self.root, 'projects/.imported/api/taken/x', 'x')
        with self.assertRaisesRegex(wi.StepFailed, 'exists already'):
            runner.step_work({**work, 'at': 'projects/.imported/api/taken'})
        self.assertNotIn('projects/.imported/api/api`: the hooks', '\n'.join(runner.copy_lines('api')))
        runner.state['work'] = [work]
        lines = '\n'.join(runner.copy_lines('api'))
        self.assertIn('`projects/.imported/api/api`: the hooks `pre-push`, moved to `.git/hooks.disabled-by-import/`',
                      lines)  # fmt: skip

    def test_a_branch_from_a_copy(self):
        """A branch of a work clone's copy fetched, a detached worktree head made a branch (by update-ref, or fetched
        through a temporary ref of a copy); one there already is done or refused; a missing object is no failure."""
        dest = os.path.join(self.root, 'projects/api')
        runner = self.runner()
        item = {'kind': 'branch', 'dest': 'api', 'branch': 'fix/x', 'ref': 'refs/heads/fix/x', 'sha': SHA,
                'copy': 'projects/.imported/api/api', 'source': '/old/x'}  # fmt: skip
        self.assertEqual(runner.step_branch(item), 'fix/x in projects/api')
        self.fake.refs[(dest, 'refs/heads/fix/x')] = SHA
        self.assertIn('was already in', runner.step_branch(item))
        self.fake.refs[(dest, 'refs/heads/fix/x')] = OTHER
        with self.assertRaisesRegex(wi.StepFailed, 'has a branch fix/x already, at another commit'):
            runner.step_branch(item)
        del self.fake.refs[(dest, 'refs/heads/fix/x')]
        detached = {**item, 'branch': 'import/wt', 'ref': SHA}
        self.assertEqual(runner.step_branch(detached), 'import/wt in projects/api')
        updates = [c for c in self.fake.calls if 'update-ref' in c]
        self.assertTrue(updates[-2][-2].startswith('refs/import-fetch/') and updates[-1][-2] == '-d')
        self.fake.gits['fetch'] = (128, 'fatal: bad object')
        self.fake.gits['rev-list --objects'] = (128, '')
        self.assertIn('not brought:', runner.step_branch(item))
        self.assertIn('misses an object', item['missing'])
        self.fake.gits['rev-list --objects'] = (0, '')
        with self.assertRaisesRegex(wi.StepFailed, 'git fetch failed in projects/api: fatal: bad object'):
            runner.step_branch(item)
        self.fake.gits['update-ref'] = (128, '')
        with self.assertRaisesRegex(wi.StepFailed, 'git update-ref failed'):
            runner.step_branch({**item, 'copy': None})
        self.fake.gits['rev-list --objects'] = (128, '')
        self.assertIn('not brought:', runner.step_branch(detached))

    def test_every_ref_of_a_poc_repository_into_custom(self):
        """Its git folder copied whole as a bare repository (stand alone), a ref per stash entry and detached worktree
        head made there, every ref fetched under refs/imports/<kind>/<name>/ of custom/; one by one when a ref is on
        a missing object, that one named; custom/ no repository: the refs stay in the copy."""
        source = os.path.join(self.old, 'lab/acme-poc')
        self.write(source, '.git/HEAD', 'ref: refs/heads/main\n')
        self.write(source, '.git/config', '[core]\n')
        self.write(source, '.git/hooks/pre-commit', '#!/bin/sh\n')
        self.write(source, '.git/worktrees/spike/HEAD', SHA + '\n')
        self.write(source, '.git/worktrees/spike/gitdir', '/old/spike/.git\n')
        self.write(source, '.git/worktrees/onbranch/HEAD', 'ref: refs/heads/feat\n')
        item = {'kind': 'refs', 'path': 'lab/acme-poc', 'dest': 'custom/pocs/acme-poc', 'take': 'poc', 'repo': True,
                'at': 'projects/.imported/.custom/pocs/acme-poc.git', 'ns': 'refs/imports/poc/acme-poc'}  # fmt: skip
        runner = self.runner()
        at = os.path.join(self.root, item['at'])
        self.fake.refs[(at, 'refs/stash')] = SHA
        self.fake.gits['log -g'] = (0, f'{SHA}\n{OTHER}\n')
        self.assertEqual(runner.step_refs(item), 'custom/ is no git repository: every ref stays in '
                                                 'projects/.imported/.custom/pocs/acme-poc.git')  # fmt: skip
        self.assertTrue(Path(at, 'hooks.disabled-by-import/pre-commit').is_file())
        updates = [c[-2:] for c in self.fake.calls if 'update-ref' in c]
        self.assertEqual(updates, [['refs/stashes/0', SHA], ['refs/stashes/1', OTHER],
                                   ['refs/worktree-heads/spike', SHA]])  # fmt: skip
        self.assertIn(['git', '-C', at, 'config', '--file', os.path.join(at, 'config'), 'core.bare', 'true'],
                      self.fake.calls)  # fmt: skip
        custom = os.path.join(self.root, 'custom')
        self.fake.toplevel = custom
        listed = (
            'refs/imports/poc/acme-poc/HEAD\nrefs/imports/poc/acme-poc/heads/main\nrefs/imports/poc/acme-poc/tags/v1\n'
        )
        self.fake.gits['for-each-ref'] = (lambda rest: (0, listed if self.fake.where == custom else
                                                        'refs/heads/main\0\nrefs/heads/lost\0\n'), None)  # fmt: skip
        result = runner.step_refs(item)
        self.assertEqual(result, '2 ref(s) under refs/imports/poc/acme-poc/ of custom/; its git folder copied whole '
                                 'to projects/.imported/.custom/pocs/acme-poc.git')  # fmt: skip
        fetch = [c for c in self.fake.calls if 'fetch' in c][-1]
        self.assertEqual(fetch[-2:], [at, '+refs/*:refs/imports/poc/acme-poc/*'])

        def fetch_one(rest):
            """The whole fetch fails on a missing object; then each ref but the lost one comes."""
            return (1, '') if rest[-1].startswith('+refs/*') or 'lost' in rest[-1] else (0, '')

        self.fake.gits['fetch'] = (fetch_one, None)
        self.assertIn('1 not fetched (a missing object), kept in the copy', runner.step_refs(item))
        done = runner.state['brought']['lab/acme-poc']
        self.assertEqual(done['refs_failed'], ['refs/heads/lost'])
        line = wi.applied_line(self.old, 'lab/acme-poc', {**done, 'dest': 'custom/pocs/acme-poc', 'history': 'files'})
        self.assertIn('every other ref of its repository: 2 on local refs under `refs/imports/poc/acme-poc/`', line)
        self.assertIn('1 not fetched for a missing object: `refs/heads/lost`', line)
        shutil.rmtree(os.path.join(source, '.git'))
        self.write(source, '.git', 'gitdir: elsewhere\n')
        self.assertEqual(runner.step_refs(item), 'its .git is no folder: nothing copied, its history only')

    def test_the_branches_of_a_work_clone_of_a_poc_into_custom(self):
        """A work clone of a POC: its branches not in the POC's repository fetched from its copy to
        <ns>/heads/<branch> (<ns>/HEAD) of custom/, one that fails named; custom/ no repository: they stay in the
        copy; recorded with the candidate for the section Applied."""
        item = {'what': 'work clone', 'source': os.path.join(self.old, 'tmp/acme-poc-clone'), 'of': 'lab/acme-poc',
                'at': 'projects/.imported/.custom/pocs/acme-poc/acme-poc-clone',
                'ns': 'refs/imports/poc/acme-poc/clones/acme-poc-clone',
                'refs': ['refs/heads/feat/local', 'HEAD']}  # fmt: skip
        runner = self.runner()
        self.assertEqual(runner.clone_refs(item), '; custom/ is no git repository: its branches stay in the copy')
        custom = os.path.join(self.root, 'custom')
        self.fake.toplevel = custom
        self.assertEqual(
            runner.clone_refs(item),
            '; 2 ref(s) of it under refs/imports/poc/acme-poc/clones/acme-poc-clone/ of custom/',
        )
        fetches = [c[-1] for c in self.fake.calls if 'fetch' in c][-2:]
        ns = 'refs/imports/poc/acme-poc/clones/acme-poc-clone'
        self.assertEqual(fetches, [f'+refs/heads/feat/local:{ns}/heads/feat/local', f'+HEAD:{ns}/HEAD'])
        self.fake.gits['fetch'] = (lambda rest: (1, '') if rest[-1].startswith('+HEAD') else (0, ''), None)
        self.assertIn(', 1 not fetched (a missing object), kept in the copy', runner.clone_refs(item))
        done = runner.state['brought']['lab/acme-poc']
        line = wi.applied_line(self.old, 'lab/acme-poc', {**done, 'dest': 'custom/pocs/acme-poc', 'history': 'files'})
        self.assertIn('its work clone `' + item['source'] + '` copied whole to `' + item['at'] + '`, its branches not '
                      'in its repository (`refs/heads/feat/local`) on local refs under `' + item['ns'] + '/` of '
                      'custom/, 1 not fetched for a missing object', line)  # fmt: skip

    def test_a_name_given_to_a_destination(self):
        """--name: only on a candidate answered poc, tool or project (a repository taken as a project: its P
        question), a kebab-case name (a project: a path), never one taken."""
        self.write(self.old, 'ops/a/main.py', 'x')
        self.write(self.old, 'ops/b/main.py', 'x')
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        ids = self.ids('C')
        a, b = ids['ops/a'], ids['ops/b']
        for args, said in (
            ((a, 'leave', '--name', 'x'), '--name goes with poc, tool or project, not leave'),
            ((a, 'tool', '--name', 'a/b'), 'a/b is no kebab-case name'),
        ):
            code, out = self.main('answer', *args)
            self.assertNotEqual(code, 0, args)
            self.assertIn(said, out, args)
        os.makedirs(os.path.join(self.root, 'custom/tools/observability'))
        code, out = self.main('answer', a, 'tool', '--name', 'observability')
        self.assertIn('custom/tools/observability is taken: choose another --name', out)
        self.answer(a, 'project', '--name', 'billing/a')
        code, out = self.main('answer', b, 'project', '--name', 'billing/a')
        self.assertIn('projects/billing/a is taken', out)
        os.makedirs(os.path.join(self.root, 'projects/b'))
        self.answer(b, 'project')
        state = self.state()
        notes = {}
        taken = wi.taken_candidates(self.root, state, set(), notes)
        self.assertEqual(taken['ops/a'], ('project', 'projects/billing/a'))
        self.assertEqual(taken['ops/b'], ('project', 'projects/b-2'))
        self.assertIn(f'another name: answer {b} project --name <kebab-case name>', notes['ops/b'])
        os.makedirs(os.path.join(self.root, 'projects/billing/a'))
        with self.assertRaisesRegex(wi.Refused, f'projects/billing/a, the name {a} was given, is taken'):
            wi.taken_candidates(self.root, state, set())
        loose = wi.taken_candidates(self.root, state, set(), strict=False)
        self.assertNotEqual(loose['ops/a'], ('project', 'projects/billing/a'))


@unittest.skipUnless(shutil.which('git'), 'needs git')
class GitFolderTest(Base):
    """BR-8d, BR-11, W-3, W-5, W-8: the git folders of a copy, with real git: links kept as links, the git folders of
    submodules and bare repositories read and disabled, the .git files of a copy contained, the secret files of a
    nested repository excluded, and the net that fails a step."""

    def setUp(self):
        """Real git, with no configuration of the machine."""
        super().setUp()
        for patcher in (
            mock.patch.object(wi.subprocess, 'run', REAL_RUN),
            mock.patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1'}),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def git(self, *args):
        """Runs real git, asserting success."""
        REAL_RUN(['git', *args], check=True, capture_output=True)

    def runner(self):
        """An Apply on a minimal state."""
        state = {'source': self.old, 'root_repo': False, 'repos': [], 'steps': [], 'work': [], 'moved_from': []}
        return wi.Apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state)

    def test_copy_tree_keeps_every_link_as_a_link(self):
        """W-8: a .git that is a link, the links inside a git folder (a hooks folder, a config file) and those of the
        working tree are copied as links, never followed, one that resolves nowhere or loops too; the scan lists
        every one of them with its target as written. The net names a .git link that still names the older
        workspace."""
        source, store = os.path.join(self.old, 'app'), os.path.join(self.old, 'store/app.git')
        self.write(store, 'HEAD', 'ref: refs/heads/main\n')
        self.write(self.old, 'shared/hooks/pre-commit', '#!/bin/sh\n')
        os.symlink(os.path.join(self.old, 'shared/hooks'), os.path.join(store, 'hooks'))
        os.symlink('/no/such/target', os.path.join(store, 'gone'))
        os.symlink('..', os.path.join(store, 'loop'))
        self.write(source, 'bin/run.sh', 'echo')
        os.symlink('bin/run.sh', os.path.join(source, 'run'))
        os.symlink(store, os.path.join(source, '.git'))
        dest = os.path.join(self.root, 'projects/app')
        made = wi.copy_tree(source, dest)
        self.assertEqual(os.readlink(os.path.join(dest, '.git')), store)
        self.assertEqual(os.readlink(os.path.join(dest, 'run')), 'bin/run.sh')
        self.assertEqual((made['unread'], made['special'], made['entries']), ([], [], 3))
        found = [(os.path.join(dest, '.git'), 'a .git link that resolves outside this workspace')]
        self.assertEqual(wi.uncontained(self.root, dest), found)
        hooks = os.path.join(self.old, 'shared/hooks')
        self.assertEqual(sorted(wi.scan_links(self.old)), sorted([
            ['app/.git', store], ['app/run', 'bin/run.sh'], ['store/app.git/hooks', hooks],
            ['store/app.git/gone', '/no/such/target'], ['store/app.git/loop', '..']]))  # fmt: skip
        self.assertEqual(wi.runs_commands(store)['hooks'], ['pre-commit'])

    def test_a_bare_repository_inside_a_copy_is_disarmed_and_checked(self):
        """W-3: a bare repository inside a copied folder (a HEAD, a config and an objects folder, no .git name) has
        its hooks and settings that run a command set aside like a .git folder's, and the net checks it."""
        source = os.path.join(self.old, 'apps')
        bare = os.path.join(source, 'store/acme.git')
        self.git('init', '-q', '--bare', bare)
        self.write(bare, 'hooks/pre-push', '#!/bin/sh\n')
        self.git('config', '--file', os.path.join(bare, 'config'), 'core.fsmonitor', 'secret-looking-text')
        self.write(source, 'run.py', 'print(1)\n')
        self.assertTrue(wi.bare_git(bare))
        self.assertFalse(wi.bare_git(source))
        dest = os.path.join(self.root, 'projects/apps')
        wi.copy_tree(source, dest)
        found = sorted((os.path.relpath(p, dest), why) for p, why in wi.uncontained(self.root, dest))
        self.assertEqual(found, [('store/acme.git/config', 'a setting that runs a command'),
                                 ('store/acme.git/hooks', 'an active hooks folder')])  # fmt: skip
        facts = wi.blank_facts()
        self.runner().contain(dest, source, facts)
        self.assertTrue(Path(dest, 'store/acme.git/hooks.disabled-by-import/pre-push').is_file())
        self.assertEqual(facts['hooks'], ['store/acme.git/hooks/pre-push'])
        self.assertEqual(facts['settings'], ['core.fsmonitor (store/acme.git/config)'])
        self.assertEqual(wi.uncontained(self.root, dest), [])
        self.assertTrue(Path(bare, 'hooks/pre-push').is_file())

    def test_every_repository_of_a_copy_gets_its_secret_files_excluded(self):
        """W-5: a repository inside a copied folder (a nested one) gets its untracked .env and key files listed in
        its own .git/info/exclude, named by their path from the copy, and those it tracks named; the source is
        unchanged."""
        source = os.path.join(self.old, 'apps')
        inner = os.path.join(source, 'inner')
        self.git('init', '-q', inner)
        self.write(source, 'inner/certs/server.key', 'x')
        self.git('-C', inner, 'add', 'certs/server.key')
        self.git('-C', inner, '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-q', '-m', 'key')
        self.write(source, 'inner/.env', 'x')
        self.write(source, 'inner/notes.txt', 'x')
        self.write(source, 'run.py', 'print(1)\n')
        dest = os.path.join(self.root, 'projects/apps')
        wi.copy_tree(source, dest)
        facts = wi.blank_facts()
        self.runner().contain(dest, source, facts)
        self.assertEqual(facts['excluded'], ['inner/.env'])
        # A key file its source already tracked stays tracked, and is named.
        self.assertEqual(facts['tracked'], ['inner/certs/server.key'])
        self.assertIn('/.env\n', Path(dest, 'inner/.git/info/exclude').read_text())
        self.assertFalse(Path(source, 'inner/.git/info/exclude').exists() and '/.env' in Path(
            source, 'inner/.git/info/exclude').read_text())  # fmt: skip

    def test_the_git_folders_of_submodules_are_read_and_disabled(self):
        """modules/<name>, at any depth (a name with a slash, a submodule of a submodule): their hooks and settings
        that run a command named by the scan and disabled in the copy, as the top one's."""
        source = os.path.join(self.old, 'acme')
        self.git('init', '-q', source)
        for rel in ('modules/libs/a', 'modules/libs/a/modules/b'):
            git_dir = os.path.join(source, '.git', rel)
            self.git('init', '-q', '--bare', git_dir)
            self.write(git_dir, 'hooks/post-checkout', '#!/bin/sh\n')
        self.git('config', '--file', os.path.join(source, '.git/modules/libs/a/config'), 'core.hooksPath', '/x')
        self.assertEqual([rel for rel, _ in wi.git_dirs(os.path.join(source, '.git'))],
                         ['', 'modules/libs/a', 'modules/libs/a/modules/b'])  # fmt: skip
        facts = wi.runs_commands(os.path.join(source, '.git'))
        self.assertEqual(facts['hooks'], ['modules/libs/a/hooks/post-checkout',
                                          'modules/libs/a/modules/b/hooks/post-checkout'])  # fmt: skip
        self.assertEqual(facts['settings'], ['core.hookspath'])
        dest = os.path.join(self.root, 'projects/acme')
        wi.copy_tree(source, dest)
        self.assertNotEqual(wi.uncontained(self.root, dest), [])
        done = self.runner().standalone(dest, source, 'projects/acme')
        self.assertEqual(done['hooks'], facts['hooks'])
        self.assertEqual(done['settings'], ['core.hookspath (.git/modules/libs/a/config)'])
        self.assertTrue(Path(dest, '.git/modules/libs/a/modules/b/hooks.disabled-by-import/post-checkout').is_file())
        self.assertEqual(wi.uncontained(self.root, dest), [])
        self.assertTrue(Path(source, '.git/modules/libs/a/hooks/post-checkout').is_file())

    def test_the_git_files_of_a_copy_are_contained(self):
        """In a copy: a gitdir in this workspace kept; an absolute one into the copied folder pointed at its copy; a
        git folder outside it made the copy's own .git (its core.worktree moved aside, its hooks disabled); a
        worktree entry of a repository outside it moved aside; a gone one left as it is. The source is unchanged."""
        source = os.path.join(self.old, 'apps')
        self.git('init', '-q', os.path.join(source, 'mono'))
        self.write(source, 'mono/kept/.git', 'gitdir: ../.git\n')
        self.git('init', '-q', '--bare', os.path.join(source, 'store/inner.git'))
        self.write(source, 'inner/.git', f'gitdir: {source}/store/inner.git\n')
        outer = os.path.join(self.old, 'elsewhere/outer.git')
        self.git('init', '-q', '--bare', outer)
        self.git('config', '--file', os.path.join(outer, 'config'), 'core.worktree', '../../apps/outer')
        self.write(outer, 'hooks/pre-commit', '#!/bin/sh\n')
        self.write(source, 'outer/.git', f'gitdir: {outer}\n')
        admin = os.path.join(self.old, 'main/.git/worktrees/wt')
        self.write(admin, 'commondir', '../..\n')
        self.write(admin, 'HEAD', 'ref: refs/heads/main\n')
        self.write(source, 'wt/.git', f'gitdir: {admin}\n')
        self.write(source, 'gone/.git', 'gitdir: /no/such/place/.git/worktrees/gone\n')
        dest = os.path.join(self.root, 'projects/apps')
        wi.copy_tree(source, dest)
        self.assertEqual(sorted(p for p, _ in wi.uncontained(self.root, dest)),
                         sorted(os.path.join(dest, r, '.git') for r in ('inner', 'outer', 'wt')))  # fmt: skip
        facts = wi.blank_facts()
        self.runner().contain(dest, source, facts)
        self.assertEqual(Path(dest, 'mono/kept/.git').read_text(), 'gitdir: ../.git\n')
        self.assertEqual(Path(dest, 'inner/.git').read_text(), 'gitdir: ../store/inner.git\n')
        self.assertTrue(os.path.isdir(os.path.join(dest, 'outer/.git')))
        self.assertEqual(Path(dest, 'outer/.git.disabled-by-import').read_text(), f'gitdir: {outer}\n')
        self.assertTrue(Path(dest, 'outer/.git/hooks.disabled-by-import/pre-commit').is_file())
        self.assertEqual(REAL_RUN(['git', 'config', '--file', os.path.join(dest, 'outer/.git/config'), 'core.worktree'],
                                  capture_output=True).returncode, 1)  # fmt: skip
        self.assertFalse(os.path.lexists(os.path.join(dest, 'wt/.git')))
        self.assertTrue(Path(dest, 'wt/.git.disabled-by-import').is_file())
        self.assertEqual(Path(dest, 'gone/.git').read_text(), 'gitdir: /no/such/place/.git/worktrees/gone\n')
        self.assertEqual(facts['hooks'], ['outer/.git/hooks/pre-commit'])
        self.assertEqual(sorted(g.split(':')[0] for g in facts['gitdirs']), ['inner/.git', 'outer/.git', 'wt/.git'])
        self.assertEqual(wi.uncontained(self.root, dest), [])
        self.assertEqual(Path(source, 'outer/.git').read_text(), f'gitdir: {outer}\n')
        self.assertTrue(Path(outer, 'hooks/pre-commit').is_file())

    def test_the_net_fails_a_step_naming_each_path(self):
        """Each way a git folder of a copy could still run or reach the older workspace is named by its path, and
        the step fails; nothing of a file's content is shown."""
        outside = os.path.join(self.old, 'repo')
        self.git('init', '-q', outside)
        dest = os.path.join(self.root, 'projects/x')
        self.git('init', '-q', dest)
        git_dir = os.path.join(dest, '.git')
        self.write(git_dir, 'hooks/pre-commit', 'secret-looking-text\n')
        self.git('config', '--file', os.path.join(git_dir, 'config'), 'core.fsmonitor', 'secret-looking-text')
        self.git('config', '--file', os.path.join(git_dir, 'config'), 'core.worktree', outside)
        self.write(git_dir, 'objects/info/alternates', os.path.join(outside, '.git/objects') + '\n')
        self.write(git_dir, 'commondir', os.path.join(outside, '.git') + '\n')
        self.write(git_dir, 'worktrees/wt/gitdir', os.path.join(outside, '.git') + '\n')
        os.symlink(os.path.join(outside, '.git/HEAD'), os.path.join(git_dir, 'ORIG_HEAD'))
        self.write(dest, 'sub/.git', f'gitdir: {outside}/.git\n')
        found = {(os.path.relpath(p, dest), why) for p, why in wi.uncontained(self.root, dest)}
        self.assertEqual(found, {
            ('.git/hooks', 'an active hooks folder'),
            ('.git/config', 'a setting that runs a command'),
            ('.git/config', 'a core.worktree outside this workspace'),
            ('.git/objects/info/alternates', 'an alternates'),
            ('.git/commondir', 'a commondir outside this workspace'),
            ('.git/worktrees/wt/gitdir', 'a worktree entry outside this workspace'),
            ('.git/ORIG_HEAD', 'a link that resolves outside this workspace'),
            ('sub/.git', 'a gitdir outside this workspace'),
        })  # fmt: skip
        with self.assertRaises(wi.StepFailed) as raised:
            self.runner().contained(dest)
        self.assertIn('projects/x/.git/hooks: an active hooks folder', str(raised.exception))
        self.assertIn('and 3 more', str(raised.exception))
        self.assertNotIn('secret-looking-text', str(raised.exception))
        self.assertEqual(wi.uncontained(self.root, os.path.join(self.root, 'tmp')), [])

    def test_a_copy_the_net_refuses_is_removed(self):
        """A step whose copy the net finds not contained fails with the path, and what it made is removed."""
        source = os.path.join(self.old, 'projects/api')
        self.git('init', '-q', source)
        runner = self.runner()
        runner.state.update(worktrees=[])
        found = [(os.path.join(self.root, 'projects/api/.git/hooks'), 'an active hooks folder')]
        with mock.patch.object(wi, 'uncontained', return_value=found):
            with self.assertRaisesRegex(wi.StepFailed, r'BR-8d.*projects/api/\.git/hooks: an active hooks folder'):
                runner.step_copy({'kind': 'copy', 'repo': 'projects/api', 'dest': 'api'})
        self.assertFalse(os.path.lexists(os.path.join(self.root, 'projects/api')))
        self.assertNotIn('projects/api', runner.state.get('copied', {}))

    def test_untracked_secret_files_of_a_repository_copied_go_to_its_exclude(self):
        """The untracked files of a copy that its ignore rules leave visible and that are never committed by name
        (.env, a key) are listed in its .git/info/exclude; an ignored one and any other file are not."""
        dest = os.path.join(self.root, 'projects/api')
        self.git('init', '-q', dest)
        for name in ('.env', 'certs/server.key', '.env.local', 'notes.txt', '.env.example'):
            self.write(dest, name, 'x')
        self.write(dest, '.gitignore', '.env.local\n')
        self.assertEqual(self.runner().exclude_secrets(dest, 'projects/api'), ['.env', 'certs/server.key'])
        self.assertIn('/.env\n/certs/server.key\n', Path(dest, '.git/info/exclude').read_text())
        status = REAL_RUN(['git', '-C', dest, 'status', '--porcelain', '-uall'], capture_output=True, text=True).stdout
        self.assertNotIn('.env\n', status)
        self.assertIn('notes.txt', status)
        self.assertEqual(self.runner().exclude_secrets(os.path.join(self.root, 'tmp'), 'tmp'), [])

    def test_what_a_copy_does_with_a_git_file_is_known_at_scan(self):
        """git_file_facts: none, gone, worktree, or a git folder with its hooks and settings."""
        self.write(self.old, 'a/.git', 'not a pointer\n')
        self.write(self.old, 'b/.git', 'gitdir: ../gone\n')
        self.write(self.old, 'main/.git/worktrees/c/commondir', '../..\n')
        self.write(self.old, 'c/.git', 'gitdir: ../main/.git/worktrees/c\n')
        self.git('init', '-q', '--bare', os.path.join(self.old, 'store/d.git'))
        self.write(self.old, 'store/d.git/hooks/pre-push', '#!/bin/sh\n')
        self.write(self.old, 'd/.git', 'gitdir: ../store/d.git\n')
        self.assertEqual(wi.git_file_facts(self.old, 'a'), {'gitdir': 'none'})
        self.assertEqual(wi.git_file_facts(self.old, 'b'), {'gitdir': 'gone'})
        self.assertEqual(wi.git_file_facts(self.old, 'c'), {'gitdir': 'worktree'})
        self.assertEqual(wi.git_file_facts(self.old, 'd'), {'gitdir': 'git', 'hooks': ['pre-push'], 'settings': []})


class LinkTest(Base):
    """W-8, W-2: a link stays a link; after the copy it names its copy, or what the person answered for the place it
    names (L-n): brought, kept as it is, or removed."""

    def runner(self, places, questions=()):
        """An Apply on a minimal state with the places of a plan and the answered questions."""
        state = {'source': self.old, 'repos': [], 'worktrees': [], 'steps': [], 'work': [], 'moved_from': [],
                 'places': places, 'questions': list(questions)}  # fmt: skip
        return wi.Apply(self.root, os.path.join(self.root, 'custom/migrations/import-x.json'), state)

    def test_a_link_to_a_place_copied_is_pointed_at_its_copy(self):
        """Across two copies: a relative link stays relative, an absolute one stays absolute, in a git folder too; a
        link inside one copy is left as it is; the source is unchanged."""
        api, web = os.path.join(self.old, 'projects/billing-api'), os.path.join(self.old, 'apps/web')
        self.write(api, 'lib/x.py', 'x')
        self.write(web, 'index.js', 'x')
        os.makedirs(os.path.join(api, '.git'))
        os.symlink('../../apps/web', os.path.join(api, 'web'))
        os.symlink(os.path.join(web, 'index.js'), os.path.join(api, 'index'))
        os.symlink('lib/x.py', os.path.join(api, 'x'))
        os.symlink(os.path.join(web, 'hooks'), os.path.join(api, '.git/hooks'))
        places = {api: 'projects/billing-api', web: 'custom/tools/web'}
        dest = os.path.join(self.root, 'projects/billing-api')
        wi.copy_tree(api, dest)
        facts = self.runner(places).relink(dest, api, {})
        self.assertEqual(os.readlink(os.path.join(dest, 'web')), '../../custom/tools/web')
        self.assertEqual(os.readlink(os.path.join(dest, 'index')), os.path.join(self.root, 'custom/tools/web/index.js'))
        self.assertEqual(os.readlink(os.path.join(dest, 'x')), 'lib/x.py')
        self.assertEqual(
            os.readlink(os.path.join(dest, '.git/hooks')), os.path.join(self.root, 'custom/tools/web/hooks')
        )
        self.assertEqual(sorted(facts['relinked']), ['.git/hooks', 'index', 'web'])
        self.assertEqual(os.readlink(os.path.join(api, 'web')), '../../apps/web')
        # Every link names this workspace; the hooks link is still to set aside (disarm).
        self.assertEqual(wi.uncontained(self.root, dest),
                         [(os.path.join(dest, '.git/hooks'), 'an active hooks folder')])  # fmt: skip

    def test_a_link_answered_is_brought_kept_or_removed_and_the_net_checks_the_rest(self):
        """bring: the place copied once into projects/.imported/.links/ (its own links kept as they are), the link
        pointed there; keep: as it is, accepted by the net; remove: gone; a link with no answer is named by the net."""
        api = os.path.join(self.old, 'projects/billing-api')
        home = os.path.join(os.path.dirname(self.old), 'home')
        self.write(home, 'data/a.csv', 'x')
        os.symlink('/etc/hostname', os.path.join(home, 'data/host'))
        self.write(api, 'main.py', 'x')
        os.symlink(os.path.join(home, 'data'), os.path.join(api, 'data'))
        os.symlink('../../../home/data', os.path.join(api, 'data2'))
        os.symlink('/no/such/place', os.path.join(api, 'gone'))
        os.symlink('/etc/hosts', os.path.join(api, 'hosts'))
        os.symlink('/etc/passwd', os.path.join(api, 'unanswered'))
        questions = [
            {'id': 'L-1', 'kind': 'L', 'subject': os.path.join(home, 'data'), 'status': 'answered', 'answer': 'bring'},
            {'id': 'L-2', 'kind': 'L', 'subject': '/no/such/place', 'status': 'answered', 'answer': 'keep'},
            {'id': 'L-3', 'kind': 'L', 'subject': '/etc/hosts', 'status': 'answered', 'answer': 'remove'},
        ]
        runner = self.runner({api: 'projects/billing-api'}, questions)
        dest = os.path.join(self.root, 'projects/billing-api')
        wi.copy_tree(api, dest)
        facts = runner.relink(dest, api, {})
        brought = os.path.join(self.root, 'projects/.imported/.links/l-1-data')
        self.assertEqual(os.readlink(os.path.join(dest, 'data')), brought)
        self.assertEqual(os.readlink(os.path.join(dest, 'data2')), '../.imported/.links/l-1-data')
        self.assertEqual(Path(brought, 'a.csv').read_text(), 'x')
        self.assertEqual(os.readlink(os.path.join(brought, 'host')), '/etc/hostname')
        self.assertEqual(os.readlink(os.path.join(dest, 'gone')), '/no/such/place')
        self.assertFalse(os.path.lexists(os.path.join(dest, 'hosts')))
        self.assertEqual(sorted(facts['brought']), ['data2: L-1', 'data: L-1'])
        self.assertEqual((facts['kept'], facts['removed']), (['gone'], ['hosts']))
        self.assertEqual(sorted(runner.state['links_kept']), ['projects/.imported/.links/l-1-data/host',
                                                              'projects/billing-api/gone'])  # fmt: skip
        self.assertEqual(runner.state['links_brought']['L-1']['at'], 'projects/.imported/.links/l-1-data')
        with self.assertRaises(wi.StepFailed) as raised:
            runner.contained(dest)
        self.assertIn('projects/billing-api/unanswered: a link that names a place outside this workspace, not '
                      'answered (L-n)', str(raised.exception))  # fmt: skip
        self.assertNotIn('gone', str(raised.exception))
        os.remove(os.path.join(dest, 'unanswered'))
        runner.contained(dest)
        self.assertEqual(os.readlink(os.path.join(api, 'data')), os.path.join(home, 'data'))

    def test_each_link_is_recorded_with_the_target_it_had_and_the_one_it_has(self):
        """The one record of the links (links_done): every link of a copy, by its path here, with where it was, the
        target it had, the one it has now and what was done; a hooks folder moved aside moves its record; the
        pending-work request lists each one."""
        api, web = os.path.join(self.old, 'projects/billing-api'), os.path.join(self.old, 'apps/web')
        self.write(web, 'index.js', 'x')
        self.write(web, 'hooks/pre-commit', 'x')
        self.write(api, 'lib/x.py', 'x')
        os.makedirs(os.path.join(api, '.git'))
        os.symlink(os.path.join(web, 'index.js'), os.path.join(api, 'index'))
        os.symlink('lib/x.py', os.path.join(api, 'x'))
        os.symlink('/etc/hosts', os.path.join(api, 'hosts'))
        os.symlink(os.path.join(web, 'hooks'), os.path.join(api, '.git/hooks'))
        questions = [{'id': 'L-1', 'kind': 'L', 'subject': '/etc/hosts', 'status': 'answered', 'answer': 'remove'}]
        runner = self.runner({api: 'projects/billing-api', web: 'custom/tools/web'}, questions)
        dest = os.path.join(self.root, 'projects/billing-api')
        wi.copy_tree(api, dest)
        wi.copy_tree(web, os.path.join(self.root, 'custom/tools/web'))
        runner.relink(dest, api, {})
        done = runner.state['links_done']
        self.assertEqual(done['projects/billing-api/index'], {
            'from': 'projects/billing-api/index', 'was': os.path.join(web, 'index.js'),
            'now': os.path.join(self.root, 'custom/tools/web/index.js'), 'how': 'pointed at its copy'})  # fmt: skip
        self.assertEqual((done['projects/billing-api/x']['now'], done['projects/billing-api/x']['how']),
                         ('lib/x.py', 'as it was: it names its copy'))  # fmt: skip
        self.assertEqual((done['projects/billing-api/hosts']['now'], done['projects/billing-api/hosts']['how']),
                         (None, 'removed (L-1)'))  # fmt: skip
        runner.disarm(dest, os.path.join(dest, '.git'), os.path.join(api, '.git'), wi.blank_facts())
        moved = runner.state['links_done']['projects/billing-api/.git/hooks.disabled-by-import']
        self.assertEqual((moved['was'], moved['how']), (os.path.join(web, 'hooks'), 'pointed at its copy'))
        self.assertNotIn('projects/billing-api/.git/hooks', runner.state['links_done'])
        lines = runner.link_lines('projects/billing-api')
        self.assertIn('- `projects/billing-api`: its 4 link(s), each with the target it had', lines[0])
        self.assertIn('  - `projects/billing-api/hosts`: `/etc/hosts` to none, removed (L-1)', lines)
        # The source: its links and its hooks as they were.
        self.assertEqual(os.readlink(os.path.join(api, '.git/hooks')), os.path.join(web, 'hooks'))
        self.assertEqual(os.listdir(os.path.join(web, 'hooks')), ['pre-commit'])

    def test_no_write_follows_a_link_out_of_this_workspace(self):
        """A git folder of a copy with a link that still names the older workspace (info/ here): disarm refuses,
        naming it, and nothing is written there; the guard of every write resolves the path, an entry renamed or
        removed only its folder; the hooks link of a copy moved aside leaves the hooks it named in place."""
        api = os.path.join(self.old, 'projects/billing-api')
        self.write(api, '.git/config', '[core]\n\thooksPath = /tmp/x\n')
        self.write(self.old, 'shared/info/exclude', '# as it was\n')
        self.write(self.old, 'shared/hooks/pre-commit', 'x')
        dest = os.path.join(self.root, 'projects/billing-api')
        wi.copy_tree(api, dest)
        os.symlink(os.path.join(self.old, 'shared/info'), os.path.join(dest, '.git/info'))
        runner = self.runner({api: 'projects/billing-api'})
        before = Path(self.old, 'shared/info/exclude').read_text()
        with self.assertRaises(wi.StepFailed) as raised:
            runner.disarm(dest, os.path.join(dest, '.git'), os.path.join(api, '.git'), wi.blank_facts())
        self.assertIn('projects/billing-api/.git/info: a link of a git folder that resolves outside this workspace',
                      str(raised.exception))  # fmt: skip
        self.assertIn('hooksPath', Path(dest, '.git/config').read_text())
        with self.assertRaises(wi.StepFailed):
            runner.writable(os.path.join(dest, '.git/info/exclude'))
        self.assertEqual(runner.writable(os.path.join(dest, '.git/info'), entry=True), os.path.join(dest, '.git/info'))
        self.assertEqual(Path(self.old, 'shared/info/exclude').read_text(), before)
        # The hooks link of a copy pointed at its copy, then moved aside: the hooks it named in the source stay.
        os.remove(os.path.join(dest, '.git/info'))
        os.symlink(os.path.join(self.old, 'shared/hooks'), os.path.join(dest, '.git/hooks'))
        with self.assertRaises(wi.StepFailed):
            runner.disarm(dest, os.path.join(dest, '.git'), os.path.join(api, '.git'), wi.blank_facts())
        self.assertEqual(os.listdir(os.path.join(self.old, 'shared/hooks')), ['pre-commit'])
        self.assertTrue(os.path.islink(os.path.join(dest, '.git/hooks')))

    def test_the_links_of_what_is_copied_become_questions_by_the_place_they_name(self):
        """After the rounds: a link to a place copied is pointed at its copy with no question; one to any other place
        is asked once per place, with its links, what the place is and the recommendation; bring needs a place that
        exists, keep is never for a link of a git folder; the plan names an open one and apply waits for it."""
        self.repo('projects/billing-api', remotes={'origin': origin('billing-api')})
        self.repo('projects/ledger', remotes={'origin': origin('ledger')})
        api, ledger = os.path.join(self.old, 'projects/billing-api'), os.path.join(self.old, 'projects/ledger')
        home = os.path.join(os.path.dirname(self.old), 'home')
        self.write(home, 'data/a.csv', 'x')
        os.makedirs(os.path.join(home, 'hooks'))
        self.write(self.old, 'shared/notes.txt', 'x')
        os.symlink(ledger, os.path.join(api, 'ledger'))
        # A relative link that names the same place in the copy is left as it is, not counted.
        os.symlink('../ledger', os.path.join(api, 'ledger-rel'))
        os.symlink(os.path.join(self.old, 'shared/notes.txt'), os.path.join(api, 'notes'))
        os.symlink(os.path.join(home, 'data'), os.path.join(api, 'data'))
        os.symlink(os.path.join(home, 'data'), os.path.join(ledger, 'data'))
        os.symlink('/no/such/place', os.path.join(api, 'gone'))
        os.symlink(os.path.join(home, 'hooks'), os.path.join(api, '.git/hooks'))
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)
        questions = self.questions()
        by = {q['evidence']['target']: q for q in questions.values() if q['kind'] == 'L'}
        self.assertEqual(sorted(by), sorted(['/no/such/place', os.path.join(home, 'data'), os.path.join(home, 'hooks'),
                                             os.path.join(self.old, 'shared/notes.txt')]))  # fmt: skip
        data = by[os.path.join(home, 'data')]
        self.assertEqual(data['allowed'], ['bring', 'keep', 'remove'])
        evidence = data['evidence']
        self.assertEqual((evidence['what'], evidence['files'], evidence['count']), ('folder', 1, 2))
        self.assertEqual(data['evidence']['recommended'], 'bring')
        self.assertEqual(data['evidence']['where'], 'outside the older workspace')
        hooks = by[os.path.join(home, 'hooks')]
        self.assertEqual(hooks['allowed'], ['bring', 'remove'])
        self.assertIn('git_folder', hooks['evidence'])
        gone = by['/no/such/place']
        self.assertEqual((gone['allowed'], gone['evidence']['recommended']), (['keep', 'remove'], 'keep'))
        notes = by[os.path.join(self.old, 'shared/notes.txt')]
        self.assertEqual(notes['evidence']['where'], 'in the older workspace, in a place this import does not copy')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        self.assertIn('1 link(s) pointed at their copy, 4 place(s) links name outside this workspace (L-n)', out)
        plan = self.plan_text()
        self.assertIn('Pointed at their copy: 1 link(s).', plan)
        # Every link with the target it has and the one it will have here.
        self.assertIn(f'| `projects/billing-api/ledger` | `{ledger}` | `projects/ledger` (its copy) |', plan)
        self.assertIn('| `projects/billing-api/ledger-rel` | `../ledger` | as it is (it names its copy', plan)
        self.assertIn(f'| `projects/billing-api/.git/hooks` | `{os.path.join(home, "hooks")}` | open: '
                      f'{hooks["id"]}, recommended bring; apply waits for it |', plan)  # fmt: skip
        self.assertIn(f'| {data["id"]} | `{os.path.join(home, "data")}` | folder, 1 file(s), 1 B; outside the older '
                      'workspace |', plan)  # fmt: skip
        self.assertIn('open: recommended bring; apply waits for it |', plan)
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 1)
        self.assertIn('questions are open: L-', out)
        code, out = self.main('answer', hooks['id'], 'keep')
        self.assertIn('keep is not an answer of', out)
        for question, value in ((data, 'bring'), (hooks, 'remove'), (gone, 'keep'), (notes, 'remove')):
            self.answer(question['id'], value)
        self.assertEqual(self.questions(), {})
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        self.assertIn(f'| {gone["id"]} | `/no/such/place` | missing; outside the older workspace | '
                      f'`{os.path.join(api, "gone")}` | keep |', self.plan_text())  # fmt: skip
        self.assertIn('billing-api', self.state()['places'][api])
        self.assertIn('ledger', [s['dest'] for s in self.state()['steps'] if s['kind'] == 'pending'])


class HeldTest(Base):
    """W-7: what the person chose to import is the project: a candidate taken comes whole, the repositories inside it
    with it, none of them asked or copied on its own, and the plan says so."""

    def setUp(self):
        """infra/ with Terraform and a repository of its own at infra/modules/net (outside the projects folder)."""
        super().setUp()
        self.write(self.old, 'infra/main.tf', 'x')
        self.repo('infra/modules/net', remotes={'origin': origin('net')})
        self.write(self.old, 'infra/modules/net/net.tf', 'x')
        self.write(self.old, 'infra/modules/net/.env', 'x')
        code, out = self.main('scan', self.old)
        self.assertEqual(code, 0, out)

    def test_a_candidate_taken_brings_the_repository_inside_it(self):
        """Both are candidates of the rounds; once infra is taken, its repository is held: no question of its own,
        no step of its own, never committed in infra's repository, and the plan names it as coming with it."""
        ids = self.ids('C')
        self.assertEqual(sorted(ids), ['infra', 'infra/modules/net'])
        self.answer('--kind', 'poc')
        self.answer('--kind', 'tool')
        self.answer('--kind', 'project', ids['infra'], ids['infra/modules/net'])
        self.assertEqual(self.questions(), {})
        self.assertEqual([q['status'] for q in self.state()['questions'] if q['subject'] == 'infra/modules/net'],
                         ['moot'])  # fmt: skip
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        plan = self.plan_text()
        self.assertIn('| `infra/modules/net/` | brought (with its folder) | a repository inside `infra`, which comes '
                      'whole with it, to `projects/infra`', plan)  # fmt: skip
        self.assertIn('what it holds comes whole with it, never asked or copied on its own: the repositories and '
                      'worktrees `modules/net/`', plan)  # fmt: skip
        self.assertIn('1 repository or worktree inside it, copied whole with its own git folder', plan)
        self.assertEqual([s['kind'] for s in self.state()['steps'] if s['kind'] in ('copy', 'project')], ['project'])
        selection = wi.select_files(self.state(), next(c for c in wi.candidates(self.state()) if c['path'] == 'infra'))
        self.assertEqual(selection['files'], ['main.tf'])
        self.assertEqual(selection['left']['nested'], {'count': 1, 'names': ['modules/net/']})
        self.assert_accounted()

    def test_the_inner_repository_alone_is_a_candidate_of_its_own(self):
        """When infra is left, its repository is a candidate like any other."""
        ids = self.ids('C')
        self.answer('--kind', 'poc', ids['infra/modules/net'])
        self.answer('--kind', 'tool')
        self.answer('--kind', 'project')
        code, out = self.main('plan')
        self.assertEqual(code, 0, out)
        self.assertIn('| `infra/modules/net/` | brought (poc) |', self.plan_text())

    def test_a_remote_that_is_a_local_path_is_named_after_apply(self):
        """W-4: local_remotes names each repository copied whose remote is a local path, where it is in this
        workspace; a remote URL is not named."""
        state = {'source': self.old, 'places': {os.path.join(self.old, 'infra'): 'projects/infra'}, 'repos': [
            {'path': 'infra/modules/net', 'remotes': {'origin': '/srv/git/net.git', 'upstream': origin('net')}},
            {'path': 'other', 'remotes': {'origin': '/srv/git/other.git'}}]}  # fmt: skip
        self.assertEqual(wi.local_remotes(state), [('projects/infra/modules/net', 'origin', '/srv/git/net.git')])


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
        self.write(self.old, 'projects/billing-api/notes.txt', 'n')
        self.write(wt, 'draft.txt', 'draft')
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

    def test_work_clones_in_both_places(self):
        """BR-6 of work-folder: an older workspace keeps its work clones and worktrees in tmp/ (before the .work/
        folder) or in .work/ (after it); scan finds both, a clone of .work/clones/ as a clone like one of tmp/work/,
        never as scratch, and a worktree of .work/worktrees/ as a worktree of its project."""
        new_wt = os.path.join(self.old, '.work/worktrees/billing-api/feat-new')
        billing = os.path.join(self.old, 'projects/billing-api')
        self.fake.facts[billing].worktrees += f'worktree {new_wt}\nHEAD {SHA}\nbranch refs/heads/feat/new\n\n'
        self.write(new_wt, '.git', 'gitdir: x')
        self.fake.facts[new_wt] = Facts(branch='feat/new', status=['? note.txt'])
        self.repo(
            '.work/clones/2026-12-06-fix/billing-api',
            remotes={'origin': 'git@git.example.com:acme/billing-api.git'},
            branches=[('main', SHA, 'refs/remotes/origin/main', ''), ('fix/new', OTHER, '', '')],
            branch='fix/new',
            head=OTHER,
        )
        self.scan()
        state = self.state()
        repos = {r['path']: r for r in state['repos']}
        self.assertEqual(repos['tmp/work/fix/billing-api']['kind'], 'clone')
        self.assertEqual(repos['.work/clones/2026-12-06-fix/billing-api']['kind'], 'clone')
        self.assertNotIn('scratch', repos['.work/clones/2026-12-06-fix/billing-api'])
        self.assertIn('feat-new', [w['name'] for w in state['worktrees']])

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
        self.assertIn('(orphan worktree), copied to `projects/.imported/billing-api/moved`: its repository no longer '
                      'tracks it', plan)  # fmt: skip
        scratch = 'Scratch of the older workspace: 2 code folder(s) with no git under `.history/`, `scratch/`'
        self.assertIn(scratch, plan)
        self.assertIn('Notes Repo`: the backlog of the older workspace', plan)
        self.assertIn('/projects/no-repo`: its own instruction files come with it, as files: `hooks/`', plan)
        branches = [s for s in self.state()['steps'] if s['kind'] == 'branch']
        self.assertFalse(any(s['source'].endswith(('/old', '/moved')) for s in branches))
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
        self.assertIn('Changed files, uncommitted in the copy: `draft.txt`', plan)
        self.assertIn('Stashes: 1, in the copy', plan)
        self.assertIn(f'| `{self.old}/worktrees/wt` | worktree | `projects/.imported/billing-api/wt` | '
                      '`projects/billing-api` |', plan)  # fmt: skip
        self.assertIn(f'| `{self.old}/tmp/work/fix/billing-api` | work clone | '
                      '`projects/.imported/billing-api/billing-api` |', plan)  # fmt: skip
        self.assertIn(f'`{self.old}/gone`: a worktree not copied, its folder is gone', plan)
        self.assertIn('Dropped', plan)
        self.assertIn(f'| `{self.old}/tools/acme-cli` | project | `projects/acme-cli` | one commit', plan)
        self.assertIn('covered by `tools/observability` of this workspace (its name)', plan)
        self.assertIn('(most of its files)', plan)
        self.assertIn('a .git file of no repository', plan)
        self.assertIn('an instruction file', plan)
        code, out = self.main('status')
        self.assertIn('apply: 0 of', out)
        self.assertIn('next step: copy projects/billing-api into projects/billing-api', out)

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

        self.fake.scripts['scripts/validate.sh --path'] = (2, 'error: docker is not running')
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 1, out)
        self.assertIn('failed: the secret scan of the backlog items kept', out)
        code, out = self.main('status')
        self.assertIn('(failed: the secret scan could not run', out)
        self.fake.scripts['scripts/validate.sh --path'] = (validate, None)
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        self.assertNotIn('done: copy projects', out)
        self.assertEqual(len(calls), 4)
        # Every repository copied whole: the nested one on its own, the worktrees and the work clone out of it.
        projects = Path(self.root, 'projects')
        self.assertTrue((projects / 'billing-api/.git').is_dir() and (projects / 'billing-api/nested/.git').is_dir())
        self.assertEqual((projects / 'billing-api/notes.txt').read_text(), 'n')
        self.assertTrue((projects / '.imported/billing-api/wt/draft.txt').is_file())
        self.assertTrue((projects / '.imported/billing-api/billing-api/.git').is_dir())
        self.assertNotIn('billing-api/.imported', wi.workspace_projects(self.root))
        requests = Path(self.root, wi.REQUESTS_TO_DO)
        names = sorted(p.name for p in requests.iterdir())
        day = wi.today()
        self.assertIn(f'{day}-billing-api-pending-work.md', names)
        pending = (requests / f'{day}-billing-api-pending-work.md').read_text()
        self.assertIn('copied to `projects/.imported/billing-api/wt`', pending)
        self.assertIn('is a copy of its source, whole', pending)
        self.assertNotIn('only in the source', pending)
        export = (requests / f'{day}-export-as-csv.md').read_text()
        self.assertNotIn('**Project:**', export)
        entry = self.entry(f'{day}-export-as-csv')
        self.assertEqual((entry['focus'], entry['ready']), ('billing-api', False))
        self.assertEqual(entry['keywords'], ['import', 'backlog'])
        self.assertEqual(entry['summary'], 'Export as CSV')
        entry = self.entry(f'{day}-billing-api-pending-work')
        self.assertEqual((entry['focus'], entry['ready']), ('billing-api', True))
        self.assertEqual(entry['summary'], 'Pending work of billing-api from an older workspace')
        self.assertIn('# Export invoices\n\nAs CSV.', export)
        self.assertIn('looks like a secret', (requests / f'{day}-leak.md').read_text())
        self.assertIn('looks like a secret', (requests / f'{day}-secrets-rotation.md').read_text())
        self.assertFalse(self.entry(f'{day}-session-queue')['ready'])
        self.assert_index_ok()
        commit = [c for c in self.fake.calls if c[:1] == ['git'] and 'commit' in c]
        self.assertTrue(commit and '--pathspec-from-file=-' in commit[-1])
        added = [c for c in self.fake.calls if c[:1] == ['git'] and 'add' in c][-1]
        self.assertIn('requests/index.json', added)
        self.assertIn(f'requests/to-do/{day}-export-as-csv.md', added)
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
        self.assertEqual([s['kind'] for s in steps], ['copy', 'files', 'commit', 'repos'])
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
        """A destination that exists stops the copy, with what to do; a copy done is not made again; a scan that
        cannot run, a commit that fails and a custom/ that is no repository are reported."""
        self.to_plan()
        dest = os.path.join(self.root, 'projects', 'billing-api')
        self.write(dest, 'left.txt', 'a stopped apply')
        code, out = self.main('apply', '--yes')
        self.assertIn('projects/billing-api exists already: a stopped apply left it (remove it', out)
        os.remove(os.path.join(dest, 'left.txt'))
        self.fake.scripts['scripts/validate.sh --path'] = (2, 'error: docker')
        code, out = self.main('apply', '--yes')
        self.assertIn('done: copy projects/billing-api', out)
        self.assertIn('the secret scan could not run', out)
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS secrets')
        self.fake.toplevel = os.path.join(self.root, 'custom')
        self.fake.commit_rc = 1
        code, out = self.main('apply', '--yes')
        self.assertNotIn('done: copy', out)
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
        text = Path(self.root, wi.REQUESTS_TO_DO, f'{wi.today()}-export-as-csv.md').read_text()
        self.assertIn('could not be read', text)

    def test_a_second_scan_the_same_day_and_a_request_name_taken(self):
        """A new state -2; a request never overwrites another, nor takes a name the index knows (a request of that
        name in doing): -2, then -3."""
        self.scan()
        self.scan()
        self.assertTrue(wi.state_files(self.root)[-1].endswith(f'import-{wi.today()}-2.json'))
        name = f'{wi.today()}-billing-api-pending-work'
        self.write(self.root, f'{wi.REQUESTS_TO_DO}/{name}.md', 'other')
        self.assertEqual(wi.run_index(self.root, 'add', 'request', name, 'summary=other', 'ready=true')[0], 0)
        self.assertEqual(wi.run_index(self.root, 'move', name, 'doing')[0], 0)
        self.write(self.root, f'{wi.REQUESTS_TO_DO}/{name}-2.md', 'other')
        self.assertEqual(wi.run_index(self.root, 'add', 'request', f'{name}-2', 'summary=other')[0], 0)
        self.to_plan()
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS')
        code, out = self.main('--state', wi.state_files(self.root)[-1], 'apply', '--yes')
        self.assertEqual(code, 0, out)
        self.assertEqual(Path(self.root, wi.REQUESTS_TO_DO, f'{name}-2.md').read_text(), 'other')
        self.assertTrue(Path(self.root, wi.REQUESTS_TO_DO, f'{name}-3.md').is_file())
        self.assertEqual(self.entry(f'{name}-3')['focus'], 'billing-api')
        self.assert_index_ok()

    def test_a_request_the_index_refuses_is_not_left_behind(self):
        """BR-10 of index-json-part-2: an index that cannot take the request (not readable as an index): the step
        fails with the reason, its file removed, nothing else written; once the index is fixed, apply resumes."""
        self.to_plan()
        self.write(self.root, wi.REQUESTS_INDEX, '{broken')
        self.fake.scripts['scripts/validate.sh --path'] = (0, 'PASS')
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 1, out)
        self.assertIn('the index refused the request', out)
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, wi.REQUESTS_TO_DO))), [])
        os.remove(os.path.join(self.root, wi.REQUESTS_INDEX))
        code, out = self.main('apply', '--yes')
        self.assertEqual(code, 0, out)
        self.assertTrue(os.listdir(os.path.join(self.root, wi.REQUESTS_TO_DO)))
        self.assert_index_ok()


if __name__ == '__main__':
    unittest.main()

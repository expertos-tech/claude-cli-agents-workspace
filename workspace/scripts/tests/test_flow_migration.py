"""Unit tests of scripts/flow-migration.py and scripts/lib/flow-migration.sh, in-process so the coverage gate measures
the writer.

The index, the guides and the folders run on files in a temporary folder; the commits, the suggestions and the check
on a throwaway repository (main with its fix base, qa below it, a fix-main/ branch) when git is on the machine; the
commit of a write through the library in a throwaway custom/ repository. Names are invented (acme, billing-api,
billing-web, globex, example.com).
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('flow_migration', SCRIPTS / 'flow-migration.py')
fm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fm)
# git_env as the script has it, before a test puts the model of git in its place.
REAL_GIT_ENV = fm.git_env
HAS_GIT = shutil.which('git') is not None
WORK = '2026-12-05-total-cents'
BRANCH = 'fix-main/total-cents'
NOW = '2026-12-05T10:00:00Z'
GIT_ENV = {
    'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_AUTHOR_NAME': 't',
    'GIT_AUTHOR_EMAIL': 't@example.com', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.com',
    'AIWP_MIGRATION_NOW': NOW,
}  # fmt: skip
TOTAL = 'function total(lines) {\n  let sum = 0;\n  for (const l of lines) sum += l;\n  return sum;\n}\n'
CENTS = TOTAL.replace('return sum;', 'return Math.round(sum * 100) / 100;')
NULLS = TOTAL.replace('of lines)', 'of lines) if (l)')


def run(*argv):
    """Runs main in-process; returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fm.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def git(repo, *args, data=None):
    """Runs git in a repository; returns its stdout, raising on a failure."""
    done = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, check=True, input=data)
    return done.stdout.strip()


def write(path, text):
    """Writes a file, its folders made."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def commit(repo, message, **files):
    """Writes the files (a name with __ for / and its last __ for the dot: src__total__js is src/total.js) and
    commits them; returns the sha."""
    for name, text in files.items():
        stem, ext = name.rsplit('__', 1)
        write(Path(repo) / f'{stem.replace("__", "/")}.{ext}', text)
    git(repo, 'add', '-A')
    git(repo, 'commit', '-q', '-m', message)
    return git(repo, 'rev-parse', 'HEAD')


class Folder(unittest.TestCase):
    """A temporary migration folder, the clock fixed."""

    def setUp(self):
        """The folder and the environment."""
        self.tmp = Path(tempfile.mkdtemp())
        self.dir = self.tmp / 'migration'
        patcher = mock.patch.dict(os.environ, GIT_ENV)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def cmd(self, command, *argv, work=WORK):
        """Runs a command on the folder and the work."""
        return run(command, '--dir', str(self.dir), '--work', work, *argv)

    def index(self):
        """The index as written."""
        return json.loads((self.dir / 'index.json').read_text(encoding='utf-8'))

    def raw(self):
        """The bytes of the index."""
        return (self.dir / 'index.json').read_bytes()

    def create(self, *repos, branch=BRANCH, work=WORK, flat=False):
        """Creates the record with the repositories given (key=sha)."""
        argv = ['--branch', branch] + [a for r in repos for a in ('--repo', r)] + (['--flat'] if flat else [])
        return self.cmd('create', *argv, work=work)


class TestFolders(unittest.TestCase):
    """The folder and the guide of a repository."""

    def test_the_folder_of_each_kind_of_repository(self):
        """A project's top folder, pocs, tools, custom; a leading projects/ and a trailing / dropped."""
        self.assertEqual(fm.folder_of('acme/billing-api'), 'acme')
        self.assertEqual(fm.folder_of('projects/acme/billing/billing-api/'), 'acme')
        self.assertEqual(fm.folder_of('billing-api'), 'billing-api')
        self.assertEqual(fm.folder_of('custom/pocs/cache-test'), 'pocs')
        self.assertEqual(fm.folder_of('custom/tools/log-viewer'), 'tools')
        self.assertEqual(fm.folder_of('custom'), 'custom')
        self.assertEqual(fm.guide_of('acme/billing-api', WORK, False), f'acme/{WORK}.md')
        self.assertEqual(fm.guide_of('acme/billing-api', WORK, True), f'{WORK}.md')

    def test_a_key_that_is_no_repository(self):
        """An absolute path, .., an empty part: usage."""
        for bad in ('/abs/billing-api', 'acme/../x', 'acme//x', ''):
            with self.assertRaises(fm.Usage):
                fm.normal_key(bad)


class TestCreate(Folder):
    """The entry and the guide skeleton of a fix (BR-1, AC-1)."""

    def test_the_entry_and_the_skeleton(self):
        """AC-1: target main, lower qa, the base, folder acme, status open, the guide with its skeleton."""
        code, out, err = self.create('acme/billing-api=' + 'a' * 40)
        self.assertEqual((code, err), (0, ''))
        self.assertIn('file: index.json\n', out)
        self.assertIn(f'file: acme/{WORK}.md\n', out)
        self.assertIn('event: create\n', out)
        fix = self.index()['fixes'][WORK]
        self.assertEqual(self.index()['schema'], 1)
        self.assertEqual((fix['branch'], fix['target'], fix['lower'], fix['status']), (BRANCH, 'main', 'qa', 'open'))
        self.assertEqual(fix['repos'], {'acme/billing-api': {'folder': 'acme', 'base': 'a' * 40,
                                                             'guide': f'acme/{WORK}.md'}})  # fmt: skip
        self.assertEqual(fix['history'], [{'at': NOW, 'event': 'create'}])
        guide = (self.dir / 'acme' / f'{WORK}.md').read_text(encoding='utf-8')
        self.assertEqual(guide, f'# Migration guide: {WORK}\n\n- Work: {WORK}\n- Branch: {BRANCH}\n- Target: main\n'
                                '- Lower: qa\n\n## Repository: acme/billing-api\n')  # fmt: skip
        self.assertTrue(self.raw().endswith(b'}\n'))
        self.assertIn(b'\n  "fixes": {\n', self.raw())

    def test_again_writes_nothing_and_a_repository_is_added(self):
        """The same create: nothing; a second repo of acme: one guide, two headings; one of globex: its own guide."""
        self.create('acme/billing-api=' + 'a' * 40)
        before = self.raw()
        code, out, _ = self.create('acme/billing-api=' + 'a' * 40)
        self.assertEqual(code, 0)
        self.assertIn('unchanged:', out)
        self.assertNotIn('file:', out)
        self.assertEqual(self.raw(), before)
        code, out, _ = self.create('acme/billing-web=' + 'b' * 40, 'globex/shop=' + 'c' * 40)
        self.assertEqual(code, 0)
        self.assertIn('event: add acme/billing-web globex/shop\n', out)
        self.assertIn(f'file: globex/{WORK}.md', out)
        guide = (self.dir / 'acme' / f'{WORK}.md').read_text(encoding='utf-8')
        self.assertIn('## Repository: acme/billing-api\n\n## Repository: acme/billing-web\n', guide)
        fix = self.index()['fixes'][WORK]
        self.assertEqual(fix['repos']['globex/shop']['guide'], f'globex/{WORK}.md')
        self.assertEqual([h['event'] for h in fix['history']], ['create', 'add acme/billing-web globex/shop'])

    def test_a_guide_removed_is_written_again(self):
        """The index unchanged, the guide missing: only the guide written."""
        self.create('acme/billing-api=' + 'a' * 40)
        (self.dir / 'acme' / f'{WORK}.md').unlink()
        code, out, _ = self.create('acme/billing-api=' + 'a' * 40)
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[:2], [f'file: acme/{WORK}.md', 'event: guide'])

    def test_flat_and_a_qa_fix(self):
        """--flat: <work>.md at the root; fix-qa/: target qa, lower developer."""
        code, _, _ = self.create('acme/billing-api=' + 'a' * 40, branch='fix-qa/null-line', flat=True)
        self.assertEqual(code, 0)
        fix = self.index()['fixes'][WORK]
        self.assertEqual((fix['target'], fix['lower']), ('qa', 'developer'))
        self.assertEqual(fix['repos']['acme/billing-api']['guide'], f'{WORK}.md')
        self.assertTrue((self.dir / f'{WORK}.md').is_file())

    def test_only_a_fix_branch(self):
        """An ordinary branch, a way-down branch, a promotion name: usage, nothing written."""
        for branch in ('feat/total-cents', 'fix-main-1a2b3c4/total-cents', 'main', 'promote-main/v1.0.0'):
            code, _, err = self.create('acme/billing-api=' + 'a' * 40, branch=branch)
            self.assertEqual(code, 2, branch)
            self.assertIn('error: --branch', err)
        self.assertFalse(self.dir.exists())

    def test_the_refusals(self):
        """A base that is no full sha, another branch for the same work, a repository added once published."""
        code, _, err = self.create('acme/billing-api=1a2b3c4')
        self.assertEqual(code, 2)
        self.assertIn('--repo takes <key>=<full sha', err)
        self.create('acme/billing-api=' + 'a' * 40)
        code, _, err = self.create('acme/billing-api=' + 'a' * 40, branch='fix-main/other')
        self.assertEqual(code, 1)
        self.assertIn('one fix per work', err)
        self.assertEqual(self.cmd('status', 'published')[0], 0)
        code, _, err = self.create('acme/billing-web=' + 'b' * 40)
        self.assertEqual(code, 1)
        self.assertIn('is published: no repository is added', err)


class TestIndex(Folder):
    """Every read validates, every write too (BR-2, AC-4)."""

    def broken(self, change):
        """Creates the record, applies a hand edit to the index, and returns its bytes."""
        self.create('acme/billing-api=' + 'a' * 40)
        data = self.index()
        change(data)
        (self.dir / 'index.json').write_text(json.dumps(data), encoding='utf-8')
        return self.raw()

    def test_a_hand_edit_that_breaks_the_schema_stops_every_command(self):
        """AC-4: a status no schema has: every command exits 1 naming the field, nothing written."""
        before = self.broken(lambda d: d['fixes'][WORK].update(status='closed'))
        record = ('record', '--id', 'C-1', '--summary', 'x', '--situation', 'merge', '--commit', 'HEAD')
        for argv in (('status', 'done'), ('check',), ('show',), ('outcome', '--id', 'C-1', '--step', 'qa', 'merged'),
                     ('create', '--branch', BRANCH, '--repo', 'acme/billing-web=' + 'b' * 40), ('corrections',),
                     ('suggest', '--commit', 'HEAD'), record):  # fmt: skip
            code, _, err = self.cmd(*argv)
            self.assertEqual(code, 1, argv)
            self.assertIn(f'index.fixes.{WORK}.status: "closed" is not one of', err)
            self.assertEqual(self.raw(), before)

    def test_the_rules_a_schema_cannot_say(self):
        """A lower branch that is not the one below, a guide elsewhere, a bad work key: each named."""
        self.broken(lambda d: d['fixes'][WORK].update(lower='developer'))
        self.assertIn(f'index.fixes.{WORK}.lower: developer is not the branch below main', self.cmd('show')[2])
        self.broken(lambda d: d['fixes'][WORK]['repos']['acme/billing-api'].update(guide='globex/' + WORK + '.md'))
        self.assertIn('.guide: globex/', self.cmd('show')[2])
        self.broken(lambda d: d['fixes'][WORK].update(branch='fix-qa/total-cents'))
        self.assertIn(f'index.fixes.{WORK}.branch: fix-qa/total-cents is not a fix of main', self.cmd('show')[2])
        self.broken(lambda d: d['fixes'].update({'total-cents': d['fixes'].pop(WORK)}))
        self.assertIn('index.fixes.total-cents: the key is not a work name', self.cmd('show')[2])

    def test_an_unknown_field_and_no_json(self):
        """An extra field: named; a file that is no JSON: refused."""
        self.broken(lambda d: d.update(extra=1))
        self.assertIn('index: extra is not a field here', self.cmd('check')[2])
        (self.dir / 'index.json').write_text('{', encoding='utf-8')
        code, _, err = self.cmd('show')
        self.assertEqual(code, 1)
        self.assertIn('is not valid JSON', err)

    def test_correction_rules(self):
        """Duplicated ids, a repo of no fix, no commit, a changed situation with no reason, a step of no fix."""
        sha = 'a' * 40
        item = {'id': 'C-1', 'repo': 'acme/billing-api', 'summary': 'x', 'commits': [sha], 'files': ['a.js'],
                'suggested': {'situation': 'merge', 'reason': 'r', 'lowerCommits': []}, 'situation': 'adapt',
                'reason': None, 'recordedAt': NOW, 'outcomes': {'main': {'outcome': 'merged', 'at': NOW}}}  # fmt: skip
        other = dict(item, repo='globex/shop', commits=[], files=[], summary='two\nlines')
        self.broken(lambda d: d['fixes'][WORK].update(corrections=[item, other]))
        err = self.cmd('show')[2]
        for want in ('corrections[1].id: C-1 is given twice', 'corrections[1].repo: globex/shop is not a repository',
                     'corrections[1].commits: no commit', 'corrections[1].files: no file',
                     'corrections[1].summary: more than one line', 'corrections[0].reason: the situation adapt',
                     'corrections[0].outcomes.main: not a step of a fix of main'):  # fmt: skip
            self.assertIn(want, err)

    def test_no_record_and_no_folder(self):
        """A work with no entry: refused, and check prints its gap; no folder: refused."""
        self.create('acme/billing-api=' + 'a' * 40)
        code, _, err = self.cmd('show', work='2026-12-06-other')
        self.assertEqual(code, 1)
        self.assertIn('no migration record of 2026-12-06-other', err)
        code, out, _ = self.cmd('check', work='2026-12-06-other')
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith('migration: no record of 2026-12-06-other'))
        code, _, err = run('show', '--dir', str(self.tmp / 'none'), '--work', WORK)
        self.assertEqual(code, 1)
        self.assertIn('no migration folder', err)

    def test_a_write_is_validated_whole(self):
        """write_index refuses an index that breaks a rule, the file left as it was; list prints the works."""
        self.create('acme/billing-api=' + 'a' * 40)
        before = self.raw()
        data = self.index()
        data['fixes'][WORK]['lower'] = 'developer'
        with self.assertRaises(fm.Refused) as caught:
            fm.write_index(str(self.dir), data, fm.load_schema())
        self.assertIn('the index to write is not a valid migration index', str(caught.exception))
        self.assertEqual(self.raw(), before)

    def test_the_status_goes_only_forward(self):
        """open -> published -> done; the same: unchanged; back: refused."""
        self.create('acme/billing-api=' + 'a' * 40)
        code, out, _ = self.cmd('status', 'published')
        self.assertEqual(code, 0)
        self.assertIn('event: status published', out)
        self.assertIn('unchanged:', self.cmd('status', 'published')[1])
        code, _, err = self.cmd('status', 'open')
        self.assertEqual(code, 1)
        self.assertIn('only forward', err)
        self.assertEqual(self.cmd('status', 'done')[0], 0)
        self.assertEqual(self.index()['fixes'][WORK]['status'], 'done')

    def test_usage(self):
        """No command, --help, a bad work, an unknown option, a bad clock: their codes."""
        self.assertEqual(run()[0], 2)
        code, out, _ = run('--help')
        self.assertEqual(code, 0)
        self.assertIn('Usage: python3 -I scripts/flow-migration.py <command>', out)
        self.assertEqual(self.cmd('show', work='total-cents')[0], 2)
        self.assertEqual(self.cmd('show', '--nope')[0], 2)
        with mock.patch.dict(os.environ, {'AIWP_MIGRATION_NOW': 'today'}):
            self.assertEqual(self.create('acme/billing-api=' + 'a' * 40)[0], 2)


def tree_of(files):
    """{path: text} of keyword files: a name with __ for / and its last __ for the dot (src__total__js is
    src/total.js)."""
    out = {}
    for name, text in files.items():
        stem, ext = name.rsplit('__', 1)
        out[f'{stem.replace("__", "/")}.{ext}'] = text
    return out


class RealGit:
    """A throwaway repository driven by git itself."""

    def __init__(self, top):
        """git init at top, on main."""
        self.top = top
        git(top, 'init', '-q', '-b', 'main')

    def commit(self, message, **files):
        """Writes the files and commits them on the branch checked out; returns the sha."""
        return commit(self.top, message, **files)

    def branch(self, name):
        """A branch at HEAD."""
        git(self.top, 'branch', name)

    def switch(self, name, create=False):
        """Checks a branch out (created at HEAD when create)."""
        git(self.top, 'switch', '-q', *(['-c'] if create else []), name)

    def merge(self, other, message, **files):
        """Merges a branch into the one checked out with a commit of its own, the files written over git's merge
        (an evil merge when they differ from both sides; a conflict resolved by them); returns the sha."""
        subprocess.run(['git', '-C', str(self.top), 'merge', '-q', '--no-ff', '--no-commit', other],
                       capture_output=True, check=False)  # fmt: skip
        return commit(self.top, message, **files)

    def set_ref(self, ref, rev):
        """Points a full ref at a revision."""
        git(self.top, 'update-ref', ref, rev)

    def delete_ref(self, ref):
        """Deletes a full ref."""
        git(self.top, 'update-ref', '-d', ref)

    def status(self):
        """The porcelain status of the working tree and index."""
        return git(self.top, 'status', '--porcelain')


class ModelGit:
    """A small model of the git flow-migration.py runs (every call goes through its git_env), answering as git would
    from commits held in memory, so the coverage gate, whose image has no git, measures the reads too. A commit is
    {parents, tree {path: text}, subject}; a patch of diff-tree is the JSON of {path: [before, after]}, which apply -R
    takes back on a temporary index read from a commit. fail names commands that fail."""

    def __init__(self, top):
        """An empty repository at top, on main."""
        self.top, self.head = str(top), 'main'
        self.commits, self.order, self.refs, self.indexes, self.fail = {}, [], {}, {}, set()

    def commit(self, message, **files):
        """Commits the files over HEAD on the branch checked out; returns the sha."""
        parent = self.refs.get(f'refs/heads/{self.head}')
        tree = dict(self.commits[parent]['tree']) if parent else {}
        tree.update(tree_of(files))
        sha = f'{len(self.order) + 1:040x}'
        self.commits[sha] = {'parents': [parent] if parent else [], 'tree': tree, 'subject': message}
        self.order.append(sha)
        self.refs[f'refs/heads/{self.head}'] = sha
        return sha

    def branch(self, name):
        """A branch at HEAD."""
        self.refs[f'refs/heads/{name}'] = self.resolve('HEAD')

    def switch(self, name, create=False):
        """Checks a branch out (created at HEAD when create)."""
        if create:
            self.branch(name)
        self.head = name

    def merge(self, other, message, **files):
        """A merge commit of a branch into the one checked out: HEAD's tree with what the other side changed since
        their merge-base, then the files; returns the sha."""
        head, theirs = self.resolve('HEAD'), self.resolve(other)
        common = self.ancestors(head) & self.ancestors(theirs)
        base = self.commits[max(common, key=self.order.index)]['tree'] if common else {}
        tree = dict(self.commits[head]['tree'])
        for path, text in self.commits[theirs]['tree'].items():
            if base.get(path) != text:
                tree[path] = text
        tree.update(tree_of(files))
        sha = f'{len(self.order) + 1:040x}'
        self.commits[sha] = {'parents': [head, theirs], 'tree': tree, 'subject': message}
        self.order.append(sha)
        self.refs[f'refs/heads/{self.head}'] = sha
        return sha

    def set_ref(self, ref, rev):
        """Points a full ref at a revision."""
        self.refs[ref] = self.resolve(rev)

    def delete_ref(self, ref):
        """Deletes a full ref."""
        self.refs.pop(ref, None)

    def status(self):
        """Nothing changes in a model."""
        return ''

    def resolve(self, rev):
        """The sha of a revision (HEAD, a sha, a full or short ref, with ^{commit}), or None."""
        rev = rev[: -len('^{commit}')] if rev.endswith('^{commit}') else rev
        if rev == 'HEAD':
            rev = f'refs/heads/{self.head}'
        if rev in self.commits:
            return rev
        for ref in (rev, f'refs/heads/{rev}', f'refs/remotes/{rev}'):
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

    def changed(self, sha):
        """{path: [before, after]} of a commit against its first parent."""
        parents = self.commits[sha]['parents']
        before = self.commits[parents[0]]['tree'] if parents else {}
        after = self.commits[sha]['tree']
        paths = sorted(set(before) | set(after))
        return {p: [before.get(p), after.get(p)] for p in paths if before.get(p) != after.get(p)}

    def evil(self, sha, paths):
        """True when a merge's tree differs on the paths from each of its parents (git log lists it then)."""
        tree = self.commits[sha]['tree']
        return all(any(tree.get(p) != self.commits[parent]['tree'].get(p) for p in paths)
                   for parent in self.commits[sha]['parents'])  # fmt: skip

    def first_parents(self, rev, base):
        """The first-parent line of a revision down to what base reaches (not included), newest first."""
        stop, sha, line = self.ancestors(self.resolve(base)), self.resolve(rev), []
        while sha and sha not in stop:
            line.append(sha)
            parents = self.commits[sha]['parents']
            sha = parents[0] if parents else None
        return line

    def selected(self, revs):
        """The commits a list of revisions selects (X..Y, ^X, X), oldest first."""
        keep, drop = set(), set()
        for rev in revs:
            if '..' in rev:
                low, high = rev.split('..')
                keep |= self.ancestors(self.resolve(high))
                drop |= self.ancestors(self.resolve(low))
            elif rev.startswith('^'):
                drop |= self.ancestors(self.resolve(rev[1:]))
            else:
                keep |= self.ancestors(self.resolve(rev))
        return [sha for sha in self.order if sha in keep - drop]

    def log(self, args):
        """git log with --format, --name-only, --no-walk=unsorted, --reverse and paths."""
        dash = args.index('--')
        opts, paths = args[1:dash], set(args[dash + 1 :])
        fmt = next(a for a in opts if a.startswith('--format='))[len('--format=') :]
        revs = [a for a in opts if not a.startswith('--')]
        shas = [self.resolve(r) for r in revs] if '--no-walk=unsorted' in opts else self.selected(revs)
        if '--no-walk=unsorted' not in opts and '--reverse' not in opts:
            shas.reverse()
        out = []
        for sha in shas:
            files = sorted(self.changed(sha))
            # A merge: listed only without --no-merges, its files against its first parent, as a git that shows a
            # merge's diff would (stock git lists none; this model is the stricter); with paths, only an evil one.
            merge = len(self.commits[sha]['parents']) > 1
            if merge and ('--no-merges' in opts or (paths and not self.evil(sha, paths))):
                continue
            if paths and not paths & set(files):
                continue
            out.append(fmt.replace('%H', sha).replace('%x09', '\t').replace('%s', self.commits[sha]['subject']))
            if '--name-only' in opts:
                out += files + ['']
        return 0, ''.join(f'{line}\n' for line in out)

    def __call__(self, repo, *args, env=None, data=None):
        """Answers one git command as git would; (exit code, stdout)."""
        args = list(args)
        if args[0] in self.fail:
            return 1, ''
        if args[:2] == ['rev-parse', '--git-dir']:
            return 0, '.git\n'
        if args[:2] == ['rev-parse', '--show-toplevel']:
            return 0, f'{self.top}\n'
        if args[0] == 'rev-parse':
            sha = self.resolve(args[-1])
            return (0, f'{sha}\n') if sha else (1, '')
        if args[:2] == ['merge-base', '--is-ancestor']:
            return (0 if self.resolve(args[2]) in self.ancestors(self.resolve(args[3])) else 1), ''
        if args[0] == 'merge-base':
            common = self.ancestors(self.resolve(args[1])) & self.ancestors(self.resolve(args[2]))
            return (0, f'{max(common, key=self.order.index)}\n') if common else (1, '')
        if args[:2] == ['rev-list', '--first-parent']:
            return 0, ''.join(f'{sha}\n' for sha in self.first_parents(args[2], args[3][1:]))
        if args[0] == 'rev-list':
            return 0, ''.join(f'{sha}\n' for sha in self.selected(args[3:]))
        if args[0] == 'log':
            return self.log(args)
        if args[0] == 'read-tree':
            self.indexes[env['GIT_INDEX_FILE']] = dict(self.commits[self.resolve(args[1])]['tree'])
            return 0, ''
        if args[0] == 'diff-tree':
            paths = set(args[args.index('--') + 1 :])
            changes = {p: c for p, c in self.changed(args[args.index('--') - 1]).items() if not paths or p in paths}
            return 0, json.dumps(changes) if changes else ''
        if args[0] == 'apply':
            index = self.indexes[env['GIT_INDEX_FILE']]
            changes = json.loads(data)
            if any(index.get(p) != after for p, (_, after) in changes.items()):
                return 1, ''
            for path, (before, _) in changes.items():
                index[path] = before
            return 0, ''
        raise AssertionError(f'git {args} is not modelled')


class Repo(Folder):
    """A throwaway repository, git's or its model (BACKEND): main at the fix base, qa below it, the clone on
    fix-main/total-cents."""

    BACKEND = 'git'

    def setUp(self):
        """The repository and the record of the fix."""
        super().setUp()
        self.repo = self.tmp / 'billing-api'
        self.repo.mkdir()
        if self.BACKEND == 'git':
            if not HAS_GIT:
                self.skipTest('git is not on this machine')
            self.vc = RealGit(self.repo)
        else:
            self.vc = ModelGit(self.repo)
            patcher = mock.patch.object(fm, 'git_env', self.vc)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.base = self.vc.commit('base', src__total__js=TOTAL, README__md='# billing-api\n', CHANGELOG__md='# x\n')
        self.vc.branch('qa')
        self.vc.switch(BRANCH, create=True)
        self.fix = self.vc.commit('fix(total): keep the cents', src__total__js=CENTS, CHANGELOG__md='# x\n\n- Cents.\n')
        self.create('acme/billing-api=' + self.base)

    def on_qa(self, message, **files):
        """Commits on qa, then back on the fix branch; returns the sha."""
        self.vc.switch('qa')
        sha = self.vc.commit(message, **files)
        self.vc.switch(BRANCH)
        return sha

    def suggest(self, *revs, lower='qa'):
        """suggest of the commits against the lower ref."""
        argv = ['--clone', f'acme/billing-api={self.repo}', '--lower-ref', lower]
        return self.cmd('suggest', *argv, *[a for r in revs for a in ('--commit', r)])

    def record(self, situation, *extra, cid='C-1', revs=('HEAD',)):
        """record of the commits with a situation."""
        argv = ['--id', cid, '--key', 'acme/billing-api', '--clone', f'acme/billing-api={self.repo}', '--summary',
                'The total keeps its cents', '--situation', situation, '--lower-ref', 'qa', *extra]  # fmt: skip
        return self.cmd('record', *argv, *[a for r in revs for a in ('--commit', r)])

    def guide(self, text):
        """Appends text to the guide of acme."""
        path = self.dir / 'acme' / f'{WORK}.md'
        path.write_text(path.read_text(encoding='utf-8') + text, encoding='utf-8')


class TestSuggest(Repo):
    """The analysis of the lower branch (BR-4, AC-2)."""

    def test_merge_when_the_lower_branch_did_not_touch_the_files(self):
        """AC-2: qa changed another file only: merge, the changelog left out of the files."""
        self.on_qa('docs: readme', README__md='# billing-api\n\nMore.\n')
        code, out, _ = self.suggest('HEAD')
        self.assertEqual(code, 0)
        self.assertIn('; files: src/total.js\n', out)
        self.assertIn('suggested: merge\n', out)
        self.assertIn(f'reason: qa changed none of its files since the fix base (their common commit {self.base[:12]})',
                      out)  # fmt: skip
        self.assertNotIn('lower:', out)

    def test_adapt_with_the_lower_commits(self):
        """AC-2: qa changed src/total.js otherwise: adapt, naming that commit."""
        sha = self.on_qa('feat(total): skip null lines', src__total__js=NULLS)
        code, out, _ = self.suggest('HEAD')
        self.assertEqual(code, 0)
        self.assertIn('suggested: adapt\n', out)
        self.assertIn('reason: qa changed src/total.js since the fix base', out)
        self.assertIn(': 1 commit\n', out)
        self.assertIn(f'lower: {sha[:12]} feat(total): skip null lines\n', out)

    def test_already_fixed_when_the_lower_branch_holds_the_change(self):
        """AC-2: qa holds the same change: already-fixed; the clone's index and working tree untouched."""
        self.on_qa('fix(total): cents too', src__total__js=CENTS)
        status = self.vc.status()
        code, out, _ = self.suggest('HEAD')
        self.assertEqual(code, 0)
        self.assertIn('suggested: already-fixed\n', out)
        self.assertIn('its patch applies in reverse on qa', out)
        self.assertEqual(self.vc.status(), status)

    def test_a_base_that_is_not_an_ancestor_of_the_lower_branch(self):
        """The fix base is a version commit of main qa never had: counted from their merge-base."""
        self.vc.switch('main')
        version = self.vc.commit('chore(release): v1.0.1', CHANGELOG__md='# x\n\n## 1.0.1\n')
        self.vc.switch('fix-main/later', create=True)
        fix = self.vc.commit('fix(total): cents', src__total__js=CENTS)
        self.create('acme/billing-api=' + version, branch='fix-main/later', work='2026-12-06-later')
        argv = ['--clone', f'acme/billing-api={self.repo}', '--lower-ref', 'qa', '--commit', fix]
        code, out, _ = self.cmd('suggest', *argv, work='2026-12-06-later')
        self.assertEqual(code, 0)
        self.assertIn(f'suggested: merge\nreason: qa changed none of its files since the fix base (their common commit '
                      f'{self.base[:12]})', out)  # fmt: skip

    def test_a_merge_of_the_lower_branch_is_not_one_of_its_commits(self):
        """The lower commits are those that changed the files, never a merge of qa, even one whose tree differs from
        both its sides."""
        self.vc.switch('qa')
        self.vc.switch('side', create=True)
        side = self.vc.commit('feat(total): skip null lines', src__total__js=NULLS)
        self.vc.switch('qa')
        self.vc.commit('docs: readme', README__md='# billing-api\n\nMore.\n')
        self.vc.merge('side', 'Merge side into qa', src__total__js=NULLS + '// merged\n')
        self.vc.switch(BRANCH)
        out = self.suggest('HEAD')[1]
        self.assertIn('suggested: adapt\n', out)
        self.assertIn(': 1 commit\n', out)
        self.assertEqual([line for line in out.splitlines() if line.startswith('lower:')],
                         [f'lower: {side[:12]} feat(total): skip null lines'])  # fmt: skip

    def test_the_migration_folder_in_the_repository_is_no_correction(self):
        """The records kept in the repository they fix (the maintenance): their files are left out of a correction,
        and a commit of them alone is none."""
        inner = self.repo / 'migration'
        shutil.copytree(self.dir, inner, dirs_exist_ok=True)
        argv = ['--dir', str(inner), '--work', WORK, '--clone', f'acme/billing-api={self.repo}', '--lower-ref', 'qa']
        self.vc.commit('fix(total): negative totals', src__total__js=CENTS + '// negative\n',
                       migration__notes__md='x\n')  # fmt: skip
        code, out, _ = run('suggest', *argv, '--commit', 'HEAD')
        self.assertEqual(code, 0)
        self.assertIn('; files: src/total.js\n', out)
        self.vc.commit('chore(migration): record', migration__index__md='y\n')
        code, _, err = run('suggest', *argv, '--commit', 'HEAD')
        self.assertEqual(code, 1)
        self.assertIn('change only changelogs or the migration records', err)

    def test_the_default_lower_ref_and_the_refusals(self):
        """origin/qa of the clone by default; missing: refused; a commit of the base, a changelog alone, no clone."""
        self.vc.set_ref('refs/remotes/origin/qa', 'qa')
        argv = ['--clone', f'acme/billing-api={self.repo}', '--commit', 'HEAD']
        self.assertIn('suggested: merge', self.cmd('suggest', *argv)[1])
        self.vc.delete_ref('refs/remotes/origin/qa')
        code, _, err = self.cmd('suggest', *argv)
        self.assertEqual(code, 1)
        self.assertIn('the lower ref refs/remotes/origin/qa is not a commit', err)
        code, _, err = self.suggest(self.base)
        self.assertEqual(code, 1)
        self.assertIn('is not a commit of the fix', err)
        self.vc.commit('docs: changelog', CHANGELOG__md='# x\n\n- Cents, said better.\n')
        code, _, err = self.suggest('HEAD')
        self.assertEqual(code, 1)
        self.assertIn('change only changelogs', err)
        self.assertEqual(self.cmd('suggest', '--commit', 'HEAD')[0], 2)
        self.assertEqual(self.cmd('suggest', '--key', 'globex/shop', '--commit', 'HEAD')[0], 1)


class TestRecord(Repo):
    """The record of a correction (BR-3, BR-5, AC-3)."""

    def test_a_situation_needs_its_section_and_another_one_its_reason(self):
        """AC-3: adapt with no section, or a situation other than the suggested one with no reason: exit 1, the index
        unchanged; with them, the entry holds its commits, files, suggestion, situation and time."""
        lower = self.on_qa('feat(total): skip null lines', src__total__js=NULLS)
        before = self.raw()
        code, _, err = self.record('adapt')
        self.assertEqual(code, 1)
        self.assertIn(f'C-1 (adapt): no section "## C-1: <summary>" in acme/{WORK}.md', err)
        self.assertEqual(self.raw(), before)
        self.guide('\n## C-1: The total keeps its cents\n\n')
        code, _, err = self.record('adapt')
        self.assertEqual(code, 1)
        self.assertIn('its section in', err)
        code, _, err = self.record('merge')
        self.assertEqual(code, 1)
        self.assertIn('the situation merge is not the suggested one (adapt', err)
        self.assertEqual(self.raw(), before)
        self.guide('- src/total.js: qa skips null lines; round the sum after that loop.\n')
        code, out, err = self.record('adapt')
        self.assertEqual((code, err), (0, ''))
        self.assertIn(f'file: index.json\nfile: acme/{WORK}.md\nevent: record C-1\n', out)
        item = self.index()['fixes'][WORK]['corrections'][0]
        self.assertEqual(item['commits'], [self.fix])
        self.assertEqual(item['files'], ['src/total.js'])
        self.assertEqual((item['situation'], item['reason'], item['recordedAt']), ('adapt', None, NOW))
        self.assertEqual(item['suggested']['lowerCommits'], [{'sha': lower, 'subject': 'feat(total): skip null lines'}])
        code, out, _ = self.record('merge', '--reason', 'the null lines never reach the total in qa')
        self.assertEqual(code, 0)
        self.assertIn('recorded: C-1 acme/billing-api merge (suggested adapt)', out)
        fix = self.index()['fixes'][WORK]
        self.assertEqual(len(fix['corrections']), 1)
        self.assertEqual(fix['corrections'][0]['reason'], 'the null lines never reach the total in qa')
        records = [h for h in fix['history'] if h['event'] == 'record C-1']
        self.assertEqual([h['correction']['situation'] for h in records], ['adapt', 'merge'])

    def test_already_fixed_needs_its_section(self):
        """AC-3, BR-5: already-fixed as suggested with no section, or an empty one: exit 1, the index unchanged; with
        where qa holds the fix: recorded."""
        self.on_qa('fix(total): cents too', src__total__js=CENTS)
        before = self.raw()
        code, _, err = self.record('already-fixed')
        self.assertEqual(code, 1)
        self.assertIn(f'C-1 (already-fixed): no section "## C-1: <summary>" in acme/{WORK}.md: write it first (where '
                      'qa already holds the fix)', err)  # fmt: skip
        self.assertEqual(self.raw(), before)
        self.guide('\n## C-1: The total keeps its cents\n\n')
        code, _, err = self.record('already-fixed')
        self.assertEqual(code, 1)
        self.assertIn('C-1 (already-fixed): its section in', err)
        self.assertEqual(self.raw(), before)
        self.guide('- src/total.js: qa rounds the total since fix(total): cents too.\n')
        code, out, err = self.record('already-fixed')
        self.assertEqual((code, err), (0, ''))
        self.assertIn('recorded: C-1 acme/billing-api already-fixed\n', out)
        self.assertEqual(self.index()['fixes'][WORK]['corrections'][0]['situation'], 'already-fixed')

    def test_merge_needs_no_section_and_the_order_of_ids(self):
        """merge as suggested: recorded with no section; C-2 before C-10, a correction of two commits."""
        second = self.vc.commit('fix(total): rounding', src__total__js=CENTS.replace('100', '100.0'))
        self.vc.commit('fix(total): negative totals', src__total__js=CENTS.replace('100', '100.0') + '// negative\n')
        self.assertEqual(self.record('merge', cid='C-10', revs=('HEAD',))[0], 0)
        self.assertEqual(self.record('merge', cid='C-2', revs=(second, self.fix))[0], 0)
        items = self.index()['fixes'][WORK]['corrections']
        self.assertEqual([c['id'] for c in items], ['C-2', 'C-10'])
        self.assertEqual(items[0]['commits'], [self.fix, second])

    def test_a_commit_belongs_to_exactly_one_correction(self):
        """BR-3: a commit already in another correction: refused, nothing written; the same id again: allowed."""
        self.assertEqual(self.record('merge', cid='C-1')[0], 0)
        before = self.raw()
        code, _, err = self.record('merge', cid='C-2')
        self.assertEqual(code, 1)
        self.assertIn(f'C-2: {self.fix[:12]} is already in C-1: a commit belongs to exactly one correction', err)
        self.assertEqual(self.raw(), before)
        self.assertEqual(self.record('merge', cid='C-1')[0], 0)

    def test_step_notes_are_not_the_instructions_of_a_section(self):
        """An adapt section holding only "### Step" notes is empty: refused."""
        self.on_qa('feat(total): skip null lines', src__total__js=NULLS)
        self.guide('\n## C-1: The total keeps its cents\n\n### Step qa\n\nKept the guard.\n')
        code, _, err = self.record('adapt')
        self.assertEqual(code, 1)
        self.assertIn('its section in', err)

    def test_refusals_of_a_record(self):
        """A bad id or summary: usage; published with no outcome: recorded again (a correction committed after the
        version commit); once an outcome is recorded, and once done: refused."""
        self.assertEqual(self.record('merge', cid='C-0')[0], 2)
        self.assertEqual(self.cmd('record', '--id', 'C-1', '--summary', ' ', '--situation', 'merge', '--commit',
                                  'HEAD', '--clone', f'acme/billing-api={self.repo}')[0], 2)  # fmt: skip
        self.cmd('status', 'published')
        self.assertEqual(self.record('merge')[0], 0)
        late = self.vc.commit('fix(total): negative totals', src__total__js=CENTS + '// negative\n')
        self.assertEqual(self.record('merge', cid='C-2', revs=(late,))[0], 0)
        self.assertEqual(self.cmd('outcome', '--id', 'C-1', '--step', 'qa', 'merged')[0], 0)
        before = self.raw()
        code, _, err = self.record('merge', cid='C-2', revs=(late,))
        self.assertEqual(code, 1)
        self.assertIn('the way down of 2026-12-05-total-cents began (an outcome is recorded)', err)
        self.cmd('status', 'done')
        code, _, err = self.record('merge', cid='C-2', revs=(late,))
        self.assertEqual(code, 1)
        self.assertIn('is done: a correction is recorded until its way down begins', err)
        self.assertEqual(json.loads(before)['fixes'][WORK]['corrections'], self.index()['fixes'][WORK]['corrections'])


class TestOutcomeCheckShow(Repo):
    """The outcomes of the way down, the gaps, the guide."""

    def setUp(self):
        """A correction recorded as adapt."""
        super().setUp()
        self.on_qa('feat(total): skip null lines', src__total__js=NULLS)
        self.guide('\n## C-1: The total keeps its cents\n\n- src/total.js: round after the loop.\n')
        self.assertEqual(self.record('adapt')[0], 0)

    def test_an_adapted_step_needs_its_notes(self):
        """adapted with no notes: refused; with them, recorded; a step of no fix: usage; a correction unknown."""
        before = self.raw()
        code, _, err = self.cmd('outcome', '--id', 'C-1', '--step', 'qa', 'adapted')
        self.assertEqual(code, 1)
        self.assertIn('no notes under "### Step qa"', err)
        self.assertEqual(self.raw(), before)
        self.guide('\n### Step qa\n\nKept the null-line guard, rounded after it.\n')
        code, out, _ = self.cmd('outcome', '--id', 'C-1', '--step', 'qa', 'adapted')
        self.assertEqual(code, 0)
        self.assertIn('event: outcome C-1 qa adapted', out)
        self.assertEqual(self.cmd('outcome', '--id', 'C-1', '--step', 'developer', 'merged')[0], 0)
        want = {'qa': {'outcome': 'adapted', 'at': NOW}, 'developer': {'outcome': 'merged', 'at': NOW}}
        self.assertEqual(self.index()['fixes'][WORK]['corrections'][0]['outcomes'], want)
        self.assertEqual(self.cmd('outcome', '--id', 'C-1', '--step', 'main', 'merged')[0], 2)
        self.assertEqual(self.cmd('outcome', '--id', 'C-9', '--step', 'qa', 'merged')[0], 1)
        self.cmd('status', 'done')
        self.assertEqual(self.cmd('outcome', '--id', 'C-1', '--step', 'qa', 'merged')[0], 1)

    def test_check_names_the_commits_in_no_correction(self):
        """A code commit in no correction: a gap; a version commit, a changelog alone, the migration folder: not."""
        clone = ['--clone', f'acme/billing-api={self.repo}']
        code, out, _ = self.cmd('check', *clone)
        self.assertEqual(code, 0)
        self.assertIn(f'ok: {WORK}: 1 corrections recorded, no gap', out)
        self.vc.commit('chore(release): v1.0.1', src__version__txt='1.0.1\n')
        self.vc.commit('docs: changelog', CHANGELOG__md='# x\n\n- Cents, said better.\n')
        self.vc.commit('docs(migration): notes', migration__notes__md='x\n')
        inner = self.repo / 'migration'
        argv = ['check', '--dir', str(inner), '--work', WORK, *clone]
        shutil.copytree(self.dir, inner, dirs_exist_ok=True)
        self.assertEqual(run(*argv)[0], 0)
        late = self.vc.commit('fix(total): negative totals', src__total__js=CENTS + '// negative\n')
        code, out, _ = run(*argv, '--clone', f'globex/shop={self.repo}')
        self.assertEqual(code, 1)
        self.assertIn(f'migration: acme/billing-api: {late[:12]} fix(total): negative totals: in no correction', out)
        self.assertIn('migration: acme/billing-api: ', out)
        self.assertNotIn('notes', out)
        self.assertIn('migration: globex/shop: not a repository of the record', out)

    def test_check_names_no_merge_of_the_fix_branch(self):
        """The fix branch merged a branch of its own: its commit is in a correction, the merge (which changes that
        file against its first parent) is no commit of the fix, never named in no correction."""
        self.vc.switch('fix-side', create=True)
        side = self.vc.commit('fix(total): rounding', src__round__js='// round\n')
        self.vc.switch(BRANCH)
        self.vc.commit('docs: changelog', CHANGELOG__md='# x\n\n- Cents, said better.\n')
        self.vc.merge('fix-side', 'Merge fix-side into the fix')
        self.assertEqual(self.record('merge', cid='C-2', revs=(side,))[0], 0)
        code, out, _ = self.cmd('check', '--clone', f'acme/billing-api={self.repo}')
        self.assertEqual(code, 0, out)
        self.assertNotIn('in no correction', out)

    def test_check_names_a_commit_in_two_corrections(self):
        """A hand edit that puts a commit in two corrections: check names it."""
        data = self.index()
        twin = dict(data['fixes'][WORK]['corrections'][0], id='C-2', situation='adapt')
        data['fixes'][WORK]['corrections'].append(twin)
        (self.dir / 'index.json').write_text(fm.dump(data), encoding='utf-8')
        code, out, _ = self.cmd('check')
        self.assertEqual(code, 1)
        self.assertIn(f'migration: acme/billing-api: {self.fix[:12]} is in more than one correction (C-1, C-2)', out)

    def test_check_names_the_guide_gaps(self):
        """A guide removed: its gap and the section's; an adapted outcome whose notes were removed later; an
        already-fixed correction with no section."""
        self.guide('\n### Step qa\n\nNotes.\n')
        self.cmd('outcome', '--id', 'C-1', '--step', 'qa', 'adapted')
        path = self.dir / 'acme' / f'{WORK}.md'
        path.write_text(path.read_text(encoding='utf-8').replace('\nNotes.\n', ''), encoding='utf-8')
        code, out, _ = self.cmd('check')
        self.assertEqual(code, 1)
        self.assertIn('migration: C-1 adapted on qa: no notes under "### Step qa"', out)
        path.unlink()
        out = self.cmd('check')[1]
        self.assertIn(f'migration: acme/billing-api: its guide acme/{WORK}.md is missing', out)
        self.assertIn(f'migration: C-1 (adapt): its guide acme/{WORK}.md is missing', out)
        self.assertIn('no section in', self.cmd('show')[1])
        data = self.index()
        data['fixes'][WORK]['corrections'][0].update(situation='already-fixed', reason='qa holds it', outcomes={})
        (self.dir / 'index.json').write_text(fm.dump(data), encoding='utf-8')
        write(path, '# The guide\n')
        code, out, _ = self.cmd('check')
        self.assertEqual(code, 1)
        self.assertIn(f'migration: C-1 (already-fixed): no section "## C-1: <summary>" in acme/{WORK}.md\n', out)

    def test_corrections_are_the_rows_the_flow_reads(self):
        """The status line, then a row per correction with its outcome on the step; by key, every step, no record."""
        self.cmd('outcome', '--id', 'C-1', '--step', 'qa', 'merged')
        code, out, err = self.cmd('corrections', '--key', 'acme/billing-api', '--step', 'qa')
        self.assertEqual((code, err), (0, ''))
        rows = 'status\topen\tmain\tqa\ncorrection\tC-1\tacme/billing-api\tadapt\tmerged\tsrc/total.js\n'
        self.assertEqual(out, rows)
        self.assertIn('\tadapt\t-\tsrc/total.js\n', self.cmd('corrections', '--step', 'developer')[1])
        self.assertIn('\tadapt\t-\tsrc/total.js\n', self.cmd('corrections')[1])
        self.assertEqual(self.cmd('corrections', '--key', 'globex/shop')[1], 'status\topen\tmain\tqa\n')
        self.assertEqual(self.cmd('corrections', '--step', 'main')[0], 2)
        self.assertEqual(self.cmd('corrections', work='2026-12-06-other-fix'), (0, 'status\tnone\n', ''))

    def test_show_is_the_guide_of_the_way_down(self):
        """The fix, then per correction its situation, commits, files, lower commits, outcomes and section."""
        self.cmd('outcome', '--id', 'C-1', '--step', 'qa', 'merged')
        code, out, _ = self.cmd('show')
        self.assertEqual(code, 0)
        self.assertIn(f'fix {WORK}: {BRANCH}, main -> qa, status open\n', out)
        self.assertIn('C-1 acme/billing-api: adapt: The total keeps its cents\n', out)
        self.assertIn(f'  commits: {self.fix[:12]}\n  files: src/total.js\n', out)
        self.assertIn('  lower: ', out)
        self.assertIn(f'  step qa: merged at {NOW}\n', out)
        self.assertIn('    - src/total.js: round after the loop.\n', out)


class TestCommitLibrary(Repo):
    """scripts/lib/flow-migration.sh: each write committed alone in the repository of the folder (BR-2, AC-3)."""

    def setUp(self):
        """A custom/ repository holding the migration folder, another change of it left uncommitted."""
        super().setUp()
        self.custom = self.tmp / 'custom'
        self.custom.mkdir()
        git(self.custom, 'init', '-q', '-b', 'developer')
        commit(self.custom, 'base', README__md='# custom\n')
        write(self.custom / 'README.md', '# custom\n\nNot committed.\n')

    def lib(self, *argv):
        """Runs migration_write of the library; returns (exit code, output)."""
        script = f'. "{SCRIPTS}/lib/flow-migration.sh"; MIGRATION_TRAILER="${{TRAILER:-}}"; migration_write "$@"; ' \
                 'rc=$?; echo "commit=$MIGRATION_COMMIT"; exit $rc'  # fmt: skip
        done = subprocess.run(['bash', '-c', script, 'lib', str(SCRIPTS / 'flow-migration.py'), str(self.custom),
                               'migration', WORK, *argv], capture_output=True, text=True, check=False)  # fmt: skip
        return done.returncode, done.stdout + done.stderr

    def test_each_write_is_one_commit_of_its_files_alone(self):
        """create, then record: two commits titled chore(migration), each of the index and that guide alone; a refusal
        commits nothing; a read writes nothing; the other change of custom/ stays as it was."""
        code, out = self.lib('create', '--branch', BRANCH, '--repo', f'acme/billing-api={self.base}')
        self.assertEqual(code, 0, out)
        self.assertIn(f'chore(migration): create {WORK}', out)
        self.assertNotIn('file:', out)
        self.assertEqual(git(self.custom, 'log', '-1', '--format=%s'), f'chore(migration): create {WORK}')
        self.assertEqual(git(self.custom, 'show', '--format=', '--name-only', 'HEAD').splitlines(),
                         ['migration/acme/2026-12-05-total-cents.md', 'migration/index.json'])  # fmt: skip
        head = git(self.custom, 'rev-parse', 'HEAD')
        clone = ['--clone', f'acme/billing-api={self.repo}', '--lower-ref', 'qa', '--commit', 'HEAD']
        self.on_qa('feat(total): skip null lines', src__total__js=NULLS)
        code, out = self.lib('record', '--id', 'C-1', '--summary', 'Cents', '--situation', 'adapt', *clone)
        self.assertEqual(code, 1)
        self.assertIn('refused: C-1 (adapt)', out)
        self.assertEqual(git(self.custom, 'rev-parse', 'HEAD'), head)
        guide = self.custom / 'migration' / 'acme' / f'{WORK}.md'
        write(guide, guide.read_text(encoding='utf-8') + '\n## C-1: Cents\n\n- src/total.js: x\n')
        with mock.patch.dict(os.environ, {'TRAILER': '[#automatic-agent-commit]'}):
            code, out = self.lib('record', '--id', 'C-1', '--summary', 'Cents', '--situation', 'adapt', *clone)
        self.assertEqual(code, 0, out)
        self.assertEqual(git(self.custom, 'log', '-1', '--format=%B'),
                         f'chore(migration): record C-1 {WORK}\n\n[#automatic-agent-commit]')  # fmt: skip
        self.assertEqual(git(self.custom, 'show', '--format=', '--name-only', 'HEAD').splitlines(),
                         ['migration/acme/2026-12-05-total-cents.md', 'migration/index.json'])  # fmt: skip
        self.assertEqual(git(self.custom, 'status', '--porcelain'), 'M README.md')
        head = git(self.custom, 'rev-parse', 'HEAD')
        code, out = self.lib('show')
        self.assertEqual(code, 0)
        self.assertIn('commit=\n', out)
        self.assertEqual(git(self.custom, 'rev-parse', 'HEAD'), head)


# The product's command in a throwaway workspace: logs its arguments; --dry-run record <work>/<name> prints
# records/<name> and exits with record-rc (0 when absent); leave logs the files of the commit it judges and refuses
# when leave-refuses exists.
COMMAND_STUB = r"""#!/usr/bin/env bash
root="$(cd "$(dirname "$0")/.." && pwd)"
printf '%s\n' "$*" >>"$root/cmds.log"
case "$1 $2" in
  "--dry-run record")
    rc="$(cat "$root/record-rc" 2>/dev/null || echo 0)"
    [ "$rc" != 0 ] || cat "$root/records/${3##*/}" 2>/dev/null
    exit "$rc"
    ;;
esac
if [ "$1" = leave ]; then
  git -C "$2" ls-tree -r --name-only "$3" | sed 's/^/scanned: /' >>"$root/cmds.log"
  git -C "$2" show "$3:migration/index.json" >"$root/scanned-index" 2>/dev/null
  if [ -e "$root/leave-refuses" ]; then
    printf 'refused: a secret in the commits that would leave\nRuleID: generic-api-key\n'
    exit 1
  fi
  echo "clean"
  exit 0
fi
exit 2
"""


@unittest.skipUnless(HAS_GIT, 'git is not installed')
class TestRecordAndScanLibrary(unittest.TestCase):
    """scripts/lib/flow-migration.sh after the switch: the clone's record read through the product's command (the older
    keys only when it cannot be read), and the secret scan of the records committed in custom/ by its leave check."""

    def setUp(self):
        """A workspace with the command's stub, two clones of a work on a work branch and custom/ on a work branch."""
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        patcher = mock.patch.dict(os.environ, GIT_ENV)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.root = self.tmp / 'ws'
        write(self.root / 'scripts' / 'aiwp-cmds.sh', COMMAND_STUB)
        clones = self.root / '.work' / 'clones' / WORK
        self.fix = clones / 'acme--billing-api'
        self.other = clones / 'notes'
        for clone in (self.fix, self.other):
            clone.mkdir(parents=True)
            git(clone, 'init', '-q', '-b', 'work')
            commit(clone, 'base', README__md='# x\n')
        self.start = git(self.fix, 'rev-parse', 'HEAD')
        src = self.root / 'projects' / 'acme' / 'billing-api'
        write(self.root / 'records' / 'acme--billing-api', f'branch={BRANCH}\nsource={src}\nstart={self.start}\n')
        write(self.root / 'records' / 'notes', f'branch=feat/notes\nsource={self.root}/projects/notes\n')
        self.custom = self.root / 'custom'
        self.custom.mkdir()
        git(self.custom, 'init', '-q', '-b', 'work')
        self.head = commit(self.custom, 'base', README__md='# custom\n')

    def lib(self, script, **env):
        """Runs a script with the library sourced and root set to the workspace; returns (exit code, stdout, stderr)."""
        done = subprocess.run(['bash', '-c', f'. "{SCRIPTS}/lib/flow-migration.sh"; root="$1"; {script}', 'lib',
                               str(self.root)], capture_output=True, text=True, check=False,
                              env={**os.environ, **env})  # fmt: skip
        return done.returncode, done.stdout, done.stderr

    def log(self):
        """What the command's stub logged."""
        path = self.root / 'cmds.log'
        return path.read_text(encoding='utf-8') if path.exists() else ''

    def test_repos_and_base_read_the_record_through_the_command(self):
        """The fix clone listed with its key from the record's source, the other branch left out; its base is the
        record's start; each read with nothing written (--dry-run record <work>/<name>)."""
        code, out, err = self.lib(f'migration_repos "$root" {WORK}; migration_base "$1/.work/clones/{WORK}/'
                                  f'acme--billing-api" main "$root"')  # fmt: skip
        self.assertEqual((code, err), (0, ''))
        self.assertEqual(out, f'acme/billing-api\t{self.fix}\t{BRANCH}\n{self.start}\n')
        self.assertIn(f'--dry-run record {WORK}/acme--billing-api\n', self.log())
        self.assertIn(f'--dry-run record {WORK}/notes\n', self.log())

    def test_older_keys_only_when_the_record_cannot_be_read(self):
        """The command that cannot read the record (exit 2): the older aiwp.branch, aiwp.source and aiwp.start; one
        that says the folder is no work branch path (exit 1): nothing, the older keys never read."""
        git(self.fix, 'config', 'aiwp.branch', 'fix-qa/old-way')
        git(self.fix, 'config', 'aiwp.source', str(self.root / 'custom'))
        git(self.fix, 'config', 'aiwp.start', self.start)
        write(self.root / 'record-rc', '2\n')
        script = f'migration_repos "$root" {WORK}; migration_base "$1/.work/clones/{WORK}/acme--billing-api" qa "$root"'
        code, out, _ = self.lib(script)
        self.assertEqual(code, 0)
        self.assertEqual(out, f'custom\t{self.fix}\tfix-qa/old-way\n{self.start}\n')
        write(self.root / 'record-rc', '1\n')
        code, out, _ = self.lib(f'migration_repos "$root" {WORK}')
        self.assertEqual((code, out), (0, ''))

    def test_a_start_key_given_is_read_and_the_command_is_not(self):
        """MIGRATION_START_KEY set (the unified command sets branch.<branch>.start): that key, no record read."""
        git(self.fix, 'config', f'branch.{BRANCH}.start', self.start)
        code, out, _ = self.lib(f'migration_base "$1/.work/clones/{WORK}/acme--billing-api" main "$root"',
                                MIGRATION_START_KEY=f'branch.{BRANCH}.start')  # fmt: skip
        self.assertEqual((code, out), (0, f'{self.start}\n'))
        self.assertEqual(self.log(), '')

    def test_the_records_are_scanned_by_leave_before_their_commit(self):
        """The scan judges a commit on HEAD of custom/ that no ref names, holding the records as on disk: clean, the
        write commits them alone; refused, they stay written and not committed, the why said; HEAD, custom/'s own
        index and its other change untouched by the scan."""
        write(self.custom / 'README.md', '# custom\n\nNot committed.\n')
        scan = 'MIGRATION_SCAN=(migration_scan_custom "$root"); '
        write_records = (f'{scan}migration_write "{SCRIPTS}/flow-migration.py" "$root/custom" migration {WORK} create '
                         f'--branch {BRANCH} --repo acme/billing-api={self.start}')  # fmt: skip
        (self.root / 'leave-refuses').touch()
        code, out, _ = self.lib(write_records)
        self.assertEqual(code, 0, out)
        self.assertIn('attention: migration: a secret in the commits that would leave: ', out)
        self.assertIn('stay written in', out)
        self.assertEqual(git(self.custom, 'rev-parse', 'HEAD'), self.head)
        self.assertEqual(git(self.custom, 'status', '--porcelain'), 'M README.md\n?? migration/')
        leave = [line for line in self.log().splitlines() if line.startswith('leave ')]
        self.assertEqual(len(leave), 1)
        words = leave[0].split()
        self.assertEqual((words[1], words[3:]), (str(self.custom), ['--not', self.head]))
        self.assertEqual(git(self.custom, 'rev-parse', f'{words[2]}^'), self.head)
        self.assertIn('scanned: migration/index.json\n', self.log())
        self.assertIn('scanned: README.md\n', self.log())
        self.assertEqual((self.root / 'scanned-index').read_bytes(),
                         (self.custom / 'migration' / 'index.json').read_bytes())  # fmt: skip
        self.assertEqual(git(self.custom, 'for-each-ref', '--contains', words[2]), '')
        code, out, err = self.lib(f'{scan}migration_scan_custom "$root" migration/index.json')
        self.assertEqual((code, out), (1, 'a secret in the commits that would leave\n'))
        self.assertEqual(err, 'RuleID: generic-api-key\n')
        (self.root / 'leave-refuses').unlink()
        shutil.rmtree(self.custom / 'migration')
        code, out, _ = self.lib(write_records)
        self.assertEqual(code, 0, out)
        self.assertIn(f'chore(migration): create {WORK}', out)
        self.assertEqual(git(self.custom, 'show', '--format=', '--name-only', 'HEAD').splitlines(),
                         ['migration/acme/2026-12-05-total-cents.md', 'migration/index.json'])  # fmt: skip
        self.assertEqual(git(self.custom, 'status', '--porcelain'), 'M README.md')


class TestSuggestModel(TestSuggest):
    """TestSuggest on the model of git."""

    BACKEND = 'model'


class TestRecordModel(TestRecord):
    """TestRecord on the model of git."""

    BACKEND = 'model'


class TestOutcomeCheckShowModel(TestOutcomeCheckShow):
    """TestOutcomeCheckShow on the model of git."""

    BACKEND = 'model'


class TestGitFailures(Repo):
    """What the reads do when git fails or cannot run, on the model of git."""

    BACKEND = 'model'

    def test_a_git_that_fails_is_a_refusal(self):
        """read-tree, diff-tree, a merge-base with no commit in common: refused, naming what failed."""
        for command, want in (('read-tree', 'the tree of'), ('diff-tree', 'git diff-tree')):
            self.vc.fail = {command}
            code, _, err = self.suggest('HEAD')
            self.assertEqual(code, 1, command)
            self.assertIn(want, err)
        self.vc.fail = set()
        self.vc.switch('orphan', create=True)
        self.vc.refs['refs/heads/orphan'] = None
        self.vc.commits['f' * 40] = {'parents': [], 'tree': {}, 'subject': 'orphan'}
        self.vc.order.append('f' * 40)
        self.vc.refs['refs/heads/orphan'] = 'f' * 40
        self.vc.switch(BRANCH)
        code, _, err = self.suggest('HEAD', lower='orphan')
        self.assertEqual(code, 1)
        self.assertIn('have no commit in common', err)

    def test_git_that_cannot_run_and_a_folder_that_is_no_repository(self):
        """git missing: refused; a --clone that is no repository: usage; the migration folder outside: no prefix."""
        with mock.patch.object(fm, 'git_env', REAL_GIT_ENV):
            with mock.patch.object(fm.subprocess, 'run', side_effect=OSError('no git')):
                code, _, err = self.suggest('HEAD')
        self.assertEqual(code, 1)
        self.assertIn('git could not run', err)
        self.vc.fail = {'rev-parse'}
        code, _, err = self.suggest('HEAD')
        self.assertEqual(code, 2)
        self.assertIn('--repo is not a git repository', err)
        self.assertEqual(fm.migration_prefix(str(self.dir), str(self.repo)), '')
        self.vc.fail = set()
        self.assertEqual(fm.migration_prefix(str(self.dir), str(self.repo)), '')
        self.assertEqual(fm.migration_prefix(str(self.repo), str(self.repo)), '')
        self.assertEqual(fm.migration_prefix(str(self.repo / 'migration'), str(self.repo)), 'migration/')

    def test_a_commit_given_twice_and_an_empty_patch(self):
        """The same commit twice: once; a commit that changes none of the files: no patch, so no reverse."""
        code, out, _ = self.suggest('HEAD', self.fix)
        self.assertEqual(code, 0)
        self.assertIn(f'correction: acme/billing-api: {self.fix[:12]};', out)
        readme = self.vc.commit('docs: readme', README__md='# billing-api\n\nMore.\n')
        self.assertFalse(fm.applies_in_reverse(fm.Reader(str(self.repo)), self.base, [readme], ['src/total.js']))

    def test_the_options_of_the_repositories(self):
        """A bad --clone, a fix of two repositories with no --key, a key of no --clone."""
        self.assertEqual(self.cmd('suggest', '--clone', 'acme/billing-api', '--commit', 'HEAD')[0], 2)
        self.create('acme/billing-web=' + self.base)
        code, _, err = self.cmd('suggest', '--clone', f'acme/billing-api={self.repo}', '--commit', 'HEAD')
        self.assertEqual(code, 2)
        self.assertIn('--key: the fix has several repositories', err)
        code, _, err = self.cmd('suggest', '--key', 'acme/billing-web', '--clone', f'acme/billing-api={self.repo}',
                                '--commit', 'HEAD')  # fmt: skip
        self.assertEqual(code, 2)
        self.assertIn('no --clone acme/billing-web=<clone path>', err)


class TestFiles(Folder):
    """The index and the guide as files."""

    def test_an_index_that_is_no_regular_file_and_a_failed_write(self):
        """index.json a folder: refused; a write that fails leaves no temporary file behind."""
        (self.dir / 'index.json').mkdir(parents=True)
        code, _, err = self.cmd('show')
        self.assertEqual(code, 1)
        self.assertIn('is not a regular file', err)
        target = self.tmp / 'out' / 'index.json'
        with mock.patch.object(fm.os, 'replace', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                fm.write_file(str(target), 'x')
        self.assertEqual(list((self.tmp / 'out').iterdir()), [])

    def test_the_sections_of_a_guide(self):
        """A heading given twice: the first; a step's notes end at the next sub-heading; no guide: no section."""
        text = ('## C-1: one\n\nfirst\n\n### Step qa\n\nnotes\n\n### Step developer\n\n## C-1: again\n\nsecond\n'
                '## C-10\n')  # fmt: skip
        body = fm.section(text, 'C-1')
        self.assertEqual(fm.instructions(body), ['', 'first', ''])
        self.assertEqual(fm.step_notes(body, 'qa'), ['', 'notes', ''])
        self.assertFalse(fm.filled(fm.step_notes(body, 'developer')))
        self.assertIsNone(fm.step_notes(body, 'main'))
        self.assertEqual(fm.section(text, 'C-10'), [])
        self.assertIsNone(fm.section(text, 'C-2'))
        self.assertIsNone(fm.section(None, 'C-1'))
        self.assertIsNone(fm.read_guide(str(self.dir), 'acme/none.md'))


def correction(cid, outcomes=None):
    """A correction as record writes it, with the outcomes given ({step: outcome})."""
    return {
        'id': cid, 'repo': 'acme/billing-api', 'summary': f'The {cid} correction', 'commits': ['b' * 40],
        'files': ['src/total.js'], 'situation': 'merge', 'reason': None, 'recordedAt': NOW,
        'suggested': {'situation': 'merge', 'reason': 'qa did not touch src/total.js', 'lowerCommits': []},
        'outcomes': {step: {'outcome': done, 'at': NOW} for step, done in (outcomes or {}).items()},
    }  # fmt: skip


class TestMergeDriver(Folder):
    """The merge driver of the index (merge-driver <base> <ours> <theirs> [<path>]): fixes by work, a fix both sides
    changed field by field."""

    def setUp(self):
        """A base index with one fix of main and one correction."""
        super().setUp()
        self.create('acme/billing-api=' + 'a' * 40)
        self.base = self.index()
        self.base['fixes'][WORK]['corrections'] = [correction('C-1')]

    def side(self, name, data):
        """Writes one side of the merge; returns its path."""
        path = self.tmp / name
        path.write_text(fm.dump(data), encoding='utf-8')
        return str(path)

    def merge(self, ours, theirs):
        """Runs the driver on the fixture's base and the two sides; returns (code, merged index or None, stderr)."""
        paths = [self.side('base', self.base), self.side('ours', ours), self.side('theirs', theirs)]
        code, _, err = run('merge-driver', *paths, 'migration/index.json')
        merged = json.loads(Path(paths[1]).read_text(encoding='utf-8')) if code == 0 else None
        return code, merged, err

    def fix_with(self, work, branch='fix-qa/other'):
        """A copy of the base with another fix added (a fix of qa: lower developer)."""
        data = json.loads(fm.dump(self.base))
        fix = json.loads(fm.dump(self.base['fixes'][WORK]))
        fix.update(branch=branch, target='qa', lower='developer', corrections=[])
        fix['repos']['acme/billing-api']['guide'] = f'acme/{work}.md'
        data['fixes'][work] = fix
        return data

    def test_each_side_adds_a_fix(self):
        """The case of a plain text merge's conflict: two fixes added at the same place of the file."""
        ours = self.fix_with('2026-12-06-qa-null')
        theirs = self.fix_with('2026-12-06-main-cents', branch='fix-qa/main-cents')
        code, merged, err = self.merge(ours, theirs)
        self.assertEqual((code, err), (0, ''))
        works = ['2026-12-05-total-cents', '2026-12-06-main-cents', '2026-12-06-qa-null']
        self.assertEqual(sorted(merged['fixes']), works)

    def test_one_side_changes_and_the_other_removes_a_fix(self):
        """A fix only one side changed takes that side; removed on a side that left it: removed; removed on one
        side, changed on the other: a conflict, ours unchanged."""
        ours = json.loads(fm.dump(self.base))
        ours['fixes'][WORK]['status'] = 'published'
        theirs = self.fix_with('2026-12-06-qa-null')
        code, merged, _ = self.merge(ours, theirs)
        self.assertEqual(code, 0)
        self.assertEqual(merged['fixes'][WORK]['status'], 'published')
        gone = {'schema': 1, 'fixes': {}}
        self.assertEqual(self.merge(gone, json.loads(fm.dump(self.base)))[1], gone)
        code, merged, err = self.merge(ours, gone)
        self.assertEqual((code, merged), (1, None))
        self.assertIn(f'fixes.{WORK}: changed on one side and removed on the other', err)
        self.assertEqual(json.loads(Path(self.tmp / 'ours').read_text(encoding='utf-8')), ours)

    def test_a_fix_both_sides_changed(self):
        """The status the furthest, the outcomes by step, the corrections by id, the history appended in time."""
        ours = json.loads(fm.dump(self.base))
        theirs = json.loads(fm.dump(self.base))
        mine, other = ours['fixes'][WORK], theirs['fixes'][WORK]
        mine['status'] = 'done'
        mine['corrections'] = [correction('C-1', {'qa': 'merged'}), correction('C-3')]
        mine['history'].append({'at': '2026-12-07T10:00:00Z', 'event': 'status done'})
        other['status'] = 'published'
        other['corrections'] = [correction('C-1', {'developer': 'merged'}), correction('C-2')]
        other['history'].append({'at': '2026-12-06T10:00:00Z', 'event': 'status published'})
        code, merged, err = self.merge(ours, theirs)
        self.assertEqual((code, err), (0, ''))
        fix = merged['fixes'][WORK]
        self.assertEqual(fix['status'], 'done')
        self.assertEqual([c['id'] for c in fix['corrections']], ['C-1', 'C-2', 'C-3'])
        self.assertEqual(sorted(fix['corrections'][0]['outcomes']), ['developer', 'qa'])
        self.assertEqual([e['event'] for e in fix['history']], ['create', 'status published', 'status done'])

    def test_the_same_outcome_recorded_at_two_times(self):
        """The same outcome of a step recorded on two branches at two times: one fact, the earliest kept; the status
        forward; both histories kept."""
        ours, theirs = json.loads(fm.dump(self.base)), json.loads(fm.dump(self.base))
        mine, other = ours['fixes'][WORK], theirs['fixes'][WORK]
        early, late = '2026-12-06T10:00:00Z', '2026-12-07T10:00:00Z'
        mine['corrections'][0]['outcomes'] = {'qa': {'outcome': 'merged', 'at': early},
                                              'developer': {'outcome': 'merged', 'at': early}}  # fmt: skip
        mine['status'] = 'done'
        mine['history'].append({'at': early, 'event': 'outcome C-1 qa merged'})
        other['corrections'][0]['outcomes'] = {'qa': {'outcome': 'merged', 'at': late}}
        other['status'] = 'published'
        other['history'].append({'at': late, 'event': 'outcome C-1 qa merged'})
        for sides in ((ours, theirs), (theirs, ours)):
            code, merged, err = self.merge(*sides)
            self.assertEqual((code, err), (0, ''))
            fix = merged['fixes'][WORK]
            self.assertEqual(fix['corrections'][0]['outcomes']['qa'], {'outcome': 'merged', 'at': early})
            self.assertEqual(fix['status'], 'done')
            self.assertEqual([e['at'] for e in fix['history'][1:]], [early, late])

    def test_the_status_only_goes_forward_whichever_side(self):
        """Ours published, theirs done: done; the other way round too."""
        for mine, other in (('published', 'done'), ('done', 'published')):
            with self.subTest(ours=mine):
                ours, theirs = json.loads(fm.dump(self.base)), json.loads(fm.dump(self.base))
                ours['fixes'][WORK].update(status=mine, branch='fix-main/ours')
                theirs['fixes'][WORK]['status'] = other
                theirs['fixes'][WORK]['corrections'] = [correction('C-1'), correction('C-2')]
                code, merged, err = self.merge(ours, theirs)
                self.assertEqual((code, err), (0, ''))
                self.assertEqual(merged['fixes'][WORK]['status'], 'done')

    def test_a_merge_that_breaks_a_rule_is_a_conflict(self):
        """Each side valid, their merge not (a fix moved to qa on one side, an outcome on qa on the other): a
        conflict, ours unchanged."""
        ours, theirs = json.loads(fm.dump(self.base)), json.loads(fm.dump(self.base))
        ours['fixes'][WORK].update(branch='fix-qa/total-cents', target='qa', lower='developer')
        theirs['fixes'][WORK]['corrections'] = [correction('C-1', {'qa': 'merged'})]
        code, merged, err = self.merge(ours, theirs)
        self.assertEqual((code, merged), (1, None))
        self.assertIn('the merge of migration/index.json is not a valid migration index', err)
        self.assertIn('outcomes.qa: not a step of a fix of qa', err)
        self.assertEqual(json.loads(Path(self.tmp / 'ours').read_text(encoding='utf-8')), ours)

    def test_the_conflicts(self):
        """A field changed two ways, an outcome two ways, a rewritten history, a correction changed and removed."""
        cases = {
            'the summary': lambda fix, value: fix['corrections'][0].update(summary=value),
            'an outcome': lambda fix, value: fix['corrections'][0]['outcomes'].update(qa={'outcome': value, 'at': NOW}),
            'the history': lambda fix, value: fix['history'][0].update(event=value),
            'the branch': lambda fix, value: fix.update(branch=f'fix-main/{value}'),
        }  # fmt: skip
        for what, change in cases.items():
            with self.subTest(what):
                ours, theirs = json.loads(fm.dump(self.base)), json.loads(fm.dump(self.base))
                values = ('merged', 'adapted') if what == 'an outcome' else ('one', 'two')
                change(ours['fixes'][WORK], values[0])
                change(theirs['fixes'][WORK], values[1])
                code, _, err = self.merge(ours, theirs)
                self.assertEqual(code, 1)
                self.assertTrue(err.startswith('conflict: migration/index.json: fixes.'), err)
        ours, theirs = json.loads(fm.dump(self.base)), json.loads(fm.dump(self.base))
        ours['fixes'][WORK]['corrections'] = []
        theirs['fixes'][WORK]['corrections'][0]['summary'] = 'changed'
        theirs['fixes'][WORK]['status'] = 'done'
        ours['fixes'][WORK]['status'] = 'published'
        code, _, err = self.merge(ours, theirs)
        self.assertEqual(code, 1)
        self.assertIn('C-1: changed on one side and removed on the other', err)

    def test_no_base_an_invalid_side_and_usage(self):
        """No base (both sides added the file): merged from nothing; a side that is no index: a conflict; a missing
        base file: no base; the arguments: a usage error."""
        empty = self.tmp / 'empty'
        empty.write_text('', encoding='utf-8')
        ours = self.side('ours', self.fix_with('2026-12-06-qa-null'))
        code, _, _ = run('merge-driver', str(empty), ours, self.side('theirs', self.base))
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(Path(ours).read_text(encoding='utf-8'))['fixes']), 2)
        bad = self.tmp / 'bad'
        bad.write_text('{"schema": 2}', encoding='utf-8')
        code, _, err = run('merge-driver', str(self.tmp / 'none'), str(bad), self.side('theirs', self.base))
        self.assertEqual(code, 1)
        self.assertIn('conflict: index.json: index.json (ours) is not a valid migration index', err)
        bad.write_text('{', encoding='utf-8')
        self.assertIn('is not valid JSON', run('merge-driver', str(bad), str(bad), str(bad))[2])
        bad.write_bytes(b'\xff')
        self.assertEqual(run('merge-driver', str(bad), str(bad), str(bad))[0], 1)
        self.assertEqual(run('merge-driver', 'one', 'two')[0], 2)


if __name__ == '__main__':
    unittest.main()

"""Scenarios of scripts/caw-migrate-index.py, the one move of maintainers/ to the index: in-process, each on a throwaway
git repository on developer holding an old-layout maintainers/ of invented requests and plans (acme, billing-api,
invoice-export), its README templates and answers file, and a bare repository as its origin; never this repository's
remote. The run is refused inside a Claude Code session, so the scenarios replace that test (in_session) and prove
the refusal apart. Last, read only, the dry run of this checkout itself: no open question, no problem, check OK.

Usage: python3 -I -B scripts/tests/test-caw-migrate-index.py [-v] [<TestClass.test_name>]
Exit codes: 0 every scenario passed; 1 one failed.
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

HERE = Path(__file__).resolve().parent
# The scripts folder (caw-migrate-index.py) and the repository root, one and two levels above this suite.
SCRIPTS = HERE.parent
ROOT = SCRIPTS.parent
SPEC = importlib.util.spec_from_file_location('caw_migrate_index', SCRIPTS / 'caw-migrate-index.py')
mig = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mig)
ix = mig.ix

GIT = shutil.which('git')
PEOPLE = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
          (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
ENV = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'AIWP_INDEX_NOW': '2026-12-06T10:00:00Z', **PEOPLE}

REQUESTS_README = """# Requests

Functional requests of the project.

## Lifecycle

| Folder | State | Moved by |
| --- | --- | --- |
| `requests/` | Pending | a plan |

## Pending

### Recommended order

0. **Round 0, first:** `invoice-export`.

### Ready: the plan

| Round | Request | Status | Notes |
| --- | --- | --- | --- |
| 1 | `invoice-export.md` | pending | After `billing-api-auth`; never at the same time as `cart-sync`; {DESIGN} |
| 1 | `export-part-1.md` | doing | The first part |
| 1 | `export-part-2.md` | pending | After `export-sdk` (required: it builds on it); before `invoice-export` |

### Ready: findings of the reviews

Round 2: `merge-lock`.

| Request | Status | What it fixes |
| --- | --- | --- |
| `merge-lock.md` | pending | Needs `cart-sync` |

### Ideas

| Round | Request | Status | What is missing |
| --- | --- | --- | --- |
| — | `report-idea.md` | pending | Two decisions |
| — | `stale-idea.md` | pending | Nobody wants it |

## QA

| Request | Merged into `developer` | Acceptance criteria |
| --- | --- | --- |
| `qa/billing-api-auth.md` | this merge | Met |

## Done

| Request | Released in |
| --- | --- |
| `done/old-release.md` | v0.1.0 |
| `done/absorbed.md` | Not released on its own: incorporated into `old-release.md`, then into `billing-api-auth.md` |
| `done/unclear.md` | Who knows |
""".replace('{DESIGN}', 'design: `plans/invoice-export.md`')

PLANS_README = """# Plans

The approved designs.

## Pending, by priority

| # | Plan | Criticality | Summary |
| --- | --- | --- | --- |
| 1 | `draft-thing.md` | low | A draft |

## Other plans

| Plan | Covers | Request |
| --- | --- | --- |
| `invoice-export.md` | Export | `requests/invoice-export.md` |
| `orphan.md` | Nothing | none: decided |
"""

TEMPLATES = {
    'maintainers/README.md': '# Maintainers\n\nIndexed.\n',
    'maintainers/requests/README.md': '# Requests\n\nFunctional requests of the project.\n\n## The index\n\nAsk it.\n',
    'maintainers/plans/README.md': '# Plans\n\nThe approved designs.\n',
    'maintainers/archive/README.md': '# Archive\n\nRead only when the owner asks.\n',
}

ANSWERS = {
    'after:invoice-export:billing-api-auth': 'required',
    'after:invoice-export:export-part-2': 'suggested',
    'after:export-part-2:export-sdk': 'required',
    'after:merge-lock:cart-sync': 'suggested',
    'plan:orphan': 'dropped option A decided',
    'done:unclear': 'main',
    'drop:stale-idea': 'nobody wants it',
    'field:request:merge-lock:notWith': '["report-idea"]',
}


def request(title, state='ready', extra=''):
    """The text of an old-layout request: its title, **Project:**, **State:** and a body."""
    return (f'# Functional request: {title}\n\n**Project:** acme\n\n**State:** {state}. Size: feature.{extra}\n\n'
            f'## 1. Objective\n\n{title} for billing-api.\n')  # fmt: skip


class Repo(unittest.TestCase):
    """A throwaway repository on developer with an old-layout maintainers/, its origin a bare repository."""

    def setUp(self):
        """Creates the repository, its origin and the environment; the session test answers no session."""
        if GIT is None:
            self.skipTest('no git')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.repo = self.base / 'repo'
        self.origin = self.base / 'origin.git'
        self.root = self.repo / 'maintainers'
        patcher = mock.patch.dict(os.environ, ENV)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(mig, 'in_session', lambda _top: None)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.tick = 0
        self.repo.mkdir()
        self.git('init', '-q', '-b', 'developer')
        self.run_git(self.base, 'init', '-q', '--bare', str(self.origin))
        self.git('remote', 'add', 'origin', str(self.origin))

    @staticmethod
    def run_git(cwd, *args, check=True):
        """Runs git in a folder; returns its output."""
        done = subprocess.run([GIT, '-C', str(cwd), *args], capture_output=True, text=True, check=False)
        if check and done.returncode != 0:
            raise AssertionError(f'git {" ".join(args)}: {done.stdout}{done.stderr}')
        return done.stdout

    def git(self, *args, check=True):
        """Runs git in the repository; returns its output."""
        return self.run_git(self.repo, *args, check=check)

    def write(self, rel, text):
        """Writes a file of the repository."""
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def commit(self, message):
        """Commits everything at the next fixed date (a day later each time); returns the sha."""
        self.tick += 1
        date = f'2026-11-{self.tick:02d}T12:00:00Z'
        with mock.patch.dict(os.environ, {'GIT_AUTHOR_DATE': date, 'GIT_COMMITTER_DATE': date}):
            self.git('add', '-A')
            self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD').strip()

    def merge(self, branch, message):
        """Merges a branch into the current one with a merge commit at the next fixed date."""
        self.tick += 1
        date = f'2026-11-{self.tick:02d}T12:00:00Z'
        with mock.patch.dict(os.environ, {'GIT_AUTHOR_DATE': date, 'GIT_COMMITTER_DATE': date}):
            self.git('merge', '-q', '--no-ff', '-m', message, branch)

    def run_script(self, *argv):
        """Runs the script in-process on the repository; returns (exit code, stdout + stderr)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = mig.main(list(argv), top=self.repo)
        return code, out.getvalue()

    def entry(self, kind, name):
        """The entry of an item, from the index of whichever collection holds it."""
        for coll in ix.COLLECTIONS:
            path = self.root / coll / 'index.json'
            if path.exists():
                for item in json.loads(path.read_text(encoding='utf-8'))['items']:
                    if item['kind'] == kind and item['name'] == name:
                        return item
        return None

    def snapshot(self):
        """Every file of the repository but .git, with its bytes."""
        return {str(p.relative_to(self.repo)): p.read_bytes() for p in sorted(self.repo.rglob('*'))
                if p.is_file() and '.git' not in p.relative_to(self.repo).parts}  # fmt: skip

    def answers(self, values):
        """Writes the answers file of the repository (not committed: answer and commit, as the owner would)."""
        self.write(mig.ANSWERS, json.dumps(values))

    def old_layout(self, answers=None):
        """The invented maintainers/, committed on developer with its history, pushed to origin:
        - requests/: invoice-export (ready, round 1, after billing-api-auth, notWith cart-sync, design
          invoice-export), export-part-2 (after export-sdk required, before invoice-export), merge-lock (round 2
          line, needs cart-sync), report-idea and stale-idea (ideas);
        - doing/export-part-1, started by "start export-part-1.md in feat/export";
        - qa/: billing-api-auth merged by a merge commit and tagged v0.2.0-rc.1 (qa), cart-sync after it (dev),
          export-sdk merged and tagged v0.1.0 (main);
        - done/: old-release (v0.1.0: main), absorbed (dropped by billing-api-auth), unclear (asked);
        - plans/: invoice-export (promoted), draft-thing (pending: planning), orphan (no request: asked);
        the README templates and the answers file (ANSWERS, or the answers given) committed with it."""
        for rel, text in TEMPLATES.items():
            self.write(f'{mig.READMES}/{rel}{mig.TEMPLATE_SUFFIX}', text)
        self.answers(ANSWERS if answers is None else answers)
        self.write('maintainers/README.md', '# Maintainers\n\n| Folder | What |\n| --- | --- |\n| `plans/` | x |\n')
        self.write('maintainers/requests/README.md', REQUESTS_README)
        self.write('maintainers/plans/README.md', PLANS_README)
        self.write(
            'maintainers/plans/invoice-export.md',
            '# Exportar faturas\n\nStatus: request: '
            'maintainers/requests/invoice-export.md (2026-11-01). Criticality: high.\n\n## Problema\n\nX.\n',
        )
        self.write(
            'maintainers/plans/draft-thing.md', '# Um rascunho\n\nStatus: draft. Criticality: low.\n\n## P\n\nY.\n'
        )
        self.write('maintainers/plans/orphan.md', '# Orphan\n\nStatus: decided: option A. No request.\n\n## Text\n')
        self.write('maintainers/requests/done/old-release.md', request('the old release'))
        self.write('maintainers/requests/done/absorbed.md', request('absorbed one', 'idea'))
        self.write('maintainers/requests/done/unclear.md', request('unclear one'))
        self.write('maintainers/requests/report-idea.md', request('a report', 'idea'))
        self.write('maintainers/requests/stale-idea.md', request('a stale idea', 'idea', ' After `merge-lock`.'))
        self.commit('docs: the first requests and plans')
        self.git('checkout', '-q', '-b', 'feat/sdk')
        self.write('maintainers/requests/qa/export-sdk.md', request('the export SDK'))
        self.commit('feat: export sdk')
        self.git('checkout', '-q', 'developer')
        self.merge('feat/sdk', 'Merge feat/sdk')
        self.git('tag', 'v0.1.0')
        self.git('checkout', '-q', '-b', 'feat/auth')
        self.write('maintainers/requests/qa/billing-api-auth.md', request('billing-api authentication') +
                   '\n## Execution\n\nPublished in qa v0.2.0-rc.1\n\nMerge into developer pending.\n')  # fmt: skip
        self.commit('feat: auth')
        self.git('checkout', '-q', 'developer')
        self.merge('feat/auth', 'Merge feat/auth')
        self.git('tag', 'v0.2.0-rc.1')
        self.write('maintainers/requests/qa/cart-sync.md', request('cart sync'))
        self.write('maintainers/requests/invoice-export.md',
                   request('export invoices', extra=' **Design:** `maintainers/plans/invoice-export.md`.'))  # fmt: skip
        self.write('maintainers/requests/export-part-2.md', request('export, part 2'))
        self.write('maintainers/requests/merge-lock.md', request('one merge at a time'))
        self.commit('feat: cart sync and more requests')
        self.write('maintainers/requests/doing/export-part-1.md', request('export, part 1'))
        self.commit('chore(requests): start export-part-1.md in feat/export')
        self.git('push', '-q', 'origin', 'developer')
        self.git('fetch', '-q', 'origin')


class DryRun(Repo):
    """--dry-run: the whole log, nothing written, the questions first."""

    def test_questions_first_nothing_written(self):
        """With no answers, each open question is one line with its suggestion, the check does not run, exit 1, and
        nothing is written."""
        self.old_layout(answers={})
        before = self.snapshot()
        code, out = self.run_script('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertEqual(self.snapshot(), before)
        for qid in ('after:invoice-export:billing-api-auth', 'after:export-part-2:export-sdk', 'plan:orphan',
                    'done:unclear'):  # fmt: skip
            self.assertIn(f'open {qid}: ', out)
        asked = [line for line in out.splitlines() if line.startswith('open after:export-part-2:export-sdk:')]
        self.assertTrue(asked[0].endswith(' -- suggested: required'), asked)
        self.assertNotIn('after:export-part-2:export-part-1', out, 'a part comes after the one before, required')
        self.assertIn('check (scratch copy): not run while a question is open or a problem is found', out)
        self.assertIn('summary: ', out)
        self.assertIn('open questions, 0 problems; check not run; nothing written (dry run)', out)

    def test_the_log_with_the_answers(self):
        """Answered, the dry run prints every move, entry, removed line and README with its diff, checks a scratch
        copy and writes nothing: exit 0."""
        self.old_layout()
        before = self.snapshot()
        code, out = self.run_script('--dry-run')
        self.assertEqual(code, 0, out)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.git('status', '--porcelain', '--', 'maintainers'), '')
        lines = out.splitlines()
        self.assertEqual(lines[0], 'migrate maintainers/ to the index: dry run, nothing is written')
        self.assertIn('branch developer, nothing uncommitted', lines[1])
        self.assertIn('(as of the last fetch)', lines[1])
        self.assertIn('move: maintainers/requests/qa/cart-sync.md -> maintainers/requests/dev/cart-sync.md', lines)
        self.assertIn('move: maintainers/requests/stale-idea.md -> maintainers/archive/dropped/stale-idea.md', lines)
        entry = next(line for line in lines if line.startswith('entry: request:invoice-export requests '))
        self.assertIn('"after": [{"name": "billing-api-auth", "order": "required"}', entry)
        self.assertIn('removed: maintainers/requests/to-do/invoice-export.md: **Project:** acme', lines)
        self.assertIn('removed: maintainers/requests/qa/billing-api-auth.md: Published in qa v0.2.0-rc.1', lines)
        self.assertIn('removed: maintainers/plans/planning/draft-thing.md: Criticality: low.', lines)
        self.assertIn('readme: maintainers/requests/README.md from scripts/caw-migrate-index/readmes/maintainers/'
                      'requests/README.md.in; sections it no longer has: Lifecycle; Pending; Recommended order; '
                      'Ready: the plan; Ready: findings of the reviews; Ideas; QA; Done', lines)  # fmt: skip
        self.assertIn('  +## The index', lines)
        self.assertIn('readme: maintainers/archive/README.md from scripts/caw-migrate-index/readmes/maintainers/'
                      'archive/README.md.in; sections it no longer has: none', lines)  # fmt: skip
        self.assertIn('check (scratch copy): OK', lines)
        self.assertTrue(lines[-1].startswith('summary: 10 requests, 2 plans, 3 archived or dropped; '), lines[-1])
        self.assertTrue(lines[-1].endswith('0 open questions, 0 problems; check OK; nothing written (dry run)'))

    def test_a_branch_ahead_is_judged_as_after_its_fast_forward(self):
        """A work branch ahead of origin/developer whose own commit takes a request to qa/: the dry run finds the sha
        of that commit on the branch's first-parent line (what developer holds after the fast-forward), asks nothing
        about it, and still reports the checkout the run would refuse."""
        self.old_layout()
        self.git('checkout', '-q', '-b', 'feat/x')
        self.git('mv', 'maintainers/requests/doing/export-part-1.md', 'maintainers/requests/qa/export-part-1.md')
        sha = self.commit('docs(requests): export-part-1 to qa')
        code, out = self.run_script('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertNotIn('open sha:export-part-1', out)
        entry = next(line for line in out.splitlines() if line.startswith('entry: request:export-part-1 requests '))
        self.assertIn('"status": "dev"', entry)
        self.assertIn(sha, entry)
        self.assertIn('checkout: the run refuses: not on developer (on feat/x)', out)

    def test_the_checkout_is_reported(self):
        """The dry run of a checkout the run would refuse says why, still prints the log, and exits 1."""
        self.old_layout()
        self.write('notes.txt', 'x\n')
        code, out = self.run_script('--dry-run')
        self.assertEqual(code, 1, out)
        self.assertIn('checkout: the run refuses: 1 paths not committed (git status)', out)
        self.assertIn('check (scratch copy): OK', out)


class TheRun(Repo):
    """The run: on developer equal to origin/developer, one commit, a fast-forward push, rolled back on a failure."""

    def test_one_commit_pushed_then_already(self):
        """Every item in the folder of its status, check OK, one commit of maintainers/ alone with no agent line,
        pushed; each move a rename; a second run says already."""
        self.old_layout()
        start = self.git('rev-parse', 'HEAD').strip()
        code, out = self.run_script()
        self.assertEqual(code, 0, out)
        self.assertIn('check (maintainers/): OK', out)
        head = self.git('rev-parse', 'HEAD').strip()
        self.assertIn(f'pushed: developer {head[:12]} chore(requests): migrate maintainers to the index', out)
        self.assertEqual(self.run_git(self.origin, 'rev-parse', 'developer').strip(), head)
        self.assertEqual(self.git('rev-parse', 'HEAD^').strip(), start)
        message = self.git('log', '-1', '--format=%B')
        self.assertTrue(message.startswith('chore(requests): migrate maintainers to the index\n\n- 10 requests'))
        self.assertNotIn('automatic-agent-commit', message)
        self.assertEqual(self.git('status', '--porcelain'), '')
        changed = self.git('diff', '--name-only', 'HEAD^', 'HEAD').split()
        self.assertTrue(all(p.startswith('maintainers/') for p in changed), changed)
        status = self.git('diff', '-M', '--name-status', 'HEAD^', 'HEAD', '--', 'maintainers/requests/qa/cart-sync.md',
                          'maintainers/requests/dev/cart-sync.md')  # fmt: skip
        self.assertTrue(status.startswith('R'), status)
        expected = {
            ('request', 'invoice-export'): 'to-do', ('request', 'export-part-2'): 'to-do',
            ('request', 'merge-lock'): 'to-do', ('request', 'report-idea'): 'to-do',
            ('request', 'stale-idea'): 'dropped', ('request', 'export-part-1'): 'doing',
            ('request', 'cart-sync'): 'dev', ('request', 'billing-api-auth'): 'qa',
            ('request', 'export-sdk'): 'main', ('request', 'old-release'): 'main', ('request', 'unclear'): 'main',
            ('request', 'absorbed'): 'dropped', ('plan', 'invoice-export'): 'promoted',
            ('plan', 'draft-thing'): 'planning', ('plan', 'orphan'): 'dropped',
        }  # fmt: skip
        for (kind, name), status in expected.items():
            item = self.entry(kind, name)
            self.assertEqual(item['status'], status, (kind, name))
            self.assertTrue((self.repo / item['path']).is_file(), item['path'])
        ctx = ix.Context(str(self.root), {}, '2026-12-06T10:00:00Z', ix.load_schema())
        self.assertEqual(mig.check(ctx), [])
        for rel, text in TEMPLATES.items():
            self.assertEqual((self.repo / rel).read_text(encoding='utf-8'), text)
        self.assertFalse((self.root / 'requests' / 'done').exists())
        self.assertEqual(self.run_script(), (0, 'already: maintainers/ is on the index; nothing to change\n'))
        self.assertEqual(self.run_script('--dry-run')[0], 0)

    def test_the_fields(self):
        """The fields from the tables, the Round lines, the headers, git and the answers: drop, field, done."""
        self.old_layout()
        self.assertEqual(self.run_script()[0], 0)
        invoice = self.entry('request', 'invoice-export')
        self.assertEqual((invoice['summary'], invoice['ready'], invoice['round'], invoice['plan']),
                         ('export invoices', True, 1, 'invoice-export'))  # fmt: skip
        self.assertEqual(invoice['after'], [{'name': 'billing-api-auth', 'order': 'required'},
                                            {'name': 'export-part-2', 'order': 'suggested'}])  # fmt: skip
        self.assertEqual(invoice['notWith'], ['cart-sync'])
        part2 = self.entry('request', 'export-part-2')
        self.assertEqual(part2['after'], [{'name': 'export-part-1', 'order': 'required'},
                                          {'name': 'export-sdk', 'order': 'required'}])  # fmt: skip
        lock = self.entry('request', 'merge-lock')
        self.assertEqual((lock['round'], lock['notWith']), (2, ['report-idea']))
        self.assertEqual(lock['after'], [{'name': 'cart-sync', 'order': 'suggested'}])
        part1 = self.entry('request', 'export-part-1')
        self.assertEqual((part1['branch'], part1['type']), ('feat/export', 'feat'))
        auth = self.entry('request', 'billing-api-auth')
        self.assertEqual(auth['repos'], [{'name': mig.REPO_NAME, 'sha': self.git('rev-parse', 'feat/auth').strip()}])
        self.assertEqual([h['to'] for h in auth['history']], ['to-do', 'dev', 'qa'])
        stale = self.entry('request', 'stale-idea')
        self.assertEqual((stale['ready'], stale['reason']), (False, 'nobody wants it'))
        self.assertEqual([h['to'] for h in stale['history']], ['to-do', 'dropped'])
        self.assertNotIn('after', stale, 'a dropped request keeps no dependency')
        absorbed = self.entry('request', 'absorbed')
        self.assertEqual(absorbed['by'], 'billing-api-auth')
        self.assertEqual((self.entry('plan', 'orphan')['reason'], self.entry('plan', 'invoice-export')['criticality']),
                         ('option A decided', 'high'))  # fmt: skip
        text = (self.root / 'requests/to-do/invoice-export.md').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('# Functional request: export invoices\n\nSize: feature. **Design:**'), text)
        auth_text = (self.root / 'requests/qa/billing-api-auth.md').read_text(encoding='utf-8')
        self.assertTrue(auth_text.endswith('## Execution\n'), auth_text)

    def test_refusals_write_nothing(self):
        """A session, another branch, a file not committed, HEAD ahead of or behind origin/developer: refused, exit
        1, nothing written; an open question too."""
        self.old_layout()
        before = self.snapshot()
        with mock.patch.object(mig, 'in_session', lambda _top: 'session: CLAUDECODE is set'):
            code, out = self.run_script()
        self.assertEqual(code, 1, out)
        self.assertIn('a Claude Code session never runs the migration (session: CLAUDECODE is set)', out)
        self.git('checkout', '-q', '-b', 'feat/x')
        code, out = self.run_script()
        self.assertEqual((code, 'not on developer (on feat/x)' in out), (1, True), out)
        self.git('checkout', '-q', 'developer')
        self.write('maintainers/requests/loose.md', '# loose\n')
        code, out = self.run_script()
        self.assertEqual((code, '1 paths not committed' in out), (1, True), out)
        os.remove(self.repo / 'maintainers/requests/loose.md')
        self.assertEqual(self.snapshot(), before)
        self.write('notes.txt', 'x\n')
        self.commit('a commit origin has not')
        code, out = self.run_script()
        self.assertEqual(code, 1, out)
        self.assertIn('is not origin/developer', out)
        self.assertFalse((self.root / 'requests' / 'index.json').exists())
        self.git('push', '-q', 'origin', 'developer')
        self.answers({k: v for k, v in ANSWERS.items() if k != 'plan:orphan'})
        self.commit('answers without plan:orphan')
        self.git('push', '-q', 'origin', 'developer')
        code, out = self.run_script()
        self.assertEqual(code, 1, out)
        self.assertIn('open plan:orphan: ', out)
        self.assertIn('1 open questions, 0 problems; check not run: nothing written', out)
        self.assertEqual(self.git('status', '--porcelain'), '')

    def test_a_refused_push_rolls_back(self):
        """origin/developer moved meanwhile: the push is refused, the commit and every write rolled back, nothing
        pushed."""
        self.old_layout()
        start = self.git('rev-parse', 'HEAD').strip()
        other = self.base / 'other'
        self.run_git(self.base, 'clone', '-q', '-b', 'developer', str(self.origin), str(other))
        (other / 'elsewhere.txt').write_text('x\n')
        self.run_git(other, 'add', '-A')
        self.run_git(other, 'commit', '-q', '-m', 'meanwhile')
        self.run_git(other, 'push', '-q', 'origin', 'developer')
        moved = self.run_git(other, 'rev-parse', 'HEAD').strip()
        with mock.patch.object(mig, 'checkout_state', lambda top, fetch: ('checkout: as it was', [])):
            code, out = self.run_script()
        self.assertEqual(code, 1, out)
        self.assertIn('committed: ', out)
        self.assertIn('git push origin developer (a plain fast-forward, never forced) refused', out)
        self.assertIn(f'rolled back: developer at {start[:12]}, maintainers/ as it was; nothing pushed', out)
        self.assertEqual(self.git('rev-parse', 'HEAD').strip(), start)
        self.assertEqual(self.git('status', '--porcelain'), '')
        self.assertEqual(self.run_git(self.origin, 'rev-parse', 'developer').strip(), moved)

    def test_a_failed_check_rolls_back(self):
        """The check of maintainers/ fails after the writes: rolled back, nothing committed."""
        self.old_layout()
        start = self.git('rev-parse', 'HEAD').strip()
        failing = [[], [('schema', 'invented failure')]]
        with mock.patch.object(mig, 'check', lambda _ctx: failing.pop(0)):
            code, out = self.run_script()
        self.assertEqual(code, 1, out)
        self.assertIn('FAIL schema: invented failure', out)
        self.assertIn('rolled back', out)
        self.assertEqual(self.git('rev-parse', 'HEAD').strip(), start)
        self.assertEqual(self.git('status', '--porcelain'), '')

    def test_answer_forms_and_problems(self):
        """Answers of the wrong form and files the old layout cannot explain are problems; an unused answer is
        named; nothing written."""
        answers = {**ANSWERS, 'done:unclear': 'gone', 'drop:cart-sync': 'not a to-do', 'stale:id': 'x',
                   'field:request:merge-lock:color': 'red',
                   'after:invoice-export:billing-api-auth': 'maybe'}  # fmt: skip
        self.old_layout(answers=answers)
        self.write('maintainers/archive/dropped/ghost.md', '# ghost\n')
        self.write('maintainers/plans/promoted/invoice-export.md', '# twice\n')
        self.commit('problems')
        self.git('push', '-q', 'origin', 'developer')
        code, out = self.run_script('--dry-run')
        self.assertEqual(code, 1, out)
        for line in ("problem: answer done:unclear: 'gone' is not main, dropped or dropped <by>",
                     "problem: answer drop:cart-sync: 'not a to-do' is not a reason, for a request of",
                     "problem: answer field:request:merge-lock:color: 'color' is not a field of a request",
                     "problem: answer after:invoice-export:billing-api-auth: 'maybe' is not required",
                     'problem: maintainers/archive/dropped/ghost.md is in the archive with no entry',
                     'problem: plan:invoice-export has 2 files',
                     'note: answers not used: stale:id'):  # fmt: skip
            self.assertIn(line, out)
        self.assertFalse((self.root / 'requests' / 'index.json').exists())

    def test_usage(self):
        """--help; an unknown option; the answers inside maintainers/, missing or not an object of texts."""
        self.old_layout()
        code, out = self.run_script('--help')
        self.assertEqual(code, 0)
        self.assertIn('Agents never run it', out)
        self.assertEqual(self.run_script('--bogus')[0], 2)
        self.assertEqual(self.run_script('--dry-run', '--dry-run')[0], 2)
        inside = self.root / 'answers.json'
        inside.write_text('{}', encoding='utf-8')
        self.assertIn('a file outside maintainers/', self.run_script('--dry-run', '--answers', str(inside))[1])
        for text, expect in (('{', 'not JSON'), ('{"a": 1}', 'each answer a text')):
            self.answers({})
            (self.repo / mig.ANSWERS).write_text(text, encoding='utf-8')
            code, out = self.run_script('--dry-run')
            self.assertEqual((code, expect in out), (2, True), out)
        code, out = self.run_script('--dry-run', '--answers', str(self.base / 'none.json'))
        self.assertEqual((code, 'no such file' in out), (2, True), out)
        shutil.rmtree(self.root)
        self.assertEqual(self.run_script('--dry-run')[0], 2)


class Helpers(unittest.TestCase):
    """The text helpers of the migration."""

    def test_strip_file(self):
        """Labelled sentences leave the header paragraphs only; fenced and body lines stay; the texts removed are
        returned whole."""
        text = ('# T\n\n**Project:** acme\n\n**State:** ready. Size: x.\n\n**State:**\n\n## 1. A\n\n'
                '**State:** ready\n\n```\nPublished in qa v1.0.0\n```\n\nReleased in v1.2.3\n')  # fmt: skip
        new, removed = mig.strip_file('request', text)
        self.assertEqual(new, '# T\n\nSize: x.\n\n## 1. A\n\n**State:** ready\n\n```\nPublished in qa v1.0.0\n```\n')
        self.assertEqual(removed, ['**Project:** acme', '**State:** ready.', '**State:**', 'Released in v1.2.3'])
        self.assertEqual(mig.strip_file('plan', '# P\n\nStatus: x\n'), ('# P\n', ['Status: x']))

    def test_dependencies_names_transitions_and_answers(self):
        """The dependency phrases, the names a backticked token gives, the transitions, the answer forms."""
        found = mig.dependencies_in('Depends on: `a`, `b.md` and `requests/qa/c.md` (required: x); before `d`; '
                                    'never together with `e`; after `/caw-merge`; needs `x y`')  # fmt: skip
        self.assertEqual(
            [(k, n, h) for k, n, h, _s in found],
            [('after', ['a', 'b', 'c'], True), ('before', ['d'], False), ('notWith', ['e'], False)],
        )
        self.assertIsNone(mig.ticked_name('dir/notes'))
        self.assertEqual(mig.transition_path('request', 'to-do', 'qa'), ['to-do', 'dev', 'qa'])
        self.assertIsNone(mig.transition_path('request', 'main', 'to-do'))
        self.assertEqual(mig.parse_dependency_answer('x required', {'x'}), ('x', 'required'))
        self.assertIsNone(mig.parse_dependency_answer('x maybe', {'x'}))
        self.assertEqual(mig.order_suggestion('doing', 'to-do', True), 'suggested')

    def test_in_session(self):
        """git-flow.py session: 1 is outside a session (None); anything else is what it said, or that it cannot
        tell."""
        for code, out, expect in ((1, '', None), (0, 'session: CLAUDECODE is set\n', 'session: CLAUDECODE is set'),
                                  (2, '', 'git-flow.py session cannot tell')):  # fmt: skip
            done = subprocess.CompletedProcess([], code, out, '')
            with mock.patch.object(mig.subprocess, 'run', return_value=done) as run:
                self.assertEqual(mig.in_session('/top'), expect)
            self.assertEqual(run.call_args[0][0][2:], ['/top/workspace/scripts/git-flow.py', 'session'])

    def test_readme_sections_titles_and_headings(self):
        """Tables with their heading, Round lines, fenced tables ignored; a title without its kind; headings."""
        text = '## A\n\nRound 3: `x`, `y`.\n\n| R | V |\n| --- | --- |\n| 1 | a \\| b |\n\n'
        text += '```\n| Request |\n| --- |\n```\n'
        tables, rounds = mig.readme_sections(text)
        self.assertEqual(tables, [{'heading': 'A', 'headers': ['r', 'v'], 'rows': [['1', 'a | b']]}])
        self.assertEqual(rounds, {'x': 3, 'y': 3})
        self.assertEqual(mig.md_title('```\n# no\n```\n# Feature: yes\n', 'n'), 'yes')
        self.assertEqual(mig.headings('# A\n```\n# no\n```\n### B\n'), ['A', 'B'])


@unittest.skipUnless(GIT and (ROOT / '.git').exists(), 'this checkout is not a git repository')
class ThisCheckout(unittest.TestCase):
    """The dry run of this checkout, read only, while maintainers/ keeps the old layout: the committed answers leave
    no open question and no problem, and the scratch copy passes the check. Once migrated it says already."""

    def test_dry_run_has_nothing_open(self):
        """No open line, no problem line, check OK (the checkout lines aside: a work branch is not developer)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            mig.main(['--dry-run'], top=ROOT)
        text = out.getvalue()
        if text.startswith('already: '):
            return
        lines = text.splitlines()
        self.assertEqual([line for line in lines if line.startswith(('open ', 'problem: '))], [], text[-3000:])
        self.assertIn('check (scratch copy): OK', lines)


if __name__ == '__main__':
    unittest.main()

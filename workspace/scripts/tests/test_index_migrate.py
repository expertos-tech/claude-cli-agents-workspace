"""Scenario tests of index.py migrate, in-process so the coverage gate measures them: the maintenance's one move from
its folders, README tables and header lines to the index, on a temporary git repository holding a maintainers/ tree
of invented requests and plans (acme, billing-api, invoice-export), and once on a copy of this repository's own
maintainers/ when it is there.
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
SPEC = importlib.util.spec_from_file_location('index_script', SCRIPTS / 'index.py')
ix = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ix)

GIT = shutil.which('git')
PEOPLE = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER') for what, value in
          (('NAME', 't'), ('EMAIL', 't@example.com'))}  # fmt: skip
ENV = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'AIWP_INDEX_NOW': '2026-12-06T10:00:00Z', **PEOPLE}
REAL = SCRIPTS.parent.parent / 'maintainers'

REQUESTS_README = """# Requests

English · [Português (Brasil)](../../i18n/pt-BR/maintainers/requests/README.md)

Functional requests of the project.

## Lifecycle

| Folder | State | Moved by |
| --- | --- | --- |
| `requests/` | Pending | a plan |

## Pending

Each runs in its own clone.

### Recommended order

0. **Round 0, first:** `invoice-export`.
1. **Round 1:** the rest.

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

The order is in the requests README.
"""


def request(title, state='ready', extra=''):
    """The text of an old-layout request: its title, **Project:**, **State:** and a body."""
    return (f'# Functional request: {title}\n\n**Project:** acme\n\n**State:** {state}. Size: feature.{extra}\n\n'
            f'## 1. Objective\n\n{title} for billing-api.\n')  # fmt: skip


class Repo(unittest.TestCase):
    """A temporary git repository on developer with an old-layout maintainers/, the clock and git config fixed."""

    needs_git = True

    def setUp(self):
        """Creates the repository and fixes the environment."""
        if self.needs_git and GIT is None:
            self.skipTest('no git')
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.repo = self.base / 'repo'
        self.root = self.repo / 'maintainers'
        self.answers = self.base / 'answers.json'
        patcher = mock.patch.dict(os.environ, ENV)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)
        self.tick = 0
        self.repo.mkdir()
        if self.needs_git:
            self.git('init', '-q', '-b', 'developer')

    def git(self, *args, check=True):
        """Runs git in the repository; returns its output."""
        done = subprocess.run([GIT, '-C', str(self.repo), *args], capture_output=True, text=True, check=False,
                              env={**os.environ})  # fmt: skip
        if check and done.returncode != 0:
            raise AssertionError(f'git {" ".join(args)}: {done.stdout}{done.stderr}')
        return done.stdout

    def write(self, rel, text):
        """Writes a file of the repository."""
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def commit(self, message, *extra):
        """Commits everything at the next fixed date (a day later each time)."""
        self.tick += 1
        date = f'2026-11-{self.tick:02d}T12:00:00Z'
        with mock.patch.dict(os.environ, {'GIT_AUTHOR_DATE': date, 'GIT_COMMITTER_DATE': date}):
            self.git('add', '-A')
            self.git('commit', '-q', '-m', message, *extra)
        return self.git('rev-parse', 'HEAD').strip()

    def merge(self, branch, message):
        """Merges a branch into the current one with a merge commit at the next fixed date."""
        self.tick += 1
        date = f'2026-11-{self.tick:02d}T12:00:00Z'
        with mock.patch.dict(os.environ, {'GIT_AUTHOR_DATE': date, 'GIT_COMMITTER_DATE': date}):
            self.git('merge', '-q', '--no-ff', '-m', message, branch)

    def ix(self, *argv):
        """Runs index.py in-process on maintainers/; returns (exit code, stdout + stderr)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = ix.main(['--root', str(self.root), *argv])
        return code, out.getvalue()

    def migrate(self, *extra, answers=None):
        """Runs migrate with --repo billing-api; answers (a dict) go into the answers file first."""
        if answers is not None:
            self.answers.write_text(json.dumps(answers), encoding='utf-8')
            extra = ('--answers', str(self.answers), *extra)
        return self.ix('migrate', '--repo', 'billing-api', *extra)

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
        """Every file under maintainers/ with its bytes."""
        return {str(p.relative_to(self.root)): p.read_bytes() for p in sorted(self.root.rglob('*')) if p.is_file()}

    def old_layout(self):
        """The invented maintainers/ of the scenarios, committed on developer with its history:
        - requests/: invoice-export (ready, round 1, after billing-api-auth, notWith cart-sync, design invoice-export),
          export-part-2 (after export-sdk required, before invoice-export), merge-lock (round 2 line, needs
          cart-sync), report-idea (an idea);
        - doing/export-part-1, started by "start export-part-1.md in feat/export";
        - qa/: billing-api-auth merged by a merge commit and tagged v0.2.0-rc.1 (qa), cart-sync merged after it (dev),
          export-sdk merged and tagged v0.1.0 (main);
        - done/: old-release (v0.1.0: main), absorbed (dropped by billing-api-auth), unclear (asked);
        - plans/: invoice-export (promoted), draft-thing (pending: planning), orphan (no request: asked)."""
        self.write('maintainers/requests/README.md', REQUESTS_README)
        self.write('maintainers/plans/README.md', PLANS_README)
        self.write(
            'maintainers/plans/invoice-export.md',
            '# Exportar faturas\n\nStatus: request: '
            'maintainers/requests/invoice-export.md (2026-11-01). Criticality: high.\n\n## Problema\n\nX.\n',
        )
        draft = '# Um rascunho\n\nStatus: draft (2026-11-01). Criticality: low.\n\n## Problema\n\nY.\n'
        self.write('maintainers/plans/draft-thing.md', draft)
        self.write('maintainers/plans/orphan.md', '# Orphan\n\nStatus: decided: option A. No request.\n\n## Text\n')
        self.write('maintainers/requests/done/old-release.md', request('the old release'))
        self.write('maintainers/requests/done/absorbed.md', request('absorbed one', 'idea'))
        self.write('maintainers/requests/done/unclear.md', request('unclear one'))
        self.write('maintainers/requests/report-idea.md', request('a report', 'idea'))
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
        self.write(
            'maintainers/requests/invoice-export.md',
            request('export invoices', extra=' **Design:** `maintainers/plans/invoice-export.md`.'),
        )
        self.write('maintainers/requests/export-part-2.md', request('export, part 2'))
        self.write('maintainers/requests/merge-lock.md', request('one merge at a time'))
        self.commit('feat: cart sync and more requests')
        self.write('maintainers/requests/doing/export-part-1.md', request('export, part 1'))
        self.commit('chore(requests): start export-part-1.md in feat/export')

    def full_answers(self):
        """The answers the scenario's open questions need, as the owner would give them."""
        return {
            'after:invoice-export:billing-api-auth': 'required',
            'after:invoice-export:export-part-2': 'suggested',
            'after:export-part-2:export-sdk': 'required',
            'after:merge-lock:cart-sync': 'suggested',
            'plan:orphan': 'dropped option A decided',
            'done:unclear': 'main',
        }


class Migrate(Repo):
    """AC-1: the migration of an old layout, twice, its open questions first."""

    def test_open_questions_first_then_two_runs(self):
        """Every open question is shown, one line each with a suggestion, before anything is written; answered, the
        run writes every item into the folder of its status and check passes; the second run changes nothing."""
        self.old_layout()
        before = self.snapshot()
        code, out = self.migrate()
        self.assertEqual(code, 1, out)
        self.assertEqual(self.snapshot(), before, 'nothing written while a question is open')
        self.assertIn('open after:invoice-export:billing-api-auth: request:invoice-export after request:'
                      'billing-api-auth: required, suggested or none?', out)  # fmt: skip
        self.assertIn('open after:export-part-2:export-sdk:', out)
        asked = [line for line in out.splitlines() if line.startswith('open after:export-part-2:export-sdk:')]
        self.assertTrue(asked[0].endswith(' -- suggested: required'), asked)
        self.assertIn('open after:invoice-export:export-part-2:', out)
        self.assertIn('open plan:orphan:', out)
        self.assertIn('open done:unclear:', out)
        self.assertNotIn('after:export-part-2:export-part-1', out, 'a part comes after the one before, required')
        self.assertIn('refused: 6 open questions, 0 problems: nothing written', out)
        code, out = self.migrate(answers=self.full_answers())
        self.assertEqual(code, 0, out)
        self.assertIn('check OK', out)
        self.assertEqual(self.ix('check'), (0, 'OK\n'))
        expected = {
            ('request', 'invoice-export'): 'to-do', ('request', 'export-part-2'): 'to-do',
            ('request', 'merge-lock'): 'to-do', ('request', 'report-idea'): 'to-do',
            ('request', 'export-part-1'): 'doing', ('request', 'cart-sync'): 'dev',
            ('request', 'billing-api-auth'): 'qa', ('request', 'export-sdk'): 'main',
            ('request', 'old-release'): 'main', ('request', 'unclear'): 'main',
            ('request', 'absorbed'): 'dropped', ('plan', 'invoice-export'): 'promoted',
            ('plan', 'draft-thing'): 'planning', ('plan', 'orphan'): 'dropped',
        }  # fmt: skip
        for (kind, name), status in expected.items():
            item = self.entry(kind, name)
            self.assertEqual(item['status'], status, (kind, name))
            self.assertEqual(item['path'], f'maintainers/{ix.folder_of(kind, status)}/{name}.md')
            self.assertTrue((self.repo / item['path']).is_file(), item['path'])
        after = self.snapshot()
        code, out = self.migrate(answers=self.full_answers())
        self.assertEqual((code, out.splitlines()[0]), (0, 'already: maintainers/ is on the index; nothing to change'))
        self.assertEqual(self.snapshot(), after, 'the second run changes nothing')

    def test_fields_from_the_tables_rounds_and_headers(self):
        """The fields come from the README tables, the Round lines, the headers and git."""
        self.old_layout()
        self.assertEqual(self.migrate(answers=self.full_answers())[0], 0)
        invoice = self.entry('request', 'invoice-export')
        self.assertEqual(invoice['summary'], 'export invoices')
        self.assertEqual((invoice['ready'], invoice['round'], invoice['plan']), (True, 1, 'invoice-export'))
        self.assertEqual(invoice['after'], [{'name': 'billing-api-auth', 'order': 'required'},
                                            {'name': 'export-part-2', 'order': 'suggested'}])  # fmt: skip
        self.assertEqual(invoice['notWith'], ['cart-sync'])
        self.assertEqual((invoice['created'], invoice['since']), ('2026-11-06', '2026-11-06'))
        part2 = self.entry('request', 'export-part-2')
        self.assertEqual(part2['after'], [{'name': 'export-part-1', 'order': 'required'},
                                          {'name': 'export-sdk', 'order': 'required'}])  # fmt: skip
        self.assertEqual(self.entry('request', 'merge-lock')['round'], 2)
        self.assertFalse(self.entry('request', 'report-idea')['ready'])
        self.assertNotIn('round', self.entry('request', 'report-idea'))
        part1 = self.entry('request', 'export-part-1')
        self.assertEqual((part1['branch'], part1['type']), ('feat/export', 'feat'))
        self.assertEqual([h['to'] for h in part1['history']], ['to-do', 'doing'])
        auth = self.entry('request', 'billing-api-auth')
        merged = self.git('rev-parse', 'feat/auth').strip()
        self.assertEqual(auth['repos'], [{'name': 'billing-api', 'sha': merged}])
        self.assertEqual([h['to'] for h in auth['history']], ['to-do', 'dev', 'qa'])
        self.assertEqual(
            self.entry('request', 'export-sdk')['repos'][0]['sha'], self.git('rev-parse', 'feat/sdk').strip()
        )
        first = self.git('rev-list', '--max-parents=0', 'HEAD').strip()
        self.assertEqual(self.entry('request', 'unclear')['repos'], [{'name': 'billing-api', 'sha': first}])
        absorbed = self.entry('request', 'absorbed')
        self.assertEqual(absorbed['by'], 'billing-api-auth')
        self.assertIn('incorporated into', absorbed['reason'])
        self.assertEqual(self.entry('plan', 'invoice-export')['request'], 'invoice-export')
        self.assertEqual(self.entry('plan', 'invoice-export')['criticality'], 'high')
        self.assertEqual(self.entry('plan', 'draft-thing')['criticality'], 'low')
        self.assertEqual(self.entry('plan', 'orphan')['reason'], 'option A decided')
        self.assertEqual(self.entry('plan', 'invoice-export')['summary'], 'Exportar faturas')

    def test_header_lines_and_readme_tables_removed(self):
        """The status sentences leave the headers, the status lines leave the files, the operational sections leave
        the READMEs; every other line stays, and each move is a rename."""
        self.old_layout()
        self.assertEqual(self.migrate(answers=self.full_answers())[0], 0)
        text = (self.root / 'requests/to-do/invoice-export.md').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('# Functional request: export invoices\n\nSize: feature. **Design:**'), text)
        self.assertNotIn('**Project:**', text)
        auth = (self.root / 'requests/qa/billing-api-auth.md').read_text(encoding='utf-8')
        self.assertNotIn('Published in qa', auth)
        self.assertNotIn('Merge into developer pending.', auth)
        self.assertTrue(auth.endswith('## Execution\n'), auth)
        plan = (self.root / 'plans/planning/draft-thing.md').read_text(encoding='utf-8')
        self.assertEqual(plan, '# Um rascunho\n\n## Problema\n\nY.\n')
        readme = (self.root / 'requests/README.md').read_text(encoding='utf-8')
        self.assertIn('## Lifecycle', readme)
        self.assertIn('| `requests/` | Pending | a plan |', readme)
        self.assertIn('Each runs in its own clone.', readme)
        for gone in ('Recommended order', 'Ready: the plan', 'findings', 'Ideas', '## QA', '## Done', 'Round 2'):
            self.assertNotIn(gone, readme)
        plans = (self.root / 'plans/README.md').read_text(encoding='utf-8')
        self.assertEqual(plans, '# Plans\n\nThe approved designs.\n')
        self.git('add', '-A')
        status = self.git('diff', '--cached', '-M', '--name-status', '--', 'maintainers/requests/qa/cart-sync.md',
                          'maintainers/requests/dev/cart-sync.md')  # fmt: skip
        self.assertTrue(status.startswith('R'), status)
        outside = self.git('status', '--porcelain', '--', ':!maintainers')
        self.assertEqual(outside, '', 'nothing outside maintainers/ changes')

    def test_answers_validated_and_unused_named(self):
        """A wrong answer is a problem and nothing is written; an answer no question asked is named."""
        self.old_layout()
        answers = {**self.full_answers(), 'after:invoice-export:billing-api-auth': 'maybe', 'plan:orphan': 'promoted x',
                   'done:unclear': 'gone', 'stale:id': 'x', 'field:request:merge-lock:color': 'red'}  # fmt: skip
        code, out = self.migrate(answers=answers)
        self.assertEqual(code, 1, out)
        self.assertIn("problem: answer after:invoice-export:billing-api-auth: 'maybe' is not", out)
        self.assertIn("problem: answer plan:orphan: 'promoted x' is not", out)
        self.assertIn("problem: answer done:unclear: 'gone' is not", out)
        self.assertIn("problem: answer field:request:merge-lock:color: 'color' is not a field", out)
        self.assertIn('note: answers not used: ', out)
        self.assertIn('stale:id', out)
        self.assertFalse((self.root / 'requests' / 'index.json').exists())

    def test_field_answers_and_redirected_dependencies(self):
        """field:<kind>:<name>:<field> sets any settable field of a new item; an after may name another request."""
        self.old_layout()
        answers = {
            **self.full_answers(),
            'field:request:merge-lock:focus': 'caw',
            'field:request:merge-lock:priority': 'high',
            'after:merge-lock:cart-sync': 'billing-api-auth required',
            'field:request:report-idea:after': '[]',
            'field:plan:draft-thing:criticality': 'null',
        }
        code, out = self.migrate(answers=answers)
        self.assertEqual(code, 0, out)
        lock = self.entry('request', 'merge-lock')
        self.assertEqual((lock['focus'], lock['priority']), ('caw', 'high'))
        self.assertEqual(lock['after'], [{'name': 'billing-api-auth', 'order': 'required'}])
        self.assertNotIn('criticality', self.entry('plan', 'draft-thing'))
        self.assertIn('unset (optional; set <name> <field>=<value> in a branch): ', out)

    def test_the_other_questions(self):
        """A file with no commit asks its date; a request in doing with no branch, an unknown dependency name and a
        to-do with no row and no state ask too; a sha answer must be a commit."""
        self.old_layout()
        self.git('checkout', '-q', '-b', 'feat/x')
        self.write('maintainers/requests/doing/nobranch.md', request('no branch'))
        self.write('maintainers/requests/qa/late.md', request('merged elsewhere'))
        self.commit('chore: nobranch and late')
        self.write(
            'maintainers/requests/fresh.md', '# Fresh\n\nAfter `export` and never at the same time as `ghost`.\n'
        )
        code, out = self.migrate(answers={**self.full_answers(), 'sha:late': 'abc1234'})
        self.assertEqual(code, 1, out)
        self.assertIn('open created:request:fresh: request:fresh (maintainers/requests/fresh.md) has no commit', out)
        self.assertIn('open branch:nobranch:', out)
        self.assertIn('open after:fresh:export: request:fresh after `export`, no request by that name', out)
        self.assertIn('-- suggested: export-part-2 suggested', out)
        self.assertIn('open notWith:fresh:ghost:', out)
        self.assertIn("problem: answer sha:late: 'abc1234' is not a commit", out)
        answers = {**self.full_answers(), 'created:request:fresh': '2026-12-01', 'branch:nobranch': 'fix/nobranch',
                   'sha:late': self.git('rev-parse', 'v0.1.0').strip(),
                   'after:fresh:export': 'export-part-1 required', 'notWith:fresh:ghost': 'cart-sync'}  # fmt: skip
        code, out = self.migrate(answers=answers)
        self.assertEqual(code, 1, out)
        self.assertIn('open ready:fresh:', out)
        code, out = self.migrate(answers={**answers, 'ready:fresh': 'true'})
        self.assertEqual(code, 0, out)
        fresh = self.entry('request', 'fresh')
        self.assertEqual((fresh['created'], fresh['ready'], fresh['notWith']), ('2026-12-01', True, ['cart-sync']))
        self.assertEqual(fresh['after'], [{'name': 'export-part-1', 'order': 'required'}])
        self.assertEqual((self.entry('request', 'nobranch')['branch'], self.entry('request', 'nobranch')['type']),
                         ('fix/nobranch', 'fix'))  # fmt: skip
        self.assertEqual(self.entry('request', 'late')['status'], 'main', 'the sha given is in v0.1.0')

    def test_problems_refuse(self):
        """A file in two places, an indexed item whose file is gone and an archive file with no entry refuse."""
        self.old_layout()
        self.assertEqual(self.migrate(answers=self.full_answers())[0], 0)
        self.write('maintainers/requests/merge-lock.md', 'a copy\n')
        (self.root / 'requests/to-do/report-idea.md').unlink()
        self.write('maintainers/archive/requests/ghost.md', '# ghost\n')
        code, out = self.migrate()
        self.assertEqual(code, 1, out)
        self.assertIn('problem: request:merge-lock has 2 files', out)
        self.assertIn('problem: request:report-idea is indexed (maintainers/requests/to-do/report-idea.md) and its '
                      'file is nowhere', out)  # fmt: skip
        self.assertIn('problem: maintainers/archive/requests/ghost.md is in the archive with no entry', out)

    def test_usage(self):
        """--repo is needed; --base must be a commit; the answers file lives outside the data root and is JSON;
        a conflicted path refuses without --theirs; outside git it refuses."""
        self.old_layout()
        self.assertEqual(self.ix('migrate')[0], 2)
        code, out = self.migrate('--base', 'nowhere')
        self.assertEqual((code, 'no such commit' in out), (2, True))
        inside = self.root / 'answers.json'
        inside.write_text('{}', encoding='utf-8')
        code, out = self.migrate('--answers', str(inside))
        self.assertEqual((code, 'a file outside maintainers/' in out), (2, True))
        inside.unlink()
        self.answers.write_text('[1]', encoding='utf-8')
        self.assertEqual(self.migrate('--answers', str(self.answers))[0], 2)
        self.answers.write_text('{', encoding='utf-8')
        self.assertEqual(self.migrate('--answers', str(self.answers))[0], 2)
        plain = self.base / 'plain' / 'maintainers'
        plain.mkdir(parents=True)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = ix.main(['--root', str(plain), 'migrate', '--repo', 'billing-api'])
        self.assertEqual(code, 1)
        self.assertIn('not in a git work tree', out.getvalue())


class Sync(Repo):
    """AC-2: after the migration, a sync with developer, which keeps the old layout, and the run again."""

    def migrated(self):
        """The old layout migrated and committed on a work branch feat/index; developer as it was."""
        self.old_layout()
        self.git('checkout', '-q', '-b', 'feat/index')
        self.assertEqual(self.migrate(answers=self.full_answers())[0], 0)
        self.commit('chore(requests): migrate maintainers/ to the index')

    def test_developer_adds_starts_and_merges_then_the_run_reflects_it(self):
        """On developer: a new request with its README row, a request started (renamed to doing/), one merged (doing
        -> qa) and a plan edited. The merge stops on conflicts; --theirs takes developer's side under maintainers/ and
        the run indexes the new one, moves the started one to doing and the merged one to dev with its sha, keeps the
        fields it held, and loses no request; the run after the merge commit changes nothing."""
        self.migrated()
        kept = self.entry('request', 'invoice-export')
        self.git('checkout', '-q', 'developer')
        self.write('maintainers/requests/new-one.md', request('a new one', extra=' After `cart-sync`.'))
        readme = REQUESTS_README.replace('| — | `report-idea.md` | pending |', '| — | `report-idea.md` | doing |')
        readme = readme.replace('### Ideas', '### Ideas\n\nNew: `new-one`.')
        self.write(
            'maintainers/requests/README.md',
            readme.replace(
                '| 1 | `export-part-1.md` | doing | The first part |',
                '| 1 | `export-part-1.md` | doing | The first part |\n| 2 | `new-one.md` | pending | A new one |',
            ),
        )
        self.commit('docs(requests): new-one')
        self.git('mv', 'maintainers/requests/report-idea.md', 'maintainers/requests/doing/report-idea.md')
        self.commit('chore(requests): start report-idea.md in feat/report-idea')
        self.git('checkout', '-q', '-b', 'feat/export')
        self.git('mv', 'maintainers/requests/doing/export-part-1.md', 'maintainers/requests/qa/export-part-1.md')
        with (self.root / 'requests/qa/export-part-1.md').open('a', encoding='utf-8') as handle:
            handle.write('\n## Execution\n\nMerged.\n')
        merged = self.commit('feat: export part 1')
        self.git('checkout', '-q', 'developer')
        self.merge('feat/export', 'Merge feat/export')
        plan = (self.root / 'plans/draft-thing.md').read_text(encoding='utf-8')
        self.write('maintainers/plans/draft-thing.md', plan.replace('Status: draft', 'Status: draft, reviewed'))
        self.commit('docs(plans): draft-thing reviewed')
        self.git('checkout', '-q', 'feat/index')
        self.git('merge', '--no-ff', '-m', 'Merge developer into feat/index', 'developer', check=False)
        self.assertTrue(self.git('ls-files', '-u'), 'the merge stops on conflicts')
        code, out = self.migrate('--theirs', answers={**self.full_answers(), 'after:new-one:cart-sync': 'suggested'})
        self.assertEqual(code, 0, out)
        self.assertIn('theirs: maintainers/requests/README.md', out)
        self.assertEqual(self.git('ls-files', '-u'), '')
        self.assertEqual(self.ix('check'), (0, 'OK\n'))
        new = self.entry('request', 'new-one')
        self.assertEqual(
            (new['status'], new['path'], new['round']), ('to-do', 'maintainers/requests/to-do/new-one.md', 2)
        )
        self.assertEqual(new['after'], [{'name': 'cart-sync', 'order': 'suggested'}])
        started = self.entry('request', 'report-idea')
        self.assertEqual((started['status'], started['path']), ('doing', 'maintainers/requests/doing/report-idea.md'))
        self.assertEqual(started['history'][-1], {'at': '2026-12-06T10:00:00Z', 'event': 'status', 'from': 'to-do',
                                                  'to': 'doing'})  # fmt: skip
        part1 = self.entry('request', 'export-part-1')
        self.assertEqual((part1['status'], part1['repos']), ('dev', [{'name': 'billing-api', 'sha': merged}]))
        self.assertEqual(part1['branch'], 'feat/export', 'the fields it held are kept')
        self.assertEqual(self.entry('request', 'invoice-export'), kept)
        self.assertEqual(self.entry('plan', 'draft-thing')['status'], 'planning')
        self.assertNotIn('Status:', (self.root / 'plans/planning/draft-thing.md').read_text(encoding='utf-8'))
        self.assertNotIn('Ready: the plan', (self.root / 'requests/README.md').read_text(encoding='utf-8'))
        names = {p.stem for p in self.root.glob('requests/*/*.md')} | {p.stem for p in self.root.glob('archive/*/*.md')}
        self.assertTrue({'new-one', 'report-idea', 'export-part-1', 'invoice-export', 'absorbed'} <= names)
        self.git('add', '-A')
        self.git('commit', '-q', '--no-edit')
        code, out = self.migrate(answers=self.full_answers())
        self.assertEqual((code, out.split(';')[0]), (0, 'already: maintainers/ is on the index'))

    def test_a_clean_merge_then_the_run(self):
        """A request added on developer with no conflict: the merge goes through, and the run indexes it."""
        self.migrated()
        self.git('checkout', '-q', 'developer')
        self.write('maintainers/requests/quiet.md', request('a quiet one'))
        self.commit('docs(requests): quiet')
        self.git('checkout', '-q', 'feat/index')
        self.merge('developer', 'Merge developer into feat/index')
        code, out = self.migrate(answers={**self.full_answers(), 'ready:quiet': 'true'})
        self.assertEqual(code, 0, out)
        self.assertEqual(self.entry('request', 'quiet')['status'], 'to-do')
        self.assertEqual(self.entry('request', 'quiet')['created'], '2026-11-09')

    def test_conflicts_refuse_without_theirs_and_outside_a_merge(self):
        """A conflicted path under the data root refuses the run without --theirs; --theirs outside a merge
        (a cherry-pick) refuses."""
        self.migrated()
        self.git('checkout', '-q', 'developer')
        self.write('maintainers/requests/README.md', REQUESTS_README + '\nOne more line.\n')
        other = self.commit('docs: readme')
        self.git('checkout', '-q', 'feat/index')
        self.git('merge', '--no-ff', '-m', 'Merge developer', 'developer', check=False)
        code, out = self.migrate()
        self.assertEqual((code, 'run migrate --theirs' in out), (1, True))
        self.git('merge', '--abort')
        self.git('cherry-pick', other, check=False)
        code, out = self.migrate('--theirs')
        self.assertEqual((code, 'no merge in progress' in out), (1, True))

    def test_a_move_no_transition_explains_refuses(self):
        """A file back in the old to-do while the index holds it delivered: no allowed transition, a problem."""
        self.migrated()
        self.git('mv', 'maintainers/requests/dev/cart-sync.md', 'maintainers/requests/cart-sync.md')
        code, out = self.migrate()
        self.assertEqual(code, 1, out)
        self.assertIn('problem: request:cart-sync is dev in the index and its file maintainers/requests/cart-sync.md '
                      'says to-do', out)  # fmt: skip


class Helpers(unittest.TestCase):
    """The text helpers of migrate."""

    def test_strip_file(self):
        """Labelled sentences leave the header paragraphs only; fenced and body lines stay."""
        text = ('# T\n\n**Project:** acme\n\n**State:** ready. Size: x.\n\n**State:**\n\n## 1. A\n\n'
                '**State:** ready\n\n```\nPublished in qa v1.0.0\n```\n\nReleased in v1.2.3\n')  # fmt: skip
        new, removed = ix.strip_file('request', text)
        self.assertEqual(new, '# T\n\nSize: x.\n\n## 1. A\n\n**State:** ready\n\n```\nPublished in qa v1.0.0\n```\n')
        self.assertEqual(removed, ['Project:', 'State:', 'State:', 'Released'])
        self.assertEqual(ix.strip_file('plan', '# P\n\nStatus: x\n'), ('# P\n', ['Status:']))
        self.assertEqual(ix.strip_file('plan', '# P\n'), ('# P\n', []))

    def test_dependencies_and_names(self):
        """The dependency phrases, the names a backticked token gives, the required hint."""
        found = ix.dependencies_in('Depends on: `a`, `b.md` and `requests/qa/c.md` (required: x); before `d`; '
                                   'never together with `e`; after `/caw-merge`; needs `x y`')  # fmt: skip
        self.assertEqual(
            [(k, n, h) for k, n, h, _s in found],
            [('after', ['a', 'b', 'c'], True), ('before', ['d'], False), ('notWith', ['e'], False)],
        )
        self.assertIsNone(ix.ticked_name('dir/notes'))
        self.assertIsNone(ix.ticked_name(''))
        self.assertIsNone(ix.ticked_name('bad name'))

    def test_transitions_and_answers(self):
        """The path of allowed transitions; the forms of a dependency answer; the suggestion."""
        self.assertEqual(ix.transition_path('request', 'to-do', 'qa'), ['to-do', 'dev', 'qa'])
        self.assertIsNone(ix.transition_path('request', 'main', 'to-do'))
        self.assertEqual(ix.parse_dependency_answer('none', set()), (None, 'none'))
        self.assertEqual(ix.parse_dependency_answer('x required', {'x'}), ('x', 'required'))
        self.assertIsNone(ix.parse_dependency_answer('x maybe', {'x'}))
        self.assertEqual(ix.order_suggestion('doing', 'to-do', True), 'suggested')
        self.assertEqual(ix.order_suggestion('to-do', 'dev', True), 'required')
        self.assertEqual(ix.order_suggestion('to-do', None, False), 'suggested')

    def test_readme_sections_and_titles(self):
        """Tables with their heading, Round lines, fenced tables ignored; a title without its kind."""
        text = '## A\n\nRound 3: `x`, `y`.\n\n| R | V |\n| --- | --- |\n| 1 | a \\| b |\n\n'
        text += '```\n| Request |\n| --- |\n```\n'
        tables, rounds = ix.readme_sections(text)
        self.assertEqual(tables, [{'heading': 'A', 'headers': ['r', 'v'], 'rows': [['1', 'a | b']]}])
        self.assertEqual(rounds, {'x': 3, 'y': 3})
        self.assertEqual(ix.md_title('```\n# no\n```\n# Feature: yes\n', 'n'), 'yes')
        self.assertEqual(ix.md_title('no title', 'n'), 'n')


class FakeGit:
    """A git that answers the reads of migrate from a small model, so the scenarios also run where there is no git
    (the coverage container): adds {path: unix time}, merged {path: (commit, parents)}, tags {commit: names},
    subjects {path: subject of its last add}, remote refs, a merge in progress and its unmerged paths."""

    def __init__(self, top, **model):
        """Keeps the model; nothing written yet."""
        self.top = top
        self.adds = model.get('adds', {})
        self.merged = model.get('merged', {})
        self.tags = model.get('tags', {})
        self.subjects = model.get('subjects', {})
        self.refs = model.get('refs', [])
        self.merge_head = model.get('merge_head', False)
        self.unmerged = model.get('unmerged', b'')
        self.writes = []

    def __call__(self, args, _cwd):
        """The output of a read, as index.git gives it (None: a failure)."""
        if args[:2] == ['rev-parse', '--show-toplevel']:
            return f'{self.top}\n'
        if args[:3] == ['rev-parse', '-q', '--verify']:
            ref = args[3].split('^')[0]
            if ref == 'MERGE_HEAD':
                return 'f' * 40 + '\n' if self.merge_head else None
            known = ref == 'developer' or ref in {c for c, _p in self.merged.values()}
            return f'{ref.ljust(40, "0")}\n' if known else None
        if args[0] == 'log':
            paths = args[args.index('--') + 1 :]
            if '--first-parent' in args:
                hits = [self.merged[p] for p in paths if p in self.merged]
                return ''.join(f'@@ {c} {parents}\n' for c, parents in hits)
            if '-1' in args:
                return next((self.subjects[p] + '\n' for p in paths if p in self.subjects), '')
            return ''.join(f'{self.adds[p]}\n' for p in paths if p in self.adds)
        if args[0] == 'tag':
            return self.tags.get(args[2], '')
        if args[0] == 'for-each-ref':
            return '\n'.join(self.refs)
        if args[0] == 'ls-files':
            return self.unmerged.decode().replace('\0', '\n')
        return None

    def raw(self, args, _cwd):
        """The bytes of ls-files -u -z."""
        return self.unmerged if args[:2] == ['ls-files', '-u'] else b''

    def write(self, args, _top):
        """Records a write; the merge is resolved once one ran."""
        self.writes.append(args)
        self.unmerged = b''


DAY = 86400
NOV1 = 1793534400  # 2026-11-01T12:00:00Z


class NoGit(Repo):
    """The scenarios of Migrate and Sync with git replaced by FakeGit: the same old layout, its questions, the two
    runs, the reflection of what moved, and --theirs."""

    needs_git = False

    def setUp(self):
        """The old layout's files, written; git faked from its model."""
        super().setUp()
        files = {
            'requests/README.md': REQUESTS_README,
            'plans/README.md': PLANS_README,
            'plans/invoice-export.md': '# Exportar\n\nStatus: request: maintainers/requests/invoice-export.md. '
            'Criticality: high.\n',
            'plans/draft-thing.md': '# Um rascunho\n\nStatus: draft. Criticality: low.\n',
            'plans/orphan.md': '# Orphan\n\nStatus: decided.\n',
            'requests/done/old-release.md': request('the old release'),
            'requests/done/absorbed.md': request('absorbed one', 'idea'),
            'requests/done/unclear.md': request('unclear one'),
            'requests/report-idea.md': request('a report', 'idea'),
            'requests/qa/export-sdk.md': request('the export SDK'),
            'requests/qa/billing-api-auth.md': request('billing-api authentication')
            + '\nPublished in qa v0.2.0-rc.1\n',
            'requests/qa/cart-sync.md': request('cart sync'),
            'requests/invoice-export.md': request('export invoices'),
            'requests/export-part-2.md': request('export, part 2'),
            'requests/merge-lock.md': request('one merge at a time'),
            'requests/doing/export-part-1.md': request('export, part 1'),
        }
        for rel, text in sorted(files.items()):
            self.write(f'maintainers/{rel}', text)
        self.fake = FakeGit(
            str(self.repo),
            adds={f'maintainers/{rel}': NOV1 + pos * DAY for pos, rel in enumerate(sorted(files))},
            merged={
                'maintainers/requests/qa/export-sdk.md': ('c5d0000', 'c4a0000 c5d0000'),
                'maintainers/requests/qa/billing-api-auth.md': ('c6e0000', 'c5d0000'),
                'maintainers/requests/qa/cart-sync.md': ('c7f0000', 'c6e0000'),
                'maintainers/requests/done/old-release.md': ('c1a0000', ''),
                'maintainers/requests/done/unclear.md': ('c1a0000', ''),
            },
            tags={'c5d0000': 'v0.1.0\nv0.2.0-rc.1\nbackup/x\n', 'c6e0000': 'v0.2.0-rc.1\n'},
            subjects={
                'maintainers/requests/doing/export-part-1.md': 'chore(requests): start export-part-1.md in feat/export'
            },
            refs=['origin/developer', 'origin/fix/report-idea'],
        )
        for name, target in (('git', self.fake), ('git_raw', self.fake.raw), ('git_write', self.fake.write)):
            patcher = mock.patch.object(ix, name, target)
            patcher.start()
            self.addCleanup(patcher.stop)

    def answers_given(self):
        """The answers this layout needs."""
        return {
            'after:invoice-export:billing-api-auth': 'required',
            'after:invoice-export:export-part-2': 'suggested',
            'after:export-part-2:export-sdk': 'required',
            'after:merge-lock:cart-sync': 'suggested',
            'plan:orphan': 'planning',
            'done:unclear': 'dropped merge-lock',
        }

    def test_two_runs_and_the_fields(self):
        """Questions first, nothing written; answered, every item in its folder, check OK; again, nothing."""
        before = self.snapshot()
        code, out = self.migrate()
        self.assertEqual(code, 1, out)
        self.assertEqual(self.snapshot(), before)
        self.assertIn('open done:unclear:', out)
        code, out = self.migrate(answers=self.answers_given())
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ix('check'), (0, 'OK\n'))
        statuses = {
            name: self.entry('request', name)['status']
            for name in (
                'export-sdk',
                'billing-api-auth',
                'cart-sync',
                'old-release',
                'unclear',
                'absorbed',
                'export-part-1',
            )
        }
        self.assertEqual(statuses, {'export-sdk': 'main', 'billing-api-auth': 'qa', 'cart-sync': 'dev',
                                    'old-release': 'main', 'unclear': 'dropped', 'absorbed': 'dropped',
                                    'export-part-1': 'doing'})  # fmt: skip
        self.assertEqual(self.entry('request', 'export-sdk')['repos'], [{'name': 'billing-api', 'sha': 'c5d0000'}])
        self.assertEqual(self.entry('request', 'unclear')['by'], 'merge-lock')
        self.assertEqual(self.entry('request', 'export-part-1')['branch'], 'feat/export')
        self.assertEqual(self.entry('plan', 'orphan')['status'], 'planning')
        self.assertEqual(self.entry('plan', 'invoice-export')['request'], 'invoice-export')
        after = self.snapshot()
        self.assertEqual(self.migrate(answers=self.answers_given())[0], 0)
        self.assertEqual(self.snapshot(), after)

    def test_what_moved_is_reflected(self):
        """After the migration: a request started (doing/), one merged (old qa/), one new, a plan promoted by its
        README row, a delivered one with no repos filled, a file back at its old path with the same status."""
        self.assertEqual(self.migrate(answers=self.answers_given())[0], 0)
        os.replace(self.root / 'requests/to-do/report-idea.md', self.root / 'requests/doing/report-idea.md')
        os.replace(self.root / 'requests/doing/export-part-1.md', self.root / 'requests/qa/export-part-1.md')
        os.replace(self.root / 'requests/to-do/merge-lock.md', self.root / 'requests/merge-lock.md')
        self.write('maintainers/requests/new-one.md', request('a new one'))
        self.write(
            'maintainers/plans/README.md',
            PLANS_README.replace(
                '| `orphan.md` | Nothing | none: decided |', '| `orphan.md` | Nothing | `requests/merge-lock.md` |'
            ),
        )
        self.fake.adds['maintainers/requests/new-one.md'] = NOV1 + 40 * DAY
        self.fake.merged['maintainers/requests/qa/export-part-1.md'] = ('c9a0000', 'c8b0000 c9a0000')
        self.fake.merged['maintainers/requests/dev/cart-sync.md'] = ('c7f0000', 'c6e0000')
        self.fake.subjects['maintainers/requests/doing/report-idea.md'] = 'docs: no start subject'
        index = self.root / 'requests/index.json'
        data = json.loads(index.read_text(encoding='utf-8'))
        for item in data['items']:
            if item['name'] == 'cart-sync':
                del item['repos']
        index.write_text(json.dumps(data), encoding='utf-8')
        code, out = self.migrate(answers={**self.answers_given(), 'ready:new-one': 'false'})
        self.assertEqual(code, 0, out)
        self.assertIn('filled: request:cart-sync repos billing-api c7f0000', out)
        self.assertEqual(self.entry('request', 'report-idea')['status'], 'doing')
        self.assertEqual(self.entry('request', 'export-part-1')['status'], 'dev')
        self.assertEqual(self.entry('request', 'export-part-1')['repos'], [{'name': 'billing-api', 'sha': 'c9a0000'}])
        self.assertEqual(self.entry('request', 'merge-lock')['path'], 'maintainers/requests/to-do/merge-lock.md')
        self.assertEqual(self.entry('request', 'new-one')['created'], '2026-12-11')
        self.assertEqual((self.entry('plan', 'orphan')['status'], self.entry('plan', 'orphan')['request']),
                         ('promoted', 'merge-lock'))  # fmt: skip
        self.assertEqual(self.ix('check'), (0, 'OK\n'))

    def test_theirs(self):
        """--theirs takes the merged side of each conflicted path under the data root, removes one it lacks, and a
        file the merge brought back at its old path replaces the migrated one; outside a merge it refuses."""
        self.assertEqual(self.migrate(answers=self.answers_given())[0], 0)
        self.write('maintainers/plans/draft-thing.md', '# Um rascunho\n\nStatus: draft, again.\n\nNew text.\n')
        self.fake.unmerged = (b'100644 aaa 1\tmaintainers/plans/draft-thing.md\0'
                              b'100644 bbb 3\tmaintainers/plans/draft-thing.md\0'
                              b'100644 ccc 2\tmaintainers/requests/to-do/x.md\0')  # fmt: skip
        code, out = self.migrate('--theirs')
        self.assertEqual((code, 'no merge in progress' in out), (1, True))
        self.fake.merge_head = True
        code, out = self.migrate('--theirs', answers=self.answers_given())
        self.assertEqual(code, 0, out)
        self.assertIn('theirs: maintainers/plans/draft-thing.md\n', out)
        self.assertIn('theirs: maintainers/requests/to-do/x.md removed', out)
        self.assertIn('replaced: maintainers/plans/planning/draft-thing.md by maintainers/plans/draft-thing.md', out)
        self.assertEqual((self.root / 'plans/planning/draft-thing.md').read_text(encoding='utf-8'),
                         '# Um rascunho\n\nNew text.\n')  # fmt: skip
        self.assertEqual([w[0] for w in self.fake.writes], ['checkout', 'add', 'rm'])
        self.fake.unmerged = b'100644 bbb 3\tmaintainers/requests/README.md\0'
        code, out = self.migrate()
        self.assertEqual((code, 'run migrate --theirs' in out), (1, True))

    def test_problems_and_base(self):
        """No base gives no sha (asked); an unknown status move and a file in the archive with no entry refuse."""
        with mock.patch.object(ix, 'migrate_base', lambda *_a: None):
            code, out = self.migrate(answers=self.answers_given())
        self.assertEqual(code, 1, out)
        self.assertIn('open sha:cart-sync: request:cart-sync is delivered and no merge of it is on the base', out)
        self.assertEqual(self.migrate(answers=self.answers_given())[0], 0)
        os.replace(self.root / 'requests/main/export-sdk.md', self.root / 'requests/export-sdk.md')
        self.write('maintainers/archive/dropped/ghost.md', '# ghost\n')
        code, out = self.migrate()
        self.assertEqual(code, 1, out)
        self.assertIn('problem: request:export-sdk is main in the index', out)
        self.assertIn('problem: maintainers/archive/dropped/ghost.md is in the archive with no entry', out)

    def test_questions_and_answer_forms(self):
        """A file with no commit, no README row and no **State:**; a part in doing with no start commit or branch; a
        delivered request with no merge: each asked, with its suggestion; then answers of the wrong form refused one
        by one; then the right forms written."""
        self.write('maintainers/requests/loose.md', '# Loose\n\nAfter `export`; never at the same time as `ghost`.\n')
        self.write('maintainers/requests/doing/export-part-3.md', request('export, part 3'))
        self.write('maintainers/requests/qa/lost.md', request('lost'))
        self.write('maintainers/requests/_odd.md', request('odd'))
        for rel in ('doing/export-part-3.md', 'qa/lost.md', '_odd.md'):
            self.fake.adds[f'maintainers/requests/{rel}'] = NOV1 + 30 * DAY
        code, out = self.migrate(answers=self.answers_given())
        self.assertEqual(code, 1, out)
        self.assertIn("problem: maintainers/requests/_odd.md: '_odd' is not an item name", out)
        self.assertIn('open created:request:loose: request:loose (maintainers/requests/loose.md) has no commit', out)
        self.assertIn('open branch:export-part-3:', out)
        self.assertIn('-- suggested: feat/export', out)
        self.assertIn('open sha:lost: request:lost is delivered and no merge of it is on developer', out)
        os.remove(self.root / 'requests/_odd.md')
        wrong = {
            **self.answers_given(),
            'created:request:loose': 'yesterday',
            'branch:export-part-3': 'a b',
            'sha:lost': 'zzz',
            'plan:orphan': 'promoted ghost',
            'field:request:merge-lock:color': 'red',
        }
        code, out = self.migrate(answers=wrong)
        self.assertEqual(code, 1, out)
        for line in ("answer created:request:loose: 'yesterday' is not a date YYYY-MM-DD",
                     "answer branch:export-part-3: 'a b' is not a branch name or none",
                     "answer sha:lost: 'zzz' is not a commit", "answer plan:orphan: 'promoted ghost' is not planning",
                     "answer field:request:merge-lock:color: 'color' is not a field of a request"):  # fmt: skip
            self.assertIn(f'problem: {line}', out)
        then = {**self.answers_given(), 'created:request:loose': '2026-12-01', 'branch:export-part-3': 'none',
                'sha:lost': 'none', 'plan:orphan': 'dropped no request'}  # fmt: skip
        code, out = self.migrate(answers=then)
        self.assertEqual(code, 1, out)
        self.assertIn('open ready:loose: request:loose is in to-do with no README row and no **State:**: ready? '
                      '-- suggested: false', out)  # fmt: skip
        self.assertIn('open after:loose:export: request:loose after `export`, no request by that name', out)
        self.assertIn('-- suggested: export-part-3 suggested', out)
        self.assertIn('open notWith:loose:ghost:', out)
        code, out = self.migrate(answers={**then, 'ready:loose': 'maybe', 'after:loose:export': 'suggested',
                                          'notWith:loose:ghost': 'nobody'})  # fmt: skip
        self.assertEqual(code, 1, out)
        self.assertIn("problem: answer ready:loose: 'maybe' is not true or false", out)
        self.assertIn("problem: answer after:loose:export: 'suggested' is not required, suggested, none", out)
        self.assertIn("problem: answer notWith:loose:ghost: 'nobody' is not a request or none", out)
        code, out = self.migrate(answers={**then, 'ready:loose': 'true', 'after:loose:export': 'export-part-2 required',
                                          'notWith:loose:ghost': 'merge-lock'})  # fmt: skip
        self.assertEqual(code, 0, out)
        loose = self.entry('request', 'loose')
        self.assertEqual(
            (loose['created'], loose['ready'], loose['after'], loose['notWith']),
            ('2026-12-01', True, [{'name': 'export-part-2', 'order': 'required'}], ['merge-lock']),
        )
        self.assertNotIn('branch', self.entry('request', 'export-part-3'))
        self.assertNotIn('repos', self.entry('request', 'lost'))
        self.assertEqual(self.entry('request', 'lost')['status'], 'dev')
        self.assertEqual((self.entry('plan', 'orphan')['status'], self.entry('plan', 'orphan')['reason']),
                         ('dropped', 'no request'))  # fmt: skip

    def test_usage_and_refusals(self):
        """--repo, --base, --answers checked before anything is read; no git work tree refuses."""
        self.assertEqual(self.ix('migrate')[0], 2)
        self.assertIn('--base nowhere: no such commit', self.migrate('--base', 'nowhere')[1])
        inside = self.root / 'answers.json'
        inside.write_text('{}', encoding='utf-8')
        self.assertIn('a file outside maintainers/', self.migrate('--answers', str(inside))[1])
        inside.unlink()
        self.answers.write_text('{', encoding='utf-8')
        self.assertIn('not JSON', self.migrate('--answers', str(self.answers))[1])
        self.answers.write_text('{"a": 1}', encoding='utf-8')
        self.assertIn('each answer a text', self.migrate('--answers', str(self.answers))[1])
        with mock.patch.object(ix, 'git', lambda *_a: None):
            code, out = self.migrate()
        self.assertEqual(code, 1, out)
        self.assertIn('migrate reads git', out)


@unittest.skipUnless(GIT and (REAL / 'requests').is_dir(), "this repository's maintainers/ is not here")
class Real(Repo):
    """AC-1 on a copy of this repository's maintainers/, in a fresh repository: its open questions answered with
    the suggestions, two runs, the second changes nothing, check passes."""

    def test_this_repository(self):
        """Whatever the layout it is in, the copy ends on the index, checked, and a run again changes nothing."""
        shutil.copytree(REAL, self.root)
        self.commit('a copy')
        code, out = self.migrate()
        answers = {}
        for line in out.splitlines():
            if line.startswith('open '):
                qid, _sep, rest = line[len('open ') :].partition(': ')
                suggestion = rest.rsplit(' -- suggested: ', 1)[1]
                answers[qid] = 'none' if suggestion.startswith('none') else suggestion
        if code != 0:
            code, out = self.migrate(answers=answers)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ix('check'), (0, 'OK\n'))
        after = self.snapshot()
        code, out = self.migrate(answers=answers)
        self.assertEqual((code, out.split(';')[0]), (0, 'already: maintainers/ is on the index'))
        self.assertEqual(self.snapshot(), after)
        for path in self.root.glob('requests/*.md'):
            self.assertEqual(path.name, 'README.md')


if __name__ == '__main__':
    unittest.main()

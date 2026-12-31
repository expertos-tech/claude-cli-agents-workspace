#!/usr/bin/env python3
"""The tests of the fixes made inside a promotion (lib/release_fix.py and the promotions that publish them), with the
real workbranch and publication on one throwaway repository and its bare remote, the version program a stand-in: a
repository given (the release path opened by promote qa|main --fix, its fix proven and published, one cancelled,
what is refused), and the root (its promotion to qa and to main, each fixed in its own release path).

TMPDIR: an existing folder outside the components' folder, required (scratch.py)."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
COMMAND = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(COMMAND, 'lib'))
sys.path.insert(0, HERE)

import github_release  # noqa: E402
import promote_session  # noqa: E402
import release_basics  # noqa: E402
import release_fix  # noqa: E402
import scratch  # noqa: E402, F401  (TMPDIR, required: scratch.py)

SCRIPT = os.path.join(COMMAND, 'aiwp-cmds.sh')
COMPONENTS = os.path.dirname(COMMAND)
CHANGELOG = '# Changelog\n\n## [Unreleased]\n\n## [1.1.0-rc.1] - 2026-12-01\n\n### Added\n\n- Rates.\n'
FIXED = CHANGELOG + '\n### Fixed\n\n- The rate is rounded.\n'
# The version program of the tests: the repositories of projects/ named, each promoted while developer is not the
# version of qa; only projects/acme goes to main.
VERSION = """import os, subprocess, sys
root, words = sys.argv[1], sys.argv[2:]
src = words[1] if words[0] in ('commit', 'close') else root + '/projects/acme'
named = [name for name in ('acme', 'beta') if {name, 'projects/' + name} & set(words)]
def git(*args, data=None):
    done = subprocess.run(['git', '-C', src, *args], input=data, capture_output=True, text=True, check=True)
    return done.stdout.strip()
def tips():
    return [git('rev-parse', 'refs/remotes/origin/' + name) for name in ('developer', 'qa', 'main')]
def candidate():
    return 'v1.1.0-rc.' + str(len(git('tag', '--list', 'v1.1.0-rc.*').split()) + (dev != qa))
dev, qa, main = tips()
def released(base, text, tag):
    blob = git('hash-object', '-w', '--stdin', data=text)
    rest = [line for line in git('ls-tree', base).splitlines() if not line.endswith('\\tCHANGELOG.md')]
    tree = git('mktree', data='\\n'.join([*rest, '100644 blob ' + blob + '\\tCHANGELOG.md']) + '\\n')
    print(git('commit-tree', tree, '-p', base, '-m', 'chore(release): ' + tag))
if words[0] == 'repos':
    print('\\n'.join('projects/' + name for name in named))
elif words[:2] == ['plan', 'main']:
    held = subprocess.run(['git', '-C', src, 'merge-base', '--is-ancestor', qa, dev], check=False).returncode == 0
    act = 'promote' if main != qa else 'reuse' if held else 'done'
    print('\\t'.join(['projects/acme', 'acme', 'selected', act, 'v1.1.0', '1.1.0', qa, 'v1.1.0-rc.1', main,
                     'yes' if act == 'promote' else '-', '-',
                     '-', 'why']))
elif words[0] == 'close':
    base, final = words[2:4]
    text = git('show', final + ':CHANGELOG.md') + '\\n'
    blob = git('hash-object', '-w', '--stdin', data=text)
    rest = [line for line in git('ls-tree', base).splitlines() if not line.endswith('\\tCHANGELOG.md')]
    print(git('mktree', data='\\n'.join([*rest, '100644 blob ' + blob + '\\tCHANGELOG.md']) + '\\n'))
elif words[0] == 'final':
    released(qa, git('show', qa + ':CHANGELOG.md').replace('[1.1.0-rc.1]', '[1.1.0]') + '\\n', 'v1.1.0')
elif words[0] == 'plan':
    for name in named:
        src = root + '/projects/' + name
        dev, qa, main = tips()
        act = 'reuse' if dev == qa else 'promote'
        print('\\t'.join(['projects/' + name, name, 'selected', act, candidate(), candidate()[1:], dev, '-', 'why']))
elif words[0] == 'commit':
    released(dev, CHANGELOG.replace('1.1.0-rc.1', candidate()[1:]), candidate())
""".replace('CHANGELOG.replace(', f'{CHANGELOG!r}.replace(')
# The document proof of the tests: a finding while the commit published has not the rate 3.
DOCUMENTS = """import subprocess, sys
src, _start, commit = sys.argv[1:]
sys.exit(subprocess.run(['git', '-C', src, 'grep', '-q', 'rate=3', commit, '--', 'rates.txt']).returncode)
"""
# gh of the tests: each call kept in gh.log beside the root; no release there yet, and one made unless gh.fail exists.
GH = """import json, os, sys
words = sys.argv[1:]
if '--notes-file' in words:
    words.append(open(words[words.index('--notes-file') + 1], encoding='utf-8').read())
with open(os.environ['GH_LOG'], 'a', encoding='utf-8') as handle:
    handle.write(json.dumps(words) + '\\n')
if words[1] == 'view':
    sys.exit(1)
if os.path.exists(os.environ['GH_LOG'] + '.fail'):
    sys.exit('no git remote points to a known GitHub host')
print('https://example.com/releases/' + words[2])
"""
FLOW = """import sys
words = sys.argv[1:]
if words[0] == 'type':
    print('permanent' if words[-1] in ('developer', 'qa', 'main') else 'feat')
"""


def git(folder, *words):
    """A git call that must pass; returns its output."""
    done = subprocess.run(['git', '-C', folder, *words], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


class PromotionFixes(unittest.TestCase):
    """promote qa --open, --fix, prove and the publication of projects/acme."""

    def setUp(self):
        """The root, projects/acme with developer ahead of qa and main, its bare remote, and the profile."""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.top = os.path.realpath(holder.name)
        self.root, self.src = os.path.join(self.top, 'ws'), os.path.join(self.top, 'ws', 'projects', 'acme')
        self.remote = os.path.join(self.top, 'acme.git')
        home = os.path.join(self.top, 'home')
        for folder in (self.src, home, os.path.join(self.root, 'bin')):
            os.makedirs(folder)
        names = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER')
                 for what, value in (('NAME', 'Test'), ('EMAIL', 'test@example.com'))}  # fmt: skip
        self.gh = os.path.join(self.top, 'gh.log')
        keep = {'HOME': home, 'GH_LOG': self.gh, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', **names}
        patched = mock.patch.dict(os.environ, keep)
        patched.start()
        self.addCleanup(patched.stop)
        git(self.top, 'init', '-q', '--bare', '-b', 'main', self.remote)
        git(self.src, 'init', '-q', '-b', 'main')
        self.write(self.src, 'rates.txt', 'rate=1\n')
        self.write(self.src, 'CHANGELOG.md', '# Changelog\n\n## [Unreleased]\n\n- Rates.\n')
        self.commit(self.src, 'chore: first')
        git(self.src, 'remote', 'add', 'origin', self.remote)
        git(self.src, 'branch', 'qa')
        git(self.src, 'switch', '-q', '-c', 'developer')
        self.write(self.src, 'rates.txt', 'rate=2\n')
        self.commit(self.src, 'feat: rates')
        git(self.src, 'push', '-q', 'origin', 'main', 'qa', 'developer')
        self.write(self.root, 'bin/version.py', VERSION)
        self.write(self.root, 'bin/flow.py', FLOW)
        self.write(self.root, 'bin/documents.py', DOCUMENTS)
        self.write(self.root, 'bin/gh.py', GH)
        self.write(self.root, 'bin/none.py', '')
        self.profile = os.path.join(self.top, 'profile.json')
        with open(self.profile, 'w', encoding='utf-8') as handle:
            json.dump(self.data(), handle)

    def data(self):
        """The profile: a repository given, its version by program, no person's order asked (no session)."""
        flow = ['python3', '-I', '-B', '{root}/bin/flow.py']
        return {
            'root': 'ws', 'works': '.work/clones', 'repository': 'given', 'remote': 'origin', 'kind': 'project',
            'bases': ['projects'],
            'programs': {'git_flow': flow, 'index_py': 'bin/none.py',
                         'run_record': self.component('run-record'), 'guard_bash': self.component('shell-line')},
            'data_root': {'in': 'own', 'repository': 'custom', 'path': '.'},
            'requests': {'requests': 'requests', 'to_do': 'to-do', 'doing': 'doing', 'delivered': 'dev',
                         'released': ['qa', 'main'], 'dropped': 'dropped', 'planning': 'planning',
                         'promoted': 'promoted'},
            'record_keys': ['fix', 'tag', 'held'], 'locks': {'env': 'SAMPLE_LOCK'},
            'caller': {
                'scripts': os.path.relpath(COMPONENTS, self.root), 'session_env': 'SAMPLE_SESSION',
                'repositories': {'base': 'projects', 'named': {}},
                'programs': {'git_flow': 'bin/flow.py', 'index': 'bin/none.py', 'session_names': 'bin/none.py'},
                'publication': {
                    'flow': {'remote': 'origin', 'branches': ['developer', 'qa', 'main'],
                             'tags': {'qa': 'v{version}-rc.{n}', 'main': 'v{version}'}, 'changelog': 'CHANGELOG.md',
                             'proofs': 'refs/notes/proofs'},
                    'github_release': {'run': ['python3', '{root}/bin/gh.py'], 'changelogs': {'': 'CHANGELOG.md'}},
                    'locks': '.work/merges',
                    'orders': {'folder': '.history/merge-orders', 'commands': {'promote': '/promote',
                                                                               'bugfix': '/bugfix'}},
                    'version': {'by': 'program', 'run': ['python3', '{root}/bin/version.py', '{root}']},
                    'documents': ['python3', '{root}/bin/documents.py'],
                },
            },
        }  # fmt: skip

    def component(self, name):
        """The program of a component beside the command, relative to the root."""
        return os.path.relpath(os.path.join(COMPONENTS, name, f'{name}.py'), self.root)

    def write(self, folder, name, text):
        """Writes a file of a folder."""
        with open(os.path.join(folder, name), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def commit(self, folder, message):
        """Commits everything in a folder; returns the commit."""
        git(folder, 'add', '-A')
        git(folder, 'commit', '-qm', message)
        return git(folder, 'rev-parse', 'HEAD')

    def cmds(self, code, *words):
        """Runs the command outside a session; checks its exit code and returns all it said."""
        env = {k: v for k, v in os.environ.items() if k not in ('CLAUDECODE', 'SAMPLE_LOCK', 'SAMPLE_SESSION')}
        done = subprocess.run(['bash', SCRIPT, '--profile', self.profile, *words], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, check=False, env=env)  # fmt: skip
        self.assertEqual(done.returncode, code, f'{words}\n{done.stdout}{done.stderr}')
        return done.stdout + done.stderr

    def opened(self):
        """promote qa --open, its proof failed, then --fix: (the version commit, the work, its path)."""
        said = self.cmds(0, 'promote', 'qa', '--open', 'acme')
        made = re.search(r'\b[0-9a-f]{40}\b', said).group()
        said = self.cmds(1, 'prove', 'acme', made, '--test', 'grep -q rate=3 rates.txt')
        self.assertIn('promote qa --fix projects/acme', said)
        said = self.cmds(0, 'promote', 'qa', '--fix', 'acme')
        path = said.splitlines()[-1].removeprefix('path: ')
        path = os.path.join(self.root, path)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), made)
        return made, os.path.basename(os.path.dirname(path)), path

    def at(self, name):
        """The commit a name has on the remote."""
        return git(self.remote, 'rev-parse', f'{name}^{{commit}}')

    def test_a_fix_is_proven_and_published(self):
        """A fix with no entry in the changelog is refused; a commit after the proof too; the last commit proven, qa,
        developer and the tag take it, and the release path closes with nothing lost."""
        made, work, path = self.opened()
        self.write(path, 'rates.txt', 'rate=3\n')
        self.commit(path, 'fix: the rate')
        said = self.cmds(1, 'prove', work, 'HEAD', '--test', 'true')
        self.assertIn('are not in CHANGELOG.md', said)
        self.assertIn('is not proven', self.cmds(1, 'promote', 'qa', 'acme'))
        self.write(path, 'CHANGELOG.md', FIXED)
        git(path, 'add', '-A')
        self.cmds(0, 'run', f'{work}/acme', '--', 'git', 'commit', '-qm', 'docs(changelog): the rate')
        last = git(path, 'rev-parse', 'HEAD')
        self.cmds(0, 'prove', work, 'HEAD', '--test', 'grep -q rate=3 rates.txt')
        self.assertIn(f'its release path .work/clones/{work}/acme', self.cmds(0, 'promote', 'qa', '--fix', 'acme'))
        said = self.cmds(0, 'promote', 'qa', 'acme')
        self.assertIn(f'on the version commit {made[:7]}: fix: the rate', said)
        self.assertEqual([self.at(name) for name in ('developer', 'qa', 'v1.1.0-rc.1')], [last] * 3)
        self.assertIn('already promoted', self.cmds(0, 'promote', 'qa', '--open', 'acme'))
        self.assertIn('is published on qa already', self.cmds(1, 'promote', 'qa', '--fix', 'acme'))
        self.cmds(0, 'close', work)

    def test_the_other_repository_and_the_next_promotion(self):
        """acme is fixed, beta goes with its version commit and its proof as they were; the release path of acme left
        open does not stop its next promotion, and is named when that one needs a fix the same day."""
        beta, src = os.path.join(self.top, 'beta.git'), os.path.join(self.root, 'projects', 'beta')
        git(self.top, 'clone', '-q', '--bare', self.remote, beta)
        git(self.top, 'clone', '-q', '-b', 'developer', beta, src)
        said = self.cmds(0, 'promote', 'qa', '--open', 'acme', 'beta')
        acme, other = re.findall(r'\b[0-9a-f]{40}\b', said)
        self.cmds(0, 'prove', 'beta', other, '--test', 'grep -q rate=2 rates.txt')
        self.cmds(1, 'prove', 'acme', acme, '--test', 'grep -q rate=3 rates.txt')
        path = os.path.join(self.root, self.cmds(0, 'promote', 'qa', '--fix', 'acme').split('path: ')[-1].strip())
        work = os.path.basename(os.path.dirname(path))
        self.write(path, 'rates.txt', 'rate=3\n')
        self.write(path, 'CHANGELOG.md', FIXED)
        last = self.commit(path, 'fix: the rate')
        self.cmds(0, 'prove', work, last, '--test', 'grep -q rate=3 rates.txt')
        self.cmds(0, 'promote', 'qa', 'acme', 'beta')
        self.assertEqual([self.at(name) for name in ('developer', 'qa', 'v1.1.0-rc.1')], [last] * 3)
        for name in ('developer', 'qa', 'v1.1.0-rc.1'):
            self.assertEqual(git(beta, 'rev-parse', f'{name}^{{commit}}'), other)
        git(self.src, 'fetch', '-q', 'origin')
        git(self.src, 'switch', '-q', '--detach', 'origin/developer')
        self.write(self.src, 'notes.txt', 'more\n')
        self.commit(self.src, 'feat: notes')
        git(self.src, 'push', '-q', 'origin', 'HEAD:developer')
        made = re.search(r'\b[0-9a-f]{40}\b', self.cmds(0, 'promote', 'qa', '--open', 'acme')).group()
        self.assertIn(f'close {work}, then this again', self.cmds(1, 'promote', 'qa', '--fix', 'acme'))
        self.cmds(0, 'prove', 'acme', made, '--test', 'grep -q rate=3 rates.txt')
        self.cmds(0, 'promote', 'qa', 'acme')
        self.assertEqual([self.at(name) for name in ('developer', 'qa', 'v1.1.0-rc.2')], [made] * 3)

    def production_ahead(self, rate):
        """rc.1 in qa, developer with a new file and its own rate, and a production fixed in its release path."""
        made = re.search(r'\b[0-9a-f]{40}\b', self.cmds(0, 'promote', 'qa', '--open', 'acme')).group()
        self.cmds(0, 'prove', 'acme', made, '--untested')
        self.cmds(0, 'promote', 'qa', 'acme')
        git(self.src, 'fetch', '-q', 'origin')
        git(self.src, 'switch', '-q', '--detach', 'origin/developer')
        self.write(self.src, 'notes.txt', 'more\n')
        self.write(self.src, 'rates.txt', f'rate={rate}\n')
        ahead = self.commit(self.src, 'feat: notes')
        git(self.src, 'push', '-q', 'origin', 'HEAD:developer')
        made = re.search(r'\b[0-9a-f]{40}\b', self.cmds(0, 'promote', 'main', '--open', 'acme')).group()
        path = os.path.join(self.root, self.cmds(0, 'promote', 'main', '--fix', 'acme').split('path: ')[-1].strip())
        self.write(path, 'rates.txt', 'rate=3\n')
        self.write(path, 'CHANGELOG.md', FIXED.replace('[1.1.0-rc.1]', '[1.1.0]'))
        last = self.commit(path, 'fix: the rate')
        self.cmds(0, 'prove', os.path.basename(os.path.dirname(path)), last, '--untested')
        return ahead, last

    def test_a_fix_of_the_production_reaches_a_developer_ahead(self):
        """developer went on after the candidate: the close brings it the code of the fix, its own work kept."""
        ahead, last = self.production_ahead(2)
        self.assertIn('promotion done', self.cmds(0, 'promote', 'main', 'acme'))
        self.assertEqual([self.at(name) for name in ('main', 'qa', 'v1.1.0')], [last] * 3)
        self.assertEqual(git(self.remote, 'log', '-1', '--format=%P', 'developer'), f'{ahead} {last}')
        self.assertEqual(git(self.remote, 'show', 'developer:rates.txt'), 'rate=3')
        self.assertEqual(git(self.remote, 'show', 'developer:notes.txt'), 'more')
        self.assertIn('- The rate is rounded.', git(self.remote, 'show', 'developer:CHANGELOG.md'))

    def test_a_fix_of_the_production_that_conflicts_below(self):
        """developer changed the same line: main and the tag are published, developer waits for a person, who is told
        how; brought down, the same promotion ends."""
        ahead, last = self.production_ahead(7)
        said = self.cmds(1, 'promote', 'main', 'acme')
        self.assertIn('conflicts with the work of a branch below', said)
        self.assertIn('without a person: conflict in', said)
        self.assertEqual([self.at(name) for name in ('main', 'v1.1.0', 'developer')], [last, last, ahead])
        self.assertIn('v1.1.0 on GitHub', said)
        self.assertIn('the closing check found what is pending', said)
        self.assertIn('conflict', self.cmds(1, 'promote', 'main', 'acme'))
        tree = os.path.join(self.top, 'person')
        git(self.src, 'worktree', 'add', '-q', '--detach', tree, ahead)
        subprocess.run(['git', '-C', tree, 'merge', '-q', last], capture_output=True, check=False)
        self.write(tree, 'rates.txt', 'rate=8\n')
        self.write(tree, 'CHANGELOG.md', FIXED.replace('[1.1.0-rc.1]', '[1.1.0]'))
        merged = self.commit(tree, 'Merge the production into developer')
        git(tree, 'push', '-q', 'origin', 'HEAD:developer')
        self.assertIn('promotion done', self.cmds(0, 'promote', 'main', 'acme'))
        self.assertEqual(self.at('developer'), merged)

    def test_a_release_path_on_an_earlier_version_commit(self):
        """developer moved while a fix was open: the promotion, --fix and prove name the path to discard."""
        _made, work, _path = self.opened()
        git(self.src, 'switch', '-q', 'developer')
        self.write(self.src, 'notes.txt', 'more\n')
        self.commit(self.src, 'feat: notes')
        git(self.src, 'push', '-q', 'origin', 'developer')
        self.cmds(0, 'promote', 'qa', '--open', 'acme')
        for words in (('promote', 'qa', 'acme'), ('promote', 'qa', '--fix', 'acme'),
                      ('prove', work, 'HEAD', '--untested')):  # fmt: skip
            self.assertIn(f'close {work} --discard, then', self.cmds(1, *words))

    def test_a_fix_of_the_production(self):
        """A defect the document proof of main finds: the fix goes to main with the final tag, and
        down by the cycle close."""
        made = re.search(r'\b[0-9a-f]{40}\b', self.cmds(0, 'promote', 'qa', '--open', 'acme')).group()
        self.cmds(0, 'prove', 'acme', made, '--untested')
        self.cmds(0, 'promote', 'qa', 'acme')
        made = re.search(r'\b[0-9a-f]{40}\b', self.cmds(0, 'promote', 'main', '--open', 'acme')).group()
        self.cmds(0, 'prove', 'acme', made, '--untested')
        said = self.cmds(1, 'promote', 'main', 'acme')
        self.assertIn('the documents of projects/acme have findings', said)
        self.assertIn('promote main --fix projects/acme', said)
        path = os.path.join(self.root, self.cmds(0, 'promote', 'main', '--fix', 'acme').split('path: ')[-1].strip())
        work = os.path.basename(os.path.dirname(path))
        self.write(path, 'rates.txt', 'rate=3\n')
        self.write(path, 'CHANGELOG.md', FIXED.replace('[1.1.0-rc.1]', '[1.1.0]'))
        last = self.commit(path, 'fix: the rate')
        self.assertIn('is not proven', self.cmds(1, 'promote', 'main', 'acme'))
        self.cmds(0, 'prove', work, last, '--test', 'grep -q rate=3 rates.txt')
        self.write(self.top, 'gh.log.fail', '')
        said = self.cmds(0, 'promote', 'main', 'acme')
        self.assertIn(f'on the version commit {made[:7]}: fix: the rate', said)
        self.assertIn('attention: no GitHub release of v1.1.0 in projects/acme: no git remote points to', said)
        self.assertRegex(said, r'To make it: cd \S+ && python3 .* release create v1\.1\.0 --verify-tag')
        self.assertIn('promotion done', said)
        self.assertEqual([self.at(name) for name in ('main', 'qa', 'developer', 'v1.1.0')], [last] * 4)
        self.cmds(0, 'close', work)

    def test_a_cancelled_fix_is_never_published(self):
        """A fix proven, then its release path discarded: the version commit alone is what is left to prove."""
        made, work, path = self.opened()
        self.write(path, 'rates.txt', 'rate=3\n')
        self.write(path, 'CHANGELOG.md', FIXED)
        self.commit(path, 'fix: the rate')
        self.cmds(0, 'prove', work, 'HEAD', '--test', 'true')
        self.cmds(0, 'close', work, '--discard')
        before = self.at('qa')
        self.assertIn(f'prove projects/acme {made}', self.cmds(1, 'promote', 'qa', 'acme'))
        self.assertIn(f'commit {made[:12]}', self.cmds(0, 'promote', 'qa', '--open', 'acme'))
        self.assertEqual(self.at('qa'), before)

    def test_a_merge_is_no_fix(self):
        """A merge on the version commit is refused at its proof; so is a promotion with no version commit."""
        self.assertIn('no version commit of projects/acme', self.cmds(1, 'promote', 'qa', '--fix', 'acme'))
        self.cmds(2, 'promote', 'qa', '--fix')
        _made, work, path = self.opened()
        git(path, 'merge', '-q', '--no-ff', '-m', 'Merge aside',
            git(path, 'commit-tree', 'HEAD^{tree}', '-p', 'HEAD', '-m', 'fix: aside'))  # fmt: skip
        self.assertIn('no merge', self.cmds(1, 'prove', work, 'HEAD', '--test', 'true'))


# The version program of the root's tests: a candidate, or the final of the newest one, each a section of its own.
ROOT_VERSION = """import os, subprocess, sys
mode, target, words = sys.argv[1], sys.argv[2], sys.argv[3:]
def option(name):
    return words[words.index(name) + 1]
if mode in ('plan', 'candidate') and target == 'main':
    done = subprocess.run(['git', '-C', option('--repo'), 'rev-parse', 'v1.1.0-rc.1^{commit}'], capture_output=True,
                          text=True, check=True)
    print('start=' + done.stdout.strip())
    print('rc=v1.1.0-rc.1' if mode == 'candidate' else 'tags=v1.1.0')
elif mode == 'plan':
    print('tags=v1.1.0-rc.1')
elif mode == 'write':
    path = os.path.join(option('--path'), 'CHANGELOG.md')
    text = open(path, encoding='utf-8').read()
    old, new = ('[1.1.0-rc.1]', '[1.1.0]') if target == 'main' else ('[Unreleased]', '[1.1.0-rc.1]')
    open(path, 'w', encoding='utf-8').write(text.replace(old, new))
elif mode == 'fixes':
    print('changelog=CHANGELOG.md')
"""


class RootPromotionFixes(PromotionFixes):
    """promote qa and promote main of the root, each with a defect its proof finds fixed in its release path."""

    test_a_fix_is_proven_and_published = test_a_cancelled_fix_is_never_published = test_a_merge_is_no_fix = None
    test_a_fix_of_the_production_reaches_a_developer_ahead = test_a_release_path_on_an_earlier_version_commit = None
    test_a_fix_of_the_production_that_conflicts_below = None
    test_a_fix_of_the_production = test_the_other_repository_and_the_next_promotion = None

    def data(self):
        """The profile of the root: its version by session, a plan per target that looks for a rate."""
        data = super().data()
        publication = data['caller']['publication']
        publication['version'] = {'by': 'session', 'run': ['python3', '{root}/bin/root-version.py']}
        publication['plans'] = {'qa': ['{root}/bin/plan-qa.sh'], 'main': ['{root}/bin/plan-main.sh']}
        data.update(root='ws/projects/acme', repository='root', record_keys=['fix', 'tag', 'held', 'heldfrom'],
                    data_root={'in': 'work', 'path': 'records', 'branch': 'developer'})  # fmt: skip
        del data['bases'], data['caller']['repositories'], publication['documents']
        data['programs'].update(run_record=self.component('run-record'), guard_bash=self.component('shell-line'))
        data['caller']['scripts'] = os.path.relpath(COMPONENTS, self.src)
        return data

    def setUp(self):
        """The same repository as the root, its programs in bin/, committed on developer and pushed."""
        super().setUp()
        self.root = self.src
        os.makedirs(os.path.join(self.src, 'bin'))
        for name, text in (('flow.py', FLOW), ('none.py', ''), ('root-version.py', ROOT_VERSION), ('gh.py', GH)):
            self.write(self.src, f'bin/{name}', text)
        for target, rate in (('qa', 3), ('main', 4)):
            self.write(self.src, f'bin/plan-{target}.sh', f'#!/usr/bin/env bash\ngrep -q rate={rate} "$1/rates.txt"\n')
            os.chmod(os.path.join(self.src, f'bin/plan-{target}.sh'), 0o755)
        self.write(self.src, '.gitignore', '.work/\n.history/\n__pycache__/\n')
        self.commit(self.src, 'chore: the programs')
        git(self.src, 'push', '-q', 'origin', 'developer')
        with open(self.profile, 'w', encoding='utf-8') as handle:
            json.dump(self.data(), handle)

    def promoted(self, target, tag, rate, branches):
        """promote <target>: opened, its proof failed, fixed, proven and published on the branches with its tag."""
        said = self.cmds(0, 'promote', target, '--open')
        path = os.path.join(self.root, said.splitlines()[-1].removeprefix('path: '))
        work = os.path.basename(os.path.dirname(path))
        made = self.commit(path, f'chore(release): {tag}')
        self.assertIn('fix it in the promotion', self.cmds(1, 'prove', work, made))
        os.makedirs(os.path.join(path, 'records'), exist_ok=True)
        self.write(path, 'records/index.json', '{}\n')
        said = self.cmds(1, 'prove', work, self.commit(path, 'fix: a record'))
        self.assertIn('changes nothing of records/', said)
        git(path, 'reset', '-q', '--hard', made)
        self.write(path, 'rates.txt', f'rate={rate}\n')
        fix = self.commit(path, 'fix: the rate')
        self.assertIn('are not in CHANGELOG.md', self.cmds(1, 'prove', work, fix))
        self.assertIn('are not in CHANGELOG.md', self.cmds(1, 'promote', target, work, fix))
        with open(os.path.join(path, 'CHANGELOG.md'), encoding='utf-8') as handle:
            text = handle.read()
        self.write(path, 'CHANGELOG.md', f'{text}- The rate is {rate}.\n')
        last = self.commit(path, 'docs(changelog): the rate')
        self.assertIn('no recorded passing proof', self.cmds(1, 'promote', target, work, last))
        self.cmds(0, 'prove', work, last)
        said = self.cmds(0, 'promote', target, work, last)
        self.assertIn(f'on the version commit {made[:7]}: fix: the rate', said)
        self.assertEqual([self.at(name) for name in (*branches, tag)], [last] * (len(branches) + 1))
        self.cmds(0, 'close', work)
        return said

    def test_a_fix_in_qa_then_in_main(self):
        """qa and developer take the version commit and its fix; then main, qa and developer take those of main."""
        self.promoted('qa', 'v1.1.0-rc.1', 3, ('developer', 'qa'))
        self.assertFalse(os.path.exists(self.gh))
        said = self.promoted('main', 'v1.1.0', 4, ('main', 'qa', 'developer'))
        self.assertIn('v1.1.0 on GitHub https://example.com/releases/v1.1.0', said)
        with open(self.gh, encoding='utf-8') as handle:
            made = [json.loads(line) for line in handle][-1]
        self.assertEqual(made[:6], ['release', 'create', 'v1.1.0', '--verify-tag', '--title', 'v1.1.0'])
        self.assertIn('- The rate is 4.', made[-1])


class RootFixes(unittest.TestCase):
    """What the fixes of the release path of the root must hold (promote_session.session_fixes)."""

    def judged(self, changed='', code=0, said='changelog=CHANGELOG.md\n'):
        """session_fixes of a fix 'f' on the version commit 'v'; returns what it asked of the changelogs."""
        ctx = mock.Mock(by='session', version=lambda *words: ['version', *words])
        ctx.profile.data = {'data_root': {'in': 'work', 'path': 'records'}}
        asked = []
        with (
            mock.patch.object(promote_session, 'version_under', lambda _path, _sha: 'v'),
            mock.patch.object(release_fix, 'git', lambda *_words: mock.Mock(stdout=changed)),
            mock.patch.object(promote_session, 'captured', lambda _words: (code, said, 'error: no version\n')),
            mock.patch.object(promote_session, 'changelog_entries', lambda _path, logs, *_rest: asked.extend(logs)),
        ):
            made = promote_session.session_fixes(ctx, {'path': '/w', 'tags': 'v1 vm1'}, 'f', 'qa', 'moved')
        self.assertEqual(made, 'v')
        return asked

    def test_the_changelogs_and_the_data_root(self):
        """Every changelog the version program names is asked for its entry; a change of the data root, or fixes the
        version program refuses, stop."""
        self.assertEqual(self.judged(), ['CHANGELOG.md'])
        self.assertEqual(self.judged(said='changelog=a/CHANGELOG.md\nchangelog=CHANGELOG.md\n'),
                         ['a/CHANGELOG.md', 'CHANGELOG.md'])  # fmt: skip
        for wrong in ({'changed': 'records/requests/index.json\n'}, {'code': 1, 'said': ''}):
            with self.assertRaises(release_basics.Exit):
                self.judged(**wrong)


class SpentPaths(unittest.TestCase):
    """Which release path left open is of a version published already (release_fix.spent)."""

    def test_the_branch_that_holds_it(self):
        """Held by any branch of the remote (a squash into main leaves it only below), under another version commit."""
        for holds, newest, spent in ((('main',), 'v2', True), (('qa',), 'v2', True), ((), 'v2', False),
                                     (('qa', 'main'), 'v1', False)):  # fmt: skip
            ctx = mock.Mock(remote='origin')
            ctx.profile.path = lambda path: path
            with (
                mock.patch.object(release_fix, 'rev', lambda _src, _name: 'head'),
                mock.patch.object(release_fix, 'remote_tip', lambda _src, _remote, name: name),
                mock.patch.object(release_fix, 'newest_version', lambda _log, at=newest: {'sha': at}),
                mock.patch.object(release_fix, 'version_under', lambda _src, sha: 'v1' if sha == 'head' else sha),
                mock.patch.object(release_fix, 'git', lambda _src, *words, on=holds: mock.Mock(
                    returncode=0 if words[-1] in on else 1)),
            ):  # fmt: skip
                self.assertEqual(release_fix.spent(ctx, 'main', '/a', {'path': '/w'}), spent, (holds, newest))


class ReleaseNotes(unittest.TestCase):
    """The notes of a GitHub release and the changelog of its tag (github_release)."""

    def test_the_sections_of_a_publication(self):
        """The section of the tag, then those published within it; no other; none for a version the text lacks."""
        text = ('# Changelog\n\n## [Unreleased]\n\n- Later.\n\n## [1.2.0] - 2026-12-02\n\n- New.\n\n'
                '## [1.1.9] - 2026-12-02\n\nPublished within v1.2.0.\n\n- Older.\n\n'
                '## [1.1.0] - 2026-12-01\n\n- Old.\n')  # fmt: skip
        self.assertEqual(github_release.notes(text, 'v1.2.0'),
                         '## [1.2.0] - 2026-12-02\n\n- New.\n\n## [1.1.9] - 2026-12-02\n\nPublished within v1.2.0.'
                         '\n\n- Older.')  # fmt: skip
        self.assertEqual(github_release.notes(text, 'v3.0.0'), '')

    def test_the_sections_since_the_previous_final(self):
        """Every section between the tag's and the previous final, numbered with no tag or published within it."""
        text = ('## [Unreleased]\n\n- Later.\n\n## [1.2.0] - 2026-12-03\n\n- Mark.\n\n'
                '## [1.1.9] - 2026-12-02\n\n- Numbered.\n\n'
                '## [1.1.6] - 2026-12-02\n\nPublished within v1.1.9.\n\n- Fixed.\n\n'
                '## [1.1.5] - 2026-12-01\n\n- Released.\n\n## [1.1.0] - 2026-11-01\n\n- Old.\n')  # fmt: skip
        told = '## [1.2.0] - 2026-12-03\n\n- Mark.\n\n## [1.1.9] - 2026-12-02\n\n- Numbered.'
        fixed = '## [1.1.6] - 2026-12-02\n\nPublished within v1.1.9.\n\n- Fixed.'
        self.assertEqual(github_release.notes(text, 'v1.2.0', '1.1.5'), f'{told}\n\n{fixed}')
        self.assertEqual(github_release.notes(text, 'v1.2.0', '1.1.9'), '## [1.2.0] - 2026-12-03\n\n- Mark.')
        self.assertTrue(github_release.notes(text, 'v1.2.0', '').endswith('- Old.'), 'no final before it')
        self.assertEqual(github_release.notes(text, 'v1.2.0'), '## [1.2.0] - 2026-12-03\n\n- Mark.', 'with no since')

    def test_the_previous_final_of_a_series(self):
        """The newest final of the tag's series that it holds: no candidate, no other series, nothing it lacks."""
        src = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, src, ignore_errors=True)
        env = {**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1'}

        def run(*words):
            """A git command in the repository."""
            subprocess.run(['git', '-C', src, *words], env=env, check=True, capture_output=True)

        run('init', '-q', '-b', 'developer')
        for tags in (['v1.1.0', 'export/v0.9.0'], ['v1.1.5'], ['v1.1.6-rc.1', 'vm2.0.0'], ['v1.2.0', 'export/v1.0.0']):
            run('-c', 'user.name=a', '-c', 'user.email=a@example.com', 'commit', '-q', '--allow-empty', '-m', 'c')
            for tag in tags:
                run('tag', tag)
        run('switch', '-q', '-c', 'other', 'v1.1.0')
        run('-c', 'user.name=a', '-c', 'user.email=a@example.com', 'commit', '-q', '--allow-empty', '-m', 'apart')
        run('tag', 'v1.1.8')
        self.assertEqual(github_release.previous_final(src, 'v1.2.0'), '1.1.5')
        self.assertEqual(github_release.previous_final(src, 'export/v1.0.0'), '0.9.0')
        self.assertEqual(github_release.previous_final(src, 'v1.1.0'), '')
        self.assertEqual(github_release.previous_final(src, 'vm2.0.0'), '')

    def test_the_wrapped_lines_of_the_notes(self):
        """A wrapped item is one line; headings, items and a fenced block keep theirs."""
        lines = ['## [1.2.0]', '', 'One', 'two.', '- An item', '  that wraps.', '  - Inner.', '```', 'a', 'b', '```']
        joined = ['## [1.2.0]', '', 'One two.', '- An item that wraps.', '  - Inner.', '```', 'a', 'b', '```']
        self.assertEqual(github_release.unwrapped(lines), joined)

    def test_the_changelog_of_a_tag(self):
        """By the series of the tag; an item's own; none for a series the profile does not name."""
        own = {'v': 'product/CHANGELOG.md'}
        self.assertEqual(github_release.changelog_of(own, 'v1.2.0'), 'product/CHANGELOG.md')
        self.assertIsNone(github_release.changelog_of(own, 'vm1.2.0'))
        self.assertEqual(github_release.changelog_of({'': 'CHANGELOG.md'}, '1.2.0'), 'CHANGELOG.md')
        self.assertEqual(github_release.changelog_of({'': 'CHANGELOG.md'}, 'export/v1.2.0'), 'export/CHANGELOG.md')


if __name__ == '__main__':
    unittest.main()

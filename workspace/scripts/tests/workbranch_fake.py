"""Stand-ins for git and the git flow in the in-process tests of the work branch libraries (scripts/workbranch/) and of
scripts/work-branch.py, so the coverage gate measures them where git is not installed (its container has none).

FakeGit replaces workbranch.common.git (common.out, common.rev and common.is_ancestor call it): each call is answered
by the first rule whose arguments start with the rule's, else by a small model of the record (git config --local of a
path, its local branches), else by exit 0 with no output. FakeFlow replaces workbranch.common.flow the same way. Not a
test module: discover reads only test*.py. Names are invented (billing-api, example.com).
"""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from workbranch import common  # noqa: E402

SHA_A = 'a' * 40
SHA_B = 'b' * 40
SHA_C = 'c' * 40
SHA_D = 'd' * 40
ZERO = '0' * 40


def answer_of(answer, path, args, stdin, env):
    """The (code, stdout, stderr) of a rule's answer: a tuple, a callable of the call, or a list consumed in order
    (its last item answering every later call)."""
    if isinstance(answer, list):
        current = answer[0] if len(answer) == 1 else answer.pop(0)
        return answer_of(current, path, args, stdin, env)
    if callable(answer):
        return answer(path, args, stdin, env)
    return answer


class FakeGit:
    """common.git answered from rules (on), the record model (record) and the local branches (branches); calls keeps
    each call as (path, args, stdin, env)."""

    def __init__(self):
        """No rule, no record, no call yet."""
        self.rules = []
        self.calls = []
        self.branches = {}
        self.config = {}

    def on(self, *prefix, out='', code=0, err='', path=None, answer=None):
        """Answers the calls whose arguments start with prefix (at path only, when given) with answer, else with
        (code, out, err). A rule added later wins. Returns self."""
        self.rules.insert(0, (path, tuple(prefix), answer if answer is not None else (code, out, err)))
        return self

    def record(self, path, branch, others=(), **fields):
        """A work branch path: its local branches (branch first, then others) and the record of branch (fields:
        the values as git config holds them, text). Returns self."""
        self.branches[path] = [branch, *others]
        store = self.config.setdefault(path, {})
        for key, value in fields.items():
            store[f'branch.{branch}.{key}'] = value
        return self

    def called(self, *prefix, path=None):
        """The calls (their args) whose arguments start with prefix, at path when given."""
        return [args for at, args, _, _ in self.calls if (path is None or at == path) and args[: len(prefix)] == prefix]

    def builtin(self, path, args):
        """The answer of the record model, or None when the call is not one it models."""
        if args[:2] == ('config', '--local'):
            store = self.config.setdefault(path, {})
            if args[2] == '--get-regexp':
                lines = [f'{key} {value}' for key, value in store.items() if re.search(args[3], key)]
                return (0, '\n'.join(lines) + ('\n' if lines else ''), '') if lines else (1, '', '')
            if args[2] == '--get':
                return (0, store[args[3]] + '\n', '') if args[3] in store else (1, '', '')
            if args[2] == '--unset-all':
                store.pop(args[3], None)
                return 0, '', ''
            store[args[2]] = args[3]
            return 0, '', ''
        if args[0] == 'for-each-ref' and args[-1] == 'refs/heads' and path in self.branches:
            return 0, ''.join(f'{name}\n' for name in self.branches[path]), ''
        return None

    def __call__(self, path, *args, check=True, timeout=120, env=None, stdin=None):
        """common.git's signature: the CompletedProcess of the answer; check raises common.Refused as git does."""
        self.calls.append((path, args, stdin, env))
        found = None
        for at, prefix, answer in self.rules:
            if (at is None or at == path) and args[: len(prefix)] == prefix:
                found = answer_of(answer, path, args, stdin, env)
                break
        if found is None:
            found = self.builtin(path, args) or (0, '', '')
        code, out, err = found
        done = subprocess.CompletedProcess(['git', '-C', path, *args], code, out, err)
        if check and code != 0:
            raise common.Refused(f'git {" ".join(args)}: {(err or out).strip() or f"exit {code}"}')
        return done

    def install(self, case):
        """Replaces common.git with this fake for the test case. Returns self."""
        patcher = mock.patch.object(common, 'git', self)
        patcher.start()
        case.addCleanup(patcher.stop)
        return self


class FakeFlow:
    """common.flow answered from rules on its arguments (the git-flow.py command first); calls keeps each call's
    args. The default answer is exit 0 with no output."""

    def __init__(self):
        """No rule, no call yet."""
        self.rules = []
        self.calls = []

    def on(self, *prefix, out='', code=0, why=''):
        """Answers the calls whose arguments start with prefix with (code, out, why); a rule added later wins."""
        self.rules.insert(0, (tuple(prefix), (code, out, why or (f'git-flow.py exit {code}' if code else ''))))
        return self

    def __call__(self, git_flow, *args, timeout=120):
        """common.flow's signature: (exit code, stdout, the reason)."""
        self.calls.append(args)
        for prefix, answer in self.rules:
            if args[: len(prefix)] == prefix:
                return answer
        return 0, '', ''

    def install(self, case):
        """Replaces common.flow with this fake for the test case. Returns self."""
        patcher = mock.patch.object(common, 'flow', self)
        patcher.start()
        case.addCleanup(patcher.stop)
        return self


def completed(code=0, out='', err='', argv=('fake',)):
    """A CompletedProcess of a subprocess the test stands in for."""
    return subprocess.CompletedProcess(list(argv), code, out, err)


def write(path, text=''):
    """Writes a text file, its folders made first. Returns the path."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    return path


def load_entry():
    """scripts/work-branch.py loaded as a module (its name has a hyphen), once."""
    if 'work_branch' not in sys.modules:
        spec = importlib.util.spec_from_file_location('work_branch', SCRIPTS / 'work-branch.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules['work_branch'] = module
        spec.loader.exec_module(module)
    return sys.modules['work_branch']


SCRIPT_FILES = {
    'git_flow': 'scripts/git-flow.py',
    'guard_bash': 'scripts/guard-bash.py',
    'run_record': 'scripts/run-record.py',
    'index': 'scripts/index.py',
    'index_driver': 'scripts/lib/index-driver.sh',
    'session_rename': 'scripts/session-rename.py',
    'validate': 'scripts/validate.sh',
    'compose': 'docker/compose.yaml',
    'gitleaks_config': 'docker/config/gitleaks-history.toml',
    'project_state': 'scripts/aiwp-project-state.sh',
    'custom_repos': 'scripts/custom-repos.sh',
    'agent_copy': 'scripts/agent-copy.py',
    'playground': 'scripts/playground.py',
}


def profile(**changes):
    """A profile of work-branch.py, as scripts/work-branch.json lays out a workspace; changes replace top keys."""
    data = {
        'name': 'aiwp',
        'command': 'wb',
        'remote': 'origin',
        'works': '.work/clones',
        'repos': {'projects': 'projects', 'own': ['custom/pocs', 'custom/tools'], 'single': None},
        'data': {'root': 'custom', 'own_repository': True, 'branch': None, 'remote': 'origin', 'clean': 'own'},
        'scripts': dict(SCRIPT_FILES),
        'playgrounds': '.work/playgrounds',
        'hooks_cwd': '.',
        'work_files': ['gate-*.md', '.gate-*', '.request', 'agent-*.compose.yaml'],
        'gate_record': '.gate-{clone}',
        'settings': '.claude/settings.local.json',
        'index_status': {'run_command': '/request', 'plan_command': '/new-request', 'works_source': 'status'},
    }
    data.update(changes)
    return data


class EntryCase(unittest.TestCase):
    """A workspace root under a temporary folder (projects/billing-api, the data root custom/ with its requests, the
    works folder, the script files), its profile, a fake git and git flow, subprocess.run answered by rules (answer),
    and no Claude Code session in the environment. self.layout is its Layout; main and call run the entry."""

    PROFILE = None

    def setUp(self):
        """The root, the profile, the fakes and the patches."""
        self.wb = load_entry()
        self.root = os.path.realpath(tempfile.mkdtemp(prefix='work-branch-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(os.chdir, os.getcwd())
        for rel in SCRIPT_FILES.values():
            write(os.path.join(self.root, rel))
        self.projects = os.path.join(self.root, 'projects')
        self.source = os.path.join(self.projects, 'billing-api')
        self.data = os.path.join(self.root, 'custom')
        self.works = os.path.join(self.root, '.work', 'clones')
        for folder in (self.source, os.path.join(self.data, 'requests', 'to-do'),
                       os.path.join(self.data, 'requests', 'doing'), self.works):  # fmt: skip
            os.makedirs(folder, exist_ok=True)
        self.profile_path = os.path.join(self.root, 'profile.json')
        with open(self.profile_path, 'w', encoding='utf-8') as handle:
            json.dump(self.PROFILE or profile(), handle)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        for name in ('CLAUDE_CODE_SESSION_ID', 'CLAUDECODE', 'AIWP_SECRETS_CMD', 'AIWP_DOCKER', 'AIWP_VALIDATE'):
            os.environ.pop(name, None)
        self.git = FakeGit().install(self)
        self.flow = FakeFlow().install(self)
        self.answers = []
        self.runs = []
        patcher = mock.patch.object(subprocess, 'run', side_effect=self.dispatch)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.layout = self.wb.Layout(self.root, self.profile_path)

    def answer(self, word, code=0, out='', err='', result=None):
        """Answers the subprocess.run calls whose argv holds the word (an element) with (code, out, err), or with
        result (a CompletedProcess, an exception raised, or a callable of the argv and keywords); later wins."""
        self.answers.insert(0, (word, result if result is not None else completed(code, out, err)))

    def dispatch(self, argv, **kwargs):
        """The stand-in of subprocess.run: the first answer whose word is in argv, else exit 0."""
        self.runs.append((list(argv), kwargs))
        for word, result in self.answers:
            if word in argv:
                if isinstance(result, BaseException):
                    raise result
                if callable(result):
                    return result(argv, **kwargs)
                return result
        return completed(0)

    def ran(self, word):
        """The argvs of the subprocess.run calls holding word."""
        return [argv for argv, _ in self.runs if word in argv]

    def call(self, function, *args, **kwargs):
        """Runs a function of the entry: (its result, or the code of Stop; stdout; stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                result = function(*args, **kwargs)
            except self.wb.Stop as stop:
                result = stop.code
        return result, out.getvalue(), err.getvalue()

    def main(self, *argv, stdin=''):
        """main with --root and --profile, stdin given: (exit code, stdout, stderr)."""
        with mock.patch.object(sys, 'stdin', io.StringIO(stdin)):
            return self.call(self.wb.main, ['--root', self.root, '--profile', self.profile_path, *argv])

    def stops(self, code, function, *args, **kwargs):
        """Asserts the function stops with code; returns its stderr."""
        result, _, err = self.call(function, *args, **kwargs)
        self.assertEqual(result, code, err)
        return err

    def clone(self, work='2026-12-10-total', name='billing-api', branch='feat/total', **fields):
        """A clone folder <works>/<work>/<name> with a .git folder, recorded in the fake git. Returns its path."""
        path = os.path.join(self.works, work, name)
        os.makedirs(os.path.join(path, '.git'), exist_ok=True)
        self.git.record(path, branch, **fields)
        self.git.on('rev-parse', '--show-toplevel', out=path + '\n', path=path)
        return path

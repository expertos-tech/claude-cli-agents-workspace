"""Tests of workbranch.place: the judge of place, on work branch paths with their record. Invented data only."""

import os
import sys
import tempfile
import unittest

import helpers
from helpers import git
from workbranch import common, place, record

SESSION = 'session-a'


class PlaceCase(helpers.RepoCase):
    """Work branch paths cloned from one source: the session's own (feat/invoice-total), another session's, one on
    developer, and one with no recorded session."""

    def setUp(self):
        """Builds the source and the paths."""
        super().setUp()
        self.source, _ = self.repo()
        self.clones = os.path.join(self.base, 'clones')
        self.own = self.work_path('own', 'feat/invoice-total', SESSION)
        self.other = self.work_path('other', 'feat/refund', 'session-b')
        self.permanent = self.work_path('permanent', 'developer', SESSION)
        self.loose = self.work_path('loose', 'feat/export', None)
        self.paths = [self.own, self.other, self.permanent, self.loose]
        for name in ('src/app.py', 'src/b.py', 'f'):
            full = os.path.join(self.own, name)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w', encoding='utf-8') as handle:
                handle.write('x\n')
        os.makedirs(os.path.join(self.base, 'outside'))
        os.symlink(os.path.join(self.base, 'outside'), os.path.join(self.own, 'link'))

    def work_path(self, name, branch, session):
        """A clone of the source holding only the branch given, its record naming the session (None: none)."""
        path = os.path.join(self.clones, name, 'billing-api')
        git(self.base, 'clone', '-q', self.source, path)
        if branch != 'developer':
            git(path, 'switch', '-q', '-c', branch)
        for other in git(path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if other != branch:
                git(path, 'branch', '-q', '-D', other)
        record.write(path, base='developer', session=session)
        return path

    def judge(self, line, cwd=None, session=SESSION, home=True):
        """The verdict of a line run from cwd (the own path by default), the home folder <base>/home given (home
        False: none given)."""
        return place.judge(line, cwd or self.own, None, self.paths, session, helpers.GIT_FLOW, helpers.GUARD_BASH,
                           home=os.path.join(self.base, 'home') if home else None)  # fmt: skip


class GuardTest(PlaceCase):
    """The command-line parser given as an argv."""

    def test_a_parser_given_as_an_argv(self):
        """The Python file of the argv is loaded as the module, the words after it its sys.argv while it loads; the
        judge answers with it; this process's sys.argv is as before; an argv with no file is a usage error."""
        file = os.path.join(self.base, 'bound guard.py')
        with open(file, 'w', encoding='utf-8') as handle:
            handle.write(
                'import importlib.util\nimport sys\n\nGIVEN = sys.argv[1:]\n'
                f'spec = importlib.util.spec_from_file_location("bound", {helpers.GUARD_BASH!r})\n'
                'module = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(module)\n'
                'globals().update({k: v for k, v in vars(module).items() if not k.startswith("__")})\n'
            )
        before, guard = list(sys.argv), ['python3', '-I', file, '--profile', 'a b.json']
        self.assertEqual(place.load_guard(guard).GIVEN, ['--profile', 'a b.json'])
        self.assertEqual(sys.argv, before)
        verdict = place.judge('ls src', self.own, None, self.paths, SESSION, helpers.GIT_FLOW, guard)
        self.assertEqual(verdict.outcome, place.RUN, verdict.reason)
        with self.assertRaises(common.Usage):
            place.load_guard(['python3', '-m', 'guard'])


class OwnerTest(PlaceCase):
    """owner_of and own_path_of."""

    def test_owner_of_maps_a_folder_to_its_path(self):
        """A folder inside a path belongs to it; one outside every path to none."""
        self.assertEqual(place.owner_of(os.path.join(self.own, 'src'), self.paths), self.own)
        self.assertIsNone(place.owner_of(self.clones, self.paths))
        self.assertIsNone(place.owner_of(None, self.paths))
        self.assertIsNone(place.owner_of('/x/$HOME', self.paths))

    def test_owner_of_takes_the_deepest_path(self):
        """A path nested in another belongs to the inner one."""
        inner = os.path.join(self.own, 'src')
        self.assertEqual(place.owner_of(os.path.join(inner, 'app.py'), [self.own, inner]), inner)

    def test_own_path_of_the_session(self):
        """The path whose record names the session; none for an unknown session or none given."""
        self.assertEqual(place.own_path_of(SESSION, [self.other, self.own]), self.own)
        self.assertIsNone(place.own_path_of('session-z', self.paths))
        self.assertIsNone(place.own_path_of(None, self.paths))


class RunTest(PlaceCase):
    """Lines that stay in the session's own path and reach no remote system run with no question."""

    def test_lines_that_stay_run(self):
        """Lines that stay in the own path, with no remote, run."""
        for line in (
            'pytest -x', 'npm test', "sed -i 's/a/b/' src/app.py", 'echo x > notes.txt',
            "cat <<'EOF' > src/new.py\nprint(1)\nEOF", 'npm install', 'pip install -r requirements.txt', 'uv sync',
            'go mod download', 'mvn -q package', 'dotnet restore', 'git add -A && git commit -m x',
            'git status 2>&1 | tail -3', 'make test > /dev/null 2>&1', 'rm -rf build', 'ls src/*.py',
            'cd src && pytest ../tests', 'python3 -m pytest -q --junitxml=reports/out.xml',
            'npx playwright test --base-url=http://localhost:3000', 'git log --oneline -5',
            'mkdir -p src/a && touch src/a/b.py', 'cp src/app.py src/c.py', 'rm -f ./*.pyc',
            'git commit -m "fix: read a/b paths, see docs"', 'npm test &', 'python3 -c "print(1)"',
            'perl -pi -e "s/a/b/" f', 'for n in 1 2; do npm test; done', 'git merge origin/developer',
            'cp /dev/null empty.txt', 'cat /dev/null', 'dd if=/dev/null of=empty.txt', 'git config --list',
            'git config --get user.name', 'git config --local --get-regexp "^branch"', 'git config -l --name-only',
            'find . -name "*.pyc" -delete', 'find build -delete', 'find . -type f', 'find src -exec rm -rf {} +',
            'chmod +x build.sh', 'chmod 755 .', 'chmod -R u+w src', 'find . -name "*.sh" -exec chmod +x {} +',
            'find . -type f -not -path "*/.git/*" -exec chmod 644 {} +', 'find . ! -path "*/.git/*" -type f -delete',
            'find . -type f -not -path "*/.git/*" -exec chmod 644 {} \\;', 'find . -name .gitkeep -delete',
            'find . \\( -name "*.a" -o -name "*.b" \\) -delete', 'find . -name "*.a" -o -name "*.b" -delete',
            'find . -type f -exec grep -l x {} \\; -not -path "*/.git/*" -delete',
            'find . -type d -name hooks -not -path "*/.git/*" -exec rm -rf {} +',
            'find . -name .github -exec rm -rf {} +', 'find . -name "*.py" -exec sed -i s/a/b/ {} +',
            "find . -name '*.pyc' -exec sh -c 'rm -f {}' \\;", 'find . -type f -exec wc -l {} +',
            "find . -type f -not -path '*/.git/*' -exec sh -c 'chmod 644 {}' \\;",
            'find . -type d -empty -not -path "*/.git/*" -delete', 'find . -name node_modules -prune -exec rm -rf {} +',
        ):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.RUN, (line, verdict.reason))
            self.assertEqual((verdict.place, verdict.branch), (self.own, 'feat/invoice-total'))
            self.assertEqual(verdict.warnings, ())

    def test_from_a_folder_inside_the_path(self):
        """A line from a subfolder belongs to the path holding it."""
        self.assertEqual(self.judge('pytest ../tests', os.path.join(self.own, 'src')).outcome, place.RUN)

    def test_no_recorded_session_runs_with_a_warning(self):
        """A path whose record names no session runs, with a warning naming it."""
        verdict = self.judge('npm test', self.loose)
        self.assertEqual(verdict.outcome, place.RUN, verdict.reason)
        self.assertEqual(len(verdict.warnings), 1)
        self.assertIn('records no session', verdict.warnings[0])

    def test_a_terminal_checks_no_owner(self):
        """With no session (a terminal), another session's path is not refused for its owner."""
        self.assertEqual(self.judge('npm test', self.other, session=None).outcome, place.RUN)


class DenyTest(PlaceCase):
    """The wrong place is denied, naming the path, its branch and where the session's own branch is."""

    def assert_denied(self, line, cwd=None, *words):
        """The line is denied, the reason holding each word and the MUST NOT line."""
        verdict = self.judge(line, cwd)
        self.assertEqual(verdict.outcome, place.DENY, (line, verdict.reason))
        self.assertIn('You MUST NOT run this command there.', verdict.reason)
        for word in words:
            self.assertIn(word, verdict.reason, line)
        return verdict

    def test_a_permanent_branch(self):
        """A path on developer is denied, saying where the session works."""
        verdict = self.assert_denied('npm test', self.permanent, 'on developer, a permanent branch')
        self.assertIn(f'This session works on feat/invoice-total at {self.own}.', verdict.reason)
        self.assertTrue(verdict.reason.startswith(f'denied: {self.permanent} is on developer'))

    def test_another_sessions_path(self):
        """A path whose record names another session is denied."""
        self.assert_denied('npm test', self.other, 'feat/refund, the work branch of another session')

    def test_no_work_branch_path(self):
        """A folder in no work branch path is denied."""
        self.assert_denied('npm test', self.clones, 'is in no work branch path')

    def test_a_path_with_two_recorded_branches(self):
        """A path of the list where two local branches record a base is no work branch path; a side branch with no
        record beside the work branch is allowed."""
        git(self.loose, 'branch', 'feat/side')
        self.assertEqual(self.judge('npm test', self.loose).outcome, place.RUN)
        git(self.loose, 'config', '--local', 'branch.feat/side.base', 'developer')
        self.assert_denied('npm test', self.loose, 'is no work branch path')

    def test_paths_outside_the_own_path(self):
        """A command that names, redirects to or moves to a path outside the own path is denied."""
        for line, word in (
            ('cat /etc/hosts', '/etc/hosts is outside the work branch path'), ('cd ../../other/billing-api && make',
            f'{self.other} is in {self.other}, on feat/refund, another work branch'),
            ('cd ../../permanent/billing-api && make', 'on developer, a permanent branch'),
            ('rm -rf ~/x', 'is outside'), ('cp f ../../other/billing-api/f', 'on feat/refund'),
            ('cat link/secret', 'outside'), ('echo x > link/y', 'outside'), ('make DESTDIR=/opt install', '/opt'),
            ('dd if=f of=/etc/x', '/etc/x'), ('tar xf a.tar -C ..', 'outside'), ('cd .. && ls', 'outside'),
            ('cd && ls', 'outside'), ('npm test; cd ../../other/billing-api && npm test', 'feat/refund'),
            ('env -C /etc ls', '/etc'), ('cat < /etc/passwd', '/etc/passwd'), ('make 2> ../log.txt', 'outside'),
            ('> /etc/x', '/etc/x'), ('exec 3>/etc/x', '/etc/x'),
            ('git -C ../../other/billing-api status', 'feat/refund'),
            ('sudo cat x; cat /etc/hosts', '/etc/hosts'),
        ):  # fmt: skip
            self.assert_denied(line, None, word, 'This session works on feat/invoice-total')


class HomeTest(PlaceCase):
    """The home folder comes from the input, never from the environment."""

    def test_home_is_the_one_given(self):
        """~/x names the home given; with none given, where it leads cannot be told: it asks."""
        verdict = self.judge('rm -rf ~/x')
        self.assertEqual(verdict.outcome, place.DENY, verdict.reason)
        self.assertIn(os.path.join(self.base, 'home', 'x') + ' is outside', verdict.reason)
        verdict = self.judge('rm -rf ~/x', home=False)
        self.assertEqual(verdict.outcome, place.ASK, verdict.reason)


class FindLineTest(unittest.TestCase):
    """The expression of a find tried on files, with no repository."""

    FILES = (('.', 'd', 'the .git'), ('./.git', 'd', 'something'), ('./.git/refs', 'd', ''),
             ('./.git/config', 'f', ''), ('./.git/hooks', 'd', 'something'),
             ('./.git/hooks/pre-push', 'f', ''))  # fmt: skip

    def test_what_each_expression_reaches(self):
        """The files each line's actions reach, and what they do to them."""
        below, wipes, changes = [name for name, *_ in self.FILES], place.WIPES, place.CHANGES
        for line, does, names in (
            ('-delete', wipes, ['./.git/refs', './.git/config', './.git/hooks/pre-push']),
            ('-exec rm -rf {} +', wipes, below),
            ('-exec chmod 644 {} +', changes, below[1:]),
            ('-exec chmod -R 644 {} +', changes, below),
            ('-type d -empty -delete', wipes, ['./.git/refs']),
            ('-type f -exec sudo -u acme chmod 644 {} ;', place.HANDS, ['./.git/config', './.git/hooks/pre-push']),
            ('-type f -name *.pyc -exec sudo -u acme rm {} ;', place.HANDS, []),
            ('-name hooks -exec rm -rf {} +', wipes, ['./.git/hooks']),
            ('-iname CONFIG -delete', wipes, ['./.git/config']),
            ('-path */hooks/* -delete', wipes, ['./.git/hooks/pre-push']),
            ('-type f ! -name config -delete', wipes, ['./.git/hooks/pre-push']),
            ('( -name config -o -name x ) -delete', wipes, ['./.git/config']),
            ('-type f -a ! ( -name config -or -name pre-* ) -delete', wipes, []),
            ('-name x -o -type f -delete', wipes, ['./.git/config', './.git/hooks/pre-push']),
            ('-name x , -name config -delete', wipes, ['./.git/config']),
            ('-exec grep -l x {} ; -name x -delete', wipes, []),
            ('-type f -not -path */.git/* -delete', wipes, []),
            ('-name x\\y -type f -delete', wipes, ['./.git/config', './.git/hooks/pre-push']),
            ('-type f', '', []),
        ):  # fmt: skip
            found = place.FindLine(line.split())
            reached = [name for name, *rest in self.FILES if found.reached(name, *rest)]
            self.assertEqual(reached, names, line)
            self.assertEqual(found.acts, [does] if does else [], line)

    def test_the_files_below_a_starting_point(self):
        """The folders down to the store, the store and what it holds, each as find writes it from that point; a store
        that is a file (a linked worktree) is one file."""
        with tempfile.TemporaryDirectory() as base:
            os.makedirs(os.path.join(base, 'own', 'store', 'refs'))
            for name in ('store/config', 'link'):
                with open(os.path.join(base, 'own', name), 'w', encoding='utf-8'):
                    pass
            found = list(place.git_files(base, '..', os.path.join(base, 'own', 'store')))
            self.assertEqual(found, [('..', 'd', 'the .git'), ('../own', 'd', 'the .git'),
                                     ('../own/store', 'd', 'something'), ('../own/store/refs', 'd', ''),
                                     ('../own/store/config', 'f', '')])  # fmt: skip
            found = list(place.git_files(os.path.join(base, 'own'), '.', os.path.join(base, 'own', 'link')))
            self.assertEqual(found, [('.', 'd', 'the .git'), ('./link', 'f', '')])


class AskTest(PlaceCase):
    """The right place, but a remote system or what the judge cannot tell: the permission mode judges it."""

    def test_a_find_that_deletes_the_path_asks_as_rm_does(self):
        """find deleting or moving everything from the path, a folder holding it or its .git, with nothing that narrows
        it: the reason of rm -rf . with its own name."""
        os.makedirs(os.path.join(self.own, '.git', 'hooks'), exist_ok=True)
        with open(os.path.join(self.own, '.git', 'hooks', 'pre-push'), 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\n')
        for line in (
            'rm -rf .', 'find . -delete', 'find -delete', 'find "$PWD" -mindepth 1 -delete', 'find .git -delete',
            'find . -exec rm -rf {} +', 'find . -execdir rm {} \\;', 'cd src && find .. -delete',
            'find . ! -name keep -delete', 'find src . -delete', 'find .GIT -delete',
            # an action before the tests runs on everything
            'find . -delete -name "*.pyc"', 'find . -type f -delete -not -path "*/.git/*"',
            'find . -exec rm -rf {} + -type f ! -path "*/.git/*"',
            # what the tests leave is the .git, or holds it
            'find . -type f ! ! -path "*/.git/*" -delete', 'find . -path "./.git/*" -delete',
            'find . -name .git -exec rm -rf {} +', 'find . ! \\( -name keep -o -name other \\) -delete',
            'find . -name keep -o -delete', 'find . \\( -name keep -o -type f \\) -delete',
            'find . -mtime +30 -delete', 'find . -type f -size +1M -delete', 'find . -name keep , -delete',
            # a name the .git has too
            'find . -type d -name hooks -exec rm -rf {} +', 'find . -name config -delete',
            'find . -maxdepth 1 -name "*.*" -exec rm -rf {} +', 'find . -path "*/hooks/*" -delete',
            'find . -path "./*" -delete', 'find . -name "*git*" -exec rm -rf {} +',
            # a pattern that is not told
            'find . -regex ".*[.]pyc" -delete',
        ):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, line)
            name = 'rm' if line.startswith('rm') else 'find'
            self.assertEqual(verdict.reason, f'{name} deletes or moves the .git of {self.own}, with its hooks', line)

    def test_a_command_not_known_to_only_read(self):
        """A find that gives a file of the .git to a shell, or to any command but one known to only read, asks."""
        for line in (
            "find . -type f -mtime +30 -exec sh -c 'echo {}; rm -f {}' \\;", "find . -exec bash -c 'chmod 644 {}' \\;",
            'find . -exec env rm -rf {} +', 'find . -exec sudo -u acme chown acme {} +', 'find . -exec shred -u {} +',
            'find . -type f -exec sed -i s/a/b/ {} +', 'find . -exec stdbuf -oL rm {} +',
            'find . -type f -exec xxd {} {}.hex \\;',
        ):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, line)
            self.assertEqual(verdict.reason, f'find {place.HANDS} the .git of {self.own}, with its hooks', line)

    def test_an_expression_too_deep_to_read(self):
        """A find of thousands of nested parentheses asks: a refusal, not a crash."""
        verdict = self.judge('find . ' + r'\( ' * 3000 + '-name x ' + r'\) ' * 3000 + '-delete')
        self.assertEqual((verdict.outcome, verdict.reason), (place.ASK, 'a path of the line cannot be resolved'))

    def test_a_change_of_modes_of_the_whole_path_asks(self):
        """chmod, chown and chgrp of the path with everything in it, and a find that runs one of them there, reach the
        hooks of its .git; of a folder inside it, or of the path alone, they do not (RunTest)."""
        os.makedirs(os.path.join(self.own, '.git', 'hooks'), exist_ok=True)
        for line in (
            'chmod -R 644 .', f'chmod --recursive a-x {self.own}', 'chown -Rh acme .', 'chgrp -R acme src/..',
            'cd src && chmod -R 644 ..', 'find . -type f -exec chmod 644 {} +', 'find -execdir chown acme {} \\;',
            'find . -not -path "*/.git/*" -exec chmod 600 {} +',
            'find . ! -type f ! -path "*/.git/*" -exec chmod 600 {} +',
            'find . -type f ! -path "*/build/*" -exec chmod 600 {} +',
            'find . -type f ! -path "*/.git/*" -o -exec chmod 600 {} +',
            'find . -exec chmod 644 {} + -type f -not -path "*/.git/*"', 'find . -name hooks -exec chmod -R 644 {} +',
            'cd src && find .. -type f -not -path "./.git/*" -exec chmod 644 {} +',
        ):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, line)
            name = next(word for word in ('find', 'chmod', 'chown', 'chgrp') if word in line)
            said = f'{name} changes the modes or the owner of the .git of {self.own}, with its hooks'
            self.assertEqual(verdict.reason, said, line)

    def test_remote_and_unclear_lines_ask(self):
        """A remote, a global install, a wrapper it cannot follow, a variable, code or a local secret file asks."""
        for line in (
            'npm publish', 'git push', 'git push origin HEAD', 'ssh host ls', 'scp f host:/x',
            'curl -s https://example.com', 'twine upload dist/x.whl', 'cargo publish', 'mvn deploy', 'gh pr list',
            'git remote add o x', 'git config core.hooksPath x', 'uv run aws s3 ls', 'docker push x',
            'psql -c "select 1"',
            'npm install -g x', 'pip install --user x', 'go install x@latest', 'npm config set registry x',
            'cat $HOME/.ssh/id_rsa', 'cd "$X" && make', 'echo a | xargs rm', 'sudo make install', 'rm -rf .',
            'ln -s /etc x', 'cat {a,../../x}', 'ls .*', 'ls ../*', 'git clone file:///etc/r y',
            'python3 -c "import os; os.remove(\'/etc/x\')"', 'git commit -m "see ../../notes"', 'cat .env',
            'cat .git/config', 'gcc -o/etc/x a.c', 'bash -c "ls \'x"', 'cat "a\x00b"',
            'git config user.name x', 'git config --unset user.name', 'git config --global --list',
            'git config --system --get user.name',
        ):  # fmt: skip
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, (line, verdict.reason))
            self.assertTrue(verdict.reason, line)
            self.assertEqual(verdict.place, self.own)

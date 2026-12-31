"""Tests of workbranch.containers and workbranch.kept_git, on a docker that answers from a table
(containers-cases.json): no docker runs. Invented data only."""

import json
import os
import unittest
from unittest import mock

import helpers
from helpers import git
from workbranch import containers, kept_git, place, record, run

SESSION = 'session-a'


def cases(path):
    """The table, {path} replaced by the work branch path."""
    with open(os.path.join(helpers.FIXTURES, 'containers-cases.json'), encoding='utf-8') as file:
        return json.loads(file.read().replace('{path}', path))


class Docker(containers.Engine):
    """A docker with what the table says is there."""

    def __init__(self, table):
        """there: {kind: {name: identity}}; folders: where the containers of a compose project were started."""
        super().__init__()
        self.there = {kind: dict(names) for kind, names in table['there'].items()}
        self.said, self.config, self.folders, self.host = table['said'], table['compose'], set(), ''

    def elsewhere(self):
        """The machine it is on."""
        return self.host

    def show(self, kind, name, form):
        """What inspect says."""
        identity = self.there[kind].get(name)
        if identity is None or form == containers.IDENTITY[kind]:
            return identity
        return json.dumps(self.said.get(name, {}))

    def project_folders(self, project):
        """The folders of the project."""
        return self.folders

    def compose(self, command, folder, env):
        """What compose resolves; the name -p gives."""
        name = command[command.index('-p') + 1] if '-p' in command else 'billing-api'
        return {**self.config, 'name': name}


class ContainersCase(helpers.RepoCase):
    """One work branch path of the session."""

    def setUp(self):
        """The path, with a compose file, a folder and a link that leaves it."""
        super().setUp()
        source, _ = self.repo()
        self.path = os.path.realpath(os.path.join(self.base, 'clones', 'own', 'billing-api'))
        git(self.base, 'clone', '-q', source, self.path)
        git(self.path, 'switch', '-q', '-c', 'feat/invoice-total')
        for other in git(self.path, 'for-each-ref', '--format=%(refname:short)', 'refs/heads').splitlines():
            if other != 'feat/invoice-total':
                git(self.path, 'branch', '-q', '-D', other)
        record.write(self.path, base='developer', session=SESSION)
        os.makedirs(os.path.join(self.path, 'src'))
        os.makedirs(os.path.join(self.base, 'outside'))
        os.symlink(os.path.join(self.base, 'outside'), os.path.join(self.path, 'link'))
        with open(os.path.join(self.path, 'compose.yaml'), 'w', encoding='utf-8') as file:
            file.write('services: {}\n')
        self.table = cases(self.path)
        self.docker = Docker(self.table)
        real = containers.Engine
        self.addCleanup(setattr, containers, 'Engine', real)
        containers.Engine = lambda _program='docker': self.docker

    def judge(self, line, path=None):
        """The verdict of a line."""
        return place.judge(line, path or self.path, None, [self.path], SESSION, helpers.GIT_FLOW, helpers.GUARD_BASH,
                           home=os.path.join(self.base, 'home'))  # fmt: skip

    def check(self, lines):
        """Each line runs, or asks with its reason. The record of the path and the type of its branch are read once:
        they are the same for every line."""
        found = record.read(self.path)
        for module, name, answer in ((place.record, 'read', found), (place, 'is_permanent', False)):
            patched = mock.patch.object(module, name, return_value=answer)
            patched.start()
            self.addCleanup(patched.stop)
        for line, why in lines:
            with self.subTest(line=line):
                verdict = self.judge(line)
                if '> /srv' in line:
                    self.assertEqual(verdict.outcome, place.DENY)
                else:
                    self.assertEqual(verdict.outcome, place.ASK if why else place.RUN, verdict.reason)
                self.assertIn(why, verdict.reason)


class JudgeTest(ContainersCase):
    """What stays runs, what leaves the path or what the work made asks."""

    def test_the_lines_of_docker(self):
        """The table of docker."""
        self.check(self.table['lines'])

    def test_the_lines_of_compose(self):
        """The table of compose."""
        self.check(self.table['composeLines'])

    def test_a_compose_project_another_folder_started(self):
        """The main checkout has the name of the clone: its containers and its volumes are not the work's."""
        self.docker.folders = {'/srv/billing-api'}
        for line in ('docker compose down', 'docker compose run --rm api npm test', 'docker compose stop'):
            verdict = self.judge(line)
            self.assertEqual(verdict.outcome, place.ASK, line)
            self.assertIn('is running from /srv/billing-api: give this one a name of its own', verdict.reason)
        self.docker.folders = {self.path}
        self.assertEqual(self.judge('docker compose down').outcome, place.RUN)
        self.docker.there['volume']['billing-api_data'] = 'of the checkout'
        self.assertIn('was not made by this work', self.judge('docker compose down -v').reason)
        self.assertIn('was there before this work', self.judge('docker compose up db').reason)

    def test_no_compose_file_in_the_path(self):
        """compose looks for its file in the folders above too: none of them is of the work."""
        os.unlink(os.path.join(self.path, 'compose.yaml'))
        self.assertIn('no compose file in the work branch path', self.judge('docker compose up db').reason)

    def test_an_engine_of_another_machine(self):
        """Nothing runs there with no question."""
        self.docker.host = 'ssh://192.0.2.1'
        for line in ('docker run --rm alpine ls', 'docker compose up db', 'docker-compose up db'):
            self.assertIn('its engine is on another machine: ssh://192.0.2.1', self.judge(line).reason)

    def test_what_the_plan_says(self):
        """The .git is kept only when the whole path is given to write; what is made is named."""
        for line, writes, creates in (
            ('docker run --rm -v ./:/r:ro alpine ls', False, []),
            ('docker run --rm -v ./src:/r alpine ls', False, []),
            ('docker run --rm -v ./:/r alpine ls', True, []),
            ('docker run -d --name x -v y:/d alpine ls', False, [('volume', 'y'), ('container', 'x')]),
            ('docker compose up db', False, [('volume', 'billing-api_data'), ('network', 'billing-api_default')]),
        ):
            plan = self.judge(line).containers
            self.assertEqual((plan.git, plan.creates), (writes, creates), line)
        self.assertIsNone(self.judge('ls src').containers)


class LedgerTest(ContainersCase):
    """What the work made is the work's, and only that."""

    def test_what_a_line_made_is_removed_by_the_next(self):
        """A volume of the work goes with no question; the same name, made again by somebody else, does not."""
        containers.remember(self.path, containers.Plan(creates=[('volume', 'pg-data'), ('container', 'pg')]))
        self.docker.there['volume']['pg-data'] = 'v9'
        self.docker.there['container']['pg'] = 'c9'
        for line in ('docker volume rm pg-data', 'docker rm -f pg', 'docker run --rm -v pg-data:/d alpine ls'):
            self.assertEqual(self.judge(line).outcome, place.RUN, line)
        self.docker.there['volume']['pg-data'] = 'v10'
        self.assertIn('was not made by this work', self.judge('docker volume rm pg-data').reason)

    def test_an_image_built_again(self):
        """It has another identity, and is the work's still."""
        build = 'docker build -t acme-api:test .'
        for identity in ('i5', 'i6'):
            containers.remember(self.path, self.judge(build).containers)
            self.docker.there['image']['acme-api:test'] = identity
            self.assertEqual(self.judge('docker rmi acme-api:test').outcome, place.RUN)

    def test_an_image_that_was_there_with_a_second_name(self):
        """The name the work gave is the work's; the image keeps the name it had."""
        containers.remember(self.path, self.judge('docker tag acme-api:dev acme-api').containers)
        self.docker.there['image'].update({name: 'i1' for name in ('acme-api', 'acme-api:latest')})
        for line in ('docker rmi acme-api', 'docker rmi acme-api:latest', 'docker build -t acme-api .'):
            self.assertEqual(self.judge(line).outcome, place.RUN, line)
        for line in ('docker rmi acme-api:dev', 'docker build -t acme-api:dev .', 'docker rmi i1'):
            self.docker.there['image']['i1'] = 'i1'
            self.assertEqual(self.judge(line).outcome, place.ASK, line)

    def test_what_was_there_never_becomes_the_works(self):
        """A container of a name taken; compose with an image that is there, which it does not build again."""
        for line, creates in (
            ('docker run -d --name acme-db alpine ls', []),
            ('docker compose run --rm old ls', [('network', 'billing-api_default')]),
        ):
            self.assertEqual(self.judge(line).containers.creates, creates, line)

    def test_a_ledger_that_cannot_be_read_holds_nothing(self):
        """It is read as empty, never as a yes."""
        with open(containers.ledger_of(self.path), 'w', encoding='utf-8') as file:
            file.write('{"made": 1')
        self.assertIn('was not made by this work', self.judge('docker rm acme-db').reason)


class KeptGitTest(ContainersCase):
    """The hooks and the configuration of the .git."""

    def setUp(self):
        """A hook in the path."""
        super().setUp()
        self.hook = os.path.join(self.path, '.git', 'hooks', 'pre-push')
        os.makedirs(os.path.dirname(self.hook), exist_ok=True)
        with open(self.hook, 'w', encoding='utf-8') as file:
            file.write('#!/bin/sh\n')
        os.chmod(self.hook, 0o755)

    def config(self, *args):
        """git config of the path."""
        return git(self.path, 'config', '--local', *args)

    def test_what_changed_is_put_back_and_said(self):
        """A hook changed, one added, one gone, a key set; the content and the mode of before."""
        self.config('core.hooksPath', 'x')
        kept = kept_git.take(self.path)
        os.chmod(self.hook, 0o644)
        with open(self.hook + '.new', 'w', encoding='utf-8') as file:
            file.write('x')
        self.config('core.hooksPath', '.husky')
        self.config('alias.p', 'push --no-verify')
        self.assertEqual(kept_git.put_back(kept), ['hooks/pre-push', 'hooks/pre-push.new', 'alias.p', 'core.hookspath'])
        self.assertEqual(os.stat(self.hook).st_mode & 0o777, 0o755)
        self.assertFalse(os.path.exists(self.hook + '.new'))
        self.assertEqual(self.config('--get', 'core.hooksPath').strip(), 'x')
        self.assertEqual(kept_git.put_back(kept), [])

    def test_a_configuration_git_cannot_read(self):
        """It comes back whole."""
        kept = kept_git.take(self.path)
        with open(os.path.join(self.path, '.git', 'config'), 'w', encoding='utf-8') as file:
            file.write('[core')
        self.assertEqual(kept_git.put_back(kept), ['config'])
        self.assertEqual(record.read(self.path)['session'], SESSION)

    def test_a_push_of_the_path_meanwhile_is_no_change(self):
        """The record of what was pushed stays as the push left it."""
        kept = kept_git.take(self.path)
        self.config('branch.feat/invoice-total.pushed', 'a' * 40)
        self.assertEqual(kept_git.put_back(kept), [])
        self.assertEqual(self.config('--get', 'branch.feat/invoice-total.pushed').strip(), 'a' * 40)


class RunTest(ContainersCase):
    """A line of docker run through the execution record, docker a script of the test."""

    def run_line(self, line, script):
        """run.run with a docker on the PATH that runs the script; (exit code, stderr)."""
        folder = os.path.join(self.base, 'bin')
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, 'docker'), 'w', encoding='utf-8') as file:
            file.write(f'#!/bin/sh\n{script}\n')
        os.chmod(os.path.join(folder, 'docker'), 0o755)
        before = os.environ['PATH']
        self.addCleanup(os.environ.__setitem__, 'PATH', before)
        os.environ['PATH'] = f'{folder}{os.pathsep}{before}'
        main, said = os.path.join(self.base, 'main-root'), os.path.join(self.base, 'stderr')
        os.makedirs(main, exist_ok=True)
        with open(said, 'w', encoding='utf-8') as err, open(os.devnull, 'w', encoding='utf-8') as out:
            code = run.run(self.path, line.split(), SESSION, [self.path], main, helpers.RUN_RECORD, helpers.GIT_FLOW,
                           helpers.GUARD_BASH, level=3, stdout=out, stderr=err)  # fmt: skip
        os.environ['PATH'] = before
        with open(said, encoding='utf-8') as file:
            return code, file.read()

    def test_a_test_in_a_container_runs_and_is_recorded(self):
        """The test of the report; its exit code goes through."""
        line = 'docker run --rm -v ./:/r:ro -w /r node:24-bookworm-slim node --test brand/tests/brand.test.mjs'
        for script, want in (('exit 0', 0), ('exit 7', 7)):
            self.assertEqual(self.run_line(line, script)[0], want)
        self.assertEqual(len(helpers.steps(os.path.join(self.base, 'main-root'))), 2)

    def test_a_container_that_changes_the_git_fails(self):
        """What it changed is said and is as before."""
        script = 'git config core.hooksPath .husky'
        code, said = self.run_line('docker run --rm -v ./:/r -w /r node:24 npm ci', script)
        self.assertEqual(code, 1)
        self.assertIn('error: the container changed the .git of', said)
        self.assertIn('core.hookspath', said)
        self.assertEqual(git(self.path, 'config', '--local', '--default', '', '--get', 'core.hooksPath').strip(), '')

    def test_what_a_run_makes_is_kept_before_it_runs(self):
        """A run cut in the middle left it made all the same."""
        self.assertEqual(self.run_line('docker run -d --name pg-test postgres:16', 'exit 1')[0], 1)
        self.docker.there['container']['pg-test'] = 'c7'
        self.assertEqual(self.judge('docker rm -f pg-test').outcome, place.RUN)

    def test_a_refusal_says_how_a_test_of_a_flow_goes_on(self):
        """It names the step of the flow, not only a command the flow does not let through."""
        with self.assertRaises(run.Asked) as caught:
            self.run_line('docker volume rm acme-data', 'exit 0')
        self.assertIn('A test of a flow: end its step with barred', str(caught.exception))


if __name__ == '__main__':
    unittest.main()

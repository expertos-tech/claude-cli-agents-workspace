"""Tests of parity.py and parity/ that need no repository with commits: canned texts, states and command lines, and one
scenario run whole against a stand-in of the command, in temporary folders.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_parity.py [--plan <file>] [<TestCase>[.<test>]...]
--plan: the plan the matrix is checked against (default: PLAN below, from the root of the repository; not there: that
test is skipped).
"""

import contextlib
import copy
import importlib.util
import io
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
COMMAND = os.path.dirname(HERE)
SCRIPT = os.path.join(HERE, 'parity.py')
REPOSITORY = os.path.normpath(os.path.join(COMMAND, '..', '..', '..'))
GUIDE = os.path.join(REPOSITORY, 'components', 'scripts', 'docs', 'guide', 'aiwp-cmds.md')
PLAN = os.path.join(REPOSITORY, 'maintainers', 'plans', 'planning', 'aiwp-cmds-unified-inventory.md')
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

from parity import (  # noqa: E402
    compare,
    fresh,
    lab,
    matrix,
    newside,
    normal,
    owner,
    profiles,
    record,
    report,
    runs,
    slots,
    suite,
    translate,
    trees,
    world,
)

A, B = 'a1' * 20, 'b2' * 20
WORK = '2026-12-07-add-export'


def read_json(path):
    """A JSON file."""
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def write(path, text, mode=0o644):
    """Writes a file and its folders."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    os.chmod(path, mode)


def call_parity(*words, **options):
    """parity.py run as a command."""
    return subprocess.run([sys.executable, '-I', '-B', SCRIPT, *words], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, check=False, **options)  # fmt: skip


class Temporary(unittest.TestCase):
    """A test with a temporary folder."""

    def setUp(self):
        """Makes the folder."""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.top = os.path.realpath(holder.name)


class NormalTest(unittest.TestCase):
    """What is written the same way, and what stays."""

    def setUp(self):
        """A run of two minutes on a day."""
        start = normal.seconds_of('2026-12-22T10:00:00')
        self.start = start
        self.normal = normal.Normal([('/lab/run', '<run>'), ('/lab/run/t', '<tmp>')], ['12345678' + 'a' * 32], start,
                                    start + 120, session='s-1234')  # fmt: skip

    def test_shas(self):
        """A whole sha, an abbreviated one, one of digits alone only when it is known; a word and a number stay."""
        self.assertEqual(self.normal.text(f'{A} a1b2c3d 1234567 7654321 defaced'), '<sha> <sha> <sha> 7654321 defaced')

    def test_the_hash_of_an_execution_record(self):
        """The hash of a branch made of digits alone, in the three places that hold it; elsewhere they stay."""
        for said in ('a/.work/logs/583207123335/sh/001-sh.log', '{\n  "id": "583207123335",\n',
                     '583207123335\nbranch: feat/x\nbase: developer\n'):  # fmt: skip
            self.assertEqual(self.normal.text(said), said.replace('583207123335', '<sha>'))
        self.assertEqual(self.normal.text('order 583207123335\nbranch: x'), 'order 583207123335\nbranch: x')

    def test_times_of_the_run_and_dates_of_the_fixture(self):
        """The run's dates, clocks, seconds and stamps; a date of the fixture stays."""
        said = f'2026-12-22 {WORK} 2026-12-22T10:01:05Z 10:01:05 {int(self.start) + 5} 1500000000 20261222-100105'
        self.assertEqual(self.normal.text(said), f'<date> {WORK} <date> <time> <time> 1500000000 <time>')
        self.assertEqual(self.normal.text('{"duration": 12.5, "level": 1}'), '{"duration": <seconds>, "level": 1}')
        self.assertEqual(self.normal.text('agent_1222-add agent_0102-add'), 'agent_<day>-add agent_0102-add')
        self.assertEqual(self.normal.text('63 Dec 22 10:01 a\n63 Nov  2 10:01 b'), '63 <date> a\n63 Nov  2 10:01 b')

    def test_places_and_session(self):
        """The longest place first, a temporary name inside one, the id of the session."""
        said = self.normal.text('/lab/run/t/tmp.AbC123xyZ/ws.test_a/x /lab/run/log s-1234')
        self.assertEqual(said, '<tmp>/tmp.<x>/ws.test_a/x <run>/log <session>')

    def test_the_process_that_holds_a_lock(self):
        """The pid of the lock of the merges, in today's form and in the publication component's (with its host), and no
        other number of that line."""
        said = 'pid=32249 session=s-1234 operation=merge into developer branch=feat/x since=x\n'
        self.assertEqual(self.normal.text(said), said.replace('32249', '<process>').replace('s-1234', '<session>'))
        self.assertEqual(self.normal.text('the pid=32249 session=a'), 'the pid=32249 session=a')
        said = 'pid=32249 host=box session=other what=promote qa since=x\n'
        self.assertEqual(self.normal.text(said), said.replace('32249', '<process>'))

    def test_ports_only_when_asked(self):
        """A free port is a difference unless the scenario says so."""
        self.assertEqual(self.normal.text('web 61500'), 'web 61500')
        ports = normal.Normal(ports=True)
        self.assertEqual(ports.text('web 61500 port 8080'), 'web <port> port 8080')
        self.assertEqual(ports.text(f'key AB61500{"C" * 33}'), 'key <key>')

    def test_the_names_drawn_and_the_progress_of_docker(self):
        """Two runs on the Docker of the machine: the names drawn and the order of its progress are no difference; an
        image, a network or a line of the command that only one has is."""
        docker = normal.Normal(docker=True)
        one = ('group: agent_x-t0a1b2c3d\n#1 [web] load\n#1 DONE 0.0s\n\n#2 naming to reg/aiwpt0a1b2c3d-web done\n'
               '#3 naming to reg/aiwpt0a1b2c3d-db done\n aiwpt0a1b2c3d-web:latest  Built\n'
               ' Network acme-t0a1b2c3d_edge  Created\n Container acmet0a1b2c3d-web  Started\n'
               'deployed: aiwpt0a1b2c3d\n')  # fmt: skip
        two = ('group: agent_x-tffffffff\n#1 [db] load\n#1 CACHED\n#2 naming to reg/aiwptffffffff-db done\n'
               '#4 naming to reg/aiwptffffffff-web done\n\n Container acmetffffffff-web  Started\n'
               ' aiwptffffffff-web:latest  Built\n'
               ' Network acme-tffffffff_edge  Created\ndeployed: aiwptffffffff\n')  # fmt: skip
        self.assertEqual(docker.text(one), docker.text(two))
        for line in ('#4 naming to reg/aiwptffffffff-web done\n', ' Network acme-tffffffff_edge  Created\n',
                     'deployed: aiwptffffffff\n'):  # fmt: skip
            self.assertNotEqual(docker.text(one), docker.text(two.replace(line, '')), line)
        for said in ('#5 ERROR: exit code: 1\n', '#6 naming to reg/aiwptffffffff-web done\n'):
            self.assertNotEqual(docker.text(one), docker.text(two.replace('\n\n', f'\n{said}\n')), said)
        up = ' Container acme-web  Removed\n Container acme-web  Started\n'
        self.assertNotEqual(docker.text(up), docker.text(''.join(reversed(up.splitlines(keepends=True)))))
        self.assertNotEqual(self.normal.text(one), self.normal.text(two))


class TranslateTest(unittest.TestCase):
    """Every form of the old lines."""

    def product(self, line, status=None):
        """The steps of a line of the product, as text."""
        return [' '.join([step.program, *step.argv]) for step in
                translate.translate('product', line.split(), {'add-export': status}.get)]  # fmt: skip

    def maintenance(self, line):
        """The steps of a line of the maintenance, as text."""
        return [' '.join([step.program, *step.argv]) for step in
                translate.translate('maintenance', line.split(), lambda name: None)]  # fmt: skip

    def test_open(self):
        """The branch first, the default one from the work, the repositories in order, the work as an option."""
        self.assertEqual(self.product(f'open {WORK} billing-api'),
                         [f'command open feat/add-export billing-api --work {WORK}'])  # fmt: skip
        self.assertEqual(self.product(f'open {WORK} a b --branch fix/rate --resume'),
                         [f'command open fix/rate a b --work {WORK} --resume'])  # fmt: skip
        self.assertEqual(self.product(f'open {WORK} a --branch fix/one --branch fix/two'),
                         [f'command open fix/two a --work {WORK}'])  # fmt: skip

    def test_open_of_a_request(self):
        """The open starts a request in to-do itself (G-121): no step before it, the request in the form given, its
        --start-anyway and --new with it; one in doing the same."""
        for given in ('add-export', 'add-export.md', 'request:add-export', 'custom/requests/to-do/add-export.md'):
            opened = f'command open feat/add-export a --work {WORK} --request {given} --start-anyway'
            self.assertEqual(self.product(f'open {WORK} a --request {given} --start-anyway', 'to-do'), [opened])
        self.assertEqual(self.product(f'open {WORK} a --request add-export --resume', 'doing'),
                         [f'command open feat/add-export a --work {WORK} --request add-export --resume'])  # fmt: skip
        self.assertEqual(self.product(f'open {WORK} a --branch fix/x --request e --new .work/requests/e.md', None),
                         [f'command open fix/x a --work {WORK} --request e --new .work/requests/e.md'])  # fmt: skip

    def test_open_refused_by_the_new_command_itself(self):
        """A line with no work, no repository or no value goes on as it is, and an unknown option with the rest."""
        for line in ('open', f'open {WORK} a --request', f'open {WORK} a --branch', 'open --help'):
            self.assertEqual(self.product(line), [f'command {line}'])
        for option in ('--nope', '--start-anyway', '--new .work/requests/e.md'):
            self.assertEqual(self.product(f'open {WORK} a {option}'),
                             [f'command open feat/add-export a --work {WORK} {option}'])  # fmt: skip
        self.assertEqual(self.product(f'open {WORK}'), [f'command open feat/add-export --work {WORK}'])

    def test_the_same_line(self):
        """What the two commands spell the same way."""
        for line in ('', '--help', f'close {WORK} --discard --start-over', f'run {WORK}/a --level 1 -- npm test',
                     f'status {WORK}', f'push {WORK}/a', f'merged {WORK}/a --request x', f'step done {WORK}',
                     'index list', 'drop x --reason y', 'archive', f'up {WORK}/a -- --build', 'deploy a main',
                     f'gate {WORK}/a', '_stop-check', f'_destroy-copies {WORK}', f'down {WORK}/a'):  # fmt: skip
            self.assertEqual(self.product(line), [f'command {line}'.rstrip()])
        for line in ('open feat/add-export --request x', 'start x --start-anyway', f'publish {WORK}',
                     'index move x doing --repair --reason y'):  # fmt: skip
            self.assertEqual(self.maintenance(line), [f'command {line}'])

    def test_push_without_the_option_of_the_terms(self):
        """The maintenance's option of a scan that is gone is dropped where it is right, and only there: a wrong form
        stays the usage error it is today."""
        self.assertEqual(self.maintenance(f'push {WORK} --accept-it'), [f'command push {WORK}'])
        for line in (f'push {WORK} --accept', f'push {WORK} --accept-it extra', f'push --accept-it {WORK}'):
            self.assertEqual(self.maintenance(line), [f'command {line}'])

    def test_hooks_and_ranges(self):
        """What the old hooks ran is the component's hook; a range is judged by leave."""
        self.assertEqual(self.product('_autopush /c'), ['component hook post-commit /c'])
        self.assertEqual(self.maintenance('_autopush /c rebase'), ['component hook post-rewrite /c rebase'])
        self.assertEqual(self.product('_precommit /c'), ['component hook pre-commit /c'])
        self.assertEqual(self.product('_prepush /c origin'), ['component hook pre-push /c origin'])
        self.assertEqual(self.product('_scan-range /c HEAD origin/developer'),
                         ['command leave /c HEAD --not origin/developer'])  # fmt: skip

    def test_publications(self):
        """A publication not built yet is not translated (the adoption, qa, is: G-33); down is one only for the
        maintenance; the product's opening of a way-down path is bugfix down of its fix; the product's forms of bugfix
        go on as they are, the maintenance's regularize and migration, whatever their words, are forms of bugfix now
        (O-4)."""
        with self.assertRaises(translate.NotYet):
            self.product('_scan-custom a')
        self.assertEqual(self.product('qa a --create'), ['command qa a --create'])
        self.assertEqual(self.product(f'_open-way-down {WORK}-to-qa a --branch fix-qa-0123456789ab/x --fix {WORK}'),
                         [f'command bugfix down {WORK}'])  # fmt: skip
        for line in ('bugfix migration w create', 'bugfix analyze w', 'bugfix regularize acme qa developer',
                     'migration', 'regularize'):  # fmt: skip
            self.assertEqual(self.product(line), [f'command {line}'])
        for line in ('regularize qa developer', 'regularize qa', 'regularize developer qa'):
            self.assertEqual(self.maintenance(line), [f'command bugfix {line}'])
        for line in (f'migration {WORK} show', 'migration', f'migration {WORK}'):
            self.assertEqual(self.maintenance(line), [f'command bugfix {line}'])

    def test_a_promotion_in_three_calls(self):
        """The one call of the product is --open, the proves of what it printed, then the publication; the plan, the
        maintenance's forms and anything malformed go on as they are."""
        steps = translate.translate('product', ['promote', 'qa', 'acme', '--test', 'acme/api=make t', '--untested',
                                                'web', '--major', 'acme/api'], None)  # fmt: skip
        self.assertEqual(steps, [
            translate.Step('command', ['promote', 'qa', '--open', 'acme', '--major', 'acme/api']),
            translate.Step('proves', {'tests': {'projects/acme/api': 'make t'}, 'untested': ['projects/web']}),
            translate.Step('command', ['promote', 'qa', 'acme']),
        ])  # fmt: skip
        for line in ('promote qa --plan acme', 'promote qa', 'promote staging acme', 'promote qa acme --test x',
                     'promote qa acme --nope', 'promote --help'):  # fmt: skip
            self.assertEqual(self.product(line), [f'command {line}'])
        said = (
            'version: projects/acme/api: v1.1.0-rc.1, commit 0123456789ab on developer ...\n'
            'prove: aiwp-cmds.sh prove projects/acme/api 0123456789abcdef --test <its build command> | --untested\n'
            'prove: aiwp-cmds.sh prove projects/web abcdef0123 --test <its build command> | --untested\n'
        )
        self.assertEqual(translate.proves(said, steps[1].argv), [
            ['prove', 'projects/acme/api', '0123456789abcdef', '--test', 'make t'],
            ['prove', 'projects/web', 'abcdef0123', '--untested'],
        ])  # fmt: skip
        other = said + 'prove: aiwp-cmds.sh prove projects/other 1234567 --test <its build command> | --untested\n'
        self.assertEqual(translate.proves(other, steps[1].argv), [])
        self.assertEqual(self.maintenance('promote qa --open'), ['command promote qa --open'])
        self.assertEqual(self.maintenance(f'run {WORK} -- prove'), [f'command prove {WORK} HEAD'])
        self.assertEqual(self.maintenance(f'run {WORK} -- prove x'), [f'command run {WORK} -- prove x'])

    def test_a_production_in_three_calls(self):
        """main: --rc and --lock go to --open, --lock to the publication too; --major is the new command's refusal."""
        steps = translate.translate('product', ['promote', 'main', 'acme', '--rc', 'acme/api=v1.1.0-rc.2', '--test',
                                                'acme/api=make t', '--lock', 'acme/web=npm i', '--untested',
                                                'acme/web'], None)  # fmt: skip
        self.assertEqual(steps, [
            translate.Step('command', ['promote', 'main', '--open', 'acme', '--rc', 'acme/api=v1.1.0-rc.2', '--lock',
                                       'acme/web=npm i']),
            translate.Step('proves', {'tests': {'projects/acme/api': 'make t'}, 'untested': ['projects/acme/web']}),
            translate.Step('command', ['promote', 'main', 'acme', '--lock', 'acme/web=npm i']),
        ])  # fmt: skip
        for line in ('promote main --plan acme', 'promote main acme --major acme', 'promote main acme --rc x',
                     'promote main --test x=y'):  # fmt: skip
            self.assertEqual(self.product(line), [f'command {line}'])

    def test_a_direct_promotion_in_one_call(self):
        """A call that names a repository of custom/ is the direct promotion, one call in both commands (G-124): it
        goes on as it is, mixed with a project, with an option of a project, or to qa, for the new command to refuse."""
        for line in ('promote main custom', 'promote main custom/pocs/cache-test/ --major custom',
                     'promote main custom billing-api', 'promote main custom --untested custom',
                     'promote qa custom/pocs/cache-test'):  # fmt: skip
            self.assertEqual(self.product(line), [f'command {line}'])

    def test_the_proof_and_the_close_of_a_production(self):
        """The validations run in a promotion's work, or in the path of a way down, are its prove; the way down of a
        production is the same publication again; any other way down is not built yet."""
        main = '2026-12-22-promote-main'
        line = f'run {main} -- bash tests/check.sh --validations --base v0.1.0'
        self.assertEqual(self.maintenance(line), [f'command prove {main} HEAD'])
        line = f'run {WORK} -- bash tests/check.sh --validations --base v0.1.0'
        self.assertEqual(self.maintenance(line), [f'command {line}'])
        line = f'run {WORK}-to-qa -- bash tests/check.sh --validations --base origin/qa --i18n-pending'
        self.assertEqual(self.maintenance(line), [f'command prove {WORK}-to-qa HEAD'])
        self.assertEqual(self.maintenance(f'down {main}'), [f'command promote main {main} HEAD'])
        for line in ('down 2026-12-22-promote-qa', f'down {main} x'):
            with self.assertRaises(translate.NotYet):
                self.maintenance(line)

    def test_a_fix(self):
        """The maintenance's --version is plan, its typed tags publish (the record holds them), its way down the same
        down <work> is bugfix down (O-4), the option that keeps a term dropped, but beside --version, which never
        took it; the product's forms as they are; anything else goes on as it is."""
        self.assertEqual(self.maintenance(f'bugfix {WORK} --version'), [f'command bugfix plan {WORK}'])
        self.assertEqual(
            self.maintenance(f'bugfix {WORK} v1.0.1-rc.1 vm1.0.1-rc.1'), [f'command bugfix publish {WORK}']
        )
        self.assertEqual(self.maintenance(f'bugfix {WORK} vm1.0.1 --accept-it'), [f'command bugfix publish {WORK}'])
        self.assertEqual(self.maintenance(f'down {WORK}'), [f'command bugfix down {WORK}'])
        self.assertEqual(self.maintenance(f'down {WORK} --accept-it'), [f'command bugfix down {WORK}'])
        self.assertEqual(self.maintenance(f'down {WORK} extra'), [f'command bugfix down {WORK} extra'])
        for line in ('down', 'down --help', 'down x', 'down x --accept-it'):
            self.assertEqual(self.maintenance(line), [f'command bugfix {line}'])
        self.assertEqual(self.maintenance(f'bugfix {WORK} --version --accept-it'),
                         [f'command bugfix plan {WORK} --accept-it'])  # fmt: skip
        for line in ('bugfix', 'bugfix --help', f'bugfix {WORK}', f'bugfix {WORK} --nope', 'bugfix x',
                     f'bugfix plan {WORK} {WORK}', 'bugfix x v1 --nope'):  # fmt: skip
            self.assertEqual(self.maintenance(line), [f'command {line}'])
        self.assertEqual(self.maintenance('bugfix not-a-work v1.0.1'), ['command bugfix publish not-a-work'])
        for line in (f'bugfix plan {WORK}', f'bugfix publish {WORK} --test acme=make', 'bugfix down',
                     f'bugfix down {WORK}'):  # fmt: skip
            self.assertEqual(self.product(line), [f'command {line}'])
        line = f'run {WORK} -- bash tests/check.sh --merge --base origin/qa --i18n-pending'
        self.assertEqual(self.maintenance(line), [f'command prove {WORK} HEAD'])
        for line in (f'run {WORK} -- bash tests/check.sh --merge --base origin/developer',
                     'run 2026-12-22-promote-qa -- bash tests/check.sh --merge --base origin/qa'):  # fmt: skip
            self.assertEqual(self.maintenance(line), [f'command {line}'])
        self.assertTrue(translate.FIX.match('fix-main/total'))
        self.assertFalse(translate.FIX.match('feat/fix-qa'))

    def test_the_record_of_a_release_path(self):
        """On a release path the old keys are release.<key>, its flow among them; the plan of the proof says the mark
        that run turns into prove."""
        legacy = {'section': 'caw', 'keys': {'branch': 'branch', 'tag': 'tag'}, 'release': 'flow'}
        self.assertEqual(translate.git_config(['config', '--get', 'caw.tag'], legacy, '', release=True),
                         ['config', '--get', 'release.tag'])  # fmt: skip
        self.assertEqual(translate.release_key('caw.flow', legacy), 'release.flow')
        for word in ('caw.branch', 'caw.other', 'user.name'):
            self.assertEqual(translate.release_key(word, legacy), word)
        self.assertEqual(translate.release_config(['-C', 'p', 'config', '--get', 'caw.proof'], legacy), 'prove')
        self.assertIsNone(translate.release_config(['config', '--unset', 'caw.proof'], legacy))
        self.assertIsNone(translate.release_config(['config', '--get', 'caw.tag'], legacy))

    def test_the_keys_of_the_record(self):
        """A key of the old section becomes the branch's; the branch itself and other keys stay."""
        legacy = {'section': 'aiwp', 'keys': {'branch': 'branch', 'base': 'base'}}
        self.assertEqual(translate.git_config(['-C', 'c', 'config', '--get', 'aiwp.base'], legacy, 'feat/x'),
                         ['-C', 'c', 'config', '--get', 'branch.feat/x.base'])  # fmt: skip
        for word in ('aiwp.branch', 'aiwp.other', 'user.name'):
            self.assertEqual(translate.config_key(word, legacy, 'feat/x'), word)

    def test_git_lines(self):
        """The folder and the subcommand of a git line."""
        words = ['-c', 'a.b=c', '-C', 'clone', 'commit', '-m', 'push']
        self.assertEqual((translate.verb_of(words), translate.folder_of(words, '/w')), ('commit', '/w/clone'))


class OwnerTest(Temporary):
    """The owner the parity gives the new command in a workspace's facade (owner.py)."""

    def guard(self):
        """The product's guard_flow.py patched with the owner of a lab at self.top, loaded as a module."""
        with open(os.path.join(REPOSITORY, 'workspace', 'scripts', 'guard_flow.py'), encoding='utf-8') as handle:
            text = owner.patched(handle.read(), os.path.join(self.top, 'command'), os.path.join(self.top, 'components'))
        path = os.path.join(self.top, 'guard_flow.py')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        spec = importlib.util.spec_from_file_location('parity_guard_flow', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_patched_once(self):
        """The decision asks the owner after flow_owned; a text without its lines is refused."""
        module = self.guard()
        self.assertIn(
            'flow_owned(flow_scripts(root)) or parity_owned()', open(module.__file__, encoding='utf-8').read()
        )
        with self.assertRaises(owner.Wrong):
            owner.patched('nothing', 'c', 'p')

    def test_put_in_both_facades(self):
        """A workspace's guard_flow.py; at the maintenance's root, its tests/caw-guard.py asking the owner too, and the
        product's guard_flow.py it reads defining it. A guard without the line: refused, exit 1."""
        for root, files in (('ws', ['scripts/guard_flow.py']),
                            ('root', ['tests/caw-guard.py', 'workspace/scripts/guard_flow.py'])):  # fmt: skip
            for rel in files:
                target = os.path.join(self.top, root, rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                source = 'tests/caw-guard.py' if rel.startswith('tests/') else 'workspace/scripts/guard_flow.py'
                shutil.copy(os.path.join(REPOSITORY, source), target)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(owner.put(os.path.join(self.top, root), '/lab/command', '/lab/components'), 0)
            for rel in files:
                with open(os.path.join(self.top, root, rel), encoding='utf-8') as handle:
                    self.assertIn('parity_owned()', handle.read())
        with open(os.path.join(self.top, 'ws', 'scripts', 'guard_flow.py'), 'w', encoding='utf-8') as handle:
            handle.write('nothing\n')
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(owner.put(os.path.join(self.top, 'ws'), '/lab/command', '/lab/components'), 1)
        self.assertIn('cannot be put', said.getvalue())

    def test_root_left_clean(self):
        """At a root that is a git repository, the patched files are skip-worktree: nothing uncommitted is seen."""
        root = os.path.join(self.top, 'root')
        for rel, source in (('tests/caw-guard.py', 'tests/caw-guard.py'),
                            ('workspace/scripts/guard_flow.py', 'workspace/scripts/guard_flow.py')):  # fmt: skip
            os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
            shutil.copy(os.path.join(REPOSITORY, source), os.path.join(root, rel))
        who = ['-c', 'user.name=acme', '-c', 'user.email=acme@example.com']
        for words in (['init', '-q'], ['add', '-A'], [*who, 'commit', '-qm', 'base']):
            subprocess.run(['git', '-C', root, *words], check=True, capture_output=True)
        self.assertEqual(owner.put(root, '/lab/command', '/lab/components'), 0)
        said = subprocess.run(['git', '-C', root, 'status', '--porcelain'], capture_output=True, text=True, check=True)
        self.assertEqual(said.stdout, '')

    def test_owned_only_below_the_command(self):
        """A git of publication.py (directly or by timeout) below bash running the lab's aiwp-cmds.sh is the owner's;
        a program of no lab in the chain, or no command at its top, is not."""
        module = self.guard()
        command = os.path.join(self.top, 'command', 'aiwp-cmds.sh')
        publication = os.path.join(self.top, 'components', 'publication', 'publication.py')

        def tree(*chain):
            """A read of a process tree: pid 10 is the facade, 9 its caller, then up the chain given."""
            table = {10: SimpleNamespace(ppid=9, exe='/bin/bash', args=['bash', 'git'], cwd='/', env=None)}
            for number, (exe, args) in enumerate(chain):
                table[9 - number] = SimpleNamespace(ppid=8 - number, exe=exe, args=args, cwd='/', env=None)
            return lambda pid: table.get(pid)

        lib = os.path.join(self.top, 'command', 'lib', 'release.py')
        with mock.patch.object(module.os, 'getppid', return_value=10):
            self.assertTrue(
                module.parity_owned(
                    tree(
                        ('/usr/bin/python3', ['python3', '-I', publication]),
                        ('/usr/bin/python3', ['python3', '-I', '-B', lib]),
                        ('/bin/bash', ['bash', command, '--profile', 'p']),
                    )
                )
            )
            self.assertTrue(
                module.parity_owned(
                    tree(
                        ('/usr/bin/timeout', ['timeout', '60', 'git', 'push']),
                        ('/usr/bin/python3', ['python3', publication]),
                        ('/bin/bash', ['bash', command]),
                    )
                )
            )
            self.assertFalse(
                module.parity_owned(
                    tree(
                        ('/usr/bin/python3', ['python3', publication]),
                        ('/bin/bash', ['bash', '-c', 'x']),
                        ('/bin/bash', ['bash', command]),
                    )
                )
            )
            self.assertTrue(
                module.parity_owned(
                    tree(
                        ('/usr/bin/python3', ['python3', publication]),
                        ('/usr/bin/python3', ['python3', '-I', '-B', lib]),
                        ('/usr/bin/python3', ['python3', '/lab/harness/parity.py']),
                    )
                )
            )
            self.assertFalse(
                module.parity_owned(
                    tree(('/usr/bin/python3', ['python3', publication]), ('/bin/bash', ['bash', '-c', 'x']))
                )
            )
            self.assertFalse(module.parity_owned(tree(('/bin/bash', ['bash', '/elsewhere/aiwp-cmds.sh']))))


class ProfileTest(Temporary):
    """The profile of a fixture, from the two profiles of the command."""

    def made(self, side, environment=None, files=()):
        """(the source, the generated profile) for a fixture with the given files."""
        for name in files:
            write(os.path.join(self.top, 'root', name), '')
        os.makedirs(os.path.join(self.top, 'root'), exist_ok=True)
        os.makedirs(os.path.join(self.top, 'p'), exist_ok=True)
        file = profiles.build(os.path.join(self.top, 'p'), {'command': COMMAND, 'components': '/lab/components'}, side,
                              os.path.join(self.top, 'root'), ['/lab/scan', '-'], environment or {})  # fmt: skip
        return read_json(os.path.join(COMMAND, 'profiles', f'{side}.json')), read_json(file)

    def test_no_path_of_the_repository_is_left(self):
        """Every path of the components or of the command is absolute; the root and the scan are the fixture's."""
        for side in ('product', 'maintenance'):
            source, made = self.made(side)
            scripts = source['caller']['scripts']
            for prefix in (scripts, f'{{root}}/{scripts}'):
                self.assertNotIn(f'"{prefix}', json.dumps(made))
            self.assertEqual(made['root'], os.path.join(self.top, 'root'))
            self.assertEqual(made['caller']['secret_scan'], {'command': ['/lab/scan', '-']})
            for words in (made['programs']['git_flow'], made['programs']['index_py'], made['scanner'],
                          made['points']['status']):  # fmt: skip
                self.assertTrue(any(word.startswith(f'{COMMAND}/lib/') and os.path.isfile(word) for word in words))
                self.assertIn('{profile}', words)
            self.assertEqual(made['programs']['guard_bash'], '/lab/components/shell-line/shell-line.py')

    def test_the_other_fields_stay(self):
        """The words, the lines said once, the points and the commands of a side are its profile's."""
        source, made = self.made('product')
        for field in ('words', 'once', 'points', 'commands'):
            self.assertEqual(made['caller'].get(field), source['caller'].get(field))
        moved = profiles.moved({'x': ['parts/a.py', '{root}/parts/b', '{root}/b', 'partsother']}, {'parts': '/lab'})
        self.assertEqual(moved, {'x': ['/lab/a.py', '/lab/b', '{root}/b', 'partsother']})

    def test_the_facts_of_the_fixture(self):
        """An absent program and the test points; the data root stays the profile's, a fixture with no remote too."""
        source, made = self.made('product', {'CAW_TEST_HOOK_BEFORE_PUSH': 'true'})
        self.assertEqual(made['data_root'], source['data_root'])
        self.assertEqual(made['test_points'], {'before_push': 'true'})
        self.assertNotIn('session_names', made['programs'])
        source, made = self.made('product', files=['scripts/session-rename.py'])
        self.assertIn('session_names', made['programs'])
        self.assertEqual(made['caller']['programs'], source['caller']['programs'])

    def test_the_stand_in_of_gh(self):
        """The gh a suite of today gives in AIWP_GH is the pull-request program; with none, the profile's own."""
        for side in ('product', 'maintenance'):
            source, made = self.made(side, {'AIWP_GH': '/lab/gh.sh'})
            self.assertEqual(made['caller']['publication']['pull_request'], ['/lab/gh.sh'])
            source, made = self.made(side)
            self.assertEqual(
                made['caller']['publication']['pull_request'], source['caller']['publication']['pull_request']
            )


class SuiteTest(unittest.TestCase):
    """The text a scenario runs."""

    TEXT = (
        'FAILED=0\nfixture() { :; }\ngit_as() {\n  :\n}\ntest_a() {\n  only=""\n}\n\ngroup=""\nonly=""\n'
        'while :; do break; done\n'
    )

    def test_the_parts_in_order(self):
        """The suite without its last lines, the new scenarios, the harness, then the run of one scenario."""
        made = suite.assemble(self.TEXT, 'test_s_001', ['/py thon', 'h.py'], 'aiwp', extra='test_s_001() { :; }',
                              noted=['git_as'])  # fmt: skip
        order = [made.index(part) for part in ('fixture()', 'test_s_001() {', '\ngit() {', 'parity_git_as "$@"',
                                               'test_parity_run() {', '\ntest_parity_run\n')]  # fmt: skip
        self.assertEqual(order, sorted(order))
        self.assertNotIn('while :', made)
        self.assertIn("'/py thon' h.py _end", made)
        self.assertIn('config:*" aiwp."*)', made)
        self.assertNotIn('@', made.replace('"$@"', ''))

    def test_the_result_is_a_shell_program(self):
        """bash reads what is assembled, and both kinds of script under test."""
        for text in (suite.assemble(self.TEXT, 'test_a', ['python3', 'h.py'], 'caw', noted=['git_as']),
                     suite.instrumented('#!/usr/bin/env bash\necho x\n', ['python3', 'h.py']),
                     suite.stand_in(['python3', 'h.py'])):  # fmt: skip
            done = subprocess.run(['bash', '-n'], input=text, text=True, capture_output=True, check=False)
            self.assertEqual((done.returncode, done.stderr), (0, ''))

    def test_the_scenario_runs_in_the_shell_of_the_suite(self):
        """Whatever the last lines of the suite do (a subshell and a folder per test), the scenario runs once, right
        there: in the suite's folder, its failed checks the result; the harness (true) is told at its end."""
        text = (
            'FAILED=0\nBASE=/base\nCURRENT=""\ntest_a() { echo "$CURRENT in $BASE"; FAILED=@N@; }\n'
            'test_b() { echo never; }\nonly=""\nfor t in test_a test_b; do (BASE=/other; "$t") & done; wait\n'
        )
        for failed, code, last in ((0, 0, 'ok: 1 tests'), (2, 1, 'failed: 2 checks')):
            made = suite.assemble(text.replace('@N@', str(failed)), 'test_a', ['true'], 'aiwp')
            done = subprocess.run(['bash'], input=made, text=True, capture_output=True, check=False)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (code, f'test_a in /base\n{last}\n', ''))

    def test_replacements_are_found_once(self):
        """A text the matrix replaces and the suite lost stops the scenario; so does a suite with no last lines."""
        made = suite.assemble(self.TEXT, 'test_a', ['h'], 'aiwp', replaced=[('fixture() { :; }', 'fixture() { x; }')])
        self.assertIn('fixture() { x; }', made)
        for text, pairs in ((self.TEXT, [('gone', 'x')]), ('FAILED=0\n', []), (self.TEXT[9:], [])):
            with self.assertRaises(suite.Wrong):
                suite.assemble(text, 'test_a', ['h'], 'aiwp', replaced=pairs)

    def test_the_lines_a_scenario_changes(self):
        """Only inside its own function, each text found there once."""
        text = 'test_b() {\n  run x\n}\n' + self.TEXT.replace('  only=""\n}', '  run x\n  run y\n}')
        made = suite.assemble(text, 'test_a', ['h'], 'aiwp', changes=[('  run x\n', '  run z\n')])
        self.assertIn('test_b() {\n  run x\n}', made)
        self.assertIn('test_a() {\n  run z\n  run y\n}', made)
        for function, old in (('test_a', 'run'), ('test_a', 'fixture'), ('test_c', 'run x')):
            with self.assertRaises(suite.Wrong):
                suite.assemble(text, function, ['h'], 'aiwp', changes=[(old, '')])

    def test_a_change_of_a_group_function(self):
        """A function of groups/ is defined again, changed, after the suite (so it wins over the sourced one); the
        suite itself stays as it is."""
        made = suite.assemble(self.TEXT, 'test_g', ['h'], 'aiwp', changes=[('  run x\n', '  run z\n')],
                              groups='test_g() {\n  run x\n}\n')  # fmt: skip
        self.assertIn('test_g() {\n  run z\n}', made)
        self.assertLess(made.index('git_as() {'), made.index('test_g() {'))
        self.assertLess(made.index('test_g() {'), made.index('\ngit() {'))
        with self.assertRaises(suite.Wrong):
            suite.assemble(self.TEXT, 'test_g', ['h'], 'aiwp', changes=[('  run y\n', '')],
                           groups='test_g() {\n  run x\n}\n')  # fmt: skip

    def test_every_suite_of_the_matrix_can_be_assembled(self):
        """The suites as the matrix's base holds them, with every replacement of the matrix and their builders in a
        world, as a run assembles them; every builder of the matrix is defined at the base."""
        held = matrix.load(os.path.join(HERE, 'parity', 'matrix.json'))
        texts = {}
        for name, entry in held.entries.items():
            for side, source in entry['sources'].items():
                if source.get('new') and name != 'S-285':
                    continue
                facts = held.sides[side]
                if source['suite'] not in texts:
                    texts[source['suite']] = matrix.suite_files(REPOSITORY, held.data['base'], source['suite'])
                text, groups = texts[source['suite']]
                suite.assemble(text, source['function'], ['h'], 'aiwp',
                               replaced=[tuple(pair) for pair in facts['replaced'].get(source['suite'], ())],
                               changes=[(change['old'], change['new']) for change in entry.get('changes', ())
                                        if change['side'] == side],
                               groups=groups, worlds=facts.get('worlds', {}).get(source['suite'], []))  # fmt: skip
        self.assertEqual(matrix.missing_builders(held, REPOSITORY, held.data['base']), [])
        path = 'tests/test-caw-work.sh'
        held.sides['M']['worlds'] = {path: ['fixture', 'never_defined']}
        said = f'side M: never_defined, a builder of {path}, is not defined there at {held.data["base"][:12]}'
        self.assertEqual(matrix.missing_builders(held, REPOSITORY, held.data['base']), [said])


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


class MatrixTest(unittest.TestCase):
    """The matrix that is delivered."""

    plan = PLAN

    def setUp(self):
        """Reads it."""
        self.held = matrix.load(os.path.join(HERE, 'parity', 'matrix.json'))

    def test_every_row_of_the_plan_has_its_proof(self):
        """The rows of every step and the scenarios, both ways: each row proven by a scenario of the run list or
        explained by what proves it (elsewhere)."""
        if not os.path.isfile(self.plan):
            self.skipTest(f'no plan at {self.plan}')
        with open(self.plan, encoding='utf-8') as handle:
            rows = matrix.plan_rows(handle.read())
        self.assertEqual(matrix.coverage(self.held, rows), [])

    def test_the_worlds_of_a_side(self):
        """An object of the side's suites, each a list of function names; anything else is refused."""
        self.assertEqual([said for letter, facts in self.held.sides.items()
                          for said in matrix.worlds_wrong(letter, facts)], [])  # fmt: skip
        facts = {'suites': ['tests/test-caw-work.sh', 'workspace/scripts/tests']}
        for worlds, said in (([], 'is not an object'), ({'other.sh': ['fixture']}, 'not one of its suites'),
                             ({'workspace/scripts/tests/a/t.sh': 'fixture'}, 'not a list of function names'),
                             ({'tests/test-caw-work.sh': ['Fixture']}, 'not a list of function names')):  # fmt: skip
            self.assertIn(said, ' '.join(matrix.worlds_wrong('M', {**facts, 'worlds': worlds})))

    def test_every_scenario_is_held_or_left_out(self):
        """No scenario is in both, each one left out says a step or that it calls no command, and the guide gives the
        count of each group."""
        self.assertEqual({*self.held.entries} & {*self.held.left_out}, set())
        groups = self.held.left_groups()
        self.assertEqual(sum(groups.values()), len(self.held.left_out))
        self.assertEqual([group for group in groups if not re.fullmatch(r'step[5-7]|calls no command', group)], [])
        self.assertEqual([name for name, left in self.held.left_out.items() if not left['why'].partition(': ')[2]], [])
        guide = ' '.join(trees.read_text(GUIDE).split())
        held = f'{len(self.held.entries)} are in it, {len(self.held.left_out)} are left out'
        self.assertIn(held, guide)
        for group, many in groups.items():
            self.assertIn(f'{group} ({many})', guide)

    def test_a_row_with_no_proof_fails(self):
        """A scenario of any step the matrix does not know, a row of any step only a left out scenario proves, one it
        claims wrongly, and an explanation of a row the plan lacks."""
        name = next(iter(self.held.left_out))
        rows = {'I-9001': ('step4', ['S-999']), 'I-9002': ('step4', [name]), 'I-9003': ('step6', ['S-998']),
                'I-9004': ('step3', [name]), 'I-9005': ('step7', [name])}  # fmt: skip
        problems = matrix.coverage(self.held, rows)
        self.assertIn('I-9001: the matrix does not know S-999', problems)
        self.assertIn('I-9003: the matrix does not know S-998', problems)
        for row in ('I-9002', 'I-9003', 'I-9004', 'I-9005'):
            self.assertIn(f'{row}: no scenario proves it and nothing says what does', problems)
        self.assertTrue(any('the plan does not give it' in one for one in problems))
        held = matrix.Matrix({**self.held.data, 'elsewhere': {**self.held.elsewhere, 'I-9004': 'its own suite'}})
        problems = matrix.coverage(held, rows)
        self.assertNotIn('I-9004: no scenario proves it and nothing says what does', problems)
        self.assertIn('I-9005: no scenario proves it and nothing says what does', problems)
        self.assertIn('I-9006: elsewhere explains a row the plan does not have',
                      matrix.coverage(matrix.Matrix({**self.held.data, 'elsewhere': {'I-9006': 'its own suite'}}),
                                      rows))  # fmt: skip
        self.assertIn('the plan has no row', matrix.coverage(self.held, {}))

    def test_a_refusal_no_longer_made_names_what_the_old_command_said(self):
        """An admission of an exit 1 that became 0 says which refusal it is about."""
        every = [('the bank', one) for one in self.held.data['admissions'].values()]
        every += [(name, one) for name, entry in self.held.entries.items() for one in entry.get('admits', ())
                  if isinstance(one, dict)]  # fmt: skip
        gone = [(name, one) for name, one in every if 'exit' in one['what'] and re.search(one.get('old', '.'), '1')
                and re.search(one.get('new', '.'), '0') and '--help|-h' not in one.get('call', '')]  # fmt: skip
        self.assertTrue(gone)
        self.assertEqual([(name, one['why']) for name, one in gone if not {'said', 'no_longer_refused'} & {*one}], [])

    def test_the_way_down_of_a_fix_never_admits_a_missing_tag(self):
        """O-6 puts the way down in the fix's one push: a tag the new run makes there that the old one has not made
        yet is admitted, and so is one both hold on other content; a tag the old run holds that the new one lacks (a
        fix's own tag left off the remote) is no way down, and no O-6 admission takes it, on the remote or in the
        repository of the work, at the fix's publication or at a down."""
        keys = ('tmp.<x>/remotes.t/billing-sdk.git:refs/tags/v1.0.1',
                'tmp.<x>/ws.t/projects/billing-sdk:refs/tags/v1.0.1', 'tmp.<x>/remote.t.git:refs/tags/v0.2.1-rc.1',
                'tmp.<x>/root.t/claude-cli-agents-workspace:refs/tags/down/vm0.2.1-rc.1')  # fmt: skip
        calls = ('command bugfix publish 2026-12-05-total-cents --untested billing-sdk',
                 'command bugfix 2026-12-05-login v0.2.1-rc.1 vm0.2.1-rc.1',
                 'command down 2026-12-05-login')  # fmt: skip
        o6 = [one for one in self.held.bank.values() if one.decision == 'O-6']
        self.assertTrue(o6)
        made = 0
        for key, argv in itertools.product(keys, calls):
            missing = {'what': 'ref', 'key': key, 'old': 'chore(release): v1.0.1\nfix: cents.txt',
                       'new': '(not there)', 'argv': argv, 'many': [2, 0]}  # fmt: skip
            self.assertEqual([one.name for one in o6 if one.admits(missing)], [], (key, argv))
            new = {**missing, 'old': '(not there)', 'new': 'chore(release): v1.1.0-rc.2', 'many': [0, 1]}
            made += any(one.admits(new) for one in o6)
        self.assertTrue(made)

    def test_a_decision_of_the_owner_is_of_its_scenarios(self):
        """What the owner decided on 2026-12-22: a transition of custom/ whose push fails stays local, and a close that
        cannot read the remote is refused. An admission names that day only in a scenario of one of the two."""
        used = {name for name, entry in self.held.entries.items() for one in self.held.admissions_of(entry, None)
                if one.decision == 'owner 2026-12-22'}  # fmt: skip
        self.assertEqual(used, {'S-308'})

    def test_the_functions_of_the_existing_suites(self):
        """Every existing scenario is a function of its suite as the matrix's base holds it."""
        scenarios, base = os.path.join(HERE, 'scenarios'), self.held.data['base']
        found = matrix.missing_functions(self.held, REPOSITORY, scenarios, base)
        self.assertEqual([one for one in found.items() if 'the files of the new scenarios' not in one[1]], [])

    def test_the_files_of_the_new_scenarios(self):
        """The side's file first, then its parts, whatever they are named."""
        with tempfile.TemporaryDirectory() as folder:
            for name in ('product-b.sh', 'product.sh', 'product-a.sh', 'maintenance.sh', 'product-c.txt'):
                write(os.path.join(folder, name), name)
            self.assertEqual(matrix.scenario_text(folder, 'product').split(),
                             ['product.sh', 'product-a.sh', 'product-b.sh'])  # fmt: skip


class SuitesAtTheBaseTest(Temporary):
    """The suites of a run are those of the base commit, the one of the old command, never the work tree's."""

    def test_the_suites_of_the_base(self):
        """A suite and its groups/ changed after the base: the matrix reads the base's, and the trees of a run hold
        it in place of what they had at its path."""
        repo = os.path.join(self.top, 'repo')

        def git(*words):
            """The output of a git command in the repository."""
            done = subprocess.run(['git', '-C', repo, *words], capture_output=True, text=True, check=True)
            return done.stdout.strip()

        os.makedirs(repo)
        git('init', '-q', '-b', 'work')
        git('config', 'user.name', 'acme')
        git('config', 'user.email', 'acme@example.com')
        write(os.path.join(repo, 'tests', 'suite.sh'), 'test_kept() {\n  :\n}\n')
        write(os.path.join(repo, 'tests', 'groups', 'a.sh'), 'helper_kept() { :; }\n')
        git('add', '-A')
        git('commit', '-qm', 'base')
        base = git('rev-parse', 'HEAD')
        write(os.path.join(repo, 'tests', 'suite.sh'), 'test_later() {\n  :\n}\n')
        write(os.path.join(repo, 'tests', 'groups', 'a.sh'), 'helper_later() { :; }\n')
        git('commit', '-qam', 'later')
        text, groups = matrix.suite_files(repo, base, 'tests/suite.sh')
        self.assertEqual((text, groups), ('test_kept() {\n  :\n}\n', 'helper_kept() { :; }\n'))
        self.assertIsNone(matrix.suite_files(repo, base, 'tests/none.sh')[0])
        source = {'suite': 'tests/suite.sh', 'function': 'test_later'}
        held = SimpleNamespace(entries={'S-001': {'sources': {'M': source}}}, sides={'M': {'profile': 'maintenance'}})
        self.assertEqual(matrix.missing_functions(held, repo, self.top, base),
                         {('S-001', 'M'): f'test_later is not in tests/suite.sh at {base[:12]}'})  # fmt: skip
        self.assertEqual(matrix.missing_functions(held, repo, self.top, git('rev-parse', 'HEAD')), {})
        lab_folder = os.path.join(self.top, 'lab')
        for variant in ('old', 'new'):
            write(os.path.join(lab_folder, variant, 'tests', 'suite.sh'), 'stale\n')
        trees.refresh(lab_folder, repo, base, {'M': {'suites': ['tests/suite.sh', 'tests/groups']}})
        for variant in ('old', 'new'):
            self.assertEqual(trees.read_text(os.path.join(lab_folder, variant, 'tests', 'suite.sh')),
                             'test_kept() {\n  :\n}\n')  # fmt: skip
            self.assertEqual(trees.read_text(os.path.join(lab_folder, variant, 'tests', 'groups', 'a.sh')),
                             'helper_kept() { :; }\n')  # fmt: skip
        self.assertEqual(sorted(os.listdir(lab_folder)), ['new', 'old'])


class LabTest(Temporary):
    """The lab folder, the key of a recording and the command line."""

    def test_the_folders_it_takes(self):
        """New, empty or its own, in a temporary place; anything else is refused."""
        folder = os.path.join(self.top, 'lab')
        self.assertEqual(lab.check(folder), folder)
        lab.own(folder)
        write(os.path.join(folder, 'more'), '')
        self.assertEqual(lab.check(folder), folder)
        write(os.path.join(self.top, 'other', 'file'), '')
        other = os.path.join(self.top, 'other')
        home = os.path.join(os.path.expanduser('~'), 'no-parity-lab')
        for given in (other, os.path.join(other, 'file'), '/', tempfile.gettempdir(), HERE, home):
            with self.assertRaises(lab.Refused, msg=given):
                lab.check(given)

    def test_an_ignored_folder(self):
        """A folder git ignores is taken; one beside it is not."""
        self.assertTrue(lab.ignored(os.path.join(REPOSITORY, 'workspace', 'tmp', 'lab')))
        self.assertFalse(lab.ignored(os.path.join(REPOSITORY, 'components', 'lab')))

    def test_usage_errors(self):
        """What stops before anything is written, exit 2 and one line."""
        folder = os.path.join(self.top, 'lab')
        for words, said in ((['--lab', folder], '--lab and --base are required'),
                            (['--lab', folder, '--base', 'HEAD', '--jobs', '0'], 'not a number of 1 or more'),
                            (['--lab', folder, '--base', 'HEAD', '--again', '--judge'], 'give one'),
                            (['--list', '--only', 'S-999'], 'no scenario S-999'),
                            (['--list', '--only', 'S-237'], 'left out of the run list: step7'),
                            (['--lab', folder, '--base', 'no-such-base'], 'the base cannot be read'),
                            (['--lab', folder, '--base', 'HEAD', '--repository', self.top], 'not in a git repository'),
                            (['--lab', HERE, '--base', 'HEAD'], 'the lab must lie in')):  # fmt: skip
            done = call_parity(*words, cwd=REPOSITORY)
            self.assertEqual((done.returncode, done.stdout), (2, ''), words)
            self.assertIn(said, done.stderr)
        self.assertFalse(os.path.exists(folder))
        self.assertEqual(call_parity().returncode, 2)

    def test_a_refused_commit_ends_the_run(self):
        """What a git that refuses the commit of the probe says, and nothing left of the probe."""
        write(os.path.join(self.top, 'bin', 'git'), '#!/usr/bin/env bash\ncase " $* " in *" commit "*) '
              'echo "refused: by the test" >&2; exit 1 ;; esac\n', 0o755)  # fmt: skip
        environment = {**os.environ, 'PATH': os.path.join(self.top, 'bin') + os.pathsep + os.environ['PATH']}
        folder = os.path.join(self.top, 'lab')
        os.makedirs(folder)
        self.assertEqual(lab.probe(folder, environment), 'refused: by the test')
        self.assertEqual(os.listdir(folder), [])

    def test_a_session_runs_nothing(self):
        """With CLAUDECODE set: one line, exit 2, nothing laid out and no commit tried; --judge may go on."""
        folder = os.path.join(self.top, 'lab')
        words = ['--lab', folder, '--base', 'HEAD', '--only', 'S-001']
        done = call_parity(*words, cwd=REPOSITORY, env={**os.environ, 'CLAUDECODE': '1'})
        self.assertEqual((done.returncode, len(done.stderr.splitlines())), (2, 1), done.stderr)
        self.assertIn('run this in a terminal (a Claude Code session: CLAUDECODE is set)', done.stderr)
        self.assertEqual(os.listdir(folder), [lab.MARKER])
        done = call_parity(*words, '--judge', cwd=REPOSITORY, env={**os.environ, 'CLAUDECODE': '1'})
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn('S-001.P not run: no recording of these programs', done.stdout)

    def test_the_list(self):
        """Every scenario and side, the counts, and what is left out with its reason."""
        done = call_parity('--list')
        held = matrix.load(os.path.join(HERE, 'parity', 'matrix.json'))
        lines = done.stdout.splitlines()
        self.assertEqual(sum(bool(re.match(r'S-\d+ [PM]  ', line)) for line in lines),
                         sum(len(entry['sources']) for entry in held.entries.values()))  # fmt: skip
        self.assertEqual(sum(line.startswith('left out: ') for line in lines), len(held.left_out))
        self.assertTrue(lines[-1].startswith(f'{len(held.left_out)} left out: '), lines[-1])
        self.assertIn('1 runs: 0 P, 1 M', call_parity('--list', '--side', 'M', '--only', 'S-286').stdout)

    def test_what_a_recording_is_made_of(self):
        """What every recording depends on: the base, the modules that record and repo-marks; never the judges, the
        tests, or the command and its components (what a run read of them decides, fresh.py)."""
        command = os.path.join(self.top, 'scripts', 'aiwp-cmds')
        harness = os.path.join(command, 'tests', 'parity')
        marks = os.path.join(self.top, 'scripts', 'repo-marks')
        for name in (*lab.RECORDING, 'compare'):
            write(os.path.join(harness, f'{name}.py'), 'x')
        write(os.path.join(command, 'aiwp-cmds.sh'), 'x')
        write(os.path.join(marks, 'marks.py'), 'x')

        def key(base='b'):
            """The key now."""
            return fresh.recording_key(base, harness, marks)

        first = key()
        for path in (os.path.join(harness, 'compare.py'), os.path.join(marks, 'tests', 't.py'),
                     os.path.join(command, 'aiwp-cmds.sh')):  # fmt: skip
            write(path, 'y')
        self.assertEqual(key(), first)
        self.assertNotEqual(key('c'), first)
        for path in (os.path.join(harness, 'record.py'), os.path.join(harness, 'world.py'),
                     os.path.join(marks, 'marks.py')):  # fmt: skip
            before = key()
            write(path, 'y')
            self.assertNotEqual(key(), before)


class ScanTest(Temporary):
    """The stand-in of the scan of the files a commit of the data root carries."""

    def test_a_scan_with_no_finding_did_not_run(self):
        """Exit 1 with a finding in the output is a finding; with none, the scan did not run, exit 2, and its output is
        kept."""
        validate = os.path.join(self.top, 'validate.sh')

        def held(repository, revs, folder, label):
            """The file a commit carries, written where the scan reads it."""
            write(os.path.join(folder, label, 'a.md'), 'x')
            return ['a.md']

        for said, code, wanted in (
            ('RuleID:      github-pat', 1, 1), ('leaks found: 1', 1, 1), ('no space left', 1, 2), ('ok', 0, 0),
            ('usage', 2, 2),
        ):  # fmt: skip
            write(validate, f"test -f custom/a.md || exit 9\necho '{said}'\nexit {code}\n")
            given = {'AIWP_VALIDATE': validate, 'AIWP_DOCKER': ''}
            custom, heard = os.path.join(self.top, 'custom'), io.StringIO()
            with (mock.patch.dict(os.environ, given), mock.patch.object(newside, 'commit_files', side_effect=held),
                  contextlib.redirect_stderr(heard)):  # fmt: skip
                self.assertEqual(newside.file_scan(custom, custom, 'HEAD'), wanted, said)
            self.assertIn(said, heard.getvalue())

    def test_the_files_scanned_are_those_the_commits_hold(self):
        """Each file the commits carry, as the tip holds it, under the data root's name; one the tip lacks is left
        out."""
        blobs = {'abc:requests/doing/r.md': b'# r\n'}

        def git(words, **options):
            """git cat-file blob <tip>:<name>, answered from blobs."""
            found = blobs.get(words[-1])
            return mock.Mock(returncode=0 if found is not None else 128, stdout=found or b'')

        listed = 'requests/doing/r.md\nrequests/to-do/r.md\n'
        with (mock.patch.object(profiles, 'git_out', return_value=listed) as log,
              mock.patch.object(newside.subprocess, 'run', side_effect=git)):  # fmt: skip
            names = newside.commit_files('/repo', 'abc --not def', self.top, 'custom')
        self.assertEqual(names, ['requests/doing/r.md'])
        self.assertEqual(log.call_args.args, ('/repo', 'log', '--format=', '--name-only', 'abc', '--not', 'def'))
        with open(os.path.join(self.top, 'custom', 'requests', 'doing', 'r.md'), 'rb') as handle:
            self.assertEqual(handle.read(), b'# r\n')
        self.assertFalse(os.path.exists(os.path.join(self.top, 'custom', 'requests', 'to-do', 'r.md')))

    def test_the_clone_of_a_transition_is_the_data_root(self):
        """The files of a commit made in the clone workbranch makes inside the data root are scanned as its own; those
        of another repository are not."""
        custom = os.path.join(self.top, 'custom')
        clone = os.path.join(custom, '.git', 'workbranch-moves.x', 'custom')
        os.makedirs(clone)
        self.assertTrue(newside.of_data(custom, custom))
        self.assertTrue(newside.of_data(custom, clone))
        self.assertFalse(newside.of_data(custom, os.path.join(self.top, 'custom-other')))
        with mock.patch.object(newside, 'file_scan', return_value=1) as scanned, mock.patch.dict(os.environ, {}):
            os.environ.pop('AIWP_SECRETS_CMD', None)
            self.assertEqual(newside.scan(custom, clone, 'a --not b'), 1)
            self.assertEqual(newside.scan(custom, self.top, 'a --not b'), 0)
        self.assertEqual(scanned.call_count, 1)


class EnvironmentTest(unittest.TestCase):
    """What a scenario inherits, and how the runner starts it."""

    def test_the_session_and_the_git_of_the_path_survive(self):
        """CLAUDECODE, the session's id and the whole PATH stay; a variable of either command does not."""
        given = {'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': 's', 'PATH': '/facade:/usr/bin', 'AIWP_DOCKER': 'x',
                 'CAW_TEST_INSTALL': 'x', 'GIT_DIR': 'x', 'AIWP_GIT_FACADE_DEPTH': '1', 'LANG': 'C'}  # fmt: skip
        with mock.patch.dict(os.environ, given, clear=True):
            made = runs.environment({'fixtures': '/lab/t', 'lab': '/lab'}, '/lab/run', False)
            real = runs.environment({'fixtures': '/lab/t', 'lab': '/lab'}, '/lab/run', True)
        for name in ('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID', 'AIWP_GIT_FACADE_DEPTH', 'LANG'):
            self.assertEqual(made[name], given[name])
        self.assertEqual((made['PATH'], real['PATH']),
                         ('/lab/quiet:/lab/bin:/facade:/usr/bin', '/lab/quiet:/facade:/usr/bin'))  # fmt: skip
        for name in ('AIWP_DOCKER', 'CAW_TEST_INSTALL', 'GIT_DIR'):
            self.assertNotIn(name, made)

    def test_no_process_is_left_behind(self):
        """No program of the runner starts a process nobody waits for: a scenario is a child of it, and what the
        terminal session of its own holds ends with it. The matrix is data: the lines a run of the suites is given."""
        parts = ('set' + 'sid', 'no' + 'hup', 'dis' + 'own', r'os\.fork')
        words = re.compile('|'.join(parts))
        folder = os.path.join(HERE, 'parity')
        for path in (SCRIPT, __file__, *(os.path.join(folder, name) for name in os.listdir(folder))):
            if os.path.isfile(path) and not path.endswith('.json'):
                with open(path, encoding='utf-8') as handle:
                    self.assertIsNone(words.search(handle.read()), path)

    def test_a_limit_ends_the_group(self):
        """A command past its limit goes with what it started."""
        groups = runs.Groups()
        process = groups.start(['bash', '-c', 'sleep 60 & echo $!; wait'], stdout=subprocess.PIPE, text=True)
        self.addCleanup(process.stdout.close)
        child = int(process.stdout.readline())
        self.assertEqual((os.getpgid(child), os.getsid(child)), (process.pid, process.pid))
        groups.end(process)
        self.assertFalse(runs.Groups.send(process.pid, 0))

    def test_nobody_is_waited_for(self):
        """A scenario has no terminal, and what it opens for a person returns at once: git's editors, its pager, and
        those named on a line."""
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, trees.QUIET))
            for name in trees.PROGRAMS:
                trees.write_program(os.path.join(folder, trees.QUIET, name), trees.RETURNS)
            env = runs.environment({'fixtures': folder, 'lab': folder}, folder, False)
            line = (': </dev/tty && echo terminal; vi x && less y && "$GIT_EDITOR" z && "$GIT_SEQUENCE_EDITOR" z '
                    '&& echo page | "$GIT_PAGER"')  # fmt: skip
            groups = runs.Groups()
            process = groups.start(['bash', '-c', line], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True, env=env)  # fmt: skip
            said, _ = process.communicate(timeout=20)
            groups.end(process)
        self.assertEqual((said, process.returncode), ('page\n', 0))

    def test_the_hooks_git_runs_are_not_recorded(self):
        """A call below git, by whatever name of its programs."""
        self.assertTrue(record.by_git(['bash', 'git']))
        self.assertTrue(record.by_git(['git-remote-https']))
        self.assertFalse(record.by_git(['bash', 'python3']))


SUITE = """#!/usr/bin/env bash
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$BASE"' EXIT
CURRENT=""
FAILED=0
test_say() {
  mkdir -p "$BASE/ws.$CURRENT/scripts"
  cp "$HERE/x.sh" "$BASE/ws.$CURRENT/scripts/x.sh"
  mkdir "$BASE/ws.$CURRENT/custom"
  OUT="$(bash "$BASE/ws.$CURRENT/scripts/x.sh" say "two words" 2>&1)"
  RC=$?
  [ "$OUT $RC" = "said two words 3" ] || { echo "FAIL $CURRENT: [$OUT] $RC"; FAILED=1; }
}
only=""
while [ $# -gt 0 ]; do
  case "$1" in --only) only="$2"; shift ;; esac
  shift
done
"$only"
exit "$FAILED"
"""
OLD = '#!/usr/bin/env bash\necho "said $2" >&2\ntouch "$(dirname "$0")/../made"\nexit 3\n'
NEW = """#!/usr/bin/env bash
root="$(sed -n 's/^  "root": "\\(.*\\)",$/\\1/p' "$2")"
echo "said $4" >&2
touch "$root/made"
exit 3
"""


class RunTest(Temporary):
    """One scenario from its suite to its verdict, with stand-ins of both commands and no commit."""

    def setUp(self):
        """A lab laid out by hand: the suite, the old script instrumented, a command of a few lines."""
        super().setUp()
        self.lab = os.path.join(self.top, 'lab')
        lab.own(self.lab)
        os.makedirs(os.path.join(self.lab, 'harness'))
        trees.copied(os.path.join(HERE, 'parity'), os.path.join(self.lab, 'harness', 'parity'), ('__pycache__',))
        shutil.copy2(SCRIPT, os.path.join(self.lab, 'harness', 'parity.py'))
        argv = trees.harness_argv(self.lab)
        for variant, text in (('old', suite.instrumented(OLD, argv)), ('new', suite.stand_in(argv))):
            write(os.path.join(self.lab, variant, 's', 'suite.sh'), SUITE)
            write(os.path.join(self.lab, variant, 's', 'x.sh'), text, 0o755)
        write(os.path.join(self.lab, 'bin', 'docker'), trees.DOCKER, 0o755)
        os.makedirs(os.path.join(self.lab, 'components'))
        self.command(NEW)
        write(os.path.join(self.lab, 'command', 'profiles', 'product.json'),
              trees.read_text(os.path.join(COMMAND, 'profiles', 'product.json')))  # fmt: skip
        data = read_json(os.path.join(HERE, 'parity', 'matrix.json'))
        data['sides'] = {'P': {**data['sides']['P'], 'script': 's/x.sh'}}
        data['scenarios'] = {'S-001': {'title': 't', 'sources': {'P': {'suite': 's/suite.sh', 'function': 'test_say'}},
                                       'rows': ['I-001']}}  # fmt: skip
        self.held = matrix.Matrix(data)
        self.scenario = runs.Scenario(self.lab, self.held, 'S-001', 'P', 'made-of')

    def command(self, text):
        """Writes the stand-in of the new command."""
        write(os.path.join(self.lab, 'command', 'aiwp-cmds.sh'), text, 0o755)

    def verdict(self, limit=60):
        """Runs the scenario and judges it."""
        text = self.scenario.text('')
        self.scenario.run(text, self.scenario.key(text), limit, runs.Groups())
        return report.judge(self.scenario, self.held)

    def test_the_same_result_passes(self):
        """Both commands say, leave and end the same; nothing of the fixtures stays, and the recording is known."""
        verdict = self.verdict()
        self.assertEqual((verdict['status'], verdict.get('calls'), verdict['differences']), ('passed', 1, []),
                         report.scenario_text(self.scenario, verdict))  # fmt: skip
        for variant in runs.VARIANTS:
            area = world.Area(self.lab, 0, variant, 's/suite.sh', 'tmp', 'git')
            self.assertEqual((os.listdir(area.t), os.listdir(area.roots['base'])), (['tmp.parityworld'], []))
            self.assertEqual((os.listdir(area.roots['home']), os.listdir(area.cwd)), ([], []))
            self.assertFalse(os.path.exists(os.path.join(self.scenario.folder, variant, 't')))
            self.assertEqual(area.load()['counters']['worldless'], 1)
        text = self.scenario.text('')
        self.assertTrue(self.scenario.recorded(self.scenario.key(text)))
        self.assertFalse(self.scenario.recorded(self.scenario.key(text + '#')))

    def test_a_difference_fails_with_both_outputs(self):
        """Another exit, another text and a file not made are three differences, with the outputs and the logs."""
        self.command('#!/usr/bin/env bash\necho other\nexit 4\n')
        verdict = self.verdict()
        self.assertEqual(verdict['status'], 'failed')
        self.assertEqual([one['what'] for one in verdict['differences']], ['exit', 'text', 'file'])
        said = report.scenario_text(self.scenario, verdict)
        for part in ('said two words', 'other', 'The log of the new run', 'FAIL test_say: [other] 4'):
            self.assertIn(part, said)

    def test_a_world_that_failed_is_not_run(self):
        """A case whose world could not be put in place is not run, with what the harness said: never a verdict."""
        os.makedirs(self.scenario.folder)
        run = {'exit': 97, 'timeout': False, 'start': 0, 'end': 1}
        lab.write_json(os.path.join(self.scenario.folder, 'done.json'),
                       {'key': 'k', 'runs': {'old': {**run, 'world': 'WorldError: x'}, 'new': run}})  # fmt: skip
        verdict = report.judge(self.scenario, self.held)
        self.assertEqual((verdict['status'], verdict['why']), ('not run', 'the world of the case: old: WorldError: x'))

    def test_the_old_run_that_fails_is_told_apart(self):
        """A suite whose own check fails with the old command says nothing of the new one."""
        path = os.path.join(self.lab, 'old', 's', 'suite.sh')
        write(path, SUITE.replace('two words 3"', 'two words 9"'))
        self.assertEqual(self.verdict()['status'], 'old failed')

    def test_the_time_limit(self):
        """A new run that never ends is ended, and fails."""
        self.command('#!/usr/bin/env bash\nsleep 60\n')
        verdict = self.verdict(limit=3)
        self.assertEqual((verdict['status'], verdict['runs']['new']['timeout']), ('failed', True))

    def test_a_scan_that_disappeared_fails(self):
        """An open with a secret whose scan ran in the old command alone is red; the reverse passes, and is said."""
        write(os.path.join(self.lab, 'old', 's', 'suite.sh'), SUITE)
        text = self.scenario.text('')
        self.scenario.run(text, self.scenario.key(text), 60, runs.Groups())
        for variant, status in (('old', 'failed'), ('new', 'passed')):
            calls = {name: os.path.join(self.scenario.folder, name, 'calls') for name in ('old', 'new')}
            store = compare.store.Store(os.path.join(self.scenario.folder, 'objects'))
            log = f'scan {A} --not {B}\nscan {A} --not {B}\n'
            store.write('blob', 'c' * 40, log.encode())
            for name, folder in calls.items():
                for file in sorted(os.listdir(folder)):
                    call = read_json(os.path.join(folder, file))
                    call['state']['files'].pop('top/scan.test_say.log', None)
                    if name == variant:
                        call['state']['files']['top/scan.test_say.log'] = 'c' * 40
                    lab.write_json(os.path.join(folder, file), call)
            verdict = report.judge(self.scenario, self.held)
            self.assertEqual((variant, verdict['status']), (variant, status))
        kept = report.keep(os.path.join(self.lab, 'results', 'scenarios'), self.scenario, verdict)
        said = report.summary(os.path.join(self.lab, 'results'), self.held, {'S-001.P': kept},
                              {'base': A, 'started': 0, 'seconds': 1, 'sides': ['P']})  # fmt: skip
        self.assertIn('more than one secret scan for the same commits (in how many calls), no failure:\n  S-001.P (1)',
                      said)  # fmt: skip
        self.assertIn('scanned 2 times', report.scenario_text(self.scenario, verdict))

    def test_the_checks_that_fail_only_in_the_new_run(self):
        """A check of the suite on a text the decisions let change fails nothing, but is written and counted."""
        write(os.path.join(self.lab, 'old', 's', 'suite.sh'), SUITE)
        text = self.scenario.text('')
        self.scenario.run(text, self.scenario.key(text), 60, runs.Groups())
        for name, line in (('old', 'FAIL test_say: 1'),
                           ('new', 'FAIL test_say: 1\nFAIL test_say: missing [x]\nFAIL x')):  # fmt: skip
            write(os.path.join(self.scenario.folder, name, 'log.txt'), f'{line}\n')
        verdict = report.judge(self.scenario, self.held)
        self.assertEqual((verdict['status'], verdict['checks']), ('passed', ['FAIL test_say: missing [x]']))
        self.assertIn('fail only in the new run: 1\n', report.scenario_text(self.scenario, verdict))
        folder = os.path.join(self.lab, 'results')
        kept = report.keep(os.path.join(folder, 'scenarios'), self.scenario, verdict)
        facts = {'base': A, 'started': 0, 'seconds': 1, 'sides': ['P']}
        self.assertIn('1 in 1 scenarios', report.summary(folder, self.held, {'S-001.P': kept}, facts))
        write(os.path.join(self.scenario.folder, 'new', 'log.txt'), 'FAIL test_say: 1\n')
        verdict = report.judge(self.scenario, self.held)
        kept = report.keep(os.path.join(folder, 'scenarios'), self.scenario, verdict)
        self.assertEqual(verdict['checks'], [])
        self.assertNotIn('only in the new run', report.summary(folder, self.held, {'S-001.P': kept}, facts))

    def test_the_summary(self):
        """The counts, the rows and the reasons, in both files."""
        kept = report.keep(os.path.join(self.lab, 'results', 'scenarios'), self.scenario, self.verdict())
        facts = {'base': A, 'started': 0, 'seconds': 1, 'sides': ['P']}
        folder = os.path.join(self.lab, 'results')
        said = report.summary(folder, self.held, {'S-001.P': kept, 'S-002.P': {'status': 'not run', 'why': 'x'}}, facts)
        self.assertIn('1 passed, 1 not run', said)
        self.assertIn('not run:\n  S-002.P  x', said)
        self.assertEqual(read_json(os.path.join(folder, 'summary.json'))['rows']['I-001']['status'], 'passed')
        self.assertEqual(trees.read_text(os.path.join(folder, 'summary.txt')), said)


class ResumeTest(Temporary):
    """What a run started again does."""

    def run_one(self, recorded, before, **options):
        """Whether a scenario runs, given its recording, its last verdict and the options."""
        spec = importlib.util.spec_from_file_location('parity_command', SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        one = object.__new__(module.Run)
        one.options = mock.Mock(again=False, judge=False, kept=False, timeout=1)
        for name, value in options.items():
            setattr(one.options, name, value)
        one.results, one.held, one.groups = self.top, None, mock.Mock(stopped=False)
        one.pool, one.labels = slots.Pool(1), {}
        lab.write_json(os.path.join(self.top, 'S-001.P.json'), {'status': before})
        scenario = mock.Mock(id='S-001.P')
        scenario.recorded.return_value = recorded
        kept = mock.patch.object(module.report, 'keep', return_value={'status': before})
        with mock.patch.object(module.report, 'judge') as self.judged, kept:
            with contextlib.redirect_stdout(io.StringIO()):
                one.one(scenario, 'text')
        return scenario.run.called

    def test_only_what_is_missing_or_stale(self):
        """A fresh recording is judged again, never run, passed or failed; a stale one runs; --again runs everything
        and --judge nothing."""
        self.assertFalse(self.run_one(True, 'passed'))
        self.assertTrue(self.run_one(False, 'passed'))
        self.assertFalse(self.run_one(True, 'failed'))
        self.assertTrue(self.judged.called)
        self.assertFalse(self.run_one(True, 'old failed'))
        self.assertTrue(self.run_one(True, 'passed', again=True))
        self.assertFalse(self.run_one(True, 'failed', judge=True))
        self.assertFalse(self.run_one(False, 'failed', judge=True))
        self.assertFalse(self.judged.called)

    def test_the_recordings_kept(self):
        """--kept judges a recording of other programs, and runs nothing."""
        self.assertFalse(self.run_one(False, 'failed', judge=True, kept=True))
        self.assertTrue(self.judged.called)


if __name__ == '__main__':
    if '--plan' in sys.argv:
        at = sys.argv.index('--plan')
        MatrixTest.plan = os.path.abspath(sys.argv[at + 1])
        del sys.argv[at : at + 2]
    unittest.main()

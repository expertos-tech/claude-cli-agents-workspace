"""Tests of parity/ that need no repository with commits: what is written the same way (normal.py), every form of the
old lines (translate.py) and the text a scenario runs (suite.py), on canned texts (parity_support.py).

Run: python3 -I components/scripts/aiwp-cmds/tests/test_parity_texts.py [<TestCase>[.<test>]...]
"""

import os
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parity import matrix, normal, suite, translate  # noqa: E402
from parity_support import HERE, REPOSITORY, WORK, A  # noqa: E402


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
            ['prove', 'projects/acme/api', '0123456789abcdef', '--test', 'make t'],  # gitleaks:allow (an invented sha)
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


if __name__ == '__main__':
    unittest.main()

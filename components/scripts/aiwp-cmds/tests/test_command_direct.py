"""Tests of lib/direct.py: the repositories of a kind promoted straight from developer to main in one call (G-124), the
kind and the plan by stand-ins (command_support.py). Everything runs in temporary folders.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command_direct.py [<TestCase>[.<test>]...]
"""

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import caller  # noqa: E402
import direct  # noqa: E402
import release  # noqa: E402
import release_basics  # noqa: E402

# isort: split
from command_support import PUBLICATION, Lab, run  # noqa: E402

KIND = 'import sys\nprint("custom" if sys.argv[-1].startswith("custom") else "project")\n'
DIRECT = """import json, os, sys
words = sys.argv[1:]
with open(os.path.join(os.path.dirname(__file__), 'direct.log'), 'a') as log:
    log.write(json.dumps(words) + '\\n')
given = [w for w in words[3:] if not w.startswith('-')] if words[0] == 'targets' else []
if words[0] == 'targets':
    # An item of a type repository (here: a word ending in /item) is resolved to its type, as the side's program does,
    # with a line saying so.
    for w in given:
        if w.endswith('/item'):
            print(w + ': an item of ' + w[: -len('/item')], file=sys.stderr)
    print('\\n'.join([w[: -len('/item')] if w.endswith('/item') else w for w in given] or ['custom', 'custom/pocs/a']))
elif '--tsv' in words:
    print(open(os.path.join(os.path.dirname(__file__), 'rows.tsv')).read(), end='')
else:
    print('plan: ' + ' '.join(words[1:]))
"""


class DirectPromotions(Lab):
    """G-124: the repositories of a kind promoted straight from developer to main in one call (lib/direct.py): the
    dispatch, its refusals, the order of its steps, the words of its publication, the listing and the copy of main."""

    def setUp(self):
        """The Lab's profile with a publication and its direct promotion, the kind and the plan by stand-ins."""
        super().setUp()
        self.write('root/bin/kind.py', KIND)
        self.write('root/bin/direct.py', DIRECT)
        self.data['caller']['programs']['git_flow'] = 'bin/kind.py'
        self.data['caller']['publication'] = json.loads(json.dumps(PUBLICATION))
        self.data['caller']['publication']['direct'] = {
            'kind': 'custom', 'one': 'a repository of custom/',
            'many': 'the repositories of custom/ (custom, custom/pocs/<name>, custom/tools/<name>)',
            'plan': ['python3', '{root}/bin/direct.py'],
            'copy': {'repository': 'custom', 'run': ['python3', '{root}/bin/echo.py'],
                     'refresh': 'custom-main --refresh'},
        }  # fmt: skip
        self.save()

    def context(self):
        """A release Context of the Lab's profile, holding its locks."""
        ctx = release.Context(caller.Profile(self.profile), '', False, True)
        self.addCleanup(ctx.close)
        return ctx

    def refused(self, code, said, call, *args):
        """A call that ends with code, said on stderr."""
        with redirect_stdout(io.StringIO()), mock.patch('sys.stderr', new_callable=io.StringIO) as err:
            with self.assertRaises(release_basics.Exit) as raised:
                call(*args)
        self.assertEqual(raised.exception.code, code, err.getvalue())
        self.assertIn(said, err.getvalue())

    def test_the_kind_of_a_call(self):
        """Every target of the kind: the direct promotion; none: the projects'; both: a usage error, today's words; the
        value of an option of the projects is no target; a profile with no direct promotion asks no kind."""
        ctx = self.context()
        self.assertTrue(direct.is_direct(ctx, ['custom', 'custom/pocs/a/', '--major', 'custom']))
        self.assertFalse(direct.is_direct(ctx, ['--open', 'billing-api', '--rc', 'custom=v1']))
        self.assertTrue(direct.is_direct(ctx, ['custom', '--untested', 'billing-api']))
        self.refused(2, 'promote main takes the projects of projects/ or the repositories of custom/ (custom, '
                     'custom/pocs/<name>, custom/tools/<name>), never both in one call: promote each kind by its own '
                     'call, each under its own /promote main',
                     direct.is_direct, ctx, ['custom', 'billing-api'])  # fmt: skip
        del self.data['caller']['publication']['direct']
        self.save()
        with mock.patch.object(direct, 'kind') as asked:
            self.assertFalse(direct.is_direct(self.context(), ['custom']))
        asked.assert_not_called()

    def test_the_refusals_of_its_forms(self):
        """qa of the kind, with --plan or without; an option of the projects; --major with no target; any other
        option: each a usage error before anything else."""
        ctx = self.context()
        for words, said in (
            (['qa', 'custom'], 'a repository of custom/ has no qa: it goes from developer straight to main by /promote '
                               'main (promote main <target>)'),
            (['qa', '--plan', 'custom/pocs/a'], 'has no qa: it goes from developer straight to main, promote main '
                                                '--plan custom/pocs/a'),
            (['main', 'custom', '--test', 'x'], '--test: a repository of custom/ is promoted from developer straight '
                                                'to main, with no candidate and no suite of a project: promote main '
                                                '<target> [--major <target>]'),
            (['main', 'custom', '--major'], '--major needs a target'),
            (['main', '--open', 'custom'], 'unknown option: --open'),
        ):  # fmt: skip
            with mock.patch.object(ctx, 'orders') as orders:
                self.refused(2, said, release.promote, ctx, [], words)
            orders.assert_not_called()

    def test_a_promotion_in_its_order(self):
        """The order, the targets, the fetch, the plan; every version commit before any publication; each target
        published in the plan's order, the last one with the order; a target left out, said; the copy of main, the
        requests that reached main, the closing check of each target published, the order spent, the report."""
        ctx, events = self.context(), []
        c1, c2 = 'a' * 40, 'b' * 40
        self.write('root/bin/rows.tsv', f'custom\tpromote\tv1.1.0\t1.1.0\t{"c" * 40}\t{"d" * 40}\twhy\n'
                   f'custom/pocs/a\tdone\tv1.0.0\t1.0.0\t{c2}\t{c2}\twhy\n'
                   'custom/tools/b\tskip\t\t\t\t-\tnothing to promote\n')  # fmt: skip

        def publish(_ctx, path, _src, row, commit, last, held):
            events.append(('publish', path, row['action'], commit, last))
            if last:
                held.append(True)

        with (
            mock.patch.object(ctx, 'orders', side_effect=lambda *a: events.append(('order', *a))),
            mock.patch.object(release, 'fetch', side_effect=lambda src, _r: events.append(('fetch', src))),
            mock.patch.object(direct, 'version_commit', side_effect=lambda *a: events.append(('version', a[1])) or c1),
            mock.patch.object(direct, 'publish', side_effect=publish),
            mock.patch.object(direct, 'copy_main', side_effect=lambda _c, *made: events.append(('copy', *made))),
            mock.patch.object(release, 'release_requests', return_value=0) as requests,
            mock.patch.object(release, 'promotion_closing',
                              side_effect=lambda _c, repos, *rest: events.append(('closing', repos, *rest)) or []),
            mock.patch.object(release.order_bridge, 'spent') as spent,
            redirect_stdout(io.StringIO()) as out,
        ):  # fmt: skip
            self.assertEqual(release.promote(ctx, [], ['main', 'custom', 'custom/pocs/a', 'custom/tools/b']), 0)
        self.assertEqual(events[0], ('order', 'promote', 'main'))
        self.assertEqual([e[0] for e in events[1:]],
                         ['fetch'] * 3 + ['version', 'publish', 'publish', 'copy', 'copy', 'closing'])  # fmt: skip
        self.assertEqual([(path, tag, commit) for path, _src, tag, commit in events[-1][1]],
                         [('custom', 'v1.1.0', c1), ('custom/pocs/a', 'v1.0.0', c2)])  # fmt: skip
        self.assertEqual(events[-1][2:], (('main', 'developer'), True))
        self.assertEqual([e[1:] for e in events if e[0] == 'publish'],
                         [('custom', 'promote', c1, True), ('custom/pocs/a', 'done', c2, False)])  # fmt: skip
        requests.assert_called_once_with(ctx, 'main', f'custom={c1},custom/pocs/a={c2}')
        spent.assert_called_once_with(ctx.profile, 'promote', 'main', 'main')
        self.assertEqual(out.getvalue().splitlines(), ['promotion done', f'  custom: v1.1.0 at {c1}',
                                                       f'  custom/pocs/a: v1.0.0 at {c2}',
                                                       '  custom/tools/b: left out (nothing to promote)'])  # fmt: skip
        with open(os.path.join(self.root, 'bin', 'direct.log'), encoding='utf-8') as handle:
            calls = [json.loads(line) for line in handle]
        self.assertEqual(calls[0], ['targets', '--root', self.root, 'custom', 'custom/pocs/a', 'custom/tools/b'])
        self.assertEqual(calls[1][:7], ['plan', '--root', self.root, '--remote', 'origin', '--tsv', '--date'])
        self.assertEqual(calls[1][-3:], ['custom', 'custom/pocs/a', 'custom/tools/b'])

    def test_the_words_of_a_publication(self):
        """A target published on the chain developer -> main, its proof recorded untested first, by promote --to main
        --ref <its version commit> --tag <its tag>, the local refs following, with the order when it is the last; one
        the remote holds already (done), with no remote: nothing published, said."""
        ctx = self.context()
        src = os.path.join(self.top, 'repo')
        run(['git', 'init', '-q', src])
        run(['git', '-C', src, 'remote', 'add', 'origin', os.path.join(self.top, 'remote.git')])
        row = {'path': 'custom', 'action': 'promote', 'tag': 'v1.1.0', 'sha': 'c' * 40}
        with (
            mock.patch.object(release, 'remote_tip', return_value='d' * 40),
            mock.patch.object(release, 'captured', return_value=(0, '', '')) as proved,
            mock.patch.object(release, 'publish_step', return_value=(0, False)) as step,
            redirect_stdout(io.StringIO()) as out,
        ):
            direct.publish(ctx, 'custom', src, row, 'a' * 40, True, [])
        prove = proved.call_args.args[0]
        self.assertEqual(prove[prove.index('--commit') + 1 :][:4], ['a' * 40, '--base', 'd' * 40, '--untested'])
        argv = step.call_args.args[1]
        for option, value in (('--to', 'main'), ('--ref', 'a' * 40), ('--tag', 'v1.1.0')):
            self.assertEqual(argv[argv.index(option) + 1], value)
        self.assertIn('--follow-local', argv)
        self.assertEqual(step.call_args.args[2:4], ('main', True))
        with open(argv[argv.index('--flow') + 1], encoding='utf-8') as handle:
            flow = json.load(handle)
        self.assertEqual((flow['branches'], flow['tags']), (['developer', 'main'], {}))
        self.assertEqual(out.getvalue(), f'in production: custom: main and developer at {"a" * 12}, tagged v1.1.0\n')
        # A type repository: every tag of the plan, each with its message "<item> <X.Y.Z>", said with a space.
        kits = {**row, 'path': 'custom/pocs', 'tag': 'cache-test/v1.1.0,fresh/v0.1.0',
                'label': 'cache-test=1.1.0,fresh=0.1.0'}  # fmt: skip
        with (
            mock.patch.object(release, 'remote_tip', return_value='d' * 40),
            mock.patch.object(release, 'captured', return_value=(0, '', '')),
            mock.patch.object(release, 'publish_step', return_value=(0, False)) as step,
            redirect_stdout(io.StringIO()) as out,
        ):
            direct.publish(ctx, 'custom/pocs', src, kits, 'a' * 40, True, [])
        argv = step.call_args.args[1]
        self.assertEqual([argv[i + 1] for i, word in enumerate(argv) if word == '--tag'],
                         ['cache-test/v1.1.0', 'fresh/v0.1.0'])  # fmt: skip
        self.assertEqual([argv[i + 1] for i, word in enumerate(argv) if word == '--tag-message'],
                         ['cache-test/v1.1.0=cache-test 1.1.0', 'fresh/v0.1.0=fresh 0.1.0'])  # fmt: skip
        self.assertEqual(out.getvalue(), f'in production: custom/pocs: main and developer at {"a" * 12}, tagged '
                                         'cache-test/v1.1.0 fresh/v0.1.0\n')  # fmt: skip
        self.assertEqual(direct.tag_messages(row), [])
        run(['git', '-C', src, 'remote', 'remove', 'origin'])
        with mock.patch.object(release, 'shows') as shown, redirect_stdout(io.StringIO()) as out:
            direct.publish(ctx, 'custom', src, {**row, 'action': 'done'}, 'a' * 40, False, [])
        shown.assert_not_called()
        self.assertIn('already in production: custom: main and developer at', out.getvalue())

    def test_the_listing_follows_the_projects(self):
        """promote main --plan: the projects, then every repository of the kind (each fetched), with --all; with
        targets of the kind, their plan alone; qa lists no repository of the kind."""
        ctx = self.context()
        with (
            mock.patch.object(release, 'program_listing', return_value=0) as projects,
            mock.patch.object(release, 'fetch') as fetched,
            mock.patch.object(release, 'shows', return_value=0) as shown,
        ):
            self.assertEqual(release.promote(ctx, [], ['main', '--plan']), 0)
            self.assertEqual(shown.call_args.args[0][-3:], ['--remote', 'origin', '--all'])
            self.assertEqual(fetched.call_count, 2)
            self.assertEqual(release.promote(ctx, [], ['main', '--plan', 'custom']), 0)
            self.assertEqual(shown.call_args.args[0][-3:], ['--remote', 'origin', 'custom'])
            # An item of a type repository: the plan of its type, as targets resolved it.
            self.assertEqual(release.promote(ctx, [], ['main', '--plan', 'custom/pocs/item']), 0)
            self.assertEqual(shown.call_args.args[0][-3:], ['--remote', 'origin', 'custom/pocs'])
            shown.reset_mock()
            self.assertEqual(release.promote(ctx, [], ['qa', '--plan']), 0)
            shown.assert_not_called()
        self.assertEqual(projects.call_count, 2)

    def test_the_line_of_an_item_said_once(self):
        """The line of an item named by its type: said by a call that holds its locks or is a dry run, not by the call
        that runs itself again under them; a refusal always said."""
        ctx = self.context()
        for say, said in ((True, 'custom/pocs/item: an item of custom/pocs\n'), (False, '')):
            with mock.patch('sys.stderr', new_callable=io.StringIO) as err:
                self.assertEqual(
                    direct.targets(ctx, ['custom/pocs/item'], say=say),
                    [('custom/pocs', os.path.realpath(os.path.join(self.root, 'custom/pocs')))],
                )
            self.assertEqual(err.getvalue(), said, say)

    def test_the_copy_of_main(self):
        """The copy of main of the repository the profile names, made again at the new main; a failure, an attention
        line naming the command that makes it again; another repository, none."""
        ctx = self.context()
        with mock.patch.object(release, 'shows', return_value=1) as shown, redirect_stdout(io.StringIO()) as out:
            direct.copy_main(ctx, 'custom', 'a' * 40)
            direct.copy_main(ctx, 'custom/pocs/a', 'a' * 40)
        self.assertEqual(shown.call_count, 1)
        self.assertEqual(shown.call_args.args[0][-1], 'a' * 40)
        self.assertEqual(out.getvalue(), 'attention: the copy of main of custom/ the stacks start from still holds the '
                                         'old main: aiwp-cmds.sh custom-main --refresh\n')  # fmt: skip

    def test_the_usage_names_the_kind(self):
        """The usage of a profile with a direct promotion names its form and the repositories of its kind."""
        text = caller.usage_text(caller.Profile(self.profile))
        self.assertIn('promote main <target>... [--major <target>]...\n        Promotes the repositories of custom/ '
                      '(custom, custom/pocs/<name>, custom/tools/<name>) straight from developer to main',
                      text)  # fmt: skip

    def test_a_wrong_direct_section(self):
        """A direct section of the wrong shape is a wrong profile."""
        self.data['caller']['publication']['direct']['copy'] = {'run': ['x']}
        self.save()
        with self.assertRaises(caller.Usage):
            caller.Profile(self.profile)


if __name__ == '__main__':
    unittest.main()

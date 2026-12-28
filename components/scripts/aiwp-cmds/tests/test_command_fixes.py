"""Tests of bugfix: what the command adds to the publication component for a fix (its plan, its publication, its
programs, its way down, its migration records) and the fix an adoption records with no path (G-125), with stand-ins
(command_support.py). Everything runs in temporary folders; the other half of Publications: test_command_promotions.py.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command_fixes.py [<TestCase>[.<test>]...]
"""

import io
import json
import os
import shutil
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import adoption  # noqa: E402
import caller  # noqa: E402
import down_paths  # noqa: E402
import down_steps  # noqa: E402
import fix_migration  # noqa: E402
import fix_publication  # noqa: E402
import fix_publish  # noqa: E402
import fix_record  # noqa: E402
import fix_work  # noqa: E402
import release  # noqa: E402
import release_basics  # noqa: E402
import release_context  # noqa: E402
import release_log  # noqa: E402
import release_programs  # noqa: E402

# isort: split
from command_support import (  # noqa: E402
    COMMAND,
    PUBLICATION,
    PUBLICATION_COMPONENT,
    PUBLICATION_LEFT_OUT,
    Lab,
    PublicationLab,
    run,
)


class Publications(PublicationLab):
    """bugfix: what the command adds to the publication component for a fix: its plan, its publication, its
    programs, its way down and its migration records."""

    def test_each_series_of_the_profile_is_carried(self):
        """fix.carries gives one --carries per series, in its order; a single prefix still works; none gives none.
        The profile accepts a prefix or a list of distinct ones, never an empty list."""
        import caller

        def words(fix):
            return release_programs.carried_series(mock.Mock(publication={'fix': fix}))

        self.assertEqual(words({'carries': ['vm', 'v']}), ['--carries', 'vm', '--carries', 'v'])
        self.assertEqual(words({'carries': 'vm'}), ['--carries', 'vm'])
        self.assertEqual(words({}), [])
        self.assertTrue(caller.series_shape(['vm', 'v']) and caller.series_shape('vm'))
        self.assertFalse(caller.series_shape([]) or caller.series_shape(['v', 'v']) or caller.series_shape(['v-1']))

    def test_a_fix_by_session_brings_only_its_own_commits(self):
        """The publication of a fix whose version commit the session made runs the merge lock on its path once the
        remote is read, before any scan or publication: a refusal there publishes nothing."""
        ctx = self.context()
        path = os.path.join(self.root, '.work', 'clones', 'w', 'app')
        item = {'path': path, 'branch': 'fix-qa/login'}
        found = []
        with (mock.patch.object(ctx, 'orders'), mock.patch.object(ctx, 'under_locks', return_value=None),
              mock.patch.object(fix_publish, 'session_fix_commit', return_value=(item, 'qa', ['v1.0.1-rc.2'], 'abc')),
              mock.patch.object(fix_publish, 'fetch', side_effect=lambda *a, **k: found.append('fetch')),
              mock.patch.object(fix_publish, 'fix_paths', return_value=('fix-qa/login', 'qa', [(item, self.root)])),
              mock.patch.object(fix_publish, 'own_commits', side_effect=release_basics.Exit(1)) as lock,
              mock.patch.object(fix_publish, 'scan_leaving') as scanned,
              mock.patch.object(fix_publish, 'publish_step') as published,
              self.assertRaises(release_basics.Exit) as stopped):  # fmt: skip
            fix_publish.session_fix_publish(ctx, ['bugfix', 'publish', 'w'], 'w')
        self.assertEqual(stopped.exception.code, 1)
        self.assertEqual(found, ['fetch'])
        lock.assert_called_once_with(ctx, ctx.root, path, 'fix-qa/login', 'qa')
        scanned.assert_not_called()
        published.assert_not_called()

    def test_a_plan_of_a_fix_says_stop_and_goes_on(self):
        """The read-only plan of a fix: a version the program cannot make is a STOP line of its repository with the
        program's first line, never a refusal; a version made is its fields."""
        ctx = self.context()
        src = os.path.join(self.root, 'projects', 'acme')
        heard = io.StringIO()
        none = (1, '', 'refused: the fix has no entry in the Unreleased section of CHANGELOG.md\nerror: no version\n')
        with (mock.patch.object(ctx, 'version', return_value=['true']),
              mock.patch.object(fix_publication, 'captured', return_value=none), redirect_stdout(heard)):  # fmt: skip
            self.assertIsNone(fix_publication.fix_version_stop(ctx, src, 'abc', 'qa'))
        self.assertEqual(
            heard.getvalue(), 'projects/acme: STOP: the fix has no entry in the Unreleased section of CHANGELOG.md\n'
        )
        made = (0, 'v1.0.1-rc.2\t1.0.1-rc.2\t\tv1.0.1-rc.2: a patch\n', '')
        with (mock.patch.object(ctx, 'version', return_value=['true']),
              mock.patch.object(fix_publication, 'captured', return_value=made)):  # fmt: skip
            self.assertEqual(
                fix_publication.fix_version_stop(ctx, src, 'abc', 'qa'),
                ('v1.0.1-rc.2', '1.0.1-rc.2', 'v1.0.1-rc.2: a patch'),
            )

    def test_a_fix_names_its_build_before_its_version_commit(self):
        """A repository of the fix that still needs its version commit needs --test or --untested (its path or its
        key); one with a build named, one published and one whose path is gone need none."""
        ctx = self.context()
        src = os.path.join(self.root, 'projects', 'acme')
        path = os.path.join(self.root, '.work', 'clones', 'w', 'acme')
        os.makedirs(path)
        item = {'path': path}
        with (mock.patch.object(fix_publication, 'fix_state', return_value={}),
              mock.patch.object(fix_publication, 'remote_tip', return_value='tip')):  # fmt: skip
            self.assertTrue(fix_publication.fix_needs_build(ctx, item, src, 'w', 'qa', {}, []))
            self.assertFalse(fix_publication.fix_needs_build(ctx, item, src, 'w', 'qa', {'acme': 'make'}, []))
            self.assertFalse(fix_publication.fix_needs_build(ctx, item, src, 'w', 'qa', {}, ['projects/acme']))
            self.assertFalse(fix_publication.fix_needs_build(ctx, {'path': path + '-gone'}, src, 'w', 'qa', {}, []))
        merged = mock.Mock(returncode=0)
        with (mock.patch.object(fix_publication, 'fix_state', return_value={'commit': 'abc'}),
              mock.patch.object(fix_publication, 'rev', return_value='abc'),
              mock.patch.object(fix_publication, 'remote_tip', return_value='tip'),
              mock.patch.object(fix_publication, 'git', return_value=merged)):  # fmt: skip
            self.assertFalse(fix_publication.fix_needs_build(ctx, item, src, 'w', 'qa', {}, []))

    def test_a_fix_of_two_repositories_holds_its_order_until_fix_done(self):
        """A fix over two repositories: the first one's way down conflicts and waits, the second one is clean and its
        publication would spend the order; the order stays held through the publications and the way down, and only
        the end of the fix spends it, once (BR-4, O-1(a))."""
        ctx = self.context()
        a, b = (os.path.join(self.root, 'projects', name) for name in ('a', 'b'))
        repos = [({'path': a}, a), ({'path': b}, b)]
        events = []

        def run(_profile, argv, kind, target, work=None, what=None, lines=None, order=True, held=None):
            events.append(('publication', argv[-1], order, held is not None))
            if order and held is not None:
                held.append(True)  # the publication says it spent its own order
            elif order:
                events.append(('spent', what))
            return 0

        def rest(_ctx, work, _branch, _target, _repos):
            # The way down of a, which conflicted, is brought down now: the order must still be there.
            self.assertNotIn('spent', [event[0] for event in events])
            down_steps.run_down(ctx, a, work, ['v1.0.1'], None, True)
            return 1

        state = {'commit': 'c' * 40, 'tag': 'v1.0.1', 'plan': '/plan', 'untested': True}
        with (
            mock.patch.multiple(
                fix_publish,
                fix_paths=mock.Mock(return_value=('fix-main/x', 'main', repos)),
                fetch=mock.DEFAULT,
                migration_point=mock.Mock(return_value='code'),
                fix_order=mock.Mock(return_value=repos),
                fix_state=mock.Mock(return_value=state),
                remote_tip=mock.Mock(return_value='d' * 40),
                rev=mock.Mock(return_value='c' * 40),
                git=mock.Mock(return_value=mock.Mock(returncode=0, stdout='')),
                pull_request_merged=mock.Mock(return_value=True),
                fix_words=mock.Mock(side_effect=lambda _c, src, *rest, **kw: ['fix', src]),
                scan_leaving=mock.DEFAULT,
                published_point=mock.Mock(return_value='published'),
                way_down_rest=rest,
                way_down_paths=mock.Mock(return_value=[]),
            ),
            mock.patch.multiple(
                down_steps,
                down_program=mock.Mock(return_value=None),
                fix_merge_config=mock.Mock(return_value=(None, None)),
            ),
            mock.patch.multiple(fix_publication, fix_tags=mock.DEFAULT),
            mock.patch.multiple(release_context, git=mock.Mock(return_value=mock.Mock(returncode=0, stdout=''))),
            mock.patch.object(release.order_bridge, 'run', side_effect=run),
            mock.patch.object(release.order_bridge, 'spent') as spent,
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(fix_publish.program_fix_publish(ctx, [], 'w', {}, []), 0)
        self.assertEqual([event[:2] for event in events if event[0] == 'publication'][-1][0], 'publication')
        self.assertTrue(all(event[3] for event in events if event[0] == 'publication'))
        self.assertNotIn('spent', [event[0] for event in events])
        spent.assert_not_called()
        with (
            mock.patch.object(release.order_bridge, 'spent') as spent,
            mock.patch.object(down_steps, 'migration_point'),
            mock.patch.object(down_steps, 'way_down_paths', return_value=[]),
            mock.patch.object(down_steps, 'captured', return_value=(0, '[]', '')),
            mock.patch.object(down_steps, 'shows', return_value=0),
            mock.patch.object(down_steps, 'fix_closing', return_value=False),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(down_steps.fix_done(ctx, 'w', 'fix-main/x', repos, 'main'), 0)
        spent.assert_called_once_with(ctx.profile, 'bugfix', 'merge', 'w')

    def test_a_fix_on_its_target_untagged_is_not_published(self):
        """A fix whose target holds its version commit is published only once it is tagged: a tagged step of that
        commit in its log, or every tag it decided on that commit here; a push left halfway, or made by hand, with no
        tag is given to the publication again, which pushes what is left."""
        ctx = self.context()
        src, commit = os.path.join(self.root, 'projects', 'a'), 'c' * 40
        tags = {'v1.0.1': ''}
        with (
            mock.patch.object(fix_publication, 'fix_tags', return_value=['v1.0.1']),
            mock.patch.object(
                fix_publication, 'rev', side_effect=lambda _src, name: tags.get(name.rpartition('/')[2], '')
            ),
        ):
            self.assertFalse(fix_publication.fix_tagged(ctx, src, 'w', commit))
            tags['v1.0.1'] = 'd' * 40  # the tag on another commit
            self.assertFalse(fix_publication.fix_tagged(ctx, src, 'w', commit))
            tags['v1.0.1'] = commit
            self.assertTrue(fix_publication.fix_tagged(ctx, src, 'w', commit))
            tags['v1.0.1'] = ''
            os.makedirs(ctx.lock_dir(src), exist_ok=True)
            with open(fix_work.fix_log(ctx, src, 'w'), 'w', encoding='utf-8') as handle:
                handle.write(json.dumps({'step': 'tested', 'sha': commit}) + '\n')
            self.assertFalse(fix_publication.fix_tagged(ctx, src, 'w', commit))
            with open(fix_work.fix_log(ctx, src, 'w'), 'a', encoding='utf-8') as handle:
                handle.write(json.dumps({'step': 'tagged', 'sha': commit, 'target': 'v1.0.1'}) + '\n')
            self.assertTrue(fix_publication.fix_tagged(ctx, src, 'w', commit))
        with mock.patch.object(fix_publication, 'fix_tags', return_value=[]):
            self.assertFalse(fix_publication.fix_tagged(ctx, src, 'w2', commit))

    def test_the_merge_drivers_of_a_repository(self):
        """The merge drivers the repository's config declares, each with its driver, as a config file; none: None."""
        ctx = self.context()
        repo = os.path.join(self.top, 'repo')
        run(['git', 'init', '-q', repo])
        self.assertIsNone(release_programs.merge_config(ctx, repo))
        run(['git', '-C', repo, 'config', 'merge.aiwp-index.name', 'the index'])
        run(['git', '-C', repo, 'config', 'merge.aiwp-index.driver', 'python3 index.py merge %O %A %B'])
        run(['git', '-C', repo, 'config', 'merge.half.name', 'no driver'])
        with open(release_programs.merge_config(ctx, repo), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '[merge "aiwp-index"]\n\tname = the index\n'
                             '\tdriver = python3 index.py merge %O %A %B\n')  # fmt: skip

    def test_a_wrong_fix_section(self):
        """The publication's fix: a down argv and drivers with a name, a run argv and paths; another shape is a usage
        error of the profile."""
        fix = {'down': ['x'], 'drivers': {'aiwp-changelog': {'name': 'n', 'run': ['y'], 'paths': ['CHANGELOG.md']}}}
        self.data['caller']['publication']['fix'] = fix
        self.save()
        self.assertEqual(caller.Profile(self.profile).section('publication')['fix'], fix)
        for wrong in ({'down': []}, {'down': ['x'], 'drivers': {'a': {'name': 'n', 'run': ['y'], 'paths': []}}},
                      {'down': ['x'], 'more': 1}, {'drivers': {}}):  # fmt: skip
            self.data['caller']['publication']['fix'] = wrong
            self.save()
            self.fails(2, "the caller's publication is", 'status')

    def test_the_programs_of_a_fix(self):
        """The down program: the profile's fix.down with --fix of each tag, the date and the remote; the merge config:
        the repository's drivers, then the profile's, each run with %O %A %B %P, and the paths of the profile's as the
        attributes; the publication gets both and the fix's work branch; none named: None."""
        self.data['caller']['publication']['fix'] = {
            'down': ['python3', 'down.py', 'down', '--series', 'v=CHANGELOG.md'],
            'drivers': {'aiwp-changelog': {'name': 'the changelog', 'run': ['python3', 'd y.py', 'driver'],
                                           'paths': ['CHANGELOG.md']}},
        }  # fmt: skip
        self.save()
        ctx = self.context()
        repo = os.path.join(self.top, 'repo')
        run(['git', 'init', '-q', repo])
        with open(release_programs.down_program(ctx, repo, ['v1.4.7', 'vm1.2.3']), encoding='utf-8') as handle:
            last = handle.read().splitlines()[-1]
        self.assertEqual(last, f'exec python3 down.py down --series v=CHANGELOG.md --fix v1.4.7 --fix vm1.2.3 --date '
                               f'{release_basics.today()} "$@"')  # fmt: skip
        run(['git', '-C', repo, 'remote', 'add', 'origin', os.path.join(self.top, 'remote.git')])
        with open(release_programs.down_program(ctx, repo, ['v1.4.7']), encoding='utf-8') as handle:
            self.assertIn(' --remote origin "$@"', handle.read())
        run(['git', '-C', repo, 'config', 'merge.aiwp-index.driver', 'python3 index.py merge %O %A %B'])
        config, attributes = release_programs.fix_merge_config(ctx, repo)
        with open(config, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), '[merge "aiwp-index"]\n\tname = aiwp-index\n'
                             '\tdriver = python3 index.py merge %O %A %B\n[merge "aiwp-changelog"]\n'
                             "\tname = the changelog\n\tdriver = python3 'd y.py' driver %O %A %B %P\n")  # fmt: skip
        with open(attributes, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'CHANGELOG.md merge=aiwp-changelog\n')
        words = fix_publication.fix_words(ctx, repo, '2026-12-22-total', 'qa', 'abc', ['v1.4.7'], {}, 'plan.sh', False,
                                  branch='fix-qa/total')  # fmt: skip
        for option, value in (('--merge-config', config), ('--merge-attributes', attributes),
                              ('--branch', 'fix-qa/total')):  # fmt: skip
            self.assertEqual(words[words.index(option) + 1], value)
        del self.data['caller']['publication']['fix']
        self.save()
        ctx = self.context()
        self.assertIsNone(release_programs.down_program(ctx, repo, ['v1.4.7']))
        run(['git', '-C', repo, 'config', '--unset', 'merge.aiwp-index.driver'])
        self.assertEqual(release_programs.fix_merge_config(ctx, repo), (None, None))
        self.assertNotIn(
            '--branch', fix_publication.fix_words(ctx, repo, '2026-12-22-total', 'qa', 'abc', [], {}, 'p', False)
        )
        self.assertNotIn('--hold-down', fix_publication.fix_words(ctx, repo, 'w', 'qa', 'abc', [], {}, 'p', False))
        self.assertIn(
            '--hold-down', fix_publication.fix_words(ctx, repo, 'w', 'qa', 'abc', [], {}, 'p', False, hold=True)
        )

    def test_the_lines_of_a_way_down(self):
        """What the way down reads of publication: the step a conflict stopped (its sha from the merge line), the steps
        the remote waits for; the slug of a production's close; where the analysis package goes."""
        sha = 'ab' * 20
        lines = ['fix qa: 0123456789ab, v1.4.8-rc.1',
                 'pending: developer cannot take qa (abababababab) without a person: conflict in a.txt, b/c.md',
                 'next: resolve the merge in a worktree of your choice, then prove it and bring it down:',
                 '  git -C /r worktree add --detach /t 0123456789abcdef0123456789abcdef01234567',
                 f'  git -C /t merge {sha}  # resolve, then commit']  # fmt: skip
        self.assertEqual(down_paths.conflict_in(lines, '/nowhere'), ('developer', 'qa', sha, ['a.txt', 'b/c.md']))
        self.assertIsNone(down_paths.conflict_in(lines[:1], '/nowhere'))
        self.assertEqual(down_paths.WAITING.match('pending: main holds 1 commit qa lacks').groups(), ('main', 'qa'))
        self.assertEqual(down_paths.WAITING.match('pending: qa holds 3 commits developer lacks').groups(),
                         ('qa', 'developer'))  # fmt: skip
        self.assertIsNone(down_paths.WAITING.match('pending: developer cannot take qa (ab) without a person: x'))
        self.assertEqual(down_paths.close_slug({'tags': 'vm1.4.0 v2.10.1'}), 'close-1-4-0')
        self.assertEqual(down_paths.close_slug({}), 'close-0-0-0')
        self.assertTrue(down_paths.DOWN_BRANCH.match('fix-main-0123456789ab/close-1-4-0'))
        self.assertFalse(down_paths.DOWN_BRANCH.match('fix-main/total'))
        self.assertTrue(down_paths.PATH_WORK.match('2026-12-22-total-to-developer'))
        self.assertFalse(down_paths.PATH_WORK.match('2026-12-22-total'))
        ctx = self.context()
        beside = os.path.join(os.path.dirname(os.path.normpath(ctx.profile.works)), 'way-down', 'w')
        src = os.path.join(self.root, 'projects', 'acme', 'billing-api')
        key = os.path.basename(release_context.lock_folder(ctx.profile, src))
        ctx.by = 'program'
        self.assertEqual(down_paths.package_folder(ctx, 'w', 'qa', src), os.path.join(beside, key, 'qa'))
        ctx.by = 'session'
        self.assertEqual(down_paths.package_folder(ctx, 'w', 'qa', src), os.path.join(beside, 'qa'))

    def test_only_a_clone_of_a_way_down_is_a_path(self):
        """I-952: of the entries status gives for the works of a way down, only the clone open made on the branch of a
        way down is a path (the way down, its proof and its publication take no other); a release path (no branch)
        and a clone of another branch are none. A folder open did not make is no entry at all: status --json says it
        on stderr ("not a work branch path")."""
        ctx = self.context()
        lower = '2026-12-22-total-to-developer'
        made = {'path': f'/w/{lower}/billing-api', 'branch': 'fix-qa-0123456789ab/total', 'base': 'developer'}
        other = {'path': f'/w/{lower}/billing-web', 'branch': 'feat/total', 'base': 'developer'}
        release_path = {'path': f'/w/{lower}/shop-web', 'branch': None, 'release': True}
        works = {lower: [release_path, other, made], '2026-12-22-total-to-qa': [other]}
        with mock.patch.object(down_paths, 'status_of', lambda _ctx, work: works.get(work, [])):
            self.assertEqual(down_paths.way_down_paths(ctx, '2026-12-22-total'), [('developer', made)])
            self.assertEqual(down_paths.way_down_paths(ctx, '2026-12-22-total', {'path': '/p/billing-web'}), [])
            self.assertEqual(down_paths.path_entry(ctx, lower), made)
            self.assertEqual(down_paths.path_entry(ctx, f'{lower}/billing-api'), made)
            for name in ('billing-web', 'shop-web', 'missing'):
                self.assertIsNone(down_paths.path_entry(ctx, f'{lower}/{name}'))
            self.assertIsNone(down_paths.path_entry(ctx, '2026-12-22-total-to-qa'))
            self.assertIsNone(down_paths.path_entry(ctx, '2026-12-22-total'))

    def test_the_changelog_driver(self):
        """The driver writes into ours the changelog of ours with the sections of theirs it lacks, by the product's
        down-changelog; its usage errors exit 2, a file it cannot read 1."""
        bugfix = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(COMMAND))), 'workspace', 'scripts',
                              'flow-bugfix.py')  # fmt: skip
        head = '# Changelog\n\n## [Unreleased]\n\n'
        self.write('ours.md', head + '## [1.4.7-rc.2] - 2026-12-20\n\n### Added\n\n- the rc.\n')
        self.write('theirs.md', head + '## [1.4.7] - 2026-12-21\n\n### Fixed\n\n- the fix.\n')
        self.write('base.md', head)
        driver = [sys.executable, '-I', '-B', os.path.join(COMMAND, 'lib', 'down_version.py'), 'driver', '--bugfix',
                  bugfix]  # fmt: skip
        files = [os.path.join(self.top, name) for name in ('base.md', 'ours.md', 'theirs.md')]
        done = run([*driver, *files, 'CHANGELOG.md'])
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(files[1], encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('## [1.4.7] - 2026-12-21', text)
        self.assertIn('## [1.4.7-rc.2] - 2026-12-20', text)
        self.assertEqual(run([*driver, files[0]]).returncode, 2)
        self.assertEqual(run([*driver, files[0], os.path.join(self.top, 'none'), files[2]]).returncode, 1)
        down = driver[:4] + ['down', '--bugfix', bugfix]
        self.assertEqual(run(down).returncode, 2)
        self.assertEqual(run([*down, '--date', 'd', '--repo', 'r', '--branch', 'b', '--commit', 'c', '--fix', 'v1',
                              '--series', 'v']).returncode, 2)  # fmt: skip

    def test_the_migration_record_of_a_fix_at_its_open(self):
        """aiwp-migration.sh after-open, the records in the fix path: the product's writer creates the entry and the
        guide of the fix from its record's start, committed alone in the path ("chore(migration): create <work>");
        opened again, nothing new; a path on another branch, nothing; at its version, with no mode that sends a step to
        a path, the status done (each step merged, its way down in the fix's one push, O-6) left for the version
        commit; once published, nothing more in the path."""
        scripts = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(COMMAND))), 'workspace', 'scripts')
        path, branch, work = os.path.join(self.top, 'fix', 'repo'), 'fix-qa/total', '2026-12-22-total'
        os.makedirs(path)
        for words in (['init', '-q', '-b', branch], ['config', 'user.email', 'a@example.com'],
                      ['config', 'user.name', 'a'], ['commit', '-q', '--allow-empty', '-m', 'start']):  # fmt: skip
            run(['git', '-C', path, *words])
        start = run(['git', '-C', path, 'rev-parse', 'HEAD']).stdout.strip()
        run(['git', '-C', path, 'config', f'branch.{branch}.start', start])
        program = ['bash', os.path.join(COMMAND, 'aiwp-migration.sh'), '--root', self.top, '--library',
                   os.path.join(scripts, 'lib', 'flow-migration.sh'), '--writer',
                   os.path.join(scripts, 'flow-migration.py'), '--dir', 'migration', '--agent-env', 'CLAUDECODE',
                   '--in-path', '--flat', 'after-open', work, path,
                   branch]  # fmt: skip
        env = {key: value for key, value in os.environ.items() if key != 'CLAUDECODE'}
        done = run(program, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f'chore(migration): create {work}', done.stdout)
        log = run(['git', '-C', path, 'log', '-1', '--format=%s', '--name-only']).stdout.split()
        self.assertEqual(log[:2], ['chore(migration):', 'create'])
        self.assertIn('migration/index.json', log)
        self.assertIn(f'migration/{work}.md', log)
        done = run(program, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(run(['git', '-C', path, 'rev-list', '--count', 'HEAD']).stdout.strip(), '2')
        other = program[:-1] + ['feat/total']
        self.assertEqual(run(other, env=env).stdout, '')
        version = [word if word != 'after-open' else 'version' for word in program]
        done = run(version, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(run(['git', '-C', path, 'status', '--porcelain']).stdout, ' M migration/index.json\n')
        with open(os.path.join(path, 'migration', 'index.json'), encoding='utf-8') as handle:
            self.assertEqual(json.load(handle)['fixes'][work]['status'], 'done')
        published = [word if word != 'after-open' else 'published' for word in program]
        self.assertEqual(run(published, env=env).stdout, '')

    def test_the_agent_of_a_migration_record_is_the_variable_the_profile_names(self):
        """The commit of the records ends with the agent's line when the variable --agent-env names is set, whatever
        other variable is: CLAUDECODE set and SAMPLE_AGENT not, no line; SAMPLE_AGENT set, the line."""
        scripts = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(COMMAND))), 'workspace', 'scripts')
        clean = {key: value for key, value in os.environ.items() if key not in ('CLAUDECODE', 'SAMPLE_AGENT')}
        bodies = []
        for name, env in (('one', {'CLAUDECODE': '1'}), ('two', {'SAMPLE_AGENT': '1'})):
            path, branch = os.path.join(self.top, name, 'repo'), 'fix-qa/total'
            os.makedirs(path)
            for words in (['init', '-q', '-b', branch], ['config', 'user.email', 'a@example.com'],
                          ['config', 'user.name', 'a'], ['commit', '-q', '--allow-empty', '-m', 'start']):  # fmt: skip
                run(['git', '-C', path, *words])
            start = run(['git', '-C', path, 'rev-parse', 'HEAD']).stdout.strip()
            run(['git', '-C', path, 'config', f'branch.{branch}.start', start])
            done = run(['bash', os.path.join(COMMAND, 'aiwp-migration.sh'), '--root', self.top, '--library',
                        os.path.join(scripts, 'lib', 'flow-migration.sh'), '--writer',
                        os.path.join(scripts, 'flow-migration.py'), '--dir', 'migration', '--agent-env', 'SAMPLE_AGENT',
                        '--in-path', '--flat', 'after-open', '2026-12-22-total', path, branch],
                       env={**clean, **env}, cwd=os.path.join(self.top, 'elsewhere'))  # fmt: skip
            self.assertEqual(done.returncode, 0, done.stderr)
            bodies.append(run(['git', '-C', path, 'log', '-1', '--format=%B']).stdout)
        self.assertNotIn('[#automatic-agent-commit]', bodies[0])
        self.assertIn('[#automatic-agent-commit]', bodies[1])


class FixRecords(Lab):
    """G-125: the way down an adoption leaves pending, recorded as a published fix with no path, and taken down by
    bugfix down <work> as any published fix whose path closed."""

    def setUp(self):
        """The Lab's profile with a publication of its own, and the publication component beside the workbranch
        stand-in (its log command writes the pushed step)."""
        super().setUp()
        self.data['caller']['publication'] = json.loads(json.dumps(PUBLICATION))
        self.save()
        parts = os.path.join(self.top, 'parts', 'publication')
        shutil.copytree(PUBLICATION_COMPONENT, parts, ignore=PUBLICATION_LEFT_OUT)
        self.locks = os.path.join(self.root, '.work', 'merges')

    def context(self):
        """A release Context of the Lab's profile, holding its locks."""
        ctx = release.Context(caller.Profile(self.profile), '', False, True)
        self.addCleanup(ctx.close)
        return ctx

    def test_the_record_of_a_fix_with_no_path(self):
        """The record in the format of today: one line, path, branch and target; an earlier adoption of the same
        repository reused, never written twice; a name taken gets -2; a record with no target refused; read alone by
        its program."""
        made = fix_record.record(self.locks, 'projects/billing-api', 'billing-api', 'qa', '2026-12-27')
        self.assertEqual(made, ('2026-12-27-adopt-billing-api', 'fix-qa/adoption', 'qa'))
        with open(os.path.join(self.locks, '.fixes', made[0]), encoding='utf-8') as handle:
            self.assertEqual(handle.read(), 'projects/billing-api\tfix-qa/adoption\tqa\n')
        self.assertEqual(fix_record.record(self.locks, 'projects/billing-api', 'billing-api', 'main', '2026-12-28'),
                         made)  # fmt: skip
        other = fix_record.record(self.locks, 'projects/Billing_API', 'Billing_API', 'main', '2026-12-27')
        self.assertEqual(other, ('2026-12-27-adopt-billing-api-2', 'fix-main/adoption', 'main'))
        self.assertEqual(fix_record.read(self.locks, made[0]), ('projects/billing-api', 'fix-qa/adoption', 'qa'))
        self.assertIsNone(fix_record.read(self.locks, '2026-12-27-other'))
        self.assertEqual(fix_record.slug('acme--billing-web'), 'acme-billing-web')
        self.write('root/.work/merges/.fixes/2026-01-01-adopt-x', 'projects/x\tfix-qa/adoption\tdeveloper\n')
        with self.assertRaises(fix_record.Refused) as raised:
            fix_record.record(self.locks, 'projects/x', 'x', 'qa', label='.work/merges/.fixes')
        self.assertEqual(str(raised.exception), 'the record .work/merges/.fixes/2026-01-01-adopt-x names no target '
                         '(main or qa): tell the human')  # fmt: skip
        program = os.path.join(COMMAND, 'lib', 'fix_record.py')
        done = run([sys.executable, '-I', program, self.locks, 'read', made[0]])
        self.assertEqual((done.returncode, done.stdout), (0, 'projects/billing-api\nfix-qa/adoption\nqa\n'))
        self.assertEqual(run([sys.executable, '-I', program, self.locks, 'read', 'none']).returncode, 1)
        self.assertEqual(run([sys.executable, '-I', program, self.locks]).returncode, 2)

    def test_an_adoption_records_its_way_down_once(self):
        """adoption_down: the record, what the fix decided (its commit and tag) and the pushed step of its log, written
        once however many times the adoption runs; the record is then the fix of its work, with no path."""
        ctx, sha = self.context(), 'a' * 40
        src = self.folder('projects/billing-api')
        for _time in range(2):
            work = adoption.adoption_down(ctx, src, 'qa', sha, 'v1.0.1')
        self.assertRegex(work, r'^\d{4}-\d{2}-\d{2}-adopt-billing-api$')
        self.assertEqual(os.listdir(os.path.join(self.locks, '.fixes')), [work])
        state = fix_work.fix_state(ctx, src, work)
        self.assertEqual((state['commit'], state['tag'], state['branch'], state['target']),
                         (sha, 'v1.0.1', 'fix-qa/adoption', 'qa'))  # fmt: skip
        pushed = [
            item for item in release_log.read_log(fix_work.fix_log(ctx, src, work)) if item.get('step') == 'pushed'
        ]
        self.assertEqual([(item['run'], item['sha'], item['branch'], item['target'], item['repo']) for item in pushed],
                         [('fix qa', sha, 'fix-qa/adoption', 'qa', src)])  # fmt: skip
        branch, target, repos = fix_work.fix_paths(ctx, work)
        self.assertEqual((branch, target, [found for _item, found in repos]), ('fix-qa/adoption', 'qa', [src]))
        self.assertEqual(repos[0][0]['path'], os.path.join(self.root, 'works', work, 'billing-api'))
        self.assertTrue(repos[0][0]['record'])
        self.assertEqual(fix_work.fix_tags(ctx, src, work), ['v1.0.1'])
        os.unlink(fix_work.fix_log(ctx, src, work))
        self.assertIsNone(fix_work.recorded_fix(ctx, work))

    def test_a_work_with_no_path_and_no_published_record_is_refused(self):
        """A work with no path that no record names, or whose record is not published, keeps today's refusal."""
        ctx = self.context()
        fix_record.record(self.locks, 'projects/billing-api', 'billing-api', 'qa', '2026-12-27')
        for work in ('2026-12-27-none', '2026-12-27-adopt-billing-api'):
            with redirect_stdout(io.StringIO()), mock.patch('sys.stderr', new_callable=io.StringIO) as err:
                with self.assertRaises(release_basics.Exit) as raised:
                    fix_work.fix_paths(ctx, work)
            self.assertEqual(raised.exception.code, 1)
            self.assertIn(f'no fix in {work}: open it first', err.getvalue())

    def test_the_adoption_says_the_fix_it_recorded(self):
        """qa <repo> --create with a way down left pending: the fix recorded after the publication, said with the
        command that takes it down; none left, nothing recorded."""
        self.data['caller']['publication']['adopt'] = ['python3', 'adopt.py']
        self.save()
        ctx, sha = self.context(), 'b' * 40
        src = self.folder('projects/billing-api')
        for down, recorded in ((f'qa\t{sha}\tv1.0.1', True), ('-\t-\t-', False)):
            tsv = f'present\t{"c" * 40}\tpresent\t-\t{down}\t{"d" * 40}\t{"e" * 40}\twhy\n'
            with (
                mock.patch.object(adoption, 'git', return_value=mock.Mock(returncode=0, stdout='', stderr='')),
                mock.patch.object(release_context, 'git', return_value=mock.Mock(returncode=0, stdout='', stderr='')),
                mock.patch.object(adoption, 'captured', return_value=(0, tsv, '')),
                mock.patch.object(adoption, 'shows', return_value=0),
                mock.patch.object(adoption, 'adoption_down', return_value='2026-12-27-adopt-billing-api') as record,
                redirect_stdout(io.StringIO()) as out,
            ):
                self.assertEqual(adoption.adopt(ctx, [], ['billing-api', '--create']), 0)
            self.assertEqual(record.call_args_list, [mock.call(ctx, src, 'qa', sha, 'v1.0.1')] if recorded else [])
            said = out.getvalue().splitlines()
            self.assertEqual(said[-1], 'adoption done: projects/billing-api')
            line = ("way down pending: recorded as the fix 2026-12-27-adopt-billing-api: under the person's /bugfix "
                    '--merge 2026-12-27-adopt-billing-api, aiwp-cmds.sh bugfix down 2026-12-27-adopt-billing-api takes '
                    'it down (aiwp-cmds.sh bugfix --help)')  # fmt: skip
            self.assertEqual(line in said, recorded)

    def test_a_record_is_taken_down_as_a_published_fix(self):
        """bugfix down <work> of a record: the order, the lock, the fetch, then the rest of its way down, as for a
        published fix whose path closed; at its end no work to close, the order spent once; no migration point and no
        down program for a fix with no path or no tag."""
        self.data['caller']['words'] = {'migration': ['python3', '{root}/bin/echo.py']}
        self.data['caller']['publication']['fix'] = {'down': ['python3', 'down.py', 'down']}
        self.save()
        ctx, sha = self.context(), 'a' * 40
        src = os.path.realpath(self.folder('projects/billing-api'))
        work = adoption.adoption_down(ctx, src, 'qa', sha, '')
        with (
            mock.patch.object(ctx, 'orders') as orders,
            mock.patch.object(fix_publish, 'fetch'),
            mock.patch.object(fix_publish, 'fix_unpublished', return_value=False),
            mock.patch.object(fix_publish, 'way_down_rest', return_value=0) as rest,
        ):
            self.assertEqual(fix_publish.bugfix_down(ctx, [], work), 0)
        self.assertEqual(orders.call_args_list[-1], mock.call('bugfix', 'merge', work))
        self.assertEqual(rest.call_args.args[1:4], (work, 'fix-qa/adoption', 'qa'))
        repos = rest.call_args.args[4]
        with mock.patch.object(fix_migration, 'captured') as asked:
            self.assertIsNone(fix_migration.migration_point(ctx, 'mode', work, repos, 'fix-qa/adoption'))
        asked.assert_not_called()
        self.assertIsNone(release_programs.down_program(ctx, src, fix_work.fix_tags(ctx, src, work)))
        self.assertIsNotNone(release_programs.down_program(ctx, src, ['v1.0.1']))
        with (
            mock.patch.object(release.order_bridge, 'spent') as spent,
            mock.patch.object(down_steps, 'way_down_paths', return_value=[]),
            mock.patch.object(down_steps, 'captured') as asked,
            mock.patch.object(down_steps, 'fix_closing', return_value=False) as closing,
            redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(down_steps.fix_done(ctx, work, 'fix-qa/adoption', repos, 'qa'), 0)
        closing.assert_called_once_with(ctx, work, repos, 'qa')
        asked.assert_not_called()
        self.assertEqual(out.getvalue(), 'fix done: fix-qa/adoption\n')
        spent.assert_called_once_with(ctx.profile, 'bugfix', 'merge', work)


if __name__ == '__main__':
    unittest.main()

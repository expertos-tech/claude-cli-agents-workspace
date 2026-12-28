"""Tests of the command line, workbranch/workbranch.py, run by its path as a caller runs it, on throwaway repositories
with a bare origin and a profile written for each test (entry_support.py). The index commands: index status, index
next, eligible and status fetching a data root of its own first, and the step records (index set --step, set steps=,
steps-reset). Invented data only (billing-api)."""

import json
import os

import helpers
from entry_support import EntryCase, stays_line
from helpers import git


class IndexStatusTest(EntryCase):
    """index status: the works that link a request (through the profile's session_names program) and the language of
    the profile's settings file reach the index program; the other index commands pass through unchanged."""

    def setUp(self):
        """A work sample linking request:sample, a work free linking none, a settings file in pt-BR, and an index
        program that records its argv (index_args.json) and its exit 0."""
        super().setUp()
        self.started('sample')
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.ok('open', 'feat/free')
        with open(os.path.join(self.base, 'settings.json'), 'w', encoding='utf-8') as handle:
            json.dump({'language': 'pt-BR'}, handle)
        self.argv_file = os.path.join(self.base, 'index_args.json')
        self.recorder = os.path.join(self.base, 'index_recorder.py')
        with open(self.recorder, 'w', encoding='utf-8') as handle:
            handle.write(f'import json, sys\njson.dump(sys.argv[1:], open({self.argv_file!r}, "w"))\n')

    def profile_with(self, name='status.json', session_names=None, language=True, **changes):
        """A profile whose index program is the recorder, with session_names when given and the language settings."""
        programs = {'git_flow': helpers.GIT_FLOW, 'index_py': self.recorder}
        programs.update({'session_names': session_names} if session_names else {})
        language = {'from': '../settings.json', 'to': '.claude/settings.local.json'} if language else None
        return self.write_profile(name, programs=programs, language=language, **changes)

    def index_argv(self, *args, profile):
        """Runs index with args; returns the argv the index program got."""
        self.ok('index', *args, profile=profile)
        with open(self.argv_file, encoding='utf-8') as handle:
            return json.load(handle)

    def value_of(self, argv, option):
        """The value after option in argv, or None."""
        return argv[argv.index(option) + 1] if option in argv else None

    def test_status_gets_the_works_and_the_language(self):
        """index status: --works with the one work linking a request and its clones, --language pt-BR, the
        profile's index_args before the command; with --works or --language given, each is left alone."""
        profile = self.profile_with(index_args=['--group', 'acme'])
        argv = self.index_argv('status', profile=profile)
        self.assertEqual(argv[argv.index('--group') : argv.index('status')], ['--group', 'acme'])
        works = [{'work': 'sample', 'request': 'request:sample', 'clones': [self.path_of('sample')]}]
        self.assertEqual(json.loads(self.value_of(argv, '--works')), works)
        self.assertEqual(self.value_of(argv, '--language'), 'pt-BR')
        argv = self.index_argv('--group', 'other', 'status', '--works', '{}', '--language', 'es', profile=profile)
        self.assertEqual((argv.count('--works'), argv.count('--language')), (1, 1))
        self.assertEqual((self.value_of(argv, '--works'), self.value_of(argv, '--language')), ('{}', 'es'))
        argv = self.index_argv('status', profile=self.profile_with('bare.json', language=False))
        self.assertNotIn('--language', argv)
        for other in (['show', 'request:sample'], ['next']):
            argv = self.index_argv(*other, profile=profile)
            self.assertEqual(argv[argv.index(other[0]) :], other)

    def test_session_names_program(self):
        """The works go through session_names (the JSON on its stdin); a program that fails, cannot start or prints
        no JSON leaves the plain JSON, with an attention line."""
        named = self.script('names.sh', 'python3 -c "import json,sys; print(json.dumps({w[\'work\']: w[\'request\'] '
                                        'for w in json.load(sys.stdin)}))"')  # fmt: skip
        argv = self.index_argv('status', profile=self.profile_with('named.json', session_names=named))
        self.assertEqual(json.loads(self.value_of(argv, '--works')), {'sample': 'request:sample'})
        plain = [{'work': 'sample', 'request': 'request:sample', 'clones': [self.path_of('sample')]}]
        failing = (
            self.script('fails.sh', 'cat >/dev/null; echo "{}"; exit 1'),
            self.script('words.sh', 'cat >/dev/null; echo not json'),
            os.path.join(self.base, 'none.sh'),
        )
        for program in failing:
            profile = self.profile_with('failing.json', session_names=program)
            code, out, err = self.wb('index', 'status', profile=profile)
            self.assertEqual(code, 0, out + err)
            self.assertIn('attention: session_names:', err)
            with open(self.argv_file, encoding='utf-8') as handle:
                argv = json.load(handle)
            self.assertEqual(json.loads(self.value_of(argv, '--works')), plain, program)

    def test_session_names_as_an_argv(self):
        """session_names given as a list: started with its own words, {profile} the profile's path, the works on its
        stdin."""
        named = self.script('names.sh', 'cat >/dev/null; python3 -c "import json,sys; print(json.dumps(sys.argv[1:]))" '
                                        '"$@"')  # fmt: skip
        profile = self.profile_with('argv.json', session_names=['bash', named, '--profile', '{profile}'])
        argv = self.index_argv('status', profile=profile)
        self.assertEqual(json.loads(self.value_of(argv, '--works')), ['--profile', profile])


class ViewFetchTest(EntryCase):
    """index next, eligible and status with a data root in a repository of its own (eligible here, which the stand-in
    has too): its remote fetched first, every branch into its tracking refs and no tag; one that cannot be fetched says
    so in one attention line and the index program runs on the refs as they are."""

    def setUp(self):
        """The data repository acme-data (the requests at its top) with its bare origin, and a profile naming it."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.own_profile = self.write_profile('own.json', data_root={'in': 'own', 'repository': '../acme-data',
                                                                     'path': '.', 'branch': 'developer',
                                                                     'remote': 'origin'})  # fmt: skip

    def test_view_fetch_takes_every_branch_and_no_tag(self):
        """A work branch and a tag pushed elsewhere: after index eligible the checkout knows the branch, not the tag,
        and nothing is said."""
        clone = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, clone)
        git(clone, 'switch', '-q', '-c', 'feat/elsewhere')
        self.commit(clone, 'notes.txt', 'a note\n')
        git(clone, 'tag', 'v0.0.1-test')
        git(clone, 'push', '-q', 'origin', 'feat/elsewhere', 'v0.0.1-test')
        code, out, err = self.wb('index', 'eligible', 'request:sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('attention', err)
        self.assertEqual(git(self.own, 'rev-parse', 'refs/remotes/origin/feat/elsewhere'),
                         git(clone, 'rev-parse', 'HEAD'))  # fmt: skip
        self.assertEqual(git(self.own, 'tag', '--list'), '')

    def test_view_fetch_of_an_own_data_root_says_when_it_fails(self):
        """The remote gone: one attention line, the index program run anyway on the refs as they are."""
        git(self.own, 'remote', 'set-url', 'origin', os.path.join(self.base, 'gone.git'))
        code, out, err = self.wb('index', 'eligible', 'request:sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertIn('attention: the remote of acme-data/ could not be fetched: the work in progress is read from its '
                      'refs as they are', err)  # fmt: skip
        self.assertEqual(err.count('attention'), 1)


class IndexStepsTest(EntryCase):
    """index set --step, set steps= and steps-reset: one transition commit each on a data root in a repository of its
    own, as any other index command elsewhere."""

    COMMANDS = (
        (('set', 'request:sample', '--step', 's2', 'status=doing', 'note=tax'),
         'chore(requests): step s2 of sample', '- status=doing\n- note=tax'),
        (('steps-reset', 'request:sample'), 'chore(requests): reset steps of sample', ''),
        (('set', 'request:sample', 'steps=[{"id": "s9", "status": "to-do"}]'),
         'chore(requests): steps of sample', ''),
    )  # fmt: skip

    def setUp(self):
        """The data repository acme-data on developer with its bare origin, sample in doing with the step s1 done and
        s2 to do, committed and pushed; a profile own.json naming it."""
        super().setUp()
        self.own, self.own_origin = self.repo('acme-data', permanents=('developer',))
        self.add_requests(self.own)
        self.index_in(self.own, 'move', 'request:sample', 'doing')
        self.index_in(self.own, 'set', 'request:sample',
                      'steps=[{"id": "s1", "status": "done"}, {"id": "s2", "status": "to-do"}]')  # fmt: skip
        git(self.own, 'add', '-A')
        git(self.own, 'commit', '-q', '-m', 'chore: the requests')
        git(self.own, 'push', '-q', 'origin', 'developer')
        self.data_root = {'in': 'own', 'repository': '../acme-data', 'path': '.', 'branch': 'developer',
                          'remote': 'origin'}  # fmt: skip
        self.own_profile = self.write_profile('own.json', data_root=self.data_root)

    def index_in(self, root, *args):
        """Runs the index program itself on a data root; asserts exit 0."""
        done = helpers.index(root, *args)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def state(self):
        """What a command that commits nothing leaves as it was: HEAD, origin's developer, the status and the index of
        the data repository."""
        with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
            index = handle.read()
        return (git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'),
                git(self.own, 'status', '--porcelain'), index)  # fmt: skip

    def test_each_is_one_commit_pushed(self):
        """Each command: one commit on the one before it with its title and body, only the index file in it, its shape
        ok, pushed, the index program's output printed; a file of another kind not committed stays, and so does the
        checkout, one attention line naming that file. Once it is gone, the checkout follows."""
        with open(os.path.join(self.own, 'notes.txt'), 'w', encoding='utf-8') as handle:
            handle.write('x\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        for words, title, body in self.COMMANDS:
            before = git(self.own_origin, 'rev-parse', 'developer')
            code, out, err = self.wb('index', *words, profile=self.own_profile)
            self.assertEqual(code, 0, out + err)
            sha = git(self.own_origin, 'rev-parse', 'developer')
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before, title)
            self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head, title)
            self.assertIn(stays_line(self.own, left='notes.txt'), err)
            self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'developer'), title)
            self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%b', 'developer'), body)
            self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer'),
                             'requests/index.json')  # fmt: skip
            self.assertIn(f'shape: ok {sha[:12]} (request:sample)', out)
            self.assertIn(f'{title}: {sha[:12]} pushed', out)
            self.assertEqual(git(self.own, 'status', '--porcelain'), '?? notes.txt')
            if words[0] == 'steps-reset':
                self.assertIn('reset: request:sample s1 done -> to-do', out)
        items = json.loads(git(self.own_origin, 'show', 'developer:requests/index.json'))['items']
        self.assertEqual(next(i for i in items if i['name'] == 'sample')['steps'], [{'id': 's9', 'status': 'to-do'}])
        os.remove(os.path.join(self.own, 'notes.txt'))
        self.ok('index', 'set', 'request:sample', '--step', 's9', 'status=doing', profile=self.own_profile)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_a_refused_shape_leaves_the_data_root_as_it_was(self):
        """An index program that also changes another item: the shape refuses each commit, HEAD and the disk as they
        were."""
        wrapper = os.path.join(self.base, 'index_wrapper.py')
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write(
                'import subprocess, sys\n'
                f'run = [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}]\n'
                'words = sys.argv[1:]\n'
                'code = subprocess.run([*run, *words], check=False).returncode\n'
                'at = [i for i, word in enumerate(words) if word in ("set", "steps-reset")]\n'
                'if code == 0 and at:\n'
                '    subprocess.run([*run, *words[:at[0]], "set", "request:other", "note=touched"], check=True)\n'
                'sys.exit(code)\n'
            )
        profile = self.write_profile('wrapped.json', data_root=self.data_root,
                                     programs={'git_flow': helpers.GIT_FLOW, 'index_py': wrapper})  # fmt: skip
        before = self.state()
        for words, title, _ in self.COMMANDS:
            code, out, err = self.wb('index', *words, profile=profile)
            self.assertEqual(code, 1, out + err)
            self.assertIn(f'the commit is not only {title}: nothing was committed or pushed', err)
            self.assertIn('changed other items: request:other', err)
            self.assertEqual(self.state(), before, title)

    def test_dry_run_changes_nothing(self):
        """--dry-run: the commit each would make is said, nothing changed; the index program's own --dry-run is given
        to it as before, with no commit said."""
        before = self.state()
        for words, title, _ in self.COMMANDS:
            out = self.ok('index', *words, profile=self.own_profile, dry_run=True)
            self.assertIn('dry-run: would run ', out)
            self.assertIn(f'dry-run: would commit {title} on origin/developer', out)
            self.assertEqual(self.state(), before, title)

    def test_the_remote_moved_meanwhile(self):
        """origin's developer moved once during the push: fetched and made again once, on top of it."""
        other = os.path.join(self.base, 'other')
        git(self.base, 'clone', '-q', '-b', 'developer', self.own_origin, other)
        flag = os.path.join(self.base, 'moved.flag')
        move = self.script('move.sh', f'[ -e "{flag}" ] && exit 0\ntouch "{flag}"\n'
                                      f'git -C "{other}" pull -q --ff-only origin developer\n'
                                      f'git -C "{other}" commit -q --allow-empty -m "moved elsewhere"\n'
                                      f'git -C "{other}" push -q origin HEAD:refs/heads/developer')  # fmt: skip
        profile = self.write_profile('points.json', data_root=self.data_root, test_points={'before_push': f'"{move}"'})
        for words, title, _ in self.COMMANDS:
            if os.path.exists(flag):
                os.remove(flag)
            code, out, err = self.wb('index', *words, profile=profile)
            self.assertEqual(code, 0, out + err)
            self.assertIn('origin/developer moved during the push: developer fast-forwarded to it', err)
            self.assertEqual(git(self.own_origin, 'log', '-2', '--format=%s', 'developer').splitlines(),
                             [title, 'moved elsewhere'])  # fmt: skip
            self.assertEqual(out.count(f'{title}: '), 1)

    def items(self, commit=None):
        """{name: item} of the index of the data repository at a commit, or on disk."""
        if commit:
            text = git(self.own, 'show', f'{commit}:requests/index.json')
        else:
            with open(os.path.join(self.own, 'requests', 'index.json'), encoding='utf-8') as handle:
                text = handle.read()
        return {item['name']: item for item in json.loads(text)['items']}

    def test_another_change_waiting_stays_on_top(self):
        """The entry of other changed on disk and staged, not committed: each command makes one commit of the entry of
        sample alone, pushed from the temporary clone; the checkout stays where it was, HEAD, files and status, one
        attention line naming the index. The same command again: no commit."""
        self.index_in(self.own, 'set', 'request:other', 'note=mine')
        git(self.own, 'add', 'requests/index.json')
        here = (git(self.own, 'rev-parse', 'HEAD'), self.items(), git(self.own, 'status', '--porcelain'))
        for words, title, _ in self.COMMANDS:
            before = git(self.own_origin, 'rev-parse', 'developer')
            was = self.items('origin/developer')
            code, out, err = self.wb('index', *words, profile=self.own_profile)
            self.assertEqual(code, 0, out + err)
            self.assertIn(f'{title}: ', out)
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before, title)
            self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer'),
                             'requests/index.json')  # fmt: skip
            now = self.items('origin/developer')
            self.assertNotEqual(now['sample'], was['sample'], title)
            self.assertEqual(now['other'], was['other'], title)
            self.assertNotIn('note', now['other'], title)
            self.assertIn(stays_line(self.own, left='requests/index.json'), err)
            self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), self.items(), git(self.own, 'status', '--porcelain')),
                             here, title)  # fmt: skip
            again = git(self.own_origin, 'rev-parse', 'developer')
            self.assertIn(f'nothing changed: no commit {title}', self.ok('index', *words, profile=self.own_profile))
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), again, title)

    def test_a_change_of_the_same_entry(self):
        """The entry of sample itself changed on disk, its steps too: the record made from HEAD and pushed, without
        that change; the checkout stays where it was, its disk as it was, an attention line naming the index."""
        self.index_in(self.own, 'set', 'request:sample', 'note=mine')
        self.index_in(self.own, 'set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}]')
        mine, head = self.items(), git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('index', 'set', 'request:sample', '--step', 's2', 'status=done',
                                 profile=self.own_profile)  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertIn(f'chore(requests): step s2 of sample: {git(self.own_origin, "rev-parse", "developer")[:12]} '
                      'pushed', out)  # fmt: skip
        pushed = self.items('origin/developer')['sample']
        self.assertEqual([step['status'] for step in pushed['steps']], ['done', 'done'])
        self.assertNotIn('note', pushed)
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), self.items()), (head, mine))
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)

    def test_the_remote_away_then_back(self):
        """origin cannot be reached: refused, nothing committed, the disk as it was; reached again, the same command
        makes its one commit, pushed, the checkout staying where it was with the change waiting."""
        self.index_in(self.own, 'set', 'request:other', 'note=mine')
        before = self.state()
        os.rename(self.own_origin, f'{self.own_origin}.away')
        words, title, _ = self.COMMANDS[0]
        code, out, err = self.wb('index', *words, profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('could not fetch origin/developer of', err)
        self.assertIn('nothing was changed', err)
        os.rename(f'{self.own_origin}.away', self.own_origin)
        self.assertEqual(self.state(), before)
        out = self.ok('index', *words, profile=self.own_profile)
        self.assertIn(f'{title}: ', out)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before[0])
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), before[0])
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')

    def test_head_moved_meanwhile(self):
        """No remote, developer moved right before the commit: once, made again on top of it; every time, refused, no
        commit of the command, the disk as it was."""
        flag = os.path.join(self.base, 'moved.flag')
        commit = f'git -C "{self.own}" commit -q --allow-empty -m "moved here"'
        for name, line, code in (('once', f'[ -e "{flag}" ] && exit 0\ntouch "{flag}"\n{commit}', 0),
                                 ('always', commit, 1)):  # fmt: skip
            words, title, _ = self.COMMANDS[0 if code == 0 else 1]
            script = self.script(f'{name}.sh', line)
            profile = self.write_profile(f'{name}.json', data_root={**self.data_root, 'remote': None},
                                         test_points={'before_commit': f'"{script}"'})  # fmt: skip
            disk = self.items()
            found, out, err = self.wb('index', *words, profile=profile)
            self.assertEqual(found, code, out + err)
            self.assertIn('developer moved during this operation: checking and committing again, once', err)
            titles = git(self.own, 'log', '-2', '--format=%s').splitlines()
            self.assertEqual(titles, [title, 'moved here'] if code == 0 else ['moved here', 'moved here'])
            if code:
                self.assertIn(f'{title}: nothing was committed or pushed', err)
                self.assertEqual(self.items(), disk)
            self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_a_bare_name_is_a_request(self):
        """A bare <name>, for each command: the commit of request:<name>."""
        for words, title, _ in self.COMMANDS:
            self.ok('index', words[0], 'sample', *words[2:], profile=self.own_profile)
            self.assertEqual(git(self.own_origin, 'log', '-1', '--format=%s', 'developer'), title)

    def test_a_request_not_committed_yet(self):
        """A request on disk alone: a step of it changes there, nothing committed, one attention line."""
        with open(os.path.join(self.own, 'requests', 'to-do', 'late.md'), 'w', encoding='utf-8') as handle:
            handle.write('# late of billing-api\n')
        self.index_in(self.own, 'add', 'request', 'late', 'ready=true')
        self.index_in(self.own, 'set', 'request:late', 'steps=[{"id": "s1", "status": "to-do"}]')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('index', 'set', 'request:late', '--step', 's1', 'status=doing',
                                 profile=self.own_profile)  # fmt: skip
        self.assertEqual(code, 0, out + err)
        self.assertIn('attention: request:late is not committed yet', err)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.items()['late']['steps'], [{'id': 's1', 'status': 'doing'}])

    FILE = os.path.join('requests', 'doing', 'sample.md')
    NEW_STEPS = ('index', 'set', 'request:sample',
                 'steps=[{"id": "s1", "status": "done"}, {"id": "s3", "status": "to-do"}]')  # fmt: skip
    NEW_FILE = '# sample of billing-api\n\n### s1: total\n\n### s3: tax\n'

    def write_file(self, text):
        """Writes the file of sample, in doing, not committed."""
        with open(os.path.join(self.own, self.FILE), 'w', encoding='utf-8') as handle:
            handle.write(text)

    def with_headings(self):
        """A profile whose index program refuses, as the caller's own does, set steps= whose ids are not the headings
        "### <id>:" of the request's file; the file of sample with the headings s1 and s2 committed and pushed."""
        wrapper = os.path.join(self.base, 'index_headings.py')
        with open(wrapper, 'w', encoding='utf-8') as handle:
            handle.write(
                'import json, os, re, subprocess, sys\n'
                f'run = [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}]\n'
                'words = sys.argv[1:]\n'
                'given = [word for word in words if word.startswith("steps=")]\n'
                'if given:\n'
                '    root, spec = words[words.index("--root") + 1], words[words.index("set") + 1]\n'
                '    show = subprocess.run([*run, "--root", root, "show", spec, "--json"], capture_output=True)\n'
                '    path = json.loads(show.stdout)["item"]["path"].split("/")[1:]\n'
                '    with open(os.path.join(root, *path), encoding="utf-8") as handle:\n'
                '        found = re.findall("^### ([^:]+):", handle.read(), re.M)\n'
                '    if found != [step["id"] for step in json.loads(given[0][6:])]:\n'
                '        sys.exit("refused: the steps are not the headings of the file")\n'
                'sys.exit(subprocess.run([*run, *words], check=False).returncode)\n'
            )
        self.write_file('# sample of billing-api\n\n### s1: total\n\n### s2: rate\n')
        git(self.own, 'commit', '-q', '-a', '-m', 'docs: the steps of sample')
        git(self.own, 'push', '-q', 'origin', 'developer')
        return self.write_profile('headings.json', data_root=self.data_root,
                                  programs={'git_flow': helpers.GIT_FLOW, 'index_py': wrapper})  # fmt: skip

    def file_on_disk(self):
        """The text of the file of sample on disk."""
        with open(os.path.join(self.own, self.FILE), encoding='utf-8') as handle:
            return handle.read()

    def test_the_steps_set_with_the_file(self):
        """The headings of the file of sample edited on disk, other changed too: one commit holds the file and the
        entry of sample alone, pushed; the checkout stays where it was, with both changes. The same again: no commit.
        The file unchanged: the index alone."""
        profile = self.with_headings()
        self.index_in(self.own, 'set', 'request:other', 'note=mine')
        self.write_file(self.NEW_FILE)
        before, disk = git(self.own, 'rev-parse', 'HEAD'), self.items()
        code, out, err = self.wb(*self.NEW_STEPS, profile=profile)
        self.assertEqual(code, 0, out + err)
        sha = git(self.own_origin, 'rev-parse', 'developer')
        self.assertIn(f'chore(requests): steps of sample: {sha[:12]} pushed', out)
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer').splitlines(),
                         ['requests/doing/sample.md', 'requests/index.json'])  # fmt: skip
        self.assertEqual(git(self.own_origin, 'show', f'developer:{self.FILE}'), self.NEW_FILE.strip())
        now = self.items('origin/developer')
        self.assertEqual([step['id'] for step in now['sample']['steps']], ['s1', 's3'])
        self.assertNotIn('note', now['other'])
        self.assertEqual((git(self.own, 'rev-parse', 'HEAD'), self.items(), self.file_on_disk()),
                         (before, disk, self.NEW_FILE))  # fmt: skip
        self.assertIn(stays_line(self.own, left='requests/index.json'), err)
        self.assertIn('nothing changed: no commit', self.ok(*self.NEW_STEPS, profile=profile))
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), sha)
        steps_done = 'steps=[{"id": "s1", "status": "done"}, {"id": "s3", "status": "done"}]'
        self.ok('index', 'set', 'sample', steps_done, profile=profile)
        self.assertEqual(git(self.own_origin, 'show', '--name-only', '--format=', 'developer'), 'requests/index.json')

    def test_the_steps_set_refused_keep_the_edit(self):
        """A secret in the file, a scan that cannot run and steps that are not its headings: exit 1, nothing
        committed, the index as it was, the edit kept on disk."""
        secret = self.script('secret.sh', 'echo "sample.md: a key"; exit 1')
        self.with_headings()
        self.write_file(self.NEW_FILE)
        before = self.state()
        wrong = ('index', 'set', 'request:sample', 'steps=[{"id": "s1", "status": "done"}]')
        programs = {'git_flow': helpers.GIT_FLOW, 'index_py': os.path.join(self.base, 'index_headings.py')}
        for words, scanner, said in (
            (self.NEW_STEPS, [secret], 'sample.md holds a secret (the scan above); nothing changed'),
            (self.NEW_STEPS, None, 'sample.md did not run (no scanner command was given)'),
            (wrong, [self.scan], 'refused: the steps are not the headings of the file'),
        ):
            given = self.write_profile('given.json', data_root=self.data_root, programs=programs, scanner=scanner)
            code, out, err = self.wb(*words, profile=given)
            self.assertEqual(code, 1, out + err)
            self.assertIn(said, err)
            self.assertEqual(self.state(), before, said)
            self.assertEqual(self.file_on_disk(), self.NEW_FILE)

    def test_the_steps_set_the_remote_declines(self):
        """A push the remote declines: exit 1, what the remote said in the refusal, nothing pushed, the checkout and
        the file on disk as they were."""
        profile = self.with_headings()
        self.write_file(self.NEW_FILE)
        before = self.state()
        hook = os.path.join(self.own_origin, 'hooks', 'pre-receive')
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, 'w', encoding='utf-8') as handle:
            handle.write('#!/bin/sh\necho "not today" >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        code, out, err = self.wb(*self.NEW_STEPS, profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('was refused (not today): rolled back; nothing was pushed', err)
        self.assertNotIn('the commit stays local', err)
        self.assertEqual(self.state(), before)
        self.assertEqual(self.file_on_disk(), self.NEW_FILE)

    def test_the_steps_set_with_the_remote_away(self):
        """The remote away: refused, nothing committed; the file and the index on disk as they were."""
        profile = self.with_headings()
        self.write_file(self.NEW_FILE)
        before = self.state()
        os.rename(self.own_origin, f'{self.own_origin}.away')
        code, out, err = self.wb(*self.NEW_STEPS, profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('could not fetch origin/developer of', err)
        os.rename(f'{self.own_origin}.away', self.own_origin)
        self.assertEqual(self.state(), before)
        self.assertEqual(self.file_on_disk(), self.NEW_FILE)

    def test_the_steps_set_of_a_request_not_in_progress(self):
        """other in to-do: the index program runs on disk, nothing committed, no line of a commit."""
        head = git(self.own, 'rev-parse', 'HEAD')
        words = ('index', 'set', 'request:other', 'steps=[{"id": "s1", "status": "to-do"}]')
        self.assertNotIn('would commit', self.ok(*words, profile=self.own_profile, dry_run=True))
        self.assertNotIn('chore(requests)', self.ok(*words, profile=self.own_profile))
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.items()['other']['steps'], [{'id': 's1', 'status': 'to-do'}])
        self.assertEqual(git(self.own, 'status', '--porcelain'), 'M requests/index.json')

    def test_no_change_and_a_refusal(self):
        """The value the step has: no commit, exit 0; a step that is not there: the index program's exit 2 and
        message. Nothing is committed."""
        before = self.state()
        out = self.ok('index', 'set', 'request:sample', '--step', 's2', 'status=to-do', profile=self.own_profile)
        self.assertIn('nothing changed: no commit chore(requests): step s2 of sample', out)
        self.assertEqual(self.state(), before)
        code, _, err = self.wb('index', 'set', 'request:sample', '--step', 's7', 'status=done',
                               profile=self.own_profile)  # fmt: skip
        self.assertEqual(code, 2, err)
        self.assertIn('request:sample has no step s7', err)
        self.assertEqual(self.state(), before)

    def test_no_commit_elsewhere(self):
        """A data root inside the work repository, one under no git and one with no commit yet: the index program
        runs, the change stays on disk, no commit; another field on a data root of its own: the same."""
        words = self.COMMANDS[2][0]
        head = git(self.root, 'rev-parse', 'HEAD')
        self.assertNotIn('chore(requests)', self.ok('index', *words))
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), head)
        self.assertIn('data/requests/index.json', git(self.root, 'status', '--porcelain'))
        for name in ('acme-plain', 'acme-new'):
            folder = os.path.join(self.base, name)
            os.mkdir(folder)
            if name == 'acme-new':
                git(folder, 'init', '-q', '-b', 'main')
            self.add_requests(folder)
            profile = self.write_profile(f'{name}.json', data_root={**self.data_root, 'repository': f'../{name}'})
            self.assertNotIn('chore(requests)', self.ok('index', *words, profile=profile))
            self.assertIn('s9', self.index_in(folder, 'show', 'request:sample', '--json'))
        self.assertEqual(git(os.path.join(self.base, 'acme-new'), 'rev-parse', '-q', '--verify', 'HEAD', check=False),
                         '')  # fmt: skip
        head = git(self.own, 'rev-parse', 'HEAD')
        self.assertNotIn('chore(requests)', self.ok('index', 'set', 'request:sample', 'note=x',
                                                    profile=self.own_profile))  # fmt: skip
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertIn('note', self.index_in(self.own, 'show', 'request:sample', '--json'))

"""Tests of where the moves of the index are committed: inside a work branch for a data root kept in the work
repository (in work), and in a temporary clone of its remote for a data root of its own (own), the checkout
fast-forwarded after when nothing in it is uncommitted. Run by the entry's path, on throwaway repositories with a bare
origin. Invented data only (billing-api, acme-data)."""

import json
import os
import shutil
import sys

import helpers
from helpers import git
from test_entry import EntryCase, StepsTest, stays_line
from test_entry_safe import OwnCase

# An index program over the tests' own (helpers.INDEX_PY) that stands for the caller's: its start (move <name> doing)
# reads the in-progress view, a request the index at the tip of a work branch of origin holds in doing being doing
# there (refs/remotes/origin/<branch> as git holds them, every branch but HEAD, qa, main and the one checked out); its
# merge driver resolves an item both sides changed with the side merged in (the base's state wins).
CALLER_INDEX = (
    'import json, subprocess, sys\n'
    f'run = [sys.executable, "-I", "-B", {helpers.INDEX_PY!r}]\n'
    'words = sys.argv[1:]\n'
    'def items(path):\n'
    '    with open(path, encoding="utf-8") as handle:\n'
    '        data = json.load(handle)\n'
    '    return data, {(i["kind"], i["name"]): i for i in data["items"]}\n'
    'if words[:1] == ["merge-driver"]:\n'
    '    base, ours, theirs = words[1:4]\n'
    '    if subprocess.run([*run, *words], check=False).returncode == 0:\n'
    '        sys.exit(0)\n'
    '    (_, was), (data, mine), (_, other) = items(base), items(ours), items(theirs)\n'
    '    merged = []\n'
    '    for key in sorted({*was, *mine, *other}, key=lambda key: (key[1], key[0])):\n'
    '        value = mine.get(key) if other.get(key) == was.get(key) else other.get(key)\n'
    '        if value is not None:\n'
    '            merged.append(value)\n'
    '    data["items"] = merged\n'
    '    with open(ours, "w", encoding="utf-8") as handle:\n'
    '        handle.write(json.dumps(data, indent=2, ensure_ascii=False) + "\\n")\n'
    '    sys.exit(0)\n'
    'at = words.index("move") if "move" in words else -1\n'
    'if at >= 0 and words[at + 2:at + 3] == ["doing"] and "--root" in words:\n'
    '    git = ["git", "-C", words[words.index("--root") + 1]]\n'
    '    name = words[at + 1].split(":")[-1]\n'
    '    here = subprocess.run([*git, "symbolic-ref", "-q", "--short", "HEAD"], capture_output=True, text=True)\n'
    '    refs = subprocess.run([*git, "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin"],\n'
    '                          capture_output=True, text=True).stdout.split()\n'
    '    for ref in refs:\n'
    '        branch = ref.split("/", 1)[1]\n'
    '        if branch in ("HEAD", "qa", "main", here.stdout.strip()):\n'
    '            continue\n'
    '        shown = subprocess.run([*git, "show", f"{ref}:./requests/index.json"], capture_output=True, text=True)\n'
    '        if shown.returncode == 0 and any(i.get("name") == name and i.get("status") == "doing"\n'
    '                                         for i in json.loads(shown.stdout)["items"]):\n'
    '            sys.exit(f"refused: request:{name} is doing on the work branch {branch}: in progress there")\n'
    'sys.exit(subprocess.run([*run, *words], check=False).returncode)\n'
)


class BranchMovesTest(EntryCase):
    """A data root kept in the work repository: the start, the birth, the put back, a drop, an archive, a repair and
    merged are commits of a work branch; the root and its developer never move."""

    def root_state(self):
        """What no move may change: the root's HEAD and status, and origin's developer."""
        return (git(self.root, 'rev-parse', 'HEAD'), git(self.root, 'status', '--porcelain'),
                git(self.origin, 'rev-parse', 'developer'))  # fmt: skip

    def status_in(self, branch, name):
        """The status of request:name in the index origin's branch holds."""
        text = git(self.origin, 'show', f'{branch}:data/requests/index.json')
        return next(item['status'] for item in json.loads(text)['items'] if item['name'] == name)

    def refused_open(self, *args, said):
        """open must refuse: exit 1, each text of said in stderr, no work folder left, nothing pushed, the root as it
        was."""
        before = self.root_state()
        works = sorted(os.listdir(self.works)) if os.path.isdir(self.works) else []
        code, out, err = self.wb('open', *args)
        self.assertEqual(code, 1, out + err)
        for text in said:
            self.assertIn(text, err)
        self.assertIn('nothing was created', err)
        self.assertEqual(sorted(os.listdir(self.works)) if os.path.isdir(self.works) else [], works)
        self.assertEqual(self.on_remote(args[0]), '')
        self.assertEqual(self.root_state(), before)
        return err

    def test_open_request_starts_in_the_branch(self):
        """The start is the first commit of the work branch, checked by shape and pushed with it; developer keeps the
        request in to-do; open again on that branch starts nothing."""
        before = self.root_state()
        out = self.ok('open', 'feat/sample', '--request', 'sample', session='s-1')
        path = self.path_of('sample')
        head = git(path, 'rev-parse', 'HEAD')
        self.assertIn(f'shape: ok {head[:12]}', out)
        self.assertIn(f'chore(requests): start sample: {head[:12]} committed in feat/sample', out)
        self.assertEqual(git(path, 'rev-parse', 'HEAD^'), before[2])
        self.assertEqual(self.on_remote('feat/sample'), head)
        body = git(path, 'log', '-1', '--format=%B')
        self.assertIn('- in progress: sample, branch feat/sample', body)
        self.assertTrue(body.endswith('[#automatic-agent-commit]'), body)
        self.assertEqual(self.status_in('feat/sample', 'sample'), 'doing')
        self.assertEqual(self.status_on_origin('sample'), 'to-do')
        self.assertEqual(self.root_state(), before)
        self.assertIn('request=data/requests/doing/sample.md', self.ok('status', 'sample'))
        again = self.ok('open', 'feat/sample', '--request', 'sample')
        self.assertIn('is in doing in feat/sample already: no start', again)
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), head)

    def test_the_checks_of_the_start_refuse_before_anything_stays(self):
        """Not committed yet, committed at the root only, not ready, held by its order: each refused naming why, the
        clone removed, nothing pushed; --start-anyway starts the one held by its order, its reasons in the body."""
        loose = os.path.join(self.data, 'requests', 'to-do', 'loose.md')
        with open(loose, 'w', encoding='utf-8') as handle:
            handle.write('# loose\n')
        self.refused_open(
            'feat/loose',
            '--request',
            'loose',
            said=['data/requests/to-do/loose.md is not committed', 'then run workbranch.py open feat/loose'],
        )
        os.remove(loose)
        done = helpers.index(self.data, 'add', 'request', 'idea', 'ready=false')
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.data, 'requests', 'to-do', 'idea.md'), 'w', encoding='utf-8') as handle:
            handle.write('# idea\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'docs(requests): idea')
        self.refused_open('feat/idea', '--request', 'idea', said=['committed here only'])
        git(self.root, 'push', '-q', 'origin', 'developer')
        self.refused_open('feat/idea', '--request', 'idea', said=['request:idea'])
        self.refused_open(
            'feat/other',
            '--request',
            'other',
            said=["request:other starts only with the person's decision", '--start-anyway'],
        )
        self.ok('open', 'feat/other', '--request', 'other', '--start-anyway')
        body = git(self.path_of('other'), 'log', '-1', '--format=%B')
        self.assertIn("started by the person's decision", body)
        self.assertEqual(self.status_on_origin('other'), 'to-do')

    def test_open_new_makes_the_request_born_in_doing(self):
        """--new: one commit adds the request in doing, never through to-do; a name the index has, a draft with no
        title, or one outside the drafts folder (requests/ beside the works), is refused, nothing created; --new with
        --start-anyway or without --request is a usage error."""
        drafts = os.path.join(self.base, 'requests')
        os.makedirs(drafts)
        draft = os.path.join(drafts, 'loose.md')
        with open(draft, 'w', encoding='utf-8') as handle:
            handle.write('# A loose idea of billing-api\n\nThe text.\n')
        outside = os.path.join(self.base, 'outside.md')
        shutil.copy(draft, outside)
        self.refused_open(
            'feat/outside',
            '--request',
            'outside',
            '--new',
            outside,
            said=[f'--new: the draft is a file under ../requests/: {outside}; nothing was created'],
        )
        before = self.root_state()
        out = self.ok('open', 'feat/loose', '--request', 'loose', '--new', draft)
        path = self.path_of('loose')
        self.assertIn('chore(requests): add loose: ', out)
        self.assertEqual(self.status_in('feat/loose', 'loose'), 'doing')
        self.assertEqual(
            git(path, 'show', 'HEAD:data/requests/doing/loose.md'), '# A loose idea of billing-api\n\nThe text.'
        )
        self.assertEqual(
            git(path, 'diff', '--name-status', 'HEAD^', 'HEAD').split(),
            ['A', 'data/requests/doing/loose.md', 'M', 'data/requests/index.json'],
        )
        self.assertIn('- born in doing, from loose.md', git(path, 'log', '-1', '--format=%B'))
        self.assertEqual(self.root_state(), before)
        self.refused_open(
            'feat/twice',
            '--request',
            'sample',
            '--new',
            draft,
            said=['request:sample is in the index of origin/developer already'],
        )
        empty = os.path.join(drafts, 'empty.md')
        with open(empty, 'w', encoding='utf-8') as handle:
            handle.write('no title\n')
        self.refused_open('feat/empty', '--request', 'empty', '--new', empty, said=['has no "# <title>" line'])
        for args in (('--request', 'x', '--new', draft, '--start-anyway'), ('--new', draft)):
            self.assertEqual(self.wb('open', 'feat/x', *args)[0], 2, args)

    def test_discard_puts_the_request_back_in_the_branch(self):
        """discard: the put back committed in the branch and pushed before the folder goes; developer unchanged."""
        self.ok('open', 'feat/sample', '--request', 'sample')
        before = self.root_state()
        out = self.ok('discard', 'sample')
        self.assertIn('chore(requests): put back sample: ', out)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'sample')))
        self.assertEqual(
            git(self.origin, 'log', '-1', '--format=%s', 'feat/sample'), 'chore(requests): put back sample'
        )
        self.assertEqual(self.status_in('feat/sample', 'sample'), 'to-do')
        self.assertEqual(self.root_state(), before)

    def test_drop_and_archive_in_a_clone_of_their_own_or_the_work_given(self):
        """drop: a commit of docs/drop-<name> (opened for it), pushed; archive --work: a commit of that work's
        branch; developer unchanged. A drop refused removes the clone opened for it."""
        before = self.root_state()
        out = self.ok('drop', 'other', '--reason', 'replaced')
        self.assertIn('opened: docs/drop-other', out)
        self.assertIn('next: take docs/drop-other into its base through the merge', out)
        self.assertEqual(git(self.origin, 'log', '-1', '--format=%s', 'docs/drop-other'), 'chore(requests): drop other')
        self.assertEqual(self.status_in('docs/drop-other', 'other'), 'dropped')
        out = self.ok('archive', '--work', 'drop-other')
        self.assertIn('chore(archive): archive 1 requests and 0 plans', out)
        self.assertEqual(
            git(self.origin, 'log', '-1', '--format=%s', 'docs/drop-other'),
            'chore(archive): archive 1 requests and 0 plans',
        )
        self.assertEqual(self.root_state(), before)
        code, out, err = self.wb('drop', 'missing')
        self.assertEqual(code, 1, out + err)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'drop-missing')))
        self.assertEqual(self.on_remote('docs/drop-missing'), '')

    def test_repair_in_a_work_clone(self):
        """repair, and index move <name> doing --repair --reason: a commit of fix/repair-<name>; developer
        unchanged; the next step named."""
        for args in (('set', 'request:sample', 'steps=[{"id": "s1", "status": "done"}, {"id": "s2", "status": '
                      '"to-do"}]'), ('move', 'request:sample', 'dev')):  # fmt: skip
            self.assertEqual(helpers.index(self.data, *args).returncode, 0)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: deliver sample')
        git(self.root, 'push', '-q', 'origin', 'developer')
        before = self.root_state()
        out = self.ok('index', 'move', 'sample', 'doing', '--repair', '--reason', 'step s2 left')
        self.assertIn('repaired: request:sample dev -> doing', out)
        self.assertIn('next step of request:sample: s2 (to-do)', out)
        self.assertEqual(
            git(self.origin, 'log', '-1', '--format=%B', 'fix/repair-sample').strip(),
            'chore(requests): repair sample\n\n- reason: step s2 left',
        )
        self.assertEqual(self.root_state(), before)
        self.assertEqual(self.wb('repair', 'sample')[0], 2)
        code, out, err = self.wb('repair', 'sample', '--reason', 'again', '--work', 'repair-sample')
        self.assertEqual(code, 1, out + err)
        self.assertIn('request:sample is in doing on fix/repair-sample, not dev: only a request in dev with a step not '
                      'done is repaired', err)  # fmt: skip

    def test_a_file_of_the_move_not_committed_names_the_clone(self):
        """A drop, an archive and a repair in the path of a work whose index.json has changes not committed: refused
        naming that path as a clone, the status line and what to run again; nothing committed or pushed."""
        self.ok('open', 'feat/sample', '--request', 'sample')
        path = self.path_of('sample')
        with open(os.path.join(path, 'data', 'requests', 'index.json'), 'a', encoding='utf-8') as handle:
            handle.write('\n')
        head = git(path, 'rev-parse', 'HEAD')
        shown = os.path.relpath(path, self.root)
        for words, again in ((('drop', 'other', '--work', 'sample'), 'drop'), (('archive', '--work', 'sample'),
                                                                                'archive'),
                             (('repair', 'sample', '--reason', 'r', '--work', 'sample'), 'the repair')):  # fmt: skip
            with self.subTest(words=words):
                code, out, err = self.wb(*words)
                self.assertEqual(code, 1, out + err)
                said = (
                    f'the clone {shown} has changes not committed in what the commit would hold ( M '
                    f'data/requests/index.json): commit or restore them, then {again} again'
                )
                self.assertIn(said, err)
                self.assertEqual((git(path, 'rev-parse', 'HEAD'), self.on_remote('feat/sample')), (head, head))

    def test_merged_and_the_request_delivered_by_the_other_work(self):
        """merged records the merge in the work branch; a second work of the same request, once developer holds
        the first one's merge, is told it was delivered by the other work, nothing committed; merged with no work is
        a usage error."""
        self.ok('open', 'feat/sample', '--request', 'sample')
        self.ok('open', 'feat/sample-two')
        self.assertIn('merged: request:sample recorded in feat/sample', self.ok('merged', 'sample'))
        git(self.origin, 'update-ref', 'refs/heads/developer', git(self.path_of('sample'), 'rev-parse', 'HEAD'))
        second = self.path_of('sample-two')
        head = git(second, 'rev-parse', 'HEAD')
        out = self.ok('merged', 'sample-two', '--request', 'sample')
        self.assertIn('request:sample is in dev on origin/developer already: delivered by the other work', out)
        self.assertEqual(git(second, 'rev-parse', 'HEAD'), head)
        self.assertEqual(self.wb('merged')[0], 2)

    def caller_profile(self, name, **changes):
        """A profile whose index program is CALLER_INDEX, written in the base folder."""
        path = os.path.join(self.base, 'caller_index.py')
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(CALLER_INDEX)
        programs = {'git_flow': helpers.GIT_FLOW, 'guard_bash': helpers.GUARD_BASH, 'run_record': helpers.RUN_RECORD,
                    'index_py': path, 'index_driver_lib': helpers.INDEX_DRIVER_LIB}  # fmt: skip
        return self.write_profile(name, programs=programs, **changes)

    def test_a_request_another_work_branch_holds_in_doing(self):
        """The in-progress view of the caller's index program: the start runs in the new clone, which knows every
        branch of the remote, so a request a work branch holds in doing is doing there: a second open of it refused,
        naming that branch, the clone removed, nothing pushed, the root as it was."""
        profile = self.caller_profile('caller.json')
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        # The work of another session, elsewhere: only its branch on the remote says the request is in progress.
        shutil.rmtree(os.path.join(self.works, 'sample'))
        before = self.root_state()
        code, out, err = self.wb('open', 'feat/again', '--request', 'sample', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('request:sample is doing on the work branch feat/sample', err)
        self.assertIn('request:sample was not started; nothing was created', err)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'again')))
        self.assertEqual(self.on_remote('feat/again'), '')
        self.assertEqual(self.root_state(), before)
        self.assertEqual(self.status_in('feat/sample', 'sample'), 'doing')

    def test_step_start_places_an_item_moved_two_ways(self):
        """step start merges the base into the work branch: other started in the branch and dropped on the base, its
        entry merged by the index merge driver (the base's state wins), its file kept where the merged index names it,
        the other paths gone; the merge committed and pushed, then the step recorded; the root as it was."""
        with open(os.path.join(self.root, '.gitattributes'), 'w', encoding='utf-8') as handle:
            handle.write(f'data/*/index.json merge={helpers.INDEX_DRIVER_NAME}\n')
        done = helpers.index(self.data, 'set', 'request:sample',
                             'steps=[{"id": "s1", "status": "to-do"}, {"id": "s2", "status": "to-do"}]')  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'chore: the steps and the driver')
        git(self.root, 'push', '-q', 'origin', 'developer')
        profile = self.caller_profile('steps.json', steps=StepsTest.WORDS)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        path = self.path_of('sample')
        done = helpers.index(os.path.join(path, 'data'), 'move', 'request:other', 'doing', '--start-anyway')
        self.assertEqual(done.returncode, 0, done.stderr)
        git(path, 'add', '-A')
        git(path, 'commit', '-q', '-m', 'chore: other moved here too')
        self.ok('drop', 'other', '--reason', 'replaced', profile=profile)
        git(self.origin, 'update-ref', 'refs/heads/developer', git(self.origin, 'rev-parse', 'docs/drop-other'))
        before = self.root_state()
        out = self.ok('step', 'start', 'sample', profile=profile)
        self.assertIn('the files of the items where the merged index names them', out)
        self.assertIn('chore(requests): step s1 of sample: ', out)
        self.assertEqual((self.status_in('feat/sample', 'other'), self.status_in('feat/sample', 'sample')),
                         ('dropped', 'doing'))  # fmt: skip
        files = git(self.origin, 'ls-tree', '-r', '--name-only', 'feat/sample', 'data/requests').split()
        self.assertIn('data/requests/dropped/other.md', files)
        self.assertNotIn('data/requests/doing/other.md', files)
        self.assertNotIn('data/requests/to-do/other.md', files)
        self.assertIn('data/requests/doing/sample.md', files)
        self.assertEqual(git(self.origin, 'rev-parse', 'feat/sample'), git(path, 'rev-parse', 'HEAD'))
        self.assertEqual(self.root_state(), before)

    def test_the_views_of_the_index_read_the_remote_now(self):
        """index next, eligible and status fetch first: a work branch pushed elsewhere is known to the root after."""
        other = os.path.join(self.base, 'elsewhere')
        git(self.base, 'clone', '-q', self.origin, other)
        git(other, 'switch', '-q', '-c', 'feat/elsewhere')
        git(other, 'push', '-q', 'origin', 'feat/elsewhere')
        self.assertEqual(git(self.root, 'rev-parse', '-q', '--verify', 'refs/remotes/origin/feat/elsewhere',
                             check=False), '')  # fmt: skip
        self.wb('index', 'next')
        self.assertNotEqual(git(self.root, 'rev-parse', '-q', '--verify', 'refs/remotes/origin/feat/elsewhere',
                                check=False), '')  # fmt: skip

    def test_start_is_a_usage_error(self):
        """start of a data root kept in the work repository: exit 2 naming open --request; nothing moves."""
        before = self.root_state()
        code, _, err = self.wb('start', 'sample')
        self.assertEqual(code, 2)
        self.assertIn('open <type>/<slug> --request sample [--start-anyway]', err)
        self.assertEqual(self.root_state(), before)


class CloneMovesTest(OwnCase):
    """A data root of its own with a remote: every transition is made in a temporary clone of that remote and pushed
    from it; the checkout fast-forwarded when nothing in it is uncommitted, else left where it was, one attention line
    naming the files."""

    def clones_left(self):
        """The temporary clones left in the data repository's git folder."""
        return [n for n in os.listdir(os.path.join(self.own, '.git')) if n.startswith('workbranch-moves.')]

    def test_start_drop_and_archive_reach_the_remote_and_the_checkout_follows(self):
        """Each pushed from the clone; the checkout fast-forwarded to origin's developer each time, saying nothing; no
        clone left."""
        for args in (('start', 'sample'), ('drop', 'other', '--reason', 'replaced'), ('archive',)):
            before = git(self.own_origin, 'rev-parse', 'developer')
            code, out, err = self.wb(*args, profile=self.own_profile)
            self.assertEqual((code, err), (0, ''), out + err)
            self.assertEqual(git(self.own_origin, 'rev-parse', 'developer^'), before, args)
            self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))
            self.assertEqual(git(self.own, 'status', '--porcelain'), '')
        self.assertEqual(self.own_status('sample'), 'doing')
        self.assertEqual(self.clones_left(), [])

    def test_open_request_starts_a_request_in_to_do(self):
        """open --request of a request in to-do: its start pushed from a clone once the path is open, then linked."""
        out = self.ok('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.assertIn('chore(requests): start sample: ', out)
        self.assertEqual(self.own_status('sample'), 'doing')
        self.assertIn(
            'request=acme-data/requests/doing/sample.md', self.ok('status', 'sample', profile=self.own_profile)
        )

    def test_a_checkout_with_a_file_not_committed_stays(self):
        """A file not committed in the checkout: the start is pushed without it, the checkout stays as it was, one
        line naming it."""
        self.write(os.path.join(self.own, 'notes.txt'), 'a note\n')
        head = git(self.own, 'rev-parse', 'HEAD')
        code, out, err = self.wb('start', 'sample', profile=self.own_profile)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.own_status('sample'), 'doing')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), head)
        self.assertIn(stays_line(self.own, left='notes.txt'), err)
        self.assertNotIn('notes.txt', git(self.own_origin, 'ls-tree', '-r', '--name-only', 'developer'))

    def test_a_request_written_by_hand_follows_into_the_checkout(self):
        """A request written by hand, not committed: committed from the clone, then the checkout's copies set aside
        as what was pushed, and the checkout fast-forwarded."""
        self.by_hand('tax')
        code, out, err = self.wb('start', 'tax', profile=self.own_profile)
        self.assertEqual((code, err), (0, ''), out + err)
        self.assertEqual(self.own_status('tax'), 'doing')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))
        self.assertEqual(git(self.own, 'status', '--porcelain'), '')

    def test_open_new_makes_the_request_born_in_doing(self):
        """open --request --new with a data root of its own: the work's path opened, then one transition commit adds
        the request straight in doing, pushed from a clone of the remote, its body naming the branch and the draft; the
        checkout follows, the work linked. A name the remote's index holds already: refused before anything is
        created."""
        draft = os.path.join(self.base, 'requests', 'loose.md')
        self.write(draft, '# A loose idea of billing-api\n\nThe text.\n')
        before = git(self.own_origin, 'rev-parse', 'developer')
        out = self.ok('open', 'feat/loose', '--request', 'loose', '--new', draft, profile=self.own_profile)
        self.assertIn('chore(requests): add loose: ', out)
        self.assertEqual(self.subjects(before), ['chore(requests): add loose'])
        self.assertEqual(self.own_status('loose'), 'doing')
        self.assertEqual(git(self.own_origin, 'show', 'developer:requests/doing/loose.md'),
                         '# A loose idea of billing-api\n\nThe text.')  # fmt: skip
        body = git(self.own_origin, 'log', '-1', '--format=%b', 'developer')
        self.assertIn('- in progress on the branch feat/loose\n- born in doing, from loose.md', body)
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))
        self.assertIn('request=acme-data/requests/doing/loose.md', self.ok('status', 'loose', profile=self.own_profile))
        sha = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('open', 'feat/twice', '--request', 'sample', '--new', draft, profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('request:sample is in the index of origin/developer already', err)
        self.assertIn('nothing was created', err)
        self.assertFalse(os.path.exists(os.path.join(self.works, 'twice')))
        self.assertEqual((git(self.own_origin, 'rev-parse', 'developer'), self.on_remote('feat/twice')), (sha, ''))

    def test_a_remote_that_cannot_be_fetched_refuses(self):
        """The remote gone: refused, nothing changed."""
        git(self.own, 'remote', 'set-url', 'origin', os.path.join(self.base, 'gone.git'))
        self.refused('start', 'sample', said=['could not fetch origin/developer', 'nothing was changed'])

    def test_a_refused_push_undoes_everything(self):
        """The remote declines every push: exit 1, nothing pushed, the checkout as it was; open --request leaves
        the work's path open, its request not started."""
        hook = os.path.join(self.own_origin, 'hooks', 'pre-receive')
        self.write(hook, '#!/usr/bin/env bash\necho "declined"\nexit 1\n')
        os.chmod(hook, 0o755)
        before = git(self.own_origin, 'rev-parse', 'developer')
        self.refused('start', 'sample', said=['the push of chore(requests): start sample was refused (declined): '
                                              'rolled back; nothing was pushed'])  # fmt: skip
        code, out, err = self.wb('open', 'feat/sample', '--request', 'sample', profile=self.own_profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('the paths of the work stay open', err)
        self.assertTrue(os.path.isdir(self.path_of('sample')))
        self.assertEqual(git(self.own_origin, 'rev-parse', 'developer'), before)
        self.assertEqual(self.own_status('sample'), 'to-do')
        self.assertEqual(self.clones_left(), [])

    def test_a_start_raced_by_another_session_is_refused(self):
        """Another session starts the same request while the push runs: the start is made again on what the remote
        holds, and refused there; the other session's start stays alone."""
        racer = os.path.join(self.base, 'racer')
        flag = os.path.join(self.base, 'raced.flag')
        script = self.script('race.sh', (
            f'[ -e "{flag}" ] && exit 0\ntouch "{flag}"\n'
            f'git clone -q -b developer "{self.own_origin}" "{racer}"\n'
            f'"{sys.executable}" -I -B "{helpers.INDEX_PY}" --root "{racer}" {" ".join(helpers.INDEX_ARGS)} '
            f'move request:sample doing\n'
            f'git -C "{racer}" add -A\n'
            f'git -C "{racer}" commit -q -m "chore(requests): start sample"\n'
            f'git -C "{racer}" push -q origin developer'))  # fmt: skip
        profile = self.profile_of('raced.json', test_points={'before_push': f'"{script}"'})
        before = git(self.own_origin, 'rev-parse', 'developer')
        code, out, err = self.wb('start', 'sample', profile=profile)
        self.assertEqual(code, 1, out + err)
        self.assertIn('request:sample is in doing', err)
        self.assertEqual(self.subjects(before), ['chore(requests): start sample'])
        self.assertEqual(self.own_status('sample'), 'doing')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), before)

    def test_steps_and_merged_in_the_clone(self):
        """index set of a step and merged: each pushed from a clone, the checkout following."""
        self.index_in('set', 'request:sample', 'steps=[{"id": "s1", "status": "to-do"}]')
        self.save('chore: steps')
        git(self.own, 'push', '-q', 'origin', 'developer')
        profile = self.profile_of('stepped.json', steps={'statuses': ['to-do', 'doing', 'done'], 'unit': 'stage',
                                                         'merge': '/merge', 'stepless': ['fix']})  # fmt: skip
        self.ok('start', 'sample', profile=profile)
        self.ok('open', 'feat/sample', '--request', 'sample', profile=profile)
        before = git(self.own_origin, 'rev-parse', 'developer')
        self.ok('index', 'set', 'request:sample', '--step', 's1', 'status=done', profile=profile)
        self.assertEqual(self.subjects(before), ['chore(requests): step s1 of sample'])
        self.ok('merged', 'sample', profile=profile)
        self.assertEqual(self.own_status('sample'), 'dev')
        self.assertEqual(git(self.own, 'rev-parse', 'HEAD'), git(self.own_origin, 'rev-parse', 'developer'))
        self.assertEqual(self.clones_left(), [])

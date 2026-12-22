"""Tests of index/shape.py: whether a commit is the move of given items and nothing else, read from git objects."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support

git = support.git


class ShapeTest(support.Case):
    """shape through the entry, on commits of a throwaway repository."""

    def setUp(self):
        """Two requests in to-do, committed."""
        super().setUp()
        self.seed('a', 'b', ready='true')

    def shape(self, commit, *words, root=None):
        """(exit code, output) of shape commit words."""
        done = self.run_index('shape', commit, *words, root=root, config=None)
        return done.returncode, (done.stdout + done.stderr).strip()

    def test_pure_move(self):
        """The move alone: exit 0, its line."""
        self.ok('move', 'request:a', 'doing')
        sha = self.commit('chore(requests): start a')
        self.assertEqual(self.shape(sha, 'request:a', '--to', 'doing'), (0, f'shape: ok {sha[:12]} (request:a)'))

    def test_move_to_another_collection(self):
        """A drop into the archive: both indexes and both files are of the operation."""
        self.ok('move', 'request:a', 'dropped')
        sha = self.commit('chore(requests): drop a')
        self.assertEqual(self.shape(sha, 'request:a', '--to', 'dropped')[0], 0)

    def test_wrong_status(self):
        """--to another status: FAIL."""
        self.ok('move', 'request:a', 'doing')
        sha = self.commit('m')
        self.assertEqual(self.shape(sha, 'request:a', '--to', 'dev'), (1, 'FAIL shape: request:a is in doing, not dev'))

    def test_content_changed(self):
        """The file's content changed with the move: FAIL, unless --edited."""
        self.ok('move', 'request:a', 'doing')
        self.write('data/requests/doing/a.md', '# a, edited\n')
        sha = self.commit('m')
        code, said = self.shape(sha, 'request:a')
        self.assertEqual(code, 1)
        self.assertIn('data/requests/doing/a.md is not a pure rename: its content changed', said)
        self.assertEqual(self.shape(sha, 'request:a', '--edited')[0], 0)

    def test_other_file(self):
        """A file of no item of the operation: FAIL naming it."""
        self.ok('move', 'request:a', 'doing')
        self.write('notes.txt', 'x\n')
        sha = self.commit('m')
        self.assertIn('FAIL shape: notes.txt: changed by the commit, and not a file of this operation',
                      self.shape(sha, 'request:a')[1])  # fmt: skip

    def test_root_only(self):
        """--root-only: a file outside the data root is not judged; one inside it, not of the move, still is; several
        items moved to one status pass."""
        self.ok('move', 'request:a', 'doing')
        self.ok('move', 'request:b', 'doing')
        self.write('CHANGELOG.md', '# 1.0.0\n')
        sha = self.commit('chore(release): 1.0.0')
        self.assertIn('FAIL shape: CHANGELOG.md: changed by the commit', self.shape(sha, 'request:a', 'request:b')[1])
        self.assertEqual(self.shape(sha, 'request:a', 'request:b', '--to', 'doing', '--root-only'),
                         (0, f'shape: ok {sha[:12]} (request:a, request:b)'))  # fmt: skip
        self.write('data/notes.txt', 'x\n')
        sha = self.commit('m')
        self.assertIn('FAIL shape: data/notes.txt: changed by the commit, and not a file of this operation',
                      self.shape(sha, 'request:a', '--root-only')[1])  # fmt: skip

    def test_other_item(self):
        """Another item of the same index changed: FAIL naming it."""
        self.ok('move', 'request:a', 'doing')
        self.ok('set', 'request:b', 'ready=false')
        sha = self.commit('m')
        self.assertIn('requests/index.json changed other items: request:b', self.shape(sha, 'request:a')[1])

    def test_fields_beyond_the_move(self):
        """A field changed with the move: FAIL, unless --set names it."""
        self.ok('move', 'request:a', 'dev')
        self.ok('set', 'request:a', 'repos=[{"name": "billing-api", "sha": "abc"}]')
        sha = self.commit('m')
        self.assertIn('request:a changed beyond the move: repos', self.shape(sha, 'request:a')[1])
        self.assertEqual(self.shape(sha, 'request:a', '--to', 'dev', '--set', 'repos')[0], 0)

    def test_history(self):
        """A history rewritten, or changed with no move: FAIL."""
        self.ok('move', 'request:a', 'doing')
        self.commit('m')
        index = self.read_index()
        index['items'][0]['history'] = [{'from': 'to-do', 'to': 'dev'}]
        self.write('data/requests/index.json', json.dumps(index, indent=2) + '\n')
        sha = self.commit('m2')
        self.assertIn('its history changed with no move', self.shape(sha, 'request:a')[1])

    def test_history_entry_fields_of_set(self):
        """A drop whose history entry holds its reason and by: FAIL, unless --set names them; a field of --set that is
        no text in the entry: FAIL; --set with neither in the entry: ok."""
        self.ok('move', 'request:a', 'dropped')
        path = 'data/archive/index.json'
        index = self.read_index('archive')
        index['items'][0]['history'][-1].update(reason='replaced', by='b')
        self.write(path, json.dumps(index, indent=2) + '\n')
        sha = self.commit('chore(requests): drop a')
        self.assertIn('its history must gain one entry of the move', self.shape(sha, 'request:a', '--to', 'dropped')[1])
        self.assertIn('its history must gain one entry of the move',
                      self.shape(sha, 'request:a', '--to', 'dropped', '--set', 'reason')[1])  # fmt: skip
        self.assertEqual(self.shape(sha, 'request:a', '--to', 'dropped', '--set', 'reason', '--set', 'by')[0], 0)
        self.ok('move', 'request:b', 'dropped')
        index = self.read_index('archive')
        entry = next(i for i in index['items'] if i['name'] == 'b')['history'][-1]
        entry['reason'] = 3
        self.write(path, json.dumps(index, indent=2) + '\n')
        sha = self.commit('chore(requests): drop b')
        self.assertIn('the reason of its history entry is not a text',
                      self.shape(sha, 'request:b', '--set', 'reason', '--set', 'by')[1])  # fmt: skip
        self.ok('move', 'request:a', 'to-do')
        sha = self.commit('chore(requests): put back a')
        self.assertEqual(self.shape(sha, 'request:a', '--to', 'to-do', '--set', 'reason', '--set', 'by')[0], 0)

    def test_repair(self):
        """A move --repair: ok with --repair, its history entry holding repair and reason; without it, FAIL as any other
        field; --repair on a plain move, on no move, or on an entry with no reason: FAIL."""
        self.ok('move', 'request:a', 'dev')
        self.ok('set', 'request:a', 'steps=[{"id": "s1", "status": "done"}, {"id": "s2", "status": "to-do"}]')
        self.ok('move', 'request:b', 'dev')
        self.commit('m')
        self.ok('move', 'request:a', 'doing', '--repair', '--reason', 'step s2 not done', config=support.MORE)
        sha = self.commit('chore(requests): repair a')
        self.assertEqual(self.shape(sha, 'request:a', '--to', 'doing', '--repair'),
                         (0, f'shape: ok {sha[:12]} (request:a)'))  # fmt: skip
        self.assertIn('its history must gain one entry of the move', self.shape(sha, 'request:a', '--to', 'doing')[1])
        self.ok('move', 'request:b', 'doing')
        sha = self.commit('m')
        self.assertIn('FAIL shape: request:b: its history entry is not a repair ("repair": true)',
                      self.shape(sha, 'request:b', '--repair')[1])  # fmt: skip
        self.ok('set', 'request:b', 'ready=false')
        sha = self.commit('m')
        self.assertIn('FAIL shape: request:b: a repair moves it, and it stayed in doing',
                      self.shape(sha, 'request:b', '--set', 'ready', '--repair')[1])  # fmt: skip
        self.ok('move', 'request:b', 'to-do')
        index = self.read_index()
        entry = next(i for i in index['items'] if i['name'] == 'b')['history'][-1]
        entry.update(repair=True, reason=' ')
        self.write('data/requests/index.json', json.dumps(index, indent=2) + '\n')
        sha = self.commit('m')
        self.assertIn('FAIL shape: request:b: the history entry of its repair has no reason',
                      self.shape(sha, 'request:b', '--repair')[1])  # fmt: skip

    def test_two_items(self):
        """Two items moved by one operation: both named."""
        self.ok('move', 'request:a', 'doing')
        self.ok('move', 'request:b', 'doing')
        sha = self.commit('m')
        self.assertEqual(self.shape(sha, 'request:a', 'request:b')[1], f'shape: ok {sha[:12]} (request:a, request:b)')
        self.assertIn('changed other items: request:b', self.shape(sha, 'request:a')[1])

    def test_archive_of_several_kinds(self):
        """An archive: items of two kinds moved into a new collection, with its README: --to <kind>=<status> for
        each kind and --new-file for the README pass; the README not named, a README there before, or a kind in
        another status: FAIL."""
        self.place('request:c', 'main')
        self.place('request:d', 'dropped')
        self.place('plan:p', 'promoted')
        self.commit('chore(requests): add')
        self.ok_more('archive')
        self.write('data/archive/README.md', '# archive\n')
        sha = self.commit('chore(archive): archive 2 requests and 1 plans')
        items = ('request:c', 'request:d', 'plan:p')
        readme = ('--new-file', 'archive/README.md')
        kinds = ('--to', 'request=archived', '--to', 'plan=archived')
        self.assertEqual(self.shape(sha, *items, *kinds, *readme),
                         (0, f'shape: ok {sha[:12]} (request:c, request:d, plan:p)'))  # fmt: skip
        self.assertEqual(self.shape(sha, *items, '--to', 'archived', *readme)[0], 0)
        self.assertIn('FAIL shape: data/archive/README.md: changed by the commit, and not a file of this operation',
                      self.shape(sha, *items, *kinds)[1])  # fmt: skip
        self.assertIn('plan:p is in archived, not promoted',
                      self.shape(sha, *items, '--to', 'archived', '--to', 'plan=promoted', *readme)[1])  # fmt: skip
        self.write('data/archive/README.md', '# archive, edited\n')
        sha = self.commit('edit')
        self.assertIn('data/archive/README.md is there before the commit: --new-file takes a new file',
                      self.shape(sha, 'request:c', '--new-file', 'archive/README.md')[1])  # fmt: skip
        self.assertEqual(self.shape(sha, 'request:c', '--to', 'x=y=z')[0], 2)
        self.assertEqual(self.shape(sha, 'request:c', '--new-file', '../README.md')[0], 2)

    def test_no_parent_and_merge(self):
        """The first commit and a merge commit are no move."""
        first = git(self.repo, 'rev-list', '--max-parents=0', 'HEAD')
        self.assertIn('has no parent', self.shape(first, 'request:a')[1])
        git(self.repo, 'switch', '-q', '-c', 'side')
        self.write('side.txt', 'x\n')
        self.commit('side')
        git(self.repo, 'switch', '-q', 'developer')
        self.write('main.txt', 'x\n')
        self.commit('main')
        git(self.repo, 'merge', '-q', '--no-edit', 'side')
        self.assertIn('is a merge', self.shape('HEAD', 'request:a')[1])

    def test_not_in_the_index(self):
        """An item on one side only: FAIL."""
        self.ok('add', 'request', 'c')
        self.write('data/requests/to-do/c.md', '# c\n')
        sha = self.commit('add c')
        self.assertIn('request:c is not in the index on both sides', self.shape(sha, 'request:c')[1])

    def test_add(self):
        """--add: a new item with its file and its index entry alone passes; one in the index before, another file or
        another item changed, or no file: FAIL."""
        self.ok('add', 'request', 'c')
        self.write('data/requests/to-do/c.md', '# c\n')
        sha = self.commit('chore(requests): add c')
        self.assertEqual(self.shape(sha, 'request:c', '--add'), (0, f'shape: ok {sha[:12]} (request:c)'))
        self.assertEqual(self.shape(sha, 'request:c', '--add', '--to', 'to-do')[0], 0)
        self.assertIn('request:c is in to-do, not doing', self.shape(sha, 'request:c', '--add', '--to', 'doing')[1])
        self.write('data/requests/to-do/c.md', '# c, edited\n')
        sha = self.commit('edit c')
        self.assertIn('request:c is in the index before the commit: --add takes a new item',
                      self.shape(sha, 'request:c', '--add')[1])  # fmt: skip
        self.ok('add', 'request', 'd')
        self.write('data/requests/to-do/d.md', '# d\n')
        self.ok('set', 'request:b', 'ready=false')
        self.write('notes.txt', 'x\n')
        said = self.shape(self.commit('add d'), 'request:d', '--add')[1]
        self.assertIn('requests/index.json changed other items: request:b', said)
        self.assertIn('FAIL shape: notes.txt: changed by the commit, and not a file of this operation', said)
        self.ok('add', 'request', 'e')
        self.assertIn('request:e: no file at data/requests/to-do/e.md after the commit',
                      self.shape(self.commit('add e'), 'request:e', '--add')[1])  # fmt: skip

    def test_references_of_a_drop(self):
        """A drop --by d that moved b's after and c's notWith (in another collection too): ok with --references d,
        FAIL without it; a reference left behind, or another field of those items changed: FAIL."""
        self.place('request:p', ready='true')
        self.place('request:q', ready='true', after='{"p": "required"}', notWith='{"p": "suggested"}')
        self.place('plan:r', after='{"request:p": "required"}')
        self.commit('chore(requests): add')
        self.ok_more('drop', 'request:p', '--by', 'd')
        sha = self.commit('chore(requests): drop p')
        drop = ('request:p', '--to', 'dropped', '--set', 'reason', '--set', 'by')
        self.assertEqual(self.shape(sha, *drop, '--references', 'd'), (0, f'shape: ok {sha[:12]} (request:p)'))
        self.assertEqual(self.shape(sha, *drop, '--references', 'request:d')[0], 0)
        said = self.shape(sha, *drop)[1]
        self.assertIn('requests/index.json changed other items: request:q', said)
        self.assertIn('data/plans/index.json: changed by the commit, and not a file of this operation', said)
        self.assertIn('its after and notWith are not those of the drop', self.shape(sha, *drop, '--references', 'e')[1])
        self.place('request:s', ready='true')
        self.place('request:u', ready='true', after='{"t": "required"}')
        self.commit('chore(requests): add')
        self.ok_more('drop', 'request:s', '--by', 'v')
        self.ok('set', 'request:u', 'after={"v": "required"}', config=None)
        sha = self.commit('chore(requests): drop s')
        self.assertIn('changed other items: request:u', self.shape(sha, 'request:s', '--references', 'v')[1])

    def test_references_left_or_beyond(self):
        """--references: an item that still names the dropped one, or one whose other fields changed too: FAIL."""
        self.place('request:p', ready='true')
        self.place('request:q', ready='true', after='{"p": "required"}')
        self.place('request:w', ready='true', notWith='{"p": "required"}')
        self.commit('chore(requests): add')
        self.ok_more('drop', 'request:p')
        self.ok('set', 'request:q', 'after={"d": "required"}', 'ready=false', config=None)
        sha = self.commit('chore(requests): drop p')
        said = self.shape(sha, 'request:p', '--references', 'd')[1]
        self.assertIn('FAIL shape: request:q: its after and notWith are not those of the drop', said)
        self.assertIn('FAIL shape: request:w: its after and notWith are not those of the drop', said)

    def test_usage(self):
        """No item, a bad option, not a commit: usage errors, exit 2."""
        self.assertEqual(self.shape('HEAD')[0], 2)
        self.assertEqual(self.shape('HEAD', 'request:a', '--bogus')[0], 2)
        self.assertEqual(self.shape('nope', 'request:a')[0], 2)
        self.assertEqual(self.shape('HEAD', 'request:a', '--add', '--edited')[0], 2)
        self.assertEqual(self.shape('HEAD', 'request:a', 'request:b', '--references', 'd')[0], 2)
        self.assertEqual(self.shape('HEAD', 'request:a', '--references', 'a')[0], 2)
        self.assertEqual(self.shape('HEAD', 'request:a', '--references')[0], 2)
        self.assertEqual(self.shape('HEAD', 'request:a', '--add', '--repair')[0], 2)
        self.assertEqual(self.shape('HEAD', 'request:a', '--repair', '--set', 'reason')[0], 2)

    def test_data_root_is_the_repository(self):
        """A data root that is the repository's top: its paths have no prefix."""
        top = os.path.join(self.base, 'data')
        os.makedirs(top)
        git(top, 'init', '-q', '-b', 'developer')
        self.ok('add', 'request', 'a', root=top)
        with open(self.make(top, 'requests/to-do/a.md'), 'w', encoding='utf-8') as handle:
            handle.write('# a\n')
        git(top, 'add', '-A')
        git(top, 'commit', '-q', '-m', 'add')
        self.ok('move', 'request:a', 'doing', root=top)
        git(top, 'add', '-A')
        git(top, 'commit', '-q', '-m', 'start')
        self.assertEqual(self.shape('HEAD', 'request:a', '--to', 'doing', root=top)[0], 0)

    @staticmethod
    def make(top, rel):
        """The path of a file of top, its folder created."""
        full = os.path.join(top, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        return full


if __name__ == '__main__':
    unittest.main()

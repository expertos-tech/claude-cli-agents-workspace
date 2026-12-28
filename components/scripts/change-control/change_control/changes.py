"""The changes of a diff, each read with its texts, its changed lines and the words that changed.

read_changes() compares the working tree with HEAD (args.base None and args.commit None), with the merge base of HEAD
and args.base, or one commit (args.commit) with its first parent, and returns the label of what it compared, the old
and new trees (tree.Tree) and the changes, sorted by path. Each Change holds its status, paths, kind and roles, both
texts, the changed line numbers and texts of the patch, its hunks and the lines whose words changed (word_changes:
not only their wrapping). parse_raw() and parse_patch() read the output of git diff --raw -z and git diff -U0. It
writes nothing: the working tree is read through a temporary index in a temporary folder of its own.

Alone, with the folder ./change-control/ on sys.path (repo: the top folder of the repository):

    from argparse import Namespace
    from change_control.changes import read_changes
    label, old, new, changes = read_changes('/srv/acme', Namespace(commit='HEAD', base=None), {})
    print(label)   # commit 9d7e8e1 against its first parent 4b1c2a0
    for change in changes:
        print(change.status, change.path, change.kind, sorted(change.roles), sorted(change.word_new))
"""

import collections
import difflib
import os
import re
import tempfile

from .common import git
from .kinds import kind_of, roles_of
from .patterns import OPTION, PUNCT
from .tree import Tree

EMPTY_TREE = '4b825dc642cb6eb9a060e54bf8d69288fbee4904'


class Change:
    """One changed path: its status, paths, kind, roles, both texts and the changed lines of the patch."""

    def __init__(self, status, path, old_path):
        """Start with the status from the raw diff; the rest is filled by read_changes."""
        self.status, self.path, self.old_path = status, path, old_path
        self.kind, self.roles = 'text', set()
        self.new_text = self.old_text = None
        self.new_lines, self.old_lines = [], []
        self.added, self.removed = [], []
        self.hunks = []
        self.word_new = set()
        self.word_old = set()
        self.word_tokens = []
        self.words_new = {}
        self.words_old = {}
        self.hunk_options_new = {}
        self.hunk_options_old = {}
        self.mode = None


def parse_raw(data):
    """The (status, path, old path, old mode, new mode) of each entry of `git diff --raw -z`."""
    fields, entries, i = data.decode('utf-8', 'replace').split('\0'), [], 0
    while i < len(fields) and fields[i]:
        meta = fields[i].lstrip(':').split()
        status = meta[4][0]
        if status in 'RC':
            entries.append((status, fields[i + 2], fields[i + 1], meta[0], meta[1]))
            i += 3
        else:
            entries.append((status, fields[i + 1], None, meta[0], meta[1]))
            i += 2
    return entries


def parse_patch(text):
    """For each new path of a `git diff -U0` patch: (new changed lines, old changed lines, added, removed texts,
    hunks), each hunk a dict of its new anchor line and its removed and added (line number, text)."""
    result, current, old_no, new_no, hunk = {}, None, 0, 0, None
    for line in text.split('\n'):
        if line.startswith('diff --git '):
            current = None
        elif line.startswith('+++ '):
            target = line[4:]
            current = target[2:] if target.startswith('b/') else None
            if current is not None:
                result.setdefault(current, ([], [], [], [], []))
        elif line.startswith('--- '):
            source = line[4:]
            if source.startswith('a/'):
                result.setdefault('\0old:' + source[2:], None)
        elif line.startswith('@@') and current is not None:
            m = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
            old_no, new_no = int(m.group(1)), int(m.group(3))
            hunk = {'anchor': max(new_no, 1), 'removed': [], 'added': []}
            result[current][4].append(hunk)
            if m.group(4) == '0':
                result[current][0].append(max(new_no, 1))
            if m.group(2) == '0':
                result[current][1].append(max(old_no, 1))
        elif current is not None and line.startswith('+'):
            result[current][0].append(new_no)
            result[current][2].append(line[1:])
            hunk['added'].append((new_no, line[1:]))
            new_no += 1
        elif current is not None and line.startswith('-'):
            result[current][1].append(old_no)
            result[current][3].append(line[1:])
            hunk['removed'].append((old_no, line[1:]))
            old_no += 1
    return {k: v for k, v in result.items() if v is not None}


def word_changes(change):
    """The lines whose words changed, not only their wrapping, on each side, and the changed words themselves."""
    for hunk in change.hunks:
        before = collections.Counter(o for _, t in hunk['removed'] for o in OPTION.findall(t))
        after = collections.Counter(o for _, t in hunk['added'] for o in OPTION.findall(t))
        differ = {o for o in set(before) | set(after) if before[o] != after[o]}
        for n, _ in hunk['added']:
            change.hunk_options_new[n] = differ
        for n, _ in hunk['removed']:
            change.hunk_options_old[n] = differ
        old = [(w, n) for n, t in hunk['removed'] for w in t.split()]
        new = [(w, n) for n, t in hunk['added'] for w in t.split()]
        matcher = difflib.SequenceMatcher(
            a=[w.strip(PUNCT) for w, _ in old], b=[w.strip(PUNCT) for w, _ in new], autojunk=False
        )
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                continue
            change.word_old |= {n for _, n in old[i1:i2]}
            change.word_new |= {n for _, n in new[j1:j2]}
            change.word_tokens += [w for w, _ in old[i1:i2]] + [w for w, _ in new[j1:j2]]
            for w, n in old[i1:i2]:
                change.words_old.setdefault(n, []).append(w)
            for w, n in new[j1:j2]:
                change.words_new.setdefault(n, []).append(w)
            if j1 == j2:
                change.word_new.add(new[j1 - 1][1] if j1 > 0 else hunk['anchor'])


def read_changes(repo, args, config):
    """The label of what is compared, the old and new trees, and the changes, each filled with its texts and lines."""
    if args.commit:
        rev = git(repo, 'rev-parse', '--verify', f'{args.commit}^{{commit}}').decode().strip()
        parents = git(repo, 'rev-list', '--parents', '-n', '1', rev).decode().split()[1:]
        old = parents[0] if parents else EMPTY_TREE
        label = f'commit {rev[:7]} against {"its first parent " + old[:7] if parents else "nothing (root)"}'
        old_tree, new_tree = Tree(repo, old), Tree(repo, rev)
        raw = git(repo, 'diff', '--raw', '-z', '-M', '--no-ext-diff', old, rev)
        patch = git(repo, 'diff', '-U0', '-M', '--no-color', '--no-ext-diff', old, rev)
    else:
        head = git(repo, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
        base = head
        label = f'working tree against HEAD {head[:7]}'
        if args.base:
            git(repo, 'rev-parse', '--verify', f'{args.base}^{{commit}}')
            base = git(repo, 'merge-base', 'HEAD', args.base).decode().strip()
            label = f'working tree against the merge base {base[:7]} of HEAD and {args.base}'
        old_tree, new_tree = Tree(repo, base), Tree(repo, None)
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(folder, 'index'))
            git(repo, 'read-tree', 'HEAD', env=env)
            git(repo, 'add', '-A', env=env)
            raw = git(repo, 'diff', '--cached', '--raw', '-z', '-M', '--no-ext-diff', base, env=env)
            patch = git(repo, 'diff', '--cached', '-U0', '-M', '--no-color', '--no-ext-diff', base, env=env)
    hunks = parse_patch(patch.decode('utf-8', 'replace'))
    changes = []
    for status, path, old_path, old_mode, new_mode in parse_raw(raw):
        change = Change(status, path, old_path if status in 'RC' else (path if status != 'A' else None))
        if status != 'D':
            change.new_text = new_tree.read(path)
        if change.old_path:
            change.old_text = old_tree.read(change.old_path)
        change.kind = kind_of(path, change.new_text if change.new_text is not None else change.old_text)
        change.roles = roles_of(path, change.kind, config)
        if old_mode != new_mode and status == 'M':
            change.mode = f'{old_mode} -> {new_mode}'
        lines = hunks.get(path, ([], [], [], [], []))
        change.new_lines, change.old_lines, change.added, change.removed, change.hunks = lines
        if status == 'D':
            change.removed = (change.old_text or '').split('\n')
        word_changes(change)
        changes.append(change)
    return label, old_tree, new_tree, sorted(changes, key=lambda c: c.path)

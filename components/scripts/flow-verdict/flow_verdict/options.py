"""How the arguments of a git command read: which commands may move a ref, and the options of each.

MOVERS are the git commands that may move a ref (every other one moves none); VALUED gives, for each, its options that
take a value in the next word (short letters, long names); BRANCH_LIST and TAG_LIST the options that make git branch
and git tag list instead of create. Options(args, short_valued, long_valued) splits the arguments of a command: flags
{name: [value or True]}, operands, and paths, the words after -- (None when there is no --); has() and value() read
them.

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.options import VALUED, Options
    opts = Options(['-u', 'origin', '--force', 'main'], *VALUED['push'])
    print(opts.has('force'), opts.operands, opts.paths)   # True ['origin', 'main'] None
"""

# The git commands that may move a ref; every other one moves none.
MOVERS = {
    'push',
    'fetch',
    'pull',
    'merge',
    'commit',
    'cherry-pick',
    'revert',
    'am',
    'rebase',
    'reset',
    'branch',
    'tag',
    'checkout',
    'switch',
    'worktree',
    'update-ref',
    'filter-branch',
    'filter-repo',
}
# The options of each command that take a value in the next word: (short letters, long names).
VALUED = {
    'push': ('o', {'repo', 'push-option', 'receive-pack', 'exec'}),
    'fetch': (
        'jo',
        {
            'depth',
            'deepen',
            'shallow-since',
            'shallow-exclude',
            'jobs',
            'upload-pack',
            'refmap',
            'server-option',
            'negotiation-tip',
        },
    ),
    'pull': (
        'jomFsX',
        {
            'depth',
            'deepen',
            'shallow-since',
            'shallow-exclude',
            'jobs',
            'upload-pack',
            'refmap',
            'server-option',
            'negotiation-tip',
            'strategy',
            'strategy-option',
        },
    ),
    'merge': ('mFsX', {'message', 'file', 'strategy', 'strategy-option', 'into-name'}),
    'commit': (
        'mFCct',
        {
            'message',
            'file',
            'reuse-message',
            'reedit-message',
            'fixup',
            'squash',
            'author',
            'date',
            'template',
            'trailer',
            'pathspec-from-file',
        },
    ),
    'cherry-pick': ('mX', {'mainline', 'strategy', 'strategy-option'}),
    'revert': ('mX', {'mainline', 'strategy', 'strategy-option'}),
    'am': ('', {'directory', 'exclude', 'include', 'patch-format', 'resolvemsg'}),
    'rebase': ('sXx', {'onto', 'strategy', 'strategy-option', 'exec'}),
    'reset': ('', {'pathspec-from-file'}),
    'branch': (
        'u',
        {'set-upstream-to', 'contains', 'no-contains', 'merged', 'no-merged', 'points-at', 'format', 'sort'},
    ),
    'tag': (
        'mFu',
        {
            'message',
            'file',
            'local-user',
            'contains',
            'no-contains',
            'merged',
            'no-merged',
            'points-at',
            'sort',
            'format',
            'trailer',
        },
    ),
    'checkout': ('bB', {'orphan'}),
    'switch': ('cC', {'create', 'force-create', 'orphan'}),
    'worktree': ('bB', {'reason'}),
    'update-ref': ('m', set()),
    'filter-branch': (
        'd',
        {
            'env-filter',
            'tree-filter',
            'index-filter',
            'parent-filter',
            'msg-filter',
            'commit-filter',
            'tag-name-filter',
            'subdirectory-filter',
            'original',
            'state-branch',
        },
    ),
    'filter-repo': ('', set()),
}
BRANCH_LIST = {
    'l',
    'list',
    'a',
    'all',
    'r',
    'remotes',
    'v',
    'vv',
    'show-current',
    'contains',
    'no-contains',
    'merged',
    'no-merged',
    'points-at',
    'format',
    'sort',
    'u',
    'set-upstream-to',
    'unset-upstream',
    'edit-description',
    'column',
    'no-column',
    'color',
}
TAG_LIST = {
    'l',
    'list',
    'n',
    'v',
    'verify',
    'contains',
    'no-contains',
    'merged',
    'no-merged',
    'points-at',
    'sort',
    'format',
    'column',
    'no-column',
    'color',
}


class Options:
    """The options of a git command: flags {name: [value or True]}, operands, and the words after --."""

    def __init__(self, args, short_valued='', long_valued=()):
        """Splits args; a short option of short_valued or a long one of long_valued takes the next word."""
        self.flags, self.operands, self.paths = {}, [], None
        index = 0
        while index < len(args):
            word = args[index]
            index += 1
            if self.paths is not None:
                self.paths.append(word)
            elif word == '--':
                self.paths = []
            elif word.startswith('--'):
                name, equal, value = word[2:].partition('=')
                if not equal and name in long_valued and index < len(args):
                    value, equal = args[index], '='
                    index += 1
                self.flags.setdefault(name, []).append(value if equal else True)
            elif word.startswith('-') and len(word) > 1:
                for position, char in enumerate(word[1:], 1):
                    if char in short_valued:
                        value = word[position + 1 :]
                        if not value and index < len(args):
                            value = args[index]
                            index += 1
                        self.flags.setdefault(char, []).append(value)
                        break
                    self.flags.setdefault(char, []).append(True)
            else:
                self.operands.append(word)

    def has(self, *names):
        """Whether one of the options was given."""
        return any(name in self.flags for name in names)

    def value(self, *names):
        """The last value given to one of the options (in the order of names); None when none was."""
        for name in names:
            values = [value for value in self.flags.get(name, []) if value is not True]
            if values:
                return values[-1]
        return None

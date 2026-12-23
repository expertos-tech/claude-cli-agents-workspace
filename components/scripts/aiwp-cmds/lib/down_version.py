#!/usr/bin/env python3
"""down_version: the version of each step of the way down of a fix, for publication.py's --down-program, and the merge
driver of a changelog for its --merge-config, both from the side's flow-bugfix.py (down-version, down-changelog). One
program for both sides: what differs is the series the profile names (a tag prefix and the changelog it versions).

Usage:
  down_version.py down --bugfix <file> --series <prefix>=<changelog>... --fix <tag>... --date <yyyy-mm-dd>
                       [--remote <name>] --repo <repo> --branch <branch> --commit <sha> [--carries <tag>]...
  down_version.py driver --bugfix <file> <base> <ours> <theirs> [<path>]

down: the step of the way down into <branch> whose commit is <sha> (a fast-forward: the commit it took; a merge: its
first parent the branch's old tip, its second the commit above). For each series a --fix tag belongs to (its name the
prefix then a digit), what the branch becomes (down-version, by the version tag of that series the step carries, else
the fix's, and by the changelog of the branch's old tip): a new candidate (its tag, with down-version's message), the
top title moved, or nothing. The changelog of a series is rebuilt by down-changelog (--fix the fix's own section,
--top and --date a new top version) when the step is a merge or its version moves, the tree of <sha> with it put in;
a changelog the fix versions no series of is merged by down-changelog alone. Prints the JSON object of --down-program:
{"tags": [...], "tree": <tree or null>, "say": [<one line per series>]}.
driver: the merge driver git runs (%O %A %B %P): the changelog of <ours> with the sections of <theirs> it lacks
(down-changelog with no option), written to <ours>; exit 1 when it cannot be made, a conflict as any other.
Exit: 0 done; 1 refused or failed (the reason on stderr); 2 a usage error.
Example: down_version.py driver --bugfix /srv/ws/scripts/flow-bugfix.py .merge_file_a .merge_file_b .merge_file_c
"""

import json
import os
import re
import subprocess
import sys
import tempfile


class Usage(Exception):
    """A usage error: exit 2."""


def git(repo, *words, data=None, env=None):
    """A git call in repo, captured; raises RuntimeError when it fails."""
    done = subprocess.run(['git', '-C', repo, *words], input=data, capture_output=True, text=True, env=env,
                          check=False)  # fmt: skip
    if done.returncode != 0:
        raise RuntimeError(f'git {words[0]}: {(done.stderr.strip().splitlines() or ["failed"])[0]}')
    return done.stdout


def bugfix(program, *words):
    """flow-bugfix.py <words>; (exit code, stdout, stderr)."""
    done = subprocess.run([sys.executable, '-I', program, *words], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    return done.returncode, done.stdout, done.stderr


def options(words, single, many):
    """The --<name> <value> options of words: single ones once, many ones repeatable; the rest returned."""
    found, rest = {name: [] for name in many}, []
    while words:
        word = words.pop(0)
        name = word[2:] if word.startswith('--') else None
        if name in single or name in many:
            if not words or not words[0]:
                raise Usage(f'{word} needs a value')
            value = words.pop(0)
            if name in many:
                found[name].append(value)
            elif name in found:
                raise Usage(f'{word} given twice')
            else:
                found[name] = value
        elif word.startswith('-'):
            raise Usage(f'unknown option: {word}')
        else:
            rest.append(word)
    return found, rest


def of_series(tags, prefix):
    """The tags of a series: the name is the prefix then a digit."""
    return [tag for tag in tags if re.match(re.escape(prefix) + r'[0-9]', tag)]


def shown(repo, rev, path):
    """The text of path at rev, or None when rev lacks it."""
    done = subprocess.run(['git', '-C', repo, 'show', f'{rev}:{path}'], capture_output=True, text=True, check=False)
    return done.stdout if done.returncode == 0 else None


def tree_with(repo, commit, files):
    """The tree of commit with each (path, text) of files put in it, through a temporary index."""
    folder = tempfile.mkdtemp(prefix='aiwp-down-')
    try:
        env = {**os.environ, 'GIT_INDEX_FILE': os.path.join(folder, 'index')}
        git(repo, 'read-tree', commit, env=env)
        for path, text in files:
            blob = git(repo, 'hash-object', '-w', '--no-filters', '--stdin', data=text).strip()
            mode = (git(repo, 'ls-tree', commit, '--', path).split() or ['100644'])[0]
            git(repo, 'update-index', '--add', '--cacheinfo', f'{mode},{blob},{path}', env=env)
        return git(repo, 'write-tree', env=env).strip()
    finally:
        for name in os.listdir(folder):
            os.unlink(os.path.join(folder, name))
        os.rmdir(folder)


def merged_changelog(program, ours, theirs, *words):
    """down-changelog <words> of two texts; the text it prints. Raises RuntimeError with its reason."""
    folder = tempfile.mkdtemp(prefix='aiwp-down-')
    try:
        paths = []
        for name, text in (('ours.md', ours), ('theirs.md', theirs)):
            paths.append(os.path.join(folder, name))
            with open(paths[-1], 'w', encoding='utf-8', newline='') as handle:
                handle.write(text)
        code, out, err = bugfix(program, 'down-changelog', *words, *paths)
        if code != 0:
            raise RuntimeError(f'down-changelog: {(err.strip().splitlines() or ["failed"])[0]}')
        return out
    finally:
        for name in os.listdir(folder):
            os.unlink(os.path.join(folder, name))
        os.rmdir(folder)


def label_of(tag, prefix):
    """The label of a version tag: its name with no prefix (v1.4.7 -> 1.4.7)."""
    return tag[len(prefix) :]


def step(args, carries):
    """The answer of one step (down)."""
    repo, branch, commit, program = args['repo'], args['branch'], args['commit'], args['bugfix']
    parents = git(repo, 'rev-list', '--parents', '-n', '1', commit).split()[1:]
    remote = args.get('remote', '')
    if len(parents) == 2:
        below, above, merge = parents[0], parents[1], True
    else:
        name = f'refs/remotes/{remote}/{branch}' if remote else f'refs/heads/{branch}'
        below, above, merge = git(repo, 'rev-parse', '--verify', name).strip(), commit, False
    tags, say, files, versioned = [], [], [], set()
    for pair in args['series']:
        prefix, _, changelog = pair.partition('=')
        fixes = of_series(args['fix'], prefix)
        if not fixes:
            continue
        versioned.add(changelog)
        carried = (of_series(carries, prefix) or fixes)[0]
        ours = shown(repo, below, changelog)
        words = ['down-version', '--repo', repo, '--lower', branch, '--fix', carried, '--remote', remote,
                 '--prefix', prefix]  # fmt: skip
        folder = tempfile.mkdtemp(prefix='aiwp-down-')
        try:
            if ours is not None:
                path = os.path.join(folder, 'CHANGELOG.md')
                with open(path, 'w', encoding='utf-8', newline='') as handle:
                    handle.write(ours)
                words += ['--changelog', path]
            code, out, err = bugfix(program, *words)
        finally:
            for name in os.listdir(folder):
                os.unlink(os.path.join(folder, name))
            os.rmdir(folder)
        if code != 0:
            raise RuntimeError(f'down-version {branch} {carried}: {(err.strip().splitlines() or ["failed"])[0]}')
        action, tag, label, message = (out.rstrip('\n').split('\t') + ['-'] * 4)[:4]
        top = []
        if action == 'tag':
            tags.append({'name': tag, 'message': message})
            top = ['--top', label, '--date', args['date']]
        elif action == 'title':
            top = ['--top', label, '--date', args['date']]
        say.append(f'version: the way down into {branch}: {action} ({message})')
        theirs = shown(repo, above, changelog)
        if theirs is None or (not merge and not top):
            continue
        fix = label_of(fixes[0], prefix)
        named = f'## [{fix}]' in theirs
        files.append((changelog, merged_changelog(program, ours or theirs, theirs, *(['--fix', fix] if named else []),
                                                  *top)))  # fmt: skip
    if merge:
        for pair in args['series']:
            changelog = pair.partition('=')[2]
            if changelog in versioned:
                continue
            ours, theirs = shown(repo, below, changelog), shown(repo, above, changelog)
            if theirs is not None and ours is not None:
                files.append((changelog, merged_changelog(program, ours, theirs)))
    tree = tree_with(repo, commit, files) if files else None
    return {'tags': tags, 'tree': tree, 'say': say}


def down(words):
    """The down mode."""
    args, rest = options(words, ('bugfix', 'date', 'remote', 'repo', 'branch', 'commit'), ('series', 'fix', 'carries'))
    if rest:
        raise Usage(f'unexpected argument: {rest[0]}')
    for name in ('bugfix', 'date', 'repo', 'branch', 'commit'):
        if not args.get(name):
            raise Usage(f'down needs --{name}')
    if not args['series'] or not args['fix']:
        raise Usage('down needs --series <prefix>=<changelog> and --fix <tag>')
    if any(not pair.partition('=')[0] or not pair.partition('=')[2] for pair in args['series']):
        raise Usage('--series is <prefix>=<changelog>')
    print(json.dumps(step(args, args['carries'])))
    return 0


def driver(words):
    """The driver mode."""
    args, rest = options(words, ('bugfix',), ())
    if not args.get('bugfix') or len(rest) not in (3, 4):
        raise Usage('driver --bugfix <file> <base> <ours> <theirs> [<path>]')
    with open(rest[1], encoding='utf-8', newline='') as handle:
        ours = handle.read()
    with open(rest[2], encoding='utf-8', newline='') as handle:
        theirs = handle.read()
    text = merged_changelog(args['bugfix'], ours, theirs)
    with open(rest[1], 'w', encoding='utf-8', newline='') as handle:
        handle.write(text)
    return 0


def main(argv):
    """Runs one mode; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        if argv[:1] == ['down']:
            return down(argv[1:])
        if argv[:1] == ['driver']:
            return driver(argv[1:])
        raise Usage('down_version.py down|driver ... (--help)')
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except (RuntimeError, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

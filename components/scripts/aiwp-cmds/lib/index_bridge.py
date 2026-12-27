#!/usr/bin/env python3
"""index_bridge: the index program of a side, in the terms workbranch asks it.

Usage: index_bridge.py --profile <file> <arguments of the index program>
       index_bridge.py --profile <file> merge-driver <base> <ours> <theirs> <path>

The program is the one the profile's caller.programs.index names; it keeps its data, its rules and its output. Two
kinds of call:

  a person's   the word --plain before the command (aiwp-cmds.sh index gives it): the arguments go on as they are,
               with the options caller.index gives that command (its key), before it, and, for status with no
               --language, the "language" of the settings file caller.language names; output and exit unchanged.
               merge-driver, git's, goes on as it is too
  workbranch's any other: the arguments and the output are put in the terms of the component's contract:
                 steps-left   one "<id> <status>" line per step left
                 drop         "moved: <item> <field> <name> -> <by>" per reference moved
                 archive      "moved: <item> <from> -> <to> (<path>)"; --dry-run runs on a copy of the data root
                 shape        several --set in one; --to <kind>=<status> as --to <status>; --set steps as the shape of
                              that commit's title (--step, --reset, --steps, each alone); --new-file
                              <collection>/README.md as --readme; a drop with its reason and substitute in one commit
                              (--set reason, --set by, --references) as the drop alone, and what the program refuses
                              then is accepted only when it is those fields, or a reference its own drop moves the
                              same way on the parent
                 steps-reset  --keep <id>... as --at <repo>=<path>,... of the work that records the request
                 show, set    the names of repositories: a path name (acme--billing-api) in workbranch, the path of
                              the repository (acme/billing-api) in the index
                 merge-driver <base> <ours> <theirs>, after --root: with the path the program asks, its conflicts as
                              "conflict: <what>"

On the data root of a path of a work (data_root in work), the program is that path's own copy, the code a merge judges,
but for its check after a merge and git's merge-driver, which stay the root's; a path with no copy is refused.
Exit: the program's; 1 a path with no copy of it; 2 a usage error.
"""

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402

COLLECTIONS = ('requests', 'plans', 'archive')
VALUED = ('--root', '--group-alias', '--self-repo', '--run-command', '--plan-command', '--works-source',
          '--close-command', '--index-command')  # fmt: skip
ARCHIVE_FROM = {'request': 'main', 'plan': 'promoted'}
ARCHIVED = re.compile(r'archived: (?P<kind>request|plan):(?P<name>\S+) (?P<path>\S+)')
REFERENCED = re.compile(r'referenced by: (?P<item>\S+) \((?P<field>after|notWith)\), now (?P<by>\S+)')
STEP_TITLE = re.compile(r'step (?P<id>\S+) of ')
DROP_FIELDS = ('reason', 'by')
SHAPE_FAIL = re.compile(r'\s*(?:refused: |error: )?FAIL shape: (?P<what>.+)')
OTHER_ENTRY = re.compile(r'(?P<item>\S+): its entry changed, and it is not an item of this operation')
SHAPE_NAMED = re.compile(r'(?P<sha>[0-9a-f]{12}) is not that operation alone:')
OWN_FIELD = re.compile(r'(?P<item>\S+): field (?P<field>\S+) changed ')
CONFLICT = re.compile(r'  (?!ours \(HEAD\) is left)(.+)')
HELD = {'missing': 'not in {status} yet', 'not found': 'no such repository or commit here'}
RESET_TITLE = re.compile(r'reset steps of |steps of \S+ reset')


def split(arguments):
    """(the global options but --dry-run and --plain, dry run, plain, the command and its arguments)."""
    words, options, dry, plain = list(arguments), [], False, False
    while words and words[0].startswith('--'):
        word = words.pop(0)
        if word == '--dry-run':
            dry = True
        elif word == '--plain':
            plain = True
        else:
            options.append(word)
            if word in VALUED and words:
                options.append(words.pop(0))
    return options, dry, plain, words


def root_of(options):
    """The data root of the global options; raises caller.Usage when none is given."""
    if '--root' not in options:
        raise caller.Usage('--root <data root> is required')
    return options[options.index('--root') + 1]


def workspace_of(profile, data):
    """The folder whose projects/ (and its own folders) hold the repositories a request names, for reached: above the
    side's data root in its checkout when that root is in a repository of its own (data_root "own"), since workbranch
    may run a transition on a temporary clone of it; else the folder above the data root given (data)."""
    own = profile.data.get('data_root') or {}
    if own.get('in') == 'own' and own.get('repository'):
        return os.path.dirname(os.path.normpath(os.path.join(profile.path(own['repository']), own.get('path') or '.')))
    return os.path.dirname(data)


def program_of(profile, options, words, plain):
    """The index program of one call: the side's; on the data root of a path of a work, the copy that path holds, except
    for the check workbranch runs after a merge. Raises caller.Refused for a path with no copy."""
    program = profile.program('index')
    kept = (profile.data.get('data_root') or {}).get('in') != 'work' or (words[0] == 'check' and not plain)
    if kept or '--root' not in options:
        return program
    works = os.path.realpath(profile.works)
    parts = os.path.relpath(os.path.realpath(root_of(options)), works).split(os.sep)
    if parts[0] == os.pardir or len(parts) < 2:
        return program
    rel = os.path.relpath(os.path.realpath(program), profile.root)
    own = os.path.join(works, parts[0], parts[1], rel)
    if not os.path.isfile(own):
        raise caller.Refused(f'{rel} not found in {"/".join(parts[:2])}')
    return own


def language_words(profile, words):
    """The --language of status from the settings file of the profile's caller; [] for another command, a call that
    gives its own, or a file with no language."""
    source = profile.caller.get('language')
    if words[:1] != ['status'] or not source or any(w == '--language' or w.startswith('--language=') for w in words):
        return []
    try:
        with open(profile.path(source), encoding='utf-8') as handle:
            value = json.load(handle).get('language')
    except (OSError, ValueError, AttributeError):
        return []
    return ['--language', value.strip()] if isinstance(value, str) and value.strip() else []


def plain_works(text):
    """The JSON list of the open works with each request by its name and each clone by the name of its path, as the
    side's programs take them (workbranch says request:<name> and the absolute path); text itself when it is no such
    list."""
    try:
        works = json.loads(text)
    except ValueError:
        return text
    if not isinstance(works, list) or not all(isinstance(work, dict) for work in works):
        return text
    plain = []
    for work in works:
        turned = dict(work)
        if isinstance(work.get('request'), str):
            turned['request'] = work['request'].removeprefix('request:')
        if isinstance(work.get('clones'), list):
            turned['clones'] = [os.path.basename(path) if isinstance(path, str) else path for path in work['clones']]
        plain.append(turned)
    return json.dumps(plain)


def with_plain_works(words):
    """The words of a status with the value of its --works in the side's terms."""
    if words[:1] != ['status'] or '--works' not in words[:-1]:
        return words
    at = words.index('--works') + 1
    return [*words[:at], plain_works(words[at]), *words[at + 1 :]]


class Names:
    """The names of repositories: the path name workbranch uses and the path the index records."""

    def __init__(self, profile):
        """Keeps the base folders of the profile (none: a name is the same on both sides)."""
        self.bases = [profile.path(base) for base in profile.data.get('bases') or []]

    def recorded(self, name):
        """The name the index records for a path name: the repository's path below its base folder."""
        for base in self.bases:
            for rel in (name, name.replace('--', '/')):
                if os.path.lexists(os.path.join(base, rel, '.git')):
                    return rel
        return name

    def path_name(self, name):
        """The path name of a recorded name."""
        return name.replace('/', '--') if self.bases else name

    def entries(self, value, turn):
        """A list of {"name", ...} with each name turned; any other value as it is."""
        if not isinstance(value, list):
            return value
        return [{**e, 'name': turn(e['name'])} if isinstance(e, dict) and isinstance(e.get('name'), str) else e
                for e in value]  # fmt: skip

    def field(self, word):
        """A <field>=<value> word of set: the names of repos, base and sha as the index records them."""
        key, sep, value = word.partition('=')
        if not sep or key not in ('repos', 'base', 'sha'):
            return word
        try:
            entries = json.loads(value)
        except ValueError:
            return word
        return f'{key}={json.dumps(self.entries(entries, self.recorded), separators=(",", ":"))}'

    def shown(self, text):
        """The output of show --json with the names as workbranch uses them; text itself when it is no such JSON."""
        try:
            data = json.loads(text)
            item = data['item']
        except (ValueError, KeyError, TypeError):
            return text
        for holder in [data, item, *(s for s in item.get('steps') or [] if isinstance(s, dict))]:
            for key in ('repos', 'base', 'sha'):
                if key in holder:
                    holder[key] = self.entries(holder[key], self.path_name)
        return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def title_of(data, commit):
    """The title of a commit of the repository holding the data root ('' when it cannot be read)."""
    done = subprocess.run(['git', '-C', data, 'log', '-1', '--format=%s', commit, '--'], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    return done.stdout.strip() if done.returncode == 0 else ''


def git_out(data, *args, env=None):
    """The output of a git command in the repository of the data root; raises Refused when it fails."""
    done = subprocess.run(['git', '-C', data, *args], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          check=False, env=env)  # fmt: skip
    if done.returncode != 0:
        raise caller.Refused(f'shape --root-only: git {args[0]}: {done.stderr.strip() or done.returncode}')
    return done.stdout.strip()


def root_only(data, commit):
    """shape --root-only, which the program of today does not take: a commit of no ref with the commit's parent and the
    commit's data root alone, its title and message the commit's, so a path the commit changed outside the data root
    (a version commit's) is not judged. The commit itself where the data root is the top of its repository."""
    prefix = git_out(data, 'rev-parse', '--show-prefix').rstrip('/')
    if not prefix:
        return commit
    parent = git_out(data, 'rev-parse', '--verify', '-q', f'{commit}^')
    with tempfile.TemporaryDirectory(prefix='aiwp-index-') as folder:
        env = {**os.environ, 'GIT_INDEX_FILE': os.path.join(folder, 'index')}
        git_out(data, 'read-tree', parent, env=env)
        git_out(data, 'rm', '-r', '-q', '-f', '--cached', '--ignore-unmatch', '--', f':(top){prefix}', env=env)
        if git_out(data, 'ls-tree', '--full-tree', commit, '--', prefix):
            git_out(data, 'read-tree', f'--prefix={prefix}/', f'{commit}:{prefix}', env=env)
        tree = git_out(data, 'write-tree', env=env)
    message, name, mail = git_out(data, 'log', '-1', '--format=%B%x00%an%x00%ae', commit).split('\0')
    who = {'GIT_AUTHOR_NAME': name, 'GIT_AUTHOR_EMAIL': mail, 'GIT_COMMITTER_NAME': name, 'GIT_COMMITTER_EMAIL': mail}
    return git_out(data, 'commit-tree', tree, '-p', parent, '-m', message.strip() or 'release',
                   env={**os.environ, **who})  # fmt: skip


def shape(words, title):
    """The arguments of the side's shape for those of workbranch (words, after the command): title is the commit's."""
    out, fields, targets, readme = [], [], [], False
    rest = list(words)
    while rest:
        word = rest.pop(0)
        if word in ('--set', '--to', '--references', '--new-file'):
            if not rest:
                raise caller.Usage(f'shape: {word} needs a value')
            value = rest.pop(0)
            if word == '--set':
                fields.append(value)
            elif word == '--to':
                targets.append(value.rpartition('=')[2])
            elif word == '--new-file':
                if value != 'archive/README.md':
                    raise caller.Usage(f'shape: --new-file {value}: only archive/README.md is a file of a commit')
                readme = True
        else:
            out.append(word)
    if len(set(targets)) > 1:
        raise caller.Usage(f'shape: items moved to different statuses: {", ".join(targets)}')
    if fields == ['steps']:
        step = STEP_TITLE.search(title)
        change = ['--step', step.group('id')] if step else ['--reset'] if RESET_TITLE.search(title) else ['--steps']
        return [*(word for word in out if word != '--edited'), *change]
    return [*out, *(['--to', targets[0]] if targets else []), *(['--set', ','.join(fields)] if fields else []),
            *(['--readme'] if readme else [])]  # fmt: skip


def without_set(words):
    """The arguments of the program's shape without --set and its value."""
    at = words.index('--set') if '--set' in words else len(words)
    return [*words[:at], *words[at + 2 :]]


def drop_of(words):
    """What a shape of a drop in one commit asks beyond the drop: {"fields": those of reason and by, "references": the
    substitute or None}; None for any other shape."""
    given = {'--set': [], '--to': [], '--references': []}
    for option, value in zip(words, words[1:]):
        if option in given:
            given[option].append(value)
    fields = set(given['--set'])
    if [value.rpartition('=')[2] for value in given['--to']] != ['dropped'] or not fields <= set(DROP_FIELDS):
        return None
    if not fields and not given['--references']:
        return None
    return {'fields': fields, 'references': given['--references'][-1] if given['--references'] else None}


def beyond_the_drop(text, item, fields):
    """The other items whose entries the program says changed, when every failure it names is one of those or a field of
    the drop itself (fields, of item); None when it refuses anything else."""
    others = []
    for line in text.splitlines():
        found = SHAPE_FAIL.fullmatch(line)
        if not found:
            continue
        other = OTHER_ENTRY.fullmatch(found['what'])
        field = OWN_FIELD.match(found['what'])
        if other:
            others.append(other['item'])
        elif not (field and field['item'].partition(':')[2] == item.rpartition(':')[2] and field['field'] in fields):
            return None
    return others


def entries_of(texts):
    """{<kind>:<name>: its entry} of the index files given as text."""
    return {f'{entry["kind"]}:{entry["name"]}': entry for text in texts for entry in json.loads(text)['items']}


def archive_lines(text):
    """The output of archive as lines "moved: <item> <from> -> archived (<path>)"."""
    lines = []
    for line in text.splitlines():
        found = ARCHIVED.fullmatch(line)
        lines.append(f'moved: {found["kind"]}:{found["name"]} {ARCHIVE_FROM[found["kind"]]} -> archived '
                     f'({found["path"]})' if found else line)  # fmt: skip
    return ''.join(f'{line}\n' for line in lines)


def drop_lines(text, name):
    """The output of drop of name, each reference moved as "moved: <item> <field> <name> -> <by>"."""
    lines = []
    for line in text.splitlines():
        found = REFERENCED.fullmatch(line)
        lines.append(f'moved: {found["item"]} {found["field"]} {name} -> {found["by"]}' if found else line)
    return ''.join(f'{line}\n' for line in lines)


def left_lines(text):
    """The output of steps-left --json as one "<id> <status>" line per step left."""
    return ''.join(f'{step["id"]} {step["status"]}\n' for step in json.loads(text).get('left') or [])


def paths_of(profile, name):
    """The paths of the work that records request:<name>, or [] when none does."""
    for record in sorted(glob.glob(os.path.join(glob.escape(profile.works), '*', '.request'))):
        with open(record, encoding='utf-8') as handle:
            recorded = os.path.basename(handle.read().strip()).partition(':')
        if re.sub(r'\.md$', '', recorded[2] or recorded[0]) == name:
            work = os.path.dirname(record)
            return [os.path.join(work, entry) for entry in sorted(os.listdir(work))
                    if os.path.lexists(os.path.join(work, entry, '.git'))]  # fmt: skip
    return []


def entries_in(file):
    """The entries an index file holds, [] for a file that cannot be read or is no index."""
    try:
        with open(file, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return []
    items = data.get('items') if isinstance(data, dict) else None
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def merged_path(files):
    """The path of an index file the side's program asks with a merge of three files (<collection>/index.json): the
    folder of the first named for a collection; else the collection the entries of a side name in their path
    (<data root>/<collection>/...), as a merge in folders of the caller's own names none; else that folder."""
    first = os.path.abspath(files[0])
    rel = os.path.relpath(first, os.path.dirname(os.path.dirname(first)))
    if rel.split(os.sep)[0] in COLLECTIONS:
        return rel
    for file in files:
        for item in entries_in(file):
            parts = str(item.get('path', '')).split('/')
            if len(parts) > 2 and parts[1] in COLLECTIONS:
                return f'{parts[1]}/index.json'
    return rel


class Bridge:
    """One call of the index program of a side."""

    def __init__(self, profile, options, program=None):
        """Keeps the program (default: the side's), the global options and the names of the repositories."""
        self.profile, self.options = profile, options
        self.program = [sys.executable, '-I', '-B', program or profile.program('index')]
        self.names = Names(profile)

    def ask(self, words, options=None):
        """Runs the program and returns its CompletedProcess (text, captured)."""
        return subprocess.run([*self.program, *(self.options if options is None else options), *words],
                              capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)  # fmt: skip

    def dry_archive(self, words):
        """archive on a copy of the collections of the data root, removed after."""
        data = os.path.realpath(root_of(self.options))
        with tempfile.TemporaryDirectory(prefix='aiwp-index-') as folder:
            copy = os.path.join(folder, os.path.basename(data))
            os.mkdir(copy)
            for entry in COLLECTIONS:
                if os.path.isdir(os.path.join(data, entry)):
                    shutil.copytree(os.path.join(data, entry), os.path.join(copy, entry), symlinks=True)
            options = list(self.options)
            options[options.index('--root') + 1] = copy
            return self.ask(words, options)

    def reached(self, words):
        """reached <status> --at <repo>=<rev>[,...] [--left] [--in <commit>] [--json]: the program's reached --json (its
        rows, one per request in the status before), as {"items": [the requests reached], "left": [{"item", "why"}]};
        with --in, judged on the index as that commit of the data root's repository holds it (a worktree of it,
        removed after)."""
        found, rest, given = {}, [], list(words[1:])
        while given:
            word = given.pop(0)
            if word in ('--at', '--in'):
                found[word] = given.pop(0) if given else ''
            elif word in ('--left', '--json'):
                found[word] = True
            elif word.startswith('--'):
                raise caller.Usage(f'reached: unknown option {word}')
            else:
                rest.append(word)
        if len(rest) != 1:
            raise caller.Usage('reached <status> --at <repo>=<rev>[,...] [--left] [--in <commit>] [--json]')
        asked = ['reached', rest[0], *(['--at', found['--at']] if found.get('--at') else []), '--json']
        if found.get('--in'):
            done = self.reached_in(asked, found['--in'])
        else:
            data = os.path.realpath(root_of(self.options))
            done = self.ask([*asked, '--workspace', workspace_of(self.profile, data)])
        if done.returncode != 0:
            return done
        try:
            rows = json.loads(done.stdout)
        except ValueError as error:
            raise caller.Refused(f'reached gave no rows: {error}') from error
        items, left = [], []
        for row in rows:
            if row.get('reached'):
                items.append({'kind': 'request', 'name': row.get('name')})
                continue
            states = row.get('repos') or []
            held = [f'{s.get("name")} ({HELD[s["state"]].format(status=rest[0])})' for s in states
                    if s.get('state') in HELD]  # fmt: skip
            if not states:
                why = 'no repos recorded'
            elif all(s.get('state') is None for s in states):
                why = f'no {rest[0]}, its repositories of custom/ go to main'
            elif held:
                why = ', '.join(held)
            else:
                why = 'every repository is outside the git flow'
            left.append({'item': f'request:{row.get("name")}', 'why': why})
        data = {'items': items, **({'left': left} if found.get('--left') else {})}
        return subprocess.CompletedProcess(done.args, 0, json.dumps(data, ensure_ascii=False) + '\n', done.stderr)

    def reached_in(self, asked, commit):
        """The program's reached on the data root as a commit of its repository holds it: a detached worktree of that
        commit, its repositories found from the workspace of the side's data root (workspace_of)."""
        data = os.path.realpath(root_of(self.options))
        top = subprocess.run(['git', '-C', data, 'rev-parse', '--show-toplevel'], capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, check=False)  # fmt: skip
        if top.returncode != 0:
            raise caller.Refused(f'--in {commit}: the data root {data} is in no git repository')
        top = os.path.realpath(top.stdout.strip())
        with tempfile.TemporaryDirectory(prefix='aiwp-index-') as folder:
            tree = os.path.join(folder, os.path.basename(top))
            made = subprocess.run(['git', '-C', top, 'worktree', 'add', '-q', '--detach', tree, commit],
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)  # fmt: skip
            if made.returncode != 0:
                raise caller.Refused(f'--in {commit}: {made.stderr.strip()}')
            try:
                options = list(self.options)
                options[options.index('--root') + 1] = os.path.join(tree, os.path.relpath(data, top))
                return self.ask([*asked, '--workspace', workspace_of(self.profile, data)], options)
            finally:
                subprocess.run(['git', '-C', top, 'worktree', 'remove', '--force', tree], capture_output=True,
                               stdin=subprocess.DEVNULL, check=False)  # fmt: skip

    def index_files(self, data, commit):
        """{<collection>/index.json: its text} of the data root (a folder of a repository) in a commit."""
        found = {}
        for name in (f'{entry}/index.json' for entry in COLLECTIONS):
            done = subprocess.run(['git', '-C', data, 'show', f'{commit}:./{name}'], capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL, check=False)  # fmt: skip
            if done.returncode == 0:
                found[name] = done.stdout
        return found

    def drop_again(self, item, by, before):
        """The entries the program's own drop of item, replaced by by, leaves from the index files of a commit (before),
        run on a copy that holds them and an empty file per item."""
        with tempfile.TemporaryDirectory(prefix='aiwp-index-') as folder:
            copy = os.path.join(folder, os.path.basename(os.path.realpath(root_of(self.options))))
            files = dict(before)
            for entry in entries_of(before.values()).values():
                parts = str(entry.get('path')).split('/')[-3:]
                if os.pardir not in parts:
                    files[os.path.join(*parts)] = ''
            for name, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(copy, name)), exist_ok=True)
                with open(os.path.join(copy, name), 'w', encoding='utf-8') as handle:
                    handle.write(text)
            options = list(self.options)
            options[options.index('--root') + 1] = copy
            if self.ask(['drop', item, '--by', by], options).returncode != 0:
                return {}
            texts = []
            for name in before:
                with open(os.path.join(copy, name), encoding='utf-8') as handle:
                    texts.append(handle.read())
            return entries_of(texts)

    def drop_shape(self, words):
        """shape of a drop whose reason, substitute and moved references are in its one commit: the program's shape of
        the drop alone, its refusal kept unless all it names is what the drop itself writes."""
        asked, commit, item = drop_of(words), words[1], words[2]
        done = self.ask(['shape', *without_set(shape(words[1:], ''))])
        others = beyond_the_drop(done.stderr, item, asked['fields']) if done.returncode == 1 else None
        if others is None or not SHAPE_NAMED.search(done.stderr):
            return done
        data = root_of(self.options)
        after = entries_of(self.index_files(data, commit).values())
        if asked['references'] and (after.get(item) or {}).get('by') != asked['references']:
            return done
        if others:
            if not asked['references']:
                return done
            again = self.drop_again(item, asked['references'], self.index_files(data, f'{commit}^'))
            if any(other not in again or again[other] != after.get(other) for other in others):
                return done
        sha = SHAPE_NAMED.search(done.stderr).group('sha')
        return subprocess.CompletedProcess(done.args, 0, f'shape: ok {sha} ({item})\n', '')

    def reset_words(self, words):
        """steps-reset <item> [--keep <id>...] as steps-reset <item> --at <repo>=<path>,...: the side finds the steps
        the work lacks from its paths."""
        name = words[1].partition(':')[2] or words[1]
        pairs = [f'{self.names.recorded(os.path.basename(path))}={path}' for path in paths_of(self.profile, name)]
        if not pairs:
            raise caller.Refused(f'no work records request:{name}: its steps cannot be compared with a work branch')
        return ['steps-reset', words[1], '--at', ','.join(pairs)]

    def merge(self, words):
        """merge-driver on three files: (exit code, no output, its conflicts one per line)."""
        if len(words) != 4:
            raise caller.Usage('merge-driver <base> <ours> <theirs>')
        done = self.ask([*words, merged_path(words[1:])], [])
        lines = [CONFLICT.fullmatch(line) for line in done.stderr.splitlines()]
        said = ''.join(f'conflict: {line[1]}\n' for line in lines if line)
        return done.returncode, '', said or done.stderr

    def answer(self, words, dry):
        """Runs one call of workbranch: (exit code, its output in the component's terms, its stderr)."""
        command = words[0]
        if command == 'merge-driver':
            return self.merge(words)
        if command == 'shape' and len(words) > 2 and drop_of(words) and not dry:
            done = self.drop_shape(words)
            return done.returncode, done.stdout, done.stderr
        if command == 'shape' and len(words) > 1 and '--root-only' in words and not dry:
            words = [word for word in words if word != '--root-only']
            words[1] = root_only(root_of(self.options), words[1])
        if command == 'shape' and len(words) > 1:
            words = ['shape', *shape(words[1:], title_of(root_of(self.options), words[1]))]
        elif command == 'set':
            words = [self.names.field(word) for word in words]
        elif command == 'steps-reset' and len(words) > 1 and '--at' not in words:
            words = self.reset_words(words)
        elif command == 'steps-left' and '--json' not in words:
            words = [*words, '--json']
        elif command == 'reached' and not dry:
            done = self.reached(words)
            return done.returncode, done.stdout, done.stderr
        if dry and command != 'archive':
            raise caller.Usage(f'--dry-run: only archive runs dry, not {command}')
        done = self.dry_archive(words) if dry else self.ask(words)
        text = done.stdout
        if command == 'steps-left' and done.returncode in (0, 1) and text:
            text = left_lines(text)
        elif command == 'archive' and done.returncode == 0:
            text = archive_lines(text)
        elif command == 'drop' and done.returncode == 0:
            text = drop_lines(text, words[1].partition(':')[2] or words[1])
        elif command == 'show' and '--json' in words and done.returncode == 0:
            text = self.names.shown(text)
        return done.returncode, text, done.stderr


def main(argv):
    """Runs one call; returns the exit code."""
    try:
        if len(argv) < 3 or argv[0] != '--profile':
            raise caller.Usage('index_bridge.py --profile <file> <arguments of the index program> (--help)')
        profile = caller.Profile(argv[1])
        arguments = argv[2:]
        options, dry, plain, words = split(arguments)
        program = program_of(profile, options, words or [''], plain)
        if arguments[0] == 'merge-driver' or plain or not words:
            extra = profile.section('index').get(words[0]) or [] if plain and words else []
            words += language_words(profile, words) if plain else []
            words = with_plain_works(words)
            sys.stdout.flush()
            os.execv(sys.executable, [sys.executable, '-I', '-B', program, *options, *extra, *words])
        code, out, err = Bridge(profile, options, program).answer(words, dry)
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except caller.Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1
    sys.stdout.write(out)
    sys.stdout.flush()
    sys.stderr.write(err)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

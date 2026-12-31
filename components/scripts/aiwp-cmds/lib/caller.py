#!/usr/bin/env python3
"""caller: the fields of a profile that belong to aiwp-cmds.sh (its "caller" object), read for the command and its
bridges. The other fields of the same file are workbranch's.

Usage:
  caller.py <profile> settings                       the facts the command needs, one <name>=<value> shell assignment
                                                     per line, each value quoted for the shell
  caller.py <profile> argv <name>                    the argv of a command of one side (commands.<name>), one word per
                                                     NUL-ended field; exit 1: the profile names none
  caller.py <profile> repositories <repo>...         the repositories of an open, as the JSON list of their absolute
                                                     paths, each the top of a git work tree, repeated ones once; one
                                                     reached by a link to another place is given by its link
  caller.py <profile> target <text>                  <work> or <work>/<path name> of a target given as either, as a
                                                     path from the works folder's root or as an absolute path
  caller.py <profile> judged <work>[/<path name>]    the sha the gate judged, from the first file of caller.judged that
                                                     the work folder holds; nothing when the profile names none, or when
                                                     the branch is one merge_refused names: merged refuses it
  caller.py <profile> usage                          the usage text of this profile

Every place comes from the profile: a relative path is relative to its root, the root to the profile's folder. The
words of an argv take the placeholders {root}, {works}, {scripts} (the components' folder), {command} (the folder of
this command, for its own scripts alone), {profile}, {remote} (the profile's remote) and {agent_env} (the name of the
variable that says an agent runs it, empty when the profile names none); the word @<name> stands for the list
words.<name>, for what several argvs begin with.
Exit: 0 done; 1 a refusal (a repository that is not there, a command the profile lacks); 2 a usage error, a profile
that cannot be read or holds a wrong field.
"""

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

COMMAND_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USAGE_FILE = os.path.join(COMMAND_FOLDER, 'usage.txt')
FIELDS = ('scripts', 'session_env', 'language', 'judged', 'repositories', 'programs', 'index', 'secret_scan',
          'points', 'commands', 'once', 'words', 'usage', 'pre_adoption', 'publication')  # fmt: skip
POINTS = ('after_open', 'before_close', 'status', 'status_all')
PROGRAMS = ('git_flow', 'index', 'session_names')
PLACEHOLDER = re.compile(r'\{([a-z_]+)\}')


class Usage(Exception):
    """A usage error or a wrong profile: exit 2."""


class Refused(Exception):
    """A refusal: exit 1."""


def series_shape(carries):
    """Whether fix.carries names version series: a tag prefix (letters and digits), or a non-empty list of distinct
    ones."""
    items = [carries] if isinstance(carries, str) else carries
    return (
        isinstance(items, list)
        and bool(items)
        and len(set(map(str, items))) == len(items)
        and all(isinstance(item, str) and item.isalnum() for item in items)
    )


def fix_shape(fix):
    """Whether the publication's fix has its shape: {"down": <argv>, "drivers": {<name>: {"name": <one line>, "run":
    <argv>, "paths": [<path>...]}}, "package": <argv>, "carries": <a tag prefix, or a list of them>}, drivers, package
    and carries optional."""
    drivers = fix.get('drivers') or {} if isinstance(fix, dict) else None
    return (
        isinstance(fix, dict)
        and not set(fix) - {'down', 'drivers', 'package', 'carries'}
        and is_argv(fix.get('down'))
        and ('package' not in fix or is_argv(fix['package']))
        and ('carries' not in fix or series_shape(fix['carries']))
        and isinstance(drivers, dict)
        and all(
            isinstance(name, str)
            and name.replace('-', '').isalnum()
            and isinstance(one, dict)
            and not set(one) - {'name', 'run', 'paths'}
            and isinstance(one.get('name'), str)
            and one['name'].strip()
            and '\n' not in one['name']
            and is_argv(one.get('run'))
            and isinstance(one.get('paths'), list)
            and one['paths']
            and all(isinstance(path, str) and path and '\n' not in path for path in one['paths'])
            for name, one in drivers.items()
        )
    )


def is_argv(value):
    """Whether value is a non-empty list of non-empty strings."""
    return isinstance(value, list) and bool(value) and all(isinstance(word, str) and word for word in value)


# The clocks a profile dates its versions and release paths by (publication.date): UTC, the default, or the local
# time of the system's time zone, as date reads it.
CLOCKS = ('utc', 'local')
# The keys of the caller's publication.
PUBLICATION_KEYS = frozenset(('flow', 'locks', 'date', 'orders', 'version', 'plans', 'documents', 'pull_request',
                              'pull_request_to', 'who', 'fix', 'adopt', 'direct', 'github_release'))  # fmt: skip


def one_line(value):
    """Whether value is a non-empty string of one line."""
    return isinstance(value, str) and bool(value.strip()) and '\n' not in value


def release_shape(page):
    """Whether github_release is {"run": <argv>, "changelogs": {<series>: <path of the repository>}}."""
    return (
        isinstance(page, dict)
        and set(page) == {'run', 'changelogs'}
        and is_argv(page['run'])
        and isinstance(page['changelogs'], dict)
        and bool(page['changelogs'])
        and all(isinstance(path, str) and path and not path.startswith('/') for path in page['changelogs'].values())
    )


def direct_shape(direct):
    """Whether the publication's direct has its shape: {"kind": <the git flow's kind>, "one": <text>, "many": <text>,
    "plan": <argv>, "copy": {"repository": <path>, "run": <argv>, "refresh": <text>}}, copy optional."""
    copy = direct.get('copy') if isinstance(direct, dict) else None
    return (
        isinstance(direct, dict)
        and not set(direct) - {'kind', 'one', 'many', 'plan', 'copy'}
        and all(one_line(direct.get(key)) for key in ('kind', 'one', 'many'))
        and is_argv(direct.get('plan'))
        and (
            copy is None
            or isinstance(copy, dict)
            and set(copy) == {'repository', 'run', 'refresh'}
            and one_line(copy['repository'])
            and is_argv(copy['run'])
            and one_line(copy['refresh'])
        )
    )


class Profile:
    """A profile file: root, works, bases and data root of workbranch's fields, and the caller object, checked."""

    def __init__(self, path):
        """Reads and checks the file; raises Usage for one that cannot be read or holds a wrong field."""
        self.file = os.path.abspath(path)
        try:
            with open(self.file, encoding='utf-8') as handle:
                self.data = json.load(handle)
        except OSError as error:
            raise Usage(f'the profile {path} cannot be read: {error.strerror or error}') from error
        except ValueError as error:
            raise Usage(f'the profile {path} is not JSON: {error}') from error
        if not isinstance(self.data, dict) or not isinstance(self.data.get('caller'), dict):
            raise Usage(f'the profile {path} has no "caller" object: the fields of this command')
        self.caller = self.data['caller']
        unknown = sorted(set(self.caller) - set(FIELDS))
        if unknown:
            raise Usage(f"not a field of the profile's caller: {', '.join(unknown)} (fields: {', '.join(FIELDS)})")
        for name in ('works', 'repository', 'remote'):
            if not isinstance(self.data.get(name), str) or not self.data[name]:
                raise Usage(f'the profile needs {name}: a non-empty string')
        self.root = os.path.realpath(os.path.join(os.path.dirname(self.file), self.data.get('root', '.')))
        if not os.path.isdir(self.root):
            raise Usage(f'the root of the profile is not a folder: {self.root}')
        self.works = self.path(self.data['works'])
        if not isinstance(self.caller.get('scripts'), str) or not self.caller['scripts']:
            raise Usage("the profile's caller needs scripts: the folder of the components")
        self.scripts = self.path(self.caller['scripts'])
        self.check()

    def check(self):
        """The shapes of the caller's fields; raises Usage for a wrong one."""
        programs, points = self.section('programs'), self.section('points')
        if set(programs) - set(PROGRAMS) or not all(isinstance(p, str) and p for p in programs.values()):
            raise Usage(f"the caller's programs is an object of paths: {', '.join(PROGRAMS)}")
        if set(points) - set(POINTS) or not all(
            isinstance(entry, list) and all(is_argv(words) for words in entry) for entry in points.values()
        ):
            raise Usage(f"the caller's points is an object of: {', '.join(POINTS)}, each a list of argvs")
        for name, entry in self.section('commands').items():
            if (
                not re.fullmatch(r'_?[a-z][a-z-]*', name)
                or not isinstance(entry, dict)
                or not is_argv(entry.get('run'))
            ):
                raise Usage(f'the caller\'s command {name!r} is {{"run": <argv>, "usage": [<line>...]}}')
        index = self.section('index')
        if not all(isinstance(words, list) and all(isinstance(w, str) for w in words) for words in index.values()):
            raise Usage("the caller's index is an object from an index command to the options it gets")
        if not all(is_argv(words) for words in self.section('words').values()):
            raise Usage("the caller's words is an object from a name to a list of words")
        if self.caller.get('once') is not None and not is_argv(self.caller['once']):
            raise Usage("the caller's once is a list of lines")
        if self.data.get('branch_types') is not None and not is_argv(self.data['branch_types']):
            raise Usage('branch_types is a list of types, the word before / of a branch')
        if self.caller.get('pre_adoption') not in (None, 'refuse'):
            raise Usage("the caller's pre_adoption is refuse, or absent: the git flow's own answer")
        language, records = self.caller.get('language'), self.caller.get('judged')
        if language is not None and (not isinstance(language, str) or not language):
            raise Usage("the caller's language is the path of a settings file")
        if records is not None and not is_argv(records):
            raise Usage("the caller's judged is a list of file names, {path} the name of a path")
        scan = self.section('secret_scan')
        keys = ('compose', 'config', 'mount', 'inside', 'mount_env')
        if scan and not (
            is_argv(scan.get('command'))
            or (
                all(isinstance(scan.get(key), str) and scan[key] for key in keys)
                and scan['inside'].startswith('/')
                and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', scan['mount_env'])
            )
        ):
            raise Usage('the caller\'s secret_scan is {"command": <argv>} or {"compose", "config", "mount", "inside": '
                        '<an absolute folder of the container>, "mount_env": <a variable name>}')  # fmt: skip
        self.check_publication()

    def check_publication(self):
        """The shape of the caller's publication (lib/release.py): flow, an object; locks, a folder; date, optional,
        the clock of the versions and of a release path's name, utc (the default) or local (CLOCKS); orders, an object
        with a folder, the commands of each kind and an optional root argv; version, {"by": "session"|"program", "run":
        <argv>}; plans, optional, an object from a branch to an argv; documents, optional, the argv of the document
        proof of a production; pull_request, optional, the argv of the program that opens a pull request (gh's
        interface; default ["gh"]); pull_request_to, optional, the targets of a promotion that take that route when the
        remote refuses the push (default qa and main; a fix takes it to either); who, optional, who merges them, one
        line; fix, optional, {"down": <argv>, "drivers": {<name>: {"name": <text>, "run": <argv>, "paths":
        [<path>...]}}}: the down program of a fix's way down and the merge drivers of its steps; direct, optional, the
        promotion of the repositories of a kind straight from developer to main (direct_shape, lib/direct.py);
        github_release, optional, {"run": <argv>, "changelogs": {<series>: <path>}}: the release a production leaves
        on GitHub (lib/github_release.py). Raises Usage for a wrong one."""
        given = self.section('publication')
        if not given:
            return
        said = (
            'the caller\'s publication is {"flow": {...}, "locks": <folder>, ["date": "utc"|"local"], "orders": '
            '{"folder": <folder>, '
            '"commands": {"promote": <text>, "bugfix": <text>}, ["root": <argv>]}, "version": {"by": "session"|'
            '"program", "run": <argv>}, ["plans": {<branch>: <argv>}], ["documents": <argv>], ["pull_request": '
            '<argv>], ["pull_request_to": ["qa"|"main"...]], ["who": <text>], ["fix": {"down": <argv>, "drivers": '
            '{<name>: {"name": <text>, "run": <argv>, "paths": [<path>...]}}}], ["direct": {"kind": <kind>, "one": '
            '<text>, "many": <text>, "plan": <argv>, ["copy": {"repository": <path>, "run": <argv>, "refresh": '
            '<text>}]}], ["github_release": {"run": <argv>, "changelogs": {<series>: <path>}}]}'
        )
        who, fix, page = given.get('who'), given.get('fix'), given.get('github_release')
        orders, version, plans = given.get('orders'), given.get('version'), given.get('plans') or {}
        if (
            set(given) - PUBLICATION_KEYS
            or not isinstance(given.get('flow'), dict)
            or not isinstance(given.get('locks'), str)
            or not given['locks']
            or (given.get('date') is not None and given['date'] not in CLOCKS)
            or not isinstance(orders, dict)
            or not isinstance(orders.get('folder'), str)
            or not isinstance(orders.get('commands'), dict)
            or not all(isinstance(orders['commands'].get(kind), str) for kind in ('promote', 'bugfix'))
            or (orders.get('root') is not None and not is_argv(orders['root']))
            or not isinstance(version, dict)
            or version.get('by') not in ('session', 'program')
            or not is_argv(version.get('run'))
            or not isinstance(plans, dict)
            or not all(is_argv(words) for words in plans.values())
            or (given.get('documents') is not None and not is_argv(given['documents']))
            or (given.get('pull_request') is not None and not is_argv(given['pull_request']))
            or (
                given.get('pull_request_to') is not None
                and not (is_argv(given['pull_request_to']) and set(given['pull_request_to']) <= {'qa', 'main'})
            )
            or (who is not None and (not isinstance(who, str) or not who.strip() or '\n' in who))
            or (fix is not None and not fix_shape(fix))
            or (page is not None and not release_shape(page))
            or (given.get('direct') is not None and not direct_shape(given['direct']))
        ):
            raise Usage(said)

    def section(self, name):
        """A field of the caller that is an object ({} when absent)."""
        value = self.caller.get(name) or {}
        if not isinstance(value, dict):
            raise Usage(f"the caller's {name} is an object")
        return value

    def path(self, value):
        """A path of the profile: absolute, or relative to its root."""
        return os.path.normpath(os.path.join(self.root, value))

    def program(self, name):
        """The path of a program of the caller; raises Usage when the profile names none."""
        value = self.section('programs').get(name)
        if not value:
            raise Usage(f"the caller's programs names no {name}")
        return self.path(value)

    def places(self):
        """The placeholders of an argv and their values."""
        return {'root': self.root, 'works': self.works, 'scripts': self.scripts, 'command': COMMAND_FOLDER,
                'profile': self.file, 'remote': self.data['remote'],
                'agent_env': str(self.data.get('agent_env') or '')}  # fmt: skip

    def argv(self, words):
        """An argv of the profile with its @names and placeholders replaced; raises Usage for an unknown one."""
        places, lists, full = self.places(), self.section('words'), []
        for word in words:
            if word.startswith('@') and word[1:] not in lists:
                raise Usage(f'{word} is not in the words of the profile')
            full += lists[word[1:]] if word.startswith('@') else [word]

        def value(match):
            """The value of one placeholder."""
            if match.group(1) not in places:
                raise Usage(f'unknown placeholder in the profile: {match.group(0)}')
            return places[match.group(1)]

        return [PLACEHOLDER.sub(value, word) for word in full]

    def command(self, name):
        """The argv of a command of one side, or None."""
        entry = self.section('commands').get(name)
        return self.argv(entry['run']) if entry else None


def settings(profile):
    """The shell assignments aiwp-cmds.sh reads, and lib/side_facts.py for the scripts of one side (works)."""
    values = {
        'works': profile.works,
        'scripts': profile.scripts,
        'repository': profile.data['repository'],
        'session_env': str(profile.caller.get('session_env') or ''),
        'branch_types': ' '.join(profile.data.get('branch_types') or []),
        'once': '\n'.join(profile.caller.get('once') or []),
        'side_commands': ' '.join(sorted(profile.section('commands'))),
    }
    return ''.join(f'{name}={shlex.quote(value)}\n' for name, value in values.items())


def toplevel(folder):
    """The physical top of the git work tree holding folder, or None."""
    done = subprocess.run(['git', '-C', folder, 'rev-parse', '--show-toplevel'], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    return os.path.realpath(done.stdout.strip()) if done.returncode == 0 else None


def is_top(folder):
    """Whether folder is the physical top of its git work tree."""
    real = os.path.realpath(folder)
    return os.path.isdir(real) and toplevel(real) == real


def named_entry(value):
    """A value of repositories.named as a dict: None or a text (the hint of a folder that is no repository) becomes
    {hint}; a dict is taken as it is (hint, missing, in, folder, own: named_in)."""
    return dict(value) if isinstance(value, dict) else {'hint': value}


def said_of(text, **values):
    """A text of the profile with its {name} fields filled; a field it does not name is left out."""
    for key, value in values.items():
        text = text.replace('{' + key + '}', value)
    return text


def named_in(profile, name, entry):
    """The repository a name of a pattern with "in" opens (an item of a type repository: the repository of its type,
    entry["in"], once that folder is the top of a git work tree; else the item's own repository), with entry["folder"]
    said on stderr for the repository of its type. Returns the absolute path of that repository, or None for the
    item's own folder: the caller resolves it as any name, and says entry["own"] once it is found."""
    within = entry['in']
    if not is_top(profile.path(within)):
        return None
    if entry.get('folder'):
        print(said_of(entry['folder'], **named_values(name, within)), file=sys.stderr)
    return os.path.realpath(profile.path(within))


def named_values(name, within):
    """The fields of the texts of a named pattern: {repo}, {in}, {name} and {clone}."""
    return {'repo': name, 'in': within, 'name': name.rsplit('/', 1)[-1], 'clone': within.replace('/', '--')}


def repository(profile, given):
    """The absolute path of a repository named as open takes it: a name of repositories.named (from the root), else a
    folder below repositories.base. It is the physical path; for a link that leads out of repositories.base, the
    link's own place, which names its path in a work. A named pattern whose value is a dict may give: hint (the refusal
    of a folder that is no repository, as a text value does), missing (the refusal of a folder that is not there, else
    "not found: <name>"), and in (named_in: an item of a type repository opens the repository of its type, its own
    repository only while that one is none). Their texts take {repo} (the name given), {in}, {name} (its last folder)
    and {clone} ({in} with each / written --). Raises Usage for a name that is no such path, Refused for one that is
    not there or is not the top of a git work tree."""
    places = profile.section('repositories')
    base, named = places.get('base') or '.', places.get('named') or {}
    name = given.rstrip('/')
    said = f'<repo> is a folder relative to {base}/: {given}'
    pattern = next((p for p in named if fnmatch.fnmatchcase(name, p) and name.count('/') == p.count('/')), None)
    if not name or name.startswith('/') or '..' in name:
        raise Usage(said)
    entry = named_entry(named.get(pattern)) if pattern else {}
    values = named_values(name, entry.get('in') or '')
    if entry.get('in'):
        found = named_in(profile, name, entry)
        if found:
            return found
    folder = profile.path(name if pattern else os.path.join(base, name))
    if not os.path.isdir(folder):
        missing = entry.get('missing')
        raise Refused(said_of(missing, **values) if missing else f'not found: {given}' if pattern
                      else f'repo not found: {given}')  # fmt: skip
    real, inside = os.path.realpath(folder), os.path.realpath(profile.path(base))
    if real == inside:
        raise Usage(said)
    if toplevel(real) != real:
        hint = entry.get('hint')
        raise Refused(said_of(hint, **values) if hint else f'not the root of a git repo: {given}')
    if entry.get('in') and entry.get('own'):
        print(said_of(entry['own'], **values), file=sys.stderr)
    return real if real.startswith(inside + os.sep) else folder


def repositories(profile, names):
    """The paths of the repositories of one open, in the order given, one given twice kept once."""
    found = {}
    for name in names:
        path = repository(profile, name)
        found.setdefault(os.path.realpath(path), path)
    return list(found.values())


def target(profile, given):
    """<work> or <work>/<path name> of a target: as given, from the root (<works>/<work>/...) or absolute. One that
    leaves the works, or goes below a path, is no target: a refusal where the repositories are given (the target may be
    any path there), a usage error where the repository is the root (it is a name)."""
    text = given.rstrip('/') or given
    label = os.path.relpath(profile.works, profile.root)
    if text.startswith(label + '/'):
        text = os.path.join(profile.root, text)
    if not os.path.isabs(text):
        if '..' not in text.split('/') and text.count('/') < 2:
            return text
        if profile.data['repository'] == 'root':
            raise Usage(f'a target is <work> or <work>/<path name>: {given}')
        text = os.path.join(profile.works, text)
    real, works = os.path.realpath(text), os.path.realpath(profile.works)
    parts = os.path.relpath(real, works).split(os.sep)
    if parts[0] in ('.', '..') or len(parts) > 2:
        raise Refused(f'{given} is not a path of a work under {label}/<work>/')
    return '/'.join(parts)


def branch_of(path):
    """The branch a path of a work is on, or '' when it cannot be read."""
    done = subprocess.run(['git', '-C', path, 'symbolic-ref', '-q', '--short', 'HEAD'], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    return done.stdout.strip() if done.returncode == 0 else ''


def judged(profile, given):
    """The sha the gate of a side judged for a path of a work, or '' when the profile names no record of it. Raises
    Refused when no record is there, or it holds no sha."""
    names = profile.caller.get('judged') or []
    if not names:
        return ''
    work, _, path = given.partition('/')
    folder = os.path.join(profile.works, work)
    if not path and os.path.isdir(folder):
        paths = [entry for entry in os.listdir(folder) if os.path.lexists(os.path.join(folder, entry, '.git'))]
        path = paths[0] if len(paths) == 1 else ''
    if not path:
        raise Refused(f'merged takes <work>/<path name>: {given}')
    if branch_of(os.path.join(folder, path)).partition('/')[0] in (profile.data.get('merge_refused') or {}):
        return ''
    names = [name.replace('{path}', path) for name in names]
    shown = os.path.relpath(folder, profile.root)
    record = next((name for name in names if os.path.isfile(os.path.join(folder, name))), None)
    if record is None:
        raise Refused(f'phase 1 of the gate has not passed for {work}/{path} (no {shown}/{names[0]}): nothing to '
                      'record; nothing was changed')  # fmt: skip
    with open(os.path.join(folder, record), encoding='utf-8') as handle:
        words = handle.readline().split()
    if not words or not re.fullmatch(r'[0-9a-f]{40}', words[0]):
        raise Refused(f'{shown}/{record} records no sha; nothing was changed')
    return words[0]


def usage_text(profile):
    """The usage of this profile: usage.txt with its conditional blocks (@if <fact> ... @end; the facts: repository,
    data, version and direct, yes where a profile by program names a direct promotion) and its placeholders, the
    commands of one side as the profile writes them, the caller's own lines and examples."""
    said = profile.section('usage')
    data = profile.data.get('data_root') or {}
    publication = profile.section('publication')
    version = (publication.get('version') or {}).get('by')
    direct = publication.get('direct') if version == 'program' else None
    facts = {f'repository={profile.data["repository"]}', f'data={data.get("in")}', f'version={version}',
             f'direct={"yes" if direct else "no"}'}  # fmt: skip
    works = os.path.relpath(profile.works, profile.root)
    values = {'command': str(profile.data.get('command') or 'aiwp-cmds.sh'), 'works': works,
              'session': str(profile.caller.get('session_env') or 'none'), 'direct': (direct or {}).get('many', ''),
              'data': os.path.normpath(os.path.join(data.get('repository', '.'), data.get('path', '.')))}  # fmt: skip
    lines, keep = [], True
    with open(USAGE_FILE, encoding='utf-8') as handle:
        for line in handle.read().splitlines():
            if line.startswith('@if '):
                keep = line[4:].strip() in facts
            elif line == '@end':
                keep = True
            elif not keep:
                continue
            elif line == '@side-commands':
                for name, entry in sorted(profile.section('commands').items()):
                    if not name.startswith('_'):
                        lines += [f'  {text}' for text in entry.get('usage', [name])]
            elif line == '@internal':
                lines += [f'  {text}' for name, entry in sorted(profile.section('commands').items())
                          if name.startswith('_') for text in entry.get('usage', [name])]  # fmt: skip
            elif line in ('@about', '@examples'):
                lines += said.get(line[1:]) or []
            else:
                lines.append(line)
    text = '\n'.join(lines) + '\n'
    return re.sub(r'\{(command|works|session|data|direct)\}', lambda m: values[m.group(1)], text)


def main(argv):
    """Runs one query; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        if len(argv) < 2:
            raise Usage('caller.py <profile> settings|argv|repositories|target|judged|usage [args] (--help)')
        profile, query, rest = Profile(argv[0]), argv[1], argv[2:]
        if query == 'settings' and not rest:
            sys.stdout.write(settings(profile))
        elif query == 'argv' and len(rest) == 1:
            words = profile.command(rest[0])
            if words is None:
                raise Refused(f'the profile names no command {rest[0]}')
            sys.stdout.write(''.join(f'{word}\0' for word in words))
        elif query == 'repositories' and rest:
            print(json.dumps(repositories(profile, rest)))
        elif query == 'target' and len(rest) == 1:
            print(target(profile, rest[0]))
        elif query == 'judged' and len(rest) == 1:
            print(judged(profile, rest[0]))
        elif query == 'usage' and not rest:
            sys.stdout.write(usage_text(profile))
        else:
            raise Usage(f'not a query of caller.py: {" ".join([query, *rest])}')
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

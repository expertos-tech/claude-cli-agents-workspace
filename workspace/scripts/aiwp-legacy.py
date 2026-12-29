#!/usr/bin/env python3
"""aiwp-legacy.py: what the old work-branch command left half done, at the switch to the unified command.

The old command (scripts/aiwp-flow.sh and its libraries, removed from the product) kept its logs as TSV lines in
<ws>/.work/merges/<key>/<name>.log (scripts/lib/flow-lock.sh: "<UTC time>\\t<step>\\t<state>\\t<key=value ...>"); the
unified command (the components, <components>/aiwp-cmds) reads JSON logs and records of its own. Two things of the old
form would be lost to it:

migrate --root <ws> --components <dir>
    The way down an old adoption of qa left pending (the old command's adoption): the record
    .work/merges/.fixes/<work> ("<path>\\t fix-<target>/adoption\\t<target>", the same format the components read) and
    the line "published done tag=<tag> sha=<sha> destination=<target>" of the log .work/merges/<key>/
    fix-<target>_adoption.log. For each such log whose fix the components hold no record of yet (what the fix decided,
    .work/merges/<key>/bugfix-<work>.json, with its commit, and the pushed step of bugfix-<work>.log), it calls the
    components' own adoption.adoption_down of <dir>/aiwp-cmds/lib/adoption.py, imported by path from the folder given
    (never looked for), with a context built by the components' constructors on the product's profile rendered for
    <ws> (scripts/aiwp-profile.py render): the record reused, the fix's commit and tag kept, the pushed step logged, so
    bugfix down <work> of the unified command takes it down. A way down the old command closed (its log's "close
    passed" of that commit) needs nothing. Idempotent: a second run writes nothing. The old files stay as they are.
    Nothing to migrate: the components are not even read.
pending-direct --root <ws>
    Read only. An old direct promotion of a repository of custom/ (the old command's: custom, custom/pocs,
    custom/tools, a legacy item repository) stopped halfway: its log .work/merges/<key>/promote-main.log, <key> custom
    or custom--..., holds TSV steps (version, pushed, tagged, close failed) after its last "close passed" and no line of
    the unified command (JSON) after them. The unified command cannot resume it: it is finished with the release that
    started it (/promote main custom), and aiwp update refuses before its swap while one is (scripts/aiwp.sh).

Exit: 0 done (migrate: migrated or nothing to migrate; pending-direct: none pending); 1 pending-direct: an old direct
promotion half done (each named on stderr); migrate: a log that could not be migrated (named), the components or the
profile that could not be read; 2 a usage error.

Examples:
  python3 -I -B scripts/aiwp-legacy.py migrate --root "$PWD" --components "$PWD/scripts/components"
  python3 -I -B scripts/aiwp-legacy.py pending-direct --root /srv/ws
"""

import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOCKS = os.path.join('.work', 'merges')
ADOPTION_LOGS = {'fix-main_adoption.log': 'main', 'fix-qa_adoption.log': 'qa'}
DIRECT_LOG = 'promote-main.log'
DIRECT_STEPS = ('version', 'pushed', 'tagged', 'close')
TIME = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$')
SHA = re.compile(r'^[0-9a-f]{40}$|^[0-9a-f]{64}$')


class Usage(Exception):
    """A usage error: exit 2."""


class Failed(Exception):
    """The components or the profile that cannot be read: exit 1."""


def tsv_line(line):
    """(step, state, {key: value}) of a TSV line of the old command's log, or None for any other line (a JSON line of
    the unified command, an empty or broken one)."""
    fields = line.rstrip('\n').split('\t')
    if len(fields) < 3 or not TIME.match(fields[0]) or not fields[1]:
        return None
    values = dict(word.split('=', 1) for word in (fields[3] if len(fields) > 3 else '').split() if '=' in word)
    return fields[1], fields[2], values


def read_lines(path):
    """The lines of a text file, or [] when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as handle:
            return handle.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def adoption_logs(ws):
    """The old adoption logs of a workspace: [(key, target, path)], sorted."""
    locks = os.path.join(ws, LOCKS)
    try:
        keys = sorted(name for name in os.listdir(locks) if not name.startswith('.'))
    except OSError:
        return []
    found = []
    for key in keys:
        for name, target in sorted(ADOPTION_LOGS.items()):
            path = os.path.join(locks, key, name)
            if os.path.isfile(path):
                found.append((key, target, path))
    return found


def published(path):
    """(sha, tag) of the newest "published done" line of an old adoption log whose way down the old command did not
    close since (no "close passed" of that commit after it), or None."""
    last = None
    for line in read_lines(path):
        parsed = tsv_line(line)
        if not parsed:
            continue
        step, state, values = parsed
        if step == 'published' and state == 'done' and SHA.match(values.get('sha', '')):
            tag = values.get('tag', '')
            last = (values['sha'], '' if tag == '-' else tag)
        elif step == 'close' and state == 'passed' and last and values.get('sha') == last[0]:
            last = None
    return last


def load(lib, name):
    """The module <lib>/<name>.py, imported by path (importlib.util) and kept in sys.modules under its name, the folder
    first on sys.path for the modules it imports itself; one already imported from that folder is reused."""
    have = sys.modules.get(name)
    path = os.path.join(lib, f'{name}.py')
    if have is not None and os.path.realpath(getattr(have, '__file__', '') or '') == os.path.realpath(path):
        return have
    if not os.path.isfile(path):
        raise Failed(f'the components hold no {path}')
    if lib not in sys.path:
        sys.path.insert(0, lib)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        del sys.modules[name]
        raise Failed(f'{path} cannot be imported: {error}') from error
    return module


def rendered_profile(ws, components):
    """The path of the product's profile rendered for the workspace (scripts/aiwp-profile.py render, beside this file);
    raises Failed when it cannot be rendered."""
    argv = [sys.executable, '-I', '-B', os.path.join(HERE, 'aiwp-profile.py'), 'render', '--root', ws, '--components',
            components]  # fmt: skip
    done = subprocess.run(argv, capture_output=True, text=True, check=False)
    if done.returncode != 0 or not done.stdout.strip():
        raise Failed(f'the profile cannot be rendered: {done.stderr.strip() or "no path printed"}')
    return done.stdout.strip()


class Components:
    """The modules of the components a migration calls and the context of one call (release_context.CallContext,
    held: no lock of its own, no dry run), built by their own constructors on the rendered profile."""

    def __init__(self, ws, components):
        """Imports the modules from <components>/aiwp-cmds/lib and builds the context; raises Failed."""
        lib = os.path.join(components, 'aiwp-cmds', 'lib')
        self.caller = load(lib, 'caller')
        context = load(lib, 'release_context')
        self.adoption = load(lib, 'adoption')
        self.fix_record = load(lib, 'fix_record')
        self.fix_work = load(lib, 'fix_work')
        self.release_log = load(lib, 'release_log')
        self.basics = load(lib, 'release_basics')
        try:
            profile = self.caller.Profile(rendered_profile(ws, components))
            self.ctx = context.CallContext(profile, '', False, True)
        except (self.caller.Usage, self.caller.Refused) as error:
            raise Failed(f'the profile cannot be read: {error}') from error

    def close(self):
        """Removes the temporary files of the context."""
        self.ctx.close()

    def locks(self):
        """The folder of the locks and logs of the profile (caller.publication.locks)."""
        return self.ctx.profile.path(self.ctx.publication['locks'])

    def source_of(self, key):
        """(source, work or None) of the repository whose lock folder is <key>: the one an adoption record names, else
        projects/<key with -- as />, the old command's key read back; None when neither gives that folder."""
        locks = self.locks()
        try:
            works = sorted(os.listdir(self.fix_record.folder(locks)))
        except OSError:
            works = []
        for work in works:
            found = self.fix_record.read(locks, work)
            if not found or found[1] not in self.fix_record.BRANCHES:
                continue
            src = os.path.realpath(self.ctx.profile.path(found[0]))
            if os.path.basename(self.ctx.lock_dir(src)) == key:
                return src, work
        guess = os.path.realpath(self.ctx.profile.path(os.path.join('projects', *key.split('--'))))
        if os.path.isdir(guess) and os.path.basename(self.ctx.lock_dir(guess)) == key:
            return guess, None
        return None

    def recorded(self, src, work, target, sha):
        """Whether the components already hold the fix of work at sha: what it decided names that commit and its log
        the pushed step of it."""
        if not work or self.fix_work.fix_state(self.ctx, src, work).get('commit') != sha:
            return False
        run = f'fix {target}'
        log = self.fix_work.fix_log(self.ctx, src, work)
        return bool(
            self.release_log.logged(log, 'pushed', lambda entry: (entry.get('run'), entry.get('sha')) == (run, sha))
        )

    def down(self, src, target, sha, tag):
        """adoption.adoption_down of the components: the work of the record, the fix kept, the pushed step logged; its
        output passed on to stderr. Raises Failed when it refuses."""
        try:
            return self.adoption.adoption_down(self.ctx, src, target, sha, tag)
        except (self.basics.Exit, self.caller.Refused, self.caller.Usage) as error:
            raise Failed(f'the components refused it ({error})') from error


def migrate(ws, components):
    """Migrates every old adoption log of the workspace with no record of the components (the module's docstring);
    returns the exit code."""
    pending = [
        (key, target, path, found) for key, target, path in adoption_logs(ws) for found in [published(path)] if found
    ]
    if not pending:
        return 0
    try:
        parts = Components(ws, components)
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    code = 0
    try:
        for key, target, path, (sha, tag) in pending:
            shown = os.path.relpath(path, ws)
            where = parts.source_of(key)
            if where is None:
                print(f'error: {shown}: no adoption record names its repository and projects/ holds none of that key: '
                      'left as it is', file=sys.stderr)  # fmt: skip
                code = 1
                continue
            src, work = where
            if parts.recorded(src, work, target, sha):
                continue
            try:
                work = parts.down(src, target, sha, tag)
            except Failed as error:
                print(f'error: {shown}: {error}; left as it is', file=sys.stderr)
                code = 1
                continue
            print(f'migrated: the way down the adoption of {parts.ctx.shown(src)} left pending ({target}, '
                  f'{sha[:12]}), the fix {work}: bugfix down {work} takes it down')  # fmt: skip
    finally:
        parts.close()
    return code


def direct_logs(ws):
    """The logs of the old direct promotions of the workspace: [(key, path)] of the keys custom and custom--...,
    sorted."""
    locks = os.path.join(ws, LOCKS)
    try:
        keys = sorted(name for name in os.listdir(locks) if name == 'custom' or name.startswith('custom--'))
    except OSError:
        return []
    return [
        (key, os.path.join(locks, key, DIRECT_LOG))
        for key in keys
        if os.path.isfile(os.path.join(locks, key, DIRECT_LOG))
    ]


def half_done(path):
    """The last TSV line of the old direct promotion of the log when it stopped halfway (a step after its last "close
    passed", with no JSON line of the unified command after it), else None."""
    last = None
    for line in read_lines(path):
        if line.lstrip().startswith('{'):
            try:
                json.loads(line)
            except ValueError:
                continue
            last = None
            continue
        parsed = tsv_line(line)
        if not parsed or parsed[0] not in DIRECT_STEPS:
            continue
        last = None if parsed[:2] == ('close', 'passed') else line.rstrip('\n')
    return last


def pending_direct(ws):
    """Names, on stderr, every old direct promotion of the workspace stopped halfway; returns 1 when there is one, else
    0."""
    code = 0
    for key, path in direct_logs(ws):
        line = half_done(path)
        if line is None:
            continue
        target = key.replace('--', '/')
        step = ' '.join(line.split('\t')[1:])
        print(f'refused: an old direct promotion of {target} stopped halfway (its last step: {step}; '
              f'{os.path.relpath(path, ws)}): finish it with the release installed: /promote main {target}',
              file=sys.stderr)  # fmt: skip
        code = 1
    return code


def parse(argv):
    """(command, root, components) of a command line; raises Usage."""
    if not argv or argv[0] not in ('migrate', 'pending-direct'):
        raise Usage('the command is migrate or pending-direct (--help)')
    names = ('--root', '--components') if argv[0] == 'migrate' else ('--root',)
    given = dict.fromkeys(names)
    rest = list(argv[1:])
    while rest:
        word = rest.pop(0)
        if word not in given:
            raise Usage(f'unknown argument: {word} (--help)')
        if not rest or not rest[0]:
            raise Usage(f'{word} needs a value')
        given[word] = rest.pop(0)
    for name in names:
        if given[name] is None:
            raise Usage(f'{argv[0]} needs {name} (--help)')
    root = os.path.realpath(given['--root'])
    if not os.path.isdir(root):
        raise Usage(f'--root is not a folder: {given["--root"]}')
    components = given.get('--components')
    if components is not None:
        components = os.path.realpath(components)
        if not os.path.isdir(components):
            raise Usage(f'--components is not a folder: {given["--components"]}')
    return argv[0], root, components


def main(argv):
    """Runs the command line; returns the exit code."""
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__, end='')
        return 0
    try:
        command, root, components = parse(argv)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    if command == 'migrate':
        return migrate(root, components)
    return pending_direct(root)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

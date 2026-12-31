"""The judge of containers: whether a docker command stays in a work branch path and on what the work itself made.

A container that mounts only the path reaches less than the same command run there with no container, so it runs. What
is judged is what a container adds: a folder of the machine outside the path, more rights than a process has, and the
containers, volumes, networks and images that were there before this work, which it neither changes nor removes. What
the work made is the work's: it starts, changes and removes it with no question.

    judge = Judge(guard, '/w/acme/billing-api', home=None)
    judge.entry(entry)      # None: it stays; else why it does not (or cannot be told), for the judge of place to ask
    judge.plan              # Plan(git=True, creates=[('volume', 'pg-test')]) of the line read so far

guard is the command-line parser of the judge of place (place.py): an entry is one command its walk() gives. The words
known (programs, options, keys of compose, what publishes) are in containers.json: an option or a key it does not
name is asked about, never let through.

What the work made: remember(path, plan) writes the names of a line that nothing answers to yet, before it runs, in
the .git of the path (LEDGER), and Made(path, engine) reads them back with the identity docker gave each one, so a name
made again by somebody else is not the work's. A container that mounts the path, or a compose project whose folder is
in the path, is the work's too.

A compose command is read by docker itself (docker compose config), which resolves its files, extends and variables;
what it prints may hold secrets and is never shown. Docker is only asked, never told, and a question it does not
answer is a reason to ask the person.

A guard against mistakes, not against a hostile program: what a script inside the container does to the network, what
is piped into a shell there are not seen. What a container writes in the .git of the path is seen after it ran
(kept_git.py).
"""

import csv
import dataclasses
import json
import os
import re
import shlex
import subprocess

from . import common

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'containers.json'), encoding='utf-8') as _file:
    LISTS = json.load(_file)

LEDGER = 'workbranch-containers.json'
IDENTITY = {'container': '{{.Id}}', 'image': '{{.Id}}', 'network': '{{.Id}}', 'volume': '{{.Name}} {{.CreatedAt}}'}
MISSING = re.compile(r'no such|not found', re.IGNORECASE)
HERE_NOW = re.compile(r'^\$(PWD\b|\{PWD\}|\(pwd\))')
# What names a source of another system in the place of a folder: a URL, a git remote.
REMOTE = re.compile(r'[A-Za-z][A-Za-z0-9+.-]*://|git@|github\.com/')
LOCAL = ('unix://', 'npipe://', 'fd://')
PROJECT = 'com.docker.compose.project'
SECONDS = 30


class Asks(Exception):
    """Why a command is not told to stay: the reason, for the person."""


@dataclasses.dataclass
class Plan:
    """What the containers of a line may do: git, one of them may write in the .git of the path; creates, the
    (kind, name) of what was not there and the line makes."""

    git: bool = False
    creates: list = dataclasses.field(default_factory=list)


class Engine:
    """What docker answers; it only reads."""

    def __init__(self, program='docker'):
        """program: the one the line calls (docker, podman)."""
        self.program = program

    def call(self, argv, cwd=None, env=None):
        """The CompletedProcess of a question; Asks when it gave no answer in time or cannot start."""
        try:
            return subprocess.run(
                argv,
                cwd=cwd,
                env={**os.environ, **(env or {})},
                capture_output=True,
                text=True,
                timeout=SECONDS,
                stdin=subprocess.DEVNULL,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Asks(f'{argv[0]} did not answer what it has: {type(error).__name__}') from error

    def elsewhere(self):
        """The address of the engine when it is on another machine; '' when it is this one's."""
        host = os.environ.get('DOCKER_HOST' if self.program == 'docker' else 'CONTAINER_HOST', '')
        if not host and self.program == 'docker':
            done = self.call(['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
            host = done.stdout.strip() if done.returncode == 0 else 'an address it does not say'
        return '' if not host or host.startswith(LOCAL) else host

    def show(self, kind, name, form):
        """What inspect says of a thing in a form; None when there is no such thing."""
        done = self.call([self.program, kind, 'inspect', '--format', form, name])
        if done.returncode == 0:
            return done.stdout.strip()
        if MISSING.search(done.stderr):
            return None
        raise Asks(f'{self.program} did not say whether the {kind} {name} is there')

    def identity(self, kind, name):
        """What tells this thing from another of the same name; None when there is none."""
        return self.show(kind, name, IDENTITY[kind])

    def project_folders(self, project):
        """The folders the containers of a compose project were started from."""
        form = '{{.Label "' + PROJECT + '.working_dir"}}'
        done = self.call([self.program, 'ps', '-a', '--filter', f'label={PROJECT}={project}', '--format', form])
        if done.returncode:
            raise Asks(f'{self.program} did not say what the project {project} has')
        return set(done.stdout.splitlines())

    def compose(self, command, folder, env):
        """What a compose command reads from its files, resolved by compose itself."""
        done = self.call([*command, 'config', '--format', 'json'], cwd=folder, env=env)
        try:
            return json.loads(done.stdout) if done.returncode == 0 else None
        except ValueError:
            return None


# What the work made.


def git_folder(path):
    """The .git folder of a path, as it is there or as git says it; None when it has none."""
    folder = os.path.join(path, '.git')
    if os.path.isdir(folder) and not os.path.islink(folder):
        return os.path.realpath(folder)
    folder = common.out(path, 'rev-parse', '--absolute-git-dir', check=False)
    return folder if folder and os.path.isabs(folder) else None


def ledger_of(path):
    """The file with what the work of a path made; None when the path has no .git of its own."""
    folder = git_folder(path)
    return os.path.join(folder, LEDGER) if folder else None


def _read(path):
    """{'made': {kind: {name: identity}}, 'pending': [[kind, name]]} of a path; empty with none."""
    file = ledger_of(path)
    try:
        with open(file or '', encoding='utf-8') as handle:
            found = json.load(handle)
        return {'made': dict(found['made']), 'pending': list(found['pending'])}
    except (OSError, ValueError, KeyError, TypeError):
        return {'made': {}, 'pending': []}


def _write(path, found):
    """Keeps it, whole or not at all."""
    file = ledger_of(path)
    if not file:
        return
    with open(f'{file}.new', 'w', encoding='utf-8') as handle:
        json.dump(found, handle, indent=1)
    os.replace(f'{file}.new', file)


def remember(path, plan):
    """Writes what a line is about to make, before it runs: a run cut in the middle left it made all the same."""
    if plan.creates:
        found = _read(path)
        new = [list(one) for one in plan.creates if list(one) not in found['pending']]
        _write(path, {**found, 'pending': [*found['pending'], *new]})


class Made:
    """What the work of a path made and is still there."""

    def __init__(self, path, engine):
        """Reads the ledger; what was about to be made and is there now gets its identity."""
        self.path, self.engine, self.found = path, engine, _read(path)
        self.settled = not self.found['pending']

    def settle(self):
        """Gives each pending name the identity of what is there now, once."""
        if self.settled:
            return
        self.settled, left = True, []
        for kind, name in self.found['pending']:
            identity = self.engine.identity(kind, name)
            if identity is None:
                left.append([kind, name])
            else:
                self.found['made'].setdefault(kind, {})[name] = identity
        self.found['pending'] = left
        _write(self.path, self.found)

    def holds(self, kind, name, identity):
        """Whether the thing of this identity is one the work made. A volume and an image are the work's by their name:
        an image that was there has the same identity under a second name the work gave it."""
        self.settle()
        made = self.found['made'].get(kind, {})
        if kind == 'image':
            return identity in (made.get(name), made.get(f'{name}:latest'), made.get(name.removesuffix(':latest')))
        return made.get(name) == identity if kind == 'volume' else identity in made.values()


# The words of a command.


def options(words, known, interspersed=True):
    """([(kind, option, value)], the operands) of the words after a subcommand, by the options known ({kind: [option]};
    flags take no value). Stops at the first operand unless interspersed. Raises Asks for an option not known."""
    kinds = {option: kind for kind, names in known.items() for option in names}
    found, operands, words = [], [], list(words)
    while words:
        word = words.pop(0)
        if word == '--':
            return found, operands + words
        if not word.startswith('-') or word == '-':
            operands.append(word)
            if not interspersed:
                return found, operands + words
            continue
        if word.startswith('--'):
            option, glued, value = word.partition('=')
            if kinds.get(option) != 'flags' and option in kinds and not glued:
                value = words.pop(0) if words else ''
            _known(option, kinds)
            found.append((kinds[option], option, value))
            continue
        letters = word[1:]
        while letters:
            option, letters = f'-{letters[0]}', letters[1:]
            _known(option, kinds)
            if kinds[option] == 'flags':
                found.append(('flags', option, ''))
                continue
            value = letters.removeprefix('=') if letters else words.pop(0) if words else ''
            found.append((kinds[option], option, value))
            break
    return found, operands


def _known(option, kinds):
    """Raises Asks for an option no list names."""
    if option not in kinds:
        raise Asks(f'{option} may reach outside the work branch path')


def values(found, *kinds):
    """The values of the options of these kinds."""
    return [value for kind, _option, value in found if kind in kinds]


class Judge:
    """The judgement of the docker commands of one line, in their order: what one makes, the next may remove."""

    def __init__(self, guard, path, home=None, engine=None):
        """guard: the command-line parser; path: the work branch path; home: the folder ~ names (None: unknown);
        engine: what answers for docker (None: the program the line calls)."""
        self.guard, self.path, self.home, self.given = guard, os.path.realpath(path), home, engine
        self.plan, self.engine, self.made, self.label = Plan(), engine, None, 'docker'

    def reads(self, entry):
        """Whether an entry is a command of this judge."""
        return bool(entry.get('argv')) and os.path.basename(entry['argv'][0]) in LISTS['programs']

    def entry(self, entry):
        """Why a docker command does not stay, or cannot be told; None when it stays."""
        name, args = os.path.basename(entry['argv'][0]), entry['argv'][1:]
        self.label, folder = name, entry['folder']
        self.engine = self.given or Engine('podman' if name == 'podman' else 'docker')
        self.made = Made(self.path, self.engine)
        try:
            self._environment(entry)
            if name == 'docker-compose':
                return self._compose([name], args, folder, entry)
            found, words = options(args, LISTS['global'], interspersed=False)
            if not words:
                return None
            if self.engine.elsewhere():
                raise Asks(f'its engine is on another machine: {self.engine.elsewhere()}')
            if words[0] == 'compose':
                before = [part for _kind, option, value in found for part in (option, value) if part]
                return self._compose([name, *before, 'compose'], words[1:], folder, entry)
            return self._command(words, folder)
        except Asks as why:
            return f'{self.label}: {why}'

    # What every command shares.

    def _environment(self, entry):
        """Raises Asks for a variable that moves docker or compose somewhere else."""
        for name in {**entry['vars'], **entry['env']}:
            if name.startswith(('DOCKER_', 'COMPOSE_', 'CONTAINER_')) and name not in LISTS['environment']:
                raise Asks(f'{name} may take it to another engine or to other files')

    def _place(self, text, folder):
        """The real path a word names, in the path; Asks when it leaves it or cannot be told."""
        text = HERE_NOW.sub(lambda _found: folder, text)
        if '$' in text or '`' in text or '\0' in text:
            raise Asks(f'where {text!r} leads cannot be told')
        if REMOTE.match(text):
            raise Asks(f'{text} is on another system')
        if text == '~' or text.startswith('~/'):
            text = (self.home or '~') + text[1:]
        if text.startswith('~'):
            raise Asks(f'where {text!r} leads cannot be told')
        path = os.path.realpath(os.path.join(folder, text))
        if not common.inside(path, self.path):
            raise Asks(f'{path} is outside the work branch path {self.path}')
        return path

    def _written(self, path):
        """Raises Asks for a path of the .git, which nothing of a container may be given to write."""
        if common.inside(path.casefold(), os.path.join(self.path, '.git').casefold()):
            raise Asks(f'{path} is the .git of the work branch path, with its hooks')

    def _bind(self, source, folder, writes):
        """A folder of the machine given to a container."""
        path = self._place(source, folder)
        if writes:
            self._written(path)
            self.plan.git = self.plan.git or path == self.path

    def _volume(self, name, writes):
        """A named volume given to a container: made by it, the work's, or only read."""
        if '$' in name or '`' in name:
            raise Asks(f'the volume {name!r} cannot be told')
        if not self._makes('volume', name) and writes:
            raise Asks(f'the volume {name} was there before this work and may hold data of something else: '
                       f'use a name of this work')  # fmt: skip

    def _makes(self, kind, name):
        """Whether the line makes what this name stands for: nothing is there, or the work made it (made again, an
        image has another identity)."""
        if (kind, name) in self.plan.creates:
            return True
        identity = self.engine.identity(kind, name)
        if identity is not None and not self.made.holds(kind, name, identity):
            return False
        self.plan.creates.append((kind, name))
        return True

    def _own(self, kind, name):
        """Whether what this name stands for is the work's, or is not there."""
        if (kind, name) in self.plan.creates:
            return True
        identity = self.engine.identity(kind, name)
        if identity is None or self.made.holds(kind, name, identity):
            return True
        return kind == 'container' and self._container_of_the_path(name)

    def _container_of_the_path(self, name):
        """Whether a container mounts the path, or belongs to a compose project started from it."""
        said = self.engine.show(
            'container', name, '{"mounts": {{json .Mounts}}, "labels": {{json .Config.Labels}}}'
        )  # fmt: skip
        try:
            found = json.loads(said or '{}')
        except ValueError:
            return False
        folders = [one.get('Source') for one in found.get('mounts') or [] if one.get('Type') == 'bind']
        folders.append((found.get('labels') or {}).get(f'{PROJECT}.working_dir'))
        return any(one and common.inside(os.path.realpath(one), self.path) for one in folders)

    def _mine(self, kind, names):
        """Raises Asks for a thing that is not the work's."""
        for name in names:
            if '$' in name or '`' in name:
                raise Asks(f'the {kind} {name!r} cannot be told')
            if not self._own(kind, name):
                raise Asks(f'the {kind} {name} was not made by this work')

    def _mounts(self, found, folder):
        """The mounts of the options of a run."""
        for text in values(found, 'volume'):
            source, colon, rest = HERE_NOW.sub(lambda _found: folder, text).partition(':')
            if not colon:
                continue  # a volume with no name, the container's own
            writes = not {'ro', 'readonly'} & set(rest.partition(':')[2].split(','))
            if source[:1] in ('/', '.', '~', '$', '`') or '/' in source:
                self._bind(source, folder, writes)
            else:
                self._volume(source, writes)
        for text in values(found, 'mount'):
            self._mount(text, folder)

    def _mount(self, text, folder):
        """One --mount."""
        given = {}
        for part in next(csv.reader([text]), []):
            key, _equal, value = part.partition('=')
            given[key.strip().lower()] = value
        kind = given.pop('type', 'volume')
        source = given.pop('source', given.pop('src', ''))
        other = [key for key in given if key not in LISTS['mountKeys']]
        if other or kind not in ('bind', 'volume', 'tmpfs'):
            raise Asks(f'a mount with {", ".join(other) or kind} may reach outside the work branch path')
        writes = not any(given.get(key, 'false') in ('', 'true', '1') for key in ('readonly', 'ro'))
        if kind == 'bind':
            self._bind(source, folder, writes)
        elif kind == 'volume' and source:
            self._volume(source, writes)

    def _private(self, found):
        """Raises Asks for a namespace shared with the machine or with another container."""
        for kind, option, value in found:
            if kind == 'private' and (value == 'host' or value.startswith('container:')):
                raise Asks(f'{option}={value} may reach outside the work branch path')

    def _inside(self, image, words):
        """What runs in the container: anything, but what publishes, or reads a local secret file out to the session,
        as the same command does outside one. An image may be the program (hashicorp/terraform apply)."""
        program = re.split(r'[@:]', image.rpartition('/')[2])[0]
        for line in ([program, *words], words):
            try:
                entries = list(self.guard.walk(shlex.join(line), self.path, shared={'home': None}))
            except ValueError as error:
                raise Asks('what it runs in the container cannot be read') from error
            for entry in entries:
                self._published(entry.get('argv') or [''])

    def _published(self, argv):
        """Raises Asks for one command that publishes or names a local secret file."""
        name, args = os.path.basename(argv[0]), argv[1:]
        subs = LISTS['publishes'].get(name, [])
        if args and ('*' in subs or set(subs) & set(args)):
            raise Asks(f'{name} {next((one for one in args if one in subs), args[0])} acts on another system')
        secret = getattr(self.guard, 'SECRET', None)
        for word in args if secret else ():
            for piece in re.split(r'[\s\'"();,|&<>=]+', word):
                if secret.match(os.path.basename(piece)):
                    raise Asks(f'{piece} is a local secret file')

    # The commands of docker.

    def _command(self, words, folder):
        """One command of docker, but compose."""
        words = list(words)
        sub = words.pop(0)
        if sub in LISTS['groups'] and words:
            sub = f'{sub} {words.pop(0)}'
        sub = LISTS['aliases'].get(sub, sub).removeprefix('container ')
        self.label = f'{self.label} {sub}'
        if sub in LISTS['reads'] or '--help' in words[:1]:
            return
        if sub in LISTS['removes']:
            kind, known = LISTS['removes'][sub]
            self._mine(kind, options(words, known)[1])
        elif sub in LISTS['containers']:
            operands = options(words, LISTS['containers'][sub])[1]
            if not operands:
                raise Asks('it names no container of this work')
            self._mine('container', operands[:1] if sub in LISTS['firstOnly'] else operands)
        elif sub in ('run', 'create'):
            self._run(words, folder)
        elif sub == 'build':
            self._build(words, folder)
        elif sub == 'exec':
            found, operands = options(words, LISTS['exec'], interspersed=False)
            self._paths(found, folder)
            self._mine('container', operands[:1])
            self._inside('', operands[1:])
        elif sub == 'cp':
            self._copy(options(words, LISTS['cp'])[1], folder)
        elif sub == 'pull':
            options(words, LISTS['pull'])
        elif sub == 'tag':
            self._tags(options(words, LISTS['tag'])[1][1:])
        elif sub in ('volume create', 'network create'):
            found, operands = options(words, LISTS[sub])
            self._new(sub.partition(' ')[0], [*operands, *values(found, 'name')])
        elif sub in ('network connect', 'network disconnect'):
            self._mine('container', options(words, LISTS[sub])[1][1:])
        else:
            raise Asks('it may act on what this work did not make')

    def _new(self, kind, names):
        """What the line makes: not there yet, or the work's already."""
        for name in names:
            if not self._makes(kind, name):
                raise Asks(f'the {kind} {name} was not made by this work')

    def _tags(self, names):
        """The names a line gives to an image: one that is there loses the image it had, which has to be the work's."""
        for name in names:
            if '$' in name or '`' in name:
                raise Asks(f'the image {name!r} cannot be told')
            if not self._makes('image', name):
                raise Asks(f'the image {name} was there before this work and would lose its name: use a name of this '
                           f'work')  # fmt: skip

    def _paths(self, found, folder):
        """The files the options read or write."""
        for path in values(found, 'path'):
            self._written(self._place(path, folder))

    def _run(self, words, folder):
        """docker run and docker create."""
        found, operands = options(words, LISTS['run'], interspersed=False)
        if not operands:
            return
        self._private(found)
        self._paths(found, folder)
        self._mounts(found, folder)
        entrypoint = values(found, 'entrypoint')[-1:]
        self._inside(operands[0], [*entrypoint, *operands[1:]])
        for name in values(found, 'name'):
            self._makes('container', name)

    def _build(self, words, folder):
        """docker build: its context and the files it writes in the path, and its tags."""
        found, operands = options(words, LISTS['build'])
        self._paths([one for one in found if one[2] != '-'], folder)
        for context in operands:
            if context != '-':
                self._place(context, folder)
        for text in values(found, 'output'):
            given = dict(part.partition('=')[::2] for part in next(csv.reader([text]), []))
            if '' in given.values() and len(given) == 1:
                self._written(self._place(text, folder))  # -o <folder>
                continue
            if given.get('type', 'local') not in ('local', 'tar', 'oci', 'docker', 'inline', 'gha', 'file', 'env'):
                raise Asks(f'{text} sends the image to another system')
            if given.get('push') not in (None, 'false'):
                raise Asks(f'{text} sends the image to another system')
            for key in ('dest', 'src', 'source'):
                if given.get(key, '-') != '-':
                    self._written(self._place(given[key], folder))
            self._tags([given['name']] if given.get('name') else [])
        self._tags(values(found, 'tag'))

    def _copy(self, operands, folder):
        """docker cp: a container of the work, and a path of the machine in the path."""
        for index, word in enumerate(operands):
            container, colon, _inside = word.partition(':')
            if colon and '/' not in container and not container.startswith('.'):
                self._mine('container', [container])
            elif word != '-':
                path = self._place(word, folder)
                if index:
                    self._written(path)

    # The commands of compose.

    def _compose(self, program, args, folder, entry):
        """One command of compose, its files read by compose itself."""
        lists = LISTS['compose']
        found, words = options(args, lists['global'], interspersed=False)
        if not words or words[0] in lists['reads'] or '--help' in words[1:2]:
            return
        sub, rest = words[0], words[1:]
        self.label = f'{" ".join(program[:1])} compose {sub}' if program[0] != 'docker-compose' else f'compose {sub}'
        starts = lists['start'].get(sub)
        if starts is None and sub not in ('exec', 'rm', 'down', 'cp', *lists['own']):
            raise Asks('it may act on what this work did not make')
        if program[0] == 'docker-compose' and self.engine.elsewhere():
            raise Asks(f'its engine is on another machine: {self.engine.elsewhere()}')
        self._files(found, folder)
        given = [part for _kind, option, value in found for part in (option, value) if part]
        known = starts if starts is not None else lists.get(sub) if sub in ('exec', 'rm', 'down') else None
        opts, operands = options(rest, known, interspersed=sub not in ('run', 'exec')) if known else ([], rest)
        # A service named starts whatever its profile: they are all read, so it is found.
        named = operands[:1] if sub in ('run', 'exec') else operands if starts is not None else []
        profiles = ['--profile', '*'] if named or starts is None else []
        config = self.engine.compose([*program, *given, *profiles], folder, {**entry['vars'], **entry['env']})
        if config is None:
            raise Asks('its files cannot be read')
        self._project(config['name'])
        if starts is not None:
            self._services(config, named, folder, sub, {option for _kind, option, _value in opts})
        if sub == 'run':
            self._paths(opts, folder)
            self._mounts(opts, folder)
            service = config['services'].get(named[0] if named else '', {})
            self._inside(service.get('image') or '', [*values(opts, 'entrypoint')[-1:], *operands[1:]])
            for name in values(opts, 'name'):
                self._makes('container', name)
        elif sub == 'exec':
            self._inside('', operands[1:])
        elif sub == 'cp':
            for word in operands:
                if ':' not in word and word != '-' and not word.startswith('-'):
                    self._written(self._place(word, folder))
        elif sub == 'down':
            self._down(opts, config)

    def _files(self, found, folder):
        """The files compose reads: the ones named, in the path; with none, one in the path from the folder up."""
        self._paths(found, folder)
        files = values(found, 'file')
        for file in files:
            self._place(file, folder)
        at = next((os.path.join(folder, one) for one in values(found, 'path')[-1:]), folder)
        at = os.path.realpath(at if os.path.isdir(at) else folder)
        while not files:
            if any(re.fullmatch(r'(docker-)?compose\.ya?ml', one) for one in os.listdir(at)):
                return
            if at == self.path or not common.inside(at, self.path):
                raise Asks('no compose file in the work branch path')
            at = os.path.dirname(at)

    def _project(self, name):
        """Raises Asks for a project another folder started: the same name is the same containers and volumes."""
        for folder in self.engine.project_folders(name):
            if not folder or not common.inside(os.path.realpath(folder), self.path):
                raise Asks(f'the compose project {name} is running from {folder or "another folder"}: '
                           f'give this one a name of its own (-p <name>)')  # fmt: skip

    def _services(self, config, named, folder, sub, given):
        """The services a command starts, with the ones they wait for (build: only when it is told to): each one's
        mounts and rights. given: the options of the command. An image that is there is built again only by build and
        --build."""
        services, left, seen = config.get('services') or {}, list(named or config.get('services') or {}), []
        while left:
            name = left.pop()
            if name in seen:
                continue
            if name not in services:
                raise Asks(f'its files have no service {name}')
            seen.append(name)
            if sub != 'build' or '--with-dependencies' in given:
                left += list(services[name].get('depends_on') or {})
        volumes = config.get('volumes') or {}
        for name in sorted(seen):
            self._service(name, services[name], volumes, folder, sub in ('build', 'pull'))
            for kind in ('secrets', 'configs'):
                for one in services[name].get(kind) or []:
                    file = (config.get(kind) or {}).get(one.get('source'), {}).get('file')
                    if file:
                        self._place(file, folder)
            if services[name].get('build') and sub != 'pull':
                image = services[name].get('image') or f'{config["name"]}-{name}'
                again = sub == 'build' or '--build' in given or services[name].get('pull_policy') == 'build'
                if again or self._makes('image', image):
                    self._tags([image, *(services[name]['build'].get('tags') or [])])
        for one in (config.get('networks') or {}).values():
            if sub not in ('build', 'pull') and one and not one.get('external') and one.get('name'):
                self._makes('network', one['name'])

    def _service(self, name, service, volumes, folder, only_builds):
        """One service: what it asks for that a process has not, its mounts, its build."""
        lists = LISTS['compose']
        for key, value in service.items():
            if value in (None, False, '', [], {}) or key in lists['service'] or key.startswith('x-'):
                continue
            if key in lists['private'] and not re.match(r'host$|container:', str(value)):
                continue
            if key == 'build':
                self._service_build(name, value, folder)
            elif key == 'volumes':
                for mount in value if not only_builds else ():
                    self._service_mount(name, mount, volumes, folder)
            elif key not in ('secrets', 'configs'):
                raise Asks(f'{key} of the service {name} may reach outside the work branch path')

    def _service_build(self, name, build, folder):
        """The build of a service."""
        other = [key for key, value in build.items() if value and key not in LISTS['compose']['build_keys']]
        if other:
            raise Asks(f'{other[0]} of the build of {name} may reach outside the work branch path')
        context = self._place(build.get('context') or '.', folder)
        if build.get('dockerfile') and not build.get('dockerfile_inline'):
            self._place(build['dockerfile'], context)

    def _service_mount(self, name, mount, volumes, folder):
        """One mount of a service, as compose resolved it."""
        kind, source, writes = mount.get('type'), mount.get('source'), not mount.get('read_only')
        if kind == 'bind':
            self._bind(source, folder, writes)
        elif kind == 'volume' and source:
            volume = volumes.get(source) or {}
            if volume.get('driver_opts') or volume.get('driver', 'local') != 'local':
                raise Asks(f'the volume {source} of the service {name} may reach outside the work branch path')
            self._volume(volume.get('name') or source, writes)
        elif kind not in ('volume', 'tmpfs', 'image'):
            raise Asks(f'a mount {kind} of the service {name} may reach outside the work branch path')

    def _down(self, found, config):
        """compose down: with -v it removes the volumes of the project, with --rmi its images."""
        if {'-v', '--volumes'} & {option for _kind, option, _value in found}:
            for name, volume in (config.get('volumes') or {}).items():
                if not (volume or {}).get('external'):
                    self._mine('volume', [(volume or {}).get('name') or name])
        if 'all' in values(found, 'rmi'):
            raise Asks('--rmi all removes images other works use; --rmi local removes the ones built here')

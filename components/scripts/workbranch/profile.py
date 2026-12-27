"""The profile of the entry: the layout and the programs of a profile file, read and checked once, every path
resolved (root against the profile's folder, the others against root). Profile(file) raises common.Usage, naming the
field, for a file that cannot be read or a field that is wrong (PROFILE_KEYS: the fields it reads; IGNORED_KEYS: those
it leaves to the caller; PROGRAMS: the programs it may name); its methods give a program (program), the data root and
the statuses of the requests (requests_layout), the bytes of the archive's README (readme_text) and whether the flow
locks of a session apply (locked). ./docs/guide/workbranch.md "The profile" says each field.

Used alone, with the folder above ./workbranch/ on sys.path; nothing runs on import:

    from workbranch.profile import Profile

    profile = Profile('/srv/acme/flow.json')
    print(profile.works, profile.remote, profile.program('git_flow'))
"""

import json
import os
import re
import shlex
import shutil
import subprocess

from . import common, points, requests, steps
from .entry_shared import ENTRY, MERGE_REFUSED

PROGRAMS = ('git_flow', 'guard_bash', 'run_record', 'index_py', 'index_driver_lib', 'session_names')
PROFILE_KEYS = ('root', 'works', 'repository', 'remote', 'kind', 'branch_types', 'programs', 'scanner', 'data_root',
                'requests', 'index_config', 'index_args', 'env_files', 'language', 'home', 'locks',
                'local_start', 'bases', 'record_keys', 'legacy_record', 'kinds', 'points', 'work_files',
                'merge_refused', 'steps', 'command', 'test_points', 'work_name', 'agent_env',
                'archive_readme')  # fmt: skip
# The fields a profile may hold that workbranch never reads: "caller", any JSON value, for the program that calls it,
# so one profile file serves both.
IGNORED_KEYS = ('caller',)


class Profile:
    """The layout and programs of a profile file, every path resolved: root against the profile's folder, the others
    against root."""

    def __init__(self, file):
        """Reads and checks the profile; raises common.Usage for a file that cannot be read or a wrong field."""
        self.file = os.path.abspath(file)
        try:
            with open(self.file, encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise common.Usage(f'the profile cannot be read: {file}: {error}') from error
        if not isinstance(data, dict):
            raise common.Usage(f'the profile is not a JSON object: {file}')
        unknown = sorted(set(data) - set(PROFILE_KEYS) - set(IGNORED_KEYS))
        if unknown:
            raise common.Usage(f'not a field of a profile: {", ".join(unknown)}')
        self.data = data
        self.root = os.path.normpath(os.path.join(os.path.dirname(self.file), self.text('root', '.')))
        self.works = self.path(self.text('works'))
        self.repository = self.text('repository', 'root')
        if self.repository not in ('root', 'given'):
            raise common.Usage('the profile repository is "root" or "given"')
        self.bases = data.get('bases')
        if self.bases is not None and (
            not isinstance(self.bases, list) or not all(isinstance(b, str) and b for b in self.bases)
        ):
            raise common.Usage('the profile bases is a list of folders')
        self.remote = self.text('remote')
        self.kind = self.text('kind')
        self.kinds = data.get('kinds')
        if self.kinds is not None and (
            not isinstance(self.kinds, dict)
            or not all(isinstance(k, str) and k and isinstance(v, str) and v for k, v in self.kinds.items())
            or self.bases is None
            or set(self.kinds) - set(self.bases)
        ):
            raise common.Usage('the profile kinds is an object from a base folder of the profile bases to a kind')
        self.merge_refused = data.get('merge_refused') or {}
        if not isinstance(self.merge_refused, dict) or not all(
            isinstance(t, str) and t and v in MERGE_REFUSED for t, v in self.merge_refused.items()
        ):
            raise common.Usage(f'the profile merge_refused is an object from a work type of the flow to one of: '
                               f'{", ".join(MERGE_REFUSED)}')  # fmt: skip
        self.types = data.get('branch_types')
        if self.types is not None and (
            not isinstance(self.types, list) or not all(isinstance(t, str) and t for t in self.types)
        ):
            raise common.Usage('the profile branch_types is a list of names')
        programs = data.get('programs') or {}
        if not isinstance(programs, dict) or set(programs) - set(PROGRAMS):
            raise common.Usage(f'the profile programs is an object of: {", ".join(PROGRAMS)}')
        self.programs = {name: self.read_program(name, programs.get(name)) for name in PROGRAMS}
        if not self.programs['git_flow']:
            raise common.Usage('the profile names no git_flow program')
        self.scanner = self.argv('scanner')
        # How the "next:" lines name the program a caller runs (the caller's own command); default this program's name.
        self.command = self.text('command', os.path.basename(ENTRY))
        self.points = self.read_points(data.get('points'))
        self.test_points = self.read_test_points(data.get('test_points'))
        # The globs of the files that may sit beside the paths in a work folder; None (absent): close judges only
        # the paths, and removes whatever else the folder holds.
        self.work_files = data.get('work_files')
        if self.work_files is not None and (
            not isinstance(self.work_files, list) or not all(isinstance(g, str) and g for g in self.work_files)
        ):
            raise common.Usage('the profile work_files is a list of globs (non-empty strings)')
        # The index program's global options: --config <the profile's index_config, resolved against root> first,
        # then the profile's index_args, given before each of its commands.
        config = self.path(data['index_config']) if data.get('index_config') is not None else None
        self.index_config = config
        self.index_args = (['--config', config] if config else []) + self.filled(self.words('index_args'))
        self.env_files = data.get('env_files') is True
        self.local_start = data.get('local_start') is True
        self.home = self.path(data['home']) if data.get('home') else None
        self.locks = self.read_locks(data.get('locks', True))
        self.language = data.get('language')
        if self.language is not None and (not isinstance(self.language, dict) or set(self.language) != {'from', 'to'}):
            raise common.Usage('the profile language is {"from": "<settings file>", "to": "<its place in a path>"}')
        self.statuses = requests.Statuses.of(data['requests']) if data.get('requests') is not None else None
        self.steps = steps.Words.of(data['steps']) if data.get('steps') is not None else None
        self.data_root = self.read_data_root(data.get('data_root'))
        self.record_keys = self.words('record_keys')
        self.work_name = self.read_work_name(data.get('work_name'))
        # The variable that says an agent runs the command (set and not empty); None: --session says it.
        self.agent_env = self.text('agent_env') if data.get('agent_env') is not None else None
        # The file whose bytes an archive or a drop writes as the README of the archive; None: the component's text.
        self.archive_readme = self.path(self.text('archive_readme')) if data.get('archive_readme') is not None else None
        self.legacy_record = data.get('legacy_record')
        if self.legacy_record is not None and (
            not isinstance(self.legacy_record, dict)
            or not {'section', 'keys'} <= set(self.legacy_record) <= {'section', 'keys', 'default_base', 'release'}
        ):
            raise common.Usage('the profile legacy_record is {"section": "<prefix>", "keys": {"<old key>": "<new key>"}'
                               ', "default_base": "<base>", "release": "<old key>"}, the last two '
                               'optional')  # fmt: skip

    @staticmethod
    def read_work_name(value):
        """The work_name field: {'pattern': a compiled regex or None, 'source': its text, 'default': 'date-slug' or
        'slug'}; absent: no pattern and the slug, today's behavior."""
        if value is None:
            return {'pattern': None, 'source': None, 'default': 'slug'}
        shape = 'the profile work_name is {"pattern": "<regex>", "default": "date-slug" | "slug"}'
        if not isinstance(value, dict) or not set(value) <= {'pattern', 'default'}:
            raise common.Usage(shape)
        source = value.get('pattern')
        default = value.get('default', 'slug')
        if (source is not None and (not isinstance(source, str) or not source)) or default not in ('date-slug', 'slug'):
            raise common.Usage(shape)
        try:
            pattern = re.compile(source) if source is not None else None
        except re.error as error:
            raise common.Usage(f'the profile work_name pattern is no regex: {source}: {error}') from error
        return {'pattern': pattern, 'source': source, 'default': default}

    def text(self, key, default=None):
        """A field that is a non-empty string (default when absent; common.Usage when absent with no default)."""
        value = self.data.get(key, default)
        if not isinstance(value, str) or not value:
            raise common.Usage(f'the profile needs {key}: a non-empty string')
        return value

    def words(self, key):
        """A field that is a list of strings ([] when absent)."""
        value = self.data.get(key) or []
        if not isinstance(value, list) or not all(isinstance(word, str) for word in value):
            raise common.Usage(f'the profile {key} is a list of strings')
        return value

    def filled(self, words):
        """The words of an argv of the profile, {root} replaced by the profile's root and {profile} by the absolute
        path of the profile file, anywhere in a word; any other {name} stays as it is."""
        places = {'{root}': self.root, '{profile}': self.file}
        return [re.sub(r'\{(?:root|profile)\}', lambda found: places[found[0]], word) for word in words]

    def command_words(self, words):
        """An argv of the profile as it is started: its words filled, then the first one, when it holds a slash, a path
        resolved against root (a bare name is looked up on the PATH); the other words as they are."""
        first, *rest = self.filled(words)
        return [self.path(first) if '/' in first else first, *rest]

    def argv(self, key):
        """A command (a list of strings: command_words), or None when absent."""
        value = self.words(key)
        return self.command_words(value) if value else None

    def read_program(self, name, value):
        """A program of the profile: a path, resolved against root (None when absent), or, but for index_driver_lib (a
        library that is sourced), a list, the argv it is started with (command_words). common.Usage, naming the
        field, for an empty list, a word that is no text and a program that does not exist: its first word (guard_bash,
        a Python file loaded as a module, is not started) and, after an interpreter, its file."""
        if not isinstance(value, list):
            return self.path(value) if value else None
        field = f'the profile programs {name}'
        if name == 'index_driver_lib':
            raise common.Usage(f'{field} is a path (a bash library that is sourced), never an argv')
        if not value or not all(isinstance(word, str) and word for word in value):
            raise common.Usage(f'{field} is a path or an argv (a list of non-empty strings)')
        words = self.command_words(value)
        at = common.program_at(words)
        if name == 'guard_bash':
            if at is None:
                raise common.Usage(f'{field} names no Python file to load: {shlex.join(words)}')
        elif shutil.which(words[0]) is None:
            raise common.Usage(f'{field} names a program that cannot be run: {words[0]}')
        if (at or name == 'guard_bash') and not os.path.isfile(words[at]):
            raise common.Usage(f'{field} names a program that does not exist: {words[at]}')
        return words

    def read_points(self, value):
        """The programs of the points: {point: argv} (command_words); {} when the profile has none. common.Usage for
        anything else."""
        if value is None:
            return {}
        if (
            not isinstance(value, dict)
            or set(value) - set(points.POINTS)
            or not all(
                isinstance(words, list) and words and all(isinstance(word, str) and word for word in words)
                for words in value.values()
            )
        ):
            raise common.Usage(f'the profile points is an object of: {", ".join(points.POINTS)}, each an argv '
                               '(a list of non-empty strings)')  # fmt: skip
        return {name: self.command_words(words) for name, words in value.items()}

    def read_test_points(self, value):
        """The test points of a transition commit: {moment: shell command line}; {} when the profile has none (a real
        profile). common.Usage for anything else, an unknown moment included."""
        if value is None:
            return {}
        if (
            not isinstance(value, dict)
            or set(value) - set(points.TEST_POINTS)
            or not all(isinstance(line, str) and line.strip() for line in value.values())
        ):
            raise common.Usage(f'the profile test_points is an object of: {", ".join(points.TEST_POINTS)}, each a '
                               'shell command line (a non-empty string)')  # fmt: skip
        return dict(value)

    def read_locks(self, value):
        """The locks: true, false, {"env": <name>} or {"env": <name>, "program": <argv>} (command_words). common.Usage
        for anything else."""
        if isinstance(value, bool):
            return value
        program = value.get('program') if isinstance(value, dict) else None
        if not (
            isinstance(value, dict)
            and set(value) in ({'env'}, {'env', 'program'})
            and isinstance(value['env'], str)
            and value['env']
            and (
                program is None
                and 'program' not in value
                or isinstance(program, list)
                and program
                and all(isinstance(word, str) and word for word in program)
            )
        ):
            raise common.Usage('the profile locks is true, false, {"env": "<name>"} or {"env": "<name>", "program": '
                               '<argv>} (a list of non-empty strings)')  # fmt: skip
        if program is None:
            return {'env': value['env']}
        return {'env': value['env'], 'program': self.command_words(program)}

    def path(self, value):
        """A path of the profile: absolute, or relative to root."""
        if not isinstance(value, str) or not value:
            raise common.Usage(f'a path of the profile is a non-empty string: {value!r}')
        return os.path.normpath(os.path.join(self.root, value))

    def read_data_root(self, value):
        """The data root: {'in', 'repo', 'rel', 'abs', 'branch', 'remote'}, or None when the profile has none."""
        if value is None:
            return None
        if not isinstance(value, dict) or value.get('in') not in ('work', 'own'):
            raise common.Usage('the profile data_root is an object whose "in" is "work" or "own"')
        if value['in'] == 'work':
            if self.repository != 'root' or 'repository' in value:
                raise common.Usage('a data root "in" the work repository needs the profile repository "root" and no '
                                   'data_root repository of its own')  # fmt: skip
            repo = self.root
        else:
            if not value.get('repository'):
                raise common.Usage('a data root "own" names its repository')
            repo = self.path(value['repository'])
        rel = value.get('path', '.')
        branch = value.get('branch')
        # A data root of its own may name no branch: the one checked out in it when a command runs (data_branch).
        unnamed = branch is None and value['in'] == 'own'
        if not isinstance(rel, str) or not (unnamed or isinstance(branch, str) and branch):
            raise common.Usage('the profile data_root needs path (a string) and branch')
        remote = value.get('remote', self.remote if value['in'] == 'work' else None)
        if remote is not None and (not isinstance(remote, str) or not remote):
            raise common.Usage('the profile data_root remote is a name or null')
        return {'in': value['in'], 'repo': repo, 'rel': rel, 'abs': os.path.normpath(os.path.join(repo, rel)),
                'branch': branch, 'remote': remote}  # fmt: skip

    def program(self, name):
        """A program of the profile (read_program: a path or an argv); common.Usage when the profile names none."""
        if not self.programs.get(name):
            raise common.Usage(f'the profile names no {name} program')
        return self.programs[name]

    def readme_text(self):
        """The bytes of the file archive_readme names, or None with no such field; common.Usage when it cannot be
        read."""
        if self.archive_readme is None:
            return None
        try:
            with open(self.archive_readme, 'rb') as handle:
                return handle.read()
        except OSError as error:
            raise common.Usage(f'the profile archive_readme cannot be read: {self.archive_readme}: '
                               f'{error.strerror}; nothing was changed') from error  # fmt: skip

    def requests_layout(self):
        """(the data root, the statuses, the index program); common.Usage when the profile lacks one."""
        if self.data_root is None or self.statuses is None:
            raise common.Usage('the profile names no data_root and requests')
        return self.data_root, self.statuses, self.program('index_py')

    def locked(self):
        """Whether the flow locks of a session apply to the hooks: the profile's locks, or, for {"env": <name>},
        whether that variable is set and not empty (the variable named by the profile, the caller's choice). With a
        "program" too, the variable empty or unset: the program is run from root, stdin closed, its stdout dropped;
        exit 1 says surely no session and releases them, any other exit or a program that cannot run holds them."""
        if isinstance(self.locks, bool):
            return self.locks
        if os.environ.get(self.locks['env']):
            return True
        if 'program' not in self.locks:
            return False
        try:
            done = subprocess.run(self.locks['program'], cwd=self.root, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, check=False)  # fmt: skip
        except OSError:
            return True
        return done.returncode != 1

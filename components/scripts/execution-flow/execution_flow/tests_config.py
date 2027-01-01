"""How the test of a changed file is known: by its language, and, for what leaves the pattern, by the project.

A configuration is {"<project>": {...}}, "*" being every project, with any of these:
  languages  [{"files": ["*.go"], "tests": ["{dir}/{name}_test.go"], ...}]: the first one that has the file wins
    tests           where its test is: {dir}, {name} and {ext} are of the file, **/ is any folder, the nearest wins
    imports, names  with no test there, how another file says it uses this one: a pattern with the path it imports, or
                    with its name
    script          a command that takes every changed file of these, {files}
    none            why it needs no test, when none was found
  runners    {"web/": "npm --prefix web test -- {inside}"}: how one test file of a folder runs (test_runners.py)
  paths      {"src/": ["scripts/check-layers.test.mjs"]}: the tests of a folder (its line ends in /) or of a file: a
             test file, or a command; one of a folder proves its files only when it is given them, {files}
  none       {"src/version.ts": "made by the build"}: why a file needs no test
  kinds      the lint, the build and the tests of a kind of project (projects.py); the one of a project takes the
             place of the one with its tool and manifest
  tools      {"node": "bash scripts/node.sh --dir {root}"}: what comes before each command of a tool
The languages of the program are in tests-config.json, beside it; each file given comes before the one before it.

Example:
    config = of_project(["custom/tests-config.json"], "billing-api")
    by_language("src/a.ts", config, ["src/a.ts", "src/a.spec.ts"])  # ["src/a.spec.ts"]
"""

import fnmatch
import json
import os
import re

from .config import any_of, section
from .selection import own_subject

DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests-config.json')
EMPTY = {'kinds': [], 'tools': {}, 'languages': [], 'runners': {}, 'paths': {}, 'none': {}}
LISTS = section('tests')
PLACE = re.compile(r'\{(dir|name|ext)\}')
ANYWHERE = '**/'
WRITTEN = re.compile(r'["\'`]([^"\'`\n]+)["\'`]')  # a text between quotes


def read(path):
    """A configuration; {} with no file. ValueError when it has a part it does not know."""
    try:
        with open(path, encoding='utf-8') as file:
            whole = json.load(file)
    except FileNotFoundError:
        return {}
    for project, part in whole.items():
        wrong = set(part) - set(EMPTY)
        if wrong:
            raise ValueError(f'{path}: {project} has {", ".join(sorted(wrong))}: only {", ".join(EMPTY)}')
    return whole


def join(base, part):
    """A part over another: its languages first, its lines over the same ones, its tests added."""
    paths = {where: list(tests) for where, tests in base['paths'].items()}
    for where, tests in part.get('paths', {}).items():
        paths[where] = [*paths.get(where, []), *(test for test in tests if test not in paths.get(where, []))]
    mine = part.get('kinds', [])
    replaced = {(kind['tool'], kind['manifest']) for kind in mine}
    return {
        'kinds': [*mine, *(kind for kind in base['kinds'] if (kind['tool'], kind['manifest']) not in replaced)],
        'tools': {**base['tools'], **part.get('tools', {})},
        'languages': [*part.get('languages', []), *base['languages']],
        'runners': {**base['runners'], **part.get('runners', {})},
        'paths': paths,
        'none': {**base['none'], **part.get('none', {})},
    }


def of_project(files, project):
    """The configuration of a project, from the program's own and these files."""
    found = EMPTY
    for path in (DEFAULT, *files):
        whole = read(path)
        for name in ('*', project):
            found = join(found, whole.get(name, {}))
    return found


def keep(path, project, part):
    """Adds a part to the ones of a project in a file."""
    whole = read(path)
    whole[project] = {name: value for name, value in join({**EMPTY, **whole.get(project, {})}, part).items() if value}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(f'{path}.new', 'w', encoding='utf-8') as file:
        file.write(json.dumps(whole, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    os.replace(f'{path}.new', path)


def _is(path, pattern):
    """Whether a path is one of a pattern: of its name, or, with a /, of all of it. Only a * or a ? makes a pattern:
    without them it names one file or folder, whatever else its name holds ([...locale] of a route is no set)."""
    if pattern.endswith('/'):
        return path.startswith(pattern)
    whole = path if '/' in pattern else os.path.basename(path)
    return fnmatch.fnmatchcase(whole, pattern) if any(mark in pattern for mark in '*?') else whole == pattern


def language_of(path, config):
    """The language of a file; {} when none has it."""
    return next((one for one in config['languages'] if any(_is(path, name) for name in one['files'])), {})


def _near(path, other):
    """How near two files are: the folders they share, from the top and in all."""
    mine, folders = path.split('/')[:-1], other.split('/')[:-1]
    return len(os.path.commonprefix([mine, folders])), len(set(mine) & set(folders))


def _nearest(path, found):
    """The nearest ones of these files."""
    best = max((_near(path, other) for other in found), default=None)
    return [other for other in found if _near(path, other) == best]


def by_language(path, config, files):
    """The test files of a file, where its language says they are: those of the first place that has one."""
    folder, name = os.path.split(path)
    stem, extension = os.path.splitext(name)
    values = {'dir': folder or '.', 'name': stem, 'ext': extension}
    for pattern in language_of(path, config).get('tests', []):
        place = os.path.normpath(PLACE.sub(lambda match: values[match[1]], pattern))
        if pattern.startswith(ANYWHERE):
            end = place[len(ANYWHERE) :]
            found = [one for one in files if one == end or one.endswith('/' + end)]
        else:
            found = [one for one in files if one == place]
        found = _nearest(path, [one for one in found if not own_subject(one, path, files)])
        if found:
            return found
    return []


def _uses(other, path, pattern, text):
    """Whether a text, of another file, uses this one: a relative import is resolved, any other goes by its end."""
    stem = os.path.splitext(path)[0]
    for found in re.finditer(pattern, text):
        named = found.groupdict().get('path')
        if named is None:
            return True
        named = os.path.splitext(named)[0] if not named.endswith(os.path.basename(stem)) else named
        if named.startswith('.'):
            if os.path.normpath(os.path.join(os.path.dirname(other), named)) == stem:
                return True
        else:  # an alias: @app/core/a is <a folder>/core/a
            inside = named.partition('/')[2]
            if stem.endswith('/' + named) or ('/' in inside and stem.endswith('/' + inside)) or stem == inside:
                return True
    return False


def by_use(path, config, files, search, read):
    """The tests that use a file, else those of the files that use it, one level only: the nearest ones, at most
    mostByUse. search(pattern): the files with it; read(file): its text."""
    language, name = language_of(path, config), os.path.splitext(os.path.basename(path))[0]
    pattern = (language.get('imports') or language.get('names') or '').replace('{name}', re.escape(name))
    if not pattern:
        return []
    users = [
        other
        for other in search(re.escape(name))
        if other != path and language_of(other, config) is language and _uses(other, path, pattern, read(other) or '')
    ]
    tests = [other for other in users if any_of(LISTS['files']).search(os.path.basename(other))]
    tests = tests or sorted({test for other in users for test in by_language(other, config, files)})
    return sorted(tests, key=lambda test: _near(path, test), reverse=True)[: LISTS['mostByUse']]


def _fits(written, path):
    """Whether a path a test writes with holes in it ("src/styles/identity-${id}.css", "styles/*.css") may be this one.
    It has to name something besides the holes and the extension."""
    holes, extension = any_of(LISTS['holes']), os.path.splitext(path)[1]
    written = re.sub(r'^(\.{1,2}/)+', '', written)
    if not extension or not written.endswith(extension) or not holes.search(written):
        return False
    names = re.split(r'[/.]', holes.sub('/', written[: -len(extension)]))
    if not any(len(part) >= LISTS['shortestName'] for part in names):
        return False
    pattern, end = '', 0
    for hole in holes.finditer(written):
        whole = hole.start() == 0 or hole[0] == '**'  # the folder it starts from, or any of them
        pattern += re.escape(written[end : hole.start()]) + ('.*' if whole else '[^/]*')
        end = hole.end()
    return bool(re.fullmatch(f'(?:.*/)?{pattern}{re.escape(written[end:])}', path))


def by_holes(path, search, read):
    """The tests that read a file by a name they put together: it is written whole nowhere. search and read: as in
    by_use."""
    extension = os.path.splitext(path)[1]
    if not extension:
        return []
    found = search(re.escape(extension) + '["\'`]')
    tests = [other for other in found if other != path and any_of(LISTS['files']).search(os.path.basename(other))]
    return [test for test in tests if any(_fits(written, path) for written in WRITTEN.findall(read(test) or ''))]


def only_judged(path, config):
    """Why no test is asked of a file of a language that may have one, when none was found; '' for any other file."""
    language = language_of(path, config)
    return language.get('none', '') if language.get('tests') else ''


def by_project(path, config):
    """The tests the project adds for a file: [(the folder or the file of the line, test)]."""
    return [(where, test) for where, tests in config['paths'].items() if _is(path, where) for test in tests]


def said_none(path, config):
    """Why the project says a file needs no test; '' when it says nothing of it."""
    return next((why for where, why in config['none'].items() if _is(path, where)), '')


def never_a_test(path, config):
    """Why a file is no test, whatever its name: the word of the project, or of a language whose files never have one
    (what a build reads); '' when nothing says it."""
    language = language_of(path, config)
    return said_none(path, config) or ('' if language.get('tests') else language.get('none', ''))


def needs_none(path, config):
    """Why a file needs no test; '' when it needs one."""
    return said_none(path, config) or language_of(path, config).get('none', '')

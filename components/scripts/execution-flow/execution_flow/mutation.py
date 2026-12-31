"""Whether the tests of a change would see an error in it: small errors are put in the lines that changed, one at a
time, and one that no test fails with survived. The tool of each kind of project is in tests-config.json (mutation):

  makes, install  what the tool leaves when installed, in a folder git ignores, and the command that installs it: the
                  project itself gets no dependency
  run, report     the command, and the JSON it writes (the mutation testing report schema, which Stryker writes)
  leaves          a folder of the project the command works in, removed after it
  config, options the file it reads, and what is always in it. No path with a pattern goes in the command itself: a
                  protection of the workspace could not tell where it leads
  changed         how it takes the lines: "lines" (a.ts:5-9, StrykerJS) or "characters" ({30..81}, Stryker.NET)
  mostLines       how many changed lines it takes, the first ones: the others are said

Each error runs only the tests that reach its line, up to the first that fails. A line of test says how (mutation):

  install, makes  the tool with the runner of that test tool, which knows the tests that reach each line
  options         what is in the file it reads because of that runner
  stops           with no such runner, the command that runs all the tests of the file, up to the first that fails
  apart           what a test, or a file it imports, has when it starts the code in another process, where no runner
                  sees the lines: then stops

A survivor needs an answer: a better test, seen when it runs again, or why it does not matter, kept by its id.

The result is kept per file (results): its content and that of its tests, the lines that got errors and those over the
limit, and its survivors. It holds while they keep their content, for those lines only: a file whose result holds gets
no error again (items_of, seen), whatever changed in the others of its run. One that was over the limit whole got none:
its result holds only while the others still fill that limit.

Example:
    items, missing, left, held = items_of(known, {"src/a.ts": ["src/a.spec.ts"]}, {"src/a.ts": [5, 6, 9]}, read)
    prepare("/w/acme", items[-1])  # then its command runs
    survivors("/w/acme", items[-1])  # [{"id": "1f0c22aa", "path": "src/a.ts", "say": "src/a.ts:5: a > 1 became ..."}]
"""

import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess

from .config import any_of, section

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNK = re.compile(r'^@@ -\S+ \+(\d+)(?:,(\d+))? @@', re.MULTILINE)
LISTS = section('mutation')
HELPERS = {  # what the commands of tests-config.json find in the folder of the tool
    'mutation-ps.sh': 'bin/ps',
    'mutation-run.mjs': 'run.mjs',
    'mutation-jest.mjs': 'jest.mjs',
    'mutation-node.mjs': 'node.mjs',
    'mutation-stop.mjs': 'stop.mjs',
}
ESCAPED = re.compile(r'[\[\](){}*!]')


class BrokenTool(Exception):
    """The tool gave no report: nothing is known of the tests."""


def changed_lines(repo, base, path, text):
    """The numbers of the lines of a file that changed since the base, less the empty ones and the comments."""
    line = ['git', '-C', repo, 'diff', '--no-ext-diff', '--no-textconv', '-U0', base, '--', path]
    done = subprocess.run(line, capture_output=True, text=True, errors='replace', check=True)
    lines = text.splitlines()
    numbers = [
        number
        for start, count in CHUNK.findall(done.stdout)
        for number in range(int(start), int(start) + int(count or 1))
    ]
    known = subprocess.run(['git', '-C', repo, 'cat-file', '-e', f'{base}:{path}'], capture_output=True, check=False)
    if not done.stdout and known.returncode:  # a new file, not added yet
        numbers = range(1, len(lines) + 1)
    nothing = any_of(LISTS['noCode'])
    return [number for number in numbers if number <= len(lines) and not nothing.search(lines[number - 1])]


def start_of(repo, base):
    """The commit a change is read from: where the work left its base."""
    line = ['git', '-C', repo, 'merge-base', base or 'HEAD', 'HEAD']
    return subprocess.run(line, capture_output=True, text=True, check=True).stdout.strip()


def ranges(numbers):
    """The first and the last of each run of numbers."""
    found = []
    for number in sorted(numbers):
        if found and found[-1][1] == number - 1:
            found[-1][1] = number
        else:
            found.append([number, number])
    return found


def characters(text, first, last):
    """Where some lines start and end in a text, in characters."""
    lines = text.splitlines(True)
    return sum(map(len, lines[: first - 1])), sum(map(len, lines[:last]))


def _named(path):
    """A path as a pattern of Stryker that is only it: a bracket of its name is none of the pattern. Each one in a class
    of its own, since Stryker takes no lines with a pattern."""
    return ESCAPED.sub(lambda found: '?' if found[0] == '!' else f'[{found[0]}]', path)


def _cut(files, most):
    """({file: its lines}, up to so many lines in all; {file: its lines left out}, {file: that, as said})."""
    kept, over, said, room = {}, {}, {}, most
    for path, numbers in sorted(files.items()):
        if numbers[:room]:
            kept[path] = numbers[:room]
        if numbers[room:]:
            over[path] = numbers[room:]
            said[path] = f'{path}: {len(numbers[room:])} changed lines, over the {most} of one run'
        room -= len(numbers[:room])
    return kept, over, said


def _with_room(valid, most):
    """These results, {file: its result or None}, less those of the files that were over the limit whole, once a run
    has room for them: another file runs, or the errors of the others no longer fill it."""
    room = None in valid.values() or sum(len(result['lines']) for result in valid.values()) < most
    return {path: None if room and not (result and result['lines']) else result for path, result in valid.items()}


def items_of(known, tests, lines, read, seen=None):
    """(the mutation of these files, {file: its tests}, on the lines of each that changed, with the install of its tool
    first; the tools nobody said how to run; the files left out, and why; the results of before that hold, whose files
    get no error). seen(file, its tests, its lines): the result of before that holds for them, or None."""
    groups, left, held = {}, [], []
    for path in sorted(tests):
        if not lines.get(path):
            continue
        found = [known.of_test(test, path) for test in tests[path]]
        found = [one for one in found if one]
        if not found:
            left.append(f'{path}: no tool puts errors in it')
        for key, test in found:
            _mine, files, of_file = groups.setdefault(key, (key, {}, {}))
            files[path] = lines[path]
            of_file.setdefault(path, set()).add(test)
    items, missing, installs = [], set(), {}
    for (at, number, manifest, project), files, of_file in groups.values():
        kind = known.config['kinds'][at]
        valid = {path: seen(path, sorted(of_file[path]), files[path]) for path in files} if seen else {}
        valid = _with_room(valid, kind['mutation']['mostLines'])
        held += [result for result in valid.values() if result]
        left += [result['said'] for result in valid.values() if result and result['said']]
        files = {path: numbers for path, numbers in files.items() if not valid.get(path)}
        if not files:
            continue
        its_tests = set().union(*(of_file[path] for path in files))
        line, root = kind['test'][number], os.path.dirname(manifest)
        tool = tool_of(kind, line, _texts(known, its_tests, files))
        whole = files
        files, over, said = _cut(whole, tool['mostLines'])
        left += [said[path] for path in sorted(said)]
        named = _lines(files, root) if tool['changed'] == 'lines' else _spans(files, project, read)
        seed = json.dumps([number, named, sorted(its_tests), project])
        name_of = hashlib.sha256(seed.encode()).hexdigest()[:10]
        install = known.command(kind, tool['install'], manifest, [])
        if install is None:
            missing.add('tool:' + kind['tool'])
            continue
        makes = os.path.join(root, tool['makes'])
        others = [test for test, one in installs.items() if one['paths'] == [manifest] and test != install]
        installs.setdefault(  # one at a time in a folder: each adds to what the others put there
            install,
            {
                'step': 'install',
                'test': install,
                'paths': [manifest],
                'tool': kind['tool'],
                'makes': makes,
                'after': others,
            },
        )
        kept = {
            name: os.path.join(root, tool[name].replace('{id}', name_of)) for name in ('config', 'report', 'leaves')
        }
        command = known.command(kind, tool['run'], manifest, sorted(its_tests), {'id': name_of})
        item = {
            'step': 'mutation',
            'test': command,
            'paths': sorted({*whole, *its_tests}),
            'after': [install],
            'root': root,
            'files': {path: files.get(path, []) for path in whole},
            'over': over,
            'said': said,
            'tests': {path: sorted(of_file[path]) for path in whole},
        }
        inside = {name: os.path.relpath(path, root or '.') for name, path in kept.items()}
        if tool['changed'] == 'lines':
            both = {'jsonReporter': {'fileName': inside['report']}, 'tempDirName': inside['leaves']}
            text = known.fill(tool.get('stops', line['run']), manifest, sorted(its_tests))
            more = {**both, 'commandRunner': {'command': text}}
            if tool['options'].get('testRunner', 'command') != 'command':
                item['again'] = {**kind['mutation']['options'], 'mutate': named, **more}
                more = {**both, 'testFiles': [_named(os.path.relpath(test, root or '.')) for test in sorted(its_tests)]}
        else:
            each = (known.fill(line['names'], manifest, [test]) for test in sorted(its_tests))
            more = {'project': os.path.basename(project), 'test-case-filter': '|'.join(each)}
        options = {**tool['options'], 'mutate': named, **more}
        item.update(kept, options=options if tool['changed'] == 'lines' else {'stryker-config': options})
        items.append(item)
    return [*installs.values(), *items], missing, left, held


def results(item, found, content, at, commit):
    """The result of each file of a run of errors: its content and that of its tests, the lines that got errors and
    those over the limit, as said, and the errors that survived in it."""
    return [
        {
            'file': path,
            'test': item['test'],
            'content': {name: content[name] for name in (path, *item['tests'][path])},
            'lines': numbers,
            'over': item['over'].get(path, []),
            'said': item['said'].get(path, ''),
            'survived': [one['id'] for one in found if one['path'] == path],
            'at': at,
            'commit': commit,
        }
        for path, numbers in sorted(item['files'].items())
    ]


def _texts(known, tests, sources):
    """What these tests say, and the files each one imports, one level, but the only one that gets the errors: what it
    starts is no way to it."""
    texts, imported = [known.read(test) or '' for test in sorted(tests)], set()
    for test, text in zip(sorted(tests), texts, strict=True):
        for name in re.findall(LISTS['imports'], text):
            path = os.path.normpath(os.path.join(os.path.dirname(test), name))
            imported |= {path, os.path.splitext(path)[0], os.path.join(path, 'index')}
    named = (path for path in known.files if path in imported or os.path.splitext(path)[0] in imported)
    return [*texts, *(known.read(path) or '' for path in named if set(sources) != {path})]


def tool_of(kind, line, texts):
    """The tool of a kind, with what its line of test says more of it, for tests with these texts."""
    more = line.get('mutation', {})
    if 'apart' in more and any(re.search(more['apart'], text) for text in texts):
        more = {'stops': more['stops']}
    return {**kind['mutation'], **more, 'options': {**kind['mutation']['options'], **more.get('options', {})}}


def _lines(files, root):
    """The changed lines of these files, by number."""
    return [
        f'{_named(os.path.relpath(path, root or "."))}:{first}-{last}'
        for path in files
        for first, last in ranges(files[path])
    ]


def _spans(files, project, read):
    """The changed lines of these files, by where they start and end, in characters."""
    found = []
    for path in files:
        text = read(path)
        spans = (f'{{{"..".join(map(str, characters(text, first, last)))}}}' for first, last in ranges(files[path]))
        inside = ESCAPED.sub('?', os.path.relpath(path, os.path.dirname(project) or '.'))
        found.append(f'**/{inside}{"".join(spans)}')
    return found


def prepare(repo, item):
    """What the command of an item reads, in the folder its tool was installed in; no report of before."""
    clean(repo, item)
    report = os.path.join(repo, item['report'])
    if os.path.exists(report):
        os.remove(report)
    path = os.path.join(repo, item['config'])
    os.makedirs(os.path.join(os.path.dirname(path), 'bin'), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as file:
        json.dump(item['options'], file, indent=2)
    # Stryker ends its tests by ps, which a small image does not have
    for name, there in HELPERS.items():
        target = os.path.join(os.path.dirname(path), there)
        if os.path.exists(target):  # of a run before: an installed core is only read, and so is the copy of its file
            os.remove(target)
        shutil.copy(os.path.join(HERE, name), target)


def by_command(repo, item):
    """This item with its errors by the command of the tests, when the tool's own runner of them gave no report (a test
    with an environment of its own, one it does not find); None with a report, or with no other way."""
    if 'again' not in item or os.path.exists(os.path.join(repo, item['report'])):
        return None
    return {**item, 'options': item['again']}


def clean(repo, item):
    """The folder the tool works in, gone, also after a run that was cut."""
    shutil.rmtree(os.path.join(repo, item['leaves']), ignore_errors=True)


def _became(text, found):
    """(what was in the code, what the error put there), short."""
    lines, start, end = text.splitlines(), found['location']['start'], found['location']['end']
    was = lines[start['line'] - 1 : end['line']]
    if was:
        was[-1] = was[-1][: end['column'] - 1]
        was[0] = was[0][start['column'] - 1 :]
    return [short(' '.join(was)), short(found.get('replacement') or found.get('mutatorName', ''))]


def short(text):
    """A text in one line, cut."""
    text = ' '.join(text.split())
    return text if len(text) <= LISTS['mostCharacters'] else f'{text[: LISTS["mostCharacters"]]}...'


def survivors(repo, item):
    """(the errors no test failed with, how many were put); BrokenTool when there is no report."""
    try:
        with open(os.path.join(repo, item['report']), encoding='utf-8') as file:
            files = json.load(file)['files']
    except (FileNotFoundError, ValueError, KeyError) as error:
        raise BrokenTool(f'{type(error).__name__}: {item["report"]}') from error
    found, put, seen = [], 0, {}
    for path in (one for one, lines in item['files'].items() if lines):
        mine = _of(path, files, item['root'])
        for one in mine['mutants'] if mine else []:
            put += one['status'] in LISTS['put']
            if one['status'] not in LISTS['survived']:
                continue
            was, now = _became(mine['source'], one)
            line = mine['source'].splitlines()[one['location']['start']['line'] - 1].strip()
            key = json.dumps([path, line, one['mutatorName'], was, now])
            seen[key] = seen.get(key, 0) + 1
            name = hashlib.sha256(f'{key} {seen[key]}'.encode()).hexdigest()[:8]
            say = f'{path}:{one["location"]["start"]["line"]}: {was or "nothing"} became {now}'
            found.append({'id': name, 'path': path, 'say': say})
    return found, put


def _of(path, files, root):
    """What a report says of a file, which it names from the folder of the project, or by a longer or a shorter path;
    None when it says nothing."""
    named = {os.path.normpath(name): found for name, found in files.items()}
    exact = named.get(os.path.relpath(path, root or '.'))
    return exact or next(
        (found for name, found in named.items() if name.endswith('/' + path) or path.endswith('/' + name)), None
    )


def is_source(path, tool):
    """Whether a tool puts errors in a file: one of its languages, and no test."""
    name = os.path.basename(path)
    return any(fnmatch.fnmatchcase(name, one) for one in tool['files']) and not any_of(
        [*section('tests')['files'], *tool.get('not', [])]
    ).search(name)

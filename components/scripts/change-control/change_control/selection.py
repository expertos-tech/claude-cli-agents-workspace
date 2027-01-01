"""The tests a change needs: each test with its reasons, a changed source no test covers, the changes that need none.

select_tests() decides it from the changes (changes.read_changes), the new and old trees and the entries of the
dependents by path (analysis.analyse builds them: the interface of a code file, the sections of a Markdown file). Its
steps, in the order it runs them, each usable alone: test_files() and tests_by_stem() index the test files of the
tree; recorder() makes the function that records a test's reason under its command (runners.test_command);
change_tests() decides one change, through role_tests() (a history file, a test, a fixture), tests_of_source() (the
tests named after a source, and a Go package's tests) and naming_lines() and naming_tests() (the tests that name the
file); config_tests() adds the commands of the config's "tests" rules; merge_only_runs() folds a runner's --only run
into its whole run; not_run() says which tests name a changed Markdown file but none of its changed sections.

Alone, with the folder ./change-control/ on sys.path:

    from argparse import Namespace
    from change_control.changes import read_changes
    from change_control.selection import select_tests
    label, old, new, changes = read_changes('/srv/acme', Namespace(commit=None, base=None), {})
    tests, write_a_test, no_test = select_tests(changes, new, old, {}, {})
    for command, reasons in tests.items():
        print(command, reasons)
"""

import fnmatch
import posixpath
import re

from .code_lines import prose_lines
from .kinds import CODE_KINDS, FIXTURE_DIRS, TEST_NAME, kind_of
from .references import boundary, unique_suffix, writes_over
from .runners import stem_key, test_command


def test_files(tree):
    """The test files of tree: code files with a test name, outside the fixture folders."""
    return [
        p
        for p in tree.files()
        if TEST_NAME.match(posixpath.basename(p))
        and kind_of(p, '') in CODE_KINDS
        and not FIXTURE_DIRS & set(p.split('/')[:-1])
    ]


def tests_by_stem(tests):
    """The test files by the key of their name (runners.stem_key), each key with its files in the order of tests."""
    by_stem = {}
    for test in tests:
        by_stem.setdefault(stem_key(posixpath.basename(test)), []).append(test)
    return by_stem


def recorder(chosen, tree, tests, by_file=None):
    """The function add(test, reason) that records reason in chosen under the command of test: the command that runs
    it when test is one of tests, else test itself, already a command. by_file, when given, gets each of tests chosen:
    {test: (its command, its reasons)}, since one command may run many files."""

    def add(test, reason):
        """Record reason for the command of test."""
        command = test_command(tree, test) if test in tests else test
        chosen.setdefault(command, set()).add(reason)
        if by_file is not None and test in tests:
            by_file.setdefault(test, (command, set()))[1].add(reason)

    return add


def exercised(tree, wanted, test):
    """The changed options or functions test names anywhere in it (helpers pass options too)."""
    body = tree.read(test) or ''
    return [w for w in wanted if re.search(r'(?<![\w-])' + re.escape(w) + r'(?![\w-])', body)]


def role_tests(change, tests, add):
    """The tests a change needs by its role alone: none for a history file, itself for a test that changed, the tests
    of the nearest folder that holds a changed fixture. True when its role decided it."""
    path = change.path
    if 'history' in change.roles:
        return True
    if 'test' in change.roles and change.status != 'D':
        add(path, f'it changed: {path}')
        return True
    if 'fixture' in change.roles:
        folder = posixpath.dirname(path)
        while folder:
            near = [t for t in tests if t.startswith(folder + '/')]
            if near:
                for test in near:
                    add(test, f'it holds the fixture {path}')
                break
            folder = posixpath.dirname(folder)
        return True
    return False


def tests_of_source(change, tree, tests, by_stem, scoped, wanted, add):
    """The tests of a changed source by its name (scoped: only those that name a changed option or function) and, for
    Go, its package's tests. True when one of them covers it."""
    path, covered = change.path, False
    for test in by_stem.get(stem_key(posixpath.basename(path)), []):
        if scoped:
            used = exercised(tree, wanted, test)
            if not used:
                continue
            add(test, f'its test by name: {path}, with {", ".join(used)}')
        else:
            add(test, f'its test by name: {path}')
        covered = True
    folder = posixpath.dirname(path)
    if change.kind == 'go':
        for test in [t for t in tests if posixpath.dirname(t) == folder and t.endswith('.go')]:
            add(test, f'its package tests: {path}')
            covered = True
    return covered


def naming_lines(change, tree, old_tree, tests, moved_only):
    """The name a test uses for the changed file (its shortest unique tail) and the code lines of the tests that name
    it, not a stub written over it: (name, {test: [line numbers]}); for a file only moved, the lines that name its old
    path too."""
    path = change.path
    name = unique_suffix(old_tree, change.old_path) if change.status == 'D' else unique_suffix(tree, path)
    pattern, lines = boundary(name), {}
    for test, number, text in tree.grep(name):
        if test not in tests or test == path or not pattern.search(text) or writes_over(text, name):
            continue
        if number in prose_lines(kind_of(test, tree.read(test)), tree.read(test)):
            continue
        lines.setdefault(test, []).append(number)
    if moved_only:
        old_name = unique_suffix(old_tree, change.old_path)
        old_pattern = boundary(old_name)
        for test, number, text in tree.grep(old_name):
            if test in tests and old_pattern.search(text):
                lines.setdefault(test, []).append(number)
    return name, lines


def naming_tests(change, tree, entry, name, lines, scoped, wanted, moved_only, covered, add, skipped):
    """The tests whose lines name the changed file, each recorded with why: for a changed Markdown file, only one that
    names a changed section of its entry (else skipped); scoped, only one that names a changed option or function.
    Returns covered, made true once a test of a code file is recorded."""
    code = change.kind in CODE_KINDS
    sections = [t for t in entry.get('sections', []) if len(t) >= 3]
    for test, numbers in sorted(lines.items()):
        if change.kind == 'markdown' and change.status not in 'AD' and not moved_only:
            body = tree.read(test) or ''
            hit = next(
                (
                    t
                    for t in sections
                    if f'"{t}"' in body
                    or f"'{t}'" in body
                    or re.search(r'^\s*#+ ' + re.escape(t) + r'\s*$', body, re.M)
                ),
                None,
            )
            if not hit:
                skipped.setdefault(test, set()).add(name)
                continue
            add(test, f'it names {name} and its changed section "{hit}"')
            continue
        if scoped:
            used = exercised(tree, wanted, test)
            if not used:
                continue
            add(test, f'it runs {name} and names {", ".join(used)}')
        else:
            more = f' and {len(numbers) - 1} more' if len(numbers) > 1 else ''
            add(test, f'it names {name} (line {numbers[0]}{more})')
        covered = covered or code
    return covered


def change_tests(change, entry, tree, old_tree, tests, by_stem, add, write, none, skipped):
    """The tests one change needs, recorded through add; a changed source no test covers appended to write; a change
    that needs no test, with why, to none; a test that names a changed Markdown file but none of its changed sections,
    to skipped."""
    path = change.path
    if role_tests(change, tests, add):
        return
    moved_only = change.status == 'R' and not change.word_new and not change.word_old
    if change.status != 'D' and change.hunks and not change.word_new and not change.word_old:
        none.append(f'{path}: only its wrapping or spacing changed')
        return
    code = change.kind in CODE_KINDS
    face = entry.get('interface', {'scope': 'general', 'functions': [], 'changed': []})
    if moved_only:
        face = dict(face, scope='general')
    if code and change.status != 'D' and face['scope'] == 'prose':
        none.append(f'{path}: only comments or help text changed')
        return
    covered = False
    scoped = code and change.status != 'D' and face['scope'] == 'options' and not moved_only
    wanted = sorted(set(face.get('added', []) + face.get('changed', [])) | set(face.get('functions', [])))
    if code and change.status != 'D':
        covered = tests_of_source(change, tree, tests, by_stem, scoped, wanted, add)
    name, lines = naming_lines(change, tree, old_tree, tests, moved_only)
    covered = naming_tests(change, tree, entry, name, lines, scoped, wanted, moved_only, covered, add, skipped)
    if code and change.status != 'D' and not covered and not moved_only:
        write.append(f'{path}' + (f': no test runs it with {", ".join(wanted)}' if scoped and wanted else ''))


def config_tests(changes, config, chosen):
    """The commands of the config's "tests" rules whose path globs match a changed path, each recorded in chosen with
    the first path and how many more."""
    for rule in config.get('tests', []):
        hits = [c.path for c in changes if any(fnmatch.fnmatch(c.path, g) for g in rule.get('paths', []))]
        if hits:
            chosen.setdefault(rule['run'], set()).add(
                f'config: {hits[0]}' + (f' and {len(hits) - 1} more' if len(hits) > 1 else '')
            )


def merge_only_runs(chosen):
    """A runner's run of one module (--only) folded into the whole run of that runner when that runs too, its reasons
    kept."""
    for command in [c for c in chosen if ' --only ' in c]:
        whole = command.split(' --only ')[0]
        if whole in chosen:
            chosen[whole] |= chosen.pop(command)


def not_run(skipped, tree, chosen):
    """The lines of the tests that name a changed Markdown file but none of its changed sections, those that run
    anyway, for another reason, taken out of skipped first."""
    for test in list(skipped):
        if test_command(tree, test) in chosen:
            del skipped[test]
    return [f'{t}: it names {", ".join(sorted(n))}, but no changed section' for t, n in sorted(skipped.items())]


def select_tests(changes, tree, old_tree, config, entries, by_file=None):
    """The tests to run, each with its reasons; the changed sources no test covers; the changes that need none.
    by_file: as in recorder()."""
    tests = test_files(tree)
    by_stem = tests_by_stem(tests)
    chosen, write, none, skipped = {}, [], [], {}
    add = recorder(chosen, tree, tests, by_file)
    for change in changes:
        change_tests(change, entries.get(change.path, {}), tree, old_tree, tests, by_stem, add, write, none, skipped)
    config_tests(changes, config, chosen)
    merge_only_runs(chosen)
    none += not_run(skipped, tree, chosen)
    return {k: sorted(v) for k, v in sorted(chosen.items())}, sorted(write), sorted(none)

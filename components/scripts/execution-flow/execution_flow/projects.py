"""What comes before the tests of a change: the dependencies of its project, the lint of the changed files, and the
build. The kind of a project is known by its manifest (package.json, *.sln, go.mod), and is in the configuration
(tests_config.py):

  {"tool": "node", "manifest": "package.json", "files": ["*.ts"],
   "install": {"makes": "node_modules/.package-lock.json", "from": "package-lock.json", "run": "npm ci"},
   "lint": [...], "build": [...], "test": [...]}

A line of lint, build or test is {"when": "<pattern the manifest has>", "files": [...], "run": "<command>"}: every line
of lint that fits runs; of build and test, the first one. One of test may have "uses", a pattern the test file has.
"mutation" is the tool that puts errors in the code, and what it needs (mutation.py). A command runs in the folder of
the manifest, with {files}, {path} (one file; of more, the option before it is said again), {manifest} and {name} (the
file, with no folder and no extension). The tool is what the project runs its commands with, with {root} for that
folder: "bash scripts/node.sh --dir {root}", or "env -C {root}" for the machine.

Example:
    projects = Projects(config, "/w/acme", ["web/package.json", "web/src/a.ts"], read)
    projects.lint(["web/src/a.ts"])  # ([{"step": "lint", "test": "env -C web npx eslint src/a.ts", ...}], set())
"""

import fnmatch
import os
import re
import shlex

from .ledger import BUILD
from .mutation import is_source

PLACE = re.compile(r'\{(files|path|manifest|name|root|id)\}')
EACH = re.compile(r'(--[\w-]+) \{path\}')
TOOL = 'tool:'


def _is(path, pattern):
    """Whether the name of a file is one of a pattern."""
    return fnmatch.fnmatchcase(os.path.basename(path), pattern)


def stale(repo, item):
    """Whether the dependencies an install makes are not there, or are older than what they come from."""
    made = os.path.join(repo, item['makes'])
    if not os.path.exists(made):
        return True
    return 'from' in item and os.path.getmtime(made) < os.path.getmtime(os.path.join(repo, item['from']))


class Projects:
    """The projects of a repository. Each question answers (its items, the tools nobody said how to run)."""

    def __init__(self, config, repo, files, read):
        self.config, self.repo, self.files, self.read = config, repo, files, read

    def _manifests(self, path, pattern):
        """The manifests above a file, the nearest first."""
        folder = os.path.dirname(path)
        while True:
            yield from sorted(one for one in self.files if os.path.dirname(one) == folder and _is(one, pattern))
            if not folder:
                return
            folder = os.path.dirname(folder)

    def _held(self, paths, step):
        """(kind, manifest, its files of these) of each project with this step: the nearest manifest that has it, as a
        library whose own package.json says nothing of its build is built by the one above."""
        for kind in self.config['kinds']:
            held = {}
            for path in paths if step in kind else []:
                above = self._manifests(path, kind['manifest']) if any(_is(path, one) for one in kind['files']) else ()
                manifest = next((one for one in above if self._has(kind, step, one, path)), None)
                if manifest:
                    held.setdefault(manifest, []).append(path)
            for manifest, mine in held.items():
                yield kind, manifest, mine

    def _has(self, kind, step, manifest, path):
        """Whether a project has a step, for a file."""
        if step == 'install':
            return os.path.join(os.path.dirname(manifest), kind[step]['from']) in self.files
        return bool(self._lines(kind, step, manifest, path))

    def _lines(self, kind, step, manifest, path=''):
        """The lines of a step that fit a manifest, and a test file when one is given."""
        found = [line for line in kind[step] if re.search(line.get('when', ''), self.read(manifest) or '')]
        return [line for line in found if 'uses' not in line or re.search(line['uses'], self.read(path) or '')]

    def command(self, kind, text, manifest, paths, more=None):
        """A command on these files; None when nobody said how the project runs its tool."""
        tool = self.config['tools'].get(kind['tool'])
        return None if tool is None else self.fill(f'{tool} {text}', manifest, paths, more)

    def fill(self, text, manifest, paths, more=None):
        """A text with its places filled for these files; more: other places."""
        root = os.path.dirname(manifest) or '.'
        inside = [os.path.relpath(path, root) for path in paths]
        if len(inside) > 1:
            text = EACH.sub(lambda found: ' '.join(f'{found[1]} {shlex.quote(path)}' for path in inside), text)
        values = {
            'root': shlex.quote(root),
            'files': shlex.join(inside),
            'path': shlex.join(inside),
            'manifest': shlex.quote(os.path.basename(manifest)),
            'name': shlex.quote(os.path.basename(paths[0]).partition('.')[0]) if paths else '',
            **(more or {}),
        }
        return PLACE.sub(lambda found: values[found[1]], text)

    def _items(self, step, lines):
        """The answer, of (kind, line, manifest, its files, more to say of it)."""
        items, missing = [], set()
        for kind, line, manifest, paths, more in lines:
            command = self.command(kind, line['run'], manifest, paths)
            if command is None:
                missing.add(TOOL + kind['tool'])
            else:
                items.append({'step': step, 'test': command, 'paths': sorted(paths), 'tool': kind['tool'], **more})
        return items, missing

    def install(self, paths):
        """The dependencies of the projects of these files that are not there, or are old."""
        found = {}
        for kind, manifest, _mine in self._held(paths, 'install'):
            line, root = kind['install'], os.path.dirname(manifest)
            more = {name: os.path.join(root, line[name]) for name in ('makes', 'from')}
            if stale(self.repo, more):
                found[more['from']] = (kind, line, manifest, [], {**more, 'paths': [more['from']]})
        return self._items('install', found.values())

    def lint(self, paths):
        """The lint of these files, and of no other."""
        found = []
        for kind, manifest, mine in self._held(paths, 'lint'):
            for line in self._lines(kind, 'lint', manifest):
                fit = [path for path in mine if any(_is(path, one) for one in line.get('files', ['*']))]
                if fit:
                    found.append((kind, line, manifest, fit, {}))
        return self._items('lint', found)

    def build(self, paths):
        """The build of the projects of these files."""
        found = [
            (kind, line, manifest, [], {'paths': [BUILD + (os.path.dirname(manifest) or '.')]})
            for kind, manifest, _mine in self._held(paths, 'build')
            for line in self._lines(kind, 'build', manifest)[:1]
        ]
        return self._items('build', found)

    def test(self, path):
        """How the project of a test file runs it."""
        found = [
            (kind, line, manifest, [path], {})
            for kind, manifest, _mine in self._held([path], 'test')
            for line in self._lines(kind, 'test', manifest, path)
        ]
        return self._items('test', found[:1])

    def of_test(self, test, source):
        """How errors are put in a file for one test of it: ((the place of the kind, the one of its line of test, its
        manifest, the project of the file when the tool asks it), the test); None when no tool does it."""
        for kind, manifest, _mine in self._held([test], 'test'):
            tool = kind.get('mutation')
            if not tool or not is_source(source, tool):
                continue
            number = kind['test'].index(self._lines(kind, 'test', manifest, test)[0])
            project = next(self._manifests(source, tool['project']), '') if 'project' in tool else ''
            root = os.path.dirname(manifest)
            if (
                (project and project != manifest)
                if 'project' in tool
                else source.startswith(f'{root}/' if root else '')
            ):
                return (self.config['kinds'].index(kind), number, manifest, project), test
        return None

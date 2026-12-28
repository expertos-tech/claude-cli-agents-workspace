"""The checks of a change: those it runs itself on a changed file, and the lint command of each kind to run.

builtin_checks() checks one changed file: conflict markers on its changed lines, then by its kind JSON, TOML (Python
3.11 or later), Python syntax, shell syntax (bash -n) and, for Markdown, markdown_links(): its links and @ pointers on
the changed lines that resolve to nothing. Each result is (PASS or FAIL, check name, message). lint_commands() gives
the lint and format command of each kind and role among the changed files, on those files only, a config's "checks"
before the defaults of LINT; it runs none of them.

Alone, with the folder ./change-control/ on sys.path:

    from argparse import Namespace
    from change_control.changes import read_changes
    from change_control.checks import builtin_checks, lint_commands
    label, old, new, changes = read_changes('/srv/acme', Namespace(commit=None, base=None), {})
    for change in changes:
        for state, name, message in builtin_checks(change, new):
            print(state, name, message)
    print(lint_commands(changes, {'checks': {'python': 'ruff check {files}'}}))
"""

import json
import posixpath
import re
import subprocess

from .markdown import headings, slug
from .references import resolve

try:
    import tomllib
except ImportError:  # Python older than 3.11: TOML is not parsed
    tomllib = None

LINT = {
    'shell': 'shellcheck {files}',
    'python': 'ruff check {files} && ruff format --check {files}',
    'markdown': 'markdownlint {files}',
    'yaml': 'yamllint {files}',
    'dockerfile': 'hadolint {files}',
    'go': 'gofmt -l {files} && go vet {packages}',
    'typescript': 'eslint {files} && prettier --check {files}',
    'javascript': 'eslint {files} && prettier --check {files}',
    'css': 'stylelint {files}',
    'html': 'prettier --check {files}',
    'terraform': 'terraform fmt -check {files} && tflint',
    'manifest': 'the dependency scan of the manifest (osv-scanner, npm audit, pip-audit...): {files}',
    'ci': 'actionlint {files}',
}


def builtin_checks(change, tree):
    """The checks run here on a changed file: a list of (PASS or FAIL, check name, message)."""
    results, text, path = [], change.new_text, change.path
    if change.status == 'D' or text is None:
        return results
    for number, line in zip(change.new_lines, change.added):
        if re.match(r'^(<<<<<<< |>>>>>>> |=======$)', line):
            results.append(('FAIL', 'conflict', f'{path}:{number}: a conflict marker'))
    if change.kind == 'json':
        try:
            json.loads(text)
            results.append(('PASS', 'json', path))
        except ValueError as err:
            results.append(('FAIL', 'json', f'{path}: {err}'))
    elif change.kind == 'toml' and tomllib:
        try:
            tomllib.loads(text)
            results.append(('PASS', 'toml', path))
        except tomllib.TOMLDecodeError as err:
            results.append(('FAIL', 'toml', f'{path}: {err}'))
    elif change.kind == 'python':
        try:
            compile(text, path, 'exec')
            results.append(('PASS', 'python syntax', path))
        except SyntaxError as err:
            results.append(('FAIL', 'python syntax', f'{path}:{err.lineno}: {err.msg}'))
    elif change.kind == 'shell' and 'zsh' not in text.split('\n', 1)[0]:
        proc = subprocess.run(['bash', '-n'], input=text.encode(), capture_output=True, check=False)
        message = proc.stderr.decode(errors='replace').strip().replace('bash: line ', f'{path}:')
        results.append(
            ('PASS', 'shell syntax', path) if proc.returncode == 0 else ('FAIL', 'shell syntax', message.split('\n')[0])
        )
    elif change.kind == 'markdown':
        fails = markdown_links(change, tree)
        results += fails or [('PASS', 'markdown links', path)]
    return results


def markdown_links(change, tree):
    """The links and @ pointers on the changed lines of a Markdown file that resolve to nothing."""
    fails, path = [], change.path
    own = {slug(t) for _, _, t in headings(change.new_text)}
    for number, line in zip(change.new_lines, change.added):
        pointer = re.match(r'^@(\S+)\s*$', line)
        if pointer and not resolve(tree, path, pointer.group(1)):
            fails.append(('FAIL', 'markdown pointer', f'{path}:{number}: @{pointer.group(1)} names no file'))
        for target in re.findall(r'\]\(([^)\s]+)\)', line):
            if re.match(r'^[a-z][a-z0-9+.-]*:', target, re.I):
                continue
            file_part, _, anchor = target.partition('#')
            target_path = (
                path if not file_part else posixpath.normpath(posixpath.join(posixpath.dirname(path), file_part))
            )
            if file_part and not (tree.has(target_path) or tree.has_dir(target_path.rstrip('/'))):
                fails.append(('FAIL', 'markdown link', f'{path}:{number}: link to missing {file_part}'))
                continue
            anchors = own if target_path == path else {slug(t) for _, _, t in headings(tree.read(target_path))}
            if anchor and target_path.endswith('.md') and anchor not in anchors:
                fails.append(('FAIL', 'markdown link', f'{path}:{number}: no heading #{anchor} in {target_path}'))
    return fails


def lint_commands(changes, config):
    """The lint and format command of each kind and role among the changed files, on those files only."""
    by_kind = {}
    for change in changes:
        if change.status == 'D':
            continue
        for key in [change.kind] + sorted(change.roles & {'manifest', 'ci'}):
            by_kind.setdefault(key, []).append(change.path)
    commands = []
    for key in sorted(by_kind):
        template = config.get('checks', {}).get(key, LINT.get(key))
        if template:
            files = by_kind[key]
            packages = ' '.join(sorted({'./' + (posixpath.dirname(f) or '.') for f in files}))
            commands.append((key, template.replace('{files}', ' '.join(files)).replace('{packages}', packages)))
    return commands

"""The kind of a path and its roles, from its name, its extension and its shebang.

kind_of() names the kind of a file (markdown, shell, python, json, dockerfile... text when nothing matches), reading
its first line only for a shebang; roles_of() its roles besides its kind: test, fixture, instructions (a file agents
follow as rules), manifest, ci and history, with the "instructions" and "history" globs of a config. The tables they
read are here too: the kinds of code (CODE_KINDS) and of configuration (CONFIG_KINDS), the extensions (EXT_KIND),
the names of a test (TEST_NAME), of a fixture folder (FIXTURE_DIRS), of a manifest, of a history file.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.kinds import kind_of, roles_of
    print(kind_of('bin/deploy', '#!/usr/bin/env bash'))               # shell
    print(sorted(roles_of('tests/test-deploy.sh', 'shell', {})))      # ['test']
    print(sorted(roles_of('NEWS.md', 'markdown', {'history': []})))   # ['history']
"""

import fnmatch
import posixpath
import re

CODE_KINDS = {'shell', 'python', 'go', 'typescript', 'javascript', 'java', 'kotlin', 'csharp', 'rust', 'ruby', 'php'}
CONFIG_KINDS = {'json', 'yaml', 'toml', 'ini', 'xml', 'env-example'}
EXT_KIND = {
    '.md': 'markdown',
    '.markdown': 'markdown',
    '.sh': 'shell',
    '.bash': 'shell',
    '.py': 'python',
    '.go': 'go',
    '.ts': 'typescript',
    '.tsx': 'typescript',
    '.js': 'javascript',
    '.jsx': 'javascript',
    '.mjs': 'javascript',
    '.cjs': 'javascript',
    '.java': 'java',
    '.kt': 'kotlin',
    '.cs': 'csharp',
    '.rs': 'rust',
    '.rb': 'ruby',
    '.php': 'php',
    '.json': 'json',
    '.yaml': 'yaml',
    '.yml': 'yaml',
    '.toml': 'toml',
    '.ini': 'ini',
    '.cfg': 'ini',
    '.xml': 'xml',
    '.css': 'css',
    '.scss': 'css',
    '.html': 'html',
    '.tf': 'terraform',
    '.sql': 'sql',
    '.png': 'binary',
    '.jpg': 'binary',
    '.jpeg': 'binary',
    '.gif': 'binary',
    '.ico': 'binary',
    '.woff': 'binary',
    '.woff2': 'binary',
    '.ttf': 'binary',
    '.pdf': 'binary',
    '.zip': 'binary',
}
MANIFESTS = {
    'package.json',
    'package-lock.json',
    'yarn.lock',
    'pnpm-lock.yaml',
    'go.mod',
    'go.sum',
    'requirements.txt',
    'pyproject.toml',
    'poetry.lock',
    'uv.lock',
    'Pipfile',
    'Pipfile.lock',
    'Cargo.toml',
    'Cargo.lock',
    'pom.xml',
    'build.gradle',
    'build.gradle.kts',
    'Gemfile',
    'Gemfile.lock',
    'composer.json',
    'composer.lock',
}
INSTRUCTION_NAMES = {'AGENTS.md', 'CLAUDE.md', 'GEMINI.md', 'SKILL.md', '.cursorrules', 'copilot-instructions.md'}
HISTORY_NAME = re.compile(r'^(CHANGELOG|CHANGES|HISTORY|NEWS|RELEASE[-_]?NOTES)([-_.].*)?$', re.I)
FIXTURE_DIRS = {'fixtures', 'fixture', 'testdata', '__fixtures__', '__snapshots__'}
TEST_NAME = re.compile(r'^(test[-_].+|.+[-_.]test|.+\.spec|[A-Z]\w*Tests?)\.[A-Za-z0-9]+$')


def kind_of(path, text):
    """The kind of path, from its name, its extension, then its shebang."""
    name = posixpath.basename(path)
    if name.startswith('Dockerfile') or name.endswith('.dockerfile'):
        return 'dockerfile'
    if name == 'Makefile':
        return 'makefile'
    if name.startswith('.env') and name.endswith('.example'):
        return 'env-example'
    if name in ('.gitignore', '.dockerignore', '.gitattributes'):
        return 'ignore-list'
    kind = EXT_KIND.get(posixpath.splitext(name)[1].lower())
    if kind:
        return kind
    first = (text or '').split('\n', 1)[0]
    if first.startswith('#!'):
        if 'python' in first:
            return 'python'
        if re.search(r'\b(ba|z|da)?sh\b', first):
            return 'shell'
    return 'text'


def roles_of(path, kind, config):
    """The roles of path besides its kind: test, fixture, instructions, manifest, ci, history."""
    name, parts, roles = posixpath.basename(path), path.split('/'), set()
    if FIXTURE_DIRS & set(parts[:-1]):
        roles.add('fixture')
    elif kind in CODE_KINDS and TEST_NAME.match(name):
        roles.add('test')
    if (
        name in INSTRUCTION_NAMES
        or '.claude' in parts[:-1]
        or path.startswith('.cursor/rules/')
        or any(fnmatch.fnmatch(path, g) for g in config.get('instructions', []))
    ):
        roles.add('instructions')
    if name in MANIFESTS:
        roles.add('manifest')
    if path.startswith('.github/workflows/') or name in ('.gitlab-ci.yml', 'Jenkinsfile'):
        roles.add('ci')
    if HISTORY_NAME.match(name) or any(fnmatch.fnmatch(path, g) for g in config.get('history', [])):
        roles.add('history')
    return roles

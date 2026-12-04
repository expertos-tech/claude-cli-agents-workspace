"""Checks AC-10 of /import-workspace on a plan written by scripts/workspace-import.py: every top folder of the older
workspace is in exactly one bucket of the plan's table "Every folder of the older workspace" (a row, or every row
under it when it only holds others), no folder is in two rows, and every folder with code is under a row that is not
"no code". What has code is found here again, by names, apart from the script, so a defect of its scan fails.

Usage: python3 -I accounted.py <older workspace> <plan.md>
Exit codes: 0 every folder accounted; 1 a problem, each printed; 2 usage.
"""

import os
import re
import sys

CODE = (
    '.go', '.py', '.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.java', '.kt', '.cs', '.rb', '.php', '.rs', '.swift',
    '.c', '.h', '.cpp', '.sh', '.ps1', '.tf', '.hcl', '.sql',
)  # fmt: skip
MANIFESTS = {'go.mod', 'package.json', 'pyproject.toml', 'Cargo.toml', 'pom.xml', 'Dockerfile'}
COMPOSE = re.compile(r'(?:docker-)?compose(?:\.[\w-]+)?\.ya?ml\Z')
SKIP = {'.git', 'node_modules', '.venv', 'dist', 'build', '.data', 'target', 'coverage'}
ROW = re.compile(r'^\| `(.+?)/` \| ([^|]+?) \| (.*) \|$')


def rows_of(plan):
    """[(path, bucket, why)] of the table of the plan, in order."""
    with open(plan, encoding='utf-8') as handle:
        text = handle.read()
    section = text.split('## Every folder of the older workspace', 1)
    if len(section) < 2:
        return None
    table = section[1].split('\n## ', 1)[0]
    return [m.groups() for line in table.splitlines() for m in [ROW.match(line)] if m]


def code_folders(old):
    """The folders of the older workspace with a code file of their own, out of .git and build and data folders."""
    found = []
    for top, dirs, files in os.walk(old):
        dirs[:] = [d for d in dirs if d not in SKIP and not os.path.islink(os.path.join(top, d))]
        rel = os.path.relpath(top, old)
        if rel != '.' and any(f.endswith(CODE) or f in MANIFESTS or COMPOSE.match(f.lower()) for f in files):
            found.append(rel)
    return found


def under(rel, path):
    """True when a relative path is the path or below it."""
    return rel == path or rel.startswith(path + '/')


def problems(old, plan):
    """The problems of the plan's accounting, one line each."""
    rows = rows_of(plan)
    if rows is None:
        return ['the plan has no section "Every folder of the older workspace"']
    found, paths = [], [r[0] for r in rows]
    found += [f'{p} is in {paths.count(p)} rows' for p in sorted(set(paths)) if paths.count(p) > 1]
    tops = sorted(d for d in os.listdir(old) if d != '.git' and os.path.isdir(os.path.join(old, d)))
    for top in tops:
        if os.path.islink(os.path.join(old, top)):
            continue
        if not any(under(p, top) for p in paths):
            found.append(f'the top folder {top}/ is in no bucket')
    projects = 'projects' if os.path.isdir(os.path.join(old, 'projects')) else None
    for rel in code_folders(old):
        if rel == projects:
            continue
        holding = [r for r in rows if under(rel, r[0])]
        if not holding:
            found.append(f'{rel}/ has code and is in no bucket')
        elif max(holding, key=lambda r: len(r[0]))[2] == 'no code':
            found.append(f'{rel}/ has code and is listed as no code')
    return found


def main(argv):
    """Prints the problems; returns the exit code."""
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[-2], file=sys.stderr)
        return 2
    found = problems(*argv)
    for line in found:
        print(f'not accounted: {line}')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

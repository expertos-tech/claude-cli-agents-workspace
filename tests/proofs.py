"""The map of proofs of this repository: its areas, the paths that form each one and the proofs that whoever changes
it calls, plus the paths that need no proof (.claude/rules/process.md step 4, .claude/rules/git.md "Proofs").

Usage: python3 -I -B tests/proofs.py [--root <dir>] list [--json]
       python3 -I -B tests/proofs.py [--root <dir>] areas <path>...
       python3 -I -B tests/proofs.py [--root <dir>] unmapped
       python3 -I -B tests/proofs.py --help

--root <dir>, before the command, takes <dir> in place of the repository root (the folder above tests/). The map is
<root>/tests/proofs.json, read only by this script and bash tests/check.sh --list:
  {"areas": [{"name", "about", "paths": [<pattern>...], "proofs": [{"name", "command": [<word>...], "about",
   "accepts"?}...]}...], "no_proof": {"about", "paths": [<pattern>...]}}
A pattern ending in / covers every path under that folder; any other is matched with fnmatch on the whole path
relative to the root (a * may cross /). A path may fall in several areas; it has no proof only when it is in no area
and matches a pattern of no_proof. "accepts": "prefix" lets a recorded pass of the command followed by more words
count (bash tests/test-caw-work.sh --only <scenario>); without it only the exact command counts. A command is written as
a stage runs it through the execution record, bash tests/caw-work.sh run <work> -- <command>, so only in forms run's
list accepts (python3 <file>, with no option before the file).

list [--json]
        Prints each area: one paragraph of what it proves and when, its paths and its proofs; then the paths with no
        proof. --json prints the map as it is.
areas <path>...
        Prints one line per path: <path>: <area>, <area>..., or no-proof, or unmapped.
unmapped
        Prints every file git tracks under the root that is in no area and not among the paths with no proof, one per
        line, or nothing.

Writes nothing.
Exit codes: 0 ok; 1 failed (the map cannot be read or is not of the shape above, git cannot list the files, or a path
is unmapped: areas and unmapped); 2 usage error.
Examples: python3 -I -B tests/proofs.py list
          python3 -I -B tests/proofs.py areas tests/caw-work.sh docs/releases.md
          python3 -I -B tests/proofs.py unmapped
"""

import argparse
import fnmatch
import json
import os
import shlex
import subprocess
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAP_FILE = os.path.join('tests', 'proofs.json')
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
NO_PROOF = 'no-proof'
UNMAPPED = 'unmapped'
WIDTH = 116


class Refused(Exception):
    """A usage error: exit 2."""


class Failed(Exception):
    """The map cannot be read or has another shape, or git cannot list the files: exit 1."""


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are Refused, so main prints them in the script's form."""

    def error(self, message):
        """Raises Refused with the message."""
        raise Refused(message)


# ---- load ----


def text_list(value, where):
    """The value when it is a non-empty list of non-empty strings; else Failed naming where."""
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v for v in value):
        raise Failed(f'{where} must be a non-empty list of non-empty strings')
    return value


def text(value, where):
    """The value when it is a non-empty string; else Failed naming where."""
    if not isinstance(value, str) or not value.strip():
        raise Failed(f'{where} must be a non-empty string')
    return value


def check_proof(proof, where):
    """Fails unless proof is {"name", "command", "about", "accepts"?} with "accepts" "prefix" when present."""
    if not isinstance(proof, dict):
        raise Failed(f'{where} must be an object')
    text(proof.get('name'), f'{where}.name')
    text_list(proof.get('command'), f'{where}.command')
    text(proof.get('about'), f'{where}.about')
    if 'accepts' in proof and proof['accepts'] != 'prefix':
        raise Failed(f'{where}.accepts must be "prefix"')


def check_map(data):
    """Fails unless data has the shape of the map (the docstring of this module); returns it."""
    if not isinstance(data, dict):
        raise Failed('the map must be a JSON object')
    areas = data.get('areas')
    if not isinstance(areas, list) or not areas:
        raise Failed('areas must be a non-empty list')
    names = set()
    for i, area in enumerate(areas):
        where = f'areas[{i}]'
        if not isinstance(area, dict):
            raise Failed(f'{where} must be an object')
        name = text(area.get('name'), f'{where}.name')
        if name in names or name in (NO_PROOF, UNMAPPED):
            raise Failed(f'{where}.name {name!r} is repeated or reserved')
        names.add(name)
        text(area.get('about'), f'{where}.about')
        text_list(area.get('paths'), f'{where}.paths')
        proofs = area.get('proofs')
        if not isinstance(proofs, list) or not proofs:
            raise Failed(f'{where}.proofs must be a non-empty list')
        for j, proof in enumerate(proofs):
            check_proof(proof, f'{where}.proofs[{j}]')
    no_proof = data.get('no_proof')
    if not isinstance(no_proof, dict):
        raise Failed('no_proof must be an object')
    text(no_proof.get('about'), 'no_proof.about')
    text_list(no_proof.get('paths'), 'no_proof.paths')
    return data


def load(root):
    """The map of <root>/tests/proofs.json, checked; Failed when it cannot be read or has another shape."""
    path = os.path.join(root, MAP_FILE)
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise Failed(f'cannot read {MAP_FILE}: {error}') from None
    try:
        return check_map(data)
    except Failed as error:
        raise Failed(f'{MAP_FILE}: {error}') from None


# ---- match ----


def normalize(path):
    """The path relative to the root as the map writes it: forward slashes, no leading ./"""
    path = path.replace(os.sep, '/')
    while path.startswith('./'):
        path = path[2:]
    return path


def covers(pattern, path):
    """Whether pattern covers path: a folder pattern (ending in /) every path under it, else fnmatch on the whole."""
    if pattern.endswith('/'):
        return path.startswith(pattern)
    return fnmatch.fnmatchcase(path, pattern)


def areas_of(data, path):
    """The names of the areas path falls in, in the order of the map."""
    path = normalize(path)
    return [a['name'] for a in data['areas'] if any(covers(p, path) for p in a['paths'])]


def classify(data, path):
    """The areas of path, else [no-proof] when a pattern of no_proof covers it, else [unmapped]."""
    found = areas_of(data, path)
    if found:
        return found
    if any(covers(p, normalize(path)) for p in data['no_proof']['paths']):
        return [NO_PROOF]
    return [UNMAPPED]


def proof_matches(proof, command):
    """Whether a recorded command (a list of words) is a run of proof: the same words, or with "accepts": "prefix",
    the same words followed by more."""
    want = proof['command']
    if proof.get('accepts') == 'prefix':
        return list(command[: len(want)]) == want
    return list(command) == want


def tracked(root):
    """The files git tracks under root, relative to it; Failed when git cannot list them."""
    try:
        out = subprocess.run(['git', '-C', root, 'ls-files', '-z'], capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        raise Failed(f'git cannot list the files of {root}: {error}') from None
    return [p for p in out.decode('utf-8', 'surrogateescape').split('\0') if p]


# ---- commands ----


def paragraph(body, indent):
    """body wrapped at the width of the listing, each line indented."""
    return textwrap.fill(body, WIDTH, initial_indent=indent, subsequent_indent=indent)


def cmd_list(root, args):
    """Prints the map for a person (or as JSON with --json)."""
    data = load(root)
    if args.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return EXIT_OK
    for area in data['areas']:
        print(area['name'])
        print(paragraph(area['about'], '  '))
        print(paragraph('paths: ' + ', '.join(area['paths']), '  '))
        print('  proofs:')
        for proof in area['proofs']:
            words = shlex.join(proof['command'])
            more = ' ... (more words after it count)' if proof.get('accepts') == 'prefix' else ''
            print(f'    {proof["name"]}: {words}{more}')
            print(paragraph(proof['about'], '      '))
        print()
    print('no proof')
    print(paragraph(data['no_proof']['about'], '  '))
    print(paragraph('paths: ' + ', '.join(data['no_proof']['paths']), '  '))
    return EXIT_OK


def cmd_areas(root, args):
    """Prints the areas of each path given; exit 1 when one is unmapped."""
    data = load(root)
    code = EXIT_OK
    for path in args.paths:
        found = classify(data, path)
        if found == [UNMAPPED]:
            code = EXIT_FAILED
        print(f'{normalize(path)}: {", ".join(found)}')
    return code


def cmd_unmapped(root, _args):
    """Prints every tracked file in no area and not among the paths with no proof; exit 1 when there is one."""
    data = load(root)
    missing = [p for p in tracked(root) if classify(data, p) == [UNMAPPED]]
    for path in missing:
        print(path)
    return EXIT_FAILED if missing else EXIT_OK


COMMANDS = {'list': cmd_list, 'areas': cmd_areas, 'unmapped': cmd_unmapped}


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='proofs.py', add_help=False)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    listing = commands.add_parser('list', add_help=False)
    listing.add_argument('--json', action='store_true')
    areas = commands.add_parser('areas', add_help=False)
    areas.add_argument('paths', nargs='+')
    commands.add_parser('unmapped', add_help=False)
    return parser.parse_args(argv)


def main(argv=None, root=ROOT):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--root']:
        if len(argv) < 2 or not os.path.isdir(argv[1]):
            print('error: --root needs an existing folder', file=sys.stderr)
            return EXIT_USAGE
        root, argv = os.path.abspath(argv[1]), argv[2:]
    if any(a in ('--help', '-h') for a in argv):
        print(__doc__.strip())
        return EXIT_OK
    try:
        args = parse_args(argv)
        return COMMANDS[args.command](root, args)
    except Refused as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Failed as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())

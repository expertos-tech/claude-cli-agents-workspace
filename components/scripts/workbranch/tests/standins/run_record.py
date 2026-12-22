"""Stand-in of the execution record program the work branch libraries are given (run_record). Tests only.

  init --root <root> --clone <path> --base <base>
      starts the record of a path: writes <path>/.work-branch-hash, the marker the package looks for, holding
      "base: <base>".
  run --root <root> --clone <path> [--script <s>] [--level <n>] [--class <k>] -- <command...>
      runs the command in the path, its output and exit code passed through, and appends one step
      {command, exit_code, level, class, script} to <root>/run-record/<the path's folder name>.json ({"steps": [...]}).
"""

import json
import os
import subprocess
import sys

MARKER = '.work-branch-hash'


def parse(args):
    """{option: value} of the options before --, and the command after it."""
    found, rest = {}, list(args)
    while rest and rest[0] != '--':
        name = rest.pop(0)
        if not rest:
            raise ValueError(f'{name} needs a value')
        found[name] = rest.pop(0)
    return found, rest[1:]


def steps_file(root, path):
    """The file of the steps of a path under root."""
    return os.path.join(root, 'run-record', os.path.basename(os.path.normpath(path)) + '.json')


def main(argv):
    """Runs init or run; returns the exit code."""
    if not argv or argv[0] not in ('init', 'run'):
        print('usage: run_record.py init|run ...', file=sys.stderr)
        return 2
    try:
        found, command = parse(argv[1:])
        root, path = found['--root'], found['--clone']
    except (ValueError, KeyError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    if argv[0] == 'init':
        with open(os.path.join(path, MARKER), 'w', encoding='utf-8') as handle:
            handle.write(f'base: {found.get("--base", "")}\n')
        return 0
    if not command:
        print('error: run needs a command after --', file=sys.stderr)
        return 2
    code = subprocess.run(command, cwd=path, check=False).returncode
    file = steps_file(root, path)
    os.makedirs(os.path.dirname(file), exist_ok=True)
    data = {'steps': []}
    if os.path.isfile(file):
        with open(file, encoding='utf-8') as handle:
            data = json.load(handle)
    level = found.get('--level')
    data['steps'].append({
        'command': command,
        'exit_code': code,
        'level': int(level) if level is not None else None,
        'class': found.get('--class'),
        'script': found.get('--script'),
    })  # fmt: skip
    with open(file, 'w', encoding='utf-8') as handle:
        json.dump(data, handle, indent=2)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

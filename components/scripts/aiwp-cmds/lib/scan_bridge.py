#!/usr/bin/env python3
"""scan_bridge: the secret scan of a range of commits, with the scanner the profile names.

Usage: scan_bridge.py --profile <file> <repository> "<sha> --not <sha>..."

caller.secret_scan of the profile: {"compose": <file>, "config": <file>, "mount": <folder>, "inside": <folder>,
"mount_env": <name>}, gitleaks run by docker compose with <mount> at <inside> in the container (the repository and the
config lie in it; compose reads the mount from the variable <mount_env>), or {"command": <argv>}, a program that takes
the repository and the range. Paths are relative to the profile's root. The scan's output goes to stderr. docker ends
with 1 too when it cannot start the scan (an image it cannot pull): with compose, a 1 whose output names no finding is
a scan that did not run.
Exit: 0 no secret; 1 a secret; 2 or any other: the scan did not run.
"""

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import caller  # noqa: E402

TIMEOUT = 300
FINDING = re.compile(r'leaks found|RuleID|Finding:')


def words_of(profile, repository, revs):
    """(argv, environment) of the scan; raises caller.Usage with no scan in the profile, or a path outside mount."""
    scan = profile.section('secret_scan')
    if scan.get('command'):
        return [*profile.argv(scan['command']), repository, revs], dict(os.environ)
    if not scan:
        raise caller.Usage("the profile's caller names no secret_scan")
    mount = os.path.realpath(profile.path(scan['mount']))
    inside = {}
    for name, path in (('repository', repository), ('config', profile.path(scan['config']))):
        rel = os.path.relpath(os.path.realpath(path), mount)
        if rel.split(os.sep)[0] == '..':
            raise caller.Usage(f'the {name} of the scan lies outside {mount}: {path}')
        inside[name] = os.path.join(scan['inside'], rel)
    return (
        ['docker', 'compose', '--progress', 'quiet', '-f', profile.path(scan['compose']), 'run', '--rm', '-T',
         'gitleaks', 'git', inside['repository'], f'--log-opts={revs}', '--no-banner', '--redact', '-v', '--config',
         inside['config']],
        {**os.environ, scan['mount_env']: mount},
    )  # fmt: skip


def main(argv):
    """Runs the scan; returns its exit code, 2 when it could not run."""
    try:
        if len(argv) != 4 or argv[0] != '--profile':
            raise caller.Usage('scan_bridge.py --profile <file> <repository> "<sha> --not <sha>..."')
        profile = caller.Profile(argv[1])
        words, env = words_of(profile, argv[2], argv[3])
    except caller.Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    try:
        done = subprocess.run(words, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True,
                              stderr=subprocess.STDOUT, errors='replace', timeout=TIMEOUT, check=False)  # fmt: skip
        sys.stderr.write(done.stdout)
        if done.returncode != 1 or profile.section('secret_scan').get('command') or FINDING.search(done.stdout):
            return done.returncode
        print('the scan ended with exit 1 and no finding', file=sys.stderr)
    except FileNotFoundError:
        print(f'{words[0]} not found: the secret scan cannot run', file=sys.stderr)
    except (OSError, subprocess.SubprocessError) as error:
        print(f'the secret scan cannot run: {error}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

"""The stop on an error and the git calls every module of change_control shares.

die() prints "change-control: <message>" on stderr and exits with its code, 2 by default, as the command does on a
usage or git error. git() runs git -C <repo> with core.quotePath off, returns its stdout as bytes and stops with die()
on any exit code outside ok: a module that reads git exits 2 on a git failure, under the entry or alone.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.common import git
    print(git('/srv/acme', 'rev-parse', 'HEAD').decode().strip())
    try:
        git('/srv/acme', 'rev-parse', '--verify', 'no-such-ref')
    except SystemExit as stop:
        print('git failed, exit', stop.code)   # 2, its message on stderr
"""

import subprocess
import sys


def die(message, code=2):
    """Print message to stderr and exit with code."""
    print(f'change-control: {message}', file=sys.stderr)
    sys.exit(code)


def git(repo, *args, env=None, data=None, ok=(0,)):
    """Run git in repo and return its stdout as bytes; any exit code outside ok stops with exit 2."""
    proc = subprocess.run(
        ['git', '-C', repo, '-c', 'core.quotePath=false', *args], input=data, env=env, capture_output=True, check=False
    )
    if proc.returncode not in ok:
        die(f'git {" ".join(args[:3])} failed: {proc.stderr.decode(errors="replace").strip()}')
    return proc.stdout

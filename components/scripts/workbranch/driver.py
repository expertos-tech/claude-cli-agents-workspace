"""The merge driver of the index for an index program given as an argv (a list: common.program_argv).

The index driver library (a bash file, its path given) takes the index program as one path, so with a list the
component writes the configuration and runs the check of a merge itself; with a path the library does both (life, run).
What is taken from the library is the name of its driver, the one a .gitattributes line gives a file (merge=<name>):
its variable INDEX_DRIVER, or INDEX_DRIVER_NAME when it sets no INDEX_DRIVER.

The index program answers merge-driver <base> <ours> <theirs> <path>, run by git, and --root <data root> check.
"""

import os
import shlex
import subprocess

from . import common

LABEL = 'the index of requests and plans'


def name(lib):
    """The name of the merge driver of the library at the path given. Raises common.Refused when it gives none."""
    script = 'unset INDEX_DRIVER INDEX_DRIVER_NAME; . "$1" && printf %s "${INDEX_DRIVER:-${INDEX_DRIVER_NAME-}}"'
    done = subprocess.run(['bash', '-c', script, 'bash', lib], capture_output=True, text=True, timeout=60,
                          stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    if done.returncode != 0 or not done.stdout:
        raise common.Refused(f'the merge driver of the index has no name in {lib}: {done.stderr.strip()}')
    return done.stdout


def command(program):
    """The line git runs for the driver (through sh): each word of the program quoted for the shell, a % of a word
    doubled (git reads %O, %A, %B and %P in the line)."""
    words = shlex.join(common.program_argv(program, 'merge-driver')).replace('%', '%%')
    return f'{words} %O %A %B %P'


def configure(path, lib, program):
    """Writes merge.<name>.name and merge.<name>.driver of the library's driver into the path's own configuration,
    the driver running the program given. Raises common.Refused when it cannot."""
    key = f'merge.{name(lib)}'
    common.git(path, 'config', '--local', f'{key}.name', LABEL)
    common.git(path, 'config', '--local', f'{key}.driver', command(program))


def check_changed(path, lib, program, before, after):
    """Runs the program's --root <data root> check on the data root of each index.json merged by the library's driver
    that changed from before to after (its data root: the folder above its collection). Returns the failures as one
    text, each check's own lines (its stdout, then its stderr) before the line naming its index; '' when every check
    passes."""
    top, merged_by = common.out(path, 'rev-parse', '--show-toplevel'), name(lib)
    changed = common.git(top, 'diff', '-z', '--name-only', before, after).stdout
    # check-attr -z answers <file> NUL merge NUL <value> NUL for each file.
    told = common.git(top, 'check-attr', '-z', '--stdin', 'merge', stdin=changed).stdout.split('\0')
    problems = []
    for file, value in zip(told[::3], told[2::3], strict=False):
        if value != merged_by or not file.endswith('/index.json'):
            continue
        root = os.path.join(top, os.path.dirname(os.path.dirname(file)) or '.')
        done = subprocess.run(common.program_argv(program, '--root', root, 'check'), capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, check=False)  # fmt: skip
        if done.returncode != 0:
            problems += [said.strip() for said in (done.stdout, done.stderr) if said.strip()]
            problems.append(f'the index check of {file} failed')
    return '\n'.join(problems)

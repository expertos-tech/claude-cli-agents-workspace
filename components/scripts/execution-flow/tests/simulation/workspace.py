"""What the scripts of the simulated workspace share."""

import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, '.work')


def git(folder, *arguments):
    """What a git command prints, with the identity of the test."""
    environment = {**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1'}
    line = ['git', '-C', folder, '-c', 'user.name=acme', '-c', 'user.email=dev@example.com', *arguments]
    return subprocess.run(line, capture_output=True, text=True, check=True, env=environment).stdout.strip()


def log(line):
    """What the scripts did, for who reads the simulation."""
    with open(os.path.join(WORK, 'log.txt'), 'a', encoding='utf-8') as file:
        file.write(line + '\n')


def program(name):
    """The path of a script of execution-flow."""
    with open(os.path.join(ROOT, 'scripts', 'program.txt'), encoding='utf-8') as file:
        return os.path.join(os.path.dirname(file.read().strip()), name)

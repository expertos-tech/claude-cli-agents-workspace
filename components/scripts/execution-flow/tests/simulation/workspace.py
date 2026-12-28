"""What the scripts of the simulated workspace share."""

import hashlib
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, '.work')
PASSES = os.path.join(WORK, 'passes.json')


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


def content(clone):
    """The fingerprint of the code of the clone."""
    seen = hashlib.sha256()
    for name in sorted(os.listdir(clone)):
        if name.endswith('.py'):
            with open(os.path.join(clone, name), 'rb') as file:
                seen.update(name.encode() + file.read())
    return seen.hexdigest()


def passes():
    """The content each test last passed on."""
    try:
        with open(PASSES, encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        return {}

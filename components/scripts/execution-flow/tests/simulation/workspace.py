"""What the scripts of the simulated workspace share."""

import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, ".work")
PASSES = os.path.join(WORK, "passes.json")


def git(folder, *arguments):
    environment = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    line = ["git", "-C", folder, "-c", "user.name=acme", "-c", "user.email=dev@example.com", *arguments]
    return subprocess.run(line, capture_output=True, text=True, check=True, env=environment).stdout.strip()


def log(line):
    with open(os.path.join(WORK, "log.txt"), "a", encoding="utf-8") as file:
        file.write(line + "\n")


def authorized(token, action, *target):
    """The run of the token, when its step authorizes the action; else it says why and ends the script."""
    with open(os.path.join(ROOT, "scripts", "program.txt"), encoding="utf-8") as file:
        program = file.read().strip()
    data = os.path.join(WORK, "flow")
    line = [sys.executable, "-I", program, "check", "--data", data, token, action, *target]
    done = subprocess.run(line, capture_output=True, text=True, check=False)
    log(f"{'ok     ' if done.returncode == 0 else 'REFUSED'} {action} {' '.join(target)}")
    if done.returncode != 0:
        sys.exit(done.stderr)
    with open(os.path.join(data, "runs", token.partition("-")[0] + ".json"), encoding="utf-8") as file:
        return json.load(file)


def content(clone):
    """The fingerprint of the code of the clone."""
    seen = hashlib.sha256()
    for name in sorted(os.listdir(clone)):
        if name.endswith(".py"):
            with open(os.path.join(clone, name), "rb") as file:
                seen.update(name.encode() + file.read())
    return seen.hexdigest()


def passes():
    try:
        with open(PASSES, encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {}

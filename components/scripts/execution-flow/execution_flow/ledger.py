"""What each test last did, on which content: <data>/tests/ledger.jsonl, one line per run, shared by every clone; the
result of the errors put in each file, <data>/tests/mutation.jsonl, one line per file of a run; why each survivor
somebody answered does not matter, <data>/tests/survivors.json.

A pass holds while every file it was for has the same content, whatever the branch or the commit. The result of a file
holds the same way, with the tests that ran on it, and only for the lines it covered.

Example:
    ledger = Ledger("/tmp/data")
    ledger.add({"test": "t", "passed": True, "seconds": 2.0, "content": {"a.py": "<hash>"}})
    ledger.holding("t", ["a.py"], lambda path: "<hash>")  # that line
"""

import fcntl
import hashlib
import json
import os
import subprocess

from .config import any_of, section

BUILD = 'build:'


def content_of(repo, path):
    """The fingerprint of a file, or of every file of a folder that git does not ignore; None when it is not there.
    "build:<folder>" is what its build reads: the folder less notBuilt."""
    built, path = path.startswith(BUILD), path.removeprefix(BUILD)
    full = os.path.join(repo, path)
    if os.path.isdir(full):
        seen = hashlib.sha256()
        line = ['git', '-C', repo, 'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', path]
        for inside in sorted(set(subprocess.run(line, capture_output=True, text=True, check=True).stdout.split('\0'))):
            left_out = built and any_of(section('tests')['notBuilt']).search(inside)
            if inside and not left_out and not os.path.isdir(os.path.join(repo, inside)):
                seen.update(f'{inside} {content_of(repo, inside)}\n'.encode())
        return seen.hexdigest()
    try:
        with open(full, 'rb') as file:
            return hashlib.sha256(file.read()).hexdigest()
    except FileNotFoundError:
        return None


class Ledger:
    """The runs of the tests of one data folder."""

    def __init__(self, data):
        self.path = os.path.join(data, 'tests', 'ledger.jsonl')
        self.answers = os.path.join(data, 'tests', 'survivors.json')
        self.results = os.path.join(data, 'tests', 'mutation.jsonl')

    def add(self, run):
        """Keeps a run; two at the same time keep both."""
        self.add_all([run], self.path)

    def add_all(self, lines, path):
        """Keeps these lines at the end of a file of the ledger, in one write."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a', encoding='utf-8') as file:
            fcntl.flock(file, fcntl.LOCK_EX)
            file.write(''.join(json.dumps(line, ensure_ascii=False) + '\n' for line in lines))

    def seen(self, path, tests, lines, now):
        """The last result of the errors put in a file with these tests that covers these lines, on the content of now
        (now(path) is its fingerprint), when no error survived it or every one that did has an answer; else None."""
        try:
            with open(self.results, encoding='utf-8') as file:
                found = [json.loads(line) for line in file]
        except FileNotFoundError:
            return None
        for result in reversed(found):
            content = result['content']
            if result['file'] != path or not set(tests) <= set(content):
                continue
            if not set(lines) <= {*result['lines'], *result['over']}:
                continue
            if all(now(name) == seen for name, seen in content.items()):
                return result if set(result['survived']) <= set(self.answered()) else None
        return None

    def answered(self):
        """Why each survivor of a mutation that somebody answered does not matter, by its id."""
        try:
            with open(self.answers, encoding='utf-8') as file:
                return json.load(file)
        except FileNotFoundError:
            return {}

    def answer(self, whys):
        """Keeps why these survivors do not matter."""
        os.makedirs(os.path.dirname(self.answers), exist_ok=True)
        with open(f'{self.answers}.lock', 'w', encoding='utf-8') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            whole = {**self.answered(), **whys}
            with open(f'{self.answers}.new', 'w', encoding='utf-8') as file:
                json.dump(whole, file, ensure_ascii=False, indent=2)
            os.replace(f'{self.answers}.new', self.answers)

    def of(self, test):
        """The runs of a test, the last one first."""
        try:
            with open(self.path, encoding='utf-8') as file:
                runs = [json.loads(line) for line in file]
        except FileNotFoundError:
            return []
        return [run for run in reversed(runs) if run['test'] == test]

    def holding(self, test, paths, now):
        """The last run for all these paths on the content of now (now(path) is its fingerprint), when it passed, or
        when every error that survived it has an answer."""
        for run in self.of(test):
            content = run['content']
            if set(paths) <= set(content) and all(now(path) == seen for path, seen in content.items()):
                survived = run.get('survived', [])
                return run if run['passed'] or survived and set(survived) <= set(self.answered()) else None
        return None

    def outputs(self, test, now):
        """The files with what its last runs printed, while they did not pass and nothing changed since."""
        found = []
        for run in self.of(test):
            if run['passed'] or any(now(path) != seen for path, seen in run['content'].items()):
                break
            found.append(run.get('output', ''))
        return found

    def seconds(self, test):
        """How long its last pass took; None when it never passed."""
        return next((run['seconds'] for run in self.of(test) if run['passed']), None)

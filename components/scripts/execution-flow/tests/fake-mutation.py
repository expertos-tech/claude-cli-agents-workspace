#!/usr/bin/env python3
"""A tool that puts errors in the code, for the tests: fake-mutation.py <options file>. It reads the options that
Stryker reads, changes "* n" into "+ n" and "+ 0" into "- 0" on the lines given, and writes the same report."""

import json
import subprocess
import sys

ERRORS = (('* n', '+ n'), ('+ 0', '- 0'))


def main():
    """The command line."""
    with open(sys.argv[1], encoding='utf-8') as file:
        options = json.load(file)
    command, files = ['sh', '-c', options['commandRunner']['command']], {}
    subprocess.run(command, capture_output=True, check=True)  # with no error in the code they pass
    for one in options['mutate']:
        path, _colon, lines = one.rpartition(':')
        first, last = map(int, lines.split('-'))
        with open(path, encoding='utf-8') as file:
            source = file.read()
        mutants = files.setdefault(path, {'source': source, 'mutants': []})['mutants']
        for number, line in enumerate(source.splitlines(True), 1):
            for was, now in ERRORS if first <= number <= last else ():
                at = line.find(was)
                if at < 0:
                    continue
                start = sum(map(len, source.splitlines(True)[: number - 1])) + at
                with open(path, 'w', encoding='utf-8') as file:
                    file.write(source[:start] + now + source[start + len(was) :])
                done = subprocess.run(command, capture_output=True, check=False)
                with open(path, 'w', encoding='utf-8') as file:
                    file.write(source)
                place = {
                    'start': {'line': number, 'column': at + 1},
                    'end': {'line': number, 'column': at + 1 + len(was)},
                }
                status = 'Killed' if done.returncode else 'Survived'
                mutants.append({'status': status, 'mutatorName': 'sign', 'replacement': now, 'location': place})
    with open(options['jsonReporter']['fileName'], 'w', encoding='utf-8') as file:
        json.dump({'files': files}, file)


if __name__ == '__main__':
    main()

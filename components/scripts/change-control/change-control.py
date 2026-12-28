#!/usr/bin/env python3
"""change-control: what a change in a git repository needs, decided from its diff alone, the same way every time.

Usage:
  change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] [--exclude <glob>]... [--wide] [--json]
                    [--dry-run]

What it reads:
  (default)       the working tree (staged, unstaged and untracked files git does not ignore) against HEAD
  --base <ref>    the working tree against the merge base of HEAD and <ref>: all the work of a branch
  --commit <rev>  one commit against its first parent, read from git objects: no checkout, nothing written

What it prints, always in the same order, sorted, with no clock and no environment in it:
  CHANGES       each changed path, its status (A added, M modified, D deleted, R renamed, T type) and its kind
  CHECKS        the checks it ran itself on the changed lines (JSON, TOML, Python and shell syntax, Markdown links
                and @ pointers, conflict markers), then the lint and format command of each kind, changed files only
  TESTS         each test to run, with why; a changed source no test covers: WRITE A TEST. A Python test runs through
                its package's own runner when it has one (a shell test script in its folder or above that runs the
                Python tests), with --only <module>. when the runner takes --only; else by itself when it has a
                __main__, else with python3 -m unittest, or python3 -m pytest when it imports pytest
  DEPENDENTS    where what changed is used: who cites a changed Markdown section or step, who imports the whole file;
                the code that runs a changed script or module, the documents that use a changed option of it; the
                readers of a changed configuration and its changed keys. Then the conflicts to read: for a new or
                changed rule (an instructions file), the lines of the other rules on the same subject (a code span,
                an option or a file name of its changed lines), marked when one of the two lines negates and the
                other does not; for a new or changed script, the other scripts of the same file name and those that
                define a function it adds
  BROKEN        a reference to a deleted or renamed path, section or option that no longer resolves
  NOTHING ELSE  what not to run, and when to run this again

When to run it:
  - before any test of a change: it says which tests that change needs;
  - before the commit, when something changed since the last test (a change no test ran on);
  - once its tests and the build pass, commit that change at once: the next work starts from a committed green state;
  - with --base, once before a merge, for all the work of the branch; again after a merge conflict is resolved.
  Each test it names runs on its own, in any order: a partial run for the files it returns. Nothing it says makes a
  whole suite the only valid proof.

Config, optional JSON (--config): {"checks": {"<kind>": "<command with {files}>"},
  "tests": [{"paths": ["<glob>"], "run": "<command>"}], "exclude": ["<glob>"], "history": ["<glob>"],
  "instructions": ["<glob>"]}
  exclude: paths never listed as dependents; history: paths whose mentions record the past, never listed and never
  broken; instructions: files agents follow as rules, besides AGENTS.md, CLAUDE.md, SKILL.md and .claude/.

--dry-run: accepted, and it runs as usual: it changes nothing anyway (no file of <repo>, no ref, no commit; its
  temporary index lives in a temporary folder of its own, removed before it ends).

<repo> is the top of a git work tree: a folder inside one is refused (exit 2), never judged as the whole repository.

Exit: 0 nothing blocks; 1 a check it ran failed or a reference is BROKEN; 2 a usage or git error.

Examples:
  change-control.py .                          # before any test, and before a commit of what no test ran on
  change-control.py . --base origin/main       # before merging a branch: all its work once
  change-control.py . --commit 9d7e8e1 --json  # what one commit needed, for a machine
  change-control.py . --dry-run                # the same report as without it
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The package is the folder change_control/ beside this file (this folder's name, with its hyphen, is no package name),
# imported from this file's folder, put first on sys.path once: python3 -I leaves it out.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, HERE)

from change_control.analysis import analyse  # noqa: E402
from change_control.common import die, git  # noqa: E402
from change_control.report import render  # noqa: E402


def main(argv):
    """Parse the arguments, analyse the change and print the report; the exit code says whether something blocks."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('repo', nargs='?')
    parser.add_argument('--base')
    parser.add_argument('--commit')
    parser.add_argument('--config')
    parser.add_argument('--exclude', action='append')
    parser.add_argument('--wide', action='store_true')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        die(
            'usage: change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] [--json] [--dry-run] '
            '(--help)'
        )
    if args.help:
        print(__doc__.strip())
        return 0
    if not args.repo or (args.base and args.commit):
        die(
            'usage: change-control.py <repo> [--base <ref> | --commit <rev>] [--config <file>] [--json] [--dry-run] '
            '(--help)'
        )
    repo = args.repo
    if not os.path.isdir(repo):
        die(f'{repo}: not a folder')
    top = git(repo, 'rev-parse', '--show-toplevel').decode().strip()
    if os.path.realpath(repo) != os.path.realpath(top):
        die(f'usage: {repo}: not the top of its git work tree (the top is {top}); give that folder, or a repository')
    config = {}
    if args.config:
        try:
            with open(args.config, encoding='utf-8') as handle:
                config = json.load(handle)
        except (OSError, ValueError) as err:
            die(f'--config {args.config}: {err}')
    report = analyse(top, args, config)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True, default=list))
    else:
        print(render(report, args.wide))
    return 1 if report['blocking'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""flow-verdict: the flow's verdict on a git command line: whether it moves a permanent branch or a tag, and whether
the flow allows that for the kinds of repository given.

Usage:
  flow-verdict.py <repo> --table <file> [--rules <file>] --line <command line> [--kind <kind>]... [--json]
                  [--dry-run]

Inputs:
  <repo>          the folder of a repository the line starts in; every git command of the line is judged there
  --table <file>  the flow's table, JSON, the one the flow program reads: its "permanent" list holds the permanent
                  branches (globs); its other keys are ignored
  --rules <file>  the verdict's rules, JSON, optional: {"tags": ["<tag glob>"...], "allow": [{"kinds": [...],
                  "branches": [...], "tags": [...], "actions": [...]}...]}; any other key is refused.
                  tags: the tags judged (default: every tag). allow: the moves the flow allows; a rule matches a move
                  when one of the kinds given matches one of its kinds (no kinds: any), the ref matches its branches
                  or tags, and the action one of its actions (required). Every entry is a glob (fnmatch).
                  No rules: every tag judged, no move allowed.
  --line <text>   the command line, as a shell would get it (- reads it from the standard input)
  --kind <kind>   a kind the repository is judged as (root, clone...: the caller's names); repeatable
  --json          the same report as JSON, keys sorted
  --dry-run       accepted: the script is read-only and runs as usual

What it reads of the line: the commands separated by ; && || | & ( ) and new lines, here-documents skipped, cd and
pushd, git -C and -c, aliases (a shell alias is read as a line), sh -c and bash -c, and the wrappers env, command,
exec, nohup, nice, time, timeout, sudo and xargs. A git command that may move a ref and that it cannot read (a word
with a variable or a substitution, a folder it cannot tell, xargs, --git-dir, update-ref --stdin) is refused: a guard
against mistakes, not against a hostile line. Nothing is run but git reading the repository: no ref moves, no write.

The moves, by action (a move of a branch outside "permanent" or of a tag outside "tags" is not one):
  push, push-force, push-delete            git push (refspecs, --all, --tags, --follow-tags, --mirror, --delete,
                                           --prune, the configured refspecs and push.default); push-force: + or
                                           --force, --force-with-lease, --mirror
  fetch, fetch-force                       git fetch and git pull into a local branch or tag (src:dst, tag <name>)
  commit, commit-amend, cherry-pick, revert, am, rebase, reset, merge, merge-ff-only, pull, pull-ff-only,
  pull-rebase                              on the current branch (rebase: also the branch it names)
  branch-create, branch-force, branch-delete, branch-rename, branch-copy
                                           git branch, checkout -b/-B, switch -c/-C, worktree add -b/-B, --orphan
  tag-create, tag-force, tag-delete        git tag
  update-ref                               git update-ref of refs/heads/, refs/tags/ or HEAD (-d: branch-delete,
                                           tag-delete)
  rewrite                                  git filter-branch, git filter-repo

What it prints, in the order of the line:
  REPOSITORY  the repository judged; KINDS  the kinds given
  MOVES       each move: the ref, the action, where (local or the remote), allowed or refused, the git command
  VERDICT     allowed, or refused with one reason per refused move or unreadable command

Exit: 0 allowed; 1 refused; 2 a usage error (a missing or wrong input, a table or rules not valid, no repository).

Examples:
  flow-verdict.py . --table flow.json --line 'git push origin main'
  flow-verdict.py . --table flow.json --rules verdict.json --kind root --line 'git merge --ff-only feat/x'
  flow-verdict.py . --table flow.json --kind clone --json --line 'git commit -m x && git push'
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The package is the folder flow_verdict/ beside this file (this folder's name, with its hyphen, is no package name),
# imported from this file's folder, put first on sys.path once: python3 -I leaves it out.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, HERE)

from flow_verdict.common import Usage  # noqa: E402
from flow_verdict.judgement import judge  # noqa: E402
from flow_verdict.repo import Repo  # noqa: E402
from flow_verdict.report import render  # noqa: E402
from flow_verdict.table import load_table  # noqa: E402

EXIT_ALLOWED, EXIT_REFUSED, EXIT_USAGE = 0, 1, 2
USAGE = (
    'usage: flow-verdict.py <repo> --table <file> [--rules <file>] --line <command line> [--kind <kind>]... '
    '[--json] (--help)'
)


def main(argv):
    """Reads the inputs, judges the line and prints the report; the exit code is the verdict."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('repo', nargs='?')
    parser.add_argument('--table')
    parser.add_argument('--rules')
    parser.add_argument('--line')
    parser.add_argument('--kind', action='append', default=[])
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('-h', '--help', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(USAGE, file=sys.stderr)
        return EXIT_USAGE
    if args.help:
        print(__doc__.strip())
        return EXIT_ALLOWED
    try:
        if not args.repo or not args.table or args.line is None:
            raise Usage(USAGE)
        if any(not kind for kind in args.kind):
            raise Usage('--kind needs a name')
        line = sys.stdin.read() if args.line == '-' else args.line
        table = load_table(args.table, args.rules)
        repo = Repo(args.repo)
    except Usage as err:
        print(f'error: {err}', file=sys.stderr)
        return EXIT_USAGE
    report = judge(line, repo, table, sorted(set(args.kind)))
    print(json.dumps(report, indent=1, sort_keys=True) if args.json else render(report))
    return EXIT_REFUSED if report['verdict'] == 'refused' else EXIT_ALLOWED


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

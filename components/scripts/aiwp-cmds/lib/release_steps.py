"""release_steps: one publication and what it says: its run with the session's order (publication.py through
lib/order_bridge.py), whether a dry run refused only for that same publication left halfway, the stop at pull requests
left open, and the requests a publication brought to qa or main moved (workbranch release).

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import release_steps

    code, pending = release_steps.publish_step(ctx, ctx.pub(*words, '--follow-local'), 'qa', True)
    if code == 0 and pending:
        code = release_steps.left_pending('promotion to qa')  # 1, the error line said
"""

import os
import re
import sys

import order_bridge
from release_basics import git, shows

# A dry run's refusal of a publication left halfway, with the words of the one that finishes it.
HALFWAY_LEFT = re.compile(r'^refused: a publication to \S+ was left halfway \((?P<words>[^)]*)\): finish it first$',
                          re.M)  # fmt: skip


# A publication refused because the commit has no recorded pass of its plan.
NO_PROOF = re.compile(r'^refused: \S+ has no recorded pass of the plan ', re.M)


PENDING = 'pending: pull request '


def index_in(ctx, path):
    """Whether a release path holds an index of requests in its data root (the data root in the work): a repository
    with none moves no request, as today."""
    data = ctx.profile.data.get('data_root') or {}
    index = os.path.join(path, data.get('path') or '.', ctx.profile.data['requests']['requests'], 'index.json')
    return data.get('in') != 'work' or os.path.isfile(index)


def release_requests(ctx, status, at):
    """The requests a publication brought to status, moved (workbranch release): its exit code. None, with nothing
    moved, where the data root lives in a repository of its own that is not there (said in an attention line, as the
    command of today says it) or that holds no index yet."""
    data = ctx.profile.data.get('data_root') or {}
    if data.get('in') == 'own':
        repo = os.path.join(ctx.root, data['repository'])
        top = git(repo, 'rev-parse', '--show-toplevel') if os.path.isdir(repo) else None
        if top is None or top.returncode != 0 or os.path.realpath(top.stdout.strip()) != os.path.realpath(repo):
            print(f'attention: {data["repository"]}/ is no git repository: no request moves to {status}')
            return None
        index = os.path.normpath(os.path.join(data.get('path') or '.', ctx.profile.data['requests']['requests'],
                                              'index.json'))  # fmt: skip
        if git(repo, 'cat-file', '-e', f'HEAD:{index}').returncode != 0:
            return None
    return shows(ctx.workbranch('release', status, '--at', at))


def resumes(said, words, target):
    """Whether a dry run refused only because the publication it would make was left halfway by this same one: the
    record names its words with the order's target, which a dry run, run with no order, does not give; the publication
    itself, run with the order, finishes it."""
    found = HALFWAY_LEFT.search(said)
    if not found:
        return False
    named = found['words'].split()
    mine = [*(f'{w} {v}' for w, v in zip(words, words[1:]) if w in ('--to', '--ref', '--tag'))]
    asked = [f'{w} {v}' for w, v in zip(named, named[1:]) if w in ('--to', '--ref', '--tag')]
    return named[:1] == words[:1] and asked == mine and named[-2:] == ['--order-target', target]


def left_pending(what):
    """A publication that left pull requests open (its pending lines said above): an error line and exit 1, as the
    flow of today stops there; the same command, run again once they are merged, goes on."""
    print(f'error: the remote refused the direct push (a protected branch): the pull requests above are open; nothing '
          f'is tagged. Once they are merged, the same {what} again goes on from there', file=sys.stderr)  # fmt: skip
    return 1


def publish_step(ctx, argv, target, last, what=None, work=None, kind='promote', seen=None, held=None):
    """One publication of a promotion or a fix, its output passed through: the last one with the session's order
    (spent once it says so, or, with held, a list, noted there for the caller to spend), any other with none; seen, a
    list, gets the lines of its stdout. Returns (exit code, whether it left a pull request pending)."""
    lines = [] if seen is None else seen
    code = order_bridge.run(ctx.profile, argv, kind, target, work=work, what=what or target, lines=lines,
                            order=last, held=held)  # fmt: skip
    return code, any(line.startswith(PENDING) for line in lines)

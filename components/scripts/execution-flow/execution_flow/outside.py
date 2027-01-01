"""What goes on outside the flow: the flow is tried first, and it never stops the work.

The first refusal of a step teaches: it says why, and what the step expects. The same again at this visit of the step is
no refusal: the call runs or the result is taken, and the run keeps a note of it, for the board and for the merge. A
refusal whose reason changes each time is progress, so it has a limit of its own. Entering another step starts again
with nothing refused. A flow with "outside": false, the one of a merge, never goes outside.

Example:
    passes(run, "run-test test_a", "not in the list")  # False, and the run keeps the refusal
    passes(run, "run-test test_a", "not in the list")  # True, and the run keeps the note
"""

from .config import section

LISTS = section('outside')  # sameReason, anyReason: the refusals until it goes outside; never: what never does
TEACH = (
    'The flow first: do what it says above, or give another result of this step. The same again at this step goes on '
    'outside the flow, with a note of it for the person; then come back: the next call of the flow is as always.'
)
NEVER = 'This one never goes outside the flow: do what it says above.'
LOCKED = (
    'Refused again for the same reason, or the flow itself is wrong: stop trying and tell the person what failed. This '
    'flow has no way outside: only the person goes on from here, with the commands of the workspace, in a terminal.'
)
BROKEN = (
    'The flow itself cannot go on: start opens another one, which takes the work up where it is; until then, go on by '
    'the commands of the workspace, and say it in your last reply. A merge waits for the person.'
)


class Never(str):
    """Why a result is not proven, when no second try may take it: what it gives could not be done, or is more than it
    says, and another answer of the step is always there."""


def way_on(run, never=False):
    """What a session does after a refusal. run: the flow, when it is known; never: what was refused has no way
    outside."""
    return LOCKED if run and run.get('locked') else NEVER if never else TEACH


def note(run, what):
    """Keeps what was done outside the flow, once each."""
    kept = run.setdefault('outside', [])
    if what not in kept:
        kept.append(what)


def passes(run, kind, why, done=None):
    """Whether what the step refuses goes on outside the flow. The run, changed, is for the caller to keep. done: what
    the note says of it, when it is not why it was refused."""
    if run.get('locked'):
        return False
    refused = run.setdefault('refused', {})
    reasons = refused.setdefault(kind, [])
    reasons.append(why)
    if reasons.count(why) < LISTS['sameReason'] and len(reasons) < LISTS['anyReason']:
        return False
    del reasons[: -LISTS['anyReason']]
    note(run, ': '.join(filter(None, [run['state'], kind, why if done is None else done])))
    return True

"""The report of a verdict as text, and one move in words.

describe(move) is a move in words, '<type> <ref>: <action>[ to <remote>]'; render(report) the report of
judgement.judge as the text the command prints: REPOSITORY, KINDS, MOVES (each allowed or refused, with its command)
and VERDICT with its reasons.

Alone, with the folder ./flow-verdict/ on sys.path:

    from flow_verdict.report import describe
    print(describe({'type': 'branch', 'ref': 'main', 'action': 'push', 'where': 'remote origin'}))
    # branch main: push to origin
"""


def describe(move):
    """A move in words: '<type> <ref>: <action>[ to <remote>]'."""
    where = '' if move['where'] == 'local' else f' to {move["where"][len("remote ") :]}'
    return f'{move["type"]} {move["ref"]}: {move["action"]}{where}'


def render(report):
    """The report as text."""
    out = [f'REPOSITORY: {report["repository"]}', f'KINDS: {", ".join(report["kinds"]) or "none"}', 'MOVES:']
    out += [
        f'  {describe(move)}, {"allowed" if move["allowed"] else "refused"}, by: {move["command"]}'
        for move in report['moves']
    ] or ['  (none)']
    out.append(f'VERDICT: {report["verdict"]}')
    out += [f'  {reason}' for reason in report['reasons']]
    return '\n'.join(out)

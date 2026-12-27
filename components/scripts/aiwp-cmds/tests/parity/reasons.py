"""Why a call was refused, whether the command of a run was executed, and an output that is a crash: read from the texts
of both commands, each in its own words.

  crash    the new command ended in a Python traceback: never admitted, whatever the call
  silent   it failed and no line of it says why; a conflict left to resolve says it (what the command of a run says is
           its own)
  ran      whether the command of a run was executed, a fact of each side whatever the exit codes
  reason   of a refused close, each thing a path would lose; of any other refusal, its kind (KINDS): a reason the old
           text gives and the new one does not

A refusal that says more reasons than the old one loses nothing. Two texts of no kind in common say the same thing when
the new one holds most words of the old one (ALIKE).
"""

import re

CRASH = re.compile(r'^\s*Traceback \(most recent call last\):$', re.M)
SAID = re.compile(r'^\s*(?:- )?(?:\S+: )?(?:refused|denied|error|fatal|[Uu]sage|FAIL|NOT pushed|conflict)\b', re.M)
# The refusals and usage errors run itself says before anything is executed, those of today and those of the new one.
STOPPED = re.compile(
    r'^refused: nothing was run:$'
    r'|^denied: .'
    r'|^refused: [^\n]*\. Nothing was run\. Run it yourself '
    r'|^refused: no path \S+ in the work '
    r'|^refused: no work \S+ in (?:(?!\S*\.work/clones/)\S+/)?\.work/clones$'
    r'|^(?:refused: )?refused before merging: '
    r'|^error: cannot run \S+: [^\n]*; nothing was run$'
    r'|^refused: index-driver: line 1: \S+: No such file'
    r'|^error: (?:usage: run |run needs |refused: |not found: |not a clone|<work> must |unknown option'
    r'|--(?:level|class)\b|argument --|unrecognized arguments|\S+ is not a path of a work'
    r'|\S*lib/index-driver\.sh not found)',
    re.M,
)
# What the closed list of the old run refused: the new one judges the place and has no list (D-7), so only ran compares.
JUDGED = re.compile(r'^refused: nothing was run:$', re.M)
LOSES = re.compile(
    r'^refused: closing \S+ would lose(?: \(nothing was closed\))?:\n(?P<lines>(?:[ ]{2}.*(?:\n|\Z))+)', re.M
)
LOSSES = {
    'files not committed': r'files changed and not committed',
    'a stash': r'a stash',
    'commits not on the remote': r'commits not on the remote',
    'not in its base': r'.* is not in .+',
    'no work path': r'not a (?:clone made by open|work branch path)',
    'the remote not read': r'\S+ could not be fetched.*',
    'no base recorded': r'.*records no base.*',
}
# The kinds of refusal, each read in the words of both commands.
KINDS = {kind: re.compile(form, re.M) for kind, form in {
    'usage': r'usage:|unbound variable|unrecognized argument|unknown option|invalid int'
             r'|needs (?:a(?! new /)|the|one|<|--)|<work> must (?:be|match) |by its name|not a request file'
             r'|is a name of the index|is one request of'
             r'|go(?:es)? (?:only )?with|takes (?:one |<)|repair needs|names one request of'
             r'|not a (?:request|plan) name',
    'no such work': r'not found: (?:\.work/|\d|<date>)|no (?:work|path) \S+ in |--at: no clone of '
                    r'|(?<=\w) is not a (?:clone under|path of a work)|no fix in \S+: open (?:it|its clones) first',
    'not a fix of qa or main': r'not on a fix of qa or main|is no fix of qa or main',
    'developer moved': r'developer moved since the promotion opened|is not built on origin/developer',
    'not the version commit': r'is not the version commit\b|is not one commit on \S+/\S+ \(',
    'pull request not opened': r'the pull request could not be opened|the pull-request program for \S+: exit \d+',
    'no fix': r'no fix of (?!-)\S+ published|no fix in \S+: open (?:it|its clones) first',
    'target moved': r'\S+ moved after the gate|--base \S+ is not an ancestor of --commit',
    'clone changed': r'moved or changed after the gate|has files not committed: commit them first',
    'no such repository': r'repo not found|not the root of a git repo',
    'a program missing': r'lib/\S+\.sh(?: not found|: .*No such file)|python3 not found'
                         r'|index\.py(?: not found|\W+\[Errno 2\])|no workspace/scripts/index\.py',
    'no record': r'not a clone made by open(?!: *$)|records no base|not a work branch path',
    'no type of branch': r'matches no branch type|--branch must be <type>',
    'a reserved branch': r'is a permanent branch: only the adoption|slug cannot be a base'
                         r'|created only by the way down|type cannot be a permanent',
    'not its own branch': r'never pushes|published tag|created only by the flow|pushes only its own'
                          r'|pushes branches only|refused to push|is not a work branch|HEAD is not on'
                          r'|only refs/heads/\S+ is pushed|: git switch \S+',
    'a commit elsewhere': r'goes only on \S+, its own branch|nothing is committed on it|the clone was opened with',
    'a force push': r'force push|never forced',
    'a branch never deleted': r'never deleted',
    'pushed from elsewhere': r'pushed (?:there )?from elsewhere',
    'a secret': r'a secret (?:in|\()',
    'no scan of secrets': r'secret scan of .* did not run',
    'a remote not read': r'could not (?:fetch|read)|(?:remote(?: \S+)?|origin) cannot be read|could not be fetched',
    'a push refused': r'the push of .+ was refused|\[remote rejected\]',
    'no git repository': r'is not a git repo',
    'the folder of another': r'exists and is not a clone of|is the path of \S+, not of',
    'not committed yet': r'changes not committed|\(s\) not committed|is not committed',
    'commits not published': r'commit\(s\) not on origin',
    'only in a commit not pushed': r'\(a commit not pushed\)',
    'more in the commit': r'not that (?:operation|move) alone|it is not an item of this operation',
    'a commit not made': r'the commit is not only|the commit of .* (?:was refused \(above\)|failed)',
    'the index refused': r'refused by the (?:index script|operation)|index (?:move|set|drop|archive) [^\n]*refused',
    'an unknown item': r'unknown (?:request|name)|is not in the index of|never README',
    'its status': r'(?:request|plan):\S+ is (?:in (?!progress)|to-do|doing|dev|qa|main|promoted|archived|dropped)'
                  r'|it is in \w+, not',
    'in progress elsewhere': r'is in progress in|is recorded by the work',
    'another request recorded': r'records another request',
    'no request recorded': r'records no request',
    'cannot be put back': r'cannot go back there|cannot be put back',
    'two files of one request': r'doing/\S+ exists: that|both \S+ and \S+ exist',
    'not started': r'\bstart \S+ first|start it first',
    'its file gone': r'"content": null|its file is gone: ',
    'open already': r'is open already',
    'on the remote already': r'is on origin already|already exists on the remote',
    'the name of a tag': r'is the name of a tag',
    'no base': r'has no (?:main|qa|developer)|the base \S+ is not on|no base for|no base,',
    'not of its flow': r'branch is not of the flow of',
    'not ready': r'not eligible',
    "the person's decision": r'starts only with the',
    'stages left': r'(?:stage|wave) not done|the request dev only after its last step',
    'stages left not known': r'could not say whether \S+ has ',
    'stages all done': r'every (?:step|stage|wave) ',
    'one stage': r'request:\S+ has one step or none|runs as one (?:stage|wave)',
    'not a commit of the branch': r'--at: .* (?:has no commit |is not in the work branch$)|is not a commit of \S+',
    'the gate not passed': r'phase 1 of the gate has not passed',
    'not merged': r'does not hold \S+ yet',
    'a fix': r'is a fix of',
    'a release path': r'\ba (?:promotion clone|release path)\b',
    'the branch moved': r'moved (?:during|by|again|it meanwhile)|the root is on|the repository is on|cannot lock ref',
    'a lock held': r'another operation (?:is writing|took the lock)|is running in \S+ since',
    'not removed': r'cannot remove|could not be removed|could not delete|was not deleted',
    'what git said': r'fatal: (?!cannot lock ref)',
    'ignored by git': r'ignored by git',
    'an index not read': r'not valid JSON|index of \S+ cannot be read: (?!\{)|index\.json cannot be read',
    'no summary of the stage': r'goes to done with its summary',
    "no order of the person": r'(?:happens|closed) only when the person types|no order (?:promote|bugfix) '
                              r'|the order on line \d+ (?:is|names|has)|older than \d+ hours'
                              r'|is no order to (?:promote|fix)|refused: no order: ',
}.items()}  # fmt: skip
PAGE = re.compile(r'^Usage: .*', re.M | re.S)
ALIKE = 0.7
WORD = re.compile(r'[a-z]{4,}')


def crashed(text):
    """The last lines of a Python traceback a text holds, or None."""
    return '\n'.join(text.rstrip('\n').splitlines()[-3:]) if CRASH.search(text) else None


def executed(text, code):
    """Whether run executed its command: a call that failed with a refusal of run itself did not."""
    return code == 0 or not STOPPED.search(text)


def losses(text):
    """{<path or entry>: {<loss>: <line>}} of a refused close, None for another text. A line of the new command for a
    work of one path names no path: its entry is ''."""
    found = LOSES.search(text)
    if not found:
        return None
    held, place = {}, ''
    for line in found['lines'].splitlines():
        line = line.strip()
        if line.startswith('/') and line.endswith(':'):
            place = line[:-1].rstrip('/').rpartition('/')[2]
            continue
        said = line.removeprefix('- ')
        whose = place if line.startswith('- ') else ''
        entry, colon, rest = said.partition(': ')
        if colon and ' ' not in entry:
            whose, said = entry, rest
        kind = next((kind for kind, form in LOSSES.items() if re.fullmatch(form, said)), said)
        held.setdefault(whose, {})[kind] = line
    return held


def losses_gone(old, new):
    """[(<path>: <loss>, old line, what new says of the path)] of the losses the old close names, the new does not."""
    before, after = losses(old), losses(new)
    if before is None:
        return []
    after, paths = after or {}, [place for place, held in before.items() if set(held) != {'no work path'}]
    gone = []
    for place, held in before.items():
        found = {**(after.get('', {}) if paths == [place] else {}), **after.get(place, {})}
        gone += [(f'{place}: {kind}', line, '\n'.join(found.values()) or '(nothing said)')
                 for kind, line in held.items() if kind not in found]  # fmt: skip
    return gone


def kinds(text):
    """The kinds of refusal a text gives (KINDS), its usage page read as one word. That the index program refused is
    only said of a refusal whose own reason is of no other kind."""
    text = PAGE.sub('usage:', text)
    found = {kind for kind, form in KINDS.items() if form.search(text)}
    return found - {'the index refused'} or found


def reasons_gone(old, new):
    """(what the old refusal says and the new one does not, what the new one says), None when nothing is lost: the
    kinds of the old text the new one lacks, or the old text itself when it is of no kind and the new one is not worded
    alike."""
    before, after = kinds(old), kinds(new)
    lost = before - after
    if before:
        return (', '.join(sorted(lost)), ', '.join(sorted(after)) or '(no known reason)') if lost else None
    words, said = set(WORD.findall(old.lower())), set(WORD.findall(new.lower()))
    if not words or len(words & said) >= ALIKE * len(words):
        return None
    return old.strip(), new.strip()

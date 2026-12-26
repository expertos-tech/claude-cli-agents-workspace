"""What a text of the component must still say, beyond the names it cites: the facts status gives of each path, in the
words of either command, and what the program that run ran printed.

The facts of a path, <work>/<path name>, one word per command of today and the form of the new command:

  fact          the commands of today                    the new command
  branch        .work/clones/<path>  branch=<b>          <work>: <b> at <folder>
  base          base=<b>                                 base <b>, or base=?
  ahead         ahead=<n>                                ahead <n>
  not pushed    not-pushed=<n>                           not pushed <n>
  uncommitted   uncommitted=<n>                          uncommitted <n>
  in its base   in-<base>=yes|no                         in <remote>/<base>: yes|no
  owner         owner=<id>|none                          owner=<id>|none
  request       .work/clones/<work>  request=<file>      request=<file>|none, of the work

A release path (a promotion's clone of today) is said by both in pairs, flow=, tag=, head=, uncommitted= and in-<base>=,
the new command naming its folder whole; its tags are compared as a set (a comma or a space between them).

Only what the old command says of a path is compared, and its request also when it says none. A fact no command could
tell is "?". A path of no record is one of no known branch (branch=?, "not a clone made by open", "not a work branch
path"). The stale requests (stale: <file>) are the facts of no path; any other line (a Docker copy, a playground) must
be in the new text as it is.
"""

import re

OLD_LINE = re.compile(r'^\.work/clones/(?P<place>\S+)  (?P<said>[a-z][a-z-]*=.*)$')
PAIR = re.compile(r'(?P<name>[a-z][a-z-]*)=(?P<value>.*?)(?=\s+[a-z][a-z-]*=|$)')
NEW_PATH = re.compile(r'^(?P<work>[^\s:]+): (?P<branch>\S+) at \S*/(?P<name>[^/\s]+)$')
NEW_COUNTS = re.compile(
    r'^  (?:[^\s:=]+: )?base[ =](?P<base>[^\s,]+), ahead (?P<ahead>\w+|\?), not pushed (?P<not_pushed>\w+|\?), '
    r'uncommitted (?P<uncommitted>\w+|\?), in (?:its base|\S+): (?P<in_its_base>yes|no|\?)(?:, as of the last fetch)?$'
)
NEW_PAIR = re.compile(r'^  (?:[^\s:=]+: )?(?P<name>owner|request)=(?P<value>.*)$')
NEW_RELEASE = re.compile(r'^\S*/\.work/clones/(?P<place>\S+)  (?P<said>flow=.*)$')
NO_RECORD = re.compile(r'^(?:\.work/clones/)?(?P<place>\S+)  not a (?:clone made by open|work branch path)$')
# What a "(...)" at the end of the last value says is no part of it: "(origin not fetched: as of the last fetch)".
NOTE = re.compile(r'\s+\(.*\)$')
STALE = re.compile(r'^stale: (?P<file>\S+)')
NOTHING = re.compile(r'^no (?:clone under|work in) ')
# What run says itself, on either side of what the program prints: a push of the hooks, a refusal and its reasons.
OWN = re.compile(
    r'^(?:(?:aiwp|caw-work): .*'
    r'|refused: nothing was run:(?:\n  .*)*'
    r'|refused before merging: .*'
    r'|index check failed after the merge \(.*'
    r'|error: (?:usage: run |refused: |not found: |not a clone: |<work> must be |the index check failed after the '
    r'merge |workspace/scripts/lib/index-driver\.sh not found).*)(?:\n|\Z)',
    re.M,
)
UNRECORDED = {'branch': '?', 'base': '?', 'ahead': '?'}
UNKNOWN = ('unknown', '?', '')


def value_of(said):
    """A value as both commands say it: one it could not tell is ?."""
    said = NOTE.sub('', said)
    return '?' if said in UNKNOWN else said


def pairs_of(said):
    """{<fact>: <value>} of the pairs of a line: in-<base> is in its base, a tag list one form."""
    found = {}
    for pair in PAIR.finditer(said):
        name = 'in its base' if pair['name'].startswith('in-') else pair['name'].replace('-', ' ')
        value = value_of(pair['value'])
        found[name] = ','.join(sorted(re.split(r'[ ,]+', value.strip()))) if name == 'tag' else value
    return found


def old_status(text):
    """({<place>: {<fact>: <value>}}, {<stale file>}, [<other line>...]) of the text of a command of today."""
    places, stale, others = {}, set(), []
    for line in text.splitlines():
        found = OLD_LINE.match(line)
        if found:
            places.setdefault(found['place'], {}).update(pairs_of(found['said']))
        elif NO_RECORD.match(line):
            places[NO_RECORD.match(line)['place']] = dict(UNRECORDED)
        elif STALE.match(line):
            stale.add(STALE.match(line)['file'])
        elif line.strip() and not NOTHING.match(line):
            others.append(line)
    for place in [place for place in places if '/' in place]:
        places.setdefault(place.partition('/')[0], {}).setdefault('request', 'none')
    return places, stale, others


def new_status(text):
    """The same of the text of the new command."""
    places, stale, others, place = {}, set(), [], None
    for line in text.splitlines():
        path, counts, pair = (pattern.match(line) for pattern in (NEW_PATH, NEW_COUNTS, NEW_PAIR))
        release = NEW_RELEASE.match(line)
        if release:
            place = release['place']
            places.setdefault(place, {}).update(pairs_of(release['said']))
        elif path:
            place = f'{path["work"]}/{path["name"]}'
            places[place] = {'branch': value_of(path['branch'])}
        elif place and counts:
            places[place].update({name.replace('_', ' '): value_of(said) for name, said in counts.groupdict().items()})
        elif place and pair:
            whose = place if pair['name'] == 'owner' else place.partition('/')[0]
            places.setdefault(whose, {})[pair['name']] = value_of(pair['value'])
        elif NO_RECORD.match(line):
            places[NO_RECORD.match(line)['place']] = dict(UNRECORDED)
        elif STALE.match(line):
            stale.add(STALE.match(line)['file'])
        else:
            others.append(line)
    return places, stale, others


def status_differences(old, new):
    """[(key, old, new)...]: every fact of the old text the new one says otherwise or not at all, a path only one of
    them has, the stale requests only one names, and the other lines of the old text the new one lacks."""
    (places, stale, others), (found, now_stale, now) = old_status(old), new_status(new)
    differences = []
    for place in sorted({*places, *found}):
        if place not in places or place not in found:
            said = [', '.join(f'{name} {value}' for name, value in sorted(held.get(place, {}).items())) or '(not there)'
                    for held in (places, found)]  # fmt: skip
            differences.append((place, *said))
            continue
        differences += [(f'{name} of {place}', value, found[place].get(name, '(not said)'))
                        for name, value in places[place].items() if found[place].get(name) != value]  # fmt: skip
    if stale != now_stale:
        differences.append(('stale requests', ' '.join(sorted(stale)), ' '.join(sorted(now_stale))))
    return differences + [('a line', line, '(not there)') for line in others if line not in now]


def lost_lines(old, new):
    """The lines of old that new does not hold in the same order: what the program that run ran printed, without the
    lines of the command itself (OWN)."""
    waiting, lost = new.splitlines(), []
    for line in OWN.sub('', old).splitlines():
        if not line.strip():
            continue
        if line in waiting:
            waiting = waiting[waiting.index(line) + 1 :]
        else:
            lost.append(line)
    return lost

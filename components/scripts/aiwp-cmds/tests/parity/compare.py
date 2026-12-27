"""The differences between the two runs of a scenario, and the decision that admits each.

A difference is {"what", "key", "old", "new", "call", "argv"} and, when one admits it, "decision" and "why". What:

  call     the lines the scenario ran are not the same ones, or one variant ended before its last record
  exit     an exit code
  text     an output; for a command whose text is the component's (the matrix's "messages"), only the names it must
           still cite, "names", what status says of each path, "fact" (facts.py), and what the program that run ran
           printed, "printed"
  request  the file of a request the old command printed after a move, "request: <file> (...)", that no such line of the
           new one names; the words after the file are the text's
  ran, loss, reason, crash, silent
           of the texts (reasons.py): the command of a run executed on one side only; what a refused close would lose,
           or why another call was refused, said by the old command and not by the new one; a Python traceback of the
           new command, and a failure of it that says no reason: those two no decision admits
  head, ref, history, message
           a repository's HEAD; a ref missing, or at other files; at the same files by other commits; at the same
           commits, their messages' bodies not the same
  config   a key of a repository's own configuration, the old record's keys read as the new record's
  hooks, hook text, status, file, repository
           which hooks a repository has, what each one says, its status, a file of its
           work tree (or outside every repository), a repository
  scan     the secret scans a call ran, as the log of a suite's stand-in of the scan tells them ("scans" of the matrix):
           "(none)" where a variant ran none; the logs are never compared as files

An admission (matrix.py) names what it admits and the decision; whatever nothing admits fails the scenario.
"""

import dataclasses
import os
import re

from . import facts, lab, normal, reasons, store
from . import matrix as decided
from .translate import verb_of

STATE = decided.STATE
SHOWN = 2000
NONE = ['(none)']  # the scans of a call that ran none
MOVED = re.compile(r'^request: (\S+\.md)\b', re.M)
SHA = re.compile(r'[0-9a-f]{40}(?:[0-9a-f]{24})?')
TARGET = re.compile(r'(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|<date>)-[^/]+/[^/]+$')


def places_of(run, folder):
    """The (path, label) pairs of a variant's run.json: its temporary folder is <tmp>; the folders of its case (the
    area of its world, its working folder and HOME there, and the folder of its recordings) are <run>; the slot's copy
    of the new command and its components are the lab's; its tree <tree>, the lab <lab>; and the one test name every
    case of a world runs as is the scenario's own. A recording made before
    the worlds (no "area") has its temporary folder in the folder of its recordings."""
    fixtures = run['fixtures']
    places = [(fixtures, '<tmp>'), (os.path.realpath(fixtures), '<tmp>')]
    if 'area' in run:
        places += [(run['cwd'], '<run>'), (run['area'], '<run>'), (run['run'], '<run>')]
    else:
        places.append((os.path.dirname(fixtures), '<run>'))
    for part in ('command', 'components'):
        if run.get(part) and run[part] != os.path.join(run['lab'], part):
            places.append((run[part], f'<lab>/{part}'))
    places += [(os.path.join(run['lab'], os.path.basename(folder)), '<tree>'), (run['lab'], '<lab>')]
    if run.get('current') and run.get('function'):
        places.append((run['current'], run['function']))
    return places


class Run:
    """The recordings of one variant."""

    def __init__(self, folder, facts, shas, ports, docker=False):
        """Reads the calls. facts: exit, timeout, start and end of the run; shas: the objects of the store; ports,
        docker: the marks of the scenario (normal.py)."""
        self.folder, self.facts = folder, facts
        self.run = lab.read_json(os.path.join(folder, 'run.json'))
        calls = os.path.join(folder, 'calls')
        read = [
            lab.read_json(os.path.join(calls, name)) for name in sorted(os.listdir(calls)) if name.endswith('.json')
        ]
        self.calls = [call for call in read if call]
        self.commands = [call for call in self.calls if call['kind'] == 'command']
        self.ended = bool(self.calls) and self.calls[-1]['kind'] == 'end'
        self.normal = normal.Normal(places_of(self.run, folder), shas, facts['start'], facts['end'], ports=ports,
                                    docker=docker)  # fmt: skip

    def text(self, value):
        """A text of this run, normalized."""
        return self.normal.text(value)


class Objects:
    """The content of the two runs' objects, read once per run's normalization."""

    def __init__(self, kept, run, skipped):
        """kept: the store; skipped: the file name of the script under test, the harness's in both variants."""
        self.store, self.run, self.skipped = kept, run, skipped
        self.made = {}

    def blob(self, name):
        """The normalized text of a blob (its name when it is no text, or was too big to keep)."""
        if ('blob', name) not in self.made:
            text = name
            if not self.store.has('blob', name):
                text = self.run.text(name)
            else:
                try:
                    text = self.run.text(self.store.read('blob', name).decode('utf-8'))
                except UnicodeDecodeError:
                    pass
            self.made['blob', name] = text
        return self.made['blob', name]

    def lines(self, name):
        """The lines of a blob as they were."""
        kept = self.store.has('blob', name)
        return self.store.read('blob', name).decode('utf-8', 'replace').splitlines() if kept else []

    def tree(self, name):
        """{<path>: <mode> <text>} of a tree, the script under test left out."""
        if ('tree', name) not in self.made:
            files = self.store.get('tree', name) if self.store.has('tree', name) else {}
            self.made['tree', name] = {self.run.text(path): f'{mode} {self.blob(blob)}' for path, (mode, blob) in
                                       files.items() if os.path.basename(path) != self.skipped}  # fmt: skip
        return self.made['tree', name]

    def chain(self, tip):
        """The commits a tip reaches, in one order (title, body, files as a digest, parents), and the tip's files. A tag
        is its message and the commit it names. None for an object that is not kept."""
        if ('chain', tip) in self.made:
            return self.made['chain', tip]
        said, sha = '', tip
        while self.store.has('tag', sha):
            tag = self.store.get('tag', sha)
            said, sha = f'{said}{self.run.text(tag["message"])}', tag['object']
        if not self.store.has('commit', sha):
            self.made['chain', tip] = None
            return None
        names, order, todo = {}, [], [sha]
        while todo:
            one = todo[-1]
            if one in names or not self.store.has('commit', one):
                names.setdefault(one, 'missing')
                todo.pop()
                continue
            commit = self.store.get('commit', one)
            waiting = [parent for parent in commit['parents'] if parent not in names]
            if waiting:
                todo += waiting
                continue
            todo.pop()
            title, _, body = self.run.text(commit['message']).partition('\n')
            files = lab.digest([(path, text.encode()) for path, text in sorted(self.tree(commit['tree']).items())])
            entry = {'title': title, 'body': body.strip(), 'files': files,
                     'parents': [names[parent] for parent in commit['parents']]}  # fmt: skip
            names[one] = lab.digest([(title, files.encode()), ('parents', ' '.join(entry['parents']).encode())])
            order.append(entry)
        tree = self.tree(self.store.get('commit', sha)['tree'])
        self.made['chain', tip] = {'tag': said, 'commits': order, 'name': names[sha], 'tree': tree}
        return self.made['chain', tip]


def whole(value):
    """A value as one text, whole: what an admission judges."""
    return '\n'.join(str(entry) for entry in value) if isinstance(value, (list, tuple)) else str(value)


def shown(value):
    """A value as the results show it, cut when long."""
    text = whole(value)
    return text if len(text) <= SHOWN else f'{text[:SHOWN]}\n[... {len(text) - SHOWN} more characters]'


def still_cited(name, text):
    """Whether a text cites a name; a path of a work, <work>/<path name>, may be cited as the work and the path name."""
    parts = name.split('/') if TARGET.match(name) else [name]
    return name in text or all(part in text for part in parts)


def titles(chain):
    """The titles of a chain, the newest first."""
    return [entry['title'] for entry in reversed(chain['commits'])]


def ref_difference(old, new):
    """(what, old shown, new shown) of a ref in both runs, or None when it is the same."""
    if old is None or new is None:
        return None if old is new else ('ref', 'an object not kept' if old is None else titles(old)[:3],
                                        'an object not kept' if new is None else titles(new)[:3])  # fmt: skip
    if old['tree'] != new['tree']:
        paths = sorted({*old['tree'], *new['tree']})
        changed = [path for path in paths if old['tree'].get(path) != new['tree'].get(path)]
        lines = [[], []]
        for path in changed:
            for side, tree in enumerate((old['tree'], new['tree'])):
                lines[side].append(f'{path}: {tree.get(path, "(not there)")}')
        return 'ref', [*titles(old)[:3], *lines[0]], [*titles(new)[:3], *lines[1]]
    if old['name'] != new['name']:
        return 'history', titles(old), titles(new)
    bodies = [[f'{e["title"]}\n{e["body"]}'.strip() for e in chain['commits']] + [chain['tag']] for chain in (old, new)]
    if bodies[0] != bodies[1]:
        pairs = [(a, b) for a, b in zip(*bodies) if a != b]
        return 'message', [a for a, _ in pairs], [b for _, b in pairs]
    return None


def configuration(lines, legacy, text):
    """{<key>: [<value>...]} of a repository's configuration, the old record's keys written as the new record's. A value
    kept under both is one: the new record's."""
    pairs = [line.partition('=')[::2] for line in lines]
    section = legacy['section'] + '.'
    recorded = next((value for key, value in pairs if key == section + 'branch'), '')
    kept = {key for key, _ in pairs}
    found = {}
    for key, value in pairs:
        if key.startswith(section):
            field = legacy['keys'].get(key[len(section) :])
            if field == 'branch':
                continue
            turned = f'branch.{recorded}.{field}' if field and recorded else key
            if turned != key and turned in kept:
                continue
            key = turned
        found.setdefault(text(key), []).append(text(value))
    return found


class Judge:
    """The comparison of one scenario on one side."""

    def __init__(self, folder, entry, side, matrix, results):
        """folder: the scenario's folder of runs; entry, side: its matrix entry and its side's facts; results: the runs
        of done.json."""
        self.entry, self.side, self.matrix = entry, side, matrix
        kept = store.Store(os.path.join(folder, 'objects'))
        shas = [*kept.names('commit'), *kept.names('tag')]
        ports = bool(entry.get('ports'))
        docker = bool(entry.get('real_docker'))
        self.old, self.new = (Run(os.path.join(folder, name), results[name], shas, ports, docker)
                              for name in ('old', 'new'))  # fmt: skip
        skipped = os.path.basename(side['script'])
        self.objects = {id(run): Objects(kept, run, skipped) for run in (self.old, self.new)}
        self.skipped = skipped
        stubs = side.get('stubs', {}).get(entry['sources'][side['letter']]['suite'])
        self.stubs = re.compile(stubs) if stubs else None
        self.scanned, self.notes = {}, []
        self.legacy = self.old.run['legacy']
        self.admissions = matrix.admissions_of(entry, side['letter'])
        self.found, self.seen = [], set()
        self.heard = ''  # what the old command said in every call so far
        self.at = decided.Call()  # what is known of the call being judged

    def add(self, what, key, old, new, number, argv):
        """Keeps one difference, once: a state already said for an earlier call is not said again."""
        many = [0 if value == NONE else len(value) if isinstance(value, list) else 1 for value in (old, new)]
        old, new = whole(old), whole(new)
        if what in STATE:
            if (what, key, old, new) in self.seen:
                return
            self.seen.add((what, key, old, new))
        # An admission judges the whole values (a cut one would cut its two sides at different places); the results
        # show them cut.
        difference = {'what': what, 'key': key, 'old': old, 'new': new, 'call': number, 'argv': argv, 'many': many}
        # A state, status and close tell what earlier calls left.
        at = dataclasses.replace(self.at, said=self.heard) if what in (*STATE, 'fact', 'loss') else self.at
        for admission in self.admissions:
            if admission.admits(difference, at):
                difference.update(decision=admission.decision, why=admission.why, admission=admission.name)
                break
        difference.update(old=shown(old), new=shown(new))
        self.found.append(difference)

    def judge(self):
        """Every difference, in the order of the calls."""
        old, new = self.old.calls, self.new.calls
        for number, (one, other) in enumerate(zip(old, new), 1):
            argv = [self.old.text(word) for word in one['argv']]
            said = ' '.join([one['kind'], *argv])
            heard = self.old.text(one.get('stdout', '') + one.get('stderr', ''))
            self.heard = f'{self.heard}\n{heard}'
            self.at = decided.Call(
                said=heard, alone=heard, line=' '.join(argv[argv.index('--') + 1 :]) if '--' in argv else '',
                exits=f'{one["exit"]} -> {other["exit"]}', branches=self.branches_of(one, old[number - 2 : number - 1]),
            )  # fmt: skip
            other_said = ' '.join([other['kind'], *(self.new.text(word) for word in other['argv'])])
            if said != other_said:
                self.add('call', f'call {number}', said, other_said, number, said)
            crash = reasons.crashed(self.new.text(other.get('stdout', '') + other.get('stderr', '')))
            if crash:
                self.add('crash', f'call {number}', '', crash, number, said)
            if said == other_said and not self.passed_over(said, number):
                self.refusals(one, other, number, said)
                self.exits(one, other, number, said)
                self.outputs(one, other, number, said)
            self.states(one['state'], other['state'], number, said)
        if len(old) != len(new):
            rest = [' '.join([call['kind'], *call['argv']]) for call in (old if len(old) > len(new) else new)]
            rest = rest[min(len(old), len(new)) :]
            self.add('call', 'the calls after', rest if len(old) > len(new) else [],
                     rest if len(new) > len(old) else [],
                     min(len(old), len(new)) + 1, '')  # fmt: skip
        if self.old.ended != self.new.ended:
            self.add('call', 'the last record', self.old.ended, self.new.ended, len(new), '')
        return self.found

    def branches_of(self, call, before):
        """The branches the paths of the work a call names were on after the call before it ([] for the first one), in
        the old run."""
        work = call['argv'][1:2]
        heads = [entry.get('head', '') for one in before for path, entry in one['state']['repositories'].items()
                 if work and work[0] in path.split('/')]  # fmt: skip
        return frozenset(self.old.text(head.removeprefix('ref: refs/heads/')) for head in heads
                         if head.startswith('ref: refs/heads/'))  # fmt: skip

    def passed_over(self, said, number):
        """Whether the entry leaves a call of its suite out (a command of a later step); it is said, never hidden."""
        for skip in self.entry.get('skip', ()):
            if re.search(skip['call'], said):
                self.found.append({'what': 'skipped', 'key': f'call {number}', 'old': '', 'new': '', 'call': number,
                                   'argv': said, 'decision': skip['decision'], 'why': skip['why']})  # fmt: skip
                return True
        return False

    def refusals(self, one, other, number, said):
        """Whether the command of a run was executed, and why a call was refused, in each variant (reasons.py)."""
        rule, words = self.matrix.message_rule(one, self.entry), one['argv']
        old, new = self.matrix.renamed([run.text(call['stdout'] + call['stderr'])
                                        for run, call in ((self.old, one), (self.new, other))])  # fmt: skip
        run = one['kind'] == 'command' and words[:1] == ['run'] and not {'--help', '-h'} & {*words[1:2]}
        if run:
            ran = [reasons.executed(text, call['exit']) for text, call in ((old, one), (new, other))]
            sides = ['executed' if executed else 'refused' for executed in ran]
            self.at = dataclasses.replace(self.at, ran=' -> '.join(sides))
            if sides[0] != sides[1]:
                self.add('ran', f'call {number}', *sides, number, said)
        if rule is None or old == new or not other['exit'] or run and sides[1] == 'executed':
            return
        if one['kind'] == 'command' and not reasons.SAID.search(new):
            self.add('silent', f'call {number}', old, new, number, said)
        if not one['exit'] or run and reasons.JUDGED.search(old):
            return
        if reasons.losses(old) is not None:
            for key, line, now in reasons.losses_gone(old, new):
                self.add('loss', f'call {number}: {key}', line, now, number, said)
        elif gone := reasons.reasons_gone(old, new):
            self.add('reason', f'call {number}', *gone, number, said)

    def exits(self, one, other, number, said):
        """The exit codes of a call."""
        if one['exit'] != other['exit']:
            self.add('exit', f'call {number}', one['exit'], other['exit'], number, said)

    def outputs(self, one, other, number, said):
        """The outputs of a call: the same text, or, where the text is the component's, the names it must still cite."""
        old = [self.old.text(one[name]) for name in ('stdout', 'stderr')]
        new = [self.new.text(other[name]) for name in ('stdout', 'stderr')]
        if old == new:
            return
        rule = self.matrix.message_rule(one, self.entry)
        same = [self.matrix.renamed(old), self.matrix.renamed(new)]
        if same[0] == same[1]:
            self.found.append({
                'what': 'text', 'key': f'call {number}', 'old': shown(old), 'new': shown(new), 'call': number,
                'argv': said, 'decision': self.matrix.rename['decision'], 'why': self.matrix.rename['why'],
            })  # fmt: skip
        elif rule is None and (lines := self.component_lines(same)):
            self.found.append({
                'what': 'text', 'key': f'call {number}', 'old': shown('\n'.join(old)), 'new': shown('\n'.join(new)),
                'call': number, 'argv': said, **lines,
            })  # fmt: skip
        elif rule is None:
            for name, before, after in zip(('stdout', 'stderr'), *same):
                if before != after:
                    self.add('text', f'{name} of call {number}', before, after, number, said)
        else:
            cited = self.names(one, '\n'.join(same[0]))
            missing = sorted(name for name in cited if not still_cited(name, '\n'.join(same[1])))
            if missing:
                self.add('names', f'call {number}', missing, '\n'.join(same[1]), number, said)
            self.moved(one, *map('\n'.join, same), number, said)
            self.facts(one, *map('\n'.join, same), number, said)
            self.found.append({
                'what': 'text', 'key': f'call {number}', 'old': shown('\n'.join(old)), 'new': shown('\n'.join(new)),
                'call': number, 'argv': said, **rule,
            })  # fmt: skip

    def moved(self, call, old, new, number, said):
        """The files of the requests the old command named after a move, each named by such a line of the new one. What
        is kept of the new text: its lines about those requests."""
        lost = sorted({*MOVED.findall(old)} - {*MOVED.findall(new)}) if call['kind'] == 'command' else []
        if lost:
            named = [f'request:{os.path.basename(path)[: -len(".md")]}' for path in lost]
            now = [line for line in new.splitlines()
                   if line.startswith('request: ') or {*named} & {*re.findall(r'request:[\w-]+', line)}]  # fmt: skip
            self.add('request', f'call {number}', lost, now or NONE, number, said)

    def facts(self, call, old, new, number, said):
        """What the text of a component's command must still say: of status, the facts of each path; of run, what the
        program it ran printed."""
        words = call['argv'][: call['argv'].index('--')] if '--' in call['argv'] else call['argv']
        if call['kind'] != 'command' or not words or {'--help', '-h'} & {*words[1:]}:
            return
        if words[0] == 'status' and call['exit'] == 0:
            for key, before, after in facts.status_differences(old, new):
                self.add('fact', f'call {number}: {key}', before, after, number, said)
        elif words[0] == 'run':
            lost = facts.lost_lines(old, new)
            if lost:
                self.add('printed', f'call {number}', lost, new, number, said)

    def component_lines(self, texts):
        """{decision, why} when the texts of both runs differ only in lines of the component; None otherwise."""
        (old, before), (new, after) = (self.matrix.without_lines(both) for both in texts)
        return (before or after) if old == new else None

    def names(self, call, text):
        """The names an output cites: of the words of its line (what follows -- is a command of the scenario's; of an
        index line, its item alone; of a step line, not start, done or range; a number names nothing), and of the work
        branches of the fixture."""
        words = call['argv'][: call['argv'].index('--')] if '--' in call['argv'] else call['argv']
        words = words[1:3] if words[:1] == ['index'] else words[1:] if words[:1] == ['step'] else words
        if call['kind'] == 'git':
            words = [verb_of(words)]
        known = {self.old.text(word) for word in words[1:] if word and not word.startswith('-') and not word.isdigit()}
        for repository in call['state']['repositories'].values():
            for ref in repository['refs']:
                if ref.startswith('refs/heads/') and '/' in ref[len('refs/heads/') :]:
                    known.add(self.old.text(ref[len('refs/heads/') :]))
        return {name for name in known
                if re.search(rf'(?<![A-Za-z0-9_-]){re.escape(name)}(?![A-Za-z0-9_-])', text)}  # fmt: skip

    def states(self, old, new, number, said):
        """The states after a call."""
        old_files = self.files(self.old, old['files'])
        new_files = self.files(self.new, new['files'])
        self.scans_of(old['files'], new['files'], number, said)
        self.mappings('file', '', old_files, new_files, number, said)
        before = {self.old.text(f'<tmp>/{path}')[6:]: entry for path, entry in old['repositories'].items()}
        after = {self.new.text(f'<tmp>/{path}')[6:]: entry for path, entry in new['repositories'].items()}
        for path in sorted({*before, *after}):
            if path not in before or path not in after:
                self.add('repository', path, 'there' if path in before else 'not there',
                         'there' if path in after else 'not there', number, said)  # fmt: skip
            else:
                self.repository(path, before[path], after[path], number, said)

    def files(self, run, files):
        """{<path>: <content>} of the files of a folder, the script under test left out."""
        objects = self.objects[id(run)]
        return {run.text(f'<tmp>/{path}')[6:]: objects.blob(name) for path, name in files.items()
                if os.path.basename(path) != self.skipped
                and not (self.stubs and self.stubs.search(path)) and not self.is_scan_log(path)}  # fmt: skip

    def is_scan_log(self, path):
        """Whether a file outside every repository is the log of a stand-in of the secret scan."""
        return bool(self.matrix.scans and self.matrix.scans[0].search(path))

    def scans_of(self, old, new, number, said):
        """The secret scans one call ran in each variant: what each log holds more than after the call before. A tip
        the new command scanned more than once in the call is a note, never a difference."""
        ran = []
        for run, files in ((self.old, old), (self.new, new)):
            found, tips = {}, {}
            for path, name in files.items():
                if not self.is_scan_log(path):
                    continue
                key = run.text(f'<tmp>/{path}')[6:]
                lines = [line for line in self.objects[id(run)].lines(name) if self.matrix.scans[1].search(line)]
                before, self.scanned[id(run), key] = self.scanned.get((id(run), key), []), lines
                fresh = lines[len(before) :] if lines[: len(before)] == before else lines
                if fresh:
                    found[key] = [run.text(line) for line in fresh]
                for line in fresh:
                    words = line.split()
                    if len(words) > 1 and SHA.fullmatch(words[1]):
                        tips[words[1]] = tips.get(words[1], 0) + 1
            if run is self.new:
                self.notes += [f'call {number} scanned {many} times what {tip[:7]} sends ({said})'
                               for tip, many in tips.items() if many > 1]  # fmt: skip
            ran.append(found)
        for key in sorted({*ran[0], *ran[1]}):
            lines = [found.get(key, NONE) for found in ran]
            if lines[0] != lines[1]:
                self.add('scan', f':{key}', *lines, number, said)

    def mappings(self, what, place, old, new, number, said):
        """The keys two mappings do not share, or share with another value."""
        for key in sorted({*old, *new}):
            if old.get(key) != new.get(key):
                gone = '(not there)'
                self.add(what, f'{place}:{key}', old.get(key, gone), new.get(key, gone), number, said)

    def repository(self, path, old, new, number, said):
        """One repository in both runs."""
        if old.get('broken') or new.get('broken'):
            if old.get('broken') != new.get('broken'):
                self.add('repository', path, 'broken' if old.get('broken') else 'read',
                         'broken' if new.get('broken') else 'read', number, said)  # fmt: skip
            return
        heads = [run.text(entry['head']) for run, entry in ((self.old, old), (self.new, new))]
        if heads[0] != heads[1]:
            self.add('head', path, *heads, number, said)
        self.refs(path, old['refs'], new['refs'], number, said)
        self.mappings('config', path, configuration(old['config'], self.legacy, self.old.text),
                      configuration(new['config'], self.legacy, self.new.text), number, said)  # fmt: skip
        if sorted(old['hooks']) != sorted(new['hooks']):
            self.add('hooks', path, sorted(old['hooks']), sorted(new['hooks']), number, said)
        for name in sorted({*old['hooks']} & {*new['hooks']}):
            texts = [self.objects[id(run)].blob(entry['hooks'][name]) for run, entry in
                     ((self.old, old), (self.new, new))]  # fmt: skip
            if texts[0] != texts[1]:
                self.add('hook text', f'{path}:{name}', *texts, number, said)
        status = [[run.text(line) for line in entry['status'] if os.path.basename(line) != self.skipped]
                  for run, entry in ((self.old, old), (self.new, new))]  # fmt: skip
        if status[0] != status[1]:
            self.add('status', path, *status, number, said)
        if 'files' in old and 'files' in new:
            self.mappings('file', path, self.files(self.old, old['files']), self.files(self.new, new['files']),
                          number, said)  # fmt: skip

    def refs(self, path, old, new, number, said):
        """The refs of a repository in both runs."""
        before = {self.old.text(ref): sha for ref, sha in old.items()}
        after = {self.new.text(ref): sha for ref, sha in new.items()}
        for ref in sorted({*before, *after}):
            if ref not in before or ref not in after:
                chains = [objects.chain(refs[ref]) if ref in refs else None for objects, refs in
                          ((self.objects[id(self.old)], before), (self.objects[id(self.new)], after))]  # fmt: skip
                sides = [titles(chain)[:3] if chain else '(not there)' for chain in chains]
                self.add('ref', f'{path}:{ref}', *sides, number, said)
                continue
            found = ref_difference(self.objects[id(self.old)].chain(before[ref]),
                                   self.objects[id(self.new)].chain(after[ref]))  # fmt: skip
            if found:
                self.add(found[0], f'{path}:{ref}', found[1], found[2], number, said)

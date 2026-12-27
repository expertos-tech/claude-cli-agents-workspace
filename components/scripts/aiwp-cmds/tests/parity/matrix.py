"""The scenarios of the parity (matrix.json): what each one proves, where it comes from, and which decision admits
which difference. Checked before anything runs, and against the plan it was made from.

matrix.json:
  base        the commit whose suites the scenarios name: the --base of the runs, where the tests of the matrix read
              the suites
  sides       per side: script (the script under test), programs (the paths taken from the base commit), suites (the
              paths of the suites, taken from the same base commit, so a suite runs with the command it was written
              for), profile (its name, which the files of its new scenarios start
              with: <profile>.sh, <profile>-<part>.sh), noted (helpers of a suite that run git out of reach),
              replaced ({<suite>: [[<text>, <new text>]...]}), stubs ({<suite>: <regular expression>}: the files of a
              suite's own stand-ins of the outside, made anew by each run, which are not compared), worlds ({<suite>:
              [<function>...]}: the builders of a suite, whose repositories are built once per slot and key and brought
              back by git for every later case, world.py)
  scans       {file, line}, regular expressions: the logs of the suites' stand-ins of the secret scan, outside every
              repository, and the lines of a scan in them; what is compared is the scans each call ran
  rename      the names of the command in a text: pattern, with, decision, why
  lines       [{pattern, decision, why}]: whole lines of the component inside the text of another program
  messages    {<command, or it and its first argument>: {decision, why}}: the calls whose text is the component's,
              compared by the names it cites, status also by the facts of each path, run by what the program it ran
              printed (facts.py)
  no_longer_refused
              [{why_refused, lines: [...]}]: the closed list of the command lines (what follows the "--" of a run) that
              the old command refused and the new one executes, each with the one reason, a regular expression, it was
              refused for
  admissions  {<name>: {what: [...], key, call, old, new, keeps, said, ran, exits (regular expressions), as_many,
              no_longer_refused, of_the_work, side, decision, why}}; keeps: what both sides of the difference must still
              hold, the same way; said: what the old command must have said, in that call (for a state, a fact of status
              or a loss of close, in that call or one before), so a refusal that is gone is admitted only when it is the
              one the decision is about; ran: in a call of run, whether each side executed the command, as "refused ->
              executed"; exits: the exit codes of the call, as "0 -> 0"; as_many: true, only where the new side has at
              least as many lines as the old one (the scans of a call); no_longer_refused: true, only a call of run
              whose line is in that list, refused for its reason and no other; of_the_work: true, only a ref of a branch
              the work the call names was on before it. An admission of a state (a ref, a file...) has new or keeps,
              unless its old is "(not there)": what the old side had is never just gone. A crash and a failure with no
              reason said are admitted by none
  always      the admissions every scenario has; by_decision: those of the scenarios whose rows cite a decision
  scenarios   {S-<nnn>: {title, sources: {<side>: {suite, function, new}}, rows, decisions, compares, admits (names,
              or admissions of its own), messages, skip ([{call, decision, why}]: a call whose exit and output are
              not compared), changes ([{side, old, new, decision, why}]: lines of the function of a suite of today,
              replaced in both runs: what the new command cannot do as the scenario writes it, or what would act
              outside the fixture now that it runs; a function of groups/ is defined again, changed, after its suite;
              parity_flow_owner gives the new command the facade's place of aiwp-flow.sh, owner.py), mirror, ports,
              real_docker}}
  left_out    {S-<nnn>: {why, rows}}: every other scenario of the plan, why it is not in the run list ("<group>: ...", a
              step that brings its command, or "calls no command") and its rows
  elsewhere   {I-<nnn>: <why>}: the rows no scenario of the run list proves, with what does
"""

import dataclasses
import json
import os
import re

from . import lab, suite

# A decision of the plan by its name, or one of the owner's by its day.
DECISION = re.compile(r'(?:D|BR|O|G)-\d+|Gap \d|um-comando|scripts|owner \d{4}-\d{2}-\d{2}')
# What tells of the state a call left.
STATE = ('repository', 'head', 'ref', 'history', 'message', 'config', 'hooks', 'hook text', 'status', 'file')
NOTHING = r'^\(not there\)$'
WIDE = ('exit', 'ref', 'call', 'fact', 'printed', 'ran', 'loss', 'reason', 'request')
NEVER = ('crash', 'silent')
# The fields of an admission: one written wrong would be a condition nobody checks.
FIELDS = frozenset(('what key call old new keeps said ran exits as_many no_longer_refused of_the_work side decision '
                    'why').split())  # fmt: skip
# What a run that refused its line says, with the one reason of the refusal.
REFUSED = re.compile(r'refused: nothing was run:\n  ([^\n]+)\n?')
BRANCH = re.compile(r':refs/(?:heads|remotes/[^/]+)/(.+)$')


class Wrong(Exception):
    """A matrix that cannot be used, with every reason found."""


@dataclasses.dataclass(frozen=True)
class Call:
    """What an admission may ask of the call a difference is of, beside the difference itself. said: what the old
    command said, in every call so far for what tells of the calls before (compare.py), else in this one; alone: what it
    said in this one; line: the command line of a run; ran: whether each side executed it, "refused -> executed";
    exits: the exit codes, "0 -> 0"; branches: those the work the call names was on before it."""

    said: str = ''
    alone: str = ''
    line: str = ''
    ran: str = ''
    exits: str = ''
    branches: frozenset = frozenset()


NO_CALL = Call()


class Admission:
    """What one decision admits."""

    def __init__(self, name, facts, lines=()):
        """Reads an entry; raises ValueError for one that admits too much or names no decision. lines: the matrix's
        no_longer_refused, as [(<reason>, {<line>...})]."""
        self.name, self.what = name, facts['what']
        self.decision, self.why, self.side = facts['decision'], facts['why'], facts.get('side')
        self.tests = {
            field: re.compile(facts[field], re.S) for field in ('key', 'call', 'old', 'new') if field in facts
        }
        self.keeps = re.compile(facts['keeps']) if 'keeps' in facts else None
        self.said = re.compile(facts['said'], re.M) if 'said' in facts else None
        self.ran = re.compile(facts['ran']) if 'ran' in facts else None
        self.exits = re.compile(facts['exits']) if 'exits' in facts else None
        self.as_many, self.of_the_work = facts.get('as_many', False), facts.get('of_the_work', False)
        self.lines = lines if facts.get('no_longer_refused') else None
        if not DECISION.fullmatch(self.decision):
            raise ValueError(f'{name}: no decision: {self.decision}')
        told = {'new', 'keeps'} & {*facts} or facts.get('old') == NOTHING
        if any(what in STATE for what in self.what) and not told:
            raise ValueError(f'{name}: a state admitted with no word of what the new side holds')
        if {*facts} - FIELDS:
            raise ValueError(f'{name}: no such field: {", ".join(sorted({*facts} - FIELDS))}')
        if any(what in NEVER for what in self.what):
            raise ValueError(f'{name}: a crash and a failure with no reason are never admitted')
        if any(what in WIDE for what in self.what) and not self.tests and self.lines is None:
            raise ValueError(f'{name}: {", ".join(WIDE)}: each admitted only where a pattern says')

    def admits_call(self, call, key):
        """Whether it admits a difference of this key in a call: what the old command said, which side executed the
        line of a run, the exit codes, the closed list of the lines and the branches of the work."""
        for test, text in ((self.said, call.said), (self.ran, call.ran), (self.exits, call.exits)):
            if test and not test.search(text):
                return False
        if self.lines is not None:
            why = REFUSED.fullmatch(call.alone)
            if not why or not any(call.line in lines and reason.fullmatch(why[1]) for reason, lines in self.lines):
                return False
        branch = BRANCH.search(key)
        return not self.of_the_work or bool(branch) and branch[1] in call.branches

    def admits(self, difference, call=NO_CALL):
        """Whether it admits a difference of a call: its kind and every pattern it has. difference: "many", how many
        lines each side has."""
        if not self.admits_call(call, str(difference['key'])):
            return False
        if self.as_many and difference['many'][1] < difference['many'][0]:
            return False
        fields = {**difference, 'call': difference['argv']}
        if self.keeps and self.keeps.findall(str(fields['old'])) != self.keeps.findall(str(fields['new'])):
            return False
        return difference['what'] in self.what and all(
            test.search(str(fields[field])) for field, test in self.tests.items()
        )


class Matrix:
    """matrix.json, read and checked."""

    def __init__(self, data):
        """Raises Wrong for a matrix that names what it does not have."""
        self.data = data
        self.sides = {letter: {**facts, 'letter': letter} for letter, facts in data['sides'].items()}
        self.entries, self.left_out = data['scenarios'], data['left_out']
        scans = data.get('scans')
        self.scans = (re.compile(scans['file']), re.compile(scans['line'])) if scans else None
        self.elsewhere, self.rename = data['elsewhere'], data['rename']
        self.renames = re.compile(self.rename['pattern'])
        self.lines = [(re.compile(line['pattern'], re.M), line) for line in data.get('lines', ())]
        self.bank, self.lines_run, problems = {}, [], []
        for entry in data.get('no_longer_refused', ()):
            try:
                self.lines_run.append((re.compile(entry['why_refused']), frozenset(entry['lines'])))
            except (KeyError, re.error) as error:
                problems.append(f'no_longer_refused: {error}')
        for name, facts in data['admissions'].items():
            try:
                self.bank[name] = Admission(name, facts, self.lines_run)
            except (KeyError, ValueError, re.error) as error:
                problems.append(f'admission {name}: {error}')
        for name in [*data['always'], *(name for names in data['by_decision'].values() for name in names)]:
            if name not in self.bank:
                problems.append(f'no admission {name}')
        problems += [said for letter, facts in self.sides.items() for said in worlds_wrong(letter, facts)]
        problems = problems or [said for name, entry in self.entries.items() for said in self.wrong(name, entry)]
        if problems:
            raise Wrong('\n'.join(problems))

    def wrong(self, name, entry):
        """The problems of one scenario."""
        found = []
        try:
            self.admissions_of(entry, None)
            for skip in entry.get('skip', ()):
                re.compile(skip['call'])
                if not skip['decision'] or not skip['why']:
                    raise ValueError('a call skipped with no decision')
            for change in entry.get('changes', ()):
                self.change(entry, change)
        except (KeyError, ValueError, re.error) as error:
            found.append(f'{name}: {error}')
        if not entry['sources'] or any(letter not in self.sides for letter in entry['sources']):
            found.append(f'{name}: no side')
        if name in self.left_out:
            found.append(f'{name}: in the run list and left out of it')
        return found

    def left_groups(self):
        """{<group>: how many scenarios are left out for it}: the group is what stands before the ":" of the why, a step
        or "calls no command"."""
        found = {}
        for left in self.left_out.values():
            group = left['why'].partition(':')[0]
            found[group] = found.get(group, 0) + 1
        return dict(sorted(found.items()))

    @staticmethod
    def change(entry, change):
        """Raises ValueError for a change of a scenario's lines that says too little, or of a scenario of our own."""
        if not DECISION.fullmatch(change['decision']) or not change['why'] or not change['old']:
            raise ValueError('lines changed with no decision, no reason or nothing to change')
        source = entry['sources'].get(change['side'])
        if not source or source.get('new'):
            raise ValueError('lines changed that are no suite of today: change the new scenario itself')

    def admissions_of(self, entry, letter):
        """The admissions of a scenario on a side (None: of any side): those every one has, those of its decisions, then
        its own, so a difference is said with the decision it always has."""
        names = list(self.data['always'])
        for decision in entry.get('decisions', ()):
            names += self.data['by_decision'].get(decision, ())
        found = [self.bank[name] for name in dict.fromkeys(names)]
        found += [self.bank[given] if isinstance(given, str) else Admission('its own', given, self.lines_run)
                  for given in entry.get('admits', ())]  # fmt: skip
        return [one for one in found if letter is None or one.side in (None, letter)]

    def message_rule(self, call, entry):
        """{decision, why} when the text of a call is the component's; None when its text must be the same."""
        words = ['git'] if call['kind'] == 'git' else call['argv'] or ['--help']
        word = '--help' if words[0] in ('-h', 'help') else words[0]
        rules = {**self.data['messages'], **entry.get('messages', {})}
        return rules.get(' '.join(words[:2])) or rules.get(word)

    def renamed(self, texts):
        """Texts with the names of the command written one way."""
        return [self.renames.sub(self.rename['with'], text) for text in texts]

    def without_lines(self, texts):
        """(texts without the component's lines, {decision, why} of the first kind of line found, or None)."""
        found = None
        for pattern, line in self.lines:
            if found is None and any(pattern.search(text) for text in texts):
                found = {'decision': line['decision'], 'why': line['why']}
            texts = [pattern.sub('', text) for text in texts]
        return texts, found


def worlds_wrong(letter, facts):
    """The problems of the worlds of a side: {<one of its suites>: [<function name>...]}."""
    worlds = facts.get('worlds', {})
    if not isinstance(worlds, dict):
        return [f'side {letter}: worlds is not an object']
    found = []
    for path, names in worlds.items():
        if path not in facts['suites'] and not any(path.startswith(f'{suite}/') for suite in facts['suites']):
            found.append(f'side {letter}: worlds names {path}, not one of its suites')
        if not isinstance(names, list) or not all(isinstance(n, str) and re.fullmatch(r'[a-z_][a-z0-9_]*', n)
                                                  for n in names):  # fmt: skip
            found.append(f'side {letter}: the worlds of {path} are not a list of function names')
    return found


def missing_builders(matrix, repository, base):
    """[<reason>] of the builders of the matrix (sides.worlds) that their suite does not define at the commit base."""
    found = []
    for letter, facts in sorted(matrix.sides.items()):
        for path, names in sorted(facts.get('worlds', {}).items()):
            text = suite_text(repository, base, path)
            found += [f'side {letter}: {name}, a builder of {path}, is not defined there at {base[:12]}'
                      for name in names if not suite.defines(text, name)]  # fmt: skip
    return found


def load(path):
    """The matrix of a file."""
    with open(path, encoding='utf-8') as handle:
        return Matrix(json.load(handle))


def scenario_text(folder, name):
    """The text of the new scenarios of a side: <name>.sh, whose helpers the others use, then every <name>-<part>.sh."""
    files = [f'{name}.sh', *sorted(file for file in (os.listdir(folder) if os.path.isdir(folder) else ())
                                   if file.startswith(f'{name}-') and file.endswith('.sh'))]  # fmt: skip
    return '\n'.join(lab.read(path).decode('utf-8') for path in (os.path.join(folder, file) for file in files)
                     if os.path.isfile(path))  # fmt: skip


def suite_files(repository, base, path):
    """(the text of a suite, the text of the shell files of the folder groups/ beside it, which it sources at its run),
    both as the commit base holds them; the suite None when the base has no such file."""
    groups = f'{os.path.dirname(path)}/groups' if os.path.dirname(path) else 'groups'
    names = [name for name in lab.listed(repository, base, groups) if name.endswith('.sh')]
    texts = [lab.shown(repository, base, f'{groups}/{name}') for name in names]
    return lab.shown(repository, base, path), '\n'.join(text for text in texts if text is not None)


def suite_text(repository, base, path):
    """The text of a suite and of the shell files of the folder groups/ beside it, at the commit base."""
    text, groups = suite_files(repository, base, path)
    return '\n'.join(part for part in (text, groups) if part)


def missing_functions(matrix, repository, scenarios, base):
    """{(S-<nnn>, side): <reason>} of the scenarios whose function is nowhere: in its suite as the commit base holds it,
    the one the old command runs with, or, for a new one, in the files of the new scenarios."""
    texts, found = {}, {}
    for name, entry in matrix.entries.items():
        for letter, source in entry['sources'].items():
            new = source.get('new')
            place = letter if new else source['suite']
            if place not in texts:
                texts[place] = (scenario_text(scenarios, matrix.sides[letter]['profile']) if new
                                else suite_text(repository, base, source['suite']))  # fmt: skip
            if not suite.defines(texts[place], source['function']):
                where = 'the files of the new scenarios' if new else f'{source["suite"]} at {base[:12]}'
                found[name, letter] = f'{source["function"]} is not in {where}'
    return found


def plan_rows(text):
    """{I-<nnn>: (step, [S-<nnn>...])} of the plan's table of destinations: | row | destination | step | scenarios |
    decision |."""
    rows = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip('|').split(' | ')]
        if len(cells) == 5 and re.fullmatch(r'I-\d+', cells[0]) and re.fullmatch(r'step\d', cells[2]):
            rows[cells[0]] = (cells[2], re.findall(r'S-\d+', cells[3]))
    return rows


def coverage(matrix, rows):
    """The problems of a matrix against the plan's rows, those of every step: a scenario it neither holds nor leaves
    out, a row a scenario claims that is not the plan's, a scenario that claims none while the plan gives it one, a row
    that nothing proves and nobody explains, and an explanation of a row the plan does not have."""
    problems, given = [], {name for _, names in rows.values() for name in names}
    for name, entry in [*matrix.entries.items(), *matrix.left_out.items()]:
        problems += [f'{name}: the plan does not give it {row}' for row in entry['rows']
                     if name not in rows.get(row, ('', ()))[1]]  # fmt: skip
        if not entry['rows'] and name in given:
            problems.append(f'{name}: it claims no row, and the plan gives it one')
    proven = {row for entry in matrix.entries.values() for row in entry['rows']}
    known = {*matrix.entries, *matrix.left_out}
    if not rows:
        problems.append('the plan has no row')
    for row, (_at, names) in rows.items():
        problems += [f'{row}: the matrix does not know {name}' for name in names if name not in known]
        if row not in proven and not matrix.elsewhere.get(row):
            problems.append(f'{row}: no scenario proves it and nothing says what does')
    problems += [f'{row}: elsewhere explains a row the plan does not have' for row in matrix.elsewhere
                 if row not in rows]  # fmt: skip
    return problems

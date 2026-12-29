"""The instructions of a request that contradict a rule of the workspace (flows/rules.json), by the words they use.

A sentence with a negation before the match says the rule itself, and is no contradiction; nor is one the person kept on
purpose, quoted in a line of authorization of the request.

Example:
    find("Run all the tests at the end.", rules)  # [("Run all the tests at the end.", <the rule>)]
"""

import json
import os
import re

from .config import any_of, section

RULES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'flows', 'rules.json')
# negations: "no" is left out, in Portuguese it is "in the" ("no final, roda...")
LISTS = section('contradictions')
HEADING = re.compile(r'^(?P<marks>#+)\s+(?P<title>.*)')
START = re.compile(r'^\s*(?:[-+*]\s|\d+\.\s|\||\*\*|```)')
COMMAND = re.compile(r'^\s*/[a-z][a-z-]+(\s|$)')
AUTHORIZED = re.compile(r'^\s*(?:- Authorized by the person:|\*\*Authorized:\*\*)(?P<text>.*)$', re.MULTILINE)


def load(path=RULES):
    """The rules: [{id, rule, pattern}]."""
    with open(path, encoding='utf-8') as file:
        return json.load(file)['rules']


def blocks(text):
    """The blocks of a Markdown text, each in one line: a sentence often goes on in the next line of the file. What a
    step or the execution left on record tells what happened: it is no instruction."""
    block, record = [], False
    for line in [*text.splitlines(), '']:
        heading = HEADING.match(line)
        if heading and len(heading['marks']) <= 2:
            record = bool(any_of(LISTS['sectionsOfRecord'], after=r'\b').match(heading['title']))
        command = COMMAND.match(line) and (not block or block[-1].rstrip().endswith(':'))
        if block and (not line.strip() or heading or START.match(line) or command or HEADING.match(block[0])):
            yield ' '.join(' '.join(block).split())
            block = []
        if line.strip() and not record:
            block.append(line)


def sentences(text):
    """The sentences of a Markdown text, with no mark of a list or of bold."""
    for block in blocks(text):
        for sentence in re.split(r'(?<=[.;!?])\s+', re.sub(r'^\s*(?:[-+]|\d+\.)\s+|\*\*', '', block)):
            if sentence.strip():
                yield sentence.strip()


def denied(before):
    """Whether a negation right before a match turns it into the rule itself."""
    negation = any_of(LISTS['negations'], before=r'\b', after=r'\b', flags=re.IGNORECASE)
    return bool(negation.search(before[-LISTS['negationReach'] :]))


def find(text, rules):
    """The contradictions not authorized: [(sentence, rule)]."""
    allowed = ' '.join(' '.join(match['text'].split()) for match in AUTHORIZED.finditer(text))
    found = []
    for sentence in sentences(AUTHORIZED.sub('', text)):
        if ' '.join(sentence.split()).rstrip('.;!?') in allowed:
            continue
        for rule in rules:
            match = re.search(rule['pattern'], sentence, re.IGNORECASE) if rule.get('pattern') else None
            if match and not denied(sentence[: match.start()]):
                found.append((sentence, rule['rule']))
    return found


def named(found):
    """Each contradiction as a line for the person."""
    return [f'"{sentence}" — {rule}' for sentence, rule in found]

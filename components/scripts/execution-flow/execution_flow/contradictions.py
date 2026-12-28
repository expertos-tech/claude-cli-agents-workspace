"""The instructions of a request that contradict a rule of the workspace (flows/rules.json), by the words they use.

A sentence with a negation before the match says the rule itself, and is no contradiction; nor is one the person kept on
purpose, quoted in a line of authorization of the request.

Example:
    find("Run all the tests at the end.", rules)  # [("Run all the tests at the end.", <the rule>)]
"""

import json
import os
import re

RULES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'flows', 'rules.json')
# "no" is left out: in Portuguese it is "in the" ("no final, roda...").
NEGATION = re.compile(r"\b(never|not|don't|nunca|n[aã]o|jamais)\b", re.IGNORECASE)
AUTHORIZED = re.compile(r'^\s*(?:- Authorized by the person:|\*\*Authorized:\*\*)(?P<text>.*)$', re.MULTILINE)


def load(path=RULES):
    """The rules: [{id, rule, pattern}]."""
    with open(path, encoding='utf-8') as file:
        return json.load(file)['rules']


def sentences(text):
    """The sentences of a Markdown text, with no mark of a list or of bold."""
    for line in text.splitlines():
        for sentence in re.split(r'(?<=[.;!?])\s+', re.sub(r'^\s*(?:[-+]|\d+\.)\s+|\*\*', '', line)):
            if sentence.strip():
                yield sentence.strip()


def find(text, rules):
    """The contradictions not authorized: [(sentence, rule)]."""
    allowed = ' '.join(' '.join(match['text'].split()) for match in AUTHORIZED.finditer(text))
    found = []
    for sentence in sentences(AUTHORIZED.sub('', text)):
        if ' '.join(sentence.split()).rstrip('.;!?') in allowed:
            continue
        for rule in rules:
            match = re.search(rule['pattern'], sentence, re.IGNORECASE) if rule.get('pattern') else None
            if match and not NEGATION.search(sentence[: match.start()]):
                found.append((sentence, rule['rule']))
    return found

"""The regular expressions that find what a line names: options, file names, quoted titles, code spans, negations,
step numbers; and the punctuation stripped from a word before two texts are compared.

OPTION finds a long option (--dry-run); FILE_TOKEN a file name with an extension the tool reads (docs/deploy.md);
QUOTED a quoted title ("Rollback"); CODE_SPAN a Markdown code span; NEGATION a word that negates (never, not, no...);
STEPS a step citation (step 2, steps 3 and 4); PUNCT the characters word_changes strips around a word.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.patterns import FILE_TOKEN, OPTION
    line = 'Run bin/deploy.sh --dry-run first, as docs/deploy.md says.'
    print(OPTION.findall(line), FILE_TOKEN.findall(line))   # ['--dry-run'] ['bin/deploy.sh', 'docs/deploy.md']
"""

import re

OPTION = re.compile(r'(?<![\w-])--[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
FILE_TOKEN = re.compile(r'[\w./-]+\.(?:md|sh|py|json|ya?ml|toml|go|ts|js)(?![\w-])')
QUOTED = re.compile(r'"([^"\n]{1,80})"')
CODE_SPAN = re.compile(r'`([^`\n]{3,80})`')
NEGATION = re.compile(
    r"\b(never|not|no|nothing|none|cannot|can't|don't|doesn't|without|refuse[sd]?|forbid(?:s|den)?)\b", re.IGNORECASE
)
STEPS = re.compile(r'\bsteps? (\d+(?:(?:, | and | or |-)\d+)*)')
PUNCT = ',.;:()[]{}"\'`'

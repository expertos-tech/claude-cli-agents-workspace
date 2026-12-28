"""The structure of a Markdown text: its headings, the sections that hold a line, its numbered steps, the anchors.

headings() lists the ATX headings outside code fences; chain() the titles of the headings that hold a line (a level-1
heading is the document's title, not a section); section_names() and section_names_of_chain() the names a citation
may use for a heading (with and without its number); step_of() the step a line belongs to; slug() a heading's GitHub
anchor.

Alone, with the folder ./change-control/ on sys.path:

    from change_control.markdown import chain, headings, slug
    with open('/srv/acme/docs/deploy.md', encoding='utf-8') as handle:
        heads = headings(handle.read())             # [(1, 1, 'Deploy'), (3, 2, '2. Rollback'), ...]
    print(chain(heads, 5), slug('2. Rollback'))     # ['2. Rollback'] 2-rollback
"""

import re


def headings(text):
    """The ATX headings of a Markdown text outside code fences: a list of (line number, level, title)."""
    found, fence = [], None
    for number, line in enumerate((text or '').split('\n'), 1):
        mark = re.match(r'^\s*(```|~~~)', line)
        if mark:
            fence = None if fence == mark.group(1) else (fence or mark.group(1))
            continue
        if fence is None:
            m = re.match(r'^(#{1,6})\s+(.*?)\s*#*\s*$', line)
            if m:
                found.append((number, len(m.group(1)), m.group(2)))
    return found


def chain(heads, number):
    """The titles of the headings that enclose line number, outermost first; a level-1 heading is the title of the
    document, which a citation names by its file, so it is not a section."""
    stack = []
    for line, level, title in heads:
        if line > number:
            break
        stack = [h for h in stack if h[0] < level] + [(level, title)]
    return [title for level, title in stack if level > 1]


def section_names(title):
    """The names a citation may use for a heading: the title, and without its number when it is numbered."""
    m = re.match(r'^(\d+)\.\s+(.*)$', title)
    return {title, m.group(2)} if m else {title}


def step_of(lines, heads, number):
    """The step of line number: the number of its numbered heading, else of the top-level numbered item holding it."""
    for title in reversed(chain(heads, number)):
        m = re.match(r'^(\d+)\.\s', title)
        if m:
            return int(m.group(1))
    start = max([h[0] for h in heads if h[0] <= number], default=0)
    for i in range(number, start, -1):
        line = lines[i - 1] if i - 1 < len(lines) else ''
        m = re.match(r'^(\d+)\.\s', line)
        if m:
            return int(m.group(1))
        if line and not line[0].isspace() and i != number:
            return None
    return None


def slug(title):
    """The GitHub anchor of a heading title."""
    text = re.sub(r'[^\w\- ]', '', title.lower().replace('`', ''))
    return text.replace(' ', '-')


def section_names_of_chain(heads, number):
    """All the names of the headings that enclose line number."""
    names = set()
    for title in chain(heads, number):
        names |= section_names(title)
    return names

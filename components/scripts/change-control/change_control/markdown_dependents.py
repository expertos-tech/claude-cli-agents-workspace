"""The dependents of a changed Markdown file: who cites its changed sections or steps, who imports it whole.

markdown_dependents() takes one change of a Markdown file and the new tree, and returns its entry of DEPENDENTS: the
sections and steps its changed lines belong to, the sections gone, the citations of a changed section or step (by its
quoted title, its step number or its anchor), the files that import it whole with @, the files that name it with no
changed section cited, the files its changed lines cite (upstream), and the citations of a section now gone (broken).

Alone, with the folder ./change-control/ on sys.path:

    from argparse import Namespace
    from change_control.changes import read_changes
    from change_control.markdown_dependents import markdown_dependents
    label, old, new, changes = read_changes('/srv/acme', Namespace(commit=None, base=None), {})
    for change in changes:
        if change.kind == 'markdown' and change.status not in 'DA':
            entry = markdown_dependents(change, new, {}, [])
            print(change.path, entry['sections'], entry['cites'], entry['broken'])
"""

import posixpath
import re

from .markdown import chain, headings, section_names, section_names_of_chain, slug, step_of
from .mentions import excluded, history
from .patterns import FILE_TOKEN, QUOTED, STEPS
from .references import after_token, boundary, resolve, unique_suffix, windows


def markdown_dependents(change, new_tree, config, extra):
    """Who cites a changed section or step of a Markdown file, who imports it whole (@), and the other mentions."""
    path, text = change.path, change.new_text or ''
    lines, heads = text.split('\n'), headings(text)
    sections, steps = set(), set()
    for number in sorted(change.word_new):
        for title in chain(heads, number):
            sections |= section_names(title)
        step = step_of(lines, heads, number)
        if step:
            steps.add(step)
    removed = sorted({t for _, _, t in headings(change.old_text)} - {t for _, _, t in heads})
    tokens = [unique_suffix(new_tree, path)]
    if posixpath.basename(path) == 'SKILL.md' and '/' in path:
        tokens.append('/' + posixpath.basename(posixpath.dirname(path)))
    cites, broken, pointers, others = [], [], [], set()
    slugs = {slug(s): s for s in sections}
    for token in tokens:
        pattern = boundary(token)
        for other in sorted({p for p, _, _ in new_tree.grep(token)} - {path}):
            if excluded(other, config, extra):
                continue
            body, hit = new_tree.read(other) or '', False
            body_lines = body.split('\n')
            for number, window in windows(body):
                line = body_lines[number - 1]
                for match in pattern.finditer(window):
                    if match.start() > len(line):
                        continue
                    rest = after_token(window, match)
                    named = set(QUOTED.findall(rest[:120]))
                    for title in sorted(named & sections):
                        cites.append((other, number, f'"{title}"', window))
                        hit = True
                    for title in sorted(named & set(removed)):
                        if not history(other, config):
                            broken.append((other, number, f'cites the section "{title}" of {path}, now gone'))
                        hit = True
                    step = STEPS.search(rest[:60])
                    if step and steps & {int(n) for n in re.findall(r'\d+', step.group(1))}:
                        cites.append((other, number, f'step {step.group(1)}', window))
                        hit = True
                pointer = re.match(r'^@(\S+)\s*$', line)
                if pointer and resolve(new_tree, other, pointer.group(1)) == path:
                    pointers.append((other, number))
                    hit = True
                for target, anchor in re.findall(r'\]\(([^)\s#]*)#([^)\s]+)\)', line):
                    if anchor in slugs and posixpath.normpath(posixpath.join(posixpath.dirname(other), target)) == path:
                        cites.append((other, number, f'#{anchor}', line))
                        hit = True
            if not hit:
                others.add(other)
    inside = []
    for number, line in enumerate(lines, 1):
        for title in sorted(set(QUOTED.findall(line)) & sections):
            if title not in section_names_of_chain(heads, number) and number not in change.word_new:
                inside.append((path, number, f'"{title}"', line))
    unique = {}
    for item in cites + inside:
        unique.setdefault((item[0], item[1]), item)
    upstream = set()
    for number in sorted(change.word_new):
        if number > len(lines):
            continue
        for _, window in [(number, lines[number - 1] + ' ' + (lines[number].strip() if number < len(lines) else ''))]:
            for match in FILE_TOKEN.finditer(window):
                if match.start() > len(lines[number - 1]):
                    continue
                target = resolve(new_tree, path, match.group(0))
                if not target or target == path:
                    continue
                quoted = QUOTED.findall(after_token(window, match)[:120])
                titles = {t for _, _, t in headings(new_tree.read(target))} if target.endswith('.md') else set()
                named = sorted(q for q in quoted if q in titles)
                step = STEPS.search(after_token(window, match)[:60])
                what = ', '.join([f'"{q}"' for q in named] + ([f'step {step.group(1)}'] if step else []))
                upstream.add((number, target, what))
    return {
        'upstream': sorted(upstream),
        'sections': sorted(sections),
        'steps': sorted(steps),
        'removed_sections': removed,
        'cites': [unique[k] for k in sorted(unique)],
        'pointers': sorted(set(pointers)),
        'others': sorted(others - {c[0] for c in cites} - {p[0] for p in pointers}),
        'broken': broken,
    }

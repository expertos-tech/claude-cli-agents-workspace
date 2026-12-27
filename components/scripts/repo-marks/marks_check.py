"""The fingerprint of the targets of a folder (per repository: refs, symbolic refs, the git folder's files, status,
index, marked objects missing; then every other path with its kind, mode and content) and the lines that say how two
fingerprints differ. Usable alone: differences() needs no git, fingerprint() a Git of marks_git."""

import os

import marks_files
import marks_repo


def fingerprint(git, root, targets, whole, fmt, marked):
    """{'children', 'repositories', 'paths'} of the targets of root as they are now. whole: the children of root are
    compared too. marked: {rel: [object ids]} of the mark, whose absence each repository counts."""
    repos, kinds = marks_files.scan(root, targets) if os.path.isdir(root) else ([], {})
    found = {}
    for rel, bare in repos:
        found[rel] = marks_repo.observe(git, root, rel, bare, fmt, marked.get(rel, ()))
    return {
        'children': (sorted(os.listdir(root)) if os.path.isdir(root) else []) if whole else None,
        'repositories': found,
        'paths': marks_files.describe(root, kinds, fmt),
    }


def differences(mark, now):
    """The lines saying how the fingerprint now differs from the mark's; none when they are equal."""
    lines = []
    if mark.get('children') is not None and now.get('children') is not None:
        lines += [f'{child}: not in the mark' for child in now['children'] if child not in mark['children']]
    for rel in sorted(set(mark['repositories']) | set(now['repositories'])):
        lines += repository(rel, mark['repositories'].get(rel), now['repositories'].get(rel))
    lines += entries('', mark['paths'], now['paths'])
    return lines


def repository(rel, was, now):
    """How one repository differs from its mark."""
    if was is None:
        return [f'{rel}: a repository the mark lacks']
    if now is None:
        return [f'{rel}: the marked repository is missing']
    lines = [] if was['bare'] == now['bare'] else [f'{rel}: bare {was["bare"]} is now {now["bare"]}']
    lines += mapping(f'{rel}: ref ', was['refs'], now['refs'])
    lines += mapping(f'{rel}: symbolic ref ', was['symrefs'], now['symrefs'])
    lines += entries(f'{rel}: git folder ', was['meta'], now['meta'])
    lines += listed(f'{rel}: status ', was['status'], now['status'])
    lines += listed(f'{rel}: index ', was['index'], now['index'])
    if now['missing']:
        lines.append(f'{rel}: {now["missing"]} marked objects missing')
    return lines


def mapping(label, was, now):
    """How two {name: value} differ, one line per name."""
    lines = []
    for key in sorted(set(was) | set(now)):
        if key not in now:
            lines.append(f'{label}{key}: missing')
        elif key not in was:
            lines.append(f'{label}{key}: not in the mark')
        elif was[key] != now[key]:
            lines.append(f'{label}{key}: {was[key]} is now {now[key]}')
    return lines


def entries(label, was, now):
    """How two {rel: [kind, mode, blob]} differ, one line per path."""
    lines = []
    for rel in sorted(set(was) | set(now)):
        if rel not in now:
            lines.append(f'{label}{rel}: missing')
        elif rel not in was:
            lines.append(f'{label}{rel}: not in the mark')
        elif was[rel][0] != now[rel][0]:
            lines.append(f'{label}{rel}: a {was[rel][0]} is now a {now[rel][0]}')
        else:
            if was[rel][1] != now[rel][1]:
                lines.append(f'{label}{rel}: mode {was[rel][1]:o} is now {now[rel][1]:o}')
            if was[rel][2] != now[rel][2]:
                lines.append(f'{label}{rel}: content changed')
    return lines


def listed(label, was, now):
    """How two lists of lines differ: the lines lost, then the lines new."""
    kept, seen = set(now), set(was)
    return [f'{label}lost: {line!r}' for line in was if line not in kept] + [
        f'{label}new: {line!r}' for line in now if line not in seen
    ]

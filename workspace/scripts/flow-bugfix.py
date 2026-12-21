"""The fixes of qa and main of the git flow (/bugfix), computed and never written: the order of the repos of a fix,
the version a fix publishes, the CHANGELOG.md of its version commit, what each lower branch becomes on its way down,
the CHANGELOG.md of each step of the way down, and the package that analyzes a way down. Read only: no fetch, no git
that writes a ref, the index or a worktree; scripts/aiwp-flow.sh bugfix (lib/flow-bugfix.sh, lib/flow-down.sh) runs
it, then writes, tests, pushes and tags. No branch is named here: the branches a fix publishes on and their kind of
version (candidate or final) come from scripts/git-flow.json (each permanent branch's "version"), the rest from the
parameters.

Usage: python3 -I scripts/flow-bugfix.py order [--root <workspace>] <repo path>...
       python3 -I scripts/flow-bugfix.py version --repo <path> --rev <commit> --target <branch> [--remote <name>]
                                                 [--prefix <p>]
       python3 -I scripts/flow-bugfix.py changelog --repo <path> --rev <commit> --target <branch> --label <label>
                                                   --date <YYYY-MM-DD>
       python3 -I scripts/flow-bugfix.py down-version --repo <path> --lower <branch> --fix <tag> --remote <name>
                                                      [--prefix <p>] [--changelog <file|->]
       python3 -I scripts/flow-bugfix.py down-changelog [--fix <label>] [--top <label>] [--date <YYYY-MM-DD>]
                                                        <changelog of the destination> <changelog of the fix>
       python3 -I scripts/flow-bugfix.py package --repo <path> --upper <rev> --lower <rev> [--base <rev>] --out <dir>
       python3 -I scripts/flow-bugfix.py --help

order           The repos of one fix (projects/<path>, the repos of its clones), in the order they are published:
                dependencies first, by the graph of scripts/flow-deps.py (an edge through a repo outside the fix
                counts too), ties by path (BR-25 of git-flow: an application, a library, an SDK fixed as one unit).
version         The version the fix of a repo publishes on --target, a permanent branch with a version in the table
                (qa: candidate, main: final), from the CHANGELOG.md of the commit the gate judged (its Unreleased must
                hold the fix's entries) and the version tags of the repository (read locally: the caller fetches them
                first; --prefix <p> reads one tag series, vX.Y.Z or vmX.Y.Z): the next patch of the newest version tag
                the branch holds (<remote>/<target>, else the local branch), in the repository's format, one per
                publication whatever the number of commits. A final: main v1.4.6 gives v1.4.7; a candidate: qa
                v1.4.2-rc.4 gives v1.4.3-rc.1 (rc above any candidate of that version: a tag name is never reused).
                A version a final tag already used passes to the next one; a candidate never blocks a final (main
                v1.4.6 with v1.4.7-rc.3 on qa gives v1.4.7). Refused: no such branch, a branch that holds no version
                (a final: no final tag), a final tag newer than the one main holds (a patch would go back). Never a
                major. Prints "<tag><TAB><label><TAB><candidate|final><TAB><message>", the message the one of the
                version tag: "<tag>: a patch of <the version it patches>" (v1.4.7: a patch of v1.4.6).
changelog       Prints the CHANGELOG.md of the version commit: Unreleased released as a new section "## [<label>] -
                <date>" (a final X.Y.Z or a candidate X.Y.Z<marker>N, as the target's version), with an empty
                Unreleased on top; an Unreleased in group form becomes one section, the newest group's title in bold
                and every group's entries under its categories. Already done (the section exists and Unreleased is
                empty): the text, normalized. A leading BOM and the line ends are kept. The version commit changes
                CHANGELOG.md only: a reference of one repo of the fix to another one's new version is written by the
                fix itself, in its clone (the versions are those of "version").
down-version    What the lower branch --lower becomes on the way down of the fix that published --fix <tag>, by the
                lower branch's state: a lower branch with a version in the table (qa) by the newest version tag it
                holds (--remote <name>: <name>/<lower>, else the local branch; '' the local branch only); one without
                (developer) by the top title of its CHANGELOG.md (--changelog, else the file of its tip): "Unreleased",
                or the version being built of "## [X.Y.Z] - Unreleased". It changes number only when it holds the
                version the fix took (or one below it: a version never goes back). Prints
                "<action><TAB><tag><TAB><label><TAB><message>" ("-" for none):
                  tag           a new candidate tag at the merge of the way down: qa v1.4.7-rc.3, fix v1.4.7: the next
                                free patch, v1.4.8-rc.1 (free: no tag of that version); qa v1.5.8-rc.6, fix v1.4.7:
                                the next rc, v1.5.8-rc.7; the message "<tag>: includes the fix <fix tag>"; the label
                                is the --top of down-changelog.
                  fast-forward  a closed cycle (its newest version tag a final, no candidate above it): qa v1.4.6, fix
                                v1.4.7: it takes the fix's own tag by a fast-forward, no new tag.
                  title         the top title is the version the fix took: developer 1.4.8, fix v1.4.8-rc.1: it moves
                                to the next free patch, 1.4.9 (the --top of down-changelog); never a version tag.
                  unchanged     developer Unreleased, or 1.6.2, with the fix v1.4.8-rc.1: nothing changes.
                  done          the lower branch already holds the fix's tag (a rerun): the label is its version.
down-changelog  Prints the CHANGELOG.md of a step of the way down (BR-9 of bugfix-flow; git's text merge never decides
                it): the destination's file with every version section of the fix's file it lacks put in version
                order below the newer ones, a candidate section of the same X.Y.Z with a lower number replaced by the
                fix's, a final section of a version it holds only candidates of (the version a fix of main took)
                put above them, and such a candidate whose every entry the fix's newer sections hold (the cycle
                renamed above it) dropped; its Unreleased and its own sections stay as they are. --top
                <label> (down-version's): first the lower branch's top version becomes it, a candidate of the open
                cycle renamed "## [<label>] - <date>" (--date; its "Published within" lines follow), or the title of
                a "## [X.Y.Z] - Unreleased" renamed. --fix <label>: the fix's own released section of the fix's file;
                its entries enter Fixed of the top version (the --top section, else Unreleased; in a changelog of
                groups, "#### Fixed" of the newest group, never a group of its own; an empty Unreleased of a
                changelog of groups, one with a released section whose title is in bold, takes nothing, said on
                stderr), an entry already there not repeated; no other entry of a released section moves to the top
                version, and the fix's section stays in its version's place, unchanged. Without --fix and --top no
                entry enters a top version. What it did goes to stderr, one line each.
package         Writes into --out (created; the caller passes a folder under .work/) the package that analyzes a way
                down, plain text a profile with no shell reads: index.txt (what each file is, the commits, the count
                of conflicts), upper-tree.txt and base-tree.txt (git ls-tree -r of the upper commit and of the base),
                fix.diff (base..upper), lower.diff (base..lower), conflicts.txt (the paths git merge-tree lists in
                conflict merging upper into lower, one per line, then its messages; "none"). The base is --base, else
                git merge-base of the two. Read only: no ref, index or worktree changes (git merge-tree without
                --write-tree). Prints "file<TAB><path>" per file written.

Exit codes: 0 printed; 1 refused (nothing to release, a version that goes back, a branch the repository lacks, a
repo outside projects/, a section the changelog lacks, a git that fails); 2 usage error.
Examples:
  python3 -I scripts/flow-bugfix.py order projects/acme/billing-api projects/billing-sdk
  python3 -I scripts/flow-bugfix.py version --repo projects/billing-sdk --rev 1a2b3c4 --target main
  python3 -I scripts/flow-bugfix.py down-version --repo projects/billing-sdk --lower qa --fix v1.4.7 --remote origin
  python3 -I scripts/flow-bugfix.py down-changelog --fix 1.4.7 --top 1.4.8-rc.1 --date 2026-12-14 qa.md main.md
  python3 -I scripts/flow-bugfix.py package --repo projects/billing-sdk --upper main --lower qa \\
      --out .work/2026-12-14-cents/package
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fpm = load_sibling('flow-promote.py')
fd, fv, gf = fpm.fd, fpm.fv, fpm.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

CHANGELOG = 'CHANGELOG.md'
FIXED = 'Fixed'
NO_ENTRY = (
    'the fix has no entry in the Unreleased section of CHANGELOG.md: write it (### Fixed) in the clone, commit, and '
    'run the gate again'
)
PACKAGE = {
    'upper-tree.txt': 'git ls-tree -r of the upper commit (the fix as published)',
    'base-tree.txt': 'git ls-tree -r of the base (where the upper and the lower branch parted)',
    'fix.diff': 'the fix: git diff base..upper',
    'lower.diff': 'the lower branch since the base: git diff base..lower',
    'conflicts.txt': 'the paths git merge-tree lists in conflict merging upper into lower, then its messages',
}
DIFF = ('diff', '--no-color', '--no-ext-diff', '--no-textconv', '--no-renames', '--src-prefix=a/', '--dst-prefix=b/')


# ----- the order -----


def order(root, paths):
    """The repos of a fix in publication order: dependencies first (reachable through any repo), ties by path."""
    graph, _, repos = fd.build_graph(root)
    unknown = sorted(set(paths) - set(repos))
    if unknown:
        raise Refused(f'not a repo of projects/: {", ".join(unknown)}')
    unit = sorted(set(paths))
    edges = {path: reachable(graph, path) & set(unit) for path in unit}
    return fd.topological(unit, edges)


def reachable(graph, start):
    """Every repo start depends on, directly or not."""
    seen, todo = set(), list(graph.get(start, {}))
    while todo:
        repo = todo.pop()
        if repo not in seen:
            seen.add(repo)
            todo.extend(graph.get(repo, {}))
    seen.discard(start)
    return seen


# ----- the version -----


def version_kind(target, flow=None):
    """The kind of version (candidate, final) the permanent branch target is published with, from the table; raises
    Usage for a branch with none."""
    flow = flow or gf.load_flow()
    kind = flow.version_kind(target)
    if not kind:
        raise Usage(f'--target is a permanent branch with a version ({", ".join(flow.versioned())}), not {target}')
    return kind


def changelog_of(repo, rev):
    """The CHANGELOG.md of a commit; raises Refused when it has none."""
    text = fpm.read_blob(repo, rev, CHANGELOG)
    if text is None:
        raise Refused(f'no {CHANGELOG} on {rev[:12]} of {repo}: {NO_ENTRY}')
    return text


def entries(text):
    """The categories of the Unreleased section of a changelog text."""
    log = fv.Changelog(text)
    section = log.unreleased()
    return fv.categories(log.body(section)) if section else []


def newest(fmt, tags):
    """The highest of version tags (the repository's own prefix first on a tie), or None."""
    return max(tags, key=lambda t: (t.key(), t.prefix == fmt.prefix, t.name)) if tags else None


def held_by(reader, fmt, tip):
    """The version tags of the format that the commit tip holds."""
    return [t for t in fmt.tags if reader.is_ancestor(f'refs/tags/{t.name}', tip)]


def free_patch(fmt, version, used):
    """The next patch above version whose X.Y.Z no tag in used (a predicate on a Tag) takes."""
    found = fv.bump(version, 'patch')
    while any(used(t) and t.version == found for t in fmt.tags):
        found = fv.bump(found, 'patch')
    return found


def next_number(fmt, version):
    """The rc number above every candidate tag of a version, in any prefix: a tag name is never reused."""
    return max((t.number for t in fmt.tags if t.candidate and t.version == version), default=0) + 1


def version(reader, fmt, text, target, remote='origin', kind=None):
    """The (tag, label, kind, message) of the version a fix of target publishes: the next patch of the newest version
    tag the branch holds, a final or a candidate as the table says (kind given, or read from it)."""
    if not entries(text):
        raise Refused(NO_ENTRY)
    kind = kind or version_kind(target)
    final = kind == 'final'
    tip = gf.permanent_tip(reader, remote, target)
    if not tip:
        raise Refused(f'the repository has no {target}: a fix of {target} starts from its last version')
    held = [t for t in held_by(reader, fmt, tip[1]) if not (final and t.candidate)]
    if not held:
        what = 'final version tag' if final else 'version tag'
        raise Refused(f'{target} holds no {what}: a fix publishes a patch of the version published on {target}; '
                      'tell the human')  # fmt: skip
    last = newest(fmt, held)
    if final:
        top = fmt.last(False)
        if top and top.version > last.version:
            raise Refused(f'{top.name} is newer than {last.name}, the last version {target} holds: a patch of '
                          f'{target} would go back; tell the human')  # fmt: skip
    # A version a final tag used passes to the next one; a candidate never blocks a final.
    patch = free_patch(fmt, last.version, lambda t: not t.candidate)
    if final:
        tag, label = fmt.final_tag(patch), fv.show_version(patch)
    else:
        number = next_number(fmt, patch)
        tag, label = fmt.candidate_tag(patch, number), fmt.candidate_label(patch, number)
    return tag, label, 'final' if final else 'candidate', f'{tag}: a patch of {last.name}'


# ----- what a lower branch becomes on the way down -----


def down_tagged(fmt, fix_tag, last, lower='the lower branch'):
    """(action, tag, label, message) of a lower branch with version tags, at last (its newest version tag, or None),
    on the way down of the fix that published fix_tag."""
    fix = fv.parse_tag(fix_tag)
    if not fix:
        raise Usage(f'--fix must be a version tag, not {fix_tag}')
    if last is None or not last.candidate:
        at = last.name if last else 'no version'
        why = f'{lower} holds {at}, a closed cycle: it takes {fix_tag} by a fast-forward, with no new tag'
        return 'fast-forward', fix_tag, fix_tag[len(fix.prefix) :], why
    # Another version keeps it and takes its next rc; the version the fix took (or one below it: a version never
    # goes back) passes to the next free patch, one no tag uses.
    version = last.version if last.version > fix.version else free_patch(fmt, fix.version, lambda t: True)
    number = next_number(fmt, version)
    tag = fmt.candidate_tag(version, number)
    return 'tag', tag, fmt.candidate_label(version, number), f'{tag}: includes the fix {fix_tag}'


def top_title(text):
    """The top title of a changelog: the X.Y.Z of a "## [X.Y.Z] - Unreleased" (the version being built), else
    Unreleased."""
    section = fv.Changelog(text).unreleased()
    if section and section.version:
        return fv.show_version(section.version)
    return fv.UNRELEASED


def down_titled(fmt, fix_tag, title):
    """(action, tag, label, message) of a lower branch with no version tags, its CHANGELOG.md's top title given, on
    the way down of the fix that published fix_tag."""
    fix = fv.parse_tag(fix_tag)
    if not fix:
        raise Usage(f'--fix must be a version tag, not {fix_tag}')
    current = fv.parse_version(title)
    if current and current <= fix.version:
        moved = fv.show_version(free_patch(fmt, fix.version, lambda t: True))
        return 'title', '-', moved, f'the top title {title} is the version {fix_tag} took: it moves to {moved}'
    return 'unchanged', '-', title, f'the top title {title} is not the version {fix_tag} took: nothing changes'


def down_version(reader, fmt, lower, fix_tag, remote, text=None, flow=None):
    """(action, tag, label, message) of what the permanent branch lower becomes on the way down of fix_tag: by its
    version tags when the table gives it a version, else by the top title of its CHANGELOG.md (text, else the file
    of its tip)."""
    flow = flow or gf.load_flow()
    if lower not in flow.permanents:
        raise Usage(f'--lower is a permanent branch ({", ".join(flow.permanents)}), not {lower}')
    tip = gf.permanent_tip(reader, remote, lower)
    if not tip:
        raise Refused(f'the repository has no {lower}: nothing to take the fix down to')
    if reader.commit(f'refs/tags/{fix_tag}') and reader.is_ancestor(f'refs/tags/{fix_tag}', tip[1]):
        last = newest(fmt, held_by(reader, fmt, tip[1]))
        name = last.name if last and flow.version_kind(lower) else fix_tag
        return 'done', name, name[len(fv.parse_tag(name).prefix) :], f'{lower} already holds {fix_tag}'
    if flow.version_kind(lower):
        return down_tagged(fmt, fix_tag, newest(fmt, held_by(reader, fmt, tip[1])), lower)
    if text is None:
        text = fpm.read_blob(reader.repo, tip[1], CHANGELOG) or ''
    return down_titled(fmt, fix_tag, top_title(text))


# ----- the texts of the version commit -----


def one_group(draft):
    """The groups of an Unreleased in group form as one Group: the newest one's title, every group's entries."""
    group = fv.Group(draft.groups[0].title, 'patch')
    for each in draft.groups:
        for name, texts in each.entries():
            group.add(name, texts, draft.log.newline)
    return group


def release_fix(text, label, date, final):
    """The changelog with Unreleased released as the new section of the fix's label (a final X.Y.Z, or a candidate
    X.Y.Z<marker>N); returns (text, note)."""
    fv.check_date(date)
    tag = fv.parse_tag(label)
    if final and not fv.parse_version(label):
        raise Usage(f'--label must be X.Y.Z, not {label}')
    if not final and (not tag or not tag.candidate or tag.prefix):
        raise Usage(f'--label must be X.Y.Z<marker>N (1.4.3-rc.1), not {label}')
    log = fv.Changelog(text)
    draft = fv.Draft(log)
    draft.require()
    unreleased = log.unreleased()
    found = fv.categories(log.body(unreleased)) if unreleased else []
    if any(s.label == label for s in log.sections):
        if found:
            raise Refused(f'[{label}] is already a section of the changelog: a version is never reused')
        return fv.rewrite(log), f'already done: [{label}] exists and Unreleased is empty'
    if not found:
        raise Refused(NO_ENTRY)
    if draft.form == 'group':
        new = fv.group_section(one_group(draft), label, date, None, log.newline)
    else:
        new = [fv.heading(label, date, log.newline)] + log.body(unreleased)
        if new[-1].strip():
            new.append(log.newline)
    return fv.rewrite(log, {log.sections.index(unreleased)}, new), f'Unreleased released as [{label}]'


def to_patch(text, label, date):
    """The changelog with Unreleased released as the final section of a patch label; returns (text, note)."""
    return release_fix(text, label, date, True)


def release_text(text, target, label, date, kind=None):
    """The CHANGELOG.md of the version commit of a fix of target: Unreleased released as a new section of label."""
    return release_fix(text, label, date, (kind or version_kind(target)) == 'final')[0]


# ----- the texts of the way down -----


def sort_key(section):
    """The order of a version section: its X.Y.Z, then a final above its candidates, then the candidate number."""
    tag = fv.parse_tag(section.label)
    return section.version, tag.number is None, tag.number or 0


def block(log, section, newline):
    """The lines of a section (heading included), in the line ends given, ending with a blank line."""
    lines = [line.rstrip('\r\n') + newline for line in log.lines[section.start : section.end]]
    if lines and lines[-1].strip():
        lines.append(newline)
    return lines


def items_of(log, section):
    """The list items of a section, every category."""
    return [item for _, items in fv.categories(log.body(section)) for item in items]


def rename_top(text, top, date):
    """The changelog with its top version renamed to top: the candidate of the open cycle (a candidate label, its
    date the one given, its "Published within" lines following), or the title of "## [X.Y.Z] - Unreleased"."""
    log = fv.Changelog(text)
    if any(s.label == top for s in log.sections):
        return text
    tag = fv.parse_tag(top)
    if not tag or tag.prefix:
        raise Usage(f'--top must be X.Y.Z or X.Y.Z<marker>N, not {top}')
    nl = log.newline
    if not tag.candidate:
        section = log.unreleased()
        if not section or not section.version:
            raise Refused(f'the top title is not a version being built ("## [X.Y.Z] - Unreleased"): nothing becomes '
                          f'{top}')  # fmt: skip
        log.lines[section.start] = log.lines[section.start].replace(f'[{section.label}]', f'[{top}]', 1)
        return log.bom + ''.join(log.lines)
    if date is None:
        raise Usage('--top with a candidate label needs --date')
    fv.check_date(date)
    cycle = log.open_cycle(log.newest_final())
    if cycle is None:
        raise Refused(f'no candidate of an open cycle right below Unreleased: nothing becomes [{top}]')
    for section in fv.cycle_candidates(log, cycle):
        for index in range(section.start + 1, section.end):
            match = fv.PUBLISHED_RE.fullmatch(log.lines[index].rstrip('\r\n'))
            if match and match['tag'].endswith(cycle.label):
                within = match['tag'][: -len(cycle.label)] + top
                log.lines[index] = f'Published within {within}.{nl}'
    log.lines[cycle.start] = fv.heading(top, date, nl)
    return log.bom + ''.join(log.lines)


def take_sections(ours, theirs):
    """The changelog ours with every version section of theirs it lacks, in version order (down-changelog)."""
    mine, upper = fv.Changelog(ours), fv.Changelog(theirs)
    nl = mine.newline
    blocks = [[s, mine.lines[s.start : s.end]] for s in mine.sections]
    changed = False
    for section in (s for s in upper.sections if s.kind in ('final', 'candidate')):
        same = [b for b in blocks if b[0].kind in ('final', 'candidate') and b[0].version == section.version]
        if any(b[0].label == section.label for b in same):
            continue
        rival = [b for b in same if b[0].kind == section.kind == 'candidate']
        if rival:
            if sort_key(section) > sort_key(rival[0][0]):
                rival[0][0], rival[0][1] = section, block(upper, section, nl)
                changed = True
            continue
        if same and (section.kind != 'final' or any(b[0].kind != 'candidate' for b in same)):
            continue
        if same:
            # The version a fix took: a candidate of it whose entries the newer sections of the fix's file all hold
            # (the cycle renamed above it) is dropped; one with an entry of its own stays, below the final.
            above = {i for s in upper.sections if s.version and s.version > section.version for i in items_of(upper, s)}
            for found in same:
                if set(items_of(mine, found[0])) <= above:
                    blocks.remove(found)
        lower = [
            i
            for i, b in enumerate(blocks)
            if b[0].version and b[0].kind != 'unreleased' and sort_key(b[0]) < sort_key(section)
        ]
        versioned = [i for i, b in enumerate(blocks) if b[0].version or b[0].kind == 'unreleased']
        at = lower[0] if lower else (versioned[-1] + 1 if versioned else len(blocks))
        if at > 0 and blocks[at - 1][1] and blocks[at - 1][1][-1].strip():
            blocks[at - 1][1] = blocks[at - 1][1] + [nl]
        blocks.insert(at, [section, block(upper, section, nl)])
        changed = True
    if not changed:
        return ours
    head = mine.lines[: mine.sections[0].start] if mine.sections else list(mine.lines)
    if head and head[-1].strip():
        head = head + [nl]
    return mine.bom + ''.join(head + [line for b in blocks for line in b[1]])


def put_items(text, section_index, items, category=FIXED):
    """The changelog with the list items (continuation lines included) last under "### <category>" of the section
    at section_index, the category added when missing in the Keep a Changelog order (before the first category that
    comes after it, else last; a released group's bold title stays first); an item the section already holds is not
    repeated. Returns (text, how many added)."""
    log = fv.Changelog(text)
    section = log.sections[section_index]
    there = set(items_of(log, section))
    new = []
    for item in items:
        if item not in there and item not in new:
            new.append(item)
    if not new:
        return text, 0
    nl, lines = log.newline, log.lines
    add = [line + nl for item in new for line in item.split('\n')]
    body = range(section.start + 1, section.end)
    headings = [(i, fv.CATEGORY_RE.fullmatch(lines[i].rstrip('\r\n'))) for i in body]
    headings = [(i, match['name']) for i, match in headings if match]
    head = next((i for i, name in headings if name == category), None)
    rank = fv.KEEP_ORDER.index(category) if category in fv.KEEP_ORDER else len(fv.KEEP_ORDER)
    after = next((i for i, name in headings if name in fv.KEEP_ORDER and fv.KEEP_ORDER.index(name) > rank), None)
    if head is not None:
        end = next((i for i in range(head + 1, section.end) if lines[i].startswith('### ')), section.end)
        last = max((i for i in range(head + 1, end) if lines[i].strip()), default=head)
        at, ins = last + 1, (add if last > head else [nl] + add)
    elif after is not None:
        at, ins = after, [f'### {category}{nl}', nl] + add + [nl]
    else:
        last = max((i for i in body if lines[i].strip()), default=section.start)
        at, ins = last + 1, [nl, f'### {category}{nl}', nl] + add
    if at > 0 and not lines[at - 1].endswith(('\n', '\r')):
        ins = [nl] + ins
    if at < len(lines) and lines[at].strip() and ins[-1].strip():
        ins = ins + [nl]
    return log.bom + ''.join(lines[:at] + ins + lines[at:]), len(new)


def put_fix(text, top, items):
    """The changelog with the fix's items in Fixed of its top version (the section of the label top, else
    Unreleased, added when missing); returns (text, note)."""
    log = fv.Changelog(text)
    if top is not None and fv.parse_tag(top).candidate:
        index = next(i for i, s in enumerate(log.sections) if s.label == top)
        text, count = put_items(text, index, items)
        return text, f'{count} entr(y/ies) of the fix in Fixed of [{top}]'
    if not log.unreleased():
        log = fv.Changelog(fv.rewrite(log, keep_unreleased=True))
    draft = fv.Draft(log)
    draft.require()
    where = f'[{log.unreleased().label or fv.UNRELEASED}]'
    if draft.form == 'group':
        there = {item for group in draft.groups for _, texts in group.entries() for item in texts}
        new = []
        for item in items:
            if item not in there and item not in new:
                new.append(item)
        if new:
            draft.groups[0].add(FIXED, new, log.newline)
            return draft.text(), f'{len(new)} entr(y/ies) of the fix in #### Fixed of the group {draft.groups[0].title}'
        return log.bom + ''.join(log.lines), f'the fix is already in {where}'
    released = [s for s in log.sections if s.kind in ('final', 'candidate')]
    if draft.form == 'empty' and any(fv.grouped_title(log.body(s)) is not None for s in released):
        note = (f'{where} is an empty Unreleased of a changelog of groups: the fix stays in its own section only '
                '(a group of its own would be released again)')  # fmt: skip
        return log.bom + ''.join(log.lines), note
    text, count = put_items(log.bom + ''.join(log.lines), log.sections.index(log.unreleased()), items)
    return text, f'{count} entr(y/ies) of the fix in Fixed of {where}'


def down_changelog(ours, theirs, fix=None, top=None, date=None):
    """(text, notes) of the changelog of a step of the way down (down-changelog): the top renamed (top, date), the
    sections of the fix's file taken in version order, then the fix's entries (the section of label fix in theirs)
    in Fixed of the top version."""
    notes = []
    text = ours
    if top is not None:
        text = rename_top(text, top, date)
        if text != ours:
            notes.append(f'the top version became [{top}]')
    text = take_sections(text, theirs)
    if fix is not None:
        upper = fv.Changelog(theirs)
        section = next((s for s in upper.sections if s.label == fix and s.kind in ('final', 'candidate')), None)
        if section is None:
            raise Refused(f"the fix's changelog has no released section [{fix}]")
        items = items_of(upper, section)
        if items:
            text, note = put_fix(text, top, items)
            notes.append(note)
    return text, notes


def down_text(ours, theirs, fix=None, top=None, date=None):
    """The changelog of a step of the way down (down_changelog without its notes)."""
    return down_changelog(ours, theirs, fix, top, date)[0]


# ----- the package of the way down -----


def merge_conflicts(git, lower, upper):
    """(paths in conflict, messages) of merging upper into lower, as git merge-tree (no --write-tree) lists them."""
    code, out = git.run('merge-tree', lower, upper)
    if code not in (0, 1):
        raise Refused(f'git merge-tree failed in {git.repo} (git 2.38 or newer lists the conflicts)')
    lines = out.splitlines()[1:]
    paths, messages = [], []
    blank = next((i for i, line in enumerate(lines) if not line.strip()), len(lines))
    for line in lines[:blank]:
        path = line.partition('\t')[2]
        if path and path not in paths:
            paths.append(path)
    messages = [line for line in lines[blank + 1 :] if line.strip()]
    return paths, messages


def package(repo, upper, lower, out, base=None):
    """Writes the package that analyzes a way down into the folder out; returns the paths written. Read only."""
    git = gf.Git(repo)
    shas = {}
    for name, rev in (('upper', upper), ('lower', lower), ('base', base)):
        if rev is None:
            continue
        shas[name] = git.commit(rev)
        if not shas[name]:
            raise Refused(f'--{name} {rev} is no commit of {repo}')
    if base is None:
        code, found = git.run('merge-base', shas['upper'], shas['lower'])
        if code != 0 or not found.strip():
            raise Refused(f'{upper} and {lower} have no common base in {repo}')
        shas['base'] = found.strip()
    if os.path.exists(out) and not os.path.isdir(out):
        raise Usage(f'--out is not a folder: {out}')
    paths, messages = merge_conflicts(git, shas['lower'], shas['upper'])
    texts = {
        'upper-tree.txt': git.read('ls-tree', '-r', shas['upper']),
        'base-tree.txt': git.read('ls-tree', '-r', shas['base']),
        'fix.diff': git.read(*DIFF, shas['base'], shas['upper']),
        'lower.diff': git.read(*DIFF, shas['base'], shas['lower']),
        'conflicts.txt': '\n'.join(paths + ([''] if messages else []) + messages) + '\n' if paths else 'none\n',
    }
    index = [
        'The package that analyzes a way down (scripts/flow-bugfix.py package). Plain text, read only.',
        '',
        f'upper: {upper} at {shas["upper"]}',
        f'lower: {lower} at {shas["lower"]}',
        f'base:  {base or "git merge-base of the two"} at {shas["base"]}',
        f'conflicts: {len(paths)}',
        '',
    ] + [f'{name}: {what}' for name, what in PACKAGE.items()]
    texts = {'index.txt': '\n'.join(index) + '\n', **texts}
    os.makedirs(out, exist_ok=True)
    written = []
    for name, value in texts.items():
        path = os.path.join(out, name)
        with open(path, 'w', encoding='utf-8', newline='') as handle:
            handle.write(value)
        written.append(path)
    return written


# ----- command line -----


def cmd_order(args):
    """Prints the repos of a fix in order."""
    if not args.paths:
        raise Usage('order needs the repos of the fix')
    paths = [p if p.startswith('projects/') else f'projects/{p}' for p in args.paths]
    print('\n'.join(order(os.path.abspath(args.root), paths)))
    return EXIT_OK


def cmd_version(args):
    """Prints the version of a fix."""
    flow = gf.load_flow()
    kind = version_kind(args.target, flow)
    reader = fv.Reader(args.repo)
    fmt = fv.tag_format(reader.tags(), flow.versions, args.prefix)
    found = version(reader, fmt, changelog_of(args.repo, args.rev), args.target, args.remote, kind)
    print('\t'.join(found))
    return EXIT_OK


def cmd_changelog(args):
    """Prints the CHANGELOG.md of the version commit of a fix."""
    kind = version_kind(args.target)
    fv.write_text(release_text(changelog_of(args.repo, args.rev), args.target, args.label, args.date, kind))
    return EXIT_OK


def cmd_down_version(args):
    """Prints what the lower branch becomes on the way down of a fix."""
    flow = gf.load_flow()
    reader = fv.Reader(args.repo)
    fmt = fv.tag_format(reader.tags(), flow.versions, args.prefix)
    text = fv.read_lines(args.changelog) if args.changelog else None
    print('\t'.join(down_version(reader, fmt, args.lower, args.fix, args.remote, text, flow)))
    return EXIT_OK


def cmd_down(args):
    """Prints the CHANGELOG.md of a step of the way down."""
    text, notes = down_changelog(fv.read_lines(args.ours), fv.read_lines(args.theirs), args.fix, args.top, args.date)
    fv.write_text(text)
    for note in notes:
        print(note, file=sys.stderr)
    return EXIT_OK


def cmd_package(args):
    """Writes the package that analyzes a way down."""
    for path in package(args.repo, args.upper, args.lower, args.out, args.base):
        print(f'file\t{path}')
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-bugfix.py', add_help=False)
    sub = parser.add_subparsers(dest='command', parser_class=Parser)
    sub.required = True
    one = sub.add_parser('order', add_help=False)
    one.add_argument('--root', default=os.path.dirname(HERE))
    one.add_argument('paths', nargs='*')
    two = sub.add_parser('version', add_help=False)
    two.add_argument('--repo', required=True)
    two.add_argument('--rev', required=True)
    two.add_argument('--target', required=True)
    two.add_argument('--remote', default='origin')
    two.add_argument('--prefix')
    three = sub.add_parser('changelog', add_help=False)
    three.add_argument('--repo', required=True)
    three.add_argument('--rev', required=True)
    three.add_argument('--target', required=True)
    three.add_argument('--label', required=True)
    three.add_argument('--date', required=True)
    four = sub.add_parser('down-changelog', add_help=False)
    four.add_argument('--fix')
    four.add_argument('--top')
    four.add_argument('--date')
    four.add_argument('ours')
    four.add_argument('theirs')
    five = sub.add_parser('down-version', add_help=False)
    five.add_argument('--repo', required=True)
    five.add_argument('--lower', required=True)
    five.add_argument('--fix', required=True)
    five.add_argument('--remote', required=True)
    five.add_argument('--prefix')
    five.add_argument('--changelog')
    six = sub.add_parser('package', add_help=False)
    six.add_argument('--repo', required=True)
    six.add_argument('--upper', required=True)
    six.add_argument('--lower', required=True)
    six.add_argument('--base')
    six.add_argument('--out', required=True)
    return parser.parse_args(argv)


COMMANDS = {
    'order': cmd_order,
    'version': cmd_version,
    'changelog': cmd_changelog,
    'down-version': cmd_down_version,
    'down-changelog': cmd_down,
    'package': cmd_package,
}


def main(argv=None):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        return COMMANDS[args.command](args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())

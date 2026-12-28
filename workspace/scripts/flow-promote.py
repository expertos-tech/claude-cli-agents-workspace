"""The plan and the changelog of a promotion of the git flow (/promote qa), computed and never written: per repo of
the projects chosen and of the projects they depend on, in promotion order, what the promotion does, read from the
state of the remote the caller fetched; and the CHANGELOG.md of the version commit of a repo. Read only: no fetch, no
git that writes; scripts/aiwp-cmds.sh promote qa (the version step of the unified command) runs it, writes and pushes.

Usage: python3 -I scripts/flow-promote.py repos [--root <workspace>] <project>...
       python3 -I scripts/flow-promote.py plan [--root <workspace>] [--remote <name>] [--date <YYYY-MM-DD>]
                                               [--major <repo>]... [--tsv] <project>...
       python3 -I scripts/flow-promote.py changelog --repo <path> --rev <commit> --label <label> --date <YYYY-MM-DD>
                                                    [--major] [--components <spec>] [--remote <name>]
       python3 -I scripts/flow-promote.py --help

repos       The repos of the promotion, one per line, in its order (below): the ones the caller locks and fetches
            before plan reads them.
plan        The projects named plus every project they depend on (scripts/flow-deps.py), in promotion order:
            dependencies first, the repos of a project in the order of the graph and its root repo last (its
            "Components" table names the versions of the others). The pending work of any of them stops the whole
            promotion before anything changes (scripts/flow-projects.py). Per repo, read from <remote>/developer and
            <remote>/qa (else the local branches) and the tags of the repository, one action:
  promote   developer holds commits qa lacks: a version commit "chore(release): <tag>" on the tip of developer, its
            CHANGELOG.md with Unreleased released as the next candidate (scripts/flow-version.py next and to-rc: a
            new X.Y.Z-rc.1, or rc.N+1 of the cycle in QA renamed in place), then the tests, then developer, qa and
            the annotated tag on that one commit; its readable line names the difference the tests prove
            (<remote>/qa..<tip of developer>: what is new, what changed and what calls it). An Unreleased with no
            entries (promoting is the human's decision, even when only documentation changed: BR-9) gets one
            "### Changed" entry per commit that enters, its subject (merges and the transition commits of the index,
            flow-version.py is_transition, left out), and the version is a patch (a
            major only with --major). A repo of a project
            the promotion only joined by the graph is promoted only when it changed since its version in use
            (flow-version.py unchanged), else reused.
  push      the tip of developer is the version commit of <tag>, which qa does not hold yet (a promotion that stopped
            after developer moved): qa and the tag go on that commit.
  tag       developer and qa are at the version commit of <tag>, with no such tag yet: the tag goes on it.
  done      qa is at the version commit of the candidate <tag>, tagged: the remote holds the promotion whole (a
            promotion of this cycle that stopped after it, or one already made); only the local developer, qa and tag
            of projects/<repo> follow.
  reuse     nothing to promote (qa already holds developer, or sits on the version commit of a final release with
            nothing new on developer since), or a dependency unchanged since its version in use (BR-17): its newest
            version tag in developer is reused; no branch moves, no commit, version or tag is made.
  skip      the repo has no developer or no qa (the flow is not adopted there): left out, said.
  stop      a state no step matches (qa not in developer, so no fast-forward; the tag of the version commit on
            another commit; a version commit whose label was already released; no version tag to reuse): the whole
            promotion stops before anything changes, naming it.
            A project root repo (projects/<project> is a repo itself, BR-37) gets its project version: it is promoted
            when it has commits of its own or when the versions of its repos differ from the "Components" table of
            its newest section; its X.Y.Z is the largest bump of its own entries and of its repos (a minor at most,
            unless --major names it); an empty Unreleased gets the entry "Components: <repo> <version>, ...".
            --major <repo> (a path below projects/, or projects/<path>): the major increment the human asked for.
            --tsv prints one line per repo for scripts: path, project, role (selected or joined), action, tag, label,
            commit (promote: the tip of developer; push, tag, done: the version commit; reuse: the tag's commit),
            components (a root repo: <repo>=<label>=new|unchanged,...; else -) and why, tab separated.
changelog   Prints the CHANGELOG.md of the version commit of a repo: the file as committed on <commit>, released as
            <label> on <date> (flow-version.py to-rc), an Unreleased with no entries filled from the subjects of
            the commits of <commit> that qa (<remote>/qa, else the local qa; --remote, default origin) lacks;
            --components (the spec of plan --tsv) adds the "Components" table to that section (rules/docs.md
            "CHANGELOG.md"), an existing one replaced, and the entry above to an empty Unreleased. A leading BOM and
            the line ends are kept.

The version commit is recognized by its subject, "chore(release): <tag>", one parent and CHANGELOG.md as its only
change: a promotion that stopped goes on from it and never makes a second one (BR-28).

Exit codes: 0 printed; 1 the promotion stops (pending work, a state that matches no step, a project not in
projects/, a cycle), every reason printed; 2 usage error.
Examples:
  python3 -I scripts/flow-promote.py plan acme
  python3 -I scripts/flow-promote.py changelog --repo projects/acme/billing-api --rev 1a2b3c4 --label 1.3.0-rc.1 \\
      --date 2026-12-05
"""

import datetime
import importlib.util
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fd = load_sibling('flow-deps.py')
fp = fd.fp
fv = fp.fv
gf = fv.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

SOURCE, DESTINATION = 'developer', 'qa'
CHANGELOG = 'CHANGELOG.md'
RELEASE_SUBJECT = re.compile(r'chore\(release\): (\S+)')
COMPONENTS = 'Components'
TABLE_ROW = re.compile(r'\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|.*')
LEVELS = ('patch', 'minor', 'major')
GENERATED = 'Changed'
WRITES = ('promote', 'push', 'tag', 'done')


# ----- reading a repo -----


def read_blob(repo, rev, path):
    """The text of a file as committed on rev, its line ends and BOM kept, or None when it is not there."""
    try:
        done = subprocess.run(
            ['git', '-C', repo, 'cat-file', 'blob', f'{rev}:{path}'], capture_output=True, check=False,
            timeout=gf.GIT_TIMEOUT, stdin=subprocess.DEVNULL,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Refused(f'git could not run in {repo}: {error}') from error
    if done.returncode != 0:
        return None
    try:
        return done.stdout.decode('utf-8')
    except UnicodeDecodeError as error:
        raise Refused(f'{path} on {rev} of {repo} is not UTF-8: {error}') from error


def release_tag(reader, sha):
    """The tag a version commit of the flow names ("chore(release): <tag>", one parent, CHANGELOG.md alone), or
    None for any other commit."""
    match = RELEASE_SUBJECT.fullmatch(reader.read('log', '-1', '--format=%s', sha).strip())
    if not match:
        return None
    if len(reader.read('rev-list', '--parents', '-n', '1', sha).split()) != 2:
        return None
    files = reader.read('diff-tree', '--no-commit-id', '--name-only', '-r', sha).split()
    return match[1] if files == [CHANGELOG] else None


def held_tag(reader, fmt, tip):
    """The newest version tag (a Tag) the commit holds, or None."""
    held = [t for t in fmt.tags if reader.is_ancestor(f'refs/tags/{t.name}', tip)]
    return max(held, key=fv.Tag.key) if held else None


def label_of(name):
    """The changelog label of a version tag: its name without the prefix."""
    tag = fv.parse_tag(name)
    return name[len(tag.prefix) :] if tag else name


def level_between(old, new):
    """The bump from version old to new: major, minor or patch (patch when equal)."""
    if new[0] > old[0]:
        return 'major'
    return 'minor' if new[1] > old[1] else 'patch'


# ----- the Components table of a project root repo -----


def previous_components(text):
    """{repo: version} of the "Components" table of the newest released section of a changelog ({} without)."""
    log = fv.Changelog(text or '')
    section = next((s for s in log.sections if s.kind != 'unreleased'), None)
    found, inside = {}, False
    for line in log.body(section) if section else []:
        stripped = line.strip()
        if stripped.startswith('### '):
            inside = stripped == f'### {COMPONENTS}'
            continue
        row = TABLE_ROW.fullmatch(stripped) if inside else None
        if row and not set(row[1]) <= set('-: ') and row[1] != 'Repository':
            found[row[1]] = row[2]
    return found


def parse_components(spec):
    """[(repo, label, new)] of a --components spec: <repo>=<label>=new|unchanged, comma separated."""
    out = []
    for item in filter(None, (spec or '').split(',')):
        parts = item.split('=')
        if len(parts) != 3 or parts[2] not in ('new', 'unchanged') or not all(parts):
            raise Usage(f'--components takes <repo>=<label>=new|unchanged items, comma separated: {item}')
        out.append((parts[0], parts[1], parts[2] == 'new'))
    return out


def components_entry(components):
    """The entry an empty Unreleased of a root repo gets: the versions of its repos."""
    return 'Components: ' + ', '.join(f'{name} {label}' for name, label, _ in components) + '.'


def with_entries(text, entries):
    """The changelog with the entries under "### Changed" of Unreleased when Unreleased has no entries."""
    log = fv.Changelog(fv.rewrite(fv.Changelog(text)) if not fv.Changelog(text).unreleased() else text)
    section = log.unreleased()
    if fv.categories(log.body(section)) or not entries:
        return log.bom + ''.join(log.lines)
    nl = log.newline
    new = [nl, f'### {GENERATED}{nl}', nl] + [f'- {entry}{nl}' for entry in entries] + [nl]
    lines = log.lines[: section.start + 1] + new + log.lines[section.end :]
    return log.bom + ''.join(lines)


def with_entry(text, components):
    """The changelog with the Components entry under "### Changed" of Unreleased when Unreleased has no entries."""
    return with_entries(text, [components_entry(components)])


def has_entries(text):
    """True when the Unreleased section of a changelog has entries."""
    log = fv.Changelog(text)
    section = log.unreleased()
    return bool(section and fv.categories(log.body(section)))


def commit_subjects(reader, tip, base, paths=()):
    """The subjects of the commits tip holds and base does not, oldest first, merges left out (every one when all of
    them are merges) and the transition commits of the index always left out (flow-version.py is_transition:
    index-json part 3, BR-6): the entries of an Unreleased the human promotes with no entry (BR-9: promoting is the
    human's decision, even when only documentation changed). With paths, only the commits that touch them (an item of
    a type repository: its folder)."""
    span = f'{base}..{tip}' if base else tip
    where = ('--', *paths) if paths else ()

    def kept(lines):
        """The subjects of the lines, the empty ones and the transitions left out."""
        return [s.strip() for s in lines if s.strip() and not fv.is_transition(s)]

    subjects = kept(reader.read('log', '--no-merges', '--reverse', '--format=%s', span, *where).splitlines())
    return subjects or kept(reader.read('log', '--reverse', '--format=%s', span, *where).splitlines())


def with_table(text, label, components):
    """The changelog with the "Components" table at the end of the section of label, one there before replaced."""
    log = fv.Changelog(text)
    section = log.find('candidate', label=label) or log.find('final', label=label)
    if not section:
        raise Refused(f'no section [{label}] in the changelog')
    nl = log.newline
    body, skipping = [], False
    for line in log.body(section):
        stripped = line.strip()
        if stripped.startswith('### '):
            skipping = stripped == f'### {COMPONENTS}'
        if not skipping:
            body.append(line)
    while body and not body[-1].strip():
        body.pop()
    table = [nl, f'### {COMPONENTS}{nl}', nl, f'| Repository | Version | Changes |{nl}', f'| --- | --- | --- |{nl}']
    for name, version, new in components:
        changes = f'[changelog]({name}/{CHANGELOG})' if new else 'unchanged'
        table.append(f'| {name} | {version} | {changes} |{nl}')
    lines = log.lines[: section.start + 1] + body + table + [nl] + log.lines[section.end :]
    return log.bom + ''.join(lines)


def only_entry(text, label, components):
    """The changelog with one Components entry in the section of label, the current one: the entry of an earlier
    candidate of the same cycle, joined into it when its section was renamed in place, is dropped."""
    log = fv.Changelog(text)
    section = log.find('candidate', label=label) or log.find('final', label=label)
    if not section:
        return text
    current = f'- {components_entry(components)}'
    lines = [
        line
        for index, line in enumerate(log.lines)
        if not (section.start < index < section.end and line.strip().startswith('- Components: ')
                and line.strip() != current)
    ]  # fmt: skip
    return log.bom + ''.join(lines)


def release_text(text, label, date, major=False, components=None, subjects=()):
    """The CHANGELOG.md of a version commit: Unreleased released as label (with a root repo's Components, only the
    current entry of them; an Unreleased with no entries gets the subjects given, commit_subjects)."""
    if components is not None:
        text = with_entry(text, components)
    elif subjects:
        text = with_entries(text, subjects)
    text, _ = fv.to_rc(text, label, date, major)
    if components is None:
        return text
    return with_table(only_entry(text, label, components), label, components)


# ----- the plan -----


def row(path, project, role, action, why, tag='-', label='-', sha='-', components='-'):
    """One repo of the plan as a dict."""
    return {
        'path': path, 'project': project, 'role': role, 'action': action, 'tag': tag, 'label': label, 'sha': sha,
        'components': components, 'why': why,
    }  # fmt: skip


class RepoPlan:
    """The action of one repo, from its state."""

    def __init__(self, root, path, project, role, remote, versions):
        """Reads the repo: its format, developer and qa."""
        self.path, self.project, self.role, self.remote = path, project, role, remote
        self.repo = os.path.join(root, path)
        self.reader = fp.ProjectReader(self.repo)
        self.fmt = fv.tag_format(self.reader.tags(), versions)
        found = gf.permanent_tip(self.reader, remote, SOURCE), gf.permanent_tip(self.reader, remote, DESTINATION)
        self.dev, self.qa = (f[1] if f else None for f in found)

    def make(self, it, why, **fields):
        """A row of this repo."""
        return row(self.path, self.project, self.role, it, why, **fields)

    def reuse(self, why):
        """Reuses the newest version tag developer holds, or stops when there is none."""
        tag = held_tag(self.reader, self.fmt, self.dev)
        if not tag:
            return self.make('stop', f'{why}, but {SOURCE} holds no version tag to reuse: no version in use')
        sha = self.reader.commit(f'refs/tags/{tag.name}')
        return self.make('reuse', why, tag=tag.name, label=label_of(tag.name), sha=sha)

    def state(self):
        """The row of the remote's state, or None when developer is ahead of qa with no version commit on top."""
        if not self.dev or not self.qa:
            missing = SOURCE if not self.dev else DESTINATION
            return self.make('skip', f'no {missing} (the repo has not adopted the git flow)')
        if not self.reader.is_ancestor(self.qa, self.dev):
            return self.make(
                'stop', f'{DESTINATION} is not in {SOURCE}: {DESTINATION} cannot fast-forward (a way down pending?); '
                'tell the human',
            )  # fmt: skip
        tag = release_tag(self.reader, self.dev)
        if tag:
            at = self.reader.commit(f'refs/tags/{tag}')
            fields = {'tag': tag, 'label': label_of(tag), 'sha': self.dev}
            if at and at != self.dev:
                return self.make('stop', f'{tag} exists on another commit ({at[:12]}): a tag is never moved', **fields)
            if self.qa != self.dev:
                why = f'the version commit of {tag} is on {SOURCE}, not on {DESTINATION} yet'
                return self.make('push', why, **fields)
            if not at:
                why = f'{SOURCE} and {DESTINATION} are at the version commit of {tag}, untagged'
                return self.make('tag', why, **fields)
            parsed = fv.parse_tag(tag)
            if parsed and not parsed.candidate:
                # A final release (a production closed into qa and developer): nothing new to promote, its version and
                # tag reused (BR-17); "done" is only a candidate a promotion of this cycle already made.
                return self.reuse(f'nothing new on {SOURCE} since {tag}: {DESTINATION} is at its version commit')
            return self.make('done', f'{DESTINATION} is at the version commit of {tag}', **fields)
        if self.qa == self.dev:
            return self.reuse(f'{DESTINATION} already holds {SOURCE}')
        return None

    def changed(self):
        """True when developer changed since the version in use (flow-version.py unchanged); a repo with no version
        tag in developer has changed."""
        try:
            same, _ = fv.unchanged(self.reader, self.fmt, None, SOURCE, self.remote, ())
        except Refused:
            return True
        return not same

    def promote(self, date, major, components=None, levels=()):
        """The promote row: the next candidate, checked against the changelog of developer."""
        text = read_blob(self.repo, self.dev, CHANGELOG)
        if text is None:
            return self.make('stop', f'no {CHANGELOG} on {SOURCE}: /merge writes its Unreleased section')
        explicit, generated = None, 0
        try:
            if components:
                text = with_entry(text, components)
                explicit = self.root_version(text, levels, major)
            elif not has_entries(text):
                subjects = commit_subjects(self.reader, self.dev, self.qa)
                text, generated = with_entries(text, subjects), len(subjects)
                explicit = None if major else self.bumped(text, 'patch')
            proposal = fv.propose(text, self.fmt, explicit, major)
            release_text(text, proposal['candidate_label'], date, major)
        except Refused as error:
            return self.make('stop', f'{error} (on {SOURCE}, {self.count()} commit(s) to promote)')
        own = f'{self.count()} commit(s)' + ('; the versions of its repos changed (Components)' if components else '')
        reason = proposal['reason']
        if generated:
            reason = (
                f'Unreleased had no entries: {generated} entry(ies) from the commit subjects under ### {GENERATED}'
                + ('; major (--major)' if major else f', a patch: {proposal["version"]}')
            )
        why = f'{own}; {reason}' + (f'; {proposal["note"]}' if proposal['note'] else '')
        spec = ','.join(f'{n}={v}={"new" if new else "unchanged"}' for n, v, new in components or ()) or '-'
        return self.make(
            'promote', why, tag=proposal['candidate_tag'], label=proposal['candidate_label'], sha=self.dev,
            components=spec,
        )  # fmt: skip

    def root_version(self, text, levels, major):
        """The X.Y.Z of a root repo: the largest bump of its own entries and of its repos' new versions, a minor at
        most unless major, never below the cycle in QA."""
        log = fv.Changelog(text)
        base, _ = fv.last_final_version(self.fmt, log)
        released = fv.categories(log.body(log.unreleased()))
        cycle_section = log.open_cycle(base)
        if cycle_section:
            released += fv.categories(log.body(cycle_section))
        level = fv.bump_of(released)[0]
        for other in levels:
            level = max(level, other, key=LEVELS.index)
        if level == 'major' and not major:
            level = 'minor'
        return self.bumped(text, level)

    def bumped(self, text, level):
        """The X.Y.Z of a bump level from the last final version, never below the cycle in QA (its candidate section
        or its newest candidate tag)."""
        log = fv.Changelog(text)
        base, _ = fv.last_final_version(self.fmt, log)
        cycle_section = log.open_cycle(base)
        cycle = cycle_section.version if cycle_section else None
        rc = self.fmt.last(True)
        if rc and rc.version > base:
            cycle = max(cycle or rc.version, rc.version)
        version = fv.bump(base, level)
        return fv.show_version(cycle if cycle and cycle >= version else version)

    def count(self):
        """The commits of developer not on qa."""
        return self.reader.count(self.dev, self.qa)


def ordered(deps, closure):
    """[(project, [repo paths])] in promotion order, the root repo of a project last."""
    out = []
    for project in closure:
        repos = [r for r in deps['order'] if fp.project_of(r) == project]
        root_repo = f'projects/{project}'
        out.append((project, [r for r in repos if r != root_repo] + [r for r in repos if r == root_repo]))
    return out


def project_rows(root, project, role, repos, remote, versions, date, majors):
    """The rows of one project's repos."""
    rows, levels, components = [], [], []
    for path in repos:
        repo = RepoPlan(root, path, project, role, remote, versions)
        is_root = path == f'projects/{project}'
        major = path in majors
        found = repo.state()
        if is_root and (found is None or found['action'] in ('reuse', 'done')):
            found = root_row(repo, found, components, levels, date, major)
        elif found is None:
            if role == 'joined' and not repo.changed():
                found = repo.reuse('unchanged since its version in use (a dependency, BR-17)')
            else:
                found = repo.promote(date, major)
        if not is_root and found['action'] in WRITES + ('reuse',) and found['tag'] != '-':
            name = os.path.relpath(path, f'projects/{project}') if f'projects/{project}' in repos else None
            if name:
                components.append((name, found['label'], found['action'] in WRITES))
                if found['action'] in WRITES:
                    levels.append(new_level(repo, found['tag']))
        rows.append(found)
    return rows


def new_level(repo, tag_name):
    """The bump of a component's new version over its last final version."""
    tag = fv.parse_tag(tag_name)
    final = repo.fmt.last(False)
    return level_between(final.version if final else (0, 0, 0), tag.version) if tag else 'patch'


def root_row(repo, found, components, levels, date, major):
    """The row of a project root repo whose own state asks nothing (developer at qa, at its tagged version commit, or
    ahead with no version commit): promoted when it has commits of its own (a joined one: changed) or its repos'
    versions differ from its last Components table; else the row it had (done) or reused."""
    text = read_blob(repo.repo, repo.dev, CHANGELOG) if repo.dev else None
    previous = previous_components(text)
    marked = [(n, v, previous.get(n) != v if previous else new) for n, v, new in components]
    own = found is None and (repo.role == 'selected' or repo.changed())
    if not own and not any(new for _, _, new in marked):
        return found or repo.reuse('unchanged since its version in use, and so are its repos')
    return repo.promote(date, major, marked, levels)


def plan(root, names, remote='origin', date=None, majors=()):
    """The plan as a dict: the projects (selected or joined, with why), the rows in order, and what stops it."""
    date = date or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    deps = fd.analyze(root, names)
    closure = deps['closure']
    joined = {j['project']: j['because'] for j in deps['joined']}
    listing = fp.build(root, DESTINATION, remote, closure)
    versions = gf.load_flow().versions
    majors = {m if m.startswith('projects/') else f'projects/{m}' for m in majors}
    rows = []
    for project, repos in ordered(deps, closure):
        role = 'joined' if project in joined else 'selected'
        rows += project_rows(root, project, role, repos, remote, versions, date, majors)
    stop = list(listing['stop']) + [f'{r["path"]}: {r["why"]}' for r in rows if r['action'] == 'stop']
    unknown = sorted(majors - {r['path'] for r in rows})
    stop += [f'--major names {m}, which is no repo of this promotion' for m in unknown]
    return {
        'date': date, 'selected': sorted(set(names)), 'joined': joined, 'rows': rows, 'stop': stop, 'remote': remote,
    }  # fmt: skip


def readable(result):
    """The plan as readable lines."""
    lines = [f'promotion {SOURCE} -> {DESTINATION} of {", ".join(result["selected"])} ({result["date"]})']
    for project, because in sorted(result['joined'].items()):
        lines.append(f'joins: {project} ({"; ".join(because)})')
    for r in result['rows']:
        what = {'reuse': f'reuse {r["tag"]}', 'skip': 'left out', 'stop': 'STOP'}.get(r['action'])
        what = what or f'{r["action"]} {r["tag"]}'
        at = f' at {r["sha"][:12]}' if r['sha'] != '-' else ''
        lines.append(f'  {r["path"]} ({r["role"]}): {what}{at}: {r["why"]}')
        if r['components'] != '-':
            lines.append(f'    components: {r["components"]}')
        if r['action'] == 'promote':
            # The proof of /promote qa (BR-3 of git-flow part 2): the difference from qa to developer, once.
            base = f'{result.get("remote", "origin")}/{DESTINATION}'
            lines.append(
                f'    difference: {base}..{r["sha"][:12]} (git -C {r["path"]} diff --stat {base} {r["sha"][:12]}): '
                'its build before the push; the test of the difference runs on the published candidate'
            )
    if result['stop']:
        lines.append('stop: the promotion stops before anything changes:')
        lines += [f'  {item}' for item in result['stop']]
    return lines


def tsv(result):
    """The rows as tab separated lines (the why has no tab)."""
    keys = ('path', 'project', 'role', 'action', 'tag', 'label', 'sha', 'components', 'why')
    return ['\t'.join(str(r[k]).replace('\t', ' ') for k in keys) for r in result['rows']]


# ----- command line -----


def cmd_plan(args):
    """Prints the plan; returns the exit code."""
    if not args.projects:
        raise Usage('plan needs the projects to promote')
    if args.date:
        fv.check_date(args.date)
    result = plan(os.path.abspath(args.root), args.projects, args.remote, args.date, args.major)
    print('\n'.join(tsv(result) if args.tsv else readable(result)))
    if args.tsv and result['stop']:
        print('\n'.join(f'stop: {item}' for item in result['stop']), file=sys.stderr)
    return EXIT_REFUSED if result['stop'] else EXIT_OK


def cmd_repos(args):
    """Prints the repos of the promotion of the projects, in order; returns the exit code."""
    if not args.projects:
        raise Usage('repos needs the projects to promote')
    deps = fd.analyze(os.path.abspath(args.root), args.projects)
    print('\n'.join(path for _, repos in ordered(deps, deps['closure']) for path in repos))
    return EXIT_OK


def cmd_changelog(args):
    """Prints the CHANGELOG.md of a version commit; returns the exit code."""
    text = read_blob(args.repo, args.rev, CHANGELOG)
    if text is None:
        raise Refused(f'no {CHANGELOG} on {args.rev} of {args.repo}')
    components = parse_components(args.components) if args.components is not None else None
    subjects = ()
    if components is None and not has_entries(text):
        reader = fp.ProjectReader(args.repo)
        found = gf.permanent_tip(reader, args.remote, DESTINATION)
        subjects = commit_subjects(reader, args.rev, found[1] if found else None)
    fv.write_text(release_text(text, args.label, args.date, args.major, components, subjects))
    return EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-promote.py', add_help=False)
    sub = parser.add_subparsers(dest='command')
    sub.required = True
    one = sub.add_parser('plan', add_help=False)
    one.add_argument('--root', default=os.path.dirname(HERE))
    one.add_argument('--remote', default='origin')
    one.add_argument('--date')
    one.add_argument('--major', action='append', default=[])
    one.add_argument('--tsv', action='store_true')
    one.add_argument('projects', nargs='*')
    three = sub.add_parser('repos', add_help=False)
    three.add_argument('--root', default=os.path.dirname(HERE))
    three.add_argument('projects', nargs='*')
    two = sub.add_parser('changelog', add_help=False)
    two.add_argument('--repo', required=True)
    two.add_argument('--rev', required=True)
    two.add_argument('--label', required=True)
    two.add_argument('--date', required=True)
    two.add_argument('--major', action='store_true')
    two.add_argument('--components')
    two.add_argument('--remote', default='origin')
    return parser.parse_args(argv)


def main(argv=None):
    """Runs a command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if '--help' in argv or '-h' in argv:
        print(__doc__)
        return EXIT_OK
    try:
        args = parse_args(argv)
        commands = {'plan': cmd_plan, 'repos': cmd_repos, 'changelog': cmd_changelog}
        return commands[args.command](args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())

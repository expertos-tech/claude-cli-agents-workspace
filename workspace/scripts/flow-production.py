"""The production of the git flow (/promote main), computed and never written: the plan of the promotion of the
homologated candidates of qa to main, and the files of the commits it makes (the version commit of main and the
cycle close of qa and developer). Read only: no fetch, no git that writes; scripts/aiwp-cmds.sh promote main (the
version step of the unified command) runs it, writes, pushes and tags.

Usage: python3 -I scripts/flow-production.py plan [--root <workspace>] [--remote <name>] [--date <YYYY-MM-DD>]
                                                  [--rc <repo>=<tag>]... [--tsv] <project>...
       python3 -I scripts/flow-production.py files --repo <path> --rev <commit> --mode final|close --version X.Y.Z
                                                   [--date <YYYY-MM-DD>] [--published <commit>] [--map <spec>]
                                                   --out <folder> [--root <workspace>]
       python3 -I scripts/flow-production.py lockcheck --dir <folder> [--map <spec>] <lockfile>... [--root <workspace>]
       python3 -I scripts/flow-production.py --help

plan        The projects named plus every project they depend on (scripts/flow-deps.py), in promotion order (the
            order of scripts/flow-promote.py repos), and per repo, read from <remote>/qa, <remote>/main and
            <remote>/developer (else the local branches) and the tags, one action. The source of a repo is the
            newest candidate tag qa holds (never the tip of qa: what entered qa after it stays out); --rc
            <repo>=<tag> is the candidate the person confirmed, and any other newest one stops.
  promote   main is in the candidate: a version commit "chore(release): <tag>" on it (the candidate section of
            CHANGELOG.md made final as [X.Y.Z], the references to the dependencies' candidates made final, a project
            root repo's Components table and production versions table), proven, then main fast-forwards to it
            with the final tag.
  join      the first production of a repo whose main holds commits never homologated (on developer, not in qa):
            first a commit with the tree of the candidate whose parents are main and the candidate, then the version
            commit on it; main fast-forwards, no history is rewritten, those commits stay on developer (BR-31).
  tag       main is at the version commit of <tag> (a promotion that stopped after main moved), or the pull request
            of a protected main was merged with the tree of that commit: the tag goes on main.
  done      the final tag of the candidate is on main and qa does not hold it: only the cycle close is left.
  reuse     the candidate is in production and its cycle closed, or qa holds no candidate: nothing moves.
  skip      the repo has no developer, qa or main: left out, said.
  stop      a state no step matches (main holds commits that reached qa after the candidate, or that developer
            lacks; qa not in developer; a final tag main does not hold; a version that goes back; a reference to a
            candidate no final version comes from; a pull request not merged yet; pending work on qa or developer):
            the whole promotion stops before anything changes, naming it.
            Per repo also: proof yes when its full suite runs (the repo changes in this production, or depends on
            one that does, by the graph; never the others; the readable plan names the difference of a repo promoted,
            main..<candidate>, which the plan of the proof reads and whose documents scripts/flow-docs.py proves),
            maps (<dep path>=<rc label>=<final label>;... the candidates of its dependencies that a final version
            comes from) and lock (its lockfiles to regenerate,
            comma separated, or -). --tsv prints for scripts: path, project, role, action, tag, label, sha (promote,
            join: the candidate's commit; tag: main; done, reuse: the final's commit), rc, main, proof, maps, lock
            and why, tab separated.
files       Writes into <folder> the files of a commit on <commit> of a repo that differ from it, and prints one line
            per file ("file<TAB><path>") and per lockfile to regenerate after it ("lock<TAB><path>"). --mode final:
            the version commit of main (above; --date; a cycle whose versions a fix took is released at its highest
            version, the final section saying "Released as <tag>: the candidates <first> to <last>.", the
            candidates of the repository's series below it that the commit holds and no final tag holds, the
            fix's own section as it is: scripts/flow-version.py replaced). --mode close: the cycle close of qa or
            developer: the candidate sections of X.Y.Z become the [X.Y.Z] section of --published (the final's
            commit) with exactly its entries (a grouped cycle, several final sections of it published: all its
            candidate sections become those final sections), every other entry of them goes back to Unreleased (in
            group form: as the group of its section), the references and a root repo's production versions table
            follow main; already closed: nothing.
lockcheck   Exit 1, naming each, when a lockfile of <folder> still holds a candidate of --map.

Exit codes: 0 printed; 1 the promotion stops, or a file the flow cannot update; 2 usage error.
Examples:
  python3 -I scripts/flow-production.py plan acme
  python3 -I scripts/flow-production.py files --repo projects/acme/billing-api --rev v1.1.0-rc.2 --mode final \\
      --version 1.1.0 --date 2026-12-05 --out .work/release-tests/files
"""

import datetime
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


frf = load_sibling('flow-refs.py')
fpm = load_sibling('flow-promote.py')
fd = frf.fd
fp, fv, gf = fd.fp, fd.fp.fv, fd.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

CHANGELOG, README = 'CHANGELOG.md', 'README.md'
PR_PREFIX = 'promote-main/'
JOIN_SUBJECT = 'chore(release): join main to '
COMPONENTS_ENTRY = 'Components: '
PRODUCTION_HEADING = '## Production versions'
WRITES = ('promote', 'join', 'tag')
WAY_DOWN = 'qa is not in developer: a way down is pending; tell the human'
KEYS = ('path', 'project', 'role', 'action', 'tag', 'label', 'sha', 'rc', 'main', 'proof', 'maps', 'lock', 'why')


# ----- the plan -----


class RepoMain:
    """The production of one repo, from its state."""

    def __init__(self, root, path, project, role, remote, versions):
        """Reads the repo: its format and its three permanent branches."""
        self.path, self.project, self.role, self.remote = path, project, role, remote
        self.repo = os.path.join(root, path)
        self.reader = fp.ProjectReader(self.repo)
        self.fmt = fv.tag_format(self.reader.tags(), versions)
        tips = [gf.permanent_tip(self.reader, remote, name) for name in gf.load_flow().chain()]
        self.dev, self.qa, self.main = (t[1] if t else None for t in tips)
        self.row = None

    def make(self, action, why, **fields):
        """The row of this repo."""
        found = dict.fromkeys(KEYS, '-')
        found.update(path=self.path, project=self.project, role=self.role, action=action, why=why, proof='no')
        found.update({k: v for k, v in fields.items() if v})
        found['main'] = self.main or '-'
        self.row = found
        return found

    def tree(self, rev):
        """The tree of a commit."""
        return self.reader.read('rev-parse', f'{rev}^{{tree}}').strip()

    def subject_parents(self, sha):
        """(subject, [parents]) of a commit."""
        out = self.reader.read('log', '-1', '--format=%s%x00%P', sha).strip()
        subject, _, parents = out.partition('\0')
        return subject, parents.split()

    def newest_rc(self):
        """The newest candidate tag qa holds, or None."""
        held = [t for t in self.fmt.tags if t.candidate and self.reader.is_ancestor(f'refs/tags/{t.name}', self.qa)]
        return max(held, key=fv.Tag.key) if held else None

    def finals_of(self, version):
        """The final tags of a version, any prefix; the repo's own prefix first."""
        found = [t for t in self.fmt.tags if not t.candidate and t.version == version]
        return sorted(found, key=lambda t: (t.prefix != self.fmt.prefix, t.name))

    def source_label(self, final):
        """The label of the candidate a final tag comes from: the newest candidate of its version its commit holds."""
        at = self.reader.commit(f'refs/tags/{final.name}')
        held = [
            t for t in self.fmt.tags
            if t.candidate and t.version == final.version and self.reader.is_ancestor(f'refs/tags/{t.name}', at)
        ]  # fmt: skip
        return fpm.label_of(max(held, key=fv.Tag.key).name) if held else None

    def is_version_commit(self, sha, tag, rc_sha):
        """True when sha is the version commit of tag on the candidate (or on the join of main to it), or the last of
        the fixes made on it inside its promotion: commits of one parent each."""
        words = ('log', '--first-parent', '--format=%H%x00%P%x00%s', sha, f'^{rc_sha}')
        for line in self.reader.read(*words).splitlines():
            commit, parents, subject = line.split('\0', 2)
            if subject == f'chore(release): {tag}':
                return self.built_on(commit, tag, rc_sha)
            if len(parents.split()) != 1:
                return False
        return False

    def built_on(self, sha, tag, rc_sha):
        """True when sha alone is the version commit of tag on the candidate, or on the join of main to it."""
        subject, parents = self.subject_parents(sha)
        if subject != f'chore(release): {tag}' or len(parents) != 1:
            return False
        if parents[0] == rc_sha:
            return True
        joined, two = self.subject_parents(parents[0])
        return joined.startswith(JOIN_SUBJECT) and len(two) == 2 and two[1] == rc_sha

    def state(self, pinned=None):
        """The row of the repo's state."""
        missing = [n for n, s in (('developer', self.dev), ('qa', self.qa), ('main', self.main)) if not s]
        if missing:
            return self.make('skip', f'no {", ".join(missing)} (the repo has not adopted the git flow)')
        rc = self.newest_rc()
        finals = self.finals_of(rc.version) if rc else []
        if not finals and not self.reader.is_ancestor(self.qa, self.dev):
            return self.make('stop', WAY_DOWN)
        if not rc:
            final = self.fmt.last(False)
            if final and self.reader.is_ancestor(f'refs/tags/{final.name}', self.main):
                sha = self.reader.commit(f'refs/tags/{final.name}')
                return self.make('reuse', 'qa holds no candidate: nothing homologated', tag=final.name, sha=sha)
            return self.make('skip', 'qa holds no candidate and main no final version: nothing homologated')
        rc_sha = self.reader.commit(f'refs/tags/{rc.name}')
        fields = {'rc': rc.name, 'label': fv.show_version(rc.version)}
        if pinned and pinned != rc.name:
            why = f'the newest candidate of qa is {rc.name}, not {pinned}, the one the person confirmed: tell the human'
            return self.make('stop', why, **fields)
        if finals:
            return self.closed_state(finals[0], fields)
        last = self.fmt.last(False)
        if last and rc.version <= last.version:
            return self.make('stop', f'{rc.name} is not above {last.name}: a version never goes back', **fields)
        fields['tag'] = self.fmt.final_tag(rc.version)
        return self.production_state(rc, rc_sha, fields)

    def closed_state(self, final, fields):
        """The row of a candidate whose final tag exists."""
        at = self.reader.commit(f'refs/tags/{final.name}')
        fields.update(tag=final.name, sha=at)
        if not self.reader.is_ancestor(self.reader.commit(f'refs/tags/{fields["rc"]}'), at):
            why = f'{final.name} exists on another commit ({at[:12]}), not on {fields["rc"]}: a tag is never moved'
            return self.make('stop', f'{why}; tell the human', **fields)
        if not self.reader.is_ancestor(at, self.main):
            why = f'{final.name} exists on {at[:12]}, which main does not hold: a tag is never moved; tell the human'
            return self.make('stop', why, **fields)
        if self.reader.is_ancestor(at, self.qa) and self.reader.is_ancestor(self.qa, self.dev):
            return self.make('reuse', f'{fields["rc"]} is in production as {final.name}, its cycle closed', **fields)
        if not self.only_production(final.name, at):
            return self.make('stop', WAY_DOWN, **fields)
        return self.make('done', f'{final.name} is on main: the cycle close of qa and developer is left', **fields)

    def only_production(self, tag, at):
        """True when what qa holds beyond developer is only the production of tag (a cycle close that stopped
        between qa and developer): qa, or the first parent of its close commit, is in developer or in the final
        commit."""
        tip = self.qa
        subject, parents = self.subject_parents(tip)
        if subject == f'chore(release): close {tag}' and len(parents) == 2 and parents[1] == at:
            tip = parents[0]
        return self.reader.is_ancestor(tip, self.dev) or self.reader.is_ancestor(tip, at)

    def production_state(self, rc, rc_sha, fields):
        """The row of a candidate with no final tag yet."""
        tag = fields['tag']
        after = self.reader.count(self.qa, rc_sha)
        out = f'; qa holds {after} commit(s) after {rc.name}: they stay out' if after else ''
        if self.is_version_commit(self.main, tag, rc_sha):
            return self.make('tag', f'main is at the version commit of {tag}, untagged', sha=self.main, **fields)
        head = self.reader.commit(f'refs/remotes/{self.remote}/{PR_PREFIX}{tag}') if self.remote else None
        if head and self.is_version_commit(head, tag, rc_sha):
            if self.tree(head) == self.tree(self.main):
                why = f'the pull request of {tag} was merged: main holds the tree the proof judged'
                return self.make('tag', why, sha=self.main, **fields)
            if self.reader.is_ancestor(self.main, head):
                why = (
                    f'the pull request of {tag} ({PR_PREFIX}{tag}) waits for its merge: once the person merges it, '
                    '/promote main again tags it and closes the cycle'
                )
                return self.make('stop', why, **fields)
            why = f'main moved since the pull request of {tag} and does not hold its tree: tell the human'
            return self.make('stop', why, **fields)
        if self.reader.is_ancestor(self.main, rc_sha):
            return self.make('promote', f'{rc.name} homologated{out}', sha=rc_sha, **fields)
        if self.reader.is_ancestor(self.main, self.qa):
            why = f'main holds commits that reached qa after {rc.name}, which lacks them: a new candidate first'
            return self.make('stop', why, **fields)
        if self.reader.is_ancestor(self.main, self.dev):
            count = self.reader.count(self.main, rc_sha)
            why = (
                f'the first production: main holds {count} commit(s) never homologated (on developer, not in '
                f'{rc.name}): main is joined to {rc.name} by a commit of its tree, no history rewritten{out}'
            )
            return self.make('join', why, sha=rc_sha, **fields)
        return self.make('stop', 'main holds commits developer lacks (a way down is pending): tell the human', **fields)


def mapping_of(repo):
    """{rc label: final label} of a repo: the candidate each of its final versions comes from, and the one this
    production makes final."""
    found = {}
    for final in (t for t in repo.fmt.tags if not t.candidate):
        label = repo.source_label(final)
        if label:
            found[label] = fv.show_version(final.version)
    row = repo.row
    if row and row['action'] in WRITES and row['rc'] != '-':
        found[fpm.label_of(row['rc'])] = row['label']
    return found


def depends(graph, repo, changed, seen=None):
    """True when the repo depends, directly or not, on a repo of changed."""
    seen = seen if seen is not None else set()
    for dep in graph.get(repo, {}):
        if dep in changed or (dep not in seen and not seen.add(dep) and depends(graph, dep, changed, seen)):
            return True
    return False


def plan(root, names, remote='origin', date=None, pinned=None):
    """The plan as a dict: the projects, the rows in order and what stops it."""
    date = date or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    deps = fd.analyze(root, names)
    closure = deps['closure']
    graph = {r['repo']: r['depends_on'] for r in deps['repos']}
    joined = {j['project']: j['because'] for j in deps['joined']}
    versions = gf.load_flow().versions
    pinned = {(p if p.startswith('projects/') else f'projects/{p}'): t for p, t in (pinned or {}).items()}
    repos = {}
    for project, paths in fpm.ordered(deps, closure):
        for path in paths:
            repo = RepoMain(root, path, project, 'joined' if project in joined else 'selected', remote, versions)
            repo.state(pinned.get(path))
            repos[path] = repo
    changed = {p for p, r in repos.items() if r.row['action'] in WRITES}
    stop = pending(root, remote, closure)
    for path, repo in repos.items():
        row = repo.row
        if row['action'] in WRITES or (row['action'] == 'reuse' and depends(graph, path, changed)):
            row['proof'] = 'yes'
        if row['action'] in WRITES + ('done',):
            linked = set(graph.get(path, {}))
            if path == f'projects/{repo.project}':
                linked |= {p for p, r in repos.items() if r.project == repo.project and p != path}
            spec = [
                f'{p}={rc}={final}' for p in sorted(linked & set(repos)) for rc, final in mapping_of(repos[p]).items()
            ]
            row['maps'] = ';'.join(spec) or '-'
        if row['action'] in ('promote', 'join'):
            row['lock'] = check_refs(root, repo, stop)
    stop += [f'{r.path}: {r.row["why"]}' for r in repos.values() if r.row['action'] == 'stop']
    unknown = sorted(set(pinned) - set(repos))
    stop += [f'--rc names {p}, which is no repo of this promotion' for p in unknown]
    rows = [r.row for r in repos.values()]
    return {'date': date, 'selected': sorted(set(names)), 'joined': joined, 'rows': rows, 'stop': stop}


def pending(root, remote, closure):
    """The pending work on qa and developer of the projects (the close moves developer too)."""
    found = set()
    for to in ('main', 'qa'):
        found.update(fp.build(root, to, remote, closure)['stop'])
    return sorted(found)


def deps_of(root, spec):
    """[Dep] of a --map spec: <dep path>=<rc label>=<final label>;..."""
    maps = {}
    for item in filter(None, (spec or '').replace(';', '\n').split('\n')):
        parts = item.split('=')
        if len(parts) != 3 or not all(parts):
            raise Usage(f'--map takes <dep path>=<rc label>=<final label> items, ; separated: {item}')
        maps.setdefault(parts[0], {})[parts[1]] = parts[2]
    return [frf.Dep(path, frf.provided(root, path), mapping) for path, mapping in sorted(maps.items())]


def check_refs(root, repo, stop):
    """The lockfiles of a repo's candidate to regenerate; the references it cannot update join stop."""
    row = repo.row
    deps = deps_of(root, row['maps'] if row['maps'] != '-' else '')
    if not deps:
        return '-'
    files = frf.repo_files(repo.repo, row['sha'])
    _, problems = frf.rewrite(files, deps, strict=True)
    stop += [f'{repo.path}: {p}' for p in problems]
    return ','.join(frf.stale_lockfiles(files, deps)) or '-'


# ----- the texts of the commits -----


def section_lines(log, section):
    """The lines of a section, its heading included."""
    return log.lines[section.start : section.end]


def close_text(text, published, version):
    """The changelog of qa or developer once version is in production: its candidate sections of version become the
    final section of published (exactly its entries); their other entries go back to Unreleased, after its own.
    A grouped cycle (several final sections of the cycle published, or a final whose title is in bold) closes as a
    whole (close_groups). The final sections it already holds (numbered by a changelog update) take the "Published
    within" line published gives them. Already closed (a final section of version): the text as it is."""
    parsed = fv.parse_version(version)
    log = fv.Changelog(text)
    if log.find('final', version=parsed):
        return text
    return fv.with_within(close_cycle(log, fv.Changelog(published), version), fv.within_lines(published))


def close_cycle(log, pub, version):
    """close_text of the cycle's own sections: those of log (the branch) made final as pub (main) has them."""
    parsed = fv.parse_version(version)
    final = pub.find('final', version=parsed)
    if not final:
        raise Refused(f'the published changelog has no section [{version}]')
    floor = log.newest_final()
    finals = [s for s in pub.sections if s.kind == 'final' and floor < s.version <= parsed]
    if len(finals) > 1 or fv.grouped_title(pub.body(final)) is not None:
        return close_groups(log, pub, finals, version)
    candidates = [s for s in log.sections if s.kind == 'candidate' and s.version == parsed]
    if not candidates:
        raise Refused(f'no candidate section of {version}: this branch never held it')
    left = {}
    for _, entries in fv.categories(pub.body(final)):
        for entry in entries:
            left[entry] = left.get(entry, 0) + 1
    back = []
    for section in candidates:
        for name, entries in fv.categories(log.body(section)):
            for entry in entries:
                if left.get(entry):
                    left[entry] -= 1
                elif not entry[2:].startswith(COMPONENTS_ENTRY):
                    back.append((name, [entry]))
    nl = log.newline
    new = [line.rstrip('\r\n') + nl for line in section_lines(pub, final)]
    indexes = {log.sections.index(s) for s in candidates}
    out = fv.Changelog(fv.rewrite(log, indexes, new, keep_unreleased=True))
    if not back:
        return out.bom + ''.join(out.lines)
    section = out.unreleased()
    body = fv.merged_body(fv.categories(out.body(section)), back, nl)
    lines = out.lines[: section.start + 1] + body + out.lines[section.end :]
    return out.bom + ''.join(lines)


def close_groups(log, pub, finals, version):
    """close_text of a grouped cycle: the candidate sections of the versions of finals (the published final sections
    of the cycle, above the newest final section here, up to version) become those final sections; the entries they
    held that were not published go back to Unreleased: as a group per section (its bold title, the size of its
    version: patch when Z is not 0, else minor) when Unreleased is in group form or empty, else into its categories."""
    versions = {s.version for s in finals}
    candidates = [s for s in log.sections if s.kind == 'candidate' and s.version in versions]
    if not candidates:
        raise Refused(f'no candidate section of the cycle of {version}: this branch never held it')
    left = {}
    for final in finals:
        for _, entries in fv.categories(pub.body(final)):
            for entry in entries:
                left[entry] = left.get(entry, 0) + 1
    back = []
    for section in candidates:
        found = []
        for name, entries in fv.categories(log.body(section)):
            for entry in entries:
                if left.get(entry):
                    left[entry] -= 1
                elif not entry[2:].startswith(COMPONENTS_ENTRY):
                    found.append((name, entry))
        if found:
            back.append((section, found))
    nl = log.newline
    new = [line.rstrip('\r\n') + nl for final in finals for line in section_lines(pub, final)]
    if new and new[-1].strip():
        new.append(nl)
    indexes = {log.sections.index(s) for s in candidates}
    out = fv.Changelog(fv.rewrite(log, indexes, new, keep_unreleased=True))
    if not back:
        return out.bom + ''.join(out.lines)
    draft = fv.Draft(out)
    draft.require()
    if draft.form == 'category':
        flat = [(name, [entry]) for _, found in back for name, entry in found]
        section = out.unreleased()
        body = fv.merged_body(fv.categories(out.body(section)), flat, nl)
        return out.bom + ''.join(out.lines[: section.start + 1] + body + out.lines[section.end :])
    for section, found in back:
        title = fv.grouped_title(log.body(section)) or fv.UNPUBLISHED_TITLE
        size = 'patch' if section.version[2] else 'minor'
        group = next((g for g in draft.groups if g.title == title), None)
        if group is None:
            group = fv.Group(title, size)
            draft.groups.append(group)
        elif size == 'minor':
            group.size = 'minor'
        for name, entry in found:
            group.add(name, [entry], nl)
    return draft.text()


def components_final(text, version, maps):
    """The final section of a root repo with its components' candidates made final ({name: {rc: final}}), in the
    Components table and its entry, the first one (the newest): the entry of an earlier candidate a section renamed in
    place still holds is dropped; a candidate no final comes from stops."""
    log = fv.Changelog(text)
    section = log.find('final', version=fv.parse_version(version))
    if not section:
        return text, []
    rows, lines, entry = [], list(log.lines), False
    for index in range(section.start + 1, section.end):
        line = lines[index]
        cells = [c.strip() for c in line.strip().strip('|').split('|')] if line.lstrip().startswith('|') else []
        if len(cells) >= 2 and cells[0] not in ('Repository', '---') and not set(cells[0]) <= set('-: '):
            final = final_of(cells[0], cells[1], maps)
            lines[index] = line.replace(f'| {cells[1]} |', f'| {final} |', 1)
            rows.append((cells[0], final))
        elif line.lstrip().startswith(f'- {COMPONENTS_ENTRY}'):
            for name, mapping in maps.items():
                for rc, final in mapping.items():
                    line = line.replace(f'{name} {rc}', f'{name} {final}')
            lines[index] = '' if entry else line
            entry = True
    return log.bom + ''.join(lines), rows


def final_of(name, version, maps):
    """The final version of a component's version in a Components table."""
    if not frf.candidate_of(version):
        return version
    final = maps.get(name, {}).get(version)
    if not final:
        raise Refused(f'the Components table names {name} {version}, a candidate no final version comes from')
    return final


def table_rows(lines, start, end):
    """{name: (version, date)} of the rows of a "Production versions" table between two line indexes."""
    rows = {}
    for line in lines[start + 1 : end]:
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if line.startswith('|') and len(cells) == 3 and cells[0] != 'Repository' and not set(cells[0]) <= set('-: '):
            rows[cells[0]] = (cells[1], cells[2])
    return rows


def table_span(lines):
    """The (start, end) line indexes of the "Production versions" section, or (None, len(lines))."""
    start = next((i for i, line in enumerate(lines) if line.rstrip('\r\n') == PRODUCTION_HEADING), None)
    if start is None:
        return None, len(lines)
    return start, next((i for i in range(start + 1, len(lines)) if lines[i].startswith('## ')), len(lines))


def production_table(readme, rows):
    """The README of a root repo with its "Production versions" table, one row per (name, version, date), the
    section replaced in place, or added at the end."""
    readme = readme or ''
    nl = '\r\n' if '\r\n' in readme else '\n'
    lines = readme.splitlines(keepends=True)
    start, end = table_span(lines)
    table = [f'{PRODUCTION_HEADING}{nl}', nl, f'| Repository | Version | Date |{nl}', f'| --- | --- | --- |{nl}']
    table += [f'| {name} | {version} | {date} |{nl}' for name, version, date in rows] + [nl]
    if start is None:
        lines = lines + ([nl] if lines and lines[-1].strip() else [])
        start = end = len(lines)
    return ''.join(lines[:start] + table + lines[end:]).rstrip('\r\n') + nl


def dated_rows(readme, components, date):
    """The (name, version, date) rows of the components: the date a version had kept when it did not change."""
    lines = (readme or '').splitlines(keepends=True)
    start, end = table_span(lines)
    old = table_rows(lines, start, end) if start is not None else {}
    return [(n, v, old[n][1] if old.get(n, (None,))[0] == v else date) for n, v in components]


def copied_table(readme, published):
    """The README of a branch with the "Production versions" rows of the published README; none there: as it is."""
    lines = (published or '').splitlines(keepends=True)
    start, end = table_span(lines)
    if start is None:
        return readme
    return production_table(readme, [(n, v, d) for n, (v, d) in table_rows(lines, start, end).items()])


class TagReads:
    """The tag reads of a repository through gf.Git (fv.Reader's merged, on the git the files read)."""

    def __init__(self, git):
        """Keeps the git."""
        self.git = git

    def names(self, *args):
        """The tag names git tag --list prints with args; raises Refused when git fails."""
        code, out = self.git.run('--no-optional-locks', 'tag', '--list', *args)
        if code != 0:
            raise Refused(f'git tag --list failed in {self.git.repo}')
        return out.split()

    def merged(self, rev):
        """The tag names whose commits rev holds."""
        return self.names('--merged', rev)


def replaced_of(git, rev, version):
    """(labels, prefix, since): the candidates a release of version on rev replaces (fv.replaced_candidates), the
    prefix of the repository's format and the previous final version (fv.previous_final, None for none)."""
    reads = TagReads(git)
    fmt = fv.tag_format(reads.names(), gf.load_flow().versions)
    parsed = fv.parse_version(version)
    return fv.replaced_candidates(reads, fmt, rev, parsed), fmt.prefix, fv.previous_final(reads, fmt, rev, parsed)


def commit_files(args):
    """{path: text} of the files of a commit (final or close) that differ from the revision, and the lockfiles."""
    root = os.path.abspath(args.root)
    git = gf.Git(args.repo)
    rel = os.path.relpath(os.path.abspath(args.repo), root).replace(os.sep, '/')
    project = fp.project_of(rel)
    deps = deps_of(root, args.map)
    text = frf.read_blob(git, args.rev, CHANGELOG)
    if text is None:
        raise Refused(f'no {CHANGELOG} on {args.rev} of {rel}')
    out = {}
    if args.mode == 'final':
        if not args.date:
            raise Usage('--mode final needs --date')
        replaces, prefix, since = replaced_of(git, args.rev, args.version)
        new, _ = fv.to_final(text, args.version, args.date, prefix, replaces, since)
        if rel == f'projects/{project}':
            names = {os.path.relpath(d.path, rel): d.labels for d in deps if d.path.startswith(f'{rel}/')}
            new, rows = components_final(new, args.version, names)
            if rows:
                readme = frf.read_blob(git, args.rev, README)
                out[README] = production_table(readme, dated_rows(readme, rows, args.date))
    else:
        if not args.published:
            raise Usage('--mode close needs --published')
        new = close_text(text, frf.read_blob(git, args.published, CHANGELOG) or '', args.version)
        if rel == f'projects/{project}':
            out[README] = copied_table(frf.read_blob(git, args.rev, README), frf.read_blob(git, args.published, README))
    out[CHANGELOG] = new
    files = frf.repo_files(args.repo, args.rev)
    changed, problems = frf.rewrite(files, deps, strict=args.mode == 'final')
    if problems:
        raise Refused('; '.join(problems))
    out.update(changed)
    current = {p: frf.read_blob(git, args.rev, p) for p in out}
    return {p: t for p, t in out.items() if t is not None and t != current[p]}, frf.stale_lockfiles(files, deps)


# ----- command line -----


def readable(result):
    """The plan as readable lines."""
    lines = [f'promotion qa -> main of {", ".join(result["selected"])} ({result["date"]})']
    for project, because in sorted(result['joined'].items()):
        lines.append(f'joins: {project} ({"; ".join(because)})')
    for r in result['rows']:
        what = {
            'promote': f'promote {r["tag"]} from {r["rc"]}', 'join': f'join, then promote {r["tag"]} from {r["rc"]}',
            'tag': f'tag {r["tag"]}', 'done': f'close {r["tag"]}', 'reuse': f'reuse {r["tag"]}', 'skip': 'left out',
        }.get(r['action'], 'STOP')  # fmt: skip
        at = f' at {r["sha"][:12]}' if r['sha'] != '-' else ''
        lines.append(f'  {r["path"]} ({r["role"]}): {what}{at}: {r["why"]}')
        if r['proof'] == 'yes':
            lines.append('    proof: its full suite (--test, or --untested when it has none)')
        if r['action'] in ('promote', 'join') and r['main'] != '-':
            # What the production takes to main: the diff the plan of the proof reads (BR-4 of git-flow part 2).
            since, to = r['main'][:12], r['sha'][:12]
            lines.append(
                f'    difference: main {since}..{to} (git -C {r["path"]} diff --stat {since} {to}): the plan of the '
                'proof reads it; its documents get the document proof (scripts/flow-docs.py)'
            )
        if r['maps'] != '-' and r['action'] in ('promote', 'join'):
            lines.append(f'    references made final: {r["maps"]}')
        if r['lock'] != '-':
            lines.append(f'    lockfiles to regenerate (--lock <repo>=<command>): {r["lock"]}')
    if result['stop']:
        lines.append('stop: the promotion stops before anything changes:')
        lines += [f'  {item}' for item in result['stop']]
    return lines


def cmd_plan(args):
    """Prints the plan; returns the exit code."""
    if not args.projects:
        raise Usage('plan needs the projects to promote')
    if args.date:
        fv.check_date(args.date)
    pinned = {}
    for item in args.rc:
        repo, sep, tag = item.partition('=')
        if not sep or not repo or not tag:
            raise Usage(f'--rc takes <repo>=<tag>: {item}')
        pinned[repo] = tag
    result = plan(os.path.abspath(args.root), args.projects, args.remote, args.date, pinned)
    if args.tsv:
        print('\n'.join('\t'.join(str(r[k]).replace('\t', ' ') for k in KEYS) for r in result['rows']))
        if result['stop']:
            print('\n'.join(f'stop: {item}' for item in result['stop']), file=sys.stderr)
    else:
        print('\n'.join(readable(result)))
    return EXIT_REFUSED if result['stop'] else EXIT_OK


def cmd_files(args):
    """Writes the files of a commit into --out; returns the exit code."""
    if args.mode not in ('final', 'close'):
        raise Usage('--mode is final or close')
    files, locks = commit_files(args)
    for path, text in sorted(files.items()):
        target = os.path.join(args.out, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'w', encoding='utf-8', newline='') as handle:
            handle.write(text)
        print(f'file\t{path}')
    for path in locks:
        print(f'lock\t{path}')
    return EXIT_OK


def cmd_lockcheck(args):
    """Checks the lockfiles of a checkout; returns the exit code."""
    problems = frf.lockfile_problems(args.dir, args.lockfiles, deps_of(os.path.abspath(args.root), args.map))
    for problem in problems:
        print(problem)
    return EXIT_REFUSED if problems else EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-production.py', add_help=False)
    sub = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    one = sub.add_parser('plan', add_help=False)
    one.add_argument('--remote', default='origin')
    one.add_argument('--date')
    one.add_argument('--rc', action='append', default=[])
    one.add_argument('--tsv', action='store_true')
    one.add_argument('projects', nargs='*')
    two = sub.add_parser('files', add_help=False)
    for option in ('--repo', '--rev', '--mode', '--version', '--out'):
        two.add_argument(option, required=True)
    for option in ('--date', '--published', '--map'):
        two.add_argument(option)
    three = sub.add_parser('lockcheck', add_help=False)
    three.add_argument('--dir', required=True)
    three.add_argument('--map')
    three.add_argument('lockfiles', nargs='*')
    for each in (one, two, three):
        each.add_argument('--root', default=os.path.dirname(HERE))
    return parser.parse_args(argv)


def main(argv=None):
    """Runs a command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or '--help' in argv or '-h' in argv:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        return {'plan': cmd_plan, 'files': cmd_files, 'lockcheck': cmd_lockcheck}[args.command](args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())

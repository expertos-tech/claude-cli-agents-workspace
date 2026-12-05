"""The projects of projects/ as a promotion sees them, read deterministically with no model in the loop: each project,
its repos at any depth (a repo inside another one included), whether it has a root repo, and per repo its versions,
the Unreleased section of its CHANGELOG.md, what there is to promote and the pending work on the source branch. Read
only: no fetch, no git that writes; the same projects/ gives the same output, byte for byte.

Usage: python3 -I scripts/flow-projects.py [--root <workspace>] [--to qa|main] [--remote <name>] [--json]
                                           [<project>...]
       python3 -I scripts/flow-projects.py --help

<project> is the top folder of projects/ holding the source (acme for projects/acme/billing-api): the name of qa/,
done/ and the promotion. A repo's work name is its path below projects/ with / turned into - (acme-billing-api); two
repos listed with the same work name (acme/svc/a-b and acme/svc-a/b) stop the listing, both named (exit 1). A
project has a root repo when projects/<project> is a repo itself. A folder is a repo when it holds a .git entry (a
directory or a file); hidden folders, node_modules and the inside of a link are never walked (scripts/lib/projects.sh).

--to qa (default) promotes developer to qa; --to main promotes qa to main. Per repo:
  versions    the repo's own version format, its last final and candidate tags and the cycle in QA
              (scripts/flow-version.py tags)
  to promote  the commits on <remote>/<source> not on <remote>/<destination> (a branch with no remote-tracking ref is
              read from the local branch; a repo lacking one of them: nothing to compare)
  unreleased  the entries per category of the Unreleased section of CHANGELOG.md on the source, as committed there
  pending     a change not committed in the checkout when it is on the source branch, the commits of the local
              source branch not on <remote>/<source>, or a local source branch never pushed
The remote-tracking refs and the tags are read as they are: this script never fetches, so a tag only on the remote
is unknown: the caller fetches tags first: git fetch --tags <remote> (the branches with them).

A project has something to promote when one of its repos has commits to promote; the others are listed as left out,
with the reason. Naming projects narrows the listing to them and checks them: any pending work in a named project stops
the promotion before anything changes, each item named with its project and repo (exit 1).

--root      the workspace root holding projects/ (default: the folder above scripts/)
--remote    the remote whose tracking refs are read (default origin)
--json      the data as JSON, keys sorted, for scripts

Exit codes: 0 listed (and the named projects have no pending work); 1 a named project not found, two repos with one
work name, or pending work in a named project; 2 usage error.
Examples:
  python3 -I scripts/flow-projects.py
  python3 -I scripts/flow-projects.py --to main --json
  python3 -I scripts/flow-projects.py acme globex
"""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTES = {'qa': 'developer', 'main': 'qa'}
SKIPPED_FOLDERS = ('node_modules',)


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fv = load_sibling('flow-version.py')
gf = fv.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE


# ----- the layout of projects/ -----


def find_repos(root):
    """The repos below <root>/projects, as paths relative to root (projects/...), sorted: every folder at any depth
    holding a .git entry, repos inside repos included, and a link to a repo (listed, never walked); hidden folders and
    node_modules are never walked. projects/ itself is never one."""
    base = os.path.join(root, 'projects')
    found = set()
    for current, folders, files in os.walk(base):
        if current != base and ('.git' in folders or '.git' in files):
            found.add(current)
        walk = []
        for name in sorted(folders):
            full = os.path.join(current, name)
            if name.startswith('.') or name in SKIPPED_FOLDERS:
                continue
            if os.path.islink(full):
                if os.path.exists(os.path.join(full, '.git')):
                    found.add(full)
                continue
            walk.append(name)
        folders[:] = walk
    return sorted(os.path.relpath(p, root).replace(os.sep, '/') for p in found)


def project_of(path):
    """The project of a repo path (projects/acme/billing-api -> acme)."""
    return path.split('/')[1]


def work_name(path):
    """The work name of a repo path: below projects/, with / turned into - (projects/acme/billing-api ->
    acme-billing-api)."""
    return path[len('projects/') :].replace('/', '-')


def check_work_names(repos):
    """Raises Refused naming the repos that share a work name (projects/acme/svc/a-b and projects/acme/svc-a/b)."""
    by_name = {}
    for repo in repos:
        by_name.setdefault(work_name(repo), []).append(repo)
    clashes = [f'{name} ({", ".join(paths)})' for name, paths in sorted(by_name.items()) if len(paths) > 1]
    if clashes:
        raise Refused(f'two repos get the same work name: {"; ".join(clashes)}; rename a folder')


def repo_of(path, repos):
    """The repo a path (relative to the root, projects/...) belongs to: the nearest repo at or above it, or None."""
    best = None
    for repo in repos:
        if (path == repo or path.startswith(repo + '/')) and (best is None or len(repo) > len(best)):
            best = repo
    return best


# ----- reading a repo -----


class ProjectReader(fv.Reader):
    """Reads one repo of projects/ through git, read only."""

    def head_branch(self):
        """The branch the checkout is on, or None when detached."""
        code, out = self.run('--no-optional-locks', 'symbolic-ref', '-q', '--short', 'HEAD')
        return out.strip() if code == 0 and out.strip() else None

    def show(self, ref, path):
        """The text of a file as committed on ref, or None when it is not there."""
        code, out = self.run('--no-optional-locks', 'show', f'{ref}:{path}')
        return out if code == 0 else None

    def changes(self):
        """The changes of the checkout that count against a clean one (git status --porcelain, every untracked file;
        a nested repo it does not ignore and a moved submodule are not changes of it), sorted."""
        code, out = self.run(
            '--no-optional-locks', 'status', '--porcelain', '-z', '--untracked-files=all', '--ignore-submodules=all'
        )
        if code != 0:
            raise Refused(f'git status failed in {self.repo}')
        return parse_status(out, self.repo)


def parse_status(out, repo):
    """The change lines of a git status --porcelain -z output, a nested repo's folder left out, sorted."""
    lines, entries, index = [], out.split('\0'), 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if not entry:
            continue
        if entry[0] in 'RC':
            index += 1
        if entry.startswith('?? ') and entry.endswith('/') and os.path.exists(os.path.join(repo, entry[3:], '.git')):
            continue
        lines.append(entry)
    return sorted(lines)


def read_repo(root, path, to, remote, versions, reader_class=ProjectReader):
    """The state of one repo as a dict: its versions (in its own format; versions holds the defaults of the flow),
    what there is to promote, Unreleased and pending work."""
    source, destination = ROUTES[to], to
    data = {
        'path': path,
        'project': project_of(path),
        'root': path == f'projects/{project_of(path)}',
        'work_name': work_name(path),
    }
    try:
        reader = reader_class(os.path.join(root, path))
        data['versions'] = fv.tag_format(reader.tags(), versions).describe()
        found_source = gf.permanent_tip(reader, remote, source)
        found_destination = gf.permanent_tip(reader, remote, destination)
        data['source'] = found_source[0] if found_source else None
        data['destination'] = found_destination[0] if found_destination else None
        data['to_promote'] = None
        if found_source and found_destination:
            data['to_promote'] = reader.count(found_source[1], found_destination[1])
        data['why_not'] = why_not(found_source, found_destination, source, destination, data['to_promote'])
        data['changelog'], data['unreleased'] = unreleased_of(reader, found_source)
        data['checkout'] = reader.head_branch() or 'detached'
        data['pending'] = pending_of(reader, remote, source, data['checkout'])
        data['error'] = None
    except (Refused, Usage) as error:
        data.update({'error': str(error), 'pending': [f'unreadable: {error}'], 'to_promote': None})
        data['why_not'] = 'the repo cannot be read'
    return data


def why_not(found_source, found_destination, source, destination, count):
    """Why a repo has nothing to promote, or None when it has."""
    if not found_source:
        return f'no {source}'
    if not found_destination:
        return f'no {destination} (the repo has not adopted the flow)'
    if not count:
        return f'{destination} already holds {source}'
    return None


def unreleased_of(reader, found_source):
    """(whether the source has a CHANGELOG.md, the entries per category of its Unreleased section)."""
    text = reader.show(found_source[0], 'CHANGELOG.md') if found_source else None
    if text is None:
        return False, {}
    log = fv.Changelog(text)
    section = log.unreleased()
    cats = fv.categories(log.body(section)) if section else []
    counts = {}
    for name, entries in cats:
        key = name or '(no category)'
        counts[key] = counts.get(key, 0) + len(entries)
    return True, counts


def pending_of(reader, remote, source, checkout):
    """The pending work on the source: changes not committed (checkout on the source), commits not pushed."""
    pending = []
    if checkout == source:
        pending += [f'change not committed: {line}' for line in reader.changes()]
    local = reader.commit(f'refs/heads/{source}')
    tracking = reader.commit(f'refs/remotes/{remote}/{source}') if remote else None
    if local and not tracking:
        pending.append(f'{source} is not on {remote or "a remote"}: never pushed')
    elif local:
        ahead = reader.count(local, tracking)
        if ahead:
            pending.append(f'{ahead} commit(s) of {source} not on {remote}/{source}')
    return pending


# ----- the listing -----


def build(root, to, remote, names=(), reader_class=ProjectReader):
    """The listing as a dict: the route, the projects with something to promote, the ones left out, and, for named
    projects, what stops the promotion; raises Refused naming a project that is not in projects/."""
    repos = find_repos(root)
    projects = sorted({project_of(r) for r in repos})
    unknown = sorted(set(names) - set(projects))
    if unknown:
        raise Refused(f'not a project of projects/: {", ".join(unknown)} (projects: {", ".join(projects) or "none"})')
    chosen = sorted(set(names)) if names else projects
    check_work_names([r for r in repos if project_of(r) in chosen])
    versions = gf.load_flow().versions
    listing = {'route': {'source': ROUTES[to], 'destination': to, 'remote': remote}, 'projects': [], 'left_out': []}
    for name in chosen:
        states = [read_repo(root, r, to, remote, versions, reader_class) for r in repos if project_of(r) == name]
        project = {
            'project': name,
            'root_repo': any(s['root'] for s in states),
            'repos': states,
            'pending': [f'{s["path"]}: {item}' for s in states for item in s['pending']],
        }
        if any(s['to_promote'] for s in states):
            listing['projects'].append(project)
        else:
            reasons = sorted({s['why_not'] for s in states if s['why_not']})
            listing['left_out'].append(dict(project, why='; '.join(reasons) or 'nothing to promote'))
    listing['stop'] = []
    if names:
        for project in listing['projects'] + listing['left_out']:
            listing['stop'] += [f'{project["project"]}: {item}' for item in project['pending']]
        listing['stop'].sort()
    return listing


def repo_line(state):
    """The readable line of a repo."""
    if state['error']:
        return f'    {state["path"]}: {state["error"]}'
    versions = state['versions']
    count = state['to_promote']
    promote = f'{count} commit(s) to promote' if count else state['why_not']
    unreleased = ', '.join(f'{k} {v}' for k, v in sorted(state['unreleased'].items())) or 'none'
    if not state['changelog']:
        unreleased = 'no CHANGELOG.md'
    return (
        f'    {state["path"]}: {promote}; final {versions["last_final"] or "-"}, candidate '
        f'{versions["last_candidate"] or "-"} ({versions["format"]["candidate"]}); Unreleased: {unreleased}'
    )


def readable(listing):
    """The listing as readable lines."""
    route = listing['route']
    lines = [
        f'promotion {route["source"]} -> {route["destination"]} ({route["remote"]} refs as they are, never fetched)'
    ]
    lines.append(f'to promote: {len(listing["projects"])} project(s)')
    for project in listing['projects']:
        lines.append(f'  {project["project"]}' + (' (root repo)' if project['root_repo'] else ''))
        lines += [repo_line(s) for s in project['repos']]
    lines.append(f'left out: {len(listing["left_out"])} project(s)')
    lines += [f'  {p["project"]}: {p["why"]}' for p in listing['left_out']]
    pending = [f'{p["project"]}: {item}' for p in listing['projects'] + listing['left_out'] for item in p['pending']]
    if pending:
        lines.append(f'pending work on {route["source"]}:')
        lines += [f'  {item}' for item in sorted(pending)]
    if listing['stop']:
        lines.append('stop: the promotion stops before anything changes; settle the pending work of each project:')
        lines += [f'  {item}' for item in listing['stop']]
    return lines


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-projects.py', add_help=False)
    parser.add_argument('--root', default=os.path.dirname(HERE))
    parser.add_argument('--to', default='qa', choices=sorted(ROUTES))
    parser.add_argument('--remote', default='origin')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('projects', nargs='*')
    return parser.parse_args(argv)


def main(argv=None, reader_class=ProjectReader):
    """Prints the listing; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if '--help' in argv or '-h' in argv:
        print(__doc__)
        return EXIT_OK
    try:
        args = parse_args(argv)
        if not os.path.isdir(args.root):
            raise Usage(f'--root is not a folder: {args.root}')
        listing = build(args.root, args.to, args.remote, args.projects, reader_class)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED
    if args.json:
        print(json.dumps(listing, indent=2, sort_keys=True))
    else:
        print('\n'.join(readable(listing)))
    return EXIT_REFUSED if listing['stop'] else EXIT_OK


if __name__ == '__main__':
    sys.exit(main())

"""Moves what exists nowhere else from tmp/ to .work/ of a workspace, so tmp/ can be deleted at any time with no loss.

Usage: python3 -I -B scripts/work-folder.py move [--root <workspace root>] [--path <old>[=<new>]]... [--dry-run]
       python3 -I -B scripts/work-folder.py --help

move
        Moves each path given from tmp/<old> to .work/<new>, each folder of .work/ named for what it holds. With no
        --path, the product's map, old under tmp/ -> new under .work/:
          work/merges         -> merges         the lock and log of each merge, promotion and fix
          work                -> clones         the work clones (every entry of tmp/work/ but merges)
          worktrees           -> worktrees      the worktrees
          request.md          -> request.md     the default input of /request
          normalize           -> normalize      the analysis clone and evidence of /normalize-projects
          custom-repos/undone -> undone-repos   the kept .git of a POC or tool put back
          deploy              -> deploy         the checkouts of main of aiwp-cmds.sh deploy, with .binds.compose.yaml
          playground          -> playgrounds    the playgrounds of aiwp-cmds.sh playground
          flow                -> release-tests  the test worktrees of a promotion or a fix (git worktree move)
        <old> is relative to tmp/ and <new> to .work/, each with no .., . and no empty part; <old> alone means
        <old>=<old>, the same name. An <old> of one part may be a wildcard (--path '*.md'): it names each file, or
        link, directly under tmp/ whose name matches, and its <new> is the folder of .work/ they go into
        (--path '*.md=notes': tmp/<name>.md -> .work/notes/<name>.md; alone, tmp/<name>.md -> .work/<name>.md). A path
        inside another path given (work/merges inside work) moves to its own <new> first and is never an entry of the
        other: tmp/work/merges goes to .work/merges, never to .work/clones/merges. A file named by a path given is
        never taken by a wildcard too (request.md before '*.md'). A path missing from tmp/ is skipped, silently.
        A folder moves entry by entry (tmp/work/<entry> to .work/clones/<entry>), so a rerun or a partial state goes on
        from where it is; a file moves alone. A plain folder (no repository, no worktree) is entered the same way, entry
        by entry, when its target is a folder already, or when it holds a worktree of a repository that does not move
        (so that worktree moves alone, below). Any other target that already exists is refused: named in a refused:
        line, left in place, never overwritten. Nothing is deleted: an emptied folder of tmp/ stays. A move across
        file systems is refused too.
        Before moving, it records every git repository involved: each clone inside a moved path (a .git folder), each
        bare repository (a folder with HEAD, config and objects/), and each linked worktree (a .git file) with its
        main repository, which may be in projects/, anywhere else, or itself a moved clone. Then:
          - a worktree that is an entry itself, whose main repository does not move, moves with
            git -C <main> worktree move <old> <new>; when git refuses (a locked worktree, one with submodules), it
            moves by a rename and is repaired right after (git -C <main> worktree repair <new>), as is a worktree
            that moves inside a moved folder or whose main repository moves too;
          - each moved repository gets its local configuration (config, config.worktree, and those of its worktree
            entries) and its objects/info/alternates rewritten: a value that is an absolute path inside a moved path
            (an absolute core.hooksPath, as aiwp-cmds.sh open writes it) points at the new place; then
            git -C <repository> worktree repair <the new path of each of its linked worktrees> when it has any;
          - a .git file that names, by an absolute path, a git folder that moved (no worktree: a separate git
            folder) is pointed at the new place.
        Last, each moved repository and worktree is checked: git status works, its branch (or detached), its hooks
        folder exists when core.hooksPath is set, and a worktree is listed at its new place by git worktree list of
        its main repository. It prints a moved: line per entry, a fixed: line per rewritten value, a repaired: line per
        repair, a check: line per repository or worktree, and an attention: line for anything it could not do or fix.
        In use when moved, it says so in an attention: line that does not fail the run (what runs keeps the old path):
          - a checkout of deploy/ with its <checkout>.binds.compose.yaml next to it, the one a deploy of main keeps
            while a container of the final stack binds a path inside it: redeploy it with /docker-deploy
            (bash scripts/aiwp-cmds.sh deploy <repo> main);
          - a playground of playground/<a>/<b>/ whose playground.json records a process group that still runs: close
            it and start it again (bash scripts/aiwp-cmds.sh playground --stop <target>, then playground <target>).
        A promotion is never running at an update (the session is closed): a worktree of tmp/flow/ left by one moves
        like any other, and the next promotion makes its own again in .work/release-tests/.
        Nothing to move prints nothing. Paths are shown relative to the workspace root when inside it.
        --root <dir>   The workspace root. Default: the folder above scripts/.
        --path <old>[=<new>]
                       A path under tmp/ to move and its place under .work/ (default: the same name); repeat it for
                       several. Default: the product's map above.
        --dry-run      Print the plan (would move:, would refuse:, found: per repository and worktree), change
                       nothing. A stack or playground in use is named in the same attention: line.

aiwp update runs it, the new core's, on every update of a workspace (--root <workspace>), after the core is in place.
Exit codes: 0 everything moved and checked, or nothing to move (a stack or playground in use included); 1 a path refused
or an attention: line of a move, fix or check (the rest still moved); 2 usage error.
Example: python3 -I -B scripts/work-folder.py move --dry-run
         python3 -I -B scripts/work-folder.py move --root ~/acme-workspace
         python3 -I -B scripts/work-folder.py move --root ~/repo --path work/merges=merges --path work=clones \
             --path request.md --path requests --path '*.md=notes'
"""

import argparse
import fnmatch
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
# The product's map, (old under tmp/, new under .work/): what exists nowhere else, and what a running stack,
# playground or promotion uses. work/merges before work, so the locks and logs never land in .work/clones/.
PRODUCT_PATHS = (
    ('work/merges', 'merges'), ('work', 'clones'), ('worktrees', 'worktrees'), ('request.md', 'request.md'),
    ('normalize', 'normalize'), ('custom-repos/undone', 'undone-repos'), ('deploy', 'deploy'),
    ('playground', 'playgrounds'), ('flow', 'release-tests'),
)  # fmt: skip
# The override a deploy of main keeps next to its checkout while a container binds a path inside it (aiwp-cmds.sh).
BINDS_SUFFIX = '.binds.compose.yaml'
# The state file of a playground (playground.py).
PLAYGROUND_STATE = 'playground.json'
SOURCE, TARGET = 'tmp', '.work'
WILDCARDS = '*?['
# Folders never walked for repositories: dependencies, no repository of the workspace lies there.
SKIP_DIRS = frozenset({'node_modules', '.venv'})
GIT_TIMEOUT_SECONDS = 120


class Usage(Exception):
    """A usage error: exit 2."""


def run_git(args, cwd=None):
    """Runs git with the arguments, in cwd (/ when None, so no repository around it counts); returns (code, stdout,
    stderr). A git that cannot run, or runs past the deadline, answers code 127 with the reason."""
    try:
        done = subprocess.run(
            ['git', *args], cwd=cwd or '/', capture_output=True, text=True, check=False, timeout=GIT_TIMEOUT_SECONDS
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return 127, '', str(error)
    return done.returncode, done.stdout, done.stderr


def inside(path, folder):
    """True when path is folder or lies under it (plain string paths, already normalized)."""
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def read_line(path):
    """The first line of a small text file, stripped; None when it cannot be read."""
    try:
        with open(path, encoding='utf-8', errors='replace') as handle:
            return handle.readline().strip()
    except OSError:
        return None


def gitdir_of_file(path):
    """The git folder a .git file names (gitdir: <path>, relative to the file's folder), or None."""
    line = read_line(path)
    if not line or not line.startswith('gitdir:'):
        return None
    target = line[len('gitdir:') :].strip()
    return os.path.normpath(os.path.join(os.path.dirname(path), target))


def is_bare(path):
    """True when a folder is a bare git repository: HEAD and config files and an objects/ folder."""
    return (
        os.path.isfile(os.path.join(path, 'HEAD'))
        and os.path.isfile(os.path.join(path, 'config'))
        and os.path.isdir(os.path.join(path, 'objects'))
    )


def worktree_main(admin):
    """(common git folder, main repository) of a worktree entry <git folder>/worktrees/<name>, or (None, None) when
    the entry is gone or has no commondir (a submodule's git folder). The main repository is the folder that holds
    a .git common folder, else the bare common folder itself."""
    commondir = read_line(os.path.join(admin, 'commondir')) if os.path.isdir(admin) else None
    if not commondir:
        return None, None
    common = os.path.realpath(os.path.join(admin, commondir))
    main = os.path.dirname(common) if os.path.basename(common) == '.git' else common
    return common, main


def linked_worktrees(gitdir):
    """The paths of the linked worktrees of a git folder, read from <gitdir>/worktrees/<name>/gitdir (the worktree's
    .git file), each as [entry, path]."""
    base = os.path.join(gitdir, 'worktrees')
    found = []
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        entry = os.path.join(base, name)
        line = read_line(os.path.join(entry, 'gitdir'))
        if line:
            found.append([os.path.realpath(entry), os.path.dirname(os.path.realpath(os.path.join(entry, line)))])
    return found


def git_args(repo):
    """The git arguments that name a repository: -C <folder>, or --git-dir <folder> for a bare one."""
    return ['--git-dir', repo['gitdir']] if repo['kind'] == 'bare' else ['-C', repo['path']]


def main_args(common, main):
    """The git arguments that name the main repository of a worktree: --git-dir for a bare one, else -C."""
    return ['--git-dir', common] if common == main else ['-C', main]


def group_runs(pid):
    """True when the process group of a pid still exists (signal 0); a group of another user counts as running."""
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def playground_running(folder):
    """The target a playground was started for, when its state file records a process group that still runs, else
    None. The target is the state's own, else <a>/<b> of the folder (final/<repo with -- for />: the repo)."""
    try:
        with open(os.path.join(folder, PLAYGROUND_STATE), encoding='utf-8') as handle:
            state = json.load(handle)
    except (OSError, ValueError):
        return None
    services = state.get('services') if isinstance(state, dict) else None
    pids = [s.get('pid') for s in services if isinstance(s, dict)] if isinstance(services, list) else []
    if not any(isinstance(pid, int) and pid > 0 and group_runs(pid) for pid in pids):
        return None
    target = state.get('target')
    if isinstance(target, str) and target:
        return target
    work, name = os.path.basename(os.path.dirname(folder)), os.path.basename(folder)
    return name.replace('--', '/') if work == 'final' else f'{work}/{name}'


class Mover:
    """One run of move: the plan, the moves, the fixes, the checks and their lines."""

    def __init__(self, root, paths, dry_run=False, runner=run_git, out=None):
        """root: the workspace root; paths: [(old under tmp/, new under .work/)], a plain string meaning the same name
        in both; runner(args, cwd) -> (code, stdout, stderr)."""
        self.given = os.path.abspath(root)
        self.root = os.path.realpath(root)
        self.source, self.target = os.path.join(self.root, SOURCE), os.path.join(self.root, TARGET)
        self.paths = [(rel, rel) if isinstance(rel, str) else tuple(rel) for rel in paths]
        self.dry_run, self.git = dry_run, runner
        self.out = out or sys.stdout
        self.failed = False
        self.moved = []  # [(old, new)] of what moved, absolute real paths
        self.repos = []  # every repository and worktree found: dicts (below)
        self.running = []  # [(path, what it is, what to do)] of a stack or playground in use, found before the moves
        self.mapped = []  # [(source, target)] of the paths given, found under tmp/

    def say(self, kind, text, fails=True):
        """Prints one line; refused and attention lines make the run fail, unless fails is False."""
        if fails and kind in ('refused', 'attention', 'would refuse'):
            self.failed = True
        print(f'{kind}: {text}', file=self.out)

    def shown(self, path):
        """A path as the lines show it: relative to the workspace root when inside it, else absolute."""
        for base in (self.root, self.given):
            if inside(path, base):
                return os.path.relpath(path, base)
        return path

    def items(self):
        """The [(source, target)] the paths name, existing under tmp/: a wildcard expanded to the files it matches, into
        its folder of .work/; a source named by a path given is never taken again by a wildcard, nor twice. A path
        inside another one given comes right before it, so it moves to its own target before the other is entered."""
        named = {os.path.join(self.source, old) for old, _ in self.paths if not any(c in old for c in WILDCARDS)}
        found, taken = [], set()
        for old, new in self.paths:
            if any(char in old for char in WILDCARDS):
                names = sorted(os.listdir(self.source)) if os.path.isdir(self.source) else []
                for name in names:
                    path = os.path.join(self.source, name)
                    if path in named or path in taken or not fnmatch.fnmatchcase(name, old):
                        continue
                    if os.path.islink(path) or not os.path.isdir(path):
                        found.append((path, os.path.join(self.target, name if new == old else os.path.join(new, name))))
                        taken.add(path)
            elif os.path.lexists(os.path.join(self.source, old)) and os.path.join(self.source, old) not in taken:
                found.append((os.path.join(self.source, old), os.path.join(self.target, new)))
                taken.add(os.path.join(self.source, old))
        ordered = []
        for item in found:
            nested = [n for n in found if n not in ordered and n != item and inside(n[0], item[0])]
            nested.sort(key=lambda pair: -len(pair[0]))  # the deepest first: each before the paths that hold it
            ordered += nested + ([item] if item not in ordered else [])
        self.mapped = ordered
        return ordered

    def own_path(self, path):
        """True when a path is the source of one of the paths given (it moves to its own target, never as an entry)."""
        return any(path == source for source, _ in self.mapped)

    def planned(self, path):
        """The target a path under tmp/ goes to by the paths given: the target of the nearest source that holds it."""
        holders = [(source, target) for source, target in self.mapped if inside(path, source)]
        if not holders:
            return path
        source, target = max(holders, key=lambda pair: len(pair[0]))
        return target + path[len(source) :]

    def in_use(self, sources):
        """Records what a running stack or playground uses inside the sources: a checkout of deploy/ kept with its
        override, a playground of playground/<a>/<b>/ with a process group that runs."""
        deploy, playground = os.path.join(self.source, 'deploy'), os.path.join(self.source, 'playground')
        names = sorted(os.listdir(deploy)) if os.path.isdir(deploy) and not os.path.islink(deploy) else []
        for name in names:
            checkout = os.path.join(deploy, name[: -len(BINDS_SUFFIX)])
            if name.endswith(BINDS_SUFFIX) and os.path.isdir(checkout) and self.moving(checkout, sources):
                repo = self.deployed_repo(checkout)
                todo = f'redeploy it with /docker-deploy (bash scripts/aiwp-cmds.sh deploy {repo} main)'
                self.running.append((checkout, 'the checkout of main a running final stack may bind', todo))
        plain = os.path.isdir(playground) and not os.path.islink(playground)
        works = sorted(os.listdir(playground)) if plain else []
        for work in works:
            base = os.path.join(playground, work)
            for name in sorted(os.listdir(base)) if os.path.isdir(base) and not os.path.islink(base) else []:
                folder = os.path.join(base, name)
                target = playground_running(folder) if self.moving(folder, sources) else None
                if target:
                    self.running.append((folder, 'a playground that runs',
                                         'close it and start it again (bash scripts/aiwp-cmds.sh playground --stop '
                                         f'{target}, then bash scripts/aiwp-cmds.sh playground {target})'))  # fmt: skip

    def deployed_repo(self, checkout):
        """The repo of projects/ a checkout of main was cloned from (its origin), or <repo> when it cannot tell."""
        code, url, _ = self.git(['config', '--file', os.path.join(checkout, '.git', 'config'), 'remote.origin.url'])
        projects = os.path.join(self.root, 'projects')
        url = os.path.realpath(url.strip()) if code == 0 and os.path.isabs(url.strip()) else ''
        return os.path.relpath(url, projects) if url and inside(url, projects) and url != projects else '<repo>'

    def tell_in_use(self, planned=False):
        """An attention: line, which does not fail the run, per stack or playground in use that moved (or would)."""
        for path, what, todo in self.running:
            new = self.planned(path) if planned else self.relocate(path)
            if new == path or (planned and os.path.lexists(new)):
                continue
            verb = 'would move' if planned else 'moved'
            self.say('attention', f'{self.shown(new)}: {what}, {verb} from {self.shown(path)} while in use, what runs '
                                  f'still names the old path: {todo}', fails=False)  # fmt: skip

    def walk(self, top):
        """Records the repositories and worktrees under a path (itself included), links not followed; another path
        given inside it is left to its own walk."""
        if os.path.isdir(top) and not os.path.isdir(os.path.join(top, '.git')) and is_bare(top):
            self.repos.append({'kind': 'bare', 'path': top, 'gitdir': top, 'linked': linked_worktrees(top)})
            return
        for folder, dirs, files in os.walk(top):
            if folder != top and self.own_path(folder):
                dirs[:] = []
                continue
            if '.git' in dirs and not os.path.islink(os.path.join(folder, '.git')):
                gitdir = os.path.join(folder, '.git')
                self.repos.append(
                    {'kind': 'clone', 'path': folder, 'gitdir': gitdir, 'linked': linked_worktrees(gitdir)}
                )
            elif folder != top and is_bare(folder):
                self.repos.append(
                    {'kind': 'bare', 'path': folder, 'gitdir': folder, 'linked': linked_worktrees(folder)}
                )
                dirs[:] = []
                continue
            elif '.git' in files:
                self.note_git_file(folder)
            dirs[:] = sorted(d for d in dirs if d != '.git' and d not in SKIP_DIRS)

    def note_git_file(self, folder):
        """Records the .git file of a folder: a worktree with its main repository, else a separate git folder."""
        admin = gitdir_of_file(os.path.join(folder, '.git'))
        admin = os.path.realpath(admin) if admin else None
        common, main = worktree_main(admin) if admin else (None, None)
        if common:
            self.repos.append({'kind': 'worktree', 'path': folder, 'admin': admin, 'common': common, 'main': main})
        else:
            self.repos.append({'kind': 'gitfile', 'path': folder, 'gitdir': admin})

    def moving(self, path, sources):
        """True when a path lies in one of the sources that move."""
        return any(inside(path, source) for source in sources)

    def holds_outside_worktree(self, folder, sources):
        """True when a plain folder (no repository, no worktree itself) holds, out of any repository inside it, a
        worktree whose main repository does not move."""
        roots = [r['path'] for r in self.repos if r['kind'] != 'worktree' and inside(r['path'], folder)]
        for repo in self.repos:
            if repo['kind'] != 'worktree' or not inside(repo['path'], folder) or repo['path'] == folder:
                continue
            if self.moving(repo['main'], sources) or any(inside(repo['path'], r) for r in roots):
                continue
            return True
        return False

    def plan(self, source, target, sources, top=False):
        """[(action, source, target)] for one path: 'enter' a plain folder (no repository, no worktree) to move its
        entries, when it is the path given, when its target is a folder already (a rerun, a partial state) or when it
        holds a worktree whose main repository stays; 'git-move' a worktree whose main repository stays; 'rename'
        anything else; 'refuse' a target that exists."""
        plain = (
            os.path.isdir(source) and not os.path.islink(source) and not any(r['path'] == source for r in self.repos)
        )
        folder = os.path.isdir(target) and not os.path.islink(target)
        if plain and (top or self.holds_outside_worktree(source, sources) or folder):
            if os.path.lexists(target) and not folder:
                return [('refuse', source, target)]
            return [('enter', source, target), *self.entries(source, target, sources)]
        if os.path.lexists(target):
            return [('refuse', source, target)]
        worktree = next((r for r in self.repos if r['kind'] == 'worktree' and r['path'] == source), None)
        if worktree and not self.moving(worktree['main'], sources):
            return [('git-move', source, target)]
        return [('rename', source, target)]

    def entries(self, source, target, sources):
        """The plan of each entry of a folder."""
        steps = []
        for name in sorted(os.listdir(source)):
            if not self.own_path(os.path.join(source, name)):
                steps += self.plan(os.path.join(source, name), os.path.join(target, name), sources)
        return steps

    def relocate(self, path):
        """The place of a path after the moves made (either spelling of the root), or the path itself."""
        for old, new in self.moved:
            for base in dict.fromkeys((self.root, self.given)):
                spelled = os.path.join(base, os.path.relpath(old, self.root))
                if inside(path, spelled):
                    return new + path[len(spelled) :]
        return path

    def run(self):
        """Plans, moves, fixes and checks; returns the exit code."""
        items = self.items()
        if not items:
            return EXIT_OK
        for source, _ in items:
            self.walk(source)
        sources = [source for source, _ in items]
        self.in_use(sources)
        steps = []
        for source, target in items:
            if os.path.islink(source) and os.path.isdir(source):
                steps.append(('link', source, target))
            else:
                steps += self.plan(source, target, sources, top=True)
        if self.dry_run:
            return self.show_plan(steps)
        self.execute(steps)
        if not self.moved:
            return EXIT_FAILED if self.failed else EXIT_OK
        self.fix_repositories()
        self.repair()
        self.check()
        self.tell_in_use()
        return EXIT_FAILED if self.failed else EXIT_OK

    def show_plan(self, steps):
        """--dry-run: the plan only."""
        for action, source, target in steps:
            if action in ('rename', 'git-move'):
                how = ' (git worktree move)' if action == 'git-move' else ''
                self.say('would move', f'{self.shown(source)} -> {self.shown(target)}{how}')
            elif action == 'refuse':
                self.say('would refuse', f'{self.shown(source)}: {self.shown(target)} exists')
            elif action == 'link':
                self.say('attention', f'{self.shown(source)} is a link to a folder: not followed, not moved')
        for repo in self.repos:
            extra = f' of {self.shown(repo["main"])}' if repo['kind'] == 'worktree' else ''
            self.say('found', f'{repo["kind"]} {self.shown(repo["path"])}{extra}')
        self.tell_in_use(planned=True)
        return EXIT_FAILED if self.failed else EXIT_OK

    def execute(self, steps):
        """Makes the moves of the plan."""
        for action, source, target in steps:
            if action == 'link':
                self.say('attention', f'{self.shown(source)} is a link to a folder: not followed, not moved')
            elif action == 'refuse':
                self.say('refused', f'{self.shown(source)}: {self.shown(target)} exists; left in place, nothing lost')
            elif action == 'enter':
                if not self.make_folder(target):
                    self.say('attention', f'{self.shown(source)}: could not make {self.shown(target)}; left in place')
            elif action == 'git-move' and self.git_move(source, target):
                self.done(source, target)
            elif self.rename(source, target):
                self.done(source, target)

    def make_folder(self, path):
        """Makes a folder and its parents; False when it cannot."""
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            return False
        return os.path.isdir(path)

    def git_move(self, source, target):
        """git worktree move of a worktree whose main repository does not move; False when git refuses."""
        worktree = next(r for r in self.repos if r['kind'] == 'worktree' and r['path'] == source)
        if not self.make_folder(os.path.dirname(target)):
            return False
        code, _, error = self.git(
            [*main_args(worktree['common'], worktree['main']), 'worktree', 'move', source, target]
        )
        if code != 0:
            reason = error.strip().splitlines()[-1] if error.strip() else f'exit {code}'
            self.say('note', f'git worktree move {self.shown(source)} refused ({reason}): renamed and repaired instead')
            return False
        worktree['git-moved'] = True
        return True

    def rename(self, source, target):
        """Renames a path to its target, never over an existing one; False, with an attention line, when it cannot."""
        if os.path.lexists(target):
            self.say('refused', f'{self.shown(source)}: {self.shown(target)} exists; left in place, nothing lost')
            return False
        if not self.make_folder(os.path.dirname(target)):
            self.say('attention', f'{self.shown(source)}: could not make {self.shown(os.path.dirname(target))}')
            return False
        try:
            os.rename(source, target)
        except OSError as error:
            self.say('attention', f'{self.shown(source)} not moved ({error.strerror}); left in place, nothing lost')
            return False
        return True

    def done(self, source, target):
        """Records and prints one move."""
        self.moved.append((source, target))
        self.say('moved', f'{self.shown(source)} -> {self.shown(target)}')

    def now(self, repo):
        """Sets the place of a repository or worktree after the moves; True when it moved."""
        new = self.relocate(repo['path'])
        repo['new'] = new
        if 'gitdir' in repo and repo['gitdir']:
            repo['new_gitdir'] = self.relocate(repo['gitdir'])
        return new != repo['path']

    def fix_repositories(self):
        """Rewrites the configuration and alternates of each moved repository, and each .git file that names a moved
        git folder by an absolute path."""
        known = {r['path'] for r in self.repos}
        for repo in list(self.repos):
            for entry, path in repo.get('linked', []):
                if path not in known and os.path.isdir(path):
                    # A linked worktree outside the moved paths: it stays, its main repository may move. One whose
                    # folder is gone (prunable) is git's to prune, not checked here.
                    self.repos.append({'kind': 'worktree', 'path': path, 'admin': entry, 'common': repo['gitdir'],
                                       'main': repo['path'], 'outside': True})  # fmt: skip
                    known.add(path)
        for repo in self.repos:
            moved = self.now(repo)
            if repo['kind'] in ('clone', 'bare') and moved:
                gitdir = repo['new_gitdir']
                files = [os.path.join(gitdir, 'config'), os.path.join(gitdir, 'config.worktree')]
                files += [os.path.join(self.relocate(entry), 'config.worktree') for entry, _ in repo['linked']]
                for name in files:
                    if os.path.isfile(name):
                        self.fix_config(repo, name)
                self.fix_alternates(repo, os.path.join(gitdir, 'objects', 'info', 'alternates'))
            elif repo['kind'] == 'gitfile' and repo['gitdir'] and os.path.isabs(self.raw_gitdir(repo['new'])):
                self.fix_git_file(repo)

    def fix_config(self, repo, name):
        """Points each value of a configuration file that is an absolute path inside a moved path at its new place."""
        code, listing, _ = self.git(['config', '--file', name, '--null', '--list'])
        if code != 0:
            self.say('attention', f'{self.shown(repo["new"])}: {self.shown(name)} could not be read')
            return
        for record in filter(None, listing.split('\0')):
            key, _, value = record.partition('\n')
            new = self.relocate(value) if os.path.isabs(value) else value
            if new == value:
                continue
            code, _, _ = self.git(['config', '--file', name, '--fixed-value', '--replace-all', key, new, value])
            if code == 0:
                self.say('fixed', f'{self.shown(repo["new"])}: {key} -> {self.shown(new)}')
            else:
                self.say('attention', f'{self.shown(repo["new"])}: {key} still names {self.shown(value)}')

    def fix_alternates(self, repo, name):
        """Points each line of objects/info/alternates inside a moved path at its new place."""
        try:
            with open(name, encoding='utf-8') as handle:
                lines = handle.read().splitlines()
        except OSError:
            return
        new = [self.relocate(line) if os.path.isabs(line) else line for line in lines]
        if new == lines:
            return
        try:
            with open(name, 'w', encoding='utf-8') as handle:
                handle.write(''.join(line + '\n' for line in new))
        except OSError:
            self.say('attention', f'{self.shown(repo["new"])}: objects/info/alternates still names a moved path')
            return
        self.say('fixed', f'{self.shown(repo["new"])}: objects/info/alternates')

    @staticmethod
    def raw_gitdir(folder):
        """The path a .git file holds, as written."""
        line = read_line(os.path.join(folder, '.git')) or ''
        return line[len('gitdir:') :].strip() if line.startswith('gitdir:') else ''

    def fix_git_file(self, repo):
        """Points a .git file that names a moved git folder by an absolute path at its new place."""
        written = self.raw_gitdir(repo['new'])
        new = self.relocate(written)
        if new == written:
            return
        try:
            with open(os.path.join(repo['new'], '.git'), 'w', encoding='utf-8') as handle:
                handle.write(f'gitdir: {new}\n')
        except OSError:
            self.say('attention', f'{self.shown(repo["new"])}: its .git file still names {self.shown(written)}')
            return
        self.say('fixed', f'{self.shown(repo["new"])}: .git -> {self.shown(new)}')

    def repair(self):
        """git worktree repair: in each moved repository with linked worktrees, with the new path of each that exists;
        from the main repository of each worktree that moved by a rename while its main repository stayed."""
        for repo in self.repos:
            if repo['kind'] in ('clone', 'bare') and repo['new'] != repo['path'] and repo['linked']:
                paths = [self.relocate(path) for _, path in repo['linked']]
                paths = [path for path in paths if os.path.isdir(path)]
                if paths:
                    self.repair_one(git_args({**repo, 'path': repo['new'], 'gitdir': repo['new_gitdir']}), paths)
        for worktree in self.repos:
            if worktree['kind'] != 'worktree' or worktree.get('git-moved') or worktree['new'] == worktree['path']:
                continue
            if self.relocate(worktree['main']) == worktree['main']:
                self.repair_one(main_args(worktree['common'], worktree['main']), [worktree['new']])

    def repair_one(self, args, paths):
        """One git worktree repair; a repaired: line, or an attention: line naming the worktrees left as they were."""
        code, _, error = self.git([*args, 'worktree', 'repair', *paths])
        where = self.shown(args[1])
        if code == 0:
            self.say('repaired', f'the worktrees of {where}: {", ".join(self.shown(p) for p in paths)}')
        else:
            reason = error.strip().splitlines()[-1] if error.strip() else f'exit {code}'
            self.say('attention', f'git worktree repair in {where} failed ({reason}): run it again by hand')

    def check(self):
        """Checks each repository and worktree that moved, or whose main repository moved."""
        for repo in self.repos:
            if repo['kind'] == 'gitfile':
                continue
            main_moved = repo['kind'] == 'worktree' and self.relocate(repo['main']) != repo['main']
            if repo['new'] == repo['path'] and not main_moved:
                continue
            args = git_args({**repo, 'path': repo['new'], 'gitdir': repo.get('new_gitdir')})
            problems = []
            if repo['kind'] != 'bare':
                code, _, _ = self.git([*args, '-c', 'core.fsmonitor=false', 'status', '--porcelain'])
                if code != 0:
                    problems.append('git status fails')
            code, branch, _ = self.git([*args, 'symbolic-ref', '-q', '--short', 'HEAD'])
            detail = [f'branch {branch.strip()}' if code == 0 and branch.strip() else 'detached']
            if repo['kind'] in ('clone', 'bare'):
                hooks = self.hooks_problem(repo, detail)
                problems += [hooks] if hooks else []
            else:
                problems += self.listed_problem(repo)
            if problems:
                self.say('attention', f'{self.shown(repo["new"])}: {"; ".join(problems)}')
            else:
                self.say('check', f'{self.shown(repo["new"])}: ok ({repo["kind"]}, {", ".join(detail)})')

    def hooks_problem(self, repo, detail):
        """The problem with the hooks folder of a repository, or None; adds it to the detail when set."""
        code, hooks, _ = self.git(['config', '--file', os.path.join(repo['new_gitdir'], 'config'), 'core.hooksPath'])
        hooks = hooks.strip()
        if code != 0 or not hooks:
            return None
        path = hooks if os.path.isabs(hooks) else os.path.join(repo['new'], hooks)
        detail.append(f'hooks {self.shown(path)}')
        return None if os.path.isdir(path) else f'its hooks folder {self.shown(path)} does not exist'

    def listed_problem(self, worktree):
        """[the problem] when the main repository of a worktree does not list it at its new place, else []."""
        main = self.relocate(worktree['main'])
        args = main_args(self.relocate(worktree['common']), main)
        code, listing, _ = self.git([*args, 'worktree', 'list', '--porcelain'])
        paths = {
            os.path.realpath(line[len('worktree ') :]) for line in listing.splitlines() if line.startswith('worktree ')
        }
        if code == 0 and os.path.realpath(worktree['new']) in paths:
            return []
        return [f'git worktree list of {self.shown(main)} does not list it here']


def check_path(rel, under='tmp/', wildcard=True):
    """Refuses a path that is no plain relative path under its folder (absolute, .., an empty part, a wildcard in a
    path of more than one part, or any wildcard where none may be)."""
    parts = rel.split('/')
    if not rel or rel.startswith('/') or any(part in ('', '.', '..') for part in parts):
        raise Usage(f'--path must be a relative path under {under} with no empty part, . or ..: {rel!r}')
    if any(char in rel for char in WILDCARDS) and (len(parts) > 1 or not wildcard):
        where = 'in a path of one part (a name directly under tmp/)' if wildcard else f'in no path under {under}'
        raise Usage(f'--path: a wildcard only {where}: {rel!r}')


def parse_path(given):
    """(old under tmp/, new under .work/) of a --path <old>[=<new>], <old> alone meaning the same name; raises Usage."""
    old, sign, new = given.partition('=')
    if sign and not new:
        raise Usage(f'--path <old>=<new>: <new> is empty: {given!r}')
    check_path(old)
    check_path(new or old, under='.work/', wildcard=not sign)
    return old, new or old


def parse_args(argv):
    """Parses the command line; raises Usage on an error."""
    parser = argparse.ArgumentParser(prog='work-folder.py', add_help=False)
    parser.add_argument('command', choices=['move'])
    parser.add_argument('--root', default=ROOT)
    parser.add_argument('--path', action='append', dest='paths')
    parser.add_argument('--dry-run', action='store_true')
    parser.error = lambda message: (_ for _ in ()).throw(Usage(message))
    args = parser.parse_args(argv)
    if not os.path.isdir(args.root):
        raise Usage(f'--root is not a folder: {args.root}')
    pairs = [parse_path(given) for given in args.paths or []]
    for old, new in pairs:
        if any(o == old and n != new for o, n in pairs):
            raise Usage(f'--path: {old!r} is given with two places under .work/')
    args.pairs = list(dict.fromkeys(pairs))
    return args


def main(argv=None, runner=run_git, out=None):
    """Runs the command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    return Mover(args.root, args.pairs or list(PRODUCT_PATHS), args.dry_run, runner, out).run()


if __name__ == '__main__':
    sys.exit(main())

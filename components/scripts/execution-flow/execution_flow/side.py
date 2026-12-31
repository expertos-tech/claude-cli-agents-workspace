"""One workspace, as its side file (sides/<side>.json) describes it: where things are, and its own commands. The actions
of every flow go through it, and none of them names a path or a command of a workspace.

Example:
    side = Side("/srv/ws", "sides/product.json")
    side.ask("index", "eligible", "add-export").returncode
"""

import json
import os
import re
import shlex
import subprocess

UNKNOWN = 2  # the exit of the index for a name it does not have
WORK = re.compile(r'\.work/clones/(?P<work>[^/\s]+)/')


class SideError(Exception):
    """A command of the workspace that should have worked did not."""


def git(folder, *arguments, check=True):
    """What a git command prints; '' when it fails and check is false."""
    done = subprocess.run(['git', '-C', folder, *arguments], capture_output=True, text=True, check=False)
    if done.returncode and check:
        raise SideError(f'git {" ".join(arguments)}: {done.stderr.strip()}')
    return done.stdout.rstrip() if done.returncode == 0 else ''


def said(done):
    """What a command printed, both ways."""
    return (done.stdout + done.stderr).strip()


class Side:
    """The commands and the places of one workspace."""

    def __init__(self, root, config_path):
        self.root, self.config_path = os.path.abspath(root), os.path.abspath(config_path)
        with open(config_path, encoding='utf-8') as file:
            self.config = json.load(file)
        self.data = self.path(self.config['data'])
        self.entry = self.config['entry']

    def path(self, *names):
        """An absolute path of the workspace."""
        return os.path.join(self.root, *names)

    def run(self, *line, given=None):
        """A program of the workspace, from its root."""
        return subprocess.run(line, cwd=self.root, input=given, capture_output=True, text=True, check=False)

    def ask(self, *arguments):
        """The workspace's command."""
        return self.run(*self.config['command'], *arguments)

    def must(self, *arguments):
        """What the workspace's command prints; SideError when it fails."""
        done = self.ask(*arguments)
        if done.returncode:
            raise SideError(f'{" ".join(arguments)}: {said(done)}')
        return done.stdout

    # the index

    def item(self, kind, name):
        """An item of the index: {"item", "next", ...}, or None when the index does not have it."""
        done = self.ask('index', 'show', f'{kind}:{name}', '--json')
        if done.returncode == UNKNOWN:
            return None
        if done.returncode:
            raise SideError(said(done))
        return json.loads(done.stdout)

    def steps(self, name):
        """The steps of a request."""
        found = self.item('request', name)
        return found['item'].get('steps', []) if found else []

    # the clones

    def works(self):
        """The open clones, as status gives them."""
        out = self.must('status', '--json')
        return json.loads(out[out.index('[') :])

    def repo(self, name):
        """A repository as the commands name it, given with the folder of the projects in front or not."""
        return name.removeprefix(self.config['projects'] + '/').rstrip('/')

    def repositories(self, names):
        """The names that are no repository of the workspace."""
        custom, projects = self.config['custom'], self.config['projects']
        wrong = []
        for name in names:
            path = self.path(name) if name.split('/')[0] == custom else self.path(projects, self.repo(name))
            if not os.path.exists(os.path.join(path, '.git')):
                wrong.append(name)
        return wrong

    def open(self, branch, repositories, *options):
        """Opens the clones of a branch: ('opened', {work, branch, clones}) or ('refused', {why})."""
        done = self.ask('open', branch, *map(self.repo, repositories), *options)
        if done.returncode:
            return 'refused', {'why': said(done)}
        clones = [entry['path'] for entry in self.works() if entry['branch'] == branch]
        if not clones:
            raise SideError(f'open {branch} left no clone: {said(done)}')
        work = WORK.search(clones[0] + '/')['work']
        notes = [line for line in said(done).splitlines() if line.startswith(('attention:', 'warning:'))]
        return 'opened', {'work': work, 'branch': branch, 'clones': clones, 'notes': notes}

    def name_of(self, clone):
        """A clone as the workspace's command names it: <work>/<clone>."""
        return os.path.relpath(clone, self.path(self.config['clones']))

    def base_of(self, clone):
        """The branch a clone goes into."""
        return next(entry['base'] for entry in self.works() if entry['path'] == clone)


def not_clean(clone):
    """Why a clone is not committed and pushed; '' when it is. Pushed is against origin/<its branch> as the clone
    holds it, which the push updates: never @{upstream}, a setting a branch pushed without -u lacks."""
    if git(clone, 'status', '--porcelain'):
        return f'{clone}: there are files not committed'
    branch = git(clone, 'symbolic-ref', '-q', '--short', 'HEAD', check=False)
    if not branch:
        return f'{clone}: HEAD is on no branch'
    remote = f'refs/remotes/origin/{branch}'
    if not git(clone, 'rev-parse', '-q', '--verify', remote, check=False):
        return f'{clone}: the branch {branch} was never pushed'
    ahead = git(clone, 'rev-list', f'{remote}..HEAD').split()
    if ahead:
        return f'{clone}: there are commits not pushed: {" ".join(sha[:12] for sha in ahead)}'
    return ''


def unsettled(clones):
    """What the clones hold that is not committed or not pushed, a line each, for who settles it; [] with nothing."""
    lines = []
    for clone in clones:
        why = not_clean(clone)
        if why:
            lines += [why, *git(clone, 'status', '--porcelain').splitlines()]
            lines += git(clone, 'log', '--format=not pushed: %h %s', 'HEAD', '--not', '--remotes=origin').splitlines()
    return lines


def slug_of(words):
    """Words as a part of a branch or of a file name."""
    return re.sub(r'[^a-z0-9]+', '-', words.lower()).strip('-')


def quoted(*words):
    """Words as one line of the shell."""
    return ' '.join(shlex.quote(word) for word in words)

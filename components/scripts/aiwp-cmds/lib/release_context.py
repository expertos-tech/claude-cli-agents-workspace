"""release_context: the context of one call of the publications (CallContext): the profile (lib/caller.py), its
caller.publication section and the clock of its dates (date), the session and the dry run; the argvs of the programs
it runs (publication.py, workbranch.py, the side's version program), the lock folder, the logs and the programs folder
of a repository, its flow file, the route of a protected branch, a path as said, the order check and the lock options
of a publication.
release.py's Context is this class with under_locks, the run of that same call under the locks of the repositories.

Use alone, with the folder lib/ on sys.path:

    import caller
    import release_context

    ctx = release_context.CallContext(caller.Profile('/srv/ws/profile.json'), '', False, True)
    try:
        log = ctx.log('/srv/ws/projects/billing-api', 'main')  # <locks>/billing-api/promote-main.log
        flow = ctx.flow('/srv/ws/projects/billing-api')  # a flow file for publication.py --flow
    finally:
        ctx.close()  # removes its temporary files
"""

import hashlib
import json
import os
import shlex
import sys
import tempfile

import caller
import order_bridge
from release_basics import Exit, git


class CallContext:
    """One call: the profile, its publication section, the session, the dry run; all of release.py's Context but
    under_locks, the run of that same call under the locks. clock: the clock the versions and a release path's name
    are dated by (release_basics.today), the publication's date, utc when it names none."""

    def __init__(self, profile, session, dry_run, held):
        """Reads the publication section; raises caller.Usage when the profile has none."""
        self.profile, self.session, self.dry_run, self.held = profile, session, dry_run, held
        self.publication = profile.section('publication')
        if not self.publication:
            raise caller.Usage('the profile has no caller.publication: the publications are not set up for it')
        self.root = profile.root
        self.component = os.path.join(profile.scripts, 'publication', 'publication.py')
        self.workbranch_py = os.path.join(profile.scripts, 'workbranch', 'workbranch.py')
        self.by = self.publication['version']['by']
        self.clock = self.publication.get('date') or 'utc'
        self.command = str(profile.data.get('command') or 'aiwp-cmds.sh')
        self.remote = profile.data['remote']
        self.scratch = tempfile.mkdtemp(prefix='aiwp-release-')

    def close(self):
        """Removes the temporary files of this call."""
        for name in os.listdir(self.scratch):
            os.unlink(os.path.join(self.scratch, name))
        os.rmdir(self.scratch)

    def version(self, *words):
        """The argv of the version program of the side, with its mode and arguments."""
        return [*self.profile.argv(self.publication['version']['run']), *words]

    def pub(self, *words):
        """The argv of publication.py."""
        return [sys.executable, '-I', '-B', self.component, *words]

    def workbranch(self, *words):
        """The argv of workbranch.py with the profile and the session."""
        options = ['--profile', self.profile.file] + (['--session', self.session] if self.session else [])
        return [sys.executable, '-I', '-B', self.workbranch_py, *options, *words]

    def lock_dir(self, src):
        """The lock folder of a repository: <locks>/<key> of the root."""
        return lock_folder(self.profile, src)

    def programs(self, src):
        """The folder of the programs a publication of the repository is given by path (its down, close and merge
        files): <locks>/<key>/programs, the same in every call, since publication keeps those paths among the words of a
        publication left halfway, which the next run must give again to finish it."""
        folder = os.path.join(self.lock_dir(src), 'programs')
        os.makedirs(folder, exist_ok=True)
        return folder

    def log(self, src, target='qa'):
        """The log of the promotion of a repository to a target."""
        return os.path.join(self.lock_dir(src), f'promote-{target}.log')

    def flow(self, src):
        """A flow file for the repository: the profile's flow, its remote null when the repository has none."""
        flow = dict(self.publication['flow'])
        if flow.get('remote') and git(src, 'remote', 'get-url', flow['remote']).returncode != 0:
            flow['remote'] = None
        path = os.path.join(self.scratch, f'flow-{hashlib.sha256(src.encode()).hexdigest()[:12]}.json')
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(flow, handle)
        return path

    def pull_request(self, src, promotion=None):
        """The options of the route of a protected branch for publication: --pull-request, a script of this call's
        scratch folder that runs lib/pr_bridge.py with the profile, and --who where the profile names it; none for a
        repository with no remote, nor for a promotion to a target the profile's pull_request_to leaves out (the
        command of today stops there when the remote refuses the push)."""
        flow = self.publication['flow']
        if not flow.get('remote') or git(src, 'remote', 'get-url', flow['remote']).returncode != 0:
            return []
        if promotion is not None and promotion not in self.publication.get('pull_request_to', ('qa', 'main')):
            return []
        path = os.path.join(self.scratch, 'pull-request.sh')
        if not os.path.exists(path):
            bridge = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pr_bridge.py')
            words = [sys.executable, '-I', '-B', bridge, '--profile', self.profile.file]
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('#!/bin/sh\n# The pull-request program of one call of release.py.\nexec '
                             + ' '.join(shlex.quote(word) for word in words) + ' "$@"\n')  # fmt: skip
            os.chmod(path, 0o755)
        who = self.publication.get('who')
        return ['--pull-request', path, *(['--who', who] if who else [])]

    def shown(self, path):
        """A path as said: relative to the root when inside it."""
        real, root = os.path.realpath(path), os.path.realpath(self.root)
        return os.path.relpath(real, root) if real.startswith(root + os.sep) else path

    def orders(self, kind, target, work=None):
        """The order check before anything else; raises caller.Refused when there is none."""
        if self.held or self.dry_run:
            return
        code = order_bridge.check(self.profile, self.component, kind, target, work)
        if code != 0:
            raise Exit(code)

    def lock_words(self, folder):
        """The options of a publication call that takes the lock of a repository itself: none when this call holds the
        locks already (under_locks), where the lock of its own ancestor would refuse it."""
        return [] if self.held else ['--lock', folder, *(['--session', self.session] if self.session else [])]


def lock_folder(profile, src):
    """The lock folder of a repository: <caller.publication.locks>/<key> of the root, the key its path from the root
    with the first folder of the profile's bases left out and "/" written "--", or the root's folder name."""
    root = os.path.realpath(profile.root)
    rel = os.path.relpath(os.path.realpath(src), root)
    if rel == '.':
        key = os.path.basename(root)
    else:
        parts = rel.split(os.sep)
        bases = [base for base in profile.data.get('bases') or [] if base not in ('.', '')]
        if len(parts) > 1 and parts[0] in bases:
            parts = parts[1:]
        key = '--'.join(parts)
    return os.path.join(profile.path(profile.section('publication')['locks']), key)

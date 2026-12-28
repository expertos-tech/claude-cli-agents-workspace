"""Whether a command runs on another machine, or reaches a remote system or acts outside its folder by what it is.

runs_elsewhere(argv) says whether a command runs on another machine or in a container (ssh, mosh, docker exec,
kubectl exec...); reach_reason(argv) why a command reaches a remote system or acts outside its folder (a remote
runner, curl, git push and the other git commands that reach a remote, npm publish, a global install, ln -s), None
when it does not; reaches_out(argv) that answer as a bool; git_reaches(sub, args) the answer for one git subcommand.

Alone, with the folder ./shell-line/ on sys.path:

    from shell_line.remote import reach_reason, reaches_out
    print(reach_reason(['git', '-C', 'src', 'push']))   # git push reaches a remote system or changes how git ...
    print(reaches_out(['npm', 'test']))                 # False
"""

import os
import re

from .operands import first_operand

REMOTE_RUNNERS = frozenset({'ssh', 'mosh'})
# Commands that reach a remote system by what they are, and the subcommands or flags that do for the others.
REMOTE_COMMANDS = frozenset({
    'scp', 'sftp', 'rsync', 'curl', 'wget', 'nc', 'ncat', 'socat', 'telnet', 'ftp', 'lftp', 'twine', 'gh', 'glab',
    'aws', 'az', 'gcloud', 'gsutil', 'kubectl', 'helm', 'docker', 'podman', 'psql', 'mysql', 'mongosh', 'redis-cli',
    'sqlcmd', 'terraform', 'rclone',
})  # fmt: skip
REMOTE_SUBCOMMANDS = {
    'git': {'push', 'fetch', 'pull', 'clone', 'remote', 'config', 'submodule', 'ls-remote', 'send-email', 'send-pack',
            'receive-pack', 'fetch-pack', 'upload-pack', 'upload-archive', 'http-push', 'http-fetch', 'imap-send',
            'daemon', 'svn', 'p4', 'request-pull', 'for-each-repo'},
    'npm': {'publish', 'config', 'login', 'adduser', 'unpublish', 'deprecate', 'owner', 'access', 'token'},
    'yarn': {'publish', 'npm', 'config', 'global'},
    'pnpm': {'publish', 'config'},
    'cargo': {'publish', 'login', 'install', 'yank', 'owner'},
    'mvn': {'deploy'},
    'gradle': {'publish'},
    'poetry': {'publish'},
    'go': {'install'},
    'dotnet': {'nuget'},
}  # fmt: skip
GLOBAL_FLAGS = {
    'npm': ('-g', '--global', '--location=global'),
    'pip': ('--user', '--target', '--prefix', '--root'),
    'pip3': ('--user', '--target', '--prefix', '--root'),
}
# The git subcommands that reach a remote only in some forms, and the word that says so. An option is matched from its
# shortest form git takes (--r for the --remote of archive).
GIT_REMOTE_FORMS = {
    'archive': re.compile(r'--r'),
    'subtree': re.compile(r'(push|pull|add)$'),
    'lfs': re.compile(r'(push|pull|fetch|clone|install|uninstall|update|locks?|unlock|prune)$'),
    'maintenance': re.compile(r'(start|stop|register|unregister)$|(--task=)?prefetch$'),
}
GIT_OPTIONS_WITH_VALUE = ('-C', '-c', '--git-dir', '--work-tree')


def runs_elsewhere(argv):
    """Whether a command runs on another machine or in a container (ssh, mosh, docker exec, kubectl exec...)."""
    name = os.path.basename(argv[0]) if argv else ''
    sub = first_operand(argv[1:]) if len(argv) > 1 else None
    if name in REMOTE_RUNNERS:
        return True
    return (name in ('docker', 'podman', 'nerdctl') and sub in ('exec', 'run')) or (name == 'kubectl' and sub == 'exec')


def git_reaches(sub, args):
    """Whether a git subcommand with its arguments reaches a remote or changes how git reaches one."""
    form = GIT_REMOTE_FORMS.get(sub)
    return (sub in REMOTE_SUBCOMMANDS['git'] or sub.startswith('remote-')
            or form is not None and any(form.match(word) for word in args))  # fmt: skip


def reach_reason(argv):
    """Why a command reaches a remote system or acts outside its folder by what it is, or None."""
    if not argv:
        return None
    name, args = os.path.basename(argv[0]), argv[1:]
    if runs_elsewhere(argv):
        return f'{name} runs on another machine or in a container'
    if name in REMOTE_COMMANDS:
        return f'{name} reaches a remote system'
    if name == 'ln' and any(word in ('-s', '--symbolic') or re.match(r'^-[a-zA-Z]*s', word) for word in args):
        return 'ln -s makes a link that may lead outside the folder'
    if name in GLOBAL_FLAGS and any(word in GLOBAL_FLAGS[name] for word in args):
        return f'{name} installs outside the folder'
    if name == 'git' or name.startswith('git-'):
        rest = [name[len('git-') :], *args] if name != 'git' else list(args)
        while rest and rest[0].startswith('-'):
            word = rest.pop(0)
            if word in GIT_OPTIONS_WITH_VALUE and rest:
                rest.pop(0)
        if rest and git_reaches(rest[0], rest[1:]):
            return f'git {rest[0]} reaches a remote system or changes how git reaches one'
        return None
    if name in REMOTE_SUBCOMMANDS:
        sub = first_operand(args)
        if sub in REMOTE_SUBCOMMANDS[name]:
            return f'{name} {sub} reaches a remote system or acts outside the folder'
    return None


def reaches_out(argv):
    """Whether a command reaches a remote system or acts outside the folder by what it is."""
    return reach_reason(argv) is not None

"""What stands where the old script stood, in the new variant of a scenario: it makes the profile of the fixture it was
copied into, puts the line in the new command's words, and runs the new command (or the component, for what a git hook
runs), one step after the other until one fails."""

import json
import os
import re
import subprocess
import sys
import tempfile
from hashlib import sha256

from . import profiles, translate

FOUND = re.compile(r'leaks found|RuleID|Finding:|tracked by git')


def status_reader(profile, root):
    """status_of for translate: the status of a request in the index file of the fixture."""
    data = profile.get('data_root') or {}
    base = os.path.join(root, data.get('repository', '.'), data.get('path', '.'))
    file = os.path.join(base, profile['requests']['requests'], 'index.json')

    def status_of(name):
        """The status of request:<name>, or None."""
        try:
            with open(file, encoding='utf-8') as handle:
                items = json.load(handle)['items']
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return next((item.get('status') for item in items
                     if item.get('kind') == 'request' and item.get('name') == name), None)  # fmt: skip

    return status_of


def mirror(profile, legacy):
    """Writes the old record's keys beside the new ones in every path of a work, for the programs of today that read
    them (a scenario with "mirror" in the matrix); a path with no record is left."""
    works = os.path.join(profile['root'], profile['works'])
    turned = {new: old for old, new in legacy['keys'].items()}
    for work in sorted(os.listdir(works)) if os.path.isdir(works) else []:
        for name in sorted(os.listdir(os.path.join(works, work))) if os.path.isdir(os.path.join(works, work)) else []:
            path = os.path.join(works, work, name)
            if not os.path.isdir(os.path.join(path, '.git')):
                continue
            lines = (profiles.git_out(path, 'config', '--local', '--get-regexp', r'^branch\.') or '').splitlines()
            held = {}
            for line in lines:
                key, _, value = line.partition(' ')
                branch, _, field = key[len('branch.') :].rpartition('.')
                held.setdefault(branch, {})[field] = value
            for branch, values in held.items():
                if 'base' not in values:
                    continue
                for field, value in {**values, 'branch': branch}.items():
                    if field in turned:
                        profiles.git_out(path, 'config', '--local', f'{legacy["section"]}.{turned[field]}', value)


def run(facts, run_folder, script, argv):
    """Runs one old line with the new command; returns the exit code of the step that failed, or the last one's."""
    root = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(script)), '..'))
    data = '-'
    with open(os.path.join(facts['command'], 'profiles', f'{facts["profile"]}.json'), encoding='utf-8') as handle:
        source = json.load(handle)
    if source['data_root'].get('in') == 'own':
        data = os.path.join(root, source['data_root']['repository'])
    scanner = [*facts['harness'], '_scan', data]
    folder = os.path.join(run_folder, 'p', sha256(root.encode()).hexdigest()[:8])
    os.makedirs(folder, exist_ok=True)
    file = profiles.build(folder, {'command': facts['command'], 'components': facts['components']}, facts['profile'],
                          root, scanner, os.environ)  # fmt: skip
    with open(file, encoding='utf-8') as handle:
        profile = json.load(handle)
    try:
        steps = translate.translate(facts['profile'], argv, status_reader(profile, root))
    except translate.NotYet as error:
        print(f'error: {error} is a publication of the git flow: not in the new command yet (step5)', file=sys.stderr)
        return 2
    programs = {
        translate.COMMAND: ['bash', os.path.join(facts['command'], 'aiwp-cmds.sh'), '--profile', file],
        translate.COMPONENT: ['python3', '-I', '-B', os.path.join(facts['components'], 'workbranch', 'workbranch.py'),
                              '--profile', file],
    }  # fmt: skip
    # The output of a step is read only where a later one needs it (the version commits a prove names): elsewhere it
    # goes out as it comes, its order with stderr kept.
    reads = any(step.program == translate.PROVES for step in steps)
    code, said = 0, ''
    for step in steps:
        calls = translate.proves(said, step.argv) if step.program == translate.PROVES else [step.argv]
        program = programs[translate.COMMAND if step.program == translate.PROVES else step.program]
        for words in calls:
            done = subprocess.run([*program, *words], stdout=subprocess.PIPE if reads else None, check=False)
            if reads:
                sys.stdout.buffer.write(done.stdout)
                sys.stdout.buffer.flush()
                said = done.stdout.decode('utf-8', 'replace')
            one = 128 - done.returncode if done.returncode < 0 else done.returncode
            code = code or one
            # Every prove line of the open runs, as the command of today ran every suite before it refused.
            if code != 0 and step.program != translate.PROVES:
                break
        if code != 0:
            break
    if facts['mirror'] and argv[:1] == ['open']:
        mirror(profile, facts['legacy'])
    return code


def commit_files(repository, revs, folder, label):
    """Writes into folder/label/ each file the commits of revs (the scanner's "<tip> --not <base>...") carry, as their
    tip holds it, and returns their names, sorted; a file the tip no longer holds is left out. A commit no ref names (a
    file scanned before it is committed) is read the same way, so what is scanned is what would be committed."""
    words = revs.split()
    listed = profiles.git_out(repository, 'log', '--format=', '--name-only', *words)
    names = []
    for name in sorted({name for name in (listed or '').splitlines() if name}):
        try:
            done = subprocess.run(['git', '-C', repository, 'cat-file', 'blob', f'{words[0]}:{name}'],
                                  capture_output=True, stdin=subprocess.DEVNULL, check=False)  # fmt: skip
        except OSError:
            continue
        if done.returncode != 0:
            continue
        path = os.path.join(folder, label, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as handle:
            handle.write(done.stdout)
        names.append(name)
    return names


def file_scan(data, repository, revs):
    """The scan of the files a commit of the data root carries, by the stand-ins the suite gives (AIWP_DOCKER answers
    for the engine, AIWP_VALIDATE for the scan); 0 with none given. Exit 1 only with a finding in the output, as the
    product's own scan of those files: a scan that failed with none did not run, exit 2. The files are those the
    commits hold (commit_files), named as the data root's, in a folder of their own."""
    engine, validate = os.environ.get('AIWP_DOCKER'), os.environ.get('AIWP_VALIDATE')
    if engine and subprocess.run([engine, 'info'], capture_output=True, check=False).returncode != 0:
        print('Docker did not respond', file=sys.stderr)
        return 2
    if not validate:
        return 0
    label = os.path.basename(os.path.normpath(data))
    with tempfile.TemporaryDirectory(prefix='parity-scan.') as folder:
        names = commit_files(repository, revs, folder, label)
        if not names:
            return 0
        # Named as the list of the product's own scan of a request (pending_request), so their lines read alike.
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', prefix='aiwp-request-scan.') as handle:
            handle.write(''.join(f'{label}/{name}\n' for name in names))
            handle.flush()
            words = ['bash', validate, '--only', 'secrets', '--path', label, '--files', handle.name]
            done = subprocess.run(words, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  errors='replace', check=False)  # fmt: skip
    sys.stderr.write(done.stdout)
    if done.returncode == 1 and not FOUND.search(done.stdout):
        print('the scan of the files failed with no finding', file=sys.stderr)
        return 2
    return done.returncode


def of_data(data, repository):
    """Whether repository is the data root, or the clone of it workbranch makes inside it (in its git folder) for a
    transition."""
    top, here = os.path.realpath(data), os.path.realpath(repository)
    return here == top or here.startswith(top + os.sep)


def scan(data, repository, revs):
    """The secret scan the generated profile names: the stand-ins of the suite and nothing else (never the real engine).
    A suite that gives none has nothing to find. Exit: 0 clean, 1 a secret, any other: it did not run."""
    if data != '-' and of_data(data, repository):
        code = file_scan(data, repository, revs)
        if code != 0:
            return code
    command = os.environ.get('AIWP_SECRETS_CMD')
    return subprocess.run([command, repository, revs], check=False).returncode if command else 0

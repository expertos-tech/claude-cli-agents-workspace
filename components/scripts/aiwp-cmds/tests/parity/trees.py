"""The programs a run works on, laid out once in the lab: harness/ (this package), command/ and components/ (the new
command and what it calls, copied outside every fixture, file by file as they change), old/ and new/ (the programs of
both sides and their suites as the base commit has them, so a suite runs with the command it was written for, and at
the place of each script under test the instrumented one), bin/ (a docker that is never the real one) and quiet/
(editors and pagers that return at once)."""

import json
import os
import shutil
import subprocess
import sys
import tarfile

from . import lab, suite

BIN, QUIET = 'bin', 'quiet'
PROGRAMS = ('vi', 'vim', 'nano', 'emacs', 'less', 'more')
RETURNS = """#!/usr/bin/env bash
# An editor or a pager named on a line of a scenario: nobody is there to close it.
exit 0
"""
DOCKER = """#!/usr/bin/env bash
# The docker of a scenario whose suite puts none first on its PATH: an engine that answers and holds nothing. What would
# create something is refused: the real engine is never reached.
case "$*" in
  *" up"* | *" build"* | *" run"* | "run "* | "build "* | "pull "* | *" pull"* | "tag "*)
    echo "the parity lab has no Docker: docker $*" >&2
    exit 1
    ;;
esac
exit 0
"""


def copied(source, target, left_out):
    """Copies a folder without the folders left out."""
    shutil.copytree(source, target, symlinks=True, ignore=shutil.ignore_patterns(*left_out))


def archived(repository, base, paths, target):
    """Writes the paths of a commit into a folder."""
    os.makedirs(target)
    pack = f'{target}.tar'
    done = subprocess.run(['git', '-C', repository, 'archive', '--format=tar', '-o', pack, base, '--', *paths],
                          capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False)  # fmt: skip
    if done.returncode != 0:
        raise lab.Refused(f'the programs of {base[:12]} cannot be read: {done.stderr.strip()}')
    with tarfile.open(pack) as handle:
        handle.extractall(target)
    os.unlink(pack)


def harness_argv(folder):
    """The argv of the recorder in the lab."""
    return [sys.executable, '-I', '-B', os.path.join(folder, 'harness', 'parity.py')]


def write_program(path, text):
    """Writes an executable text file over what was there."""
    if os.path.lexists(path):
        os.unlink(path)
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)
    os.chmod(path, 0o755)


def read_text(path):
    """The text of a file; raises Refused when it is not there."""
    try:
        with open(path, encoding='utf-8') as handle:
            return handle.read()
    except OSError as error:
        raise lab.Refused(f'{path}: {error.strerror}') from error


def layout_key(base, sides, tests):
    """What the trees but command/ and components/ are made of: the base, the sides of the matrix and every file of the
    runner (tests: its folder, parity.py and parity/)."""
    pairs = [('base', base.encode()), ('sides', json.dumps(sides, sort_keys=True).encode())]
    pairs.append(('parity.py', lab.read(os.path.join(tests, 'parity.py'))))
    harness = os.path.join(tests, 'parity')
    pairs += [(f'parity/{name}', lab.read(os.path.join(harness, name))) for name in lab.files_below(harness)]
    return lab.digest(pairs)


def build(folder, layout, repository, base, places, sides):
    """Lays out harness/, old/, new/, bin/ and quiet/, unless the lab holds them already for the same key (layout).
    places: command, components and tests, the folders of the new command, of its components and of the runner; sides:
    the sides of the matrix. command/ and components/ are sync_command's."""
    done = os.path.join(folder, 'trees.json')
    held = lab.read_json(done) or {}
    if held.get('key') == layout:
        return
    for name in ('harness', 'old', 'new', BIN, QUIET):
        lab.remove(os.path.join(folder, name))
    os.makedirs(os.path.join(folder, 'harness'))
    shutil.copy2(os.path.join(places['tests'], 'parity.py'), os.path.join(folder, 'harness', 'parity.py'))
    copied(os.path.join(places['tests'], 'parity'), os.path.join(folder, 'harness', 'parity'), ('__pycache__',))
    argv = harness_argv(folder)
    scripts = sorted({side['script'] for side in sides.values()})
    for variant in ('old', 'new'):
        tree = os.path.join(folder, variant)
        archived(repository, base, sorted({path for side in sides.values() for path in side['programs']}), tree)
        for script in scripts:
            path = os.path.join(tree, script)
            text = read_text(path)
            write_program(path, suite.instrumented(text, argv) if variant == 'old' else suite.stand_in(argv))
    for place, programs, text in ((BIN, ('docker',), DOCKER), (QUIET, PROGRAMS, RETURNS)):
        os.makedirs(os.path.join(folder, place))
        for name in programs:
            write_program(os.path.join(folder, place, name), text)
    refresh(folder, repository, base, sides)
    digests = {variant: digest_of(os.path.join(folder, variant)) for variant in ('old', 'new')}
    lab.write_json(done, {**held, 'key': layout, 'base': base, 'trees': digests})


def file_digest(path):
    """The digest of a file (a link: of its target)."""
    data = os.readlink(path).encode() if os.path.islink(path) else lab.read(path)
    return lab.digest([(f'{os.lstat(path).st_mode:o}', data)])


def sources(places):
    """{<part>: (its folder, the folders left out)} of the new command and its components."""
    return {'command': (places['command'], lab.LEFT_OUT),
            'components': (places['components'], (*lab.LEFT_OUT, os.path.basename(places['command'])))}  # fmt: skip


def sync_command(folder, places):
    """Makes the lab's command/ and components/ equal to the work tree's, copying only the files whose digest changed
    and removing those that went; keeps the map {<part>/<path>: digest} in trees.json and returns it. A lab with no map
    (laid out whole before) gets both folders again."""
    done = os.path.join(folder, 'trees.json')
    held = lab.read_json(done) or {}
    if 'files' not in held:
        for part in sources(places):
            lab.remove(os.path.join(folder, part))
    before = held.get('files', {})
    now = {}
    for part, (source, left_out) in sources(places).items():
        for name in lab.files_below(source, left_out):
            rel = f'{part}/{name}'
            now[rel] = file_digest(os.path.join(source, name))
            target = os.path.join(folder, rel)
            if before.get(rel) == now[rel] and os.path.lexists(target):
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if os.path.lexists(target):
                os.unlink(target)
            shutil.copy2(os.path.join(source, name), target, follow_symlinks=False)
    for rel in sorted(set(before) - set(now)):
        if os.path.lexists(os.path.join(folder, rel)):
            os.unlink(os.path.join(folder, rel))
    lab.write_json(done, {**(lab.read_json(done) or {}), 'files': now})
    return now


def current(folder):
    """The map {<part>/<path>: digest} of the lab's command/ and components/: as sync_command kept it, or read now from
    a lab laid out otherwise."""
    kept = (lab.read_json(os.path.join(folder, 'trees.json')) or {}).get('files')
    if kept is not None:
        return kept
    return {f'{part}/{name}': file_digest(os.path.join(folder, part, name))
            for part in ('command', 'components') for name in lab.files_below(os.path.join(folder, part))}  # fmt: skip


def everything(digests):
    """One digest of a whole map: what a run whose reads are unknown depends on."""
    return lab.digest(sorted((rel, digest.encode()) for rel, digest in digests.items()))


def digest_of(tree):
    """A digest of every file of a tree (its path, mode and bytes; a link's target): what a builder may copy into a
    world."""
    pairs = []
    for name in lab.files_below(tree, ('__pycache__',)):
        path = os.path.join(tree, name)
        data = os.readlink(path).encode() if os.path.islink(path) else lab.read(path)
        pairs.append((f'{name} {os.lstat(path).st_mode:o}', data))
    return lab.digest(pairs)


def tree_digest(folder, variant):
    """The digest of a variant's tree, as build kept it in trees.json (made now for a lab laid out otherwise)."""
    kept = (lab.read_json(os.path.join(folder, 'trees.json')) or {}).get('trees', {})
    return kept.get(variant) or digest_of(os.path.join(folder, variant))


def refresh(folder, repository, base, sides):
    """Puts the suites of the base commit, the one of the old command, over what each tree holds at their paths."""
    paths = sorted({path for side in sides.values() for path in side['suites']})
    for variant in ('old', 'new'):
        for path in paths:
            target = os.path.join(folder, variant, path)
            if os.path.isdir(target):
                lab.remove(target)
            elif os.path.lexists(target):
                os.unlink(target)
        staged = os.path.join(folder, f'{variant}.suites')
        lab.remove(staged)
        try:
            archived(repository, base, paths, staged)
        except lab.Refused as error:
            raise lab.Refused(f'the suites cannot be read at {base[:12]}: {error}') from error
        for path in paths:
            source, target = os.path.join(staged, path), os.path.join(folder, variant, path)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(source, target)
        lab.remove(staged)

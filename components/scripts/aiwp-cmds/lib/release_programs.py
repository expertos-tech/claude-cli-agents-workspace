"""release_programs: what a publication of publication.py is given for one repository, written as programs and files:
the close program of a production (--close-program), the merge drivers of its git config (--merge-config), the down
program and the merge drivers and attributes of a fix's way down (--down-program, --merge-config, --merge-attributes),
the version series it carries (--carries); and the document proof of a production and the lockfile command of each
repository.

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import release_programs

    config = release_programs.merge_config(ctx, '/srv/ws/projects/billing-api')  # None when it declares no driver
    words = ['--merge-config', config] if config else []
    words += release_programs.carried_series(ctx, ['v1.4.7'])  # --carries of each series the fix tagged
"""

import hashlib
import json
import os
import re
import shlex

from release_basics import git, shows, today


def lock_commands(ctx, sources, given):
    """The lockfile command of each repository: the ones given (--lock <repo>=<command>, the first of each), over the
    ones an earlier call of this production kept (<lock folder>/promote-main.locks); the given ones kept for the
    next call."""
    found = {}
    for path, src in sources:
        file = os.path.join(ctx.lock_dir(src), 'promote-main.locks')
        try:
            with open(file, encoding='utf-8') as handle:
                kept = json.load(handle)
        except (OSError, ValueError):
            kept = {}
        command = given.get(path) or (kept.get('command') if isinstance(kept, dict) else None)
        if command:
            found[path] = command
            if path in given and not ctx.dry_run:
                os.makedirs(ctx.lock_dir(src), exist_ok=True)
                with open(file, 'w', encoding='utf-8') as handle:
                    json.dump({'command': given[path]}, handle)
    return found


def close_program(ctx, src, row, command):
    """The close program of a repository for publication's --close: a script of the repository's programs folder that
    runs the version program's close with the label, the date, the maps and the lockfile command of its row. A
    production left halfway (the action resume) goes on with the one its first call wrote, so the close commits it
    makes again are those of the record."""
    path = os.path.join(ctx.programs(src), f'close-{hashlib.sha256(src.encode()).hexdigest()[:12]}.sh')
    if row.get('action') == 'resume' and os.path.isfile(path):
        return path
    words = [*ctx.version('close'), '"$1"', '"$2"', '"$3"']
    fixed = [row['label'], today(ctx.clock), row.get('maps') or '-', *([command] if command else [])]
    text = '#!/bin/sh\n# The close program of a production, written by release.py for each call.\nexec ' + ' '.join(
        [shlex.quote(word) if word not in ('"$1"', '"$2"', '"$3"') else word for word in words]
        + [shlex.quote(word) for word in fixed]
    )
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text + '\n')
    os.chmod(path, 0o755)
    return path


def merge_config(ctx, src):
    """The merge drivers the repository declares in its git config (merge.<name>.name and .driver, every name with
    its driver), as a file for publication's --merge-config; None when it declares none."""
    done = git(src, 'config', '--get-regexp', r'^merge\..*\.(name|driver)$')
    found = {}
    for line in done.stdout.splitlines() if done.returncode == 0 else []:
        key, _, value = line.partition(' ')
        name, field = key[len('merge.') :].rsplit('.', 1)
        found.setdefault(name, {})[field] = value
    lines = []
    for name, fields in sorted(found.items()):
        if fields.get('driver'):
            lines += [f'[merge "{name}"]', f'\tname = {fields.get("name") or name}', f'\tdriver = {fields["driver"]}']
    if not lines:
        return None
    path = os.path.join(ctx.scratch, f'merge-{hashlib.sha256(src.encode()).hexdigest()[:12]}.config')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('\n'.join(lines) + '\n')
    return path


def documents(ctx, src, start, commit):
    """The document proof of a version commit (caller.publication.documents), its lines passed through; True when
    it passed, or when the profile names none."""
    words = ctx.publication.get('documents')
    if not words:
        return True
    return shows([*ctx.profile.argv(words), src, start or '-', commit]) == 0


def down_program(ctx, src, tags):
    """The down program of a fix for publication's --down-program: a script of the repository's programs folder that
    runs the profile's fix.down with the fix's tags, the date by the call's clock and the remote; None when the profile
    names none."""
    words = (ctx.publication.get('fix') or {}).get('down')
    if not words or not tags:  # a fix with no tag (an adoption's way down of a commit with none): the merges alone
        return None
    remote = ctx.publication['flow'].get('remote')
    has_remote = remote and git(src, 'remote', 'get-url', remote).returncode == 0
    fixed = [*ctx.profile.argv(words), *[w for tag in tags for w in ('--fix', tag)], '--date', today(ctx.clock),
             *(['--remote', remote] if has_remote else [])]  # fmt: skip
    path = os.path.join(ctx.programs(src), f'down-{hashlib.sha256(src.encode()).hexdigest()[:12]}.sh')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('#!/bin/sh\n# The down program of a fix, written by release.py for each call.\nexec '
                     + ' '.join(shlex.quote(word) for word in fixed) + ' "$@"\n')  # fmt: skip
    os.chmod(path, 0o755)
    return path


def fix_merge_config(ctx, src):
    """The merge drivers of a fix's way down: (the repository's own, merge_config, and the profile's fix.drivers, as
    one file for publication's --merge-config; the paths of fix.drivers as a gitattributes file for its
    --merge-attributes, so a repository whose .gitattributes names no driver merges them too), each None when there is
    none."""
    own = merge_config(ctx, src)
    lines = []
    if own:
        with open(own, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    attributes = []
    for name, driver in sorted(((ctx.publication.get('fix') or {}).get('drivers') or {}).items()):
        attributes += [f'{pattern} merge={name}' for pattern in driver.get('paths') or []]
        if f'[merge "{name}"]' in lines:
            continue
        run = ' '.join(shlex.quote(word) for word in ctx.profile.argv(driver['run']))
        lines += [f'[merge "{name}"]', f'\tname = {driver["name"]}', f'\tdriver = {run} %O %A %B %P']
    if not lines:
        return None, None
    key = hashlib.sha256(src.encode()).hexdigest()[:12]
    path = os.path.join(ctx.programs(src), f'fix-merge-{key}.config')
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write('\n'.join(lines) + '\n')
    if not attributes:
        return path, None
    named = os.path.join(ctx.programs(src), f'fix-merge-{key}.attributes')
    with open(named, 'w', encoding='utf-8') as handle:
        handle.write('\n'.join(attributes) + '\n')
    return path, named


def carried_series(ctx, tags=None):
    """--carries of a fix, a way down and a regularize: one per version series of the profile's fix.carries (a prefix,
    or a list of them, in the order given), so the way down into the lowest branch leaves one descent tag per series;
    none when the profile names none (publication's default then). tags: the fix's own tags, given for a fix and its
    way down: only the series the fix tagged are carried, when it names them (a fix of the maintenance alone leaves
    no product descent tag)."""
    series = (ctx.publication.get('fix') or {}).get('carries') or []
    series = [series] if isinstance(series, str) else list(series)
    if tags:
        series = [prefix for prefix in series if any(re.match(rf'{re.escape(prefix)}\d', tag) for tag in tags)]
    return [word for prefix in series for word in ('--carries', prefix)]

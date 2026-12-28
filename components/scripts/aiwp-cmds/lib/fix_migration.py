"""fix_migration: the migration records of a fix at each point of bugfix, by the profile's words.migration (version,
mode, published, step, outcomes, done; command for bugfix migration): their argv and their run, which never stops a
fix; HOLD, the modes that hold the way down for a path.

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import fix_migration

    mode = fix_migration.migration_point(ctx, 'mode', work, repos, 'fix-qa/login')  # None when there is none
    held = mode in fix_migration.HOLD
"""

import sys

from release_basics import captured


def migration_argv(ctx, mode, *words):
    """The argv of the profile's migration program (words.migration) in a mode, or None when it names none."""
    if 'migration' not in ctx.profile.section('words'):
        return None
    return [*ctx.profile.argv(['@migration']), '--cmd', f'{ctx.command} bugfix migration', *mode.split(), *words]


def migration_point(ctx, mode, work, repos, branch, *words):
    """The migration records of a fix at a point of bugfix (the profile's words.migration: version, published, mode,
    step, outcomes, done), their lines passed through; never a stop. Returns the value of its "mode: " line, else
    None; nothing when the profile names none, in a dry run, or for a fix with no path (a record)."""
    pairs = [word for item, _src in repos if not item.get('record') for word in (item['path'], branch)]
    argv = migration_argv(ctx, mode, work, *words, *pairs)
    if ctx.dry_run or argv is None or not pairs:
        return None
    code, out, err = captured(argv)
    sys.stderr.write(err)
    found = None
    for line in out.splitlines():
        if line.startswith('mode: '):
            found = line.split()[-1]
        else:
            print(line)
    sys.stdout.flush()
    return found if code == 0 else None


HOLD = ('already-fixed', 'mixed', 'adapt')

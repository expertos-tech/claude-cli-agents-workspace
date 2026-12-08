"""Runs a Python script of the workspace with its bytecode kept in <root>/.work/cache/python/: the hooks of
rules/agents/settings.json, scripts/guard-bash.sh, scripts/guard-write.sh and the check of scripts/facade/git run their
script through it. The first call compiles and writes the bytecode, the later ones read it, and a source that changed
is compiled again (Python's own check of the source's time and size). The script itself is cached too, which Python
never does for a file it runs directly, so a large hook script (guard-bash.py) is not compiled at every call.
aiwp update, rollback and repair empty the folder.

The interpreter starts as the caller's command says (python3 -I -B: isolated, nothing written), so its own start
reads and writes nothing in the cache; this runner then turns the cache on (sys.pycache_prefix) for everything imported
after it, the standard library included. The cache never changes what the script decides: a cache folder that is
missing is created, one that cannot be written is only read, a stale file is compiled again, and a file that cannot be
read as bytecode (cut short, or bad data behind a valid header, which Python itself would raise on) is set aside and
the source is compiled instead. With no .work/ folder at <root> (not a workspace, or a test's folder), no cache is used
and nothing is created there. The folder is protected like the merge orders: the guards and the deny rules keep a
session from writing it, so only the hooks fill it.
With the usage log on (.work/usage-log/on of <root>, scripts/usage-log.py) and a pipe or a socket on stdin, as a hook
has, the run is timed, and its script, first word, duration and exit code are appended to the log after it ends (a
failure of the log is dropped); usage-log.py itself and a run with stdin from a file, /dev/null or a terminal (the
check of facade/git) are not timed.

Usage: python3 -I -B scripts/run-cached.py <root> <script> [<arguments>...]
       python3 -I -B scripts/run-cached.py --help
<root>: the workspace root (the hooks give $CLAUDE_PROJECT_DIR); <script>: the Python file to run, with its
<arguments> as its own sys.argv[1:]. It runs as python3 runs a file: __name__ is __main__, __file__ the path given.
Exit: the script's own (its sys.exit, 1 on an uncaught exception); 2 a usage error or a script that cannot be read.
Example: echo '{"tool_input": {"command": "ls"}, "cwd": "."}' \\
           | python3 -I -B scripts/run-cached.py "$PWD" scripts/guard-bash.py "$PWD"
"""

import builtins
import importlib.machinery
import importlib.util
import os
import stat
import sys
import time

CACHE = os.path.join('.work', 'cache', 'python')
USAGE_FLAG = os.path.join('.work', 'usage-log', 'on')
USAGE_SCRIPT = 'usage-log.py'
EXIT_USAGE = 2


def tolerant(original, prefix):
    """Returns the bytecode reader of the import system made tolerant: data it cannot load (marshal raises ValueError,
    EOFError or TypeError on a corrupt file whose header still matches the source) gives the code compiled from the
    source, and a file of the cache that held it is removed, so the next call writes it again."""

    def compile_bytecode(data, name=None, bytecode_path=None, source_path=None):
        """The import system's _compile_bytecode, falling back to the source when the bytecode cannot be loaded."""
        try:
            return original(data, name, bytecode_path, source_path)
        except Exception:  # noqa: BLE001 - any bytecode that cannot be loaded: the source decides
            if source_path is None:
                raise
        if prefix and isinstance(bytecode_path, str) and bytecode_path.startswith(prefix + os.sep):
            try:
                os.unlink(bytecode_path)
            except OSError:
                pass
        with open(source_path, 'rb') as handle:
            source = handle.read()
        return compile(source, source_path, 'exec', dont_inherit=True)

    return compile_bytecode


def use_cache(root):
    """Turns the bytecode cache of <root> on for this process, with the tolerant reader; returns the cache folder, or
    None when <root> holds no .work/ folder (then nothing is cached and the bytecode is read as python3 -B reads it)."""
    prefix = None
    if os.path.isdir(os.path.join(root, '.work')):
        prefix = os.path.join(os.path.realpath(root), CACHE)
        sys.pycache_prefix = prefix
        sys.dont_write_bytecode = False
    external = sys.modules.get('_frozen_importlib_external')
    original = getattr(external, '_compile_bytecode', None)
    if callable(original):
        external._compile_bytecode = tolerant(original, prefix)
    return prefix


def run(script, arguments):
    """Runs <script> as python3 runs a file, its code read through the cache; returns only when the script returns."""
    loader = importlib.machinery.SourceFileLoader('__main__', script)
    try:
        code = loader.get_code('__main__')
    except OSError as exc:
        print(f'error: cannot read {script}: {exc.strerror or type(exc).__name__}', file=sys.stderr)
        return EXIT_USAGE
    module = type(sys)('__main__')
    module.__dict__.update(
        {'__file__': script, '__cached__': None, '__loader__': loader, '__spec__': None, '__builtins__': builtins}
    )
    sys.modules['__main__'] = module
    sys.argv = [script, *arguments]
    exec(code, module.__dict__)  # noqa: S102 - the script of the workspace the caller named, as python3 would run it
    return 0


def hook_timer(root, script):
    """Returns the start time of a run to time: the usage log of <root> is on and stdin is a pipe or a socket (a hook);
    else None. usage-log.py, which writes the log, is never timed."""
    if os.path.basename(script) == USAGE_SCRIPT:
        return None
    try:
        if not os.path.isfile(os.path.join(root, USAGE_FLAG)):
            return None
        mode = os.fstat(0).st_mode
    except (OSError, ValueError):
        return None
    return time.monotonic() if stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode) else None


def exit_code(value):
    """Returns the exit code a SystemExit with this value gives."""
    if value is None:
        return 0
    return value if isinstance(value, int) else 1


def note_hook(root, script, arguments, started, code):
    """Appends the run's duration to the usage log through usage-log.py next to this runner; never raises."""
    try:
        spec = importlib.util.spec_from_file_location(
            'usage_log', os.path.join(os.path.dirname(os.path.abspath(__file__)), USAGE_SCRIPT)
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.note_hook(root, script, arguments, (time.monotonic() - started) * 1000, code)
    except Exception:  # noqa: BLE001, S110 - the log never changes what a hook does
        pass


def timed(root, script, arguments):
    """Runs the script as run() does and, when hook_timer() says so, records its duration in the usage log."""
    started = hook_timer(root, script)
    if started is None:
        return run(script, arguments)
    code = 1
    try:
        code = run(script, arguments)
        return code
    except SystemExit as stop:
        code = exit_code(stop.code)
        raise
    finally:
        note_hook(root, script, arguments, started, code)


def main(argv=None):
    """Entry point; returns the exit code of a script that returns, or of a usage error."""
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] in (['--help'], ['-h']):
        print(__doc__)
        return 0
    if len(argv) < 2 or not argv[0] or not argv[1]:
        print('error: run-cached.py needs the workspace root and the script to run (--help)', file=sys.stderr)
        return EXIT_USAGE
    use_cache(argv[0])
    return timed(argv[0], argv[1], argv[2:])


if __name__ == '__main__':
    sys.exit(main())

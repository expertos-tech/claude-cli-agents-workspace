#!/usr/bin/env python3
"""index: the index of the requests and plans of a data root, with statuses.

Usage:
  index.py --root <data root> [--config <file>] [--dry-run] <command> [<argument>...]
  index.py [--dry-run] merge-driver <base> <ours> <theirs>
  index.py --help

The data root is a folder; its collections are the folders right under it holding an index.json
({"items": [...]}). Each item is a file of the data root recorded with its kind, name, status, its path relative to
the folder above the data root (<data root name>/<file>), its history of moves and its own fields. The kinds, their
statuses (the first is where an item is added), where the file of each status lives and the rules of a start come from
the configuration file (--config, JSON), never from this program.

Commands:
  add <kind> <name> [<field>=<value>...]   records an item in the first status of its kind (config); a value is the
                                           JSON it parses as (true, 3, {...}), else its text
  show <kind>:<name> [--json]              prints the item ({"item": {...}} with --json)
  move <kind>:<name> <status> [--start-anyway]
                                           moves its file and its status (config), appending {from, to} to its
                                           history; --start-anyway: a start by the person's decision, its reasons
                                           printed as "accepted: <reasons>" and kept in that history entry
  set <kind>:<name> <field>=<value>...     sets fields of an item
  eligible <kind>:<name>                   whether it may start (config): exit 0 "eligible: ...", 3 held only by the
                                           person's decision "ask: <kind>:<name>: <reasons>", 1 refused; warnings
                                           ("warning: ...") never hold it
  shape <commit> <kind>:<name>... [--to <status>] [--set <field>]... [--edited]
                                           whether the commit, on its parent, is the move of those items alone: only
                                           their files (a pure rename unless --edited) and their indexes, in those
                                           only their status, path and history and the fields of --set; prints
                                           "shape: ok <sha> (<items>)" or one "FAIL shape: ..." line per problem
  check                                    every index of the data root is well formed, each item once; with
                                           --config also its kind, status, path and file as the layout says
  merge-driver <base> <ours> <theirs>      the git merge driver of an index file (%O %A %B): a three-way merge by
                                           item and field, written to <ours>; a conflict leaves <ours> as it was

Options:
  --root <data root>   the data root (every command but merge-driver)
  --config <file>      the configuration (add, move, eligible; check, optional)
  --dry-run            writes nothing: add, move and set say what they would do, merge-driver prints the merge;
                       the read-only commands run as usual

Exit codes: 0 success; 1 a refusal or a failed check (a conflict of merge-driver); 2 a usage or input error, an item
that is not in the index included; 3 eligible: held only by the person's decision.

Examples:
  index.py --root ./data --config ./index.json add request billing-export ready=true
  index.py --root ./data --config ./index.json eligible request:billing-export
  index.py --root ./data --config ./index.json move request:billing-export doing --start-anyway
  index.py --root ./data shape 3f2a9c1 request:billing-export --to doing
"""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
PACKAGE = 'index_component'


def load():
    """Loads the component's own library from the folder of this file, never from anywhere else."""
    if PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            PACKAGE, os.path.join(HERE, '__init__.py'), submodule_search_locations=[HERE]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[PACKAGE] = module
        spec.loader.exec_module(module)
    return {name: importlib.import_module(f'{PACKAGE}.{name}') for name in
            ('common', 'config', 'store', 'eligible', 'shape', 'merge')}  # fmt: skip


def parse_globals(argv, common):
    """({root, config, dry_run}, command, its arguments) of the command line. Raises a usage error."""
    options = {'root': None, 'config': None, 'dry_run': False}
    rest = list(argv)
    while rest and rest[0].startswith('--'):
        word = rest.pop(0)
        if word in ('--root', '--config'):
            if not rest:
                raise common.usage(f'{word} needs a value')
            options[word[2:]] = rest.pop(0)
        elif word == '--dry-run':
            options['dry_run'] = True
        else:
            raise common.usage(f'unknown option: {word}')
    if not rest:
        raise common.usage('no command (index.py --help)')
    command, args = rest[0], rest[1:]
    if '--dry-run' in args:
        options['dry_run'] = True
        args = [a for a in args if a != '--dry-run']
    return options, command, args


def arity(command, args, low, high=None):
    """Raises a usage error when the command was not given between low and high arguments (high None: no limit)."""
    if len(args) < low or (high is not None and len(args) > high):
        raise MODULES['common'].usage(f'wrong arguments for {command} (index.py --help)')


def needs(options, key, command):
    """The value of a global option the command needs; raises a usage error when it was not given."""
    if not options[key]:
        what = 'the data root' if key == 'root' else 'the configuration: the kinds, statuses and layout'
        raise MODULES['common'].usage(f'{command} needs --{key} <{"data root" if key == "root" else "file"}>, {what}')
    return options[key]


def run(options, command, args):
    """Runs one command: (exit code, stdout lines, stderr lines)."""
    m = MODULES
    common, store = m['common'], m['store']
    if command == 'merge-driver':
        arity(command, args, 3, 3)
        return m['merge'].driver(*args, dry_run=options['dry_run'])
    root = needs(options, 'root', command)
    if not os.path.isdir(root):
        raise common.usage(f'the data root is no folder: {root}')
    cfg = m['config'].load(options['config']) if options['config'] else None
    if command in ('add', 'move', 'eligible'):
        needs(options, 'config', command)
    if command == 'add':
        arity(command, args, 2)
        return 0, store.add(root, cfg, args[0], args[1], args[2:], options['dry_run']), []
    if command == 'show':
        flags = [a for a in args if a.startswith('--')]
        if set(flags) - {'--json'}:
            raise common.usage(f'unknown option of show: {", ".join(sorted(set(flags) - {"--json"}))}')
        specs = [a for a in args if not a.startswith('--')]
        arity(command, specs, 1, 1)
        _, _, item = store.find(root, specs[0])
        if flags:
            return 0, [json.dumps({'item': common.ordered(item)}, ensure_ascii=False)], []
        return 0, [f'{key}: {json.dumps(value, ensure_ascii=False)}' for key, value in common.ordered(item).items()], []
    if command == 'move':
        anyway = '--start-anyway' in args
        words = [a for a in args if a != '--start-anyway']
        if any(w.startswith('--') for w in words):
            raise common.usage(f'unknown option of move: {" ".join(w for w in words if w.startswith("--"))}')
        arity(command, words, 2, 2)
        return 0, store.move(root, cfg, words[0], words[1], anyway, options['dry_run']), []
    if command == 'set':
        arity(command, args, 2)
        return 0, store.set_fields(root, args[0], args[1:], options['dry_run']), []
    if command == 'eligible':
        arity(command, args, 1, 1)
        code, lines, _ = m['eligible'].verdict(root, cfg, args[0])
        said = [line for line in lines if not line.startswith('refused: ')]
        return code, said, [line for line in lines if line.startswith('refused: ')]
    if command == 'shape':
        arity(command, args, 2)
        problems, specs, sha = m['shape'].check(root, args[0], args[1:])
        if problems:
            return 1, problems, []
        return 0, [f'shape: ok {sha[:12]} ({", ".join(specs)})'], []
    if command == 'check':
        arity(command, args, 0, 0)
        problems = store.check(root, cfg)
        return (1, [], problems) if problems else (0, [f'check: ok {store.root_name(root)}'], [])
    raise common.usage(f'unknown command: {command} (index.py --help)')


MODULES = {}


def main(argv):
    """Runs the command line; returns its exit code."""
    if not argv:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if argv[0] in ('--help', '-h'):
        print(__doc__.strip())
        return 0
    try:
        MODULES.update(load())
    except (OSError, ImportError) as error:
        print(f'error: the library of index.py is incomplete in {HERE}: {error}', file=sys.stderr)
        return 2
    common = MODULES['common']
    try:
        options, command, args = parse_globals(argv, common)
        code, out, err = run(options, command, args)
    except common.Failed as error:
        print(str(error), file=sys.stderr)
        return error.code
    except OSError as error:
        print(f'error: {error}', file=sys.stderr)
        return common.EXIT_USAGE
    for line in out:
        print(line)
    for line in err:
        print(line, file=sys.stderr)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

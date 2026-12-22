#!/usr/bin/env python3
"""index: the index of the requests and plans of a data root, with statuses.

Usage:
  index.py --root <data root> [--config <file>] [--dry-run] <command> [<argument>...]
  index.py [--dry-run] merge-driver <base> <ours> <theirs> [<path>]
  index.py --help

The data root is a folder; its collections are the folders right under it holding an index.json
({"items": [...]}). Each item is a file of the data root recorded with its kind, name, status, its path relative to
the folder above the data root (<data root name>/<file>), its history of moves and its own fields. The kinds, their
statuses (the first is where an item is added), where the file of each status lives and the rules of a start come from
the configuration file (--config, JSON), never from this program.

Commands:
  add <kind> <name> [<field>=<value>...]   records an item in the first status of its kind (config); a value is the
                                           JSON it parses as (true, 3, {...}), else its text
  show <kind>:<name> [--json]              prints the item ({"item": {...}} with --json), its steps included
  move <kind>:<name> <status> [--start-anyway | --repair --reason <text>]
                                           moves its file and its status (config), appending {from, to} to its
                                           history; --start-anyway: a start by the person's decision, its reasons
                                           printed as "accepted: <reasons>" and kept in that history entry;
                                           --repair: the kind's repair move (config) of an item with a step not done,
                                           "repair": true and the reason kept in that history entry
  set <kind>:<name> <field>=<value>...     sets fields of an item
  set <kind>:<name> --step <id> <field>=<value>...
                                           sets fields of one step of the item (config: the step statuses); an
                                           unknown step: exit 2
  eligible <kind>:<name>                   whether it may start (config): exit 0 "eligible: ...", 3 held only by the
                                           person's decision "ask: <kind>:<name>: <reasons>", 1 refused; warnings
                                           ("warning: ...") never hold it
  shape <commit> <kind>:<name>... [--to <status> | --to <kind>=<status>]... [--set <field>]...
        [--edited | --add] [--new-file <path>]... [--references <substitute>] [--repair] [--root-only]
                                           whether the commit, on its parent, is the move of those items alone: only
                                           their files (a pure rename unless --edited) and their indexes, in those
                                           only their status, path and history and the fields of --set (in the
                                           item, or a text in the history entry of the move: a drop's reason and
                                           by); --to <kind>=<status>: the status of the items of that kind; --add:
                                           the items are new, added with their files and nothing else; --new-file:
                                           a file of the data root the commit may add, absent before it;
                                           --references (one item, a drop --by <substitute>): the after and notWith
                                           of other items, in any index, changed exactly as that drop moves them, and
                                           nothing else of them; --repair (a move --repair): each item moves, the
                                           history entry of the move holding "repair": true and a reason (a
                                           non-empty text); --root-only: a path
                                           outside the data root the commit changed is not judged (a version
                                           commit); prints "shape: ok <sha> (<items>)" or one "FAIL shape: ..."
                                           line per problem
  check                                    every index of the data root is well formed, each item once; with
                                           --config also its kind, status, path and file as the layout says
  merge-driver <base> <ours> <theirs> [<path>]
                                           the git merge driver of an index file (%O %A %B, and %P, the file's
                                           path, accepted and ignored): a three-way merge by item and field, written
                                           to <ours>; a conflict leaves <ours> as it was
  status [--works <json>] [--language <l>] the board (config): each kind, each status with its count and items, the
                                           works linked to each ({"<work>": "<kind>:<name>"}, or a list of
                                           {"work", "request", "clones"?, "sessions"?}: "<work> (<session>, ...)"),
                                           "next: <spec>|none"; the words in the configuration's labels for <l>
  list [--status <s>] [--kind <k>]         "<kind>:<name> <status>" of each item (config), filtered
  next                                     the item to start next (config): the first eligible item of a kind with
                                           start rules, in its first status, by the start order; "held: ..." lines
                                           for those held on the way, then "next: <kind>:<name>" (exit 0) or
                                           "next: none" (exit 1)
  history <kind>:<name>                    one line per move: "<from> -> <to>[; <field>: <value>]..."
  steps-left <kind>:<name>                 "<id> <status>" of each step not done (config); exit 1 when any, 0 none
  steps-reset <kind>:<name> [--keep <id>...]
                                           puts back to the first step status every done step not kept, its base and
                                           sha removed (config)
  repairs                                  "<kind>:<name> <from> -> <to>: <reason>" of each move made by --repair
  archive [--<kind>s]... [--days <n> [--today <yyyy-mm-dd>]]
                                           moves to its kind's archive status every item in one of its final
                                           statuses (config: archive), of the kinds given (--requests, --plans...) or
                                           of every kind with an archive rule; --days: only those whose file git
                                           added at its path more than <n> days before today; the commit is the
                                           caller's
  drop <kind>:<name> [--reason <text>] [--by <substitute>]
                                           moves the item to its kind's drop status (config), the reason and the
                                           substitute (<name> of the same kind, or <kind>:<name>) kept in that
                                           history entry when given; with --by, every other item whose after or
                                           notWith names it names the substitute instead, the same kind of link (one
                                           entry when it named both: the stronger, required over suggested; the
                                           substitute itself only loses it), one line each "moved: <kind>:<name>
                                           <after|notWith> <dropped> -> <substitute>"; with no --by they stay
  reached <status> --at <repository>=<rev>[,...] [--left] [--in <commit>] [--json]
                                           the items of the status right before <status> whose recorded commits
                                           (their "repos") every repository named holds; a repository is the
                                           repository's own name (--repo-name) or the path of a git repository;
                                           "<kind>:<name>" lines, or {"items": [...]} with --json; --left: then each
                                           other item of that status, "<kind>:<name> stays: <why>" ("left":
                                           [{"item", "why"}] with --json); --in: the index as that commit holds it,
                                           read from git, not the files on disk

Options:
  --root <data root>   the data root (every command but merge-driver)
  --config <file>      the configuration (add, move, eligible, status, list, next, steps-left, steps-reset,
                       set --step, repairs, archive, drop, reached; check, optional)
  --dry-run            writes nothing: add, move, set, steps-reset, archive and drop say what they would do,
                       merge-driver prints the merge; the read-only commands run as usual
  --hint <key>=<command>
                       the command a hint names, {spec} and {name} replaced; keys: start (after next and status's
                       next item), steps (after steps-left with steps left); with none, no hint is printed
  --group <alias>      the name the status board gives the data root (default: its folder's name)
  --repo-name <name>   the repository's own name, as reached --at and the items' repos name it (default: the folder
                       name of the git repository holding the data root)

Exit codes: 0 success; 1 a refusal or a failed check (a conflict of merge-driver; steps-left with steps left; next
with none); 2 a usage or input error, an item that is not in the index included; 3 eligible: held only by the
person's decision.

Examples:
  index.py --root ./data --config ./index.json add request billing-export ready=true
  index.py --root ./data --config ./index.json eligible request:billing-export
  index.py --root ./data --config ./index.json move request:billing-export doing --start-anyway
  index.py --root ./data shape 3f2a9c1 request:billing-export --to doing
  index.py --root ./data --config ./index.json drop request:billing-export --by billing-export-v2
  index.py --root ./data shape 3f2a9c1 request:billing-export --to dropped --set reason --set by \
    --references billing-export-v2
  index.py --root ./data --config ./index.json set request:billing-export --step s1 status=done
  index.py --root ./data shape 3f2a9c1 request:billing-export --to doing --repair
  index.py --root ./data --config ./index.json reached main --at billing-api=v1.2.0-rc.1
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
    names = (
        'common',
        'config',
        'store',
        'eligible',
        'references',
        'shape',
        'merge',
        'steps',
        'board',
        'moves',
        'reached',
    )
    return {name: importlib.import_module(f'{PACKAGE}.{name}') for name in names}


def parse_globals(argv, common):
    """({root, config, dry_run}, command, its arguments) of the command line. Raises a usage error."""
    options = {'root': None, 'config': None, 'dry_run': False, 'group': None, 'repo-name': None, 'hints': {}}
    rest = list(argv)
    while rest and rest[0].startswith('--'):
        word = rest.pop(0)
        if word in ('--root', '--config', '--group', '--repo-name', '--hint'):
            if not rest:
                raise common.usage(f'{word} needs a value')
            value = rest.pop(0)
            if word == '--hint':
                key, equal, command = value.partition('=')
                if not equal or key not in HINTS or not command:
                    raise common.usage(f'--hint: <key>=<command>, the key one of {", ".join(HINTS)}: {value}')
                options['hints'][key] = command
            else:
                options[word[2:]] = value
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


HINTS = ('start', 'steps')


def options_of(command, args, valued=(), flags=(), many=()):
    """({option: value}, the other words) of a command's arguments: valued options take the next word, flags are
    True when given, many take every word up to the next option. Raises a usage error for an unknown option."""
    found, words, rest = {}, [], list(args)
    while rest:
        word = rest.pop(0)
        if not word.startswith('--'):
            words.append(word)
        elif word in valued:
            if not rest or rest[0].startswith('--'):
                raise common_usage(f'{command} {word} needs a value')
            found[word] = rest.pop(0)
        elif word in flags:
            found[word] = True
        elif word in many:
            found[word] = found.get(word, [])
            while rest and not rest[0].startswith('--'):
                found[word].append(rest.pop(0))
        else:
            raise common_usage(f'unknown option of {command}: {word}')
    return found, words


def common_usage(message):
    """The usage error of the library."""
    return MODULES['common'].usage(message)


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
        arity(command, args, 3, 4)
        return m['merge'].driver(*args[:3], dry_run=options['dry_run'])
    root = needs(options, 'root', command)
    if not os.path.isdir(root):
        raise common.usage(f'the data root is no folder: {root}')
    cfg = m['config'].load(options['config']) if options['config'] else None
    if command in CONFIGURED or (command == 'set' and '--step' in args):
        needs(options, 'config', command)
    if command in NEW:
        return NEW[command](root, cfg, options, args)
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
        found, words = options_of(command, args, valued=('--reason',), flags=('--start-anyway', '--repair'))
        arity(command, words, 2, 2)
        if '--repair' in found:
            return run_repair(root, cfg, options, words, found)
        if '--reason' in found:
            raise common.usage('move --reason goes with --repair')
        return 0, store.move(root, cfg, words[0], words[1], '--start-anyway' in found, options['dry_run']), []
    if command == 'set':
        if '--step' in args:
            return run_set_step(root, cfg, options, args)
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


def run_repair(root, cfg, options, words, found):
    """move <spec> <status> --repair --reason <text>."""
    common, store = MODULES['common'], MODULES['store']
    if '--start-anyway' in found:
        raise common.usage('move takes --start-anyway or --repair, not both')
    reason = found.get('--reason', '').strip()
    if not reason:
        raise common.usage('move --repair needs --reason <text>')
    common.parse_spec(words[0], cfg.kinds)
    _, _, item = store.find(root, words[0])
    MODULES['steps'].check_repair(cfg, item, words[1])
    lines = store.move(root, cfg, words[0], words[1], dry_run=options['dry_run'],
                       extra={'repair': True, 'reason': reason})  # fmt: skip
    return 0, [f'repair: {reason}'] + lines, []


def run_set_step(root, cfg, options, args):
    """set <spec> --step <id> <field>=<value>..."""
    at = args.index('--step')
    if at != 1 or len(args) < 4:
        raise common_usage('wrong arguments for set --step (index.py --help)')
    return 0, MODULES['steps'].set_step(root, cfg, args[0], args[2], args[3:], options['dry_run']), []


def run_status(root, cfg, options, args):
    """status [--works <json>] [--language <l>]."""
    found, words = options_of('status', args, valued=('--works', '--language'))
    arity('status', words, 0, 0)
    board = MODULES['board']
    works = board.parse_works(found['--works']) if '--works' in found else None
    hint = options['hints'].get('start')
    return 0, board.board(root, cfg, works, found.get('--language'), options['group'], hint), []


def run_list(root, cfg, options, args):
    """list [--status <s>] [--kind <k>]."""
    found, words = options_of('list', args, valued=('--status', '--kind'))
    arity('list', words, 0, 0)
    return 0, MODULES['board'].listed(root, cfg, found.get('--status'), found.get('--kind')), []


def run_next(root, cfg, options, args):
    """next: exit 0 with the next item, 1 with none."""
    arity('next', args, 0, 0)
    board = MODULES['board']
    spec, held = board.next_item(root, cfg)
    if spec is None:
        return 1, held + ['next: none'], []
    hint = options['hints'].get('start')
    return 0, held + [f'next: {spec}'] + ([f'hint: {board.fill(hint, spec)}'] if hint else []), []


def run_history(root, cfg, options, args):
    """history <spec>."""
    arity('history', args, 1, 1)
    return 0, MODULES['board'].history(root, args[0]), []


def run_steps_left(root, cfg, options, args):
    """steps-left <spec>: exit 1 when a step is left."""
    arity('steps-left', args, 1, 1)
    MODULES['common'].parse_spec(args[0], cfg.kinds)
    _, _, item = MODULES['store'].find(root, args[0])
    left = MODULES['steps'].left(item, cfg)
    if not left:
        return 0, [], []
    hint = options['hints'].get('steps')
    hints = [f'hint: {MODULES["board"].fill(hint, args[0])}'] if hint else []
    return 1, [f'{step} {status}' for step, status in left] + hints, []


def run_steps_reset(root, cfg, options, args):
    """steps-reset <spec> [--keep <id>...]."""
    found, words = options_of('steps-reset', args, many=('--keep',))
    arity('steps-reset', words, 1, 1)
    return 0, MODULES['steps'].reset(root, cfg, words[0], found.get('--keep', []), options['dry_run']), []


def run_repairs(root, cfg, options, args):
    """repairs."""
    arity('repairs', args, 0, 0)
    return 0, MODULES['board'].repairs(root, cfg), []


def run_archive(root, cfg, options, args):
    """archive [--<kind>s]... [--days <n> [--today <yyyy-mm-dd>]]."""
    plural = {f'--{kind}s': kind for kind in cfg.kinds}
    found, words = options_of('archive', args, valued=('--days', '--today'), flags=tuple(plural))
    arity('archive', words, 0, 0)
    kinds = [plural[f] for f in plural if f in found] or [k for k in cfg.kinds if cfg.rule(k, 'archive')]
    days = None
    if '--days' in found:
        if not found['--days'].isdigit():
            raise common_usage(f'archive --days: a whole number of days: {found["--days"]}')
        days = int(found['--days'])
    elif '--today' in found:
        raise common_usage('archive --today goes with --days')
    return 0, MODULES['moves'].archive(root, cfg, kinds, days, found.get('--today'), options['dry_run']), []


def run_drop(root, cfg, options, args):
    """drop <spec> [--reason <text>] [--by <substitute>]."""
    found, words = options_of('drop', args, valued=('--reason', '--by'))
    arity('drop', words, 1, 1)
    moves = MODULES['moves']
    return 0, moves.drop(root, cfg, words[0], found.get('--reason'), found.get('--by'), options['dry_run']), []


def run_reached(root, cfg, options, args):
    """reached <status> --at <repository>=<rev>[,...] [--left] [--in <commit>] [--json]."""
    found, words = options_of('reached', args, valued=('--at', '--in'), flags=('--json', '--left'))
    arity('reached', words, 1, 1)
    reached, common = MODULES['reached'], MODULES['common']
    at = reached.parse_at(found.get('--at', ''), root, options['repo-name'])
    items, left = reached.judged(root, cfg, words[0], at, found.get('--in'))
    if '--json' in found:
        data = {'items': [common.ordered(i) for i in items]}
        if '--left' in found:
            data['left'] = [{'item': common.spec_of(i), 'why': why} for i, why in left]
        return 0, [json.dumps(data, ensure_ascii=False)], []
    lines = [common.spec_of(i) for i in items]
    if '--left' in found:
        lines += [f'{common.spec_of(i)} stays: {why}' for i, why in left]
    return 0, lines, []


NEW = {
    'status': run_status,
    'list': run_list,
    'next': run_next,
    'history': run_history,
    'steps-left': run_steps_left,
    'steps-reset': run_steps_reset,
    'repairs': run_repairs,
    'archive': run_archive,
    'drop': run_drop,
    'reached': run_reached,
}
CONFIGURED = ('add', 'move', 'eligible') + tuple(k for k in NEW if k != 'history')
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

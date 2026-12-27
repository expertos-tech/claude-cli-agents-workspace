"""The command line of publication.py: its parser and the checks of each command's options.

command_parser() is the parser of the commands that publish (status, prove, promote, fix, down, check, adopt,
regularize); check_args() checks that each command takes its own options, the required ones present and no other;
parse_lock(), parse_log() and parse_order_check() parse the commands lock, log and order-check; check_tags(),
check_tag_messages(), check_pull_request(), check_carries() and check_session() check one option each.

Alone:

    from publication.arguments import check_args, command_parser
    args = command_parser().parse_args(['status', '/srv/acme', '--flow', '/srv/acme-flow.json'])
    check_args(args)   # a Usage error for an option the command does not take
"""

import argparse
import os
import re

from .common import Usage, absolute, ref_ok
from .descent import VERSION_IN
from .order import ORDER_KINDS, check_order, order_options
from .proofs import FOLLOWED
from .pull import WHO

TIMEOUT = 120


COMMANDS = ('status', 'prove', 'promote', 'fix', 'down', 'check', 'adopt', 'regularize')


LOCKED = ('promote', 'fix', 'down', 'prove', 'adopt', 'regularize')  # the commands that take --lock, --session, --log
STEPS = ('version', 'tested', 'pushed', 'tagged', 'close', 'pr', 'recorded', 'deleted')
ORDERED = (
    'promote',
    'fix',
    'down',
)  # the commands that take --order, --order-max-age and --order-hint; adopt does not:
# where a branch is created is the caller's choice, and it publishes no version


UNTESTED = ('prove', 'promote', 'fix')  # the commands that take --untested


NEEDS = {
    'status': (set(), set()),
    'prove': ({'plan', 'commit', 'base'}, set()),
    'promote': ({'plan', 'to'}, {'ref'}),
    'fix': ({'plan', 'on', 'ref'}, set()),
    'down': (set(), {'into', 'ref', 'plan'}),
    'check': (set(), set()),
    'adopt': ({'at'}, set()),
    'regularize': ({'upper', 'lower'}, set()),
}
CHECK_OPTIONS = ('branch', 'tag', 'gone', 'pr_branch', 'local', 'clean', 'down')
OPTIONS = ('plan', 'to', 'on', 'into', 'ref', 'commit', 'base', 'at', 'upper', 'lower')


SERIES = re.compile(r'[A-Za-z][A-Za-z_-]*')


def check_carries(args):
    """--carries, repeatable: one version tag (as before, args.carries), or one or more series, the part of a version
    tag's name before X.Y.Z (v, vm; args.carries_series, in the order given, each once); anything else a usage
    error."""
    given = args.carries or []
    args.carries, args.carries_series = None, []
    tags = [value for value in given if VERSION_IN.search(value)]
    for value in given:
        if not tags and not SERIES.fullmatch(value):
            raise Usage(f'--carries: not a series (the part of a version tag before X.Y.Z): {value!r}')
        if not tags and value not in args.carries_series:
            args.carries_series.append(value)
    if tags and len(given) > 1:
        raise Usage('--carries: one version tag, or one or more series (v, vm), never both or two tags')
    args.carries = tags[0] if tags else None


def check_args(args):
    """Each command takes its own options: the required ones present, no other one; down takes --into, --ref and
    --plan all together or none."""
    required, optional = NEEDS[args.command]
    given = {name for name in OPTIONS if getattr(args, name) is not None}
    missing = sorted(required - given)
    extra = sorted(given - required - optional)
    if missing:
        raise Usage(f'{args.command} needs ' + ', '.join(f'--{m}' for m in missing))
    if extra:
        raise Usage(f'{args.command} does not take ' + ', '.join(f'--{e}' for e in extra))
    if args.command == 'down' and given & optional and given & optional != optional:
        raise Usage(f'{args.command}: --into, --ref and --plan go together')
    if args.from_path is not None and args.command not in ('promote', 'fix'):
        raise Usage(f'{args.command} does not take --from')
    if args.from_path is not None and args.ref is None:
        raise Usage('--from goes with --ref')
    checks = sorted(
        name
        for name in CHECK_OPTIONS
        if getattr(args, name)
        and not (name == 'tag' and args.command in ORDERED)
        and not (name == 'branch' and args.command in ('adopt', 'fix'))
    )
    if args.command != 'check' and checks:
        raise Usage(f'{args.command} does not take ' + ', '.join('--' + c.replace('_', '-') for c in checks))
    if args.tag_message and args.command not in ORDERED:
        raise Usage(f'{args.command} does not take --tag-message')
    if args.hold_down and args.command != 'fix':
        raise Usage(f'{args.command} does not take --hold-down')
    if args.carries is not None and args.command not in ('down', 'regularize', 'fix'):
        raise Usage(f'{args.command} does not take --carries')
    check_carries(args)
    if args.follow_local and args.command not in FOLLOWED:
        raise Usage(f'{args.command} does not take --follow-local')
    if args.untested and args.command not in UNTESTED:
        raise Usage(f'{args.command} does not take --untested')
    if args.close and args.command != 'promote':
        raise Usage(f'{args.command} does not take --close')
    if args.close_program is not None and not args.close:
        raise Usage('--close-program goes with --close')
    if args.down_program is not None and args.command not in ('fix', 'down'):
        raise Usage(f'{args.command} does not take --down-program')
    if args.down_program is not None:
        args.down_program = absolute('--down-program', args.down_program)
        if not os.path.isfile(args.down_program) or not os.access(args.down_program, os.X_OK):
            raise Usage(f'--down-program {args.down_program}: not an executable file')
    if args.close_program is not None:
        args.close_program = absolute('--close-program', args.close_program)
        if not os.path.isfile(args.close_program) or not os.access(args.close_program, os.X_OK):
            raise Usage(f'--close-program {args.close_program}: not an executable file')
    if args.command == 'check' and not args.branch:
        raise Usage('check needs --branch')
    if args.command == 'adopt' and (not args.branch or len(args.branch) != 1):
        raise Usage('adopt needs one --branch <name>')
    if args.command == 'fix' and args.branch and len(args.branch) != 1:
        raise Usage('fix takes one --branch <work branch>')
    for name in ('to', 'on', 'into', 'ref', 'commit', 'base', 'at', 'upper', 'lower', 'carries'):
        value = getattr(args, name)
        if value is not None and (not value or value.startswith('-') or '\n' in value):
            raise Usage(f'--{name}: not a branch or a revision: {value!r}')
    for name in ('lock', 'session', 'log'):
        if getattr(args, name) is not None and args.command not in LOCKED:
            raise Usage(f'{args.command} does not take --{name}')
    if args.session is not None and args.lock is None:
        raise Usage('--session goes with --lock')
    if args.merge_config is not None and args.command == 'prove':
        raise Usage('prove does not take --merge-config: it merges nothing')
    if args.merge_attributes is not None and args.merge_config is None:
        raise Usage('--merge-attributes goes with --merge-config: its names are the drivers of --merge-config')
    check_order(args, args.command in ORDERED or args.command == 'regularize')
    check_pull_request(args)
    args.session = check_session(args.session)
    if args.timeout is None:
        args.timeout = TIMEOUT
    elif args.command == 'prove':
        raise Usage('prove does not take --timeout: it makes no network call')
    elif not re.fullmatch(r'[1-9][0-9]{0,5}', args.timeout):
        raise Usage(f'--timeout: not a whole number of seconds from 1: {args.timeout!r}')
    else:
        args.timeout = int(args.timeout)


def check_pull_request(args):
    """--pull-request, an executable given by its absolute path, and --who, one line of text naming who merges, only on
    promote, fix and down, --who only with --pull-request; --who defaults to "the person"."""
    for name in ('pull_request', 'who'):
        if getattr(args, name) is not None and args.command not in ORDERED:
            raise Usage(f'{args.command} does not take --{name.replace("_", "-")}')
    if args.pull_request is None:
        if args.who is not None:
            raise Usage('--who goes with --pull-request')
        return
    args.pull_request = absolute('--pull-request', args.pull_request)
    if not os.path.isfile(args.pull_request) or not os.access(args.pull_request, os.X_OK):
        raise Usage(f'--pull-request {args.pull_request}: not an executable file')
    if args.who is None:
        args.who = WHO
    elif '\n' in args.who or '\r' in args.who or not args.who.strip() or args.who != args.who.strip():
        raise Usage(f'--who: one line of text: {args.who!r}')


def check_tags(repo, names):
    """The --tag of promote, fix and down: each a valid tag name, given once."""
    seen = set()
    for name in names or []:
        if not name or name.startswith('-') or '\n' in name or not ref_ok(repo, f'refs/tags/{name}'):
            raise Usage(f'--tag: not a tag name: {name!r}')
        if name in seen:
            raise Usage(f'--tag {name}: given twice')
        seen.add(name)


def check_tag_messages(names, values):
    """The --tag-message of promote, fix and down: each <name>=<text>, the name one of the --tag names, given once,
    the text one line, not empty. Returns {name: text}."""
    found = {}
    for value in values or []:
        name, equal, text = value.partition('=')
        if not equal or not name:
            raise Usage(f'--tag-message: not <name>=<text>: {value!r}')
        if name not in (names or []):
            raise Usage(f'--tag-message {name}: not one of the --tag names of this run')
        if name in found:
            raise Usage(f'--tag-message {name}: given twice')
        if not text.strip() or '\n' in text or '\r' in text:
            raise Usage(f'--tag-message {name}: the message is one line of text: {text!r}')
        found[name] = text
    return found


def check_session(value):
    """The session of a lock line: empty when not given, otherwise one word with no blank."""
    if value is None:
        return ''
    if not re.fullmatch(r'\S+', value):
        raise Usage(f'--session: one word with no blank: {value!r}')
    return value


def parse_lock(argv):
    """The arguments of lock: <folder> --what <text> [--session <id>] [--dry-run] -- <command...>."""
    if '--' not in argv:
        raise Usage('lock needs -- <command...>')
    cut = argv.index('--')
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('folder')
    parser.add_argument('--what')
    parser.add_argument('--session')
    parser.add_argument('--dry-run', action='store_true')
    try:
        args = parser.parse_args(argv[:cut])
    except SystemExit:
        raise Usage('lock: <folder> --what <text> [--session <id>] [--dry-run] -- <command...>') from None
    args.argv = argv[cut + 1 :]
    if not args.argv:
        raise Usage('lock needs -- <command...>')
    if not args.what or '\n' in args.what or '\r' in args.what or args.what != args.what.strip():
        raise Usage(f'lock needs --what, one line of text: {args.what!r}')
    args.folder = absolute('<folder>', args.folder)
    args.session = check_session(args.session)
    return args


def parse_log(argv):
    """The arguments of log: <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha>."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('file')
    parser.add_argument('step')
    for name in ('repo', 'run', 'branch', 'target', 'sha'):
        parser.add_argument(f'--{name}')
    parser.add_argument('--dry-run', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        raise Usage('log: <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha>') from None
    args.file = absolute('<file>', args.file)
    if args.step not in STEPS:
        raise Usage(f'log: <step> is one of {", ".join(STEPS)}: {args.step!r}')
    for name in ('run', 'branch', 'target'):
        value = getattr(args, name)
        if not value or '\n' in value or '\r' in value:
            raise Usage(f'log needs --{name}, one line of text')
    args.repo = absolute('--repo', args.repo)
    if not args.sha or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', args.sha):
        raise Usage(f'log needs --sha, a full commit id: {args.sha!r}')
    return args


def parse_order_check(argv):
    """The arguments of order-check: <file> --kind <kind> --target <branch>|--order-target <word>...
    [--order-work <name>] [--order-max-age <hours>] [--order-hint <text>] [--dry-run]."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('order')
    parser.add_argument('--kind')
    parser.add_argument('--target')
    order_options(parser, file=False)
    parser.add_argument('--dry-run', action='store_true')
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        raise Usage(
            'order-check: <file> --kind <kind> --target <branch>|--order-target <word>... [--order-work <name>] '
            '[--order-max-age <hours>] [--order-hint <text>]'
        ) from None
    args.command = 'order-check'
    if args.kind not in ORDER_KINDS:
        raise Usage(f'order-check: --kind is one of {", ".join(ORDER_KINDS)}: {args.kind!r}')
    if args.target is None and args.order_target:
        pass  # the words of --order-target stand for the branch
    elif not args.target or args.target.startswith('-') or '\n' in args.target or '\r' in args.target:
        raise Usage(f'order-check needs --target, a branch, or --order-target: {args.target!r}')
    check_order(args, True)
    return args


def command_parser():
    """The parser of the commands that take a repository (status, prove, promote, fix, down, check, adopt,
    regularize): every option of any of them, which check_args() then checks against the command."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('command', choices=COMMANDS)
    parser.add_argument('repo')
    parser.add_argument('--flow')
    for name in OPTIONS:
        parser.add_argument(f'--{name}')
    parser.add_argument('--from', dest='from_path')
    parser.add_argument('--timeout')
    parser.add_argument('--lock')
    parser.add_argument('--session')
    parser.add_argument('--log')
    parser.add_argument('--pull-request')
    parser.add_argument('--who')
    parser.add_argument('--merge-config')
    parser.add_argument('--merge-attributes')
    parser.add_argument('--close-program')
    parser.add_argument('--down-program')
    parser.add_argument('--carries', action='append')
    order_options(parser)
    parser.add_argument('--dry-run', action='store_true')
    for name in ('branch', 'tag', 'tag-message', 'gone', 'pr-branch'):
        parser.add_argument(f'--{name}', action='append')
    for name in ('local', 'clean', 'down', 'hold-down', 'follow-local', 'untested', 'close'):
        parser.add_argument(f'--{name}', action='store_true')
    return parser

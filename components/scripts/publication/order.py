"""The person's order a publication needs: an order file of JSON lines, each order spent once.

order_line() and order_take() find the newest valid order of a kind (promote, bugfix) and a target, younger than the
maximum age and not spent, or refuse before anything is published; order_spend() appends the spent line once the
publication pushed and its closing check passed; check_order() and order_options() are the order options of a command
line; run_order_check() answers whether an order is there and writes nothing (publication.py order-check).

Alone (args holds the order options, as the command line gives them):

    from types import SimpleNamespace
    from publication.order import order_line
    args = SimpleNamespace(order='/srv/orders/acme.jsonl', order_hint=None, order_target=None, order_work=None,
                           order_max_age=12)
    number, target = order_line(args, 'promote', 'qa')   # refused when the file holds no valid order
"""

import datetime
import json
import os
import re

from .common import Refused, Usage, absolute, short
from .lock import what_of

ORDER_KINDS = ('promote', 'bugfix')
ORDER_MAX_AGE = 12


def order_time(value):
    """The time of an order, an aware datetime, from its ISO text (a time with no offset is UTC); None when it is not
    one."""
    if not isinstance(value, str) or not value:
        return None
    text = value[:-1] + '+00:00' if value.endswith(('Z', 'z')) else value
    try:
        moment = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=datetime.timezone.utc)


def order_lines(path):
    """The orders and the spent line numbers of the order file path: ([(number, item)...], {spent number...}), or None
    when the file does not exist. A line that is no JSON object is skipped."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as err:
        raise Usage(f'--order {path}: cannot be read: {err}') from err
    orders, spent = [], set()
    for number, line in enumerate(lines, 1):
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if not isinstance(item, dict):
            continue
        if isinstance(item.get('spent'), int) and not isinstance(item.get('spent'), bool):
            spent.add(item['spent'])
        elif item.get('kind') in ORDER_KINDS:
            orders.append((number, item))
    return orders, spent


def order_why(number, item, spent, max_age, now):
    """Why the order of line number does not count (spent, no ISO time, dated in the future, too old), or None."""
    moment = order_time(item.get('at'))
    if number in spent:
        return f'the order on line {number} is spent'
    if moment is None:
        return f'the order on line {number} has no ISO time in "at"'
    if moment > now + datetime.timedelta(minutes=5):
        return f'the order on line {number} is dated in the future'
    if now - moment > datetime.timedelta(hours=max_age):
        return f'the order on line {number} is older than {max_age:g} hours'
    return None


def order_find(path, kind, target, max_age):
    """The line number of the newest order of kind and target in the order file path, younger than max_age hours and
    not spent: (that number, None), or (None, why none counts). A missing file holds no order."""
    read = order_lines(path)
    if read is None:
        return None, 'the file does not exist'
    orders, spent = read
    orders = [(number, item) for number, item in orders if item['kind'] == kind and item.get('target') == target]
    if not orders:
        return None, 'none was given'
    now = datetime.datetime.now(datetime.timezone.utc)
    first = None
    for number, item in reversed(orders):
        why = order_why(number, item, spent, max_age, now)
        if why is None:
            return number, None
        first = first or why
    return None, first


def order_newest(path, kind, words, work, max_age):
    """With --order-target or --order-work: the newest order of kind in the order file path is the one judged, whatever
    its target. Its target must be one of words; with work, it must name no work or that one; then it must be young
    enough and not spent. (number, its target, None) when it counts; (None, None, why) when it does not; a Refused
    naming that order when it is for another target or names another work."""
    read = order_lines(path)
    if read is None:
        return None, None, 'the file does not exist'
    orders, spent = read
    orders = [(number, item) for number, item in orders if item['kind'] == kind]
    if not orders:
        return None, None, 'none was given'
    number, item = orders[-1]
    target = item.get('target')
    if target not in words:
        raise Refused(f'the order on line {number} is for {target}, not {" or ".join(words)}')
    named = item.get('work')
    if work is not None and named is not None and named != work:
        raise Refused(f'the order on line {number} names the work {named}, not {work}')
    why = order_why(number, item, spent, max_age, datetime.datetime.now(datetime.timezone.utc))
    return (None, None, why) if why else (number, target, None)


def order_line(args, kind, target):
    """The order a publication of kind on target requires: with --order, (the line number of a valid order, its
    target), otherwise refused before anything is published; without --order, (None, None). Without --order-target
    and --order-work, the newest valid order of kind and target; with either, the newest order of kind is the one
    judged (order_newest): its target one of --order-target (none given: target), its work none or --order-work."""
    if not getattr(args, 'order', None):
        return None, None
    hint = f' ({args.order_hint})' if args.order_hint else ''
    if not args.order_target and args.order_work is None:
        number, why = order_find(args.order, kind, target, args.order_max_age)
        found = target
    else:
        words = args.order_target or [target]
        try:
            number, found, why = order_newest(args.order, kind, words, args.order_work, args.order_max_age)
        except Refused as err:
            raise Refused(f'{err}{hint}') from None
        target = ' or '.join(words)
    if number is None:
        raise Refused(f'no order {kind} {target} in {args.order}{hint}', [why])
    return number, found


def order_take(args, kind, target):
    """The line number of the order a publication of kind on target requires (order_line); None without --order.
    Every command that takes --order (promote, fix, down, regularize) asks it through here before its first push."""
    return order_line(args, kind, target)[0]


def order_spend(args, number, code, published):
    """Spends the order of line number: a spent line appended, only when the publication pushed (published), its closing
    check passed (code 0) and it is not a dry run. Returns code, so a command ends with it."""
    if number is None or code != 0 or not published or args.dry_run:
        return code
    entry = {'by': ' '.join(published), 'spent': number}
    try:
        with open(args.order, 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(entry, sort_keys=True) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as err:
        raise Usage(f'--order {args.order}: the order is not spent, it cannot be written: {err}') from err
    print(f'order spent: line {number} of {args.order}')
    return code


def order_by(args, updates, tags):
    """What a publication published, the words of its spent line: what it ran, each branch and its new commit, each
    tag; empty when it published nothing."""
    if not (updates or tags):
        return []
    return (
        [what_of(args) + ':']
        + [f'{name} {short(new)}' for name, _old, new, _how in updates]
        + [name for name, _sha in tags]
    )


def run_order_check(args):
    """Answers whether the order file holds a valid order of --kind and --target (or of one of --order-target, the
    target of the order found printed); writes nothing."""
    number, target = order_line(args, args.kind, args.target)
    print(f'order: {args.kind} {target} on line {number} of {args.order}')
    return 0


def order_words(args):
    """The order options of this run that a command it prints for a person keeps: --order, each --order-target and
    --order-work; empty without --order."""
    if not getattr(args, 'order', None):
        return []
    words = ['--order', args.order]
    for word in args.order_target or []:
        words += ['--order-target', word]
    return words + (['--order-work', args.order_work] if args.order_work is not None else [])


def order_options(parser, file=True):
    """Adds --order (unless file is False: order-check takes it as <file>), --order-max-age, --order-hint, the
    repeatable --order-target and --order-work to a parser: the same options on every command that takes them."""
    if file:
        parser.add_argument('--order')
    parser.add_argument('--order-max-age')
    parser.add_argument('--order-hint')
    parser.add_argument('--order-target', action='append')
    parser.add_argument('--order-work')


def check_order(args, takes):
    """Checks the order options of a command: takes, whether it takes them; --order-max-age, --order-hint,
    --order-target and --order-work only with --order; --order an absolute path; the maximum age a positive number of
    hours, default 12; each --order-target and --order-work one word, no blank, not starting with "-"."""
    for name in ('order', 'order_max_age', 'order_hint', 'order_target', 'order_work'):
        if getattr(args, name) is not None and not takes:
            raise Usage(f'{args.command} does not take --{name.replace("_", "-")}')
    if args.order is None:
        if args.order_max_age is not None or args.order_hint is not None:
            raise Usage('--order-max-age and --order-hint go with --order')
        if args.order_target is not None or args.order_work is not None:
            raise Usage('--order-target and --order-work go with --order')
        args.order_max_age = ORDER_MAX_AGE
        return
    for name, value in [('order-target', word) for word in args.order_target or []] + [('order-work', args.order_work)]:
        if value is not None and (not value or value.startswith('-') or re.search(r'\s', value)):
            raise Usage(f'--{name}: one word, no blank: {value!r}')
    args.order = absolute('--order', args.order)
    if args.order_hint is not None and (
        '\n' in args.order_hint or '\r' in args.order_hint or not args.order_hint.strip()
    ):
        raise Usage(f'--order-hint: one line of text: {args.order_hint!r}')
    if args.order_max_age is None:
        args.order_max_age = ORDER_MAX_AGE
    elif not re.fullmatch(r'[0-9]{1,6}(\.[0-9]{1,6})?', args.order_max_age) or not float(args.order_max_age) > 0:
        raise Usage(f'--order-max-age: not a positive number of hours: {args.order_max_age!r}')
    else:
        args.order_max_age = float(args.order_max_age)

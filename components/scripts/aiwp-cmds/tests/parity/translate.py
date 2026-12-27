"""An old command line in the new command's words: the calls of the new command (or, for what a git hook runs, of the
component) that a person would make today for the same thing.

translate(table, argv, status_of) -> [Step(program, argv), ...], run one after the other until one fails; raises
NotYet for a command the new one does not have before step5. table is the name of a side's table in TABLES; status_of
gives the status of a request in the index of the fixture (None: not there). A malformed line goes on as it is where
the new command can refuse it itself.
"""

import os
import re
from collections import namedtuple

Step = namedtuple('Step', 'program argv')
COMMAND, COMPONENT, PROVES = 'command', 'component', 'proves'
WORK = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}-(?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)')
KEPT_TERM = re.compile(r'--accept-[a-z]+')
PUBLICATIONS = ('_scan-custom', '_close-check')
FIX = re.compile(r'^fix-(?:qa|main)/')
WAY_DOWN_WORK = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+-to-[a-z0-9]+$')
FORMS = ('plan', 'publish', 'down', 'analyze', 'migration', 'regularize')  # the product's forms of bugfix
PROOF_MARK = 'prove'  # what the old record's plan key of a promotion says in a release path: run <work> -- prove


class NotYet(Exception):
    """A command of the git flow's publications: step5."""


def request_name(given):
    """The name of a request given as a name, a file name, request:<name> or a path."""
    name = given.rsplit('/', 1)[-1]
    name = name.partition(':')[2] if name.startswith('request:') else name
    return name[:-3] if name.endswith('.md') else name


def same(argv, status_of):
    """The line as it is."""
    return [Step(COMMAND, list(argv))]


def help_first(argv):
    """Whether the first argument of a command asks for its help."""
    return argv[1:2] in (['--help'], ['-h'])


def open_works(argv, status_of):
    """open <work> <repo>... [--branch <branch>] [--request <name> [--start-anyway] [--new <draft>]] [--resume]: the
    branch comes first now and the work is an option. The open starts a request still in to-do itself, as the command
    of today does (G-121), so the request and its options go on as they are; --start-anyway or --new with no
    --request too, for the new command's own usage error."""
    if help_first(argv):
        return same(argv, status_of)
    words, places, others = list(argv[1:]), [], []
    branch = request = None
    while words:
        word = words.pop(0)
        if word in ('--branch', '--request', '--new'):
            if not words:
                return same(argv, status_of)
            value = words.pop(0)
            if word == '--branch':
                branch = value
            elif word == '--request':
                request = value
            else:
                others += [word, value]
        elif word.startswith('-'):
            others.append(word)
        else:
            places.append(word)
    if not places or request == '':
        return same(argv, status_of)
    named = WORK.fullmatch(places[0])
    branch = branch or f'feat/{named["slug"] if named else places[0]}'
    given = ['--request', request] if request is not None else []
    opened = ['open', branch, *places[1:], '--work', places[0], *given]
    return [Step(COMMAND, [*opened, *others])]


def push_without_terms(argv, status_of):
    """push <work>[/<path>] <the option that keeps a company term>: the option is dropped, since the new command has no
    such scan (BR-9). Only where it is right, after the work and last: any other form is a usage error of both."""
    dropped = len(argv) == 3 and not argv[1].startswith('-') and KEPT_TERM.fullmatch(argv[2])
    return [Step(COMMAND, list(argv[:2] if dropped else argv))]


def hook_after(argv, status_of):
    """What post-commit, post-merge and post-rewrite run, called by hand: _autopush <path> [<kind>]."""
    name = 'post-rewrite' if len(argv) > 2 else 'post-commit'
    return [Step(COMPONENT, ['hook', name, *argv[1:]])]


def hook_before_commit(argv, status_of):
    """_precommit <path>."""
    return [Step(COMPONENT, ['hook', 'pre-commit', *argv[1:]])]


def hook_before_push(argv, status_of):
    """_prepush <path> <remote>, the refs on stdin."""
    return [Step(COMPONENT, ['hook', 'pre-push', *argv[1:]])]


def scan_range(argv, status_of):
    """_scan-range <path> <sha> <base ref>: leave judges the same commits; with other arguments, its own refusal."""
    if len(argv) != 4:
        return [Step(COMMAND, ['leave', *argv[1:]])]
    return [Step(COMMAND, ['leave', argv[1], argv[2], '--not', argv[3]])]


def repo_key(given):
    """A repository of --test, --untested or --major, written projects/<path>."""
    return given if given.startswith('projects/') else f'projects/{given}'


def promote_in_three(argv, status_of):
    """promote qa|main <project>... [--test <repo>=<command>]... [--untested <repo>]... [--major <repo>]... (main:
    [--rc <repo>=<tag>]... [--lock <repo>=<command>]...): the one call of today in the three of O-5: promote <target>
    --open with the projects and the options of the version commit (--major; main: --rc and --lock), a prove of each
    commit it names (its --test, else --untested when given, else none: the publication then refuses it), then promote
    <target> with the projects (main: and --lock, which its close needs). A call that names a repository of custom/
    is the direct promotion, one call in both commands (G-124), and goes on as it is; so does any other form, where the
    new command can refuse it itself."""
    target = argv[1] if len(argv) > 1 else ''
    if target not in ('qa', 'main') or argv[2:3] in (['--plan'], ['--help'], ['-h']) or len(argv) < 3:
        return same(argv, status_of)
    if any(word == 'custom' or word.startswith('custom/') for word in argv[2:]):
        return same(argv, status_of)
    words, projects, opening, publishing, tests, untested = list(argv[2:]), [], [], [], {}, []
    allowed = {'qa': ('--test', '--untested', '--major'), 'main': ('--test', '--untested', '--rc', '--lock')}[target]
    while words:
        word = words.pop(0)
        if word in allowed:
            if not words:
                return same(argv, status_of)
            value = words.pop(0)
            pair = value.partition('=')
            if word in ('--test', '--rc', '--lock') and (not pair[0] or not pair[2]):
                return same(argv, status_of)
            if word == '--test':
                tests.setdefault(repo_key(pair[0]), pair[2])
            elif word == '--untested':
                untested.append(repo_key(value))
            else:
                opening += [word, value]
                publishing += [word, value] if word == '--lock' else []
        elif word.startswith('-'):
            return same(argv, status_of)
        else:
            projects.append(word)
    if not projects:
        return same(argv, status_of)
    return [Step(COMMAND, ['promote', target, '--open', *projects, *opening]),
            Step(PROVES, {'tests': tests, 'untested': untested}),
            Step(COMMAND, ['promote', target, *projects, *publishing])]  # fmt: skip


VALIDATIONS = ('bash', 'tests/check.sh', '--validations')
FIX_CHECK = ('bash', 'tests/check.sh', '--merge')
PROMOTION_WORK = re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}-promote-(qa|main)$')


def run_prove(argv, status_of):
    """run <work> -- prove (the plan the harness says, PROOF_MARK, for a release path or a fix path), or run <work> --
    bash tests/check.sh --validations ... of a promotion's work (<date>-promote-qa|main): the proof of its path,
    prove <work> HEAD, and so are run <work> -- bash tests/check.sh --merge --base origin/qa|origin/main ... of a fix's
    work and run <work>-to-<lower> -- bash tests/check.sh --validations ... of a way-down path, the plan of its proof.
    Any other run goes on as it is."""
    if len(argv) == 4 and argv[2] == '--' and argv[3] == PROOF_MARK:
        return [Step(COMMAND, ['prove', argv[1], 'HEAD'])]
    if (len(argv) > 5 and argv[2] == '--' and tuple(argv[3:6]) == VALIDATIONS
            and (PROMOTION_WORK.match(argv[1]) or WAY_DOWN_WORK.match(argv[1]))):  # fmt: skip
        return [Step(COMMAND, ['prove', argv[1], 'HEAD'])]
    if (len(argv) > 7 and argv[2] == '--' and tuple(argv[3:6]) == FIX_CHECK and argv[6] == '--base'
            and argv[7] in ('origin/qa', 'origin/main') and not PROMOTION_WORK.match(argv[1])):  # fmt: skip
        return [Step(COMMAND, ['prove', argv[1], 'HEAD'])]
    return same(argv, status_of)


def down_of_production(argv, status_of):
    """down <date>-promote-main: the cycle close of a production, which runs now inside promote main (O-5): the same
    publication again, promote main <work> HEAD, which closes what is left or says it is closed (a step that conflicts
    opens its path, and the same call publishes it). down <work> of a fix [<the option that keeps a company term>]:
    bugfix down <work> (O-4), which brings down what is left, opens the path of a step that waits for a person and ends
    the fix (the option dropped, BR-9); with other words after the work, the same call with them, which the new command
    refuses as a usage error. Any other form but a promotion's work (--help, no word, a name that is no work): bugfix
    down with its words as they are, which the new command answers itself (O-4: down is the Docker copy now)."""
    words = [word for word in argv[1:] if not KEPT_TERM.fullmatch(word)]
    if len(words) == 1 and PROMOTION_WORK.match(words[0]) and words[0].endswith('-promote-main'):
        return [Step(COMMAND, ['promote', 'main', words[0], 'HEAD'])]
    if words and WORK.fullmatch(words[0]) and not PROMOTION_WORK.match(words[0]):
        return [Step(COMMAND, ['bugfix', 'down', *words])]
    if not (words and PROMOTION_WORK.match(words[0])):
        return [Step(COMMAND, ['bugfix', 'down', *argv[1:]])]
    raise NotYet(argv[0])


def regularize_of_session(argv, status_of):
    """regularize ...: bugfix regularize ... (O-4), whatever its words, so the new command judges them itself."""
    return [Step(COMMAND, ['bugfix', *argv])] if argv[:1] == ['regularize'] else same(argv, status_of)


def migration_of_session(argv, status_of):
    """migration ...: bugfix migration ... (O-4), whatever its words, so the new command judges them itself."""
    return [Step(COMMAND, ['bugfix', *argv])] if argv[:1] == ['migration'] else same(argv, status_of)


def bugfix_of_session(argv, status_of):
    """bugfix <work> --version: bugfix plan <work> (O-5); bugfix <work> <tag>... [<the option that keeps a company
    term>]: bugfix publish <work>, the tags read from the record (the option dropped, BR-9); beside --version, which
    never took it, the option stays, so the new command refuses it as a usage error; a first word that is no work, no
    option and no form of the product's, with tags after it, is the publication of that word, which the new command
    refuses as a name that is no work, as today's does. Any other form goes on as it is, where the new command can
    refuse it itself."""
    words = [word for word in argv[1:] if not KEPT_TERM.fullmatch(word)]
    if (len(words) > 1 and not words[0].startswith('-') and words[0] not in FORMS
            and not any(word.startswith('-') for word in words[1:])):  # fmt: skip
        return [Step(COMMAND, ['bugfix', 'publish', words[0]])]
    if not words or not WORK.fullmatch(words[0]):
        return same(argv, status_of)
    if words[1:] == ['--version']:
        return [Step(COMMAND, ['bugfix', 'plan', words[0], *(word for word in argv[1:] if KEPT_TERM.fullmatch(word))])]
    if len(words) > 1 and not any(word.startswith('-') for word in words[1:]):
        return [Step(COMMAND, ['bugfix', 'publish', words[0]])]
    return same(argv, status_of)


def bugfix_of_program(argv, status_of):
    """bugfix plan|publish|down|analyze|migration|regularize ...: as they are (O-4, O-5)."""
    return same(argv, status_of)


def proves(said, given):
    """The prove calls of a PROVES step: one per "prove: <command> prove <path> <sha> ..." line the open printed, with
    the --test of its repository, else --untested when given. A repository with neither: none at all, as the command
    of today refused the call (its usage) before it ran any suite."""
    calls = []
    for line in said.splitlines():
        found = re.match(r'^prove: \S+ prove (\S+) ([0-9a-f]{7,64})\b', line)
        if not found:
            continue
        path, sha = found.groups()
        if path in given['tests']:
            calls.append(['prove', path, sha, '--test', given['tests'][path]])
        elif path in given['untested']:
            calls.append(['prove', path, sha, '--untested'])
        else:
            return []
    return calls


def open_way_down(argv, status_of):
    """_open-way-down <path work> <repo> --branch <b> --fix <work>: bugfix down <work> (G-18, O-5), the one call that
    opens the path of a step that waits for a person, under the order of the fix; any other form goes on as it is."""
    words = argv[1:]
    fix = words[words.index('--fix') + 1] if '--fix' in words[:-1] else ''
    return [Step(COMMAND, ['bugfix', 'down', fix])] if WORK.fullmatch(fix) else same(argv, status_of)


HOOKS = {'_autopush': hook_after, '_precommit': hook_before_commit, '_prepush': hook_before_push}
TABLES = {
    'product': {
        **HOOKS,
        'open': open_works,
        '_scan-range': scan_range,
        'promote': promote_in_three,
        'bugfix': bugfix_of_program,
        '_open-way-down': open_way_down,
    },
    'maintenance': {
        **HOOKS,
        'push': push_without_terms,
        'run': run_prove,
        'down': down_of_production,
        'bugfix': bugfix_of_session,
        'regularize': regularize_of_session,
        'migration': migration_of_session,
    },
}
LATER = {'product': PUBLICATIONS, 'maintenance': PUBLICATIONS}


def translate(table, argv, status_of):
    """The steps of an old line; raises NotYet for a publication."""
    argv = list(argv)
    if not argv:
        return [Step(COMMAND, [])]
    if argv[0] in LATER[table]:
        raise NotYet(argv[0])
    return TABLES[table].get(argv[0], same)(argv, status_of)


def config_key(word, legacy, branch):
    """The key of the record a word of git config names in the old section (<section>.<key>), as branch.<branch>.<key>;
    the word itself for any other, and for the old key of the branch, which the new record has no key for."""
    section, _, key = word.partition('.')
    if section != legacy['section'] or key not in legacy['keys'] or key == 'branch' or not branch:
        return word
    return f'branch.{branch}.{legacy["keys"][key]}'


def git_config(argv, legacy, branch, release=False):
    """A git config line of a scenario with the old record's keys as the new record's (Gap 8); release: on a release
    path, whose record is release.<key> (the old key of its flow among them)."""
    if release:
        return [release_key(word, legacy) for word in argv]
    return [config_key(word, legacy, branch) for word in argv]


def release_key(word, legacy):
    """The key of a release path's record a word of the old section names: release.<key>; any other word as it is."""
    section, _, key = word.partition('.')
    if section != legacy['section']:
        return word
    if key == legacy.get('release'):
        return 'release.flow'
    return f'release.{legacy["keys"][key]}' if key in legacy['keys'] and key != 'branch' else word


def release_config(argv, legacy):
    """What a read of the old record's plan of the proof (<section>.proof) says on a release path: PROOF_MARK, which
    run <work> -- prove turns into prove <work> HEAD; None for any other line."""
    if argv[-1:] == [f'{legacy["section"]}.proof'] and not ({'--unset', '--add'} & set(argv)):
        return PROOF_MARK
    return None


def folder_of(argv, cwd):
    """The folder a git line works on: its -C options, one after the other, from cwd."""
    words = list(argv)
    while words and words[0].startswith('-'):
        word = words.pop(0)
        if word in ('-C', '-c', '--git-dir', '--work-tree') and words:
            value = words.pop(0)
            cwd = os.path.join(cwd, value) if word == '-C' else cwd
    return os.path.normpath(cwd)


def verb_of(argv):
    """The subcommand of a git line, or ''."""
    words = list(argv)
    while words:
        word = words.pop(0)
        if word in ('-C', '-c', '--git-dir', '--work-tree'):
            words = words[1:]
        elif not word.startswith('-'):
            return word
    return ''

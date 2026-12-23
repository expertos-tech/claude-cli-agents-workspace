"""The profile of one fixture: a profile of the command with its root, the places of the command and of the components
(the lab's copies) and the facts of the fixture. A command and its bridges take the profile's file as an argument, so
one copy of the command serves every fixture."""

import json
import os
import subprocess

MOMENTS = ('AFTER_CHECKS', 'AFTER_OPERATION', 'BEFORE_COMMIT', 'BEFORE_PUSH', 'AT_PUSH')
HOOK_VARIABLE = 'CAW_TEST_HOOK_'
GH_VARIABLE = 'AIWP_GH'  # the stand-in of gh of the suites of today (workspace/scripts/lib/flow-pr.sh reads it)


def moved(value, places):
    """value with every path below one of the places (<prefix>: <folder>, the longest prefix first), {root}/ before it
    or not, made absolute."""
    if isinstance(value, dict):
        return {key: moved(entry, places) for key, entry in value.items()}
    if isinstance(value, list):
        return [moved(entry, places) for entry in value]
    if isinstance(value, str):
        path = value.removeprefix('{root}/')
        for prefix in sorted(places, key=len, reverse=True):
            if path == prefix or path.startswith(prefix + '/'):
                return places[prefix] + path[len(prefix) :]
    return value


def test_points(environment):
    """The test_points of the profile, from the variables the old command read at the same moments."""
    return {
        name.lower(): environment[HOOK_VARIABLE + name] for name in MOMENTS if environment.get(HOOK_VARIABLE + name)
    }


def pull_request(environment):
    """The pull-request program of the profile, from the stand-in of gh the old suites give in AIWP_GH (none: the
    profile's own)."""
    given = environment.get(GH_VARIABLE)
    return [given] if given else None


def generate(profile, facts):
    """The profile of a fixture (the source is left as it is). facts: root, command and components (folders), scanner
    (the argv of the secret scan), points (test_points), absent (optional programs the fixture has no file for) and
    pull_request (the argv of the pull-request program, optional)."""
    source = profile['caller']['scripts']
    made = moved(profile, {f'{source}/aiwp-cmds': facts['command'], source: facts['components']})
    made['root'] = facts['root']
    made['caller']['secret_scan'] = {'command': list(facts['scanner'])}
    if facts.get('points'):
        made['test_points'] = dict(facts['points'])
    if facts.get('pull_request') and made['caller'].get('publication'):
        made['caller']['publication']['pull_request'] = list(facts['pull_request'])
    for name in facts.get('absent') or ():
        made['programs'].pop(name, None)
        made['caller']['programs'].pop(name, None)
    return made


def git_out(folder, *words):
    """The output of a git question about a repository, or None (a git that cannot start included)."""
    try:
        done = subprocess.run(['git', '-C', folder, *words], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              check=False)  # fmt: skip
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def absent_programs(profile, root):
    """The optional programs whose file the fixture does not have (the old command went on without them)."""
    given = profile['caller'].get('programs', {}).get('session_names')
    return ['session_names'] if given and not os.path.isfile(os.path.join(root, given)) else []


def build(folder, places, name, root, scanner, environment):
    """Writes the profile of a fixture (each call: its facts may have changed) in folder and returns its file. places:
    the lab's copies of command and components."""
    with open(os.path.join(places['command'], 'profiles', f'{name}.json'), encoding='utf-8') as handle:
        profile = json.load(handle)
    made = generate(profile, {
        'root': root, 'command': places['command'], 'components': places['components'], 'scanner': scanner,
        'points': test_points(environment), 'absent': absent_programs(profile, root),
        'pull_request': pull_request(environment),
    })  # fmt: skip
    file = os.path.join(folder, f'{name}.json')
    temp = f'{file}.{os.getpid()}'
    with open(temp, 'w', encoding='utf-8') as handle:
        json.dump(made, handle, indent=2)
    os.replace(temp, file)
    return file

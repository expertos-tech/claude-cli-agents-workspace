"""Tests of the two profiles of aiwp-cmds/profiles/: each loads, names programs that exist, works from another folder,
keeps the secret scan of what leaves, and the command's folder holds no place of its own and no logic of a component
(command_support.py). Everything runs in temporary folders.

Run: python3 -I components/scripts/aiwp-cmds/tests/test_command_profiles.py [<TestCase>[.<test>]...]
"""

import json
import os
import re
import shlex
import sys
import tempfile
import unittest

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [TESTS, os.path.join(os.path.dirname(TESTS), 'lib')]

import caller  # noqa: E402
import release_context  # noqa: E402

# isort: split
from command_support import COMMAND, PROFILES, SCRIPT, run  # noqa: E402


class Profiles(unittest.TestCase):
    """The two profiles of this folder."""

    def beside(self, path, folder):
        """A copy of a profile whose root is an empty layout in folder: the programs it names are links to this tree's,
        its works and its data root are not there or empty."""
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        real = os.path.normpath(os.path.join(os.path.dirname(path), data['root']))
        above, root = os.path.dirname(real), os.path.join(folder, 'above', 'root')
        os.makedirs(root)
        os.makedirs(os.path.join(root, data['data_root'].get('repository') or data['data_root']['path']))
        for source, target in ((above, os.path.dirname(root)), (real, root)):
            for name in ('components', 'workspace', 'scripts', 'tests', 'docker', 'rules'):
                if os.path.isdir(os.path.join(source, name)):
                    os.symlink(os.path.join(source, name), os.path.join(target, name))
        copy = os.path.join(folder, 'profile.json')
        with open(copy, 'w', encoding='utf-8') as handle:
            json.dump({**data, 'root': root}, handle)
        return copy

    def test_they_load(self):
        """Each is read by the command and by workbranch, its usage whole."""
        for side, path in PROFILES.items():
            done = run(['bash', SCRIPT, '--profile', path, '--help'], cwd='/')
            self.assertEqual((side, done.returncode, done.stderr), (side, 0, ''))
            self.assertNotRegex(done.stdout, r'(?m)^@|\{[a-z]+\}')
            entry = os.path.join(os.path.dirname(COMMAND), 'workbranch', 'workbranch.py')
            with tempfile.TemporaryDirectory() as folder:
                copy = self.beside(path, folder)
                done = run([sys.executable, '-I', '-B', entry, '--profile', copy, 'status', '1999-01-01-none'], cwd='/')
            self.assertEqual((side, done.returncode), (side, 0), done.stderr)
            self.assertIn('no work 1999-01-01-none', done.stdout + done.stderr)

    def test_what_leaves_has_no_terms_scan_and_keeps_the_secret_scan(self):
        """AC-8, each profile: the checks of what a push sends, as the hooks and push run them (leave, with the
        profile's scanner and its secret scan given by a stand-in), pass a commit holding a word a company would keep
        with no line about it, and refuse a commit holding a secret."""
        scan = '#!/usr/bin/env bash\nif git -C "$1" log -p $2 | grep -q "^+.*LEAKED"; then echo "finding"; exit 1; fi\n'
        for side, path in PROFILES.items():
            with tempfile.TemporaryDirectory() as folder:
                copy = self.beside(path, folder)
                stand_in = os.path.join(folder, 'scan.sh')
                with open(stand_in, 'w', encoding='utf-8') as handle:
                    handle.write(scan)
                os.chmod(stand_in, 0o755)
                with open(copy, encoding='utf-8') as handle:
                    data = json.load(handle)
                data['caller']['secret_scan'] = {'command': [stand_in]}
                with open(copy, 'w', encoding='utf-8') as handle:
                    json.dump(data, handle)
                repo = os.path.join(folder, 'repo')
                run(['git', 'init', '-q', '-b', 'feat/invoice-total', repo])
                for words in (['config', 'user.email', 'a@example.com'], ['config', 'user.name', 'a'],
                              ['commit', '-q', '--allow-empty', '-m', 'start']):  # fmt: skip
                    run(['git', '-C', repo, *words])
                base = run(['git', '-C', repo, 'rev-parse', 'HEAD']).stdout.strip()
                said = []
                for name, text in (('notes.txt', 'made for acmecorp\n'), ('config.txt', 'KEY=LEAKED\n')):
                    with open(os.path.join(repo, name), 'w', encoding='utf-8') as handle:
                        handle.write(text)
                    run(['git', '-C', repo, 'add', name])
                    run(['git', '-C', repo, 'commit', '-q', '-m', f'feat: {name}'])
                    head = run(['git', '-C', repo, 'rev-parse', 'HEAD']).stdout.strip()
                    said.append(run(['bash', SCRIPT, '--profile', copy, 'leave', repo, head, '--not', base], cwd='/'))
                    base = head if name == 'notes.txt' else base
                kept, secret = said
                self.assertEqual((side, kept.returncode), (side, 0), kept.stderr)
                self.assertIn('(env-files, secrets)', kept.stdout)
                self.assertNotRegex(kept.stdout + kept.stderr, r'(?i)term|company|WARNING')
                self.assertEqual((side, secret.returncode), (side, 1), secret.stdout)
                self.assertIn('a secret', secret.stderr)
                self.assertNotRegex(secret.stdout + secret.stderr, r'(?i)term|company')

    def test_their_programs_are_there(self):
        """Every program and script a profile names exists."""
        for side, path in PROFILES.items():
            profile = caller.Profile(path)
            given = [w if isinstance(w, list) else [w] for w in profile.data['programs'].values()]
            given += [profile.data['scanner'], profile.data['locks']['program'], *profile.data['points'].values()]
            named = [profile.path(w.replace('{root}', profile.root).replace('{profile}', path))
                     for words in given for w in words if '/' in w or w == '{profile}']  # fmt: skip
            self.assertGreater(len(named), 8)
            named += [profile.program(name) for name in caller.PROGRAMS]
            for entry in profile.section('commands').values():
                named += [w for w in profile.argv(entry['run']) if w.startswith('/')]
            for entry in profile.section('points').values():
                named += [w for words in entry for w in profile.argv(words) if w.startswith('/')]
            publication = profile.section('publication')
            for words in [publication['version']['run'], publication['orders'].get('root') or [],
                          publication.get('documents') or [], *(publication.get('plans') or {}).values()]:  # fmt: skip
                named += [w for w in profile.argv(words) if w.startswith('/')]
            missing = sorted({p for p in named if re.search(r'\.(sh|py|json)$', p) and not os.path.isfile(p)})
            self.assertEqual((side, missing), (side, []))

    def test_who_an_agent_is(self):
        """Both profiles say an agent runs the command by the variable the command of today reads for its commits."""
        old = {'product': 'scripts/aiwp-cmds.sh', 'maintenance': 'tests/caw-work.sh'}
        for side, path in PROFILES.items():
            profile = caller.Profile(path)
            with open(profile.path(old[side]), encoding='utf-8') as handle:
                read = re.findall(r'\[ -[nz] "\$\{(\w+):-\}" \][^\n]*\[#automatic-agent-commit\]', handle.read())
            self.assertEqual((side, set(read)), (side, {profile.data['agent_env']}))

    def test_the_clock_of_the_dates(self):
        """I-624, I-696, I-874: the versions and the release paths are dated by UTC in the product and by local time in
        the maintenance, as the command of each side dates them (date -u, date): the one value caller.publication.date
        the context of a call reads."""
        old = {'product': 'scripts/aiwp-flow.sh', 'maintenance': 'tests/lib/flow.sh'}
        for side, path in PROFILES.items():
            profile = caller.Profile(path)
            with open(profile.path(old[side]), encoding='utf-8') as handle:
                read = {'utc' if flag else 'local' for flag in re.findall(r'date( -u)? \+%Y-%m-%d\)', handle.read())}
            ctx = release_context.CallContext(profile, '', False, True)
            self.addCleanup(ctx.close)
            self.assertEqual((side, ctx.clock), (side, {'product': 'utc', 'maintenance': 'local'}[side]))
            self.assertEqual((side, read), (side, {ctx.clock}))

    def test_a_repository_not_adopted(self):
        """I-133: a start from before the adoption is taken by the product and refused by the maintenance."""
        given = {side: caller.Profile(path).caller.get('pre_adoption') for side, path in PROFILES.items()}
        self.assertEqual(given, {'product': None, 'maintenance': 'refuse'})

    def test_each_works_on_what_its_profile_gives_from_another_folder(self):
        """AC-3, each profile: copied with its root in a layout of its own, its remote and its agent's variable
        changed, and read from a folder that is no part of either tree, every place the command and its scripts get is
        the copy's: the facts of the scripts of one side, each absolute place of an argv of the profile (in the copy's
        layout or the command's own folder), the remote and the agent's variable given to the programs of one side, and
        the command's own status, which reads the copy's works."""
        for side, path in PROFILES.items():
            with tempfile.TemporaryDirectory() as folder:
                folder = os.path.realpath(folder)
                copy = self.beside(path, folder)
                with open(copy, encoding='utf-8') as handle:
                    data = json.load(handle)
                data.update(remote='upstream', agent_env='SAMPLE_AGENT')
                with open(copy, 'w', encoding='utf-8') as handle:
                    json.dump(data, handle)
                root, elsewhere = data['root'], os.path.join(folder, 'elsewhere')
                os.makedirs(elsewhere)
                facts_py = os.path.join(COMMAND, 'lib', 'side_facts.py')
                done = run([sys.executable, '-I', '-B', facts_py, copy, 'settings'], cwd=elsewhere)
                self.assertEqual((side, done.returncode), (side, 0), done.stderr)
                facts = dict(word.split('=', 1) for word in shlex.split(done.stdout))
                self.assertEqual((side, facts['root'], facts['remote']), (side, root, 'upstream'))
                self.assertEqual((side, facts['works']), (side, os.path.join(root, '.work', 'clones')))
                self.assertTrue(facts['scripts'].startswith(folder + os.sep), (side, facts['scripts']))
                self.assertTrue(facts['data_repository'].startswith(root), (side, facts['data_repository']))
                profile = caller.Profile(copy)
                publication = profile.section('publication')
                argvs = [
                    publication['version']['run'],
                    publication['documents'],
                    publication['fix']['down'],
                    *profile.section('words').values(),
                    *(e['run'] for e in profile.section('commands').values()),
                ]
                places = [word for words in argvs for word in profile.argv(words) if word.startswith('/')]
                self.assertGreater(len(places), 10, side)
                outside = [p for p in places if not p.startswith((folder + os.sep, COMMAND + os.sep))]
                self.assertEqual((side, outside), (side, []))
                version = profile.argv(publication['version']['run'])
                self.assertEqual(version[version.index('--remote') + 1], 'upstream', side)
                migration = profile.argv(profile.section('words')['migration'])
                self.assertEqual(migration[migration.index('--agent-env') + 1], 'SAMPLE_AGENT', side)
                self.assertIn(root, profile.argv(publication['documents'])[-1], side)
                done = run(['bash', SCRIPT, '--profile', copy, 'status', '1999-01-01-none'], cwd=elsewhere)
                self.assertEqual((side, done.returncode), (side, 0), done.stderr)
                self.assertIn('no work 1999-01-01-none', done.stdout + done.stderr)
                self.assertNotIn(os.path.dirname(os.path.dirname(COMMAND)), done.stdout + done.stderr, side)

    def test_no_place_of_its_own_folder_and_no_logic_of_a_component(self):
        """AC-11: from its own folder a file of the command finds only its own code (its lib/, its scripts, usage.txt),
        never a place above it, nor a place from the folder of a program it is given; no file pushes, creates a tag,
        moves a ref or writes a session's PATH itself (workbranch, publication, session-env do), and none reads the
        session's variables by their names: the profile names them."""
        own = re.compile(r'BASH_SOURCE|__file__|command_folder|COMMAND_FOLDER')
        above = re.compile(r'\.\./|/\.\.(\W|$)|pardir|[\'"]\.\.[\'"]')
        from_program = re.compile(r'dirname "\$\w+"\)/\.\.')
        component = re.compile(
            r'\bgit\b(\s+-C\s+\S+)?\s+(push|update-ref)\b|\bgit\b(\s+-C\s+\S+)?\s+tag\s+-[afdm]|'
            r"\[\s*'git',[^\]]*'(push|update-ref)'|export PATH="
        )
        session = re.compile(
            r'(\$\{?|environ(\.get)?\(\s*\[?\s*[\'"])(CLAUDECODE|CLAUDE_CODE_SESSION_ID)\b|\{0,127\}|\$\{!session_env|'
            r'environ(\.get)?\(\s*(variable|locks)'
        )
        found = []
        for folder, dirs, files in os.walk(COMMAND):
            dirs[:] = [d for d in dirs if d not in ('__pycache__', 'tests')]
            for name in files:
                if not name.endswith(('.sh', '.py')):
                    continue
                rel = os.path.relpath(os.path.join(folder, name), COMMAND)
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    for number, line in enumerate(handle, 1):
                        code = line.split(' #', 1)[0] if not line.lstrip().startswith('#') else ''
                        if (own.search(code) and above.search(code)) or from_program.search(code):
                            found.append(f'{rel}:{number}: a place from its own folder: {line.strip()}')
                        if component.search(code) or session.search(code):
                            found.append(f'{rel}:{number}: what a component or the profile gives: {line.strip()}')
        self.assertEqual(found, [])

    def test_what_installs_is_a_product_path_of_the_maintenance(self):
        """Every folder an installation receives (AIWP_INCLUDED of the product's aiwp.sh) and install.sh are product
        paths of the maintenance's version program: a change only there gives a product version too."""
        path = PROFILES['maintenance']
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        root = os.path.normpath(os.path.join(os.path.dirname(path), data['root']))
        words = data['caller']['publication']['version']['run']
        paths = [words[n + 1] for n, word in enumerate(words) if word == '--product-path']
        with open(os.path.join(root, 'workspace', 'scripts', 'aiwp.sh'), encoding='utf-8') as handle:
            included = re.search(r'(?m)^AIWP_INCLUDED="([^"]+)"', handle.read()).group(1)
        for source in [entry.split('=')[0] for entry in included.split()] + ['install.sh']:
            covered = [p for p in paths if source == p or (p.endswith('/') and source.startswith(p))]
            self.assertTrue(covered, (source, paths))

    def test_one_command_for_both(self):
        """No file of the command holds the names of the retired validation, nor a side's name in a condition."""
        retired = re.compile('|'.join(f'{word}-terms' for word in ('core', 'accept', 'repo')) + '|AIWP_' + 'TERMS')
        for folder, dirs, files in os.walk(COMMAND):
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for name in files:
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    self.assertIsNone(retired.search(handle.read()), name)
        for name in (
            'aiwp-cmds.sh',
            *(f'lib/{n}' for n in os.listdir(os.path.join(COMMAND, 'lib')) if n[-3:] == '.py'),
        ):
            with open(os.path.join(COMMAND, name), encoding='utf-8') as handle:
                self.assertNotRegex(handle.read(), r'(if|case|==|=).*\b(product|maintenance)\b', name)


if __name__ == '__main__':
    unittest.main()

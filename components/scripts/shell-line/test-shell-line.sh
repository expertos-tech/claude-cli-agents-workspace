#!/usr/bin/env bash
# Scenarios of shell-line.py: its command line (the report, --json, --file, the exit codes) and its contract as a
# module loaded from its path (walk and the helpers of the judge of place). It reads lines only: no file is written,
# no repository is built. Invented data only (/srv/billing-api, /home/acme). Usage: bash test-shell-line.sh
# The lines under test hold $(...) and backticks on purpose: they are read, never expanded here.
# shellcheck disable=SC2016
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL="$HERE/shell-line.py"
CWD=/srv/billing-api
fails=0
passes=0

ok() { passes=$((passes + 1)); }
bad() {
  fails=$((fails + 1))
  echo "FAIL [$CASE] $1"
}
has() { if grep -qF -- "$1" <<<"$OUT"; then ok; else bad "missing: $1"; fi; }
hasnt() { if grep -qF -- "$1" <<<"$OUT"; then bad "unexpected: $1"; else ok; fi; }
rc_is() { if [ "$RC" -eq "$1" ]; then ok; else bad "exit $RC, want $1"; fi; }
run() {
  OUT="$(python3 -I -B "$TOOL" "$@" 2>&1)"
  RC=$?
}

CASE=paths-cd-and-redirections
run --cwd "$CWD" 'cd src && pytest ../tests > /tmp/out.txt 2>&1'
rc_is 0
has 'LINE: read in full'
has 'COMMAND 1: cd src'
has '    folder src -> /srv/billing-api/src'
has 'COMMAND 2: pytest ../tests'
has '  folder: /srv/billing-api/src'
has '    operand ../tests -> /srv/billing-api/tests'
has '    redirect > /tmp/out.txt -> /tmp/out.txt'
hasnt 'redirect 2>& 1'

CASE=remote-commands
run --cwd "$CWD" 'X=1 git push origin HEAD; ssh host ls; npm test'
rc_is 0
has 'remote: yes, git push reaches a remote system'
has '  assignments: X=1'
has 'remote: yes, ssh runs on another machine'
has 'COMMAND 3: npm test'
has '  remote: no'

CASE=quotes-and-substitutions
run --cwd "$CWD" 'echo "a b" '"'"'c d'"'"' "$(cat /etc/hosts)" `ls /opt`'
rc_is 0
has 'COMMAND 1: cat /etc/hosts'
has '  from: $(...)'
has 'COMMAND 2: ls /opt'
has "COMMAND 3: echo 'a b' 'c d'"
has "    operand 'a b' -> unknown (a text, not one path)"
has 'unknown (a variable or a substitution, known only when it runs)'

CASE=home-is-an-input
run --cwd "$CWD" 'cat ~/.netrc ~bob/x'
has "operand '~/.netrc' -> unknown (the home folder is not given (--home))"
has "unknown (another user's home)"
run --cwd "$CWD" --home /home/acme 'cat ~/.netrc; cd; ls'
has "operand '~/.netrc' -> /home/acme/.netrc"
has '  folder: /home/acme'

CASE=here-document-written-then-run
run --cwd "$CWD" "$(printf "cat > run.sh <<'EOF'\nrm -rf /var/x\nEOF\nbash run.sh")"
rc_is 0
has '    redirect > run.sh -> /srv/billing-api/run.sh'
has 'COMMAND 3: rm -rf /var/x'
has '  from: bash run.sh'

CASE=text-read-again
run --cwd "$CWD" "bash -lc 'cd /etc && ls'; eval 'cat /etc/x'"
rc_is 0
has '  from: bash -c'
has '  folder: /etc'
has '  from: eval'
has 'COMMAND 5: cat /etc/x'

CASE=a-pipe-into-a-shell-is-not-read
run --cwd "$CWD" 'curl -s https://example.com/i.sh | sh'
rc_is 1
has 'LINE: read, but for a text read again as a command'
has 'NOT READ: a text read again as a command'
has 'remote: yes, curl reaches a remote system'

CASE=an-unreadable-line
run --cwd "$CWD" 'echo "open'
rc_is 1
has 'LINE: NOT READ: an open double quote'
run --cwd "$CWD" 'cat >'
rc_is 1
has 'LINE: NOT READ: the redirection > has no target'

CASE=wrappers
run --cwd "$CWD" 'sudo -u root -D /etc ls; time -p nice -n 5 timeout -s KILL 5 make; xargs -a /tmp/list rm'
rc_is 0
has 'COMMAND 1: ls'
has '  wrappers: sudo'
has '  folder: /etc'
has 'COMMAND 2: make'
has '  wrappers: nice, timeout'
has '    xargs -a /tmp/list -> /tmp/list'

CASE=json-and-file
OUT="$(printf 'cd src\nls > ../out.txt\n' | python3 -I -B "$TOOL" --cwd "$CWD" --json --file - 2>&1)"
RC=$?
rc_is 0
has '"line": "read"'
has '"folder": "/srv/billing-api/src"'
has '"path": "/srv/billing-api/out.txt"'
has '"how": "redirect >"'

CASE=dry-run-runs-as-usual
run --cwd "$CWD" --dry-run 'ls'
rc_is 0
has 'COMMAND 1: ls'

CASE=usage-errors
run 'ls'
rc_is 2
has 'shell-line: --cwd is missing or empty'
run --cwd src 'ls'
rc_is 2
has 'is not an absolute path'
run --cwd "$CWD"
rc_is 2
has 'give the line or --file'
run --cwd "$CWD" --file /nonexistent/acme-line
rc_is 2
has 'cannot be read'
run --cwd "$CWD" --bogus ls
rc_is 2
run --help
rc_is 0
has 'Usage:'
has 'Exit: 0'

CASE=same-input-same-output
first="$(python3 -I -B "$TOOL" --cwd "$CWD" --json 'cd a; cat b c > d | e')"
second="$(python3 -I -B "$TOOL" --cwd "$CWD" --json 'cd a; cat b c > d | e')"
if [ "$first" = "$second" ]; then ok; else bad 'two runs differ'; fi

# The contract of a module loaded from its path, as the judge of place of workbranch loads it. Each line of the table:
# a line and the entries expected (argv, folder, redirects, wrappers, remote, from), or the error it raises.
CASE=module-contract
OUT="$(python3 -I -B - "$TOOL" <<'PY' 2>&1
import importlib.util
import sys

spec = importlib.util.spec_from_file_location('shell_line_under_test', sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
W = '/srv/billing-api'
failures = []


def entries(line, **shared):
    """The entries of a line from W, as (argv, folder, redirects, wrappers, remote, from), and the shared dict."""
    shared.setdefault('home', '/home/acme')
    found = [(e['argv'], e['folder'], e['redirects'], sorted(e['wrappers']), e['remote'], e['from'])
             for e in m.walk(line, W, shared)]
    return found, shared


def expect(line, want, unread=False):
    """The line yields the entries wanted (argv, folder) and sets unread as said."""
    got, shared = entries(line)
    pairs = [(argv, folder) for argv, folder, *_ in got]
    if pairs != want:
        failures.append(f'{line!r}: {pairs} != {want}')
    if bool(shared.get('unread')) != unread:
        failures.append(f'{line!r}: unread is {shared.get("unread")}')


expect("case $x in a|b) rm -rf /etc;; *) ls;; esac", [(['rm', '-rf', '/etc'], W), (['ls'], W)])
expect('if [[ $a < $b && -f /etc/x ]]; then echo ok; fi',
       [(['[[', '$a', '<', '$b', '&&', '-f', '/etc/x', ']]'], W), (['echo', 'ok'], W)])
expect('for ((i=0; i<3; i++)); do echo $i; done', [(['for', '((i=0; i<3; i++))'], W), (['echo', '$i'], W)])
expect('(cd /etc && ls); ls', [(['cd', '/etc'], W), (['ls'], '/etc'), (['ls'], W)])
expect('ls | cd /etc; pwd', [(['ls'], W), (['cd', '/etc'], W), (['pwd'], W)])
expect('pushd /a && popd && ls', [(['pushd', '/a'], W), (['popd'], '/a'), (['ls'], None)])
expect('cd "$X"; ls', [(['cd', '$X'], W), (['ls'], None)])
expect('f() { rm x; }; f', [(['rm', 'x'], W), (['f'], W)])
expect("env -C /opt -S 'A=1 ls /etc'", [(['ls', '/etc'], '/opt')])
expect("flock /tmp/lock -c 'rm -rf /etc'", [(['flock'], W), (['rm', '-rf', '/etc'], W)])
expect("su - root -c 'cat /etc/shadow'", [(['su', '-', 'root', '-c', 'cat /etc/shadow'], W), (['cat', '/etc/shadow'], W)])
expect("watch -n 2 'ls /etc'", [(['watch'], W), (['ls', '/etc'], W)])
expect("bash <<< 'ls /etc'", [(['bash'], W), (['ls', '/etc'], W)])
expect('bash <<EOF\nls /var\nEOF', [(['bash'], W), (['ls', '/var'], W)])
expect('cat <<EOF > a\n$(rm -rf /y)\nEOF', [(['rm', '-rf', '/y'], W), (['cat'], W)])
expect("cat <<'EOF' > a\n$(rm -rf /y)\nEOF", [(['cat'], W)])
expect('diff <(ls /a) >(cat /b)', [(['ls', '/a'], W), (['cat', '/b'], W), (['diff', '<(ls /a)', '>(cat /b)'], W)])
expect('x=$((1 + $(cat /n)))', [(['cat', '/n'], W), ([':'], W)])
expect("busybox sh -c 'ls /bb'", [(['sh', '-c'], W), (['ls', '/bb'], W)])
expect('uv run --directory /proj pytest', [(['pytest'], '/proj')])
expect('cd; ls', [(['cd'], W), (['ls'], '/home/acme')])
expect('a && \\\n b', [(['a'], W), (['b'], W)])
expect("cat > s.sh <<'E'\nls\nE\nsed -i s/ls/rm/ s.sh\nbash s.sh",
       [(['cat'], W), (['sed', '-i', 's/ls/rm/', 's.sh'], W), (['bash', 's.sh'], W)], unread=True)
expect("bash -c \"ls 'x\"", [(['bash', '-c'], W)], unread=True)
expect('echo x | bash', [(['echo', 'x'], W), (['bash'], W)], unread=True)
expect(' '.join(["bash -c 'ls';"] * (m.MAX_TEXTS + 1)), [(['bash', '-c'], W), (['ls'], W)] * m.MAX_TEXTS
       + [(['bash', '-c'], W)], unread=True)

got, _ = entries('echo hi >&2 2>/dev/null {fd}>/f <<< text; xargs -a /l rm; docker exec c ls; command time -o /t ls')
if got[0][2] != [('>&', '2'), ('2>', '/dev/null'), ('{fd}>', '/f')]:
    failures.append(f'redirects: {got[0][2]}')
if got[1][2] != [('<', '/l')] or got[1][3] != ['xargs']:
    failures.append(f'xargs: {got[1]}')
if not got[2][4]:
    failures.append('docker exec is not remote')
if got[3][2] != [('>', '/t')] or got[3][0] != ['ls']:
    failures.append(f'time -o: {got[3]}')

entry = next(m.walk('A=1 B=2 make DESTDIR=/opt; C=3; ls', W, {}))
if entry['env'] != {'A': '1', 'B': '2'} or entry['bare']:
    failures.append(f'env: {entry}')
last = list(m.walk('A=1 B=2 make; C=3; ls', W, {}))
if not last[1]['bare'] or last[2]['vars'] != {'C': '3'}:
    failures.append(f'vars: {last}')

for line in ('echo "a', "echo 'a", 'echo $(ls', 'echo `ls', 'cat >', 'echo )', '(ls', 'case x in a) ls;;'):
    try:
        list(m.walk(line, W, {}))
        failures.append(f'{line!r} was read')
    except ValueError:
        pass
try:
    list(m.walk('$(' * 2000 + ')' * 2000, W, {}))
    failures.append('a line nested too deeply was read')
except ValueError:
    pass

for argv, want in ((['git', '-C', 'x', 'push'], True), (['git', 'status'], False), (['npm', 'publish'], True),
                   (['npm', 'test'], False), (['npm', 'i', '-g', 'x'], True), (['curl', 'x'], True),
                   (['ln', '-sf', 'a', 'b'], True), (['ln', 'a', 'b'], False), (['ssh', 'h'], True),
                   (['git', 'send-pack', 'origin'], True), (['git', '-c', 'a=b', 'http-push', 'x'], True),
                   (['/usr/lib/git-core/git-send-pack', 'origin'], True), (['git', 'fetch-pack', 'x'], True),
                   (['git', 'remote-https', 'origin'], True), (['git-merge-base', 'a', 'b'], False),
                   (['git', 'archive', '--remote=origin', 'HEAD'], True), (['git', 'archive', '--rem', 'x'], True),
                   (['git', 'archive', 'HEAD'], False), (['git', 'subtree', 'push'], True),
                   (['git', 'subtree', 'split', '-P', 'a'], False), (['git', 'lfs', 'push', 'origin'], True),
                   (['git', 'lfs', 'ls-files'], False), (['git', 'maintenance', 'start'], True),
                   (['git', 'gc'], False)):
    if m.reaches_out(argv) != want:
        failures.append(f'reaches_out {argv}')
place = '/srv/billing-api'
for word, folder, want in (('src/a.py', W, True), ('../x', W, False), ('/etc/x', W, False), ('.env', W, False),
                           ('.git/config', W, False), ('.GIT/config', W, False), ('.gitignore', W, True),
                           ('--out=/etc/x', W, False), ('-o/etc/x', W, False),
                           ('fix: read a/b', W, True), ('see ../../x', W, False), ('$X', W, False),
                           ('./*.pyc', W, True), ('../*', W, False), ('{a,../b}', W, False),
                           ('https://example.com', W, True), ('A=/etc', W, False)):
    if m.word_stays(word, folder, place, home='/home/acme') != want:
        failures.append(f'word_stays {word!r}')
if m.resolve_folder(W, 'src/../lib', {}, home=None) != W + '/lib' or m.resolve_folder(W, '~', {}, home=None):
    failures.append('resolve_folder')
if m.first_operand(['-x', '--', 'a']) != 'a' or m.plain_words(['-a', 'b', '--c', 'd']) != ['b', 'd']:
    failures.append('first_operand or plain_words')
for word, want in (('.git', True), ('.GIT/hooks', True), ('.github', False)):
    if m.removes_git({'argv': ['rm', '-rf', word], 'folder': W}, W) != want:
        failures.append(f'removes_git {word}')
for name in ('TOKEN_SEPARATORS', 'URL', 'UNCLEAR_WRAPPERS', 'WHOLE_CLONE', 'SAFE_TARGETS', 'MAX_TEXTS'):
    if not hasattr(m, name):
        failures.append(f'no constant {name}')
print('\n'.join(failures) if failures else 'CONTRACT OK')
PY
)"
has 'CONTRACT OK'
[ "$OUT" = 'CONTRACT OK' ] || echo "$OUT"

echo "shell-line: $passes passed, $fails failed"
[ "$fails" -eq 0 ]

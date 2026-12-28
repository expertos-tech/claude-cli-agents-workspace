"""The adoption of the git flow by a repository of projects/ (BR-30 of git-flow): where qa lands on its remote, and
the way down the adoption leaves pending, computed and never written. Read only: no fetch, no git that writes;
scripts/aiwp-cmds.sh qa (the adoption of the unified command) fetches first, then creates qa and records the way down.

Usage: python3 -I scripts/flow-adopt.py plan --repo <path> [--remote <name>] [--at <revision>] [--tsv]
       python3 -I scripts/flow-adopt.py --help

plan    Reads <remote>/main, <remote>/developer and <remote>/qa (--remote '': the local branches) and the tags and
        remote branches of the repository, and says one action:
  present   qa is on the remote already: it is checked and never moved (a second adoption changes nothing).
  create    qa lands on the commit of the code published in QA, found by reading only, else on the tip of main.
            The evidence, in this order, the first kind that has a usable commit winning:
              given    --at <revision>: the commit the person names (the deploy record or the image tag of the QA
                       environment shows it). One that cannot be used is refused, never replaced by another.
              rc       the newest candidate tag of the open cycle (a version tag with an rc marker whose X.Y.Z is
                       above the last final tag; every prefix the repository uses, scripts/flow-version.py).
              env-tag  the newest tag (by its commit's date) whose name has a word of the QA environment, split on
                       / - _ . (qa, hml, homolog, homologation, staging, stage, uat), as a pipeline that tags what it
                       deployed writes it; a version tag never counts here.
              branch   the newest published branch of the remote that carries a release to QA or its fixes
                       (release/*, releases/*, qa/*, fix-qa/*, fix/release-*).
              main     none of them: the tip of main.
            A commit main already holds (the code in QA went to production since) or one that shares no history with
            main is left out, said. main never moves, no history is rewritten and no base goes back.
  stop      no main or no developer on the remote (developer first: aiwp-cmds.sh developer <repo> --create), or an
            --at that names no commit, one main holds, or one with no history in common with main.
        Then the way down the adoption leaves pending (A-6 of git-flow), from the commit of qa: main not in qa, a way
        down of main (main -> qa -> developer); else qa not in developer, a way down of qa (qa -> developer); each
        taken down by the person's /bugfix --merge of the fix --create records; with the version tag on that commit,
        if any. A way down whose version tag has its descent tag (down/<tag>, scripts/git-flow.json "versions"
        "descent") is done (BR-8 of bugfix-flow).
        --tsv prints one line for scripts: action, the qa commit, the source (given, rc, env-tag, branch, main or
        present), the evidence (a tag or branch name, the revision given, or -), the target of the way down (main, qa
        or -), the commit it carries (or -), its tag (or -), main, developer, and why (stop), tab separated.

Exit codes: 0 printed; 1 stop (the reason printed); 2 usage error.
Example:
  python3 -I scripts/flow-adopt.py plan --repo projects/acme/billing-api
  python3 -I scripts/flow-adopt.py plan --repo projects/acme/billing-api --at 1a2b3c4d5e6f
"""

import importlib.util
import os
import re
import sys
from fnmatch import fnmatch

HERE = os.path.dirname(os.path.abspath(__file__))


def load_sibling(file_name):
    """Loads a script of this folder as a module (its name has a hyphen, so it cannot be imported)."""
    spec = importlib.util.spec_from_file_location(file_name[:-3].replace('-', '_'), os.path.join(HERE, file_name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fv = load_sibling('flow-version.py')
gf = fv.gf
Refused, Usage, Parser = gf.Refused, gf.Usage, gf.Parser
EXIT_OK, EXIT_REFUSED, EXIT_USAGE = gf.EXIT_OK, gf.EXIT_REFUSED, gf.EXIT_USAGE

ENV_WORDS = {'qa', 'hml', 'homolog', 'homologation', 'staging', 'stage', 'uat'}
WORD_SPLIT = re.compile(r'[/\-_.]+')
QA_BRANCH = re.compile(r'(release|releases|qa|fix-qa)/.+|fix/release-.+')
KINDS = ('rc', 'env-tag', 'branch')
KIND_TEXT = {
    'given': 'the commit you named',
    'rc': 'the newest candidate tag of the open cycle',
    'env-tag': 'the newest tag of the QA environment',
    'branch': 'the newest published release or fix branch of QA',
    'main': 'no code published in QA found: the tip of main',
}


class Candidate:
    """One piece of evidence: its kind, its name, its commit and its sort key (newest first)."""

    def __init__(self, kind, name, sha, key):
        """Keeps the parts."""
        self.kind, self.name, self.sha, self.key = kind, name, sha, key
        self.verdict = None


class Plan:
    """The result: the action, the qa commit, its source and evidence, the way down, the lines to show."""

    def __init__(self):
        """Starts empty."""
        self.action, self.qa, self.source, self.evidence = 'stop', None, None, None
        self.down, self.down_sha, self.down_tag = None, None, None
        self.main, self.developer, self.why = None, None, ''
        self.seen = []


class Reader(fv.Reader):
    """Reads one repository: its permanent branches, tags, remote branches and commit dates."""

    def __init__(self, repo, remote):
        """Keeps the remote ('' reads the local branches)."""
        super().__init__(repo)
        self.remote = remote

    def branch(self, name):
        """The commit of a permanent branch: the remote-tracking ref, or with no remote the local branch; or None."""
        ref = f'refs/remotes/{self.remote}/{name}' if self.remote else f'refs/heads/{name}'
        return self.commit(ref)

    def tag_commits(self):
        """{tag name: the commit it names}, every tag of the repository."""
        out = self.read('for-each-ref', '--format=%(refname:strip=2) %(objectname) %(*objectname)', 'refs/tags')
        tags = {}
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                tags[parts[0]] = parts[2] if len(parts) == 3 else parts[1]
        return tags

    def remote_branches(self):
        """{branch name: commit} of the remote-tracking refs (none with no remote)."""
        if not self.remote:
            return {}
        prefix = f'refs/remotes/{self.remote}/'
        out = self.read('for-each-ref', '--format=%(refname) %(objectname)', prefix)
        found = {}
        for line in out.splitlines():
            ref, _, sha = line.partition(' ')
            name = ref[len(prefix) :]
            if name and name != 'HEAD':
                found[name] = sha
        return found

    def date(self, sha):
        """The committer date of a commit, in seconds (0 when it cannot be read)."""
        code, out = self.run('log', '-1', '--format=%ct', sha)
        return int(out.strip()) if code == 0 and out.strip().isdigit() else 0

    def related(self, one, other):
        """True when the two commits share history."""
        return self.run('merge-base', one, other)[0] == 0


def is_env_tag(name):
    """True when a tag name holds a word of the QA environment."""
    return any(word.lower() in ENV_WORDS for word in WORD_SPLIT.split(name))


def candidates(reader, versions):
    """The evidence of the code published in QA, per kind, each list newest first."""
    tags = reader.tag_commits()
    fmt = fv.tag_format(tags, versions)
    final = fmt.last(False)
    found = {kind: [] for kind in KINDS}
    for tag in fmt.tags:
        if tag.candidate and (final is None or tag.version > final.version):
            found['rc'].append(Candidate('rc', tag.name, tags[tag.name], tag.key()))
    version_names = {tag.name for tag in fmt.tags}
    for name, sha in tags.items():
        if name not in version_names and is_env_tag(name):
            found['env-tag'].append(Candidate('env-tag', name, sha, (reader.date(sha), name)))
    for name, sha in reader.remote_branches().items():
        if QA_BRANCH.fullmatch(name):
            found['branch'].append(Candidate('branch', name, sha, (reader.date(sha), name)))
    for kind in KINDS:
        found[kind].sort(key=lambda c: c.key, reverse=True)
    return found, fmt


def unusable(reader, sha, main):
    """Why a commit cannot hold qa, or None: main already holds it, or it shares no history with main."""
    if sha != main and reader.is_ancestor(sha, main):
        return 'main already holds it (it went to production since)'
    if not reader.related(sha, main):
        return 'it shares no history with main'
    return None


def way_down(reader, plan, fmt, versions=None, pairs=None):
    """Sets the way down the adoption leaves pending, from the commit of qa. A way down whose upper commit carries a
    version tag whose descent tag (versions "descent", down/<tag>) exists is done (BR-8 of bugfix-flow): never by
    content. The commit may carry version tags of several series (v0.2.1-rc.1 and vm0.2.1-rc.1): the descent tag of
    any of them counts. The pairs come from the flow's table (gf.Flow.way_down_pairs; given, else the table of
    scripts/git-flow.json), top first; the commit of each branch is the plan's field of that name."""
    if pairs is None:
        pairs = gf.load_flow().way_down_pairs()
    tags = reader.tag_commits()
    descent = (versions or {}).get('descent')
    pattern = descent.replace(gf.DESCENT_SLOT, '*') if descent else None
    for upper, below in pairs:
        sha, lower = getattr(plan, upper, None), getattr(plan, below, None)
        if not sha or not lower or reader.is_ancestor(sha, lower):
            continue
        held = [t for t in fmt.tags if tags.get(t.name) == sha]
        tag = max(held, key=fv.Tag.key).name if held else None
        names = [n for n, s in tags.items() if s == sha and not fnmatch(n, pattern)] if descent else []
        if any(descent.replace(gf.DESCENT_SLOT, n) in tags for n in names):
            continue
        plan.down, plan.down_sha, plan.down_tag = upper, sha, tag
        return


def choose(reader, plan, found, given):
    """Sets the commit of qa from the evidence: --at, else the first kind with a usable commit, else main."""
    if given is not None:
        sha = reader.commit(given)
        if not sha:
            raise Refused(f'--at {given} names no commit of {reader.repo}')
        why = unusable(reader, sha, plan.main)
        if why:
            raise Refused(f'--at {given} cannot hold qa: {why}; main never moves and no base goes back')
        plan.qa, plan.source, plan.evidence = sha, 'given', given
        return
    for kind in KINDS:
        for cand in found[kind]:
            cand.verdict = unusable(reader, cand.sha, plan.main)
            plan.seen.append(cand)
            if cand.verdict is None and plan.qa is None:
                plan.qa, plan.source, plan.evidence = cand.sha, kind, cand.name
                cand.verdict = 'taken'
    if plan.qa is None:
        plan.qa, plan.source, plan.evidence = plan.main, 'main', None


def make_plan(reader, versions, given=None, pairs=None):
    """The Plan of the adoption of one repository; pairs: the way-down pairs of the flow's table (way_down)."""
    plan = Plan()
    plan.main, plan.developer = reader.branch('main'), reader.branch('developer')
    where = f'the remote ({reader.remote})' if reader.remote else 'the repository'
    if not plan.main:
        plan.why = f'no main on {where}: the flow needs main, the code released for production'
        return plan
    if not plan.developer:
        plan.why = (f'no developer on {where}: bring it first (bash scripts/aiwp-cmds.sh developer <repo> --create, '
                    'in /normalize-projects), then adopt qa')  # fmt: skip
        return plan
    found, fmt = candidates(reader, versions)
    present = reader.branch('qa')
    if present:
        plan.action, plan.qa, plan.source = 'present', present, 'present'
    else:
        choose(reader, plan, found, given)
        plan.action = 'create'
    way_down(reader, plan, fmt, versions, pairs)
    return plan


def short(sha):
    """The short form of a sha, or -."""
    return sha[:12] if sha else '-'


def readable(plan, given):
    """The lines a person reads."""
    if plan.action == 'stop':
        return [f'STOP: {plan.why}']
    lines = []
    if plan.action == 'present':
        lines.append(f'qa: present at {short(plan.qa)}: checked, never moved')
        if given is not None:
            lines.append(f'attention: --at {given} is not used: qa is on the remote already')
    else:
        evidence = f' {plan.evidence}' if plan.evidence else ''
        lines.append(f'qa: to create at {short(plan.qa)}, {KIND_TEXT[plan.source]}{evidence}')
    for cand in plan.seen:
        verdict = 'taken' if cand.verdict == 'taken' else f'left out: {cand.verdict or "an earlier one was taken"}'
        lines.append(f'  evidence: {cand.kind} {cand.name} at {short(cand.sha)}: {verdict}')
    lines.append(f'main: {short(plan.main)}, never moved; developer: {short(plan.developer)}')
    if plan.down == 'main':
        lines.append(f'way down pending: main at {short(plan.main)} is not in qa: main -> qa -> developer, by /bugfix '
                     '--merge of the fix --create records')  # fmt: skip
    elif plan.down == 'qa':
        lines.append(f'way down pending: qa at {short(plan.qa)} is not in developer: qa -> developer, by /bugfix '
                     '--merge of the fix --create records')  # fmt: skip
    else:
        lines.append('way down pending: none (main in qa, qa in developer)')
    return lines


def tsv(plan):
    """The line for scripts."""
    fields = (
        plan.action, plan.qa, plan.source, plan.evidence, plan.down, plan.down_sha, plan.down_tag, plan.main,
        plan.developer, plan.why,
    )  # fmt: skip
    return '\t'.join(field or '-' for field in fields)


def cmd_plan(args):
    """Prints the plan of the adoption of one repository."""
    reader = Reader(args.repo, args.remote)
    flow = gf.load_flow(args.flow_file)
    plan = make_plan(reader, flow.versions, args.at, flow.way_down_pairs())
    print(tsv(plan) if args.tsv else '\n'.join(readable(plan, args.at)))
    return EXIT_REFUSED if plan.action == 'stop' else EXIT_OK


def parse_args(argv):
    """The parsed command line."""
    parser = Parser(prog='flow-adopt.py', add_help=False)
    sub = parser.add_subparsers(dest='command')
    sub.required = True
    one = sub.add_parser('plan', add_help=False)
    one.add_argument('--repo', required=True)
    one.add_argument('--remote', default='origin')
    one.add_argument('--at')
    one.add_argument('--tsv', action='store_true')
    return parser.parse_args(argv)


def main(argv=None, flow_file=gf.FLOW_FILE):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ('--help', '-h') or '--help' in argv[1:]:
        print(__doc__, file=sys.stdout if argv else sys.stderr)
        return EXIT_OK if argv else EXIT_USAGE
    try:
        args = parse_args(argv)
        args.flow_file = flow_file
        return cmd_plan(args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_REFUSED


if __name__ == '__main__':
    sys.exit(main())

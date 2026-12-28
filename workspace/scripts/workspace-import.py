"""Imports the work of an older workspace into this one, losing nothing: its git repositories copied whole into
projects/ (with their worktrees and work clones under projects/.imported/, and their branches), the folders the person
takes as POCs, tools or projects copied whole (into custom/pocs/, custom/tools/, or projects/ as new local
repositories, with their history when there is one), its pending work and its backlog as requests in
custom/requests/to-do/, each created through the index of custom/ (scripts/index.py add: its summary, keywords, focus
and ready in the index, not in the file). Its rules are listed, never imported.

The older workspace is only read: every git call takes no optional lock and runs none of its hooks, fsmonitor,
filters, textconv or signature checks, and copying is a file copy; nothing of it runs, nothing is written there. No
value of a file is ever printed, nor written in the state, the plan or a request: a .env, a key or a file gitleaks
flags is named by its path and kind only. The script does every step that is a fact and keeps the state in
custom/migrations/import-<yyyy-mm-dd>.json (-2, -3... for another scan the same day). It asks only what needs
judgement, as questions with their evidence:
  R-n  a repository outside the projects folder in scratch of the older workspace (a dot folder, or a folder its
       own repository ignores; its evidence says so): "project", "data" (of the older workspace) or "backlog" (its
       markdown files become backlog items; not brought); any other repository outside the projects folder is a
       candidate (C-n), asked here only once no round took it: "data" or "backlog". A clone of it follows the
       answer. One whose origin is the older workspace itself, one of its worktrees, or a place of its own tree that
       is no other repository, worktree or bare repository (a worktree removed since) is its own work: listed, never
       asked. A local origin under the root it had before it was copied here is read as the same path under the
       folder
  P-n  the destination in projects/ of a repository whose path is no kebab-case path under the projects folder, or
       is taken: a kebab-case path, or "skip" (not brought)
  D-n  a folder of documents only (.md .docx .pdf .xlsx .pptx, no code), the outermost one, that no repository,
       worktree or candidate holds, out of the instruction, backlog and own folders: "candidate" (a project of
       documents or a guide: it is then asked as C-n) or "leave" (left behind). Its evidence is its tree, paths and
       sizes: the model judges it from that alone and opens none of its files
  C-n  a candidate: a folder with no repository of its own that no tool of tools/ covers (the outermost folder
       with a code file of its own: a build or package manifest, a Dockerfile or compose file, or one of .go .py .ts
       .tsx .js .jsx .mjs .cjs .java .kt .cs .rb .php .rs .swift .c .h .cpp .sh .ps1 .tf .hcl .sql; its subfolders
       its parts, its top files, deploy/ and docs/ with it; a folder named like a tool of this workspace; a folder of
       documents answered candidate), or a repository outside the projects folder, not in scratch. Its evidence:
       size, file count, the top 5 extensions, manifests, parts, and the files the older workspace's own repository
       tracks there with the commits that touch it (a count git cannot make is said, never 0); a repository: the
       commits of its HEAD, its branches and remote first. All of it in one line too. The person classifies the
       candidates in three rounds, in this order: POCs, tools, projects (answer --kind); the ones a round takes
       leave the next rounds, and what no round takes is left behind ("leave"; a repository is then R-n). A
       candidate taken goes to custom/pocs/<name>, custom/tools/<name> or projects/<name> (kebab-case, -2... when
       taken; a repository taken as a project is brought as one, its destination asked as P-n). None is asked
       inside a repository or a worktree (valid or orphan), in an instruction folder or the older workspace's
       scripts/, nor for scratch of the older workspace (inside a dot folder, or a folder its own repository
       ignores, outside the projects folder): counted only
  B-n  a backlog item, asked once the rounds are closed: the project, POC or tool it is about (a project brought,
       or a candidate taken, by the name of its destination: projects/<name>, custom/pocs/<name>,
       custom/tools/<name>), its request an idea (ready false) whose focus in the index names it; or "workspace"
       (about the older workspace itself, its process or its tools, not one of this import: dropped). Asked for
       markdown in a backlog folder (backlog/, ideas/, todo/, requests/) of the older workspace's own tree, and for
       the markdown of a repository answered backlog; never for one of another repository (a data repository's
       backlog folder included) nor for scratch of the older workspace (a dot folder, or a folder its own repository
       ignores): those are counted in the plan
  L-n  a place that links of what is copied name and that this workspace will not hold (a place of the older
       workspace no copy brings, or one outside it: the home folder...), asked once the rounds are closed, by that
       place, with the links that name it: "bring" (recommended: copied once into projects/.imported/.links/<l-n>-
       <name>, its links pointed at that copy), "keep" (its links stay as they are; never for a link of a git
       folder, where git would read or run what it names) or "remove" (its links left out of the copy); bring needs
       a place that exists. The plan may be written with an L-n open (it names it with its recommendation); apply
       waits for every answer
What a candidate taken brings. What the person chose is the project: its folder is copied whole, as it is (every
file, .env files, keys, ignored files and build folders included, and every repository, worktree and bare repository
inside it, with its own git folder: none of them asked or copied on its own; modes and times kept; links as links
(the link policy below); a FIFO made again, never opened; what cannot be read named, only in the source). Only its
selection is committed: the files the older workspace's repository tracks in the folder plus those it neither
tracks nor ignores (a repository candidate: its own repository's), every file when there is no such repository or it
ignores the whole folder; never a .env or .env.* (but .env.example), a key, a certificate or a credential file, an
ignored file, a build or data folder, what is no regular file nor link, a repository or worktree inside it, or a file
gitleaks (of the toolbox, --redact, the history config) flags in copies of the selection under tmp/, scanned at plan
and again at apply; a word in a file's name is no reason. What is not committed stays in the working tree, listed by
path in the .git/info/exclude of its repository (the project's, or for a POC or a tool custom/'s or the work clone's,
then also copied to custom/<type>/<name>/ and listed in the exclude of the repository of its type, never over a file
there); the plan names each by path and kind before apply. A project taken: a new local repository at projects/<name>,
branch main, no remote, over its copy. When the older workspace's repository tracks the folder, its history is split
from it (git subtree split --prefix, in a temporary clone under tmp/, never in the source) and fetched whole, findings
or not, then one commit adds what the selection has beyond it (none when equal); otherwise, or when its objects are not
whole, one commit "import from the older workspace", and the plan says why. A history's findings (a .env, a key or a
credential file a commit held, and what gitleaks finds in its commits; file, commit and rule, never the value) are named
in the project's pending-work request. A POC or a tool taken: custom/pocs/<name> or custom/tools/<name>, a folder of the
repository of its type, with its row in the index of the type (as scripts/init-repo.sh writes it). The route is chosen
per type at apply and kept in the state: when custom/<type> is no repository yet, the item is first brought into the
custom layer's repository and, after the import's commit, scripts/custom-repos.sh apply custom/<type> makes the
repository of the type from that history (the items on its developer, main on the same commit, custom/ ignoring it, what
custom/ left uncommitted listed in its .git/info/exclude); when it exists, nothing is committed on its developer: the
items go into a work clone of it (scripts/aiwp-cmds.sh open feat/import-<slug> custom/<type> --work
<yyyy-mm-dd>-import-<slug>), in one commit "chore(<type>): import <names> from an older workspace", its hooks pushing
that branch after the secret scan like any work, and enter by the person's /merge of that work. When its source is a
repository whose objects are whole, its HEAD's history enters under that folder (git subtree add from a temporary clone
under tmp/); a history with findings goes to the local ref refs/imports/<kind>/<name>/HEAD of custom/ instead, which no
branch push carries, and its files come in the import's commit; otherwise its files alone. Every other ref of that
repository (its branches, tags, stash entries and the heads of its worktrees) goes to local refs under
refs/imports/<kind>/<name>/ of custom/, which no branch push carries; its git folder is copied whole to
projects/.imported/.custom/<pocs|tools>/<name>.git, its worktrees and work clones beside it with their uncommitted work
(a work clone standing alone like a project's), and the branches of its work clones not in it to local refs under
refs/imports/<kind>/<name>/clones/<clone>/ of custom/. Its working tree is copied as it is (no .git); the temporary
clones are removed after.
Detection is by names only, nothing opened: .git, node_modules, .venv and the build and data folders dist, build,
.data, target, coverage hold no code. Every folder of the older workspace ends in one bucket of the plan: brought
(with its kind), the older workspace's own (its instructions, scripts/, backlog folders, data, its worktrees and
clones), scratch, or left behind with why (no code; documents, judged not a project; a build or data folder); a
folder that only holds others is listed by what it holds. scan refuses when a folder with code would be in none.
A repository taken as a project is copied whole into projects/<dest> (a file copy, never a fetch): its .git with every
ref, stash and object, its working tree with its uncommitted, untracked and ignored files; a nested repository is
copied on its own, at its path inside its parent. The copy is made to stand alone, nothing of it run: its hooks moved
to .git/hooks.disabled-by-import/, every setting that runs a command (a hooks path, an fsmonitor, a filter, a textconv,
a pager, a credential helper, an alias to a shell...) moved to <config file>.disabled-by-import, its alternates
resolved into it (git repack in the copy, reading the source's objects only; a gone one named) and moved aside, its
worktree entries pointed inside this workspace; the same in the git folder of each of its submodules (.git/modules/,
at any depth), of each repository inside a copy and of each bare repository in it (a folder with a HEAD, a config and
an objects folder, whatever its name); the untracked files of each git repository of the copy, nested ones included,
that its ignore rules leave visible and that are never committed by name (a .env, a key, a credential file) listed in
its .git/info/exclude; its pending-work request names each, to restore by hand. A remote that is a local path is kept
as it is, and the summary of apply names it.
The link policy: a link stays a link, everywhere, in a git folder too (a .git that is a link is a repository for the
scan, never an ordinary folder). After each copy, before anything of it is disabled, each link that names a place a
copy brings is pointed at that copy (a relative one stays relative); one that names any other place follows its L-n
answer: pointed at what was brought, kept as it is, or removed. A hooks folder that is a link is always moved aside.
One place handles them (relink) and records each, by its path here, with the target it had and the one it has now
(state links_done); the plan lists every link with its target there and the one it will have, the pending-work
request each with the one it has. No write of the import follows a link: a rename or a removal acts on the link
itself, every other write (a setting moved aside, an exclude, the objects of an alternates, a gitdir) is refused,
naming the path, when its path resolves outside this workspace, and a git folder with a link out of it is refused
before git writes there. A .git file of no repository (a submodule, a
--separate-git-dir) comes with the folder that holds it: kept when its gitdir is in this workspace, pointed at the
copy when it is in the copied folder, made the copy's own .git folder when it is another git folder outside it (its
core.worktree moved aside, then disabled as above), moved to .git.disabled-by-import when it is a worktree entry of a
repository outside it, left as it is when it names nothing.
After every copy a last check walks it: a git folder (a .git, a bare repository, a submodule's) with a hook, a setting
that runs a command, an alternates, or a link, commondir, core.worktree, worktree entry or gitdir that resolves outside
this workspace, or a link anywhere in it that names a place outside this workspace and was not answered keep, fails
the step, naming the path only, and what the step made is removed. Its worktrees
and work clones are copied whole to projects/.imported/<dest>/<name> (a dot folder: no project of this workspace): a
worktree pointed at the copy of its repository (both pointers written here, then git worktree repair in the copy, never
in the source), a work clone standing alone like a project; the branches of the work clones not in the project and
each detached worktree head (import/<name>) are added to it from the copies. Refs to a missing object come as they
are, named. An orphan worktree (a .git file whose gitdir <repository>/.git/worktrees/<name> is gone, and no such entry
left) belongs to that repository: copied as it is, its project's pending-work request names it, to compare its files
by hand. A worktree moved with the older workspace (copied from another machine or folder: its .git file and the entry
<repository>/.git/worktrees/<name> still name the old place) is paired with that entry and counted once, where it is
now: its branch or detached head from the entry, its changed files read through it (nothing written). A worktree
outside the older workspace is not copied, and named. The worktrees of the older workspace itself are one line of the
plan: their count and the folders they live under.
Missing objects (a snapshot taken while git wrote, a clone whose objects/info/alternates names a folder that is gone):
scan names each repository's refs that point to a missing object and its gone alternates (in a moved workspace, also
where that folder is under the folder now, when it is); counts leave those refs out, and a count git cannot make is
said, never taken for 0. The copy keeps them as they are; a branch that cannot be added for a missing object is
recorded as not brought and apply goes on; the pending-work request names each. A project with no remote: its request
says once that the whole repository is unpushed work, every local branch in the copy as it is.

Commands:
  scan <folder>        the inventory (read only) and the questions; writes a new state
  questions [--json]   the open questions, each with its evidence and its allowed answers; an open candidate (C-n)
                       also with round (the round open now: poc, tool, project; null once the rounds are closed) and
                       line (its evidence in one line)
  answer <id> <value> [--title <title>] [--name <name>]
                       records an answer, validated against the allowed ones (--title: the title of the request of a
                       backlog item; default its first heading); on a C-n, an adjustment that no round undoes, and
                       --name the name of its destination (kebab-case; a project: a kebab-case path), refused when
                       taken; a name the import gives (-2...) because one is taken is said in the plan; refused
                       once apply started
  answer --kind <poc|tool|project|leave> [<id>...]
                       a round: the candidates (C-n) open in it that its kind takes, none at all included, and the
                       round is closed; only the round open now (POCs, then tools, then projects), refused while a
                       D-n is open; the last one leaves behind what none took. Once the rounds are closed, the kind
                       of the candidates named (an adjustment: "X is a tool"). The plan is written again after it
  skip <project>, include <project>
                       a project (its destination, or its path in the folder) is brought (import, the default) or
                       not (skip): not brought, none of its branches, worktrees or work clones, no pending-work
                       request, a backlog item about it dropped; a repository inside a skipped one is skipped with
                       it, unless included on its own; refused once apply started
  plan                 writes custom/migrations/import-<date>.md: every project with where it goes, its size (files
                       and .git) and its status (import or skip), the branches of worktrees and work clones, the
                       candidates taken with their destination, how the history of each comes and its files with
                       what they leave out by kind, the pending work per project, the backlog, what is not imported,
                       every folder in its bucket, and last an invitation to adjust it in the person's own words;
                       refused while a question is open (a round included), and for a destination the repository
                       it goes into ignores (custom/, or the repository of its type)
  apply --yes          runs the steps of the plan once each, in order, recording each; a failed step stops there and
                       the next apply resumes from it: the copy of each repository (outermost first, a nested one at
                       its path inside its parent), the copy of each worktree and work clone, the branches of the
                       work clones and detached worktrees, the new repository of each candidate taken as a project,
                       the history of each POC and tool whose source is a repository (git subtree add: a commit of
                       custom/ or of the work clone of its type; it needs no uncommitted change to the tracked files
                       there), the files of each POC and tool with its index row, the secret scan of the backlog items
                       kept (scripts/validate.sh --only secrets), the requests, one commit of custom/ by path, then
                       the repositories of the types (scripts/custom-repos.sh apply, or the commit of the work clone,
                       named with the /merge of its work in a line "merge: ..."). A destination that exists is refused
                       with the reason. The plan gets a section Applied: how each candidate's history came, its files
                       and what they left uncommitted by kind, the findings named. Pushes nothing but the work branch
                       of a work clone, by its hooks. Refused while a
                       question is open, without --yes, or with no plan for the current answers
  status               where the import is: inventory, questions, rounds, plan, steps done and left
Options: --state <file> (default: the latest custom/migrations/import-*.json), --help.
Exit codes: 0 done; 1 refused or a step failed, with the reason; 2 usage.
Usage: python3 -I -B scripts/workspace-import.py <command> [args]
Example: python3 -I -B scripts/workspace-import.py scan ~/old-workspace
"""

import argparse
import contextlib
import datetime
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_DIR = 'custom/migrations'
REQUESTS = 'custom/requests'
# Where a new request is written, and its index (scripts/index.py, beside this script, on custom/).
REQUESTS_TO_DO = 'custom/requests/to-do'
REQUESTS_INDEX = 'custom/requests/index.json'
STATE_NAME = re.compile(r'import-(\d{4}-\d{2}-\d{2})(?:-(\d+))?\.json\Z')
SKIP_DIRS = frozenset({'node_modules', '.venv'})
# Build and data folders: no code is detected in them, and none is brought.
BUILD_DIRS = frozenset({'dist', 'build', '.data', 'target', 'coverage'})
MANIFESTS = frozenset(
    {
        'go.mod', 'package.json', 'pom.xml', 'build.gradle', 'build.gradle.kts', 'settings.gradle',
        'settings.gradle.kts', 'pyproject.toml', 'setup.py', 'requirements.txt', 'Pipfile', 'Cargo.toml',
        'composer.json', 'Gemfile', 'Makefile', 'CMakeLists.txt',
    }
)  # fmt: skip
MANIFEST_SUFFIXES = ('.csproj', '.sln', '.fsproj', '.vbproj')
# The closed lists of what has code and what is a document: names only, nothing opened.
CODE_SUFFIXES = (
    '.go', '.py', '.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.java', '.kt', '.cs', '.rb', '.php', '.rs', '.swift',
    '.c', '.h', '.cpp', '.sh', '.ps1', '.tf', '.hcl', '.sql',
)  # fmt: skip
DOC_SUFFIXES = ('.md', '.docx', '.pdf', '.xlsx', '.pptx')
COMPOSE = re.compile(r'(?:docker-)?compose(?:\.[\w-]+)?\.ya?ml\Z')
# Top folders of the older workspace that are its own (besides its instruction folders): never a candidate.
OWN_TOPS = frozenset({'scripts'})
BACKLOG_DIRS = frozenset({'backlog', 'ideas', 'todo', 'requests'})
# Folders of a backlog that hold no pending item: what was delivered or set aside.
BACKLOG_SKIP = frozenset({'done', 'qa', 'archive', 'archived'})
INSTRUCTION_FILES = frozenset({'claude.md', 'claude.local.md', 'agents.md'})
INSTRUCTION_DIRS = frozenset({'rules', '.claude', 'skills', 'agents', 'hooks'})
KEBAB = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*\Z')
# Files never opened: they may hold a secret. .env.example is the one template that is read.
SECRET_NAMES = frozenset(
    {
        'local.settings.json', '.netrc', '.pgpass', '.npmrc', '.pypirc', '.git-credentials', 'credentials',
        '.htpasswd', 'kubeconfig', 'id_rsa', 'id_dsa', 'id_ecdsa', 'id_ed25519',
    }
)  # fmt: skip
SECRET_SUFFIXES = (
    '.env', '.pem', '.key', '.p12', '.pfx', '.jks', '.keystore', '.crt', '.cer', '.der', '.kdbx', '.gpg', '.asc',
    '.tfstate', '.tfvars', '.ppk',
)  # fmt: skip
SECRET_WORDS = ('secret', 'credential', 'password', 'passwd')
# The settings of a git configuration that run a command (a hook path, a filter, a pager, an editor, a helper...):
# disabled in every copy, moved to <config>.disabled-by-import. Matched on the name, lower case; an alias or a
# submodule update runs one only when its value starts with !.
COMMAND_KEYS = re.compile(
    r'(core\.(hookspath|fsmonitor|sshcommand|pager|editor|askpass|gitproxy|alternaterefscommand)'
    r'|sequence\.editor|diff\.external|diff\..+\.(textconv|command)|filter\..+\.(clean|smudge|process)'
    r'|merge\..+\.driver|credential(\..+)?\.helper|pager\..+|interactive\.difffilter|gpg(\..+)?\.program'
    r'|gpg\.ssh\.defaultkeycommand|(diff|merge)tool\..+\.(cmd|path)|remote\..+\.(uploadpack|receivepack|vcs)'
    r'|uploadpack\.packobjectshook|include\.path|includeif\..+\.path|sendemail\..*(cmd|smtpserver)'
    r'|web\.browser|browser\..+\.(cmd|path)|man\..+\.(cmd|path)|instaweb\..+)\Z'
)
BANG_KEYS = re.compile(r'(alias\..+|submodule\..+\.update)\Z')
DISABLED = '.disabled-by-import'
# Where the worktrees and work clones of a project copied go: projects/.imported/<project>/<name>, out of every
# project's tree; a dot folder, so no tool of the workspace takes a work clone there for a project.
IMPORTED = '.imported'
# The copies of what a POC or a tool taken from a repository keeps beside custom/: its git folder (bare) and its
# worktrees, under projects/.imported/.custom/<pocs|tools>/ (a dot folder: no project's name).
CUSTOM_COPIES = f'projects/{IMPORTED}/.custom'
# Where a link's target the person answered bring is copied: projects/.imported/.links/<l-n>-<name>.
LINKS_HOME = f'projects/{IMPORTED}/.links'
LINK_ANSWERS = ('bring', 'keep', 'remove')
# How many entries of a link's target a question counts before it says "more".
MAX_COUNT = 20000
MAX_TEXT = 1_000_000
MAX_HASH_FILES = 2000
MAX_HASH_SIZE = 5_000_000
MAX_COMMITS = 20
MAX_FILES = 200
MAX_ENTRIES = 25
COVERED_SHARE = 0.5
TIMEOUT = 600
KINDS = ('R', 'P', 'D', 'C', 'B', 'L')
# The rounds of the candidates, in order: each takes some as its kind; what none takes is left behind.
ROUNDS = ('poc', 'tool', 'project')
ROUND_NAMES = {'poc': 'POCs', 'tool': 'tools', 'project': 'projects'}
C_ANSWERS = (*ROUNDS, 'leave')
HOMES = {'poc': 'custom/pocs', 'tool': 'custom/tools', 'project': 'projects'}
# What the files of a candidate leave out, by kind, in the order the plan says them; the files of the kinds named are
# listed by name (a name is no secret), the rest counted.
LEFT_KINDS = {
    'env': '.env file(s)',
    'secret-name': 'key, certificate or credential file(s)',
    'ignored': 'ignored by its repository',
    'build': 'build, data or dependency folder(s)',
    'special': 'not a regular file (a pipe, a socket, a device)',
    'secret': 'flagged by gitleaks',
    'unread': 'that could not be read (not copied: only in the source)',
    'nested': 'repository or worktree inside it, copied whole with its own git folder (never committed here)',
}
NAMED_KINDS = tuple(LEFT_KINDS)
# The index of the custom layer's POCs and tools, as scripts/init-repo.sh writes it.
INDEX_HEADS = {
    'poc': '# POCs\n\nPOCs that test hypotheses: one repository, one folder per POC.\n\n| Item | Type | Goal |\n'
    '| --- | --- | --- |\n',
    'tool': '# Tools\n\nYour own tools that support local environments, in the custom layer: one repository, one '
    "folder per tool. The\nproduct's tools are in tools/ of the workspace root.\n\n| Item | Type | Goal |\n"
    '| --- | --- | --- |\n',
}
MARK = '[#automatic-agent-commit]'
SECRET_NOTE = (
    'Its text was not copied: it holds what looks like a secret, or its name marks a file that may hold one. Read it '
    'at its source and write the request here without the secret.'
)
UNREAD_NOTE = 'Its text was not copied: it could not be read. Read it at its source.'
GIT_SAFE = ('-c', 'core.fsmonitor=false', '-c', 'log.showSignature=false')
SHA = re.compile(r'[0-9a-f]{40}(?:[0-9a-f]{24})?\Z')
GLOB_PREFIX = {'branches': 'refs/heads/', 'remotes': 'refs/remotes/'}
HEAD_MISSING = 'the HEAD of {label} has no commit, or points to a missing object'
ABOUT_WORKSPACE = 'about the older workspace itself, its process or its tools, not a project of this import'
MOVED_NOTE = (
    'its worktrees still point there; each is read where it is now. The person may repair those pointers in the '
    'older workspace with `git worktree repair`; the import never does'
)
FILTERS = {}
PATTERNS = []
# scripts/index.py once loaded (index_module).
INDEX = []


class Refused(Exception):
    """A command the state does not allow; the message says why."""


class StepFailed(Exception):
    """A step of apply that failed; the message says why."""


def secret_patterns():
    """The secret patterns of scripts/prompt-log.py (the core's list), loaded once."""
    if PATTERNS:
        return PATTERNS
    spec = importlib.util.spec_from_file_location('aiwp_prompt_log', os.path.join(HERE, 'prompt-log.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    PATTERNS.extend(module.SECRET_PATTERNS)
    return PATTERNS


def index_module():
    """scripts/index.py, beside this script, loaded once: the import creates its requests with its add."""
    if not INDEX:
        spec = importlib.util.spec_from_file_location('aiwp_index', os.path.join(HERE, 'index.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        INDEX.append(module)
    return INDEX[0]


def run_index(root, *argv):
    """(exit code, output) of one command of scripts/index.py on custom/ of the workspace, run in this process (its
    output captured, never printed); a script that cannot be loaded is exit 1, with the reason."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = index_module().main(['--root', os.path.join(root, 'custom'), *argv])
    except (OSError, ImportError, SyntaxError) as error:
        return 1, f'scripts/index.py could not be loaded: {error}'
    return code, out.getvalue()


def has_secret(text):
    """True when a text matches one of the core's secret patterns."""
    return any(pattern.search(text) for pattern, _ in secret_patterns())


def scrub(text):
    """A text of the older workspace (a commit subject, a file name) with what the core's patterns take for a secret
    replaced: it goes into the state, the plan and the requests."""
    for pattern, replacement in secret_patterns():
        text = pattern.sub(replacement, text)
    return text


def today():
    """Today's date, yyyy-mm-dd."""
    return datetime.date.today().isoformat()


def run(argv, cwd=None, stdin=None, env=None):
    """Runs a command with its output captured as text (env: variables added); a command that cannot start or passes
    TIMEOUT is code 127."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', LC_ALL='C', **(env or {}))
    try:
        return subprocess.run(
            argv, cwd=cwd, env=env, input=stdin, capture_output=True, text=True, encoding='utf-8',
            errors='replace', timeout=TIMEOUT, check=False,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(argv, 127, '', str(error))


def filter_options(path):
    """The -c options that empty every clean, smudge and process filter a repository's configuration names, so a
    status never runs one of its programs."""
    if path not in FILTERS:
        found = run(['git', *GIT_SAFE, '-C', path, 'config', '--name-only', '--get-regexp', r'^filter\..*\.']).stdout
        drivers = sorted({key[len('filter.') :].rsplit('.', 1)[0] for key in found.split()})
        FILTERS[path] = [o for d in drivers for k in ('clean', 'smudge', 'process') for o in ('-c', f'filter.{d}.{k}=')]
    return FILTERS[path]


def git(path, *args, stdin=None):
    """The output of a read-only git command in a folder of the older workspace, or None when git fails. Nothing of
    the folder runs: no optional lock, fsmonitor off, its filters emptied, no signature check."""
    result = run(['git', '--no-optional-locks', *GIT_SAFE, *filter_options(path), '-C', path, *args], stdin=stdin)
    return result.stdout if result.returncode == 0 else None


def missing_objects(path, shas):
    """The shas, of the ones given, whose object a repository does not have; empty when git cannot tell."""
    shas = [s for s in shas if SHA.fullmatch(s or '')]
    found = git(path, 'cat-file', '--batch-check', stdin=''.join(s + '\n' for s in shas)) if shas else None
    return {line.split(' ')[0] for line in (found or '').splitlines() if line.endswith(' missing')}


def broken_refs(path):
    """The refs of a repository that point to a missing object (one written while the folder was copied, or whose
    object was in a gone alternates), and HEAD when it is detached at one."""
    refs = []
    for line in (git(path, 'for-each-ref', '--format=%(objectname) %(refname)') or '').splitlines():
        sha, _, ref = line.partition(' ')
        if SHA.fullmatch(sha) and ref:
            refs.append((sha, ref))
    if git(path, 'symbolic-ref', '-q', 'HEAD') is None:
        head = (git(path, 'rev-parse', '-q', '--verify', 'HEAD') or '').strip()
        refs += [(head, 'HEAD')] if head else []
    missing = missing_objects(path, [sha for sha, _ in refs])
    return [ref for sha, ref in refs if sha in missing]


def gone_alternates(path):
    """The folders a repository's objects/info/alternates names that are gone (a clone made with --shared or
    --reference where the older workspace was before): the objects it borrowed from them are missing."""
    objects = os.path.join(path, '.git', 'objects')
    gone = []
    for line in (read_text(os.path.join(objects, 'info', 'alternates')) or '').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and not os.path.isdir(os.path.join(objects, line)):
            gone.append(scrub(line))
    return gone


def excluding(broken, *globs):
    """The rev-list arguments --branches or --remotes, each after an --exclude of the broken refs it would take, so a
    ref that points to a missing object never fails a count."""
    args = []
    for glob in globs:
        prefix = GLOB_PREFIX[glob]
        args += [f'--exclude={ref[len(prefix) :]}' for ref in broken if ref.startswith(prefix)]
        args.append(f'--{glob}')
    return args


def secret_name(name):
    """True for a file the script never opens: .env and .env.* (but .env.example), keys, certificates, credentials."""
    lower = name.lower()
    if lower == '.env.example':
        return False
    return (
        lower.startswith('.env')
        or lower in SECRET_NAMES
        or lower.endswith(SECRET_SUFFIXES)
        or any(word in lower for word in SECRET_WORDS)
    )


def unsafe_name(name):
    """True for a file that is never committed, by its name only: .env and .env.* (but .env.example), keys,
    certificates and credential files. A word in a name (reset_password.py) is no reason: gitleaks judges the text."""
    lower = name.lower()
    if lower == '.env.example':
        return False
    return lower.startswith('.env') or lower in SECRET_NAMES or lower.endswith(SECRET_SUFFIXES)


def unsafe_kind(name):
    """The kind of a file never committed: env for a .env file, else secret-name (a key or a credential)."""
    return 'env' if name.lower().startswith('.env') or name.lower().endswith('.env') else 'secret-name'


def copy_tree(source, dest, skip=frozenset()):
    """Copies a folder whole, as it is, by files only (nothing of it runs; no git): every file, .env, keys and build
    folders included, with its mode and times; a link as a link, never followed, in a git folder too (a .git that is a
    link included): the links of the copy are then pointed at the copy or asked about (Apply.relink); a FIFO made
    again, never opened. skip: paths relative to the source left out (repositories and worktrees copied on their own).
    dest must not exist or be empty. Returns {entries, unread, special}: what could not be read and what is no file,
    link, folder or FIFO (a socket, a device), each by path; neither is copied."""
    made = {'entries': 0, 'unread': [], 'special': []}
    folders = []

    def failed(error):
        """A folder os.walk cannot list: named, not copied."""
        made['unread'].append(scrub(os.path.relpath(error.filename, source)) + '/')

    os.makedirs(dest, exist_ok=True)
    for top, dirs, files in os.walk(source, onerror=failed):
        rel = os.path.relpath(top, source)
        target = os.path.normpath(os.path.join(dest, rel))
        folders.append((top, target))
        keep = []
        for name in sorted(dirs):
            path = os.path.normpath(os.path.join(rel, name))
            if path in skip:
                continue
            if os.path.islink(os.path.join(top, name)):
                files.append(name)
                continue
            os.makedirs(os.path.join(target, name), exist_ok=True)
            keep.append(name)
        dirs[:] = keep
        for name in sorted(files):
            path = os.path.normpath(os.path.join(rel, name))
            if path in skip:
                continue
            made['entries'] += 1
            kind = copy_entry(os.path.join(top, name), os.path.join(target, name))
            if kind:
                made[kind].append(scrub(path))
    for top, target in reversed(folders):
        try:
            shutil.copystat(top, target, follow_symlinks=False)
        except OSError:
            continue
    return made


def copy_entry(source, target):
    """Copies one entry that is no folder: a link as a link, a regular file with its bytes, mode and times, a FIFO
    made again. Returns None, or unread (a file that cannot be read) or special (a socket, a device)."""
    info = os.lstat(source)
    if stat.S_ISLNK(info.st_mode):
        os.symlink(os.readlink(source), target)
        os.utime(target, ns=(info.st_atime_ns, info.st_mtime_ns), follow_symlinks=False)
        return None
    if stat.S_ISFIFO(info.st_mode):
        os.mkfifo(target)
        os.chmod(target, stat.S_IMODE(info.st_mode))
        os.utime(target, ns=(info.st_atime_ns, info.st_mtime_ns))
        return None
    if not stat.S_ISREG(info.st_mode):
        return 'special'
    try:
        shutil.copy2(source, target, follow_symlinks=False)
    except OSError:
        if os.path.lexists(target):
            os.remove(target)
        return 'unread'
    return None


def remove_tree(path):
    """Removes a folder this import made, its read-only folders included (the copy keeps the modes of its source)."""
    if not os.path.lexists(path):
        return
    if os.path.isdir(path) and not os.path.islink(path):
        for top, dirs, _ in os.walk(path):
            for name in dirs:
                full = os.path.join(top, name)
                if not os.path.islink(full):
                    with contextlib.suppress(OSError):
                        os.chmod(full, stat.S_IRWXU)
        with contextlib.suppress(OSError):
            os.chmod(path, stat.S_IRWXU)
        shutil.rmtree(path, ignore_errors=True)
    else:
        os.remove(path)


def copy_objects(source, objects):
    """Copies the object files of an objects folder (loose objects and packs) into another, only reading the source;
    a file there already is kept; its info/ and multi-pack-index (derived data) are not copied."""
    for top, dirs, files in os.walk(source):
        rel = os.path.relpath(top, source)
        dirs[:] = sorted(d for d in dirs if not (rel == '.' and d == 'info'))
        target = os.path.normpath(os.path.join(objects, rel))
        os.makedirs(target, exist_ok=True)
        for name in sorted(files):
            if not name.startswith('multi-pack-index') and not os.path.lexists(os.path.join(target, name)):
                shutil.copy2(os.path.join(top, name), os.path.join(target, name))


def gitleaks(root, mode, target, log_opts=None):
    """[{file, commit, rule}] gitleaks finds in a folder (mode dir) or the commits of a repository (mode git, log_opts:
    its range), both under the workspace: the toolbox (docker/compose.yaml) with --redact and the default rules only
    (docker/config/gitleaks-history.toml). Its JSON report is read for the file, commit and rule of each finding:
    never its value, and nothing of its output is printed. StepFailed when it cannot run."""
    rel = os.path.relpath(target, root)
    argv = [
        'docker', 'compose', '--progress', 'quiet', '-f', os.path.join(root, 'docker', 'compose.yaml'), 'run', '--rm',
        '-T', 'gitleaks', mode, f'/work/{rel}', '--no-banner', '--redact', '--exit-code', '0', '--report-format',
        'json', '--report-path', '-', '--config', '/work/docker/config/gitleaks-history.toml',
    ]  # fmt: skip
    if log_opts:
        argv.append(f'--log-opts={log_opts}')
    result = run(argv, env={'WORKSPACE_DIR': root})
    try:
        found = json.loads(result.stdout) if result.returncode == 0 else None
    except ValueError:
        found = None
    if not isinstance(found, list):
        last = ((result.stderr or '').strip().splitlines() or [f'exit {result.returncode}'])[-1]
        raise StepFailed(f'the secret scan (gitleaks) could not run: {scrub(last)[:200]}; is Docker up?')
    prefix = f'/work/{rel}/'
    findings = []
    for entry in found:
        name = str(entry.get('File', ''))
        name = name[len(prefix) :] if name.startswith(prefix) else name
        findings.append({'file': scrub(name), 'commit': str(entry.get('Commit', ''))[:12], 'rule': scrub(
            str(entry.get('RuleID', 'secret')))})  # fmt: skip
    return findings


def command_settings(config):
    """[(name, value)] of the settings of a git configuration file that run a command (COMMAND_KEYS; an alias or a
    submodule update whose value starts with !). The file is read as a file: no include followed, nothing run."""
    listed = run(['git', 'config', '--file', config, '--null', '--list'])
    found = []
    if listed.returncode != 0:
        return found
    for entry in listed.stdout.split('\0'):
        name, _, value = entry.partition('\n')
        lower = name.lower()
        if name and (COMMAND_KEYS.fullmatch(lower) or (BANG_KEYS.fullmatch(lower) and value.startswith('!'))):
            found.append((name, value))
    return found


def config_files(git_dir):
    """The configuration files of a git folder: config, config.worktree and each worktree's config.worktree (a link
    to a file included, read through it)."""
    files = [os.path.join(git_dir, name) for name in ('config', 'config.worktree')]
    base = os.path.join(git_dir, 'worktrees')
    names = sorted(os.listdir(base)) if os.path.isdir(base) else []
    files += [os.path.join(base, name, 'config.worktree') for name in names]
    return [f for f in files if os.path.isfile(f)]


def hook_names(git_dir):
    """The hooks of a git folder that git would run: the entries of hooks/ but the .sample ones (hooks/ a link to a
    folder included, read through it)."""
    base = os.path.join(git_dir, 'hooks')
    names = os.listdir(base) if os.path.isdir(base) else []
    return sorted(scrub(n) for n in names if not n.endswith('.sample'))


def git_dirs(git_dir):
    """[(rel, path)] of a git folder ('' first) and of the git folders of its submodules under modules/, at any depth
    (rel: from the first one, modules/<name>...). A git folder there is a folder with a HEAD file and a config file;
    links are not followed."""
    found = [('', git_dir)]
    base = os.path.join(git_dir, 'modules')
    for top, dirs, files in os.walk(base) if os.path.isdir(base) and not os.path.islink(base) else []:
        if 'HEAD' in files and 'config' in files:
            dirs[:] = []
            rel = os.path.relpath(top, git_dir)
            found += [(os.path.join(rel, r) if r else rel, p) for r, p in git_dirs(top)]
        else:
            dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(top, d)))
    return found


def bare_git(path):
    """True for a git folder that is no .git: a bare repository (a HEAD file, a config file and an objects folder),
    by names only. A link is no folder here."""
    return (
        os.path.basename(path) != '.git'
        and os.path.isdir(path)
        and not os.path.islink(path)
        and os.path.isfile(os.path.join(path, 'HEAD'))
        and os.path.isfile(os.path.join(path, 'config'))
        and os.path.isdir(os.path.join(path, 'objects'))
    )


def runs_commands(git_dir):
    """{hooks, settings}: the names of what of a git folder would run a command, read as files: its hooks and those of
    its submodules' git folders (modules/<name>/hooks/<hook>), and the names of the settings that run a command in any
    of them."""
    hooks, names = [], set()
    for rel, path in git_dirs(git_dir):
        hooks += [os.path.join(rel, 'hooks', name) if rel else name for name in hook_names(path)]
        names |= {scrub(name) for f in config_files(path) for name, _ in command_settings(f)}
    return {'hooks': hooks, 'settings': sorted(names)}


def read_text(path):
    """The text of a file the script may open (a regular file, no link, no secret name, at most MAX_TEXT bytes), or
    None."""
    if os.path.islink(path) or secret_name(os.path.basename(path)) or not os.path.isfile(path):
        return None
    try:
        with open(path, 'rb') as handle:
            data = handle.read(MAX_TEXT + 1)
    except OSError:
        return None
    return None if len(data) > MAX_TEXT else data.decode('utf-8', 'replace')


def first_heading(text):
    """The first markdown heading of a text, else its first line that is not empty, at most 120 characters; a line
    with a secret is never returned."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    heading = next((line.lstrip('#').strip() for line in lines if line.startswith('#')), lines[0] if lines else '')
    return '[secret removed]' if has_secret(heading) else heading[:120]


def kebab(text):
    """A kebab-case name of a text: accents dropped, lower case, every run of other characters one hyphen."""
    plain = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', plain.lower()).strip('-') or 'item'


def code(text):
    """A markdown code span of a text."""
    return '`' + str(text).replace('`', "'") + '`'


def inside(path, folder):
    """True when a real path is the folder or below it."""
    return os.path.commonpath([path, folder]) == folder


def parents(rel):
    """The folders above a path relative to the scanned folder, nearest first, '.' last."""
    while rel not in ('.', ''):
        rel = os.path.dirname(rel) or '.'
        yield rel


def nearest(rel, folders):
    """The nearest folder of a set above a relative path, or None."""
    return next((p for p in parents(rel) if p in folders), None)


def depth(rel):
    """Sort key: outermost first, then by path."""
    return (rel.count('/'), rel)


def entries(path):
    """Up to MAX_ENTRIES names of a folder, .git left out: evidence for a question (names only, nothing opened)."""
    try:
        names = sorted(name for name in os.listdir(path) if name != '.git')
    except OSError:
        return []
    return names[:MAX_ENTRIES]


# The inventory: names first, then git, read only.


def manifest_file(name):
    """True for a build or package manifest, a Dockerfile or a compose file, by its name."""
    lower = name.lower()
    docker = lower == 'dockerfile' or lower.startswith('dockerfile.') or lower.endswith('.dockerfile')
    return name in MANIFESTS or name.endswith(MANIFEST_SUFFIXES) or docker or bool(COMPOSE.match(lower))


def code_file(name):
    """True for a file that is code, by its name: a manifest, a Dockerfile, a compose file or a code extension."""
    return manifest_file(name) or name.lower().endswith(CODE_SUFFIXES)


def doc_file(name):
    """True for a document, by its extension: .md .docx .pdf .xlsx .pptx."""
    return name.lower().endswith(DOC_SUFFIXES)


def build_path(rel):
    """True for a path in a build, data or dependency folder (BUILD_DIRS, SKIP_DIRS)."""
    return any(part in BUILD_DIRS or part in SKIP_DIRS for part in rel.split('/'))


def walk(folder, tool_names=()):
    """Everything the scan needs that names tell, nothing opened: repositories (.git folders), .git files, manifests,
    markdown files under a backlog folder, instruction files and folders, folders named like a tool of this
    workspace (tool_names), every folder (dirs; node_modules and .venv listed, not entered), and the folders that
    hold a code file (code_dirs) or a document (doc_dirs) of their own, out of build and data folders. Paths
    relative to the folder."""
    found = {'repos': [], 'git_files': [], 'manifests': {}, 'markdown': [], 'all_markdown': [], 'instructions': []}
    found.update(named=[], dirs=set(), code_dirs=set(), doc_dirs=set())
    for top, dirs, files in os.walk(folder):
        rel = os.path.relpath(top, folder)
        # A .git that is a link to a folder is a repository too, never an ordinary folder: the copy keeps the link.
        if '.git' in dirs:
            found['repos'].append(rel)
        if '.git' in files:
            found['git_files'].append(rel)
        here = '' if rel == '.' else rel + '/'
        dirs[:] = sorted(d for d in dirs if d != '.git' and not os.path.islink(os.path.join(top, d)))
        found['dirs'].update(here + d for d in dirs)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        manifests = sorted(f for f in files if f in MANIFESTS or f.endswith(MANIFEST_SUFFIXES))
        if manifests and rel != '.':
            found['manifests'][rel] = manifests
        if rel != '.' and not build_path(rel):
            if any(code_file(f) for f in files):
                found['code_dirs'].add(rel)
            if any(doc_file(f) for f in files):
                found['doc_dirs'].add(rel)
        found['named'] += [here + d for d in dirs if d in tool_names]
        found['instructions'] += [here + d + '/' for d in dirs if d.lower() in INSTRUCTION_DIRS]
        for name in sorted(files):
            if name.lower() in INSTRUCTION_FILES:
                found['instructions'].append(here + name)
            elif name.lower().endswith('.md'):
                found['all_markdown'].append(here + name)
                if backlog_file(rel, name):
                    found['markdown'].append(here + name)
    return found


def scan_links(folder):
    """[[path, target]] of every symbolic link of the folder, at any depth (git folders, node_modules and the build
    folders included: a copy keeps them as links), relative to it, with the target as the link names it. Only names
    are read: no link is followed."""
    found = []
    for top, dirs, files in os.walk(folder):
        rel = os.path.relpath(top, folder)
        for name in sorted(dirs + files):
            full = os.path.join(top, name)
            if os.path.islink(full):
                with contextlib.suppress(OSError):
                    found.append([os.path.normpath(os.path.join(rel, name)), os.readlink(full)])
        dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(top, d)))
    return found


def backlog_file(rel, name):
    """True for a markdown file in a folder named like a backlog, not in a folder of done or set-aside items."""
    parts = [] if rel == '.' else [part.lower() for part in rel.split('/')]
    start = next((i for i, part in enumerate(parts) if part in BACKLOG_DIRS), None)
    if start is None or name.lower() == 'readme.md':
        return False
    return not any(part in BACKLOG_SKIP for part in parts[start + 1 :])


def parse_status(out):
    """(branch or None when detached, head sha or None, changed paths) of git status --porcelain=v2 --branch -z."""
    branch, head, changes = None, None, []
    fields = iter(out.split('\0'))
    for entry in fields:
        if entry.startswith('# branch.oid '):
            head = entry[len('# branch.oid ') :]
            head = None if head == '(initial)' else head
        elif entry.startswith('# branch.head '):
            name = entry[len('# branch.head ') :]
            branch = None if name == '(detached)' else name
        elif entry[:2] in ('1 ', '2 ', 'u ', '? '):
            spaces = {'1': 8, '2': 9, 'u': 10, '?': 1}[entry[0]]
            changes.append(scrub(entry.split(' ', spaces)[-1]))
            if entry[0] == '2':
                next(fields, None)
    return branch, head, changes


def unpushed(path, refs):
    """(count, ['<sha> <subject>'...]) of the commits of a range, at most MAX_COMMITS listed; count None when git
    cannot walk it (a missing object in its history)."""
    count = git(path, 'rev-list', '--count', *refs)
    if count is None or not count.strip().isdigit():
        return None, []
    listed = git(path, 'log', f'-n{MAX_COMMITS}', '--format=%h %s', *refs) or ''
    return int(count.strip()), [scrub(line) for line in listed.splitlines()]


def local_branches(path, broken=()):
    """The local branches of a repository but those that point to a missing object (broken): name, sha, upstream,
    and for one that is not pushed (no upstream, its upstream gone or broken, or ahead of it) its commits not pushed;
    'unread' when a missing object in its history keeps them from being counted."""
    fmt = '%(refname)%00%(objectname)%00%(upstream)%00%(upstream:track,nobracket)'
    result = []
    for line in (git(path, 'for-each-ref', f'--format={fmt}', 'refs/heads/') or '').splitlines():
        ref, sha, upstream, track = (line.split('\0') + ['', '', ''])[:4]
        if ref in broken:
            continue
        name = ref[len('refs/heads/') :]
        ahead = re.search(r'ahead (\d+)', track)
        gone = track == 'gone' or upstream in broken
        branch = {'name': name, 'sha': sha, 'upstream': upstream, 'gone': gone, 'ahead': 0, 'commits': []}
        if upstream in broken:
            branch['upstream_broken'] = True
        if upstream and not gone:
            branch['ahead'] = int(ahead.group(1)) if ahead else 0
            refs = [f'{upstream}..{ref}'] if branch['ahead'] else None
        else:
            refs = [ref, '--not', *excluding(broken, 'remotes')]
        branch['pending'] = refs is not None
        if refs:
            branch['count'], branch['commits'] = unpushed(path, refs)
            # A branch with no upstream whose commits a remote-tracking ref already holds is no pending work.
            branch['pending'] = bool(branch['count']) or bool(upstream and not gone) or branch['count'] is None
            if branch['count'] is None:
                branch['unread'] = True
        result.append(branch)
    return result


def remote_urls(path):
    """{remote name: URL} of a repository's configuration."""
    urls = {}
    for line in (git(path, 'config', '--get-regexp', r'^remote\..*\.url$') or '').splitlines():
        key, _, url = line.partition(' ')
        urls[key[len('remote.') : -len('.url')]] = url
    return urls


def redact(url):
    """A remote URL without its user and password."""
    return re.sub(r'^([A-Za-z][A-Za-z0-9+.-]*://)[^/@]*@', r'\1', url)


def url_key(url, base):
    """What the URLs of one repository share whatever the protocol: host/path, lower case, no user, no .git; a local
    path is its real path."""
    found = re.match(r'[A-Za-z][A-Za-z0-9+.-]*://(?:[^/@]*@)?([^/:]+)(?::\d+)?/(.*)\Z', url)
    found = found or re.match(r'(?:[^@/:]+@)?([^/:]{2,}):(?!//)(.*)\Z', url)
    if not found or url.startswith('file:'):
        local = url[len('file://') :] if url.startswith('file://') else url
        return 'local:' + os.path.realpath(os.path.join(base, local))
    rest = found.group(2).strip('/')
    rest = rest[: -len('.git')] if rest.endswith('.git') else rest
    return f'{found.group(1).lower()}/{rest.lower()}'


def worktree_list(path):
    """The linked worktrees of a repository (its main one left out): path, branch (None when detached), head."""
    blocks = [block for block in (git(path, 'worktree', 'list', '--porcelain') or '').split('\n\n') if block.strip()]
    result = []
    for block in blocks[1:]:
        entry = dict(line.partition(' ')[::2] for line in block.splitlines())
        branch = entry.get('branch', '')
        result.append(
            {
                'path': entry.get('worktree', ''),
                'branch': branch[len('refs/heads/') :] if branch else None,
                'head': entry.get('HEAD', ''),
            }
        )
    return result


def read_repo(folder, rel, repo_rels, projects):
    """The facts of one repository: where it is, its branch and head, changed files, branches, remotes, stashes,
    worktrees. An unreadable one carries 'error'."""
    path = os.path.join(folder, rel)
    repo = {
        'path': rel,
        'nested_in': nearest(rel, repo_rels - {'.'}),
        'in_projects': bool(projects) and rel.startswith(projects + '/'),
    }
    status = git(path, 'status', '--porcelain=v2', '--branch', '-z', '--ignore-submodules=all')
    broken, alternates = broken_refs(path), gone_alternates(path)
    if status is None and not broken and not alternates:
        repo['error'] = 'git could not read it'
        return repo
    if broken:
        repo['broken'] = broken
    if alternates:
        repo['alternates'] = alternates
    if status is None:
        # A HEAD on a missing object: the rest is read, its changed files are not.
        head_ref = (git(path, 'symbolic-ref', '-q', 'HEAD') or '').strip()
        repo['branch'] = head_ref[len('refs/heads/') :] if head_ref.startswith('refs/heads/') else None
        repo['head'], repo['changes'] = None, []
        missing = 'HEAD' in broken or head_ref in broken
        repo['unread'] = 'its HEAD points to a missing object' if missing else 'git status failed on a missing object'
    else:
        repo['branch'], repo['head'], repo['changes'] = parse_status(status)
    urls = remote_urls(path)
    repo['remotes'] = {name: redact(url) for name, url in sorted(urls.items())}
    repo['origin_key'] = url_key(urls['origin'], path) if 'origin' in urls else None
    repo['branches'] = local_branches(path, broken)
    repo['stashes'] = len((git(path, 'stash', 'list', '--format=%h') or '').splitlines())
    repo['detached'] = None
    if not repo['branch'] and repo['head'] and 'HEAD' not in broken:
        repo['detached'] = detached_commits(path, repo['head'], broken)
    repo['worktrees'] = worktree_list(path)
    # What of it would run a command in a copy: its hooks and settings, by name; disabled in the copy.
    repo.update(runs_commands(os.path.join(path, '.git')))
    return repo


def detached_commits(path, head, broken=(), rev='HEAD'):
    """{sha, count, commits} of a detached HEAD (or of a commit, rev): its commits on no branch and no remote; count
    None ('unread') when a missing object in its history keeps them from being counted."""
    count, commits = unpushed(path, [rev, '--not', *excluding(broken, 'branches', 'remotes')])
    found = {'sha': head or '', 'count': count, 'commits': commits}
    if count is None:
        found['unread'] = True
    return found


def read_worktree(folder, main, entry, broken=()):
    """The facts of one linked worktree: its path, branch or detached head, changed files; 'missing' when its folder
    is gone, 'unread' when git cannot read it there (a HEAD on a missing object)."""
    worktree = {'path': entry['path'], 'main': main, 'branch': entry['branch'], 'head': entry['head']}
    worktree['name'] = kebab(os.path.basename(entry['path'].rstrip('/')))
    if not os.path.isdir(entry['path']):
        worktree['missing'] = True
        return worktree
    status = git(entry['path'], 'status', '--porcelain=v2', '--branch', '-z', '--ignore-submodules=all')
    worktree['changes'] = parse_status(status)[2] if status is not None else []
    if status is None:
        worktree['unread'] = True
    worktree['detached'] = None if entry['branch'] else worktree_detached(folder, main, worktree, broken)
    return worktree


def worktree_detached(folder, main, worktree, broken):
    """The commits of a detached worktree on no branch and no remote, counted in its repository; with its head on a
    missing object, 'head_missing' is set on the worktree and nothing is counted."""
    path = os.path.join(folder, main)
    if worktree['head'] in missing_objects(path, [worktree['head']]):
        worktree['head_missing'] = True
        return {'sha': worktree['head'], 'count': None, 'commits': [], 'unread': True}
    if not SHA.fullmatch(worktree['head'] or ''):
        return {'sha': worktree['head'] or '', 'count': 0, 'commits': []}
    return detached_commits(path, worktree['head'], broken, rev=worktree['head'])


def moved_worktree(folder, rel, mains):
    """{main, admin, old, old_root} of a worktree moved with the older workspace (copied from another machine or
    folder): its .git file names <old root>/<main>/.git/worktrees/<name>, outside the folder (gone, or the original
    the folder was copied from, still there: never read), and the admin entry <main>/.git/worktrees/<name> of the
    folder names <old root>/<rel>/.git back. None for any other .git file. mains: the repositories of the folder,
    longest path first, '.' (the older workspace itself) last."""
    text = read_text(os.path.join(folder, rel, '.git')) or ''
    if rel == '.' or not text.startswith('gitdir:'):
        return None
    gitdir = os.path.normpath(os.path.join(folder, rel, text[len('gitdir:') :].strip()))
    if '/.git/worktrees/' not in gitdir or inside(gitdir, os.path.normpath(folder)):
        return None
    old_main, name = gitdir.rsplit('/.git/worktrees/', 1)
    for main in mains:
        if main == '.':
            old_root = old_main
        elif old_main.endswith('/' + main):
            old_root = old_main[: -len(main) - 1]
        else:
            continue
        admin = os.path.normpath(os.path.join(folder, main, '.git', 'worktrees', name))
        recorded = read_text(os.path.join(admin, 'gitdir')) or ''
        old = os.path.join(old_root, rel)
        if recorded.strip() and os.path.normpath(recorded.strip()) == os.path.join(old, '.git'):
            return {'main': main, 'admin': admin, 'old': old, 'old_root': old_root}
    return None


def read_moved(folder, rel, moved, broken):
    """The facts of a worktree moved with the older workspace, read where it is now through its own git folder
    (<main>/.git/worktrees/<name>) with git's safe options, nothing written to either: its branch or detached head
    (from that folder's HEAD), its changed files ('unread' when git cannot read them)."""
    path = os.path.join(folder, rel)
    main_path = os.path.normpath(os.path.join(folder, moved['main']))
    head = (read_text(os.path.join(moved['admin'], 'HEAD')) or '').strip()
    branch = head[len('ref: refs/heads/') :] if head.startswith('ref: refs/heads/') else None
    sha = (git(main_path, 'rev-parse', '-q', '--verify', f'refs/heads/{branch}') or '').strip() if branch else head
    worktree = {'path': path, 'main': moved['main'], 'branch': branch, 'head': sha, 'moved': True}
    worktree.update(name=kebab(os.path.basename(rel)), admin=moved['admin'])
    status = run(
        [
            'git', '--no-optional-locks', *GIT_SAFE, *filter_options(main_path), f'--git-dir={moved["admin"]}',
            f'--work-tree={path}', 'status', '--porcelain=v2', '--branch', '-z', '--ignore-submodules=all',
        ],
        cwd=path,
    )  # fmt: skip
    worktree['changes'] = parse_status(status.stdout)[2] if status.returncode == 0 else []
    if status.returncode != 0:
        worktree['unread'] = True
    worktree['detached'] = None if branch else worktree_detached(folder, moved['main'], worktree, broken)
    return worktree


def here(path, folder, old_roots):
    """A path of the older workspace as it is in the folder: one under a root it had before it was copied here
    (old_roots) is the same path under the folder; any other is unchanged."""
    for old in old_roots:
        old = os.path.realpath(old)
        if path == old or path.startswith(old + '/'):
            return folder + path[len(old) :]
    return path


def local_origin(key):
    """The path a local origin names (its url_key without local: and a trailing /.git), or None for a remote URL."""
    if not (key or '').startswith('local:'):
        return None
    path = key[len('local:') :]
    return path[: -len('/.git')] if path.endswith('/.git') else path


def own_origin(folder, own, others, root_repo):
    """A test of a local origin path (as in the folder): True when it is the older workspace's own work: the folder,
    one of its own worktrees (own), or a place of its own tree that is no other repository or worktree (others), such
    as one of its worktrees removed since the clone was made."""

    def test(path):
        """True when the path is the older workspace's own."""
        if path is None or not inside(path, folder):
            return False
        if path == folder or any(inside(path, p) for p in own):
            return True
        # A bare repository kept in the older workspace is a remote of its own, not the workspace.
        bare = os.path.isfile(os.path.join(path, 'HEAD')) and os.path.isdir(os.path.join(path, 'objects'))
        return root_repo and not bare and not any(inside(path, p) for p in others)

    return test


def classify(repos, own=lambda path: False):
    """Sets the kind of each repository: 'project' (the first of its remote in the projects folder), 'clone' (another
    repository of the same remote: a work clone, clone_of its project), 'candidate' (outside the projects folder,
    alone with its remote: an R question), 'self' (outside the projects folder, its origin a local path that own
    takes for the older workspace itself: its own work) or 'unreadable'."""
    groups = {}
    in_projects = {r.get('origin_key') for r in repos if r['in_projects'] and 'error' not in r}
    for repo in repos:
        key = repo.get('origin_key')
        if 'error' not in repo and not repo['in_projects'] and key not in in_projects and own(local_origin(key)):
            repo['kind'] = 'self'
            continue
        if repo.get('origin_key'):
            groups.setdefault(repo['origin_key'], []).append(repo)
    for repo in repos:
        if repo.get('kind') == 'self':
            continue
        if 'error' in repo:
            repo['kind'] = 'unreadable'
            continue
        group = groups.get(repo['origin_key']) or [repo]
        primary = next((r for r in group if r['in_projects']), group[0])
        if primary is repo:
            repo['kind'] = 'project' if repo['in_projects'] else 'candidate'
        else:
            repo['kind'], repo['clone_of'] = 'clone', primary['path']


class Tools:
    """The tools of this workspace's tools/, to tell a code folder of the older workspace they already cover."""

    def __init__(self, root):
        """Lists the tool folders; their hashes are read only when a name does not match."""
        base = os.path.join(root, 'tools')
        names = sorted(os.listdir(base)) if os.path.isdir(base) else []
        self.folders = {n: os.path.join(base, n) for n in names if os.path.isdir(os.path.join(base, n))}
        self.hashes = {}

    def covering(self, path):
        """(tool, 'name' | 'files') of the tool that covers a code folder, or (None, None)."""
        name = os.path.basename(path)
        if name in self.folders:
            return name, 'name'
        own = file_hashes(path)
        for tool, folder in self.folders.items():
            if tool not in self.hashes:
                self.hashes[tool] = file_hashes(folder)
            if own and len(own & self.hashes[tool]) > COVERED_SHARE * len(own):
                return tool, 'files'
        return None, None


def file_hashes(folder):
    """The sha256 of the files of a folder the script may open (no link, no secret name, no skipped folder, at most
    MAX_HASH_SIZE bytes), at most MAX_HASH_FILES of them."""
    found = set()
    for top, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d != '.git' and d not in SKIP_DIRS)
        for name in sorted(files):
            path = os.path.join(top, name)
            if os.path.islink(path) or secret_name(name) or not os.path.isfile(path):
                continue
            if os.path.getsize(path) > MAX_HASH_SIZE:
                continue
            try:
                with open(path, 'rb') as handle:
                    found.add(hashlib.sha256(handle.read()).hexdigest())
            except OSError:
                continue
            if len(found) >= MAX_HASH_FILES:
                return found
    return found


def folder_size(path, roots):
    """The bytes of the files of a folder, by their names only (nothing opened): .git, node_modules, .venv and the
    repositories and worktrees inside it (roots: real paths) left out; links not followed."""
    total = 0
    for top, dirs, files in os.walk(path):
        dirs[:] = [
            d for d in dirs
            if d != '.git' and d not in SKIP_DIRS and os.path.realpath(os.path.join(top, d)) not in roots
        ]  # fmt: skip
        for name in files:
            try:
                total += os.lstat(os.path.join(top, name)).st_size
            except OSError:
                continue
    return total


def orphan_main(folder, rel, repos):
    """The repository an orphan worktree belongs to (path in the folder), by its gitdir
    (<repository>/.git/worktrees/<name>), or None: a .git file whose gitdir exists, or names no repository of the
    folder, is no orphan worktree."""
    text = read_text(os.path.join(folder, rel, '.git')) or ''
    if not text.startswith('gitdir:'):
        return None
    gitdir = os.path.normpath(os.path.join(folder, rel, text[len('gitdir:') :].strip()))
    if os.path.exists(gitdir) or '/.git/worktrees/' not in gitdir:
        return None
    main = gitdir.split('/.git/worktrees/')[0]
    for repo in sorted(repos, key=lambda r: -len(r['path'])):
        if main == os.path.join(folder, repo['path']) or main.endswith('/' + repo['path']):
            return repo['path']
    return None


def within(rel, folders):
    """True when a relative path is one of the folders or below one."""
    return rel in folders or nearest(rel, folders) is not None


def ancestors(paths):
    """The paths and every folder above them, '.' left out."""
    found = set()
    for rel in paths:
        found.add(rel)
        found.update(p for p in parents(rel) if p != '.')
    return found


def detect(root, folder, found, trees, instruction_dirs, projects, roots):
    """The folders of the older workspace that no repository or worktree holds (trees), by names only:
    code: the candidates with code, each the outermost folder with a code file of its own (or named like a tool of this
    workspace) out of the instruction folders and the older workspace's own (OWN_TOPS), with its evidence and the tool
    of tools/ that covers it; docs: the outermost folders with documents and no code, to be judged (D-n); backlog: the
    outermost backlog folders of its own tree; own: its own top folders; scratch: the code folders in a dot folder or
    in a folder its own repository ignores, outside the projects folder, counted only. roots: the real paths of the
    repositories and worktrees, left out of every size."""
    held = trees - {'.'}
    own_tops = sorted(d for d in OWN_TOPS if d in found['dirs'] and d not in held)
    shut = set(instruction_dirs) | set(own_tops)
    code_dirs = {d for d in found['code_dirs'] if not within(d, held)}
    doc_dirs = {d for d in found['doc_dirs'] if not within(d, held)}
    seeds = sorted((code_dirs | set(found.get('named', []))) - {projects}, key=depth)
    found_paths = []
    for rel in seeds:
        if within(rel, held) or within(rel, set(found_paths)) or within(rel, shut):
            continue
        found_paths.append(rel)
    has_code = ancestors(code_dirs)
    scratched = scratch_of(folder, found, projects, found_paths)
    code, scratch, tools = [], [], Tools(root)
    for rel in found_paths:
        if rel in scratched:
            # A folder named like a tool, with no code, in scratch is no code folder: not counted.
            if rel in has_code:
                scratch.append(rel)
            continue
        tool, how = tools.covering(os.path.join(folder, rel))
        item = {'path': rel, 'covered': tool, 'how': how, **folder_facts(os.path.join(folder, rel), roots)}
        item['tracked'], item['commits'] = tracking(folder, rel, found)
        code.append(item)
    taken = set(found_paths)
    backlog = []
    for rel in sorted(found['dirs'], key=depth):
        if os.path.basename(rel).lower() in BACKLOG_DIRS and not within(rel, held | taken | shut | set(backlog)):
            backlog.append(rel)
    backlog = [rel for rel in backlog if rel not in scratch_of(folder, found, projects, backlog)]
    has_docs = ancestors(doc_dirs)
    shut |= set(backlog)
    docs = []
    for rel in sorted(found['dirs'], key=depth):
        if rel == projects or rel in has_code or rel not in has_docs or build_path(rel):
            continue
        if (os.path.dirname(rel) or '.') not in has_code | {'.'}:
            continue
        if not within(rel, held | taken | shut):
            docs.append(rel)
    docs = [rel for rel in docs if rel not in scratch_of(folder, found, projects, docs)]
    docs = [{'path': rel, **folder_facts(os.path.join(folder, rel), roots, tree=True)} for rel in docs]
    tops = sorted({rel.split('/')[0] + '/' for rel in scratch})
    return {'code': code, 'docs': docs, 'backlog': backlog, 'own': own_tops, 'scratch': scratch, 'tops': tops}


def folder_facts(path, roots, tree=False):
    """The evidence of a folder, by names and sizes only (nothing opened): its size, file count, the top 5 extensions
    by count, its manifests (relative paths), its parts (subfolders), and with tree its files with their sizes (at most
    MAX_FILES). .git, node_modules, .venv, the build and data folders and the repositories and worktrees inside it
    (roots: real paths) left out; links not followed."""
    size, files, extensions, manifests, listing = 0, 0, {}, [], []
    for top, dirs, names in os.walk(path):
        dirs[:] = sorted(
            d for d in dirs
            if d != '.git' and d not in SKIP_DIRS and d not in BUILD_DIRS and not os.path.islink(os.path.join(top, d))
            and os.path.realpath(os.path.join(top, d)) not in roots
        )  # fmt: skip
        for name in sorted(names):
            full = os.path.join(top, name)
            try:
                info = os.lstat(full)
            except OSError:
                continue
            rel = os.path.relpath(full, path)
            size += info.st_size
            files += 1
            extension = os.path.splitext(name)[1].lower() or (name.lower() if name.startswith('.') else '(none)')
            extensions[extension] = extensions.get(extension, 0) + 1
            if manifest_file(name):
                manifests.append(scrub(rel))
            if tree:
                listing.append(f'{scrub(rel)} ({human_size(info.st_size)})')
    try:
        names = sorted(os.listdir(path))
    except OSError:
        names = []
    parts = [
        n + '/' for n in names
        if n != '.git' and n not in SKIP_DIRS and n not in BUILD_DIRS and os.path.isdir(os.path.join(path, n))
        and not os.path.islink(os.path.join(path, n))
    ]  # fmt: skip
    top = sorted(extensions.items(), key=lambda pair: (-pair[1], pair[0]))[:5]
    facts = {'size': size, 'files': files, 'extensions': [list(pair) for pair in top]}
    facts.update(manifests=manifests[:MAX_ENTRIES], parts=parts[:MAX_ENTRIES])
    if tree:
        facts.update(tree=listing[:MAX_FILES], more=max(0, len(listing) - MAX_FILES))
    return facts


def tracking(folder, rel, found):
    """(files, commits) the older workspace's own repository has of a folder: the files it tracks there and the
    commits that touch it; each None when git cannot tell (and both when there is no such repository)."""
    if '.' not in found['repos']:
        return None, None
    spec = ':(literal)' + rel
    listed = git(folder, 'ls-files', '-z', '--', spec)
    files = None if listed is None else len([p for p in listed.split('\0') if p])
    count = (git(folder, 'rev-list', '--count', 'HEAD', '--', spec) or '').strip()
    return files, int(count) if count.isdigit() else None


def account(folder, found, units, scratch, projects):
    """The folders of the older workspace that are no unit, each in one bucket: the tree is walked from the top, and
    a folder that is a unit (a repository, a worktree, a candidate, a folder of documents, one of its own) stops there;
    one that holds a unit is walked into; any other is a leaf: build (a build, data or dependency folder), scratch (a
    dot folder or a folder its own repository ignores, outside the projects folder, or a code folder in one) or none
    (no code). Returns (leaves [{path, what}], the folders with code in no bucket: a defect of the scan)."""
    children = {}
    for rel in found['dirs']:
        children.setdefault(os.path.dirname(rel) or '.', []).append(rel)
    holds, holds_scratch = ancestors(units), ancestors(scratch)
    scratchy = set(scratch_of(folder, found, projects, sorted(holds_scratch - holds - set(scratch))))
    leaves, pending = [], ['.']
    while pending:
        here = pending.pop()
        for child in sorted(children.get(here, [])):
            if child in units:
                continue
            if child in holds or (child in holds_scratch and child not in scratch and child not in scratchy):
                pending.append(child)
            else:
                leaves.append(child)
    ignored = set(scratch_of(folder, found, projects, [r for r in leaves if r not in scratch and r not in scratchy]))
    what = {}
    for rel in leaves:
        if os.path.basename(rel) in BUILD_DIRS or os.path.basename(rel) in SKIP_DIRS:
            what[rel] = 'build'
        elif rel in scratch or rel in scratchy or rel in ignored:
            what[rel] = 'scratch'
        else:
            what[rel] = 'none'
    lost = []
    for rel in sorted(found['code_dirs']):
        if rel == projects or within(rel, units):
            continue
        at = rel if rel in what else nearest(rel, set(what))
        if at is None or what[at] == 'none':
            lost.append(rel)
    return [{'path': rel, 'what': what[rel]} for rel in sorted(leaves)], lost


def scratch_of(folder, found, projects, paths):
    """The paths, of the ones given, that are scratch of the older workspace: outside the projects folder, and in a
    dot folder (a part of the path starts with a dot) or ignored by the older workspace's own repository."""
    outside = [p for p in paths if p != '.' and not (projects and (p + '/').startswith(projects + '/'))]
    ignored = set()
    if '.' in found['repos'] and outside:
        ignored = set((git(folder, 'check-ignore', '--', *outside) or '').splitlines())
    return {p for p in outside if p in ignored or any(part.startswith('.') for part in p.split('/'))}


def heading_of(path):
    """The first heading of a markdown file, '' when it is not read."""
    text = read_text(path)
    return first_heading(text) if text is not None else ''


def repo_markdown(folder, repo, found, trees):
    """The markdown files of a repository that may be backlog items, only should it be answered "backlog": in it and
    in no repository or worktree inside it, its backlog folder included, not in done/, qa/, archive/ nor in a dot or
    instruction folder, no README nor instruction file."""
    items = []
    for rel in found['all_markdown']:
        if not rel.startswith(repo + '/') or nearest(rel, trees - {'.'}) != repo:
            continue
        parts = rel[len(repo) + 1 :].lower().split('/')
        folders, name = parts[:-1], parts[-1]
        if name == 'readme.md' or name in INSTRUCTION_FILES:
            continue
        if any(p in BACKLOG_SKIP or p in INSTRUCTION_DIRS or p.startswith('.') for p in folders):
            continue
        items.append({'path': rel, 'heading': heading_of(os.path.join(folder, rel))})
    return items


def inventory(root, folder):
    """The state of a new import: every fact of the folder, read only. Questions come from refresh()."""
    found = walk(folder, set(Tools(root).folders))
    repo_rels = set(found['repos'])
    projects = 'projects' if os.path.isdir(os.path.join(folder, 'projects')) else None
    repos = [read_repo(folder, rel, repo_rels, projects) for rel in sorted(repo_rels - {'.'}, key=depth)]
    # A workspace copied from elsewhere: each worktree once, where it is now, paired with its admin entry.
    mains = sorted(repo_rels - {'.'}, key=lambda r: (-len(r), r)) + (['.'] if '.' in repo_rels else [])
    moved = {rel: m for rel in found['git_files'] for m in [moved_worktree(folder, rel, mains)] if m}
    replaced = {(m['main'], m['old']) for m in moved.values()}
    root_listed = [w['path'] for w in worktree_list(folder)] if '.' in repo_rels else []
    root_worktrees = [p for p in root_listed if ('.', os.path.normpath(p)) not in replaced]
    root_worktrees += [os.path.join(folder, rel) for rel, m in sorted(moved.items()) if m['main'] == '.']
    old_roots = sorted({m['old_root'] for m in moved.values()})
    # A local path of the old root (an origin, an alternates) is read as the same path under the folder.
    for repo in repos:
        origin = local_origin(repo.get('origin_key'))
        if origin and old_roots:
            repo['origin_key'] = 'local:' + here(origin, folder, old_roots)
        now = [here(os.path.realpath(a), folder, old_roots) for a in repo.get('alternates', []) if os.path.isabs(a)]
        now = [p for p in now if os.path.isdir(p)]
        if now:
            repo['alternates_here'] = now
    own = {here(os.path.realpath(p), folder, old_roots) for p in [*root_listed, *root_worktrees]}
    others = {os.path.join(folder, rel) for rel in (repo_rels | set(found['git_files'])) - {'.'}}
    others |= {here(os.path.realpath(w['path']), folder, old_roots) for r in repos for w in r.get('worktrees', [])}
    classify(repos, own_origin(folder, own, others - own, '.' in repo_rels))
    broken = {r['path']: r.get('broken', []) for r in repos}
    worktrees, seen = [], set()
    for repo in repos:
        for entry in repo.pop('worktrees', []):
            if (repo['path'], os.path.normpath(entry['path'])) in replaced:
                continue
            worktrees.append(read_worktree(folder, repo['path'], entry, broken[repo['path']]))
            seen.add(os.path.realpath(entry['path']))
    for rel, m in sorted(moved.items()):
        seen.add(os.path.realpath(os.path.join(folder, rel)))
        if m['main'] != '.':
            worktrees.append(read_moved(folder, rel, m, broken.get(m['main'], [])))
    seen |= {os.path.realpath(p) for p in root_worktrees}
    outside = [r['path'] for r in repos if r['kind'] == 'candidate']
    for rel in scratch_of(folder, found, projects, outside):
        dot = any(part.startswith('.') for part in rel.split('/'))
        next(r for r in repos if r['path'] == rel)['scratch'] = 'dot' if dot else 'ignored'
    roots = {os.path.realpath(os.path.join(folder, rel)) for rel in repo_rels} | seen
    for repo in repos:
        if 'changes' in repo:
            repo['changes'] = [
                c for c in repo['changes'] if os.path.realpath(os.path.join(folder, repo['path'], c)) not in roots
            ]
    for repo in repos:
        path = os.path.join(folder, repo['path'])
        repo['size'] = {'files': folder_size(path, roots), 'git': folder_size(os.path.join(path, '.git'), set())}
        if repo['kind'] == 'candidate' and not repo.get('scratch'):
            # A candidate of the rounds: the evidence of its folder, and the commits of its HEAD.
            facts = folder_facts(path, roots)
            repo['facts'] = {key: facts[key] for key in ('size', 'files', 'extensions', 'manifests', 'parts')}
            count = (git(path, 'rev-list', '--count', 'HEAD') or '').strip() if repo.get('head') else ''
            repo['head_commits'] = int(count) if count.isdigit() else None
    others = []
    for rel in found['git_files']:
        if rel in moved or os.path.realpath(os.path.join(folder, rel)) in seen:
            continue
        main = orphan_main(folder, rel, repos)
        if main is None:
            others.append(rel)
            continue
        worktrees.append(
            {
                'path': os.path.join(folder, rel), 'main': main, 'name': kebab(os.path.basename(rel)), 'branch': None,
                'head': '', 'orphan': True,
            }
        )  # fmt: skip
    kinds = {r['path']: r['kind'] for r in repos}
    # The tree of a worktree, valid or orphan, is a repository's: no code folder, backlog or instruction file in it.
    trees = set(found['git_files'])
    # A clone of the older workspace itself holds its own files: no backlog item or instruction file of it is asked.
    owned = {rel for rel, kind in kinds.items() if kind in ('project', 'clone', 'self')} | trees
    instruction_dirs = {i.rstrip('/') for i in found['instructions'] if i.endswith('/')}
    detected = detect(root, folder, found, repo_rels | trees, instruction_dirs, projects, roots)
    code, scratch = detected['code'], {'count': len(detected['scratch']), 'tops': detected['tops']}
    # A repository outside the projects folder owns its tree: its markdown, a backlog folder included, is items only
    # once it is answered backlog (repo_markdown).
    holding = owned | {rel for rel, kind in kinds.items() if kind == 'candidate'}
    items = [rel for rel in found['markdown'] if nearest(rel, holding) is None]
    # Scratch is no backlog: a copy in a dot folder or a folder the older workspace ignores is counted, never asked.
    places = {rel: os.path.dirname(rel) or '.' for rel in items}
    scratched = scratch_of(folder, found, projects, sorted(set(places.values())))
    backlog = [{'path': r, 'heading': heading_of(os.path.join(folder, r))} for r in items if places[r] not in scratched]
    copies = [rel for rel in items if places[rel] in scratched]
    if copies:
        scratch.update(markdown=len(copies), markdown_tops=sorted({rel.split('/')[0] + '/' for rel in copies}))
    for repo in repos:
        if repo['kind'] == 'candidate':
            repo['markdown'] = repo_markdown(folder, repo['path'], found, repo_rels | trees)
    instructions = [i for i in found['instructions'] if nearest(i.rstrip('/'), owned) is None]
    instructions = [i for i in instructions if not nearest(i.rstrip('/'), instruction_dirs)]
    # Scratch is no rule: an instruction file in a dot folder or a folder the older workspace ignores is left out.
    holders = {i: os.path.dirname(i.rstrip('/')) or '.' for i in instructions}
    scratched = scratch_of(folder, found, projects, sorted(set(holders.values())))
    instructions = [i for i in instructions if holders[i] not in scratched]
    # Those of a code folder of the older workspace (a tool's hooks) are listed with it, not as its rules.
    code_paths = {c['path'] for c in code}
    for folder_ in code:
        folder_['instructions'] = [i for i in instructions if nearest(i.rstrip('/'), code_paths) == folder_['path']]
    instructions = [i for i in instructions if nearest(i.rstrip('/'), code_paths) is None]
    held = (repo_rels | trees) - {'.'}
    own = [{'path': rel, 'why': "the older workspace's own scripts"} for rel in detected['own']]
    own += [
        {'path': i.rstrip('/'), 'why': 'instructions of the older workspace'}
        for i in instructions if i.endswith('/') and not within(i.rstrip('/'), held)
    ]  # fmt: skip
    own += [
        {'path': rel, 'why': 'a backlog folder of the older workspace: its items are asked (B-n)'}
        for rel in detected['backlog']
    ]  # fmt: skip
    units = held | code_paths | {d['path'] for d in detected['docs']} | {o['path'] for o in own}
    leaves, lost = account(folder, found, units, detected['scratch'], projects)
    if lost:
        raise Refused(f'a folder with code is in no bucket: {", ".join(lost)} (a defect of the scan: report it)')
    return {
        'version': 1,
        'source': folder,
        'scanned': today(),
        'projects_folder': projects,
        'root_repo': '.' in repo_rels,
        'root_worktrees': root_worktrees,
        'moved_from': old_roots,
        'repos': repos,
        'worktrees': worktrees,
        'other_git_files': others,
        'git_file_facts': {rel: git_file_facts(folder, rel) for rel in others},
        'links': scan_links(folder),
        'code_folders': code,
        'doc_folders': detected['docs'],
        'own_folders': sorted(own, key=lambda o: o['path']),
        'folders': leaves,
        'trees': tree_mains(folder, found['git_files'], worktrees, root_worktrees),
        'scratch': scratch,
        'backlog': backlog,
        'instructions': instructions,
        'questions': [],
        'steps': [],
        'plan_key': None,
    }


def git_file_facts(folder, rel):
    """What a copy does with a .git file of no repository of the folder (a submodule, a --separate-git-dir, a worktree
    of a repository outside it), read only: {gitdir}: none (no gitdir line), gone (it names nothing: left as it is),
    worktree (a worktree entry: its .git file moved aside in the copy), git (a git folder: it comes into the copy, as
    its own .git when it is outside the copied folder; with its hooks and settings, runs_commands)."""
    text = read_text(os.path.realpath(os.path.join(folder, rel, '.git'))) or ''
    if not text.startswith('gitdir:'):
        return {'gitdir': 'none'}
    target = os.path.normpath(os.path.join(folder, rel, text[len('gitdir:') :].strip()))
    if not os.path.isdir(target):
        return {'gitdir': 'gone'}
    if os.path.lexists(os.path.join(target, 'commondir')):
        return {'gitdir': 'worktree'}
    return {'gitdir': 'git', **runs_commands(target)}


def tree_mains(folder, git_files, worktrees, root_worktrees):
    """{.git file folder: {main, orphan}}: the repository each worktree tree belongs to ('.' for the older workspace
    itself, None for a .git file of no repository of the folder)."""
    mains = {os.path.realpath(w['path']): w for w in worktrees}
    own = {os.path.realpath(p) for p in root_worktrees}
    found = {}
    for rel in git_files:
        real = os.path.realpath(os.path.join(folder, rel))
        worktree = mains.get(real)
        main = worktree['main'] if worktree else ('.' if real in own else None)
        found[rel] = {'main': main, 'orphan': bool(worktree and worktree.get('orphan'))}
    return found


# Roles, destinations and questions.


def answer_of(state, kind, subject):
    """The recorded answer of the question of a kind about a subject, or None."""
    for question in state['questions']:
        if question['kind'] == kind and question['subject'] == subject and question['status'] == 'answered':
            return question['answer']
    return None


def workspace_projects(root):
    """The repositories already in this workspace's projects/, relative to it, at most four folders deep."""
    base = os.path.join(root, 'projects')
    found = []
    for top, dirs, _ in os.walk(base):
        rel = os.path.relpath(top, base)
        if '.git' in dirs and rel != '.':
            found.append(rel)
        # A dot folder (projects/.imported/: the worktrees and work clones of an import) holds no project.
        keep = [d for d in dirs if d != '.git' and d not in SKIP_DIRS and not d.startswith('.')]
        dirs[:] = [] if rel.count('/') >= 3 else sorted(keep)
    return found


def resolve(state, root):
    """The role of each repository (project, clone, data, skip, off, unreadable; None while a question is open), the
    destination of each project, the questions needed now [(kind, subject, evidence, allowed)], and the name of
    each project the person skipped (its destination had it been brought)."""
    repos = {r['path']: r for r in state['repos']}
    role, dest, needs, names = {}, {}, [], {}
    # What the person chose to import comes whole: a repository inside a candidate taken is part of it (held).
    holders = holders_of(state)
    for repo in state['repos']:
        role[repo['path']] = repo['kind']
        if nearest(repo['path'], holders):
            role[repo['path']] = 'held'
            continue
        if repo['kind'] != 'candidate':
            continue
        if repo.get('scratch'):
            # In scratch of the older workspace: asked as it is, most likely its data.
            role[repo['path']] = answer_of(state, 'R', repo['path'])
            needs.append(('R', repo['path'], r_evidence(state, repo), ['project', 'data', 'backlog']))
            continue
        # A candidate of the rounds (C-n): what a round takes; what none takes is data or the backlog (R-n).
        taken = answer_of(state, 'C', repo['path'])
        role[repo['path']] = taken if taken in HOMES else None
        if taken == 'leave':
            role[repo['path']] = answer_of(state, 'R', repo['path'])
            needs.append(('R', repo['path'], r_evidence(state, repo), ['data', 'backlog']))
    clone_roles(state, role)
    for repo in sorted(state['repos'], key=lambda r: depth(r['path'])):
        if role[repo['path']] != 'project':
            continue
        parent, waiting = imported_parent(repo, repos, role, dest)
        if waiting:
            continue
        auto = None
        if parent and KEBAB.match(os.path.relpath(repo['path'], parent)):
            auto = f'{dest[parent]}/{os.path.relpath(repo["path"], parent)}'
        elif not parent and repo['in_projects'] and KEBAB.match(repo['path'][len(state['projects_folder']) + 1 :]):
            auto = repo['path'][len(state['projects_folder']) + 1 :]
        if skipped_by_person(state, repos, repo):
            role[repo['path']] = 'skip'
            names[repo['path']] = auto or p_evidence(state, repo, parent, parent and dest[parent], None)['proposal']
            continue
        if auto and not os.path.lexists(os.path.join(root, 'projects', auto)):
            dest[repo['path']] = auto
            continue
        evidence = p_evidence(state, repo, parent, parent and dest[parent], auto)
        needs.append(('P', repo['path'], evidence, ['<kebab-case path>', 'skip']))
        answered = answer_of(state, 'P', repo['path'])
        if answered == 'skip':
            role[repo['path']] = 'skip'
        elif answered:
            dest[repo['path']] = answered
    clone_roles(state, role)
    for item in state.get('doc_folders', []):
        needs.append(('D', item['path'], d_evidence(state, item), ['candidate', 'leave']))
    for item in candidates(state):
        # A candidate inside one taken comes with it: never asked on its own.
        if not nearest(item['path'], holders):
            needs.append(('C', item['path'], c_evidence(state, item), list(C_ANSWERS)))
    # The backlog comes after the rounds: every document judged, every candidate classified, every repository settled.
    settled = all(k not in 'PCD' or answer_of(state, k, s) for k, s, _, _ in needs)
    if all(r is not None for r in role.values()) and settled:
        taken = taken_candidates(root, state, set(dest.values()), strict=False)
        projects = set(dest.values()) | set(names.values()) | set(workspace_projects(root))
        projects = sorted(projects | set(home_names(taken).values()))
        items = list(state['backlog'])
        for repo in state['repos']:
            if role[repo['path']] == 'backlog':
                items += repo.get('markdown', [])
        for item in items:
            evidence = {'file': os.path.join(state['source'], item['path']), 'heading': item['heading']}
            evidence['projects'] = projects
            needs.append(('B', item['path'], evidence, projects + ['workspace']))
        # The links of what is copied that name a place this workspace will not hold, by the place they name.
        places = copy_places(state, role, dest, taken)
        for target, entry in sorted(link_plan(state, root, places)['ask'].items()):
            evidence, allowed = l_evidence(state, target, entry)
            needs.append(('L', target, evidence, allowed))
    return role, dest, needs, names


def skipped_by_person(state, repos, repo):
    """True when the person skipped a repository (skip), or one that holds it, and did not include it on its own
    (include)."""
    path = repo['path']
    while path:
        if path in state.get('included', []):
            return False
        if path in state.get('skipped', []):
            return True
        path = repos[path]['nested_in']
    return False


def clone_roles(state, role):
    """The role of each work clone from its project's: clone while the project is brought, None while its question
    is open, off otherwise."""
    for repo in state['repos']:
        if repo['kind'] == 'clone':
            primary = role[repo['clone_of']]
            role[repo['path']] = 'clone' if primary == 'project' else (None if primary is None else 'off')


def imported_parent(repo, repos, role, dest):
    """(the nearest repository above that is brought, waiting): waiting while one above has an open question."""
    above = repo['nested_in']
    while above:
        if role[above] is None or (role[above] == 'project' and above not in dest):
            return None, True
        if role[above] == 'project':
            return above, False
        above = repos[above]['nested_in']
    return None, False


def r_evidence(state, repo):
    """The evidence of an R question: where the repository is, its remotes, branches, changes, clones, README."""
    path = os.path.join(state['source'], repo['path'])
    readme = read_text(os.path.join(path, 'README.md'))
    evidence = {
        'repository': path,
        'remotes': repo['remotes'],
        'branch': repo['branch'],
        'branches': [b['name'] for b in repo['branches']],
        'changed_files': len(repo['changes']),
        'clones': [r['path'] for r in state['repos'] if r.get('clone_of') == repo['path']],
        'readme_heading': first_heading(readme) if readme else '',
        'entries': entries(path),
    }
    if repo.get('scratch'):
        where = 'inside a dot folder' if repo['scratch'] == 'dot' else 'in a folder its own repository ignores'
        evidence['scratch'] = f'it sits {where}: scratch of the older workspace, so most likely its data'
    return evidence


def p_evidence(state, repo, parent, parent_dest, taken):
    """The evidence of a P question: the repository, a proposal, the destination of the repository that holds it,
    the destination that is taken."""
    if parent_dest:
        proposal = f'{parent_dest}/{kebab_path(os.path.relpath(repo["path"], parent))}'
    elif repo['in_projects']:
        proposal = kebab_path(repo['path'][len(state['projects_folder']) + 1 :])
    else:
        proposal = kebab(os.path.basename(repo['path']))
    evidence = {'repository': os.path.join(state['source'], repo['path']), 'proposal': proposal}
    evidence['remotes'] = repo['remotes']
    if parent_dest:
        evidence['inside'] = parent_dest
    if taken:
        evidence['taken'] = f'projects/{taken} exists in this workspace'
    return evidence


def candidates(state):
    """What the person classifies in the rounds: the code folders no tool of tools/ covers, the folders of documents
    answered candidate (D-n), then the repositories outside the projects folder but those in scratch."""
    found = [item for item in state['code_folders'] if not item['covered']]
    found += [d for d in state.get('doc_folders', []) if answer_of(state, 'D', d['path']) == 'candidate']
    found += [repo_item(r) for r in state['repos'] if r['kind'] == 'candidate' and not r.get('scratch')]
    return found


def repo_item(repo):
    """A repository outside the projects folder as a candidate: the evidence of its folder and its git facts."""
    facts = repo.get('facts') or {}
    item = {'path': repo['path'], 'repo': True, 'covered': None, 'how': None, 'tracked': None}
    item.update(size=facts.get('size', repo.get('size', {}).get('files', 0)), files=facts.get('files', 0))
    item.update(extensions=facts.get('extensions', []), manifests=facts.get('manifests', []))
    item.update(parts=facts.get('parts', []), commits=repo.get('head_commits'), branch=repo.get('branch'))
    item.update(branches=[b['name'] for b in repo.get('branches', [])], remotes=repo.get('remotes', {}))
    # Its HEAD misses an object (a ref of it, or a gone alternates): its history cannot come.
    broken = set(repo.get('broken', []))
    item['damage'] = bool(repo.get('alternates') or 'HEAD' in broken or f'refs/heads/{repo.get("branch")}' in broken)
    return item


def tracked_line(item):
    """How the older workspace's own repository holds a folder, in a few words; '' when it is no repository."""
    files, commits = item.get('tracked'), item.get('commits')
    if files is None and commits is None:
        return ''
    if files is None:
        return "whether the older workspace's repository tracks it could not be read"
    if not files:
        return "not tracked by the older workspace's repository"
    count = f'{commits} commit(s)' if commits is not None else 'its commits could not be counted'
    return f"{files} file(s) tracked by the older workspace's repository, {count}"


def repo_line(item):
    """How a repository candidate holds its history, in a few words: its commits, branches and remote."""
    count = f'{item["commits"]} commit(s)' if item.get('commits') is not None else 'its commits could not be counted'
    head = f'on {item["branch"]}' if item.get('branch') else 'on a detached HEAD'
    names = item.get('branches') or []
    branches = f'{len(names)} branch(es)' + (
        ': ' + ' '.join(names[:5]) + (' ...' if len(names) > 5 else '') if names else ''
    )
    origin = (item.get('remotes') or {}).get('origin')
    return f'a git repository of its own, {count} {head}, {branches}, ' + (
        f'remote {origin}' if origin else 'no remote'
    )


def evidence_line(item):
    """The evidence of a candidate in one line: files and size, top extensions, manifests, parts, tracking (a
    repository: its commits, branches and remote first)."""
    parts = [repo_line(item)] if item.get('repo') else []
    parts.append(f'{item["files"]} file(s), {human_size(item["size"])}')
    if item.get('extensions'):
        parts.append(' '.join(f'{ext}:{count}' for ext, count in item['extensions']))
    if item.get('manifests'):
        more = len(item['manifests']) - 5
        parts.append(', '.join(item['manifests'][:5]) + (f' and {more} more' if more > 0 else ''))
    if item.get('parts'):
        parts.append('parts ' + ' '.join(item['parts'][:8]) + (' ...' if len(item['parts']) > 8 else ''))
    tracked = '' if item.get('repo') else tracked_line(item)
    return '; '.join(parts + ([tracked] if tracked else []))


def c_evidence(state, item):
    """The evidence of a C question: the folder, its evidence line, size, files, top extensions, manifests, parts,
    whether the older workspace's repository tracks it and with how many commits, its entries."""
    where = os.path.join(state['source'], item['path'])
    evidence = {'folder': where, 'line': evidence_line(item), 'size': human_size(item['size']), 'files': item['files']}
    evidence.update(extensions=item['extensions'], manifests=item['manifests'], parts=item['parts'])
    evidence.update(tracked=item.get('tracked'), commits=item.get('commits'), entries=entries(where))
    if 'tree' in item:
        evidence['documents'] = 'a folder of documents, judged a candidate (D-n)'
    if item.get('repo'):
        evidence.update(repository=True, branch=item['branch'], branches=item['branches'], remotes=item['remotes'])
    return evidence


def d_evidence(state, item):
    """The evidence of a D question: the folder, its size and file count, and its tree (paths and sizes, at most
    MAX_FILES; no file opened)."""
    evidence = {'folder': os.path.join(state['source'], item['path']), 'files': item['files']}
    evidence.update(size=human_size(item['size']), tree=item['tree'])
    if item.get('more'):
        evidence['more'] = f'{item["more"]} more file(s) not listed'
    return evidence


def kebab_path(rel):
    """A kebab-case path of a relative path, folder by folder."""
    return '/'.join(kebab(part) for part in rel.split('/') if part)


def holders_of(state):
    """The candidates taken (a POC, a tool, a project with no repository of its own, a repository taken as a POC or a
    tool) that no other one taken holds: each comes whole, with every repository, worktree and folder inside it, none
    of them asked or copied on its own."""
    taken = set()
    for item in candidates(state):
        kind = answer_of(state, 'C', item['path'])
        if kind in HOMES and not (item.get('repo') and kind == 'project'):
            taken.add(item['path'])
    return {path for path in taken if nearest(path, taken) is None}


def copy_places(state, role, dest, taken):
    """{source: destination} of what the copies bring: a folder of the older workspace (absolute) and where it goes,
    relative to this workspace, or None for a folder inside one copied that its copy leaves out (a repository or a
    worktree copied on its own, or not brought). The deepest one that holds a path says where it goes (place_of). A
    candidate taken holds everything inside it."""
    source, repos = state['source'], {r['path']: r for r in state['repos']}
    places = {os.path.join(source, r['path']): None for r in state['repos']}
    places.update({os.path.normpath(w['path']): None for w in state['worktrees'] if w['main'] != '.'})
    copies = []
    for path, where in dest.items():
        if role.get(path) == 'project':
            places[os.path.join(source, path)] = f'projects/{where}'
            copies += work_copies(state, role, path, where)[0]
    for path, (kind, where) in taken.items():
        folder = os.path.join(source, path)
        for inner in [p for p in places if p.startswith(folder + '/')]:
            del places[inner]
        places[folder] = where
        if kind != 'project' and path in repos:
            refs = refs_plan(state, repos[path], kind, where)
            places[os.path.join(folder, '.git')] = refs['at']
            places[os.path.realpath(os.path.join(folder, '.git'))] = refs['at']
            copies += custom_copies(state, repos[path], where, refs)[0]
    places.update({os.path.normpath(item['source']): item['at'] for item in copies})
    return places


def place_of(places, path):
    """(source, destination) of the deepest place (copy_places) that holds a path, or None."""
    best = None
    for folder, where in places.items():
        if (path == folder or path.startswith(folder + '/')) and (best is None or len(folder) > len(best[0])):
            best = (folder, where)
    return best


def link_target(state, rel, raw):
    """The absolute path a link of the older workspace names (rel: where the link is, raw: its target as written),
    read in the folder: a path under a root the workspace had before it was copied here is the same path under the
    folder."""
    base = os.path.dirname(os.path.join(state['source'], rel))
    path = os.path.normpath(raw if os.path.isabs(raw) else os.path.join(base, raw))
    return here(path, state['source'], state.get('moved_from', []))


def in_git_folder(state, rel):
    """True when a path of the older workspace is in a git folder: a .git (a link named .git included), or a bare
    repository (bare_git)."""
    parts = rel.split('/')
    if '.git' in parts:
        return True
    return any(bare_git(os.path.join(state['source'], *parts[:i])) for i in range(1, len(parts)))


def link_plan(state, root, places):
    """What the copies do with the links the scan found in what they bring: {retarget: [(link, target in this
    workspace)], ask: {target: {links, git}}, rows: [{link, was, to, ask}]}. A link that names a place copied
    (place_of) is pointed at its copy, one that already names a place in this workspace is left as it is, and any
    other is asked about by the place it names (L-n), with the links that name it and whether one of them is in a git
    folder. rows: every link of what is copied, where it goes in this workspace (link), the target it has (was), and
    the place here it is pointed at (to) or the place it is asked about by (ask); neither: it stays as it is."""
    found = {'retarget': [], 'ask': {}, 'rows': []}
    real = os.path.realpath(root)
    for rel, raw in state.get('links', []):
        where = place_of(places, os.path.join(state['source'], rel))
        if not where or where[1] is None:
            continue
        target = link_target(state, rel, raw)
        named = place_of(places, target)
        at = os.path.normpath(os.path.join(where[1], os.path.relpath(os.path.join(state['source'], rel), where[0])))
        row = {'link': at, 'was': raw, 'to': None, 'ask': None}
        if named and named[1] is not None:
            mapped = os.path.normpath(os.path.join(named[1], os.path.relpath(target, named[0])))
            # A relative link inside one copy names the same place in the copy: nothing to change.
            if os.path.isabs(raw) or os.path.relpath(mapped, os.path.dirname(at)) != raw:
                found['retarget'].append((rel, mapped))
                row['to'] = mapped
        elif not inside(os.path.realpath(target), real):
            entry = found['ask'].setdefault(target, {'links': [], 'git': False})
            entry['links'].append(rel)
            entry['git'] = entry['git'] or in_git_folder(state, rel)
            row['ask'] = target
        found['rows'].append(row)
    return found


def target_facts(path):
    """What a link's target is, by names and sizes only (nothing opened): folder (with its file count and size, at
    most MAX_COUNT entries counted), file (its size), other (a socket, a device), or missing."""
    if not os.path.exists(path):
        return {'what': 'missing'}
    if os.path.isfile(path):
        return {'what': 'file', 'size': human_size(os.path.getsize(path))}
    if not os.path.isdir(path):
        return {'what': 'other'}
    files, size, more = 0, 0, False
    for top, _dirs, names in os.walk(path):
        for name in names:
            files += 1
            with contextlib.suppress(OSError):
                size += os.lstat(os.path.join(top, name)).st_size
        if files >= MAX_COUNT:
            more = True
            break
    return {'what': 'folder', 'files': f'{files}+' if more else files, 'size': human_size(size)}


def l_evidence(state, target, entry):
    """(evidence, allowed) of an L question: the place a link names, what it is there, the links that name it, and
    where it is; bring needs a place that exists, keep is never for a link of a git folder (git would read or run what
    it names, outside this workspace). Its recommendation: bring, else keep, else remove."""
    allowed = [a for a in LINK_ANSWERS if not (a == 'bring' and not os.path.exists(target)) and not (
        a == 'keep' and entry['git'])]  # fmt: skip
    links = [scrub(os.path.join(state['source'], rel)) for rel in entry['links']]
    evidence = {'target': scrub(target), **target_facts(target), 'links': links[:MAX_ENTRIES], 'count': len(links)}
    evidence['where'] = (
        'in the older workspace, in a place this import does not copy'
        if inside(target, state['source'])
        else 'outside the older workspace'
    )
    if entry['git']:
        evidence['git_folder'] = (
            'a link of a git folder: git would read or run what it names, so it is brought or removed, never kept '
            'pointing out of this workspace'
        )
    evidence['recommended'] = allowed[0]
    return evidence, allowed


ASK = {
    'R': 'Is this repository a project, data of the older workspace (its prompts, its notes), or its backlog (its '
    'markdown files become backlog items)? One of its allowed answers: "project" (only for one in scratch of the '
    'older workspace; the rounds asked the others), "data" or "backlog". Neither data nor backlog is brought.',
    'P': 'Where in projects/ does it go? A kebab-case path (the proposal, or another), or "skip" (not brought).',
    'D': 'Is this folder of documents a project of documents or a guide ("candidate": it joins the rounds), or '
    'neither ("leave": left behind)? Judge from its tree alone (paths and sizes): open none of its files.',
    'C': 'A folder with no repository of its own, or a repository outside the projects folder, for the person to '
    'classify in rounds: POCs, then tools, then projects. A round takes the ones the person selects: answer --kind '
    '<its kind> <id>... (none: answer --kind <its kind> alone); the selected leave the next rounds, and what no round '
    'takes is left behind (a repository: then asked as data or backlog, R-n). An adjustment: answer <id> '
    '<poc|tool|project|leave>.',
    'B': 'Which project, POC or tool is this item about? One of projects (the projects brought and the candidates '
    'taken, by the name of their destination), or "workspace": about the older workspace itself, its process or its '
    'tools, not one of this import; dropped. A title for its request with --title (default: its heading).',
    'L': 'Links of what this import copies name this place, which this workspace will not hold (a place of the older '
    'workspace not copied, or outside it). The copy keeps every link as a link; a link to a place copied is pointed '
    'at its copy with no question. Answer for this place: "bring" (recommended: it is copied into '
    f'{LINKS_HOME}/ and its links pointed at that copy), "keep" (its links stay as they are, pointing out of this '
    'workspace; never for a link of a git folder) or "remove" (its links are left out of the copy).',
}


def refresh(state, root):
    """Brings the questions up to date with the answers: creates the ones needed now (ids R-n, P-n, C-n, B-n in
    order), updates their evidence, sets aside (moot) the ones no longer needed, until nothing changes. Returns
    (role, dest, names)."""
    before = None
    while True:
        role, dest, needs, names = resolve(state, root)
        if (role, dest, needs, names) == before:
            return role, dest, names
        before = (role, dest, needs, names)
        wanted = {(kind, subject): (evidence, allowed) for kind, subject, evidence, allowed in needs}
        for question in state['questions']:
            found = wanted.pop((question['kind'], question['subject']), None)
            if found is None:
                question['status'] = 'moot'
                continue
            question['evidence'], question['allowed'] = found
            question['status'] = 'answered' if question.get('answer') else 'open'
        for kind, subject, _, _ in needs:
            if (kind, subject) in wanted:
                evidence, allowed = wanted.pop((kind, subject))
                number = 1 + max([int(q['id'][2:]) for q in state['questions'] if q['kind'] == kind] or [0])
                state['questions'].append(
                    {
                        'id': f'{kind}-{number}', 'kind': kind, 'subject': subject, 'evidence': evidence,
                        'allowed': allowed, 'ask': ASK[kind], 'status': 'open', 'answer': None,
                    }
                )  # fmt: skip


def current_round(state):
    """The round open now (poc, tool, project), or None once the three are closed."""
    closed = state.get('rounds', [])
    return next((kind for kind in ROUNDS if kind not in closed), None)


def open_questions(state):
    """The questions still open, in the order they were asked."""
    return [q for q in state['questions'] if q['status'] == 'open']


def answers_key(state):
    """A digest of every answer and project status that counts: a plan holds only for the ones it was written from."""
    data = sorted(
        (q['id'], q['answer'], q.get('title') or q.get('name')) for q in state['questions'] if q['status'] == 'answered'
    )
    data += [sorted(state.get('skipped', [])), sorted(state.get('included', []))]
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()


# The state file.


def state_files(root):
    """The import states of custom/migrations/, oldest first."""
    base = os.path.join(root, STATE_DIR)
    names = os.listdir(base) if os.path.isdir(base) else []
    found = [(m.group(1), int(m.group(2) or 1), n) for n in names for m in [STATE_NAME.match(n)] if m]
    return [os.path.join(base, name) for _, _, name in sorted(found)]


def new_state_path(root):
    """custom/migrations/import-<today>.json, or -2, -3... when it exists."""
    day, number = today(), 1
    while True:
        name = f'import-{day}.json' if number == 1 else f'import-{day}-{number}.json'
        path = os.path.join(root, STATE_DIR, name)
        if not os.path.exists(path):
            return path
        number += 1


def load(root, given):
    """(path, state) of the state named by --state, else the latest one; Refused when there is none."""
    path = os.path.abspath(given) if given else (state_files(root) or [None])[-1]
    if not path or not os.path.isfile(path):
        raise Refused('no import state: run scan <folder> first' if not given else f'no state file: {given}')
    try:
        with open(path, encoding='utf-8') as handle:
            state = json.load(handle)
    except (OSError, ValueError) as error:
        raise Refused(f'the state {path} cannot be read: {error}') from error
    return path, state


def save(path, state):
    """Writes the state, replacing the file in one move."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as handle:
        json.dump(state, handle, indent=1, sort_keys=True)
        handle.write('\n')
    os.replace(path + '.tmp', path)


def rel_to(root, path):
    """A path relative to the workspace root."""
    return os.path.relpath(path, root)


# The commands.


def cmd_scan(root, folder):
    """Scans a folder of an older workspace, read only, and writes a new state with its questions."""
    real = os.path.realpath(folder)
    base = os.path.realpath(root)
    if not os.path.isdir(real):
        raise Refused(f'not a folder: {folder}')
    if inside(real, base) or inside(base, real):
        raise Refused(f'{folder} is this workspace, inside it, or holds it: give the folder of the older workspace')
    FILTERS.clear()
    state = inventory(base, real)
    refresh(state, root)
    path = new_state_path(root)
    save(path, state)
    print(f'state: {rel_to(root, path)} (source: {real})')
    print(summary(state))
    if state['moved_from']:
        print(f'attention: copied here from {", ".join(state["moved_from"])}: {MOVED_NOTE}')
    for repo in state['repos']:
        for note in damage_notes(repo):
            print(f'attention: {repo["path"]}: {note}')
    count = len(open_questions(state))
    print(f'questions: {count} open' + (' (questions --json)' if count else '; next: plan'))


def damage_notes(repo):
    """What a repository misses, one note each: refs that point to a missing object, a gone alternates, a status git
    could not read."""
    notes = []
    if repo.get('broken'):
        notes.append(f'{len(repo["broken"])} ref(s) point to a missing object: {", ".join(repo["broken"])}')
    if repo.get('alternates'):
        notes.append(
            f'its objects/info/alternates names {", ".join(repo["alternates"])}, which is gone' + moved_alternates(repo)
        )
    if repo.get('unread'):
        notes.append(f'its changed files were not read: {repo["unread"]}')
    return notes


def moved_alternates(repo):
    """For a gone alternates the copy still holds under the folder: where it is now, and that a repair of the pointer
    in the older workspace fixes it (the import never does); else ''."""
    if not repo.get('alternates_here'):
        return ''
    return (
        f'; it is at {", ".join(repo["alternates_here"])} now: a repair of that pointer in the older workspace fixes '
        'it; the import never does'
    )


def summary(state):
    """One line with the counts of the inventory."""
    kinds = [r['kind'] for r in state['repos']]
    own = f', {kinds.count("self")} clone(s) of the older workspace itself' if 'self' in kinds else ''
    scratch = state.get('scratch') or {'count': 0}
    copies = f', {scratch["markdown"]} scratch backlog file(s)' if scratch.get('markdown') else ''
    parts = [
        f'{len(kinds)} repositories ({kinds.count("project")} in the projects folder, {kinds.count("clone")} work '
        f'clone(s), {kinds.count("candidate")} outside it{own})',
        f'{len(state["worktrees"])} worktree(s)',
        f'{len(state["code_folders"])} code folder(s) with no git',
        f'{scratch["count"]} scratch folder(s){copies}',
        f'{len(state["backlog"])} backlog item(s)',
        f'{len(state["instructions"])} instruction file(s) or folder(s)',
    ]
    if state.get('doc_folders'):
        parts.append(f'{len(state["doc_folders"])} folder(s) of documents only')
    root = '; the older workspace itself is a repository, not brought' if state['root_repo'] else ''
    return 'inventory: ' + ', '.join(parts) + root


def cmd_questions(state, as_json):
    """Prints the open questions; an open candidate (C-n) with the round open now and its evidence in one line."""
    questions = [{key: q[key] for key in ('id', 'kind', 'evidence', 'ask', 'allowed')} for q in open_questions(state)]
    current = current_round(state)
    for question in questions:
        if question['kind'] == 'C':
            question.update(round=current, line=question['evidence'].get('line', ''))
    if as_json:
        print(json.dumps(questions, indent=1))
        return
    if not questions:
        print('no open question; next: plan')
    if any(q['kind'] == 'C' for q in questions):
        if current:
            print(f'round of {ROUND_NAMES[current]}: answer --kind {current} <id>... (none: answer --kind {current})')
        else:
            print('the rounds are closed: answer <id> <poc|tool|project|leave>')
    for question in questions:
        print(f'{question["id"]}  {question["ask"]}')
        for key, value in question['evidence'].items():
            print(f'      {key}: {value if isinstance(value, str) else json.dumps(value)}')
        print(f'      allowed: {", ".join(question["allowed"])}')


def cmd_answer(root, state, qid, value, title, name=None):
    """Records an answer, validated; clears the plan, which then has to be written again. name: the destination name
    of a candidate taken (C-n)."""
    if any(step['done'] for step in state['steps']):
        raise Refused('apply has started: the plan is fixed; scan again for another import')
    question = next((q for q in state['questions'] if q['id'] == qid and q['status'] != 'moot'), None)
    if question is None:
        raise Refused(f'no question {qid} (questions lists the open ones)')
    if title is not None and question['kind'] != 'B':
        raise Refused('--title is only for a backlog item (B-n)')
    if title is not None and (not title.strip() or len(title) > 120 or '\n' in title):
        raise Refused('the title is one line of 1 to 120 characters')
    if question['kind'] == 'P':
        check_destination(root, state, question, value)
    elif value not in question['allowed']:
        raise Refused(f'{value} is not an answer of {qid}: one of {", ".join(question["allowed"])}')
    if name is not None:
        check_name(root, state, question, value, name)
    question.update(answer=value, status='answered')
    if question['kind'] == 'C':
        question['name'] = name
    if question['kind'] == 'C':
        question['by'] = 'person'
    if title is not None:
        question['title'] = title.strip()
    state['steps'], state['plan_key'] = [], None
    refresh(state, root)
    print(f'{qid}: {value}' + (f' ({title.strip()})' if title else '') + (f', named {name}' if name else ''))
    count = len(open_questions(state))
    print(f'questions: {count} open' if count else 'no open question; next: plan')


def cmd_round(root, state, kind, ids):
    """answer --kind: records a round (the candidates its kind takes, none at all included) and closes it; once
    the three are closed, what none took is left behind. After the rounds, it changes the kind of the candidates
    named (an adjustment). The plan has to be written again."""
    if any(step['done'] for step in state['steps']):
        raise Refused('apply has started: the plan is fixed; scan again for another import')
    if kind not in C_ANSWERS:
        raise Refused(f'--kind is one of {", ".join(C_ANSWERS)}')
    refresh(state, root)
    documents = [q['id'] for q in open_questions(state) if q['kind'] == 'D']
    if documents:
        raise Refused(f'answer the documents first ({", ".join(documents)}): one judged a candidate joins the rounds')
    found = {q['id']: q for q in state['questions'] if q['kind'] == 'C' and q['status'] != 'moot'}
    for qid in ids:
        if qid not in found:
            raise Refused(f'{qid} is no candidate (C-n) of this import')
    current = current_round(state)
    if current is None and not ids:
        raise Refused('the rounds are closed: name the candidates to change, answer --kind <kind> <id>...')
    if current is not None:
        if kind != current:
            name = ROUND_NAMES[current]
            raise Refused(f'the open round is {name}: answer --kind {current} <id>... (none: --kind {current})')
        for qid in ids:
            if found[qid]['status'] != 'open':
                answer = found[qid]['answer']
                raise Refused(f'{qid} is {answer} already, out of the rounds: answer {qid} <kind> changes it')
    for qid in ids:
        found[qid].update(answer=kind, status='answered', by='round' if current else 'person')
    if current is not None:
        state.setdefault('rounds', []).append(current)
        if current_round(state) is None:
            for question in found.values():
                if question['status'] == 'open':
                    question.update(answer='leave', status='answered', by='rounds')
    state['steps'], state['plan_key'] = [], None
    refresh(state, root)
    taken = ', '.join(ids) or 'none'
    if current is None:
        print(f'{taken}: {kind}')
    else:
        print(f'round of {ROUND_NAMES[current]}: {taken}')
        left = [q['id'] for q in found.values() if q['status'] == 'open']
        after = current_round(state)
        if after and left:
            print(f'next round: {ROUND_NAMES[after]} ({len(left)} open: {", ".join(left)})')
        elif after is None:
            gone = [q['id'] for q in found.values() if q.get('by') == 'rounds']
            print('rounds closed' + (f'; left behind, taken by no round: {", ".join(gone)}' if gone else ''))
    count = len(open_questions(state))
    print(f'questions: {count} open' if count else 'no open question; next: plan')


def cmd_mark(root, state, target, skip):
    """skip or include a project: recorded in the state; the plan has to be written again."""
    if any(step['done'] for step in state['steps']):
        raise Refused('apply has started: the plan is fixed; scan again for another import')
    role, dest, names = refresh(state, root)
    projects = [r for r in state['repos'] if role[r['path']] in ('project', 'skip')]
    found = next((r for r in projects if target in (r['path'], dest.get(r['path']), names.get(r['path']))), None)
    if found is None:
        listed = ', '.join(dest.get(r['path']) or names.get(r['path']) or r['path'] for r in projects)
        raise Refused(f'{target} is no project of this import: one of {listed}')
    path = found['path']
    skipped, included = state.setdefault('skipped', []), state.setdefault('included', [])
    for listing in (skipped, included):
        if path in listing:
            listing.remove(path)
    if skip:
        skipped.append(path)
    elif skipped_by_person(state, {r['path']: r for r in state['repos']}, found):
        included.append(path)
    state['steps'], state['plan_key'] = [], None
    role, dest, names = refresh(state, root)
    where = dest.get(path) or names.get(path) or path
    print(f'{where}: ' + ('import' if path in dest else 'skip'))
    count = len(open_questions(state))
    print(f'questions: {count} open' if count else 'no open question; next: plan')


def check_name(root, state, question, value, name):
    """Refuses a destination name of a candidate that is no kebab-case name (a project: a kebab-case path), is not for
    a candidate taken as a POC, a tool or a project with no repository of its own (a repository taken as a project: its
    P question), or is taken: in this workspace, by a project brought, or by another name the person gave."""
    if question['kind'] != 'C':
        raise Refused('--name is only for a candidate (C-n): the name of its destination')
    if value not in HOMES:
        raise Refused(f'--name goes with poc, tool or project, not {value}')
    if question['evidence'].get('repository') and value == 'project':
        raise Refused('a repository taken as a project gets its destination from its P question: answer it there')
    if not KEBAB.match(name) or (value != 'project' and '/' in name):
        raise Refused(f'{name} is no kebab-case name (lower case words joined by -' + (
            ', folders by /)' if value == 'project' else ')'))  # fmt: skip
    where = f'{HOMES[value]}/{name}'
    _, dest, _ = refresh(state, root)
    others = {f'{HOMES[q["answer"]]}/{q["name"]}' for q in state['questions']
              if q['kind'] == 'C' and q['status'] == 'answered' and q.get('name') and q['id'] != question['id']
              and q['answer'] in HOMES}  # fmt: skip
    if (
        os.path.lexists(os.path.join(root, where))
        or where in others
        or where in {f'projects/{d}' for d in dest.values()}
    ):
        raise Refused(f'{where} is taken: choose another --name')


def check_destination(root, state, question, value):
    """Refuses a destination that is no kebab-case path, is taken in projects/, or is not inside its parent's."""
    if value == 'skip':
        return
    if not KEBAB.match(value):
        raise Refused(f'{value} is no kebab-case path (lower case words joined by -, folders by /), nor skip')
    if os.path.lexists(os.path.join(root, 'projects', value)):
        raise Refused(f'projects/{value} exists in this workspace: choose another path, or skip')
    inside_of = question['evidence'].get('inside')
    if inside_of and not value.startswith(inside_of + '/'):
        raise Refused(f'{value} is not inside {inside_of}, the destination of the repository that holds it')


def plan_model(root, state, work):
    """Everything the plan shows and apply runs, from a state with every question answered; Refused when the
    answers do not fit together (two projects in one destination, a backlog item about no project), or when the
    secret scan of the candidates' files cannot run. work: a folder under tmp/ for the copies that scan reads."""
    role, dest, names = refresh(state, root)
    # A link's question (L-n) does not hold the plan: it names the link and its recommendation; apply waits for it.
    waiting = [q for q in open_questions(state) if q['kind'] != 'L']
    if waiting:
        current = current_round(state) if any(q['kind'] == 'C' for q in waiting) else None
        held = f' (the round of {ROUND_NAMES[current]} is open: answer --kind {current} <id>...)' if current else ''
        raise Refused('questions are open: ' + ', '.join(q['id'] for q in waiting) + held)
    repos = {r['path']: r for r in state['repos']}
    seen = {}
    for path, where in dest.items():
        if where in seen:
            raise Refused(f'{seen[where]} and {path} both go to projects/{where}: answer their P question again')
        seen[where] = path
    projects = sorted(dest, key=lambda p: depth(dest[p]))
    model = {'projects': [(p, dest[p]) for p in projects], 'branches': [], 'skipped': [], 'pending': {}}
    model.update(copies=[], left_worktrees=[])
    for path in projects:
        copies, left = work_copies(state, role, path, dest[path])
        model['copies'] += copies
        model['left_worktrees'] += left
        model['branches'] += branch_steps(state, repos, role, path, dest[path], model['skipped'], copies)
        sources = pending_sources(state, repos, role, path)
        if sources:
            model['pending'][dest[path]] = sources
    model['renamed'] = {}
    model['taken'] = taken_candidates(root, state, set(dest.values()), model['renamed'])
    allowed = set(dest.values()) | set(workspace_projects(root)) | set(home_names(model['taken']).values())
    model['backlog'], model['dropped'] = [], []
    for question in [q for q in state['questions'] if q['kind'] == 'B' and q['status'] == 'answered']:
        if question['answer'] == 'workspace':
            model['dropped'].append((question, ABOUT_WORKSPACE))
        elif question['answer'] in set(names.values()) - allowed:
            model['dropped'].append((question, f'its project {question["answer"]} is not imported'))
        elif question['answer'] in allowed:
            model['backlog'].append(question)
        else:
            raise Refused(f'{question["id"]}: {question["answer"]} is no project of this import: answer it again')
    model['role'], model['dest'], model['names'] = role, dest, names
    items = {item['path']: item for item in candidates(state)}
    model['history'], model['selection'] = {}, {}
    # The route of each type, as apply will take it: the work clone of the repository of the type when it exists.
    model['routes'] = {kind: 'clone' if type_repo(root, kind) else 'custom' for kind in ('pocs', 'tools')}
    for path, (kind, where) in model['taken'].items():
        if where.startswith('custom/') and custom_ignored(root, where):
            qid = next(q['id'] for q in state['questions'] if q['kind'] == 'C' and q['subject'] == path)
            raise Refused(
                f'{where} is ignored by the repository it goes into (its .gitignore keeps it out): answer {qid} again'
            )
        model['history'][path] = history_plan(state, items[path], kind)
        model['selection'][path] = select_files(state, items[path])
    try:
        flagged, unread = scan_files(root, work, {p: (candidate_folder(state, items[p]), model['selection'][p]['files'])
                                                  for p in model['taken']})  # fmt: skip
    except StepFailed as error:
        raise Refused(f'{error}: the plan names the files it flags before apply') from error
    for path, selection in model['selection'].items():
        selection['flagged'], selection['unread'] = flagged.get(path, {}), unread.get(path, [])
        selection['left'] = left_with(selection)
    # A repository taken as a POC or a tool: every ref of it on local refs of custom/, its git folder and worktrees
    # copied whole beside it.
    model['refs'], model['custom_copies'] = {}, []
    for path, (kind, where) in sorted(model['taken'].items()):
        if kind != 'project' and items[path].get('repo'):
            model['refs'][path] = refs_plan(state, repos.get(path, {}), kind, where)
            copies, left, skipped = custom_copies(state, repos.get(path, {}), where, model['refs'][path])
            model['custom_copies'] += copies
            model['left_worktrees'] += left
            model['skipped'] += skipped
    # A candidate taken as a project with uncommitted files: its pending-work request names them.
    for kind, where in model['taken'].values():
        if kind == 'project':
            model['pending'].setdefault(where[len('projects/') :], [])
    # The links of what is copied: pointed at their copy, or asked about (L-n), by the place they name.
    model['places'] = copy_places(state, role, dest, model['taken'])
    model['links'] = link_plan(state, root, model['places'])
    model['link_questions'] = [q for q in state['questions'] if q['kind'] == 'L' and q['status'] != 'moot']
    # A project with a link asked about: its pending-work request names what was done with it.
    owners = {f'projects/{d}': d for d in dest.values()} | {c['at']: c['dest'] for c in model['copies']}
    for entry in model['links']['ask'].values():
        for rel in entry['links']:
            where = place_of(model['places'], os.path.join(state['source'], rel))
            if where and where[1] in owners:
                model['pending'].setdefault(owners[where[1]], [])
    return model


def left_with(selection):
    """What a candidate's files leave uncommitted, by kind: the kinds of choose, the files gitleaks flags (with their
    rule) and the files that could not be read."""
    left = {kind: dict(entry) for kind, entry in selection['left'].items() if kind not in ('secret', 'unread')}
    flagged = selection.get('flagged') or {}
    if flagged:
        left['secret'] = {'count': len(flagged), 'names': [f'{rel} ({rule})' for rel, rule in sorted(flagged.items())]}
    if selection.get('unread'):
        left['unread'] = {'count': len(selection['unread']), 'names': sorted(selection['unread'])}
    return left


def scan_files(root, work, groups):
    """({key: {file: rule}}, {key: [file]}): the files gitleaks flags in each group of files ({key: (folder, [files
    relative to it])}), and those that could not be read: copies of them, links as links, are made under work
    (work/<n>/<file>), scanned in one run of the toolbox, and removed. Nothing of a finding but its file and rule."""
    remove_tree(work)
    flagged, unread, index = {}, {}, {}
    try:
        for number, (key, (folder, files)) in enumerate(sorted(groups.items())):
            index[str(number)] = key
            for rel in files:
                target = os.path.join(work, str(number), rel)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                try:
                    kind = copy_entry(os.path.join(folder, rel), target)
                except OSError:
                    kind = 'unread'
                if kind:
                    unread.setdefault(key, []).append(scrub(rel))
        if not os.path.isdir(work) or not os.listdir(work):
            return flagged, unread
        for finding in gitleaks(root, 'dir', work):
            number, _, rel = finding['file'].partition('/')
            if number in index:
                flagged.setdefault(index[number], {})[rel] = finding['rule']
    finally:
        remove_tree(work)
    return flagged, unread


def taken_candidates(root, state, projects, notes=None, strict=True):
    """{path: (kind, destination)} of the candidates taken as a POC, a tool or a project: projects/<name>,
    custom/pocs/<name> or custom/tools/<name>; the name the person gave (answer <C-n> <kind> --name <name>), else
    kebab-case of the folder, -2, -3... when the name is taken in this workspace or by another one (projects: the
    destinations of the repositories brought), and notes ({path: why}) says so. Refused when a name the person gave is
    taken (strict; else that name is set aside, as when the plan is not being written)."""
    used, found, notes = {f'projects/{p}' for p in projects}, {}, {} if notes is None else notes
    taken, holders = [], holders_of(state)
    for item in candidates(state):
        if nearest(item['path'], holders):
            # Inside a candidate taken: it comes whole with it.
            continue
        kind = answer_of(state, 'C', item['path'])
        # A repository taken as a project is brought as one, with its destination (P-n).
        if kind in HOMES and not (item.get('repo') and kind == 'project'):
            question = next(q for q in state['questions'] if q['kind'] == 'C' and q['subject'] == item['path']
                            and q['status'] == 'answered')  # fmt: skip
            taken.append((item, kind, question))
    # The names the person gave first: an automatic name never takes one of them.
    for item, kind, question in sorted(taken, key=lambda entry: not entry[2].get('name')):
        given = f'{HOMES[kind]}/{question["name"]}' if question.get('name') else None
        if given and (strict or (given not in used and not os.path.lexists(os.path.join(root, given)))):
            where = given
            if where in used or os.path.lexists(os.path.join(root, where)):
                other = next((p for p, (_, w) in found.items() if w == where), None)
                by = (
                    f'{os.path.join(state["source"], other)} goes there too' if other else 'it exists in this workspace'
                )
                raise Refused(f'{where}, the name {question["id"]} was given, is taken ({by}): answer {question["id"]} '
                              f'{kind} --name <another kebab-case name>')  # fmt: skip
            used.add(where)
            found[item['path']] = (kind, where)
            continue
        folder = state['projects_folder']
        inside_projects = kind == 'project' and folder and item['path'].startswith(folder + '/')
        name = kebab_path(item['path'][len(folder) + 1 :]) if inside_projects else kebab(os.path.basename(item['path']))
        number = 1
        while True:
            where = f'{HOMES[kind]}/{name}' + (f'-{number}' if number > 1 else '')
            if where not in used and not os.path.lexists(os.path.join(root, where)):
                break
            number += 1
        if number > 1:
            notes[item['path']] = (
                f'`{HOMES[kind]}/{name}` is taken, so `{where}`; another name: answer {question["id"]} {kind} --name '
                '<kebab-case name>'
            )
        used.add(where)
        found[item['path']] = (kind, where)
    return found


def home_names(taken):
    """{path: name} of the candidates taken: their destination under projects/, custom/pocs/ or custom/tools/, the
    name a backlog item about one answers and its request's **Project:** line holds."""
    return {path: where[len(HOMES[kind]) + 1 :] for path, (kind, where) in taken.items()}


# The files of a candidate taken, and how its history comes (read only: names, git listings, no file opened).


def candidate_folder(state, item):
    """The folder of a candidate in the older workspace."""
    return os.path.join(state['source'], item['path'])


def listed(state, item):
    """(paths, ignored, why) of a candidate's folder, relative to it. From git: a repository candidate's own
    repository, else the older workspace's own: what it tracks there plus what it neither tracks nor ignores, and the
    entries it ignores. With no such repository, one that ignores the whole folder or one git cannot list: every entry
    by a walk, and why."""
    folder = candidate_folder(state, item)
    if item.get('repo'):
        base, spec, prefix = folder, [], ''
    elif not state.get('root_repo'):
        return walk_files(folder), [], 'the older workspace is no git repository'
    elif git(state['source'], 'check-ignore', '-q', '--', item['path'] + '/') is not None:
        return walk_files(folder), [], "the older workspace's repository ignores it"
    else:
        base, spec, prefix = state['source'], [':(literal)' + item['path']], item['path'] + '/'
    tracked = git(base, 'ls-files', '-z', '--', *spec)
    untracked = git(base, 'ls-files', '-z', '-o', '--exclude-standard', '--', *spec)
    ignored = git(base, 'ls-files', '-z', '-o', '-i', '--exclude-standard', '--directory', '--', *spec)
    if tracked is None or untracked is None:
        return walk_files(folder), [], 'git could not list it'

    def strip(text):
        """The paths of a NUL-separated listing, relative to the folder."""
        return [p[len(prefix) :] for p in (text or '').split('\0') if p and p.startswith(prefix)]

    return strip(tracked) + strip(untracked), strip(ignored), None


def walk_files(folder):
    """Every entry of a folder that is no folder, relative to it, by names only: .git and a repository or worktree
    inside it left out, a link to a folder listed as itself, a build or data folder as its folder (a trailing /)."""
    found = []
    for top, dirs, files in os.walk(folder):
        rel = os.path.relpath(top, folder)
        here = '' if rel == '.' else rel + '/'
        keep = []
        for name in sorted(dirs):
            full = os.path.join(top, name)
            if name == '.git' or (not os.path.islink(full) and os.path.lexists(os.path.join(full, '.git'))):
                continue
            if os.path.islink(full):
                found.append(here + name)
            elif name in BUILD_DIRS or name in SKIP_DIRS:
                found.append(here + name + '/')
            else:
                keep.append(name)
        dirs[:] = keep
        found += [here + name for name in sorted(files) if name != '.git']
    return found


def build_part(rel):
    """The build, data or dependency folder a path is in or is (a trailing / marks a folder), or None."""
    parts = rel.rstrip('/').split('/')
    folders = parts if rel.endswith('/') else parts[:-1]
    at = next((i for i, part in enumerate(folders) if part in BUILD_DIRS or part in SKIP_DIRS), None)
    return None if at is None else '/'.join(parts[: at + 1])


def choose(folder, paths, ignored):
    """(files, left) of the entries of a candidate's folder: the files committed, and what is not, by kind ({kind:
    {count, names}}): a .env or .env.* (but .env.example), a key, a certificate or a credential file (by its name: a
    word in a name is no reason), an ignored entry, a build or data folder, what is no regular file nor link. A folder
    entry that is no build folder (a repository inside it) and a path tracked but deleted since are no file."""
    files, left, builds = [], {}, set()

    def leave(kind, name):
        """Counts an entry left out, and names it when its kind is named."""
        entry = left.setdefault(kind, {'count': 0, 'names': []})
        entry['count'] += 1
        if kind in NAMED_KINDS:
            entry['names'].append(scrub(name))

    for rel in sorted(set(paths)):
        parts = rel.rstrip('/').split('/')
        if build_part(rel):
            builds.add(build_part(rel))
        elif rel.endswith('/') or '.git' in parts:
            continue
        elif unsafe_name(parts[-1]):
            leave(unsafe_kind(parts[-1]), rel)
        else:
            try:
                info = os.lstat(os.path.join(folder, rel))
            except OSError:
                continue
            if '\n' in rel or not (stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode)):
                leave('special', rel)
            else:
                files.append(rel)
    for rel in sorted(set(ignored)):
        name = rel.rstrip('/').split('/')[-1]
        if build_part(rel):
            builds.add(build_part(rel))
        elif unsafe_name(name):
            leave(unsafe_kind(name), rel)
        else:
            leave('ignored', rel)
    if builds:
        left['build'] = {'count': len(builds), 'names': [scrub(b) + '/' for b in sorted(builds)]}
    return files, left


def select_files(state, item):
    """{files, left, why} of a candidate: the files brought (BR-8), relative to its folder; what is left out, by kind;
    why every file was listed by a walk, when no repository says what it tracks and ignores. A repository, a worktree
    or a bare repository inside it is copied with it, whole, and never committed in its repository (nested)."""
    paths, ignored, why = listed(state, item)
    folder = candidate_folder(state, item)
    files, left = choose(folder, paths, ignored)
    units = nested_units(state, item)
    if units:
        files = [f for f in files if not any(f == u or f.startswith(u + '/') for u in units)]
        left['nested'] = {'count': len(units), 'names': [scrub(u) + '/' for u in units]}
        for kind in [k for k in left if k != 'nested']:
            entry = left[kind]
            names = [n for n in entry.get('names', []) if not any(n.startswith(u + '/') for u in units)]
            entry['count'] -= len(entry.get('names', [])) - len(names)
            entry['names'] = names
            if entry['count'] <= 0:
                del left[kind]
    return {'files': files, 'left': left, 'why': why}


def nested_units(state, item):
    """The repositories, worktrees, folders with a .git file and bare repositories inside a candidate's folder,
    relative to it, outermost only: each comes with the folder, whole, with its own git folder."""
    base, folder = item['path'], candidate_folder(state, item)
    units = {r['path'] for r in state.get('repos', [])} | set(state.get('trees', {}))
    units |= {os.path.relpath(os.path.normpath(w['path']), state['source']) for w in state.get('worktrees', [])}
    found = {u[len(base) + 1 :] for u in units if u.startswith(base + '/')}
    for top, dirs, _ in os.walk(folder):
        rel = os.path.relpath(top, folder)
        if rel != '.' and bare_git(top):
            found.add(rel)
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d != '.git' and d not in SKIP_DIRS and not os.path.islink(os.path.join(top, d))]
    return sorted(u for u in found if nearest(u, found) is None)


def history_plan(state, item, kind):
    """How the history of a candidate taken comes: {how, commits, why}. how: split (a project the older workspace's
    repository tracks: its history split from it), commit (a project: one commit, why), subtree (a POC or a tool whose
    source is a repository: its history under its folder of the custom layer), files (in the import's commit of
    custom/, why). apply falls back to commit or files, saying why, when the objects are not whole."""
    if item.get('repo'):
        if item.get('damage'):
            return {'how': 'files', 'commits': None, 'why': 'its repository misses objects of its HEAD'}
        if not item.get('commits'):
            return {'how': 'files', 'commits': None, 'why': 'its repository has no commit that could be read'}
        return {'how': 'subtree', 'commits': item['commits'], 'why': None}
    if kind != 'project':
        return {'how': 'files', 'commits': None, 'why': 'no repository of its own'}
    if not state.get('root_repo'):
        return {'how': 'commit', 'commits': None, 'why': 'the older workspace is no git repository'}
    files, commits = item.get('tracked'), item.get('commits')
    if 'tracked' not in item:
        files, commits = tracking(state['source'], item['path'], {'repos': ['.']})
    if not files:
        why = "the older workspace's repository does not track it"
        if files is None:
            why = "whether the older workspace's repository tracks it could not be read"
        return {'how': 'commit', 'commits': None, 'why': why}
    # A live snapshot may hold a HEAD on a missing object: the split cannot run, and the plan says so before apply.
    if git(state['source'], 'rev-parse', '-q', '--verify', 'HEAD^{commit}') is None:
        return {'how': 'commit', 'commits': None, 'why': HEAD_MISSING.format(label="the older workspace's repository")}
    return {'how': 'split', 'commits': commits, 'why': None}


def commits_text(count):
    """A commit count in words; one git could not make is said."""
    return f'{count} commit(s)' if count is not None else 'commits that could not be counted'


def history_text(history, route='custom', kind=''):
    """How the history of a candidate comes, in a few words for the plan; route (a POC or a tool): custom, into the
    custom layer's repository, or clone, into the work clone of the repository of its type (kind: pocs or tools)."""
    how, count = history['how'], commits_text(history.get('commits'))
    into = (
        f'the work clone of `custom/{kind}` (a commit of its work branch, which enters by `/merge`)'
        if route == 'clone'
        else "the custom layer's repository"
    )
    if how == 'split':
        return (
            f"split from the older workspace's repository ({count}), whole, then one commit with what its files have "
            "beyond that history, if anything; what gitleaks finds in it goes in the project's pending-work request"
        )
    if how == 'subtree':
        return (
            f'its history ({count} of its HEAD) under that folder of {into} (git subtree add); '
            'with a finding of gitleaks or a file never committed in it, on the local ref '
            '`refs/imports/<kind>/<name>/HEAD` of custom/ instead'
        )
    if how == 'commit':
        return f'one commit "import from the older workspace": {history["why"]}'
    if route == 'clone':
        return f'its files, in the commit of the work clone of `custom/{kind}`: {history["why"]}'
    return f"its files, in the import's commit of custom/: {history['why']}"


def left_text(left):
    """What the files of a candidate leave out, by kind, in a few words; '' when nothing."""
    said = []
    for kind, label in LEFT_KINDS.items():
        entry = left.get(kind)
        if not entry or not entry['count']:
            continue
        names = entry.get('names') or []
        shown = ', '.join(code(n) for n in names[:MAX_ENTRIES]) + (' ...' if len(names) > MAX_ENTRIES else '')
        said.append(f'{entry["count"]} {label}' + (f' ({shown})' if shown else ''))
    return '; '.join(said)


def files_text(selection):
    """The files of a candidate at plan time: the folder copied whole, the files committed, and what stays uncommitted,
    by kind and path."""
    flagged = selection.get('flagged') or {}
    unread = set(selection.get('unread') or [])
    count = len([f for f in selection['files'] if f not in flagged and f not in unread])
    text = f'copied whole; {count} file(s) committed'
    if selection.get('why'):
        text += f' (every file: {selection["why"]})'
    left = left_text(selection['left'])
    return text + (
        f'; not committed, kept in the working tree and listed in its .git/info/exclude: {left}' if left else ''
    )


def custom_repo(root):
    """The custom layer's folder when it is a git repository of its own, else None."""
    custom = os.path.join(root, 'custom')
    top = run(['git', '-C', custom, 'rev-parse', '--show-toplevel'])
    if top.returncode != 0 or os.path.realpath(top.stdout.strip()) != os.path.realpath(custom):
        return None
    return custom


def type_repo(root, kind):
    """custom/pocs or custom/tools (kind: pocs or tools) when it is the root of a git repository of its own (the
    repository of its type), else None."""
    folder = os.path.join(root, 'custom', kind)
    top = run(['git', '-C', folder, 'rev-parse', '--show-toplevel']) if os.path.isdir(folder) else None
    if top is None or top.returncode != 0 or os.path.realpath(top.stdout.strip()) != os.path.realpath(folder):
        return None
    return folder


def custom_ignored(root, where):
    """True when the repository a destination of custom/ goes into ignores it: the repository of its type when
    custom/<type> is one (its root .gitignore keeps excluded POCs out), else the custom layer's repository
    (custom/pocs/.gitignore keeps them out)."""
    kind, _, name = where[len('custom/') :].partition('/')
    typed = type_repo(root, kind)
    if typed:
        return run(['git', '-C', typed, 'check-ignore', '-q', '--', name + '/']).returncode == 0
    custom = custom_repo(root)
    rel = where[len('custom/') :] + '/'
    return bool(custom) and run(['git', '-C', custom, 'check-ignore', '-q', '--', rel]).returncode == 0


def taken_names(repo):
    """The local branches a project has once brought: every local branch of its source."""
    return {b['name'] for b in repo.get('branches', [])}


def clashes(taken, name):
    """True when a branch name is taken, or a taken one is a folder of it or it is a folder of a taken one."""
    return any(t == name or t.startswith(name + '/') or name.startswith(t + '/') for t in taken)


def unique_branch(taken, prefix, rest):
    """The first branch name of import/<prefix>[-n][/<rest>] that clashes with no taken one; it is then taken."""
    number = 1
    while True:
        name = f'import/{prefix}' + (f'-{number}' if number > 1 else '') + (f'/{rest}' if rest else '')
        if not clashes(taken, name):
            taken.add(name)
            return name
        number += 1


def admin_name(worktree):
    """The name of a worktree's own git folder in its repository (<repository>/.git/worktrees/<name>), from its .git
    file or, moved with the older workspace, its paired entry; None for an orphan or one git cannot tell."""
    if worktree.get('orphan'):
        return None
    if worktree.get('admin'):
        return os.path.basename(worktree['admin'])
    text = read_text(os.path.join(worktree['path'], '.git')) or ''
    gitdir = text[len('gitdir:') :].strip() if text.startswith('gitdir:') else ''
    return os.path.basename(gitdir.rstrip('/')) if '/worktrees/' in gitdir else None


def work_copies(state, role, path, where):
    """(copies, left) of a project: its work clones and the worktrees of it and of them, each copied whole to
    projects/.imported/<where>/<name> (kebab-case, -2... when taken), each worktree into the copy of its repository
    ('into'); and the worktrees not copied, with why (its folder is gone, or outside the older workspace)."""
    copies, left, names = [], [], set()

    def place(name):
        """A free folder for a copy under projects/.imported/<where>/."""
        base, number = kebab(name), 1
        while (base if number == 1 else f'{base}-{number}') in names:
            number += 1
        names.add(base if number == 1 else f'{base}-{number}')
        return f'projects/{IMPORTED}/{where}/' + (base if number == 1 else f'{base}-{number}')

    into = {path: f'projects/{where}'}
    for clone in [r for r in state['repos'] if r.get('clone_of') == path and role[r['path']] == 'clone']:
        item = {'what': 'work clone', 'repo': clone['path'], 'source': os.path.join(state['source'], clone['path'])}
        item.update(dest=where, at=place(os.path.basename(clone['path'])))
        into[clone['path']] = item['at']
        copies.append(item)
    for worktree in [w for w in state['worktrees'] if w['main'] in into]:
        source = os.path.normpath(worktree['path'])
        if worktree.get('missing') or not os.path.isdir(source):
            left.append({'source': source, 'main': worktree['main'], 'dest': where, 'why': 'its folder is gone'})
            continue
        if not inside(os.path.realpath(source), state['source']):
            left.append(
                {'source': source, 'main': worktree['main'], 'dest': where, 'why': 'it is outside the older workspace'}
            )
            continue
        what = 'orphan worktree' if worktree.get('orphan') else 'worktree'
        item = {'what': what, 'source': source, 'main': worktree['main'], 'dest': where, 'into': into[worktree['main']]}
        item.update(at=place(worktree['name']), admin=admin_name(worktree))
        copies.append(item)
    return copies, left


def refs_plan(state, repo, kind, where):
    """{at, ns, branches, stashes, worktrees} of a repository taken as a POC or a tool: its git folder copied whole
    (bare) to projects/.imported/.custom/<pocs|tools>/<name>.git, and every ref of it fetched from there to the local
    refs refs/imports/<kind>/<name>/... of custom/; the counts the scan read."""
    name = os.path.basename(where)
    folder = os.path.basename(HOMES[kind])
    worktrees = [w for w in state['worktrees'] if w['main'] == repo.get('path')]
    return {
        'at': f'{CUSTOM_COPIES}/{folder}/{name}.git', 'ns': f'refs/imports/{kind}/{name}',
        'branches': len(repo.get('branches') or []), 'stashes': repo.get('stashes') or 0, 'worktrees': len(worktrees),
    }  # fmt: skip


def custom_copies(state, repo, where, refs):
    """(copies, left, skipped) of a repository taken as a POC or a tool, beside the copy of its git folder
    (projects/.imported/.custom/<pocs|tools>/<name>/<folder>): its work clones, each copied whole and made to stand
    alone like a project's, their branches not in it (not pushed, or local only) and a detached HEAD with commits
    fetched at apply to refs/imports/<kind>/<name>/clones/<clone>/ of custom/; the worktrees of it and of its work
    clones, each pointed at the copy of its repository. A worktree gone or outside the older workspace is not copied,
    with why; skipped names the clone branches it already has or that are on the remote."""
    path, bare = repo.get('path'), refs['at']
    copies, left, skipped, names = [], [], [], set()

    def place(name):
        """A free folder beside the copy of the git folder."""
        base, number = kebab(name), 1
        while (base if number == 1 else f'{base}-{number}') in names:
            number += 1
        names.add(base if number == 1 else f'{base}-{number}')
        return bare[: -len('.git')] + '/' + (base if number == 1 else f'{base}-{number}')

    shas = {b['name']: b['sha'] for b in repo.get('branches') or []}
    into = {path: bare}
    for clone in [r for r in state['repos'] if r.get('clone_of') == path]:
        source = os.path.join(state['source'], clone['path'])
        item = {'what': 'work clone', 'repo': clone['path'], 'source': source, 'dest': where, 'of': path}
        item['at'] = into[clone['path']] = place(os.path.basename(clone['path']))
        item['ns'] = f'{refs["ns"]}/clones/{os.path.basename(item["at"])}'
        item['refs'] = []
        for branch in clone.get('branches') or []:
            if shas.get(branch['name']) == branch['sha'] or not branch['pending']:
                why = 'already in its repository' if shas.get(branch['name']) == branch['sha'] else 'on the remote'
                skipped.append((source, branch['name'], why))
                continue
            item['refs'].append(f'refs/heads/{branch["name"]}')
        if clone.get('detached') and clone['detached'].get('count'):
            item['refs'].append('HEAD')
        copies.append(item)
    for worktree in [w for w in state['worktrees'] if w['main'] in into]:
        source = os.path.normpath(worktree['path'])
        if worktree.get('missing') or not os.path.isdir(source):
            left.append({'source': source, 'main': worktree['main'], 'dest': where, 'why': 'its folder is gone'})
            continue
        if not inside(os.path.realpath(source), state['source']):
            left.append(
                {'source': source, 'main': worktree['main'], 'dest': where, 'why': 'it is outside the older workspace'}
            )
            continue
        what = 'orphan worktree' if worktree.get('orphan') else 'worktree'
        item = {'what': what, 'source': source, 'main': worktree['main'], 'dest': where, 'into': into[worktree['main']]}
        item.update(at=place(worktree['name']), admin=admin_name(worktree))
        copies.append(item)
    return copies, left, skipped


def refs_text(refs, clones=()):
    """What of a repository taken as a POC or a tool comes beside its history, in a few words for the plan: its
    refs, and its work clones (clones: their copy items) with the refs of each fetched."""
    text = (
        f'every ref of its repository ({refs["branches"]} branch(es), its tags, {refs["stashes"]} stash(es), the heads '
        f'of its {refs["worktrees"]} worktree(s)) on local refs under `{refs["ns"]}/` of custom/, which no branch push '
        f'carries; its git folder copied whole to `{refs["at"]}`, its worktrees beside it'
    )
    for clone in clones:
        found = ', '.join(code(r) for r in clone['refs']) or 'none'
        text += (
            f'; its work clone `{clone["source"]}` copied whole to `{clone["at"]}`, its branches not in its repository '
            f'({found}) on local refs under `{clone["ns"]}/` of custom/'
        )
    return text


def branch_steps(state, repos, role, path, where, skipped, copies):
    """The branch steps of a project, each from a copy inside this workspace (the older workspace is never read by
    git at apply): a branch import/<name> per detached worktree of it or of its work clones, and the branches of its
    work clones not pushed (a name taken gets import/<clone>/), fetched from the clone's copy; skipped lists the clone
    branches it already has or that are on the remote."""
    project = repos[path]
    taken = taken_names(project)
    shas = {b['name']: b['sha'] for b in project.get('branches', [])}
    at = {c['source']: c['at'] for c in copies}
    steps = []
    clones = [r for r in state['repos'] if r.get('clone_of') == path and role[r['path']] == 'clone']
    for worktree in [w for w in state['worktrees'] if w['main'] in [path] + [c['path'] for c in clones]]:
        if worktree.get('missing') or worktree.get('orphan') or worktree['branch'] or worktree.get('head_missing'):
            continue
        if not SHA.fullmatch(worktree['head'] or ''):
            continue
        name = unique_branch(taken, worktree['name'], '')
        # Its commits are in the copy of its repository: the project's, or its work clone's.
        where_from = None if worktree['main'] == path else at.get(os.path.join(state['source'], worktree['main']))
        steps.append(step('branch', worktree['path'], where, worktree['head'], name, worktree['head'], where_from))
    for clone in clones:
        source = os.path.join(state['source'], clone['path'])
        label = kebab(os.path.basename(clone['path']))
        for branch in clone['branches']:
            if shas.get(branch['name']) == branch['sha'] or not branch['pending']:
                why = 'already in the project' if shas.get(branch['name']) == branch['sha'] else 'on the remote'
                skipped.append((source, branch['name'], why))
                continue
            if clashes(taken, branch['name']):
                name = unique_branch(taken, label, branch['name'])
            else:
                name = branch['name']
                taken.add(name)
            steps.append(step('branch', source, where, f'refs/heads/{branch["name"]}', name, branch['sha'], at[source]))
        if clone['detached'] and clone['detached']['count']:
            name = unique_branch(taken, label, '')
            steps.append(step('branch', source, where, 'HEAD', name, clone['detached']['sha'], at[source]))
    return steps


def step(kind, source, where, ref, branch, sha, copy=None):
    """A branch step: the source as the person knows it, and the copy in this workspace it is fetched from (copy:
    a work clone's, relative to the workspace), or None for a commit already in the project's own copy."""
    return {'kind': kind, 'source': source, 'dest': where, 'ref': ref, 'branch': branch, 'sha': sha, 'copy': copy}


def counted(detached):
    """A detached HEAD that is pending work: commits on no branch, or commits git could not count."""
    return detached if detached and (detached['count'] or detached.get('unread')) else None


def pending_sources(state, repos, role, path):
    """The sources of a project with pending work: the repository, its worktrees, its work clones and theirs. A
    repository with no remote at all is pending work as a whole; one with missing objects names them."""
    sources = []
    clones = [r['path'] for r in state['repos'] if r.get('clone_of') == path and role[r['path']] == 'clone']
    for rel in [path] + clones:
        repo = repos[rel]
        what = 'repository' if rel == path else 'work clone'
        no_remote = not repo.get('remotes')
        worktrees = [w for w in state['worktrees'] if w['main'] == rel and not w.get('missing') and not w.get('orphan')]
        # The branch of a worktree is shown with the worktree; with no remote, the whole repository is unpushed.
        branches = [b for b in repo['branches'] if b['pending'] and b['name'] not in {w['branch'] for w in worktrees}]
        branches = [] if no_remote else branches
        detached = counted(repo['detached'])
        damage = {key: repo[key] for key in ('broken', 'alternates', 'alternates_here', 'unread') if repo.get(key)}
        # Its hooks and the settings that run a command: disabled in the copy, named so the person may restore them.
        damage.update({key: repo[key] for key in ('hooks', 'settings') if repo.get(key)})
        if repo['changes'] or branches or repo['stashes'] or detached or damage or no_remote:
            source = {
                'path': os.path.join(state['source'], rel), 'what': what, 'branch': repo['branch'],
                'head': repo['head'], 'changes': repo['changes'], 'branches': branches, 'stashes': repo['stashes'],
                'detached': detached, **damage,
            }  # fmt: skip
            if no_remote:
                source['no_remote'] = [b['name'] for b in repo['branches']]
            sources.append(source)
        main_branches = {b['name']: b for b in repo['branches']}
        for worktree in worktrees:
            mine = main_branches.get(worktree['branch'])
            branches = [mine] if mine and mine['pending'] and not no_remote else []
            detached = counted(worktree['detached'])
            moved = ', moved with the older workspace' if worktree.get('moved') else ''
            if worktree['changes'] or branches or detached or worktree.get('unread'):
                sources.append(
                    {
                        'path': worktree['path'], 'what': f'worktree of {os.path.join(state["source"], rel)}{moved}',
                        'branch': worktree['branch'], 'head': worktree['head'], 'changes': worktree['changes'],
                        'branches': branches, 'stashes': 0, 'detached': detached,
                        'unread': worktree.get('unread') and 'git could not read its files',
                        'head_missing': worktree.get('head_missing'),
                    }
                )  # fmt: skip
        for worktree in [w for w in state['worktrees'] if w['main'] == rel and w.get('orphan')]:
            sources.append({'path': worktree['path'], 'what': 'orphan worktree', 'orphan': True})
    return sources


def source_lines(source, brought, copies=None):
    """The markdown lines of one source with pending work; copies: {source path: where apply copies it}."""
    copies = copies or {}
    at = f', copied to {code(copies[source["path"]])}' if source['path'] in copies else ''
    if source.get('orphan'):
        return [
            f'- {code(source["path"])} (orphan worktree){at}: its repository no longer tracks it; only its files are '
            'left, compare them by hand'
        ]
    if source['branch']:
        head = f'branch {code(source["branch"])}'
    else:
        head = f'detached at {code(source["head"][:12])}' if source['head'] else 'HEAD unknown'
    lines = [f'- {code(source["path"])} ({source["what"]}), {head}{at}']
    if source.get('no_remote') is not None:
        names = ', '.join(code(n) for n in source['no_remote'][:MAX_ENTRIES])
        more = len(source['no_remote']) - MAX_ENTRIES
        lines.append(
            '  - No remote: the whole repository is unpushed work; every local branch comes as it is'
            + (f': {names}' if names else '')
            + (f' and {more} more' if more > 0 else '')
        )
    if source.get('unread'):
        lines.append(f'  - Changed files: not read ({source["unread"]})')
    if source['changes']:
        names = ', '.join(code(c) for c in source['changes'][:MAX_FILES])
        more = len(source['changes']) - MAX_FILES
        lines.append(f'  - Changed files, uncommitted in the copy: {names}' + (f' and {more} more' if more > 0 else ''))
    if source.get('broken'):
        refs = ', '.join(code(r) for r in source['broken'])
        lines.append(f'  - Refs that point to a missing object, in the copy as they are: {refs}')
    if source.get('alternates'):
        lines.append(
            f'  - Its objects/info/alternates names {", ".join(code(a) for a in source["alternates"])}, which is gone: '
            'the objects it borrowed from there are missing (a clone made with --shared or --reference), in the copy '
            'too' + moved_alternates(source)
        )
    for branch in source['branches']:
        upstream = branch['upstream'].replace('refs/remotes/', '')
        how = 'no upstream' if not upstream else ('its upstream is gone' if branch['gone'] else f'ahead of {upstream}')
        if branch.get('upstream_broken'):
            how = f'its upstream {upstream} points to a missing object'
        count = branch.get('count', 0)
        pushed = f'{count} commit(s) not pushed' if count else 'every commit of it is on a remote'
        if count is None:
            pushed = 'a missing object in its history: its commits could not be counted'
        lines.append(f'  - Branch {code(branch["name"])}: {how}, {pushed}')
        lines += [f'    - {code(c)}' for c in branch['commits']]
    if source.get('head_missing'):
        lines.append('  - Detached HEAD: it points to a missing object; no branch can be made of it')
    elif source['detached'] and source['detached']['count'] is None:
        lines.append('  - Detached HEAD: a missing object in its history: its commits could not be counted')
    elif source['detached']:
        lines.append(f'  - Detached HEAD: {source["detached"]["count"]} commit(s) on no branch and no remote')
        lines += [f'    - {code(c)}' for c in source['detached']['commits']]
    if source['stashes']:
        lines.append(f'  - Stashes: {source["stashes"]}, in the copy (`git stash list`)')
    if source.get('hooks') or source.get('settings'):
        said = [f'the hooks {", ".join(code(h) for h in source["hooks"])}'] if source.get('hooks') else []
        said += [f'the settings {", ".join(code(n) for n in source["settings"])}'] if source.get('settings') else []
        lines.append(f'  - Disabled in the copy, so that nothing of it runs here: {"; ".join(said)}')
    for name in brought.get(source['path'], []):
        lines.append(f'  - Brought into the project as the branch {code(name)}')
    return lines


def brought_by_source(model):
    """{source path: [branch names]} of the bring-branch steps."""
    return brought_of(model['branches'])


def brought_of(steps):
    """{source path as the person knows it: [branch names]} of branch steps, but those not brought."""
    found = {}
    for item in steps:
        if not item.get('missing'):
            found.setdefault(item['source'], []).append(item['branch'])
    return found


def render_plan(root, state, path, model):
    """The markdown of the plan."""
    source = state['source']
    out = [
        f'# Import of {os.path.basename(source)}',
        '',
        f'**Source:** {code(source)}',
        '',
        f'**State:** {code(rel_to(root, path))}',
        '',
    ]
    if state.get('moved_from'):
        out += [f'**Moved:** copied here from {", ".join(code(p) for p in state["moved_from"])}: {MOVED_NOTE}.', '']
    out += [
        'Nothing is written until `python3 -I -B scripts/workspace-import.py apply --yes`. To change a row, answer its '
        'question again (`answer <id> <value>`), then `plan`. Nothing is pushed to the older workspace or its remotes: '
        'the projects keep the remotes of their sources, and `custom/` is committed by path, never pushed. A POC or a '
        'tool whose type repository (`custom/pocs`, `custom/tools`) exists goes into a work clone of it, whose hooks '
        'push its work branch after the secret scan, like any work: to the remote of that repository when it has '
        'one, else into that repository itself.',
        '',
        '## Projects',
        '',
        'Each project is brought (`import`) unless the person skips it: `skip <project>`, `include <project>` (a '
        'repository inside a skipped one is skipped with it, unless included on its own), then `plan` again. A project '
        'brought is copied whole, as it is, by files (no git runs on the source): its `.git` with every ref, stash and '
        'object, its working tree with its uncommitted, untracked and ignored files, `.env` files included; a '
        'repository inside it is copied on its own, to its own destination. Nothing of the older workspace runs in the '
        f'copy: its hooks are moved to `.git/hooks{DISABLED}/` and the settings that run a command (a hook path, a '
        f'filter, a pager, an editor, a credential helper, an alias that runs a shell...) to `.git/config{DISABLED}`; '
        'its alternates are resolved into it; refs to a missing object come as they are. Its pending-work request '
        'names all of it.',
        '',
    ]
    out += project_rows(state, model)
    out += ['', '## Folders with no repository of their own', '']
    out += [
        'The candidates the rounds (POCs, then tools, then projects) or an adjustment took, each with where it goes '
        'and how its history comes: the folders with no repository of their own, and the repositories outside the '
        'projects folder taken as a POC or a tool (one taken as a project is under "Projects"). A project gets a new '
        'local repository, branch `main`, no remote; a POC or a tool goes into the repository of its type '
        '(`custom/pocs`, `custom/tools`, one folder per item) with its row in its index: when that repository does '
        "not exist yet, the item comes into the custom layer's repository and, after the import's commit, "
        '`scripts/custom-repos.sh apply` makes the repository of the type from that history, the items on its '
        '`developer`; when it exists, nothing is committed on its `developer`: the items go into a work clone of it, '
        '`.work/clones/<yyyy-mm-dd>-import-<slug>/custom--<type>` on `feat/import-<slug>`, in one commit, and enter by '
        'the `/merge` of that work. Each folder '
        'is copied whole, as it is (every file, `.env`, keys, ignored files and build folders included). Only its '
        "selection is committed: the files the older workspace's repository (a repository's own, for one) tracks "
        'there plus those it neither tracks nor ignores, every file when there is none, but a `.env`, a key, a '
        'certificate or credential file, a build or data folder, and a file gitleaks flags (the files named below, '
        'checked again at apply). What is not committed stays in the working tree, as it was, listed by path in the '
        "`.git/info/exclude` of its repository (the project's, custom/'s, or the work clone's, those then also "
        'copied to `custom/<type>/<name>/` and listed in its exclude, never over a file there): local files, never '
        'shown. A history '
        "comes whole into a project, its findings named in the project's pending-work request; into a POC or tool, a "
        'history with findings (a file never committed, or a secret gitleaks finds) stays on the local ref '
        "`refs/imports/<kind>/<name>/HEAD`, which no branch push carries, and its files come in the import's commit; "
        'every other ref of that repository (branches, tags, stash entries, worktree heads) goes to local refs under '
        '`refs/imports/<kind>/<name>/` of custom/, its git folder, worktrees and work clones copied whole under '
        '`projects/.imported/.custom/`, the branches of its work clones not in it under '
        '`refs/imports/<kind>/<name>/clones/<clone>/`. A history with a missing object does not come: one commit '
        'with the files instead. "Applied" says what each got.',
        '',
    ]
    out += candidate_rows(state, model)
    out += ['', '## Copies of worktrees and work clones', '']
    if model['copies'] or model.get('custom_copies'):
        out += ['| Source | What | Copied to | Its repository |', '| --- | --- | --- | --- |']
        for item in model['copies'] + model.get('custom_copies', []):
            into = item.get('into') or f'projects/{item["dest"]}'
            out.append(f'| {code(item["source"])} | {item["what"]} | {code(item["at"])} | {code(into)} |')
        out += [
            '',
            'Each is copied whole, as it is: a worktree is pointed at the copy of its repository '
            '(`git worktree repair` there, never in the older workspace); a work clone stands alone, like a project, '
            'its hooks and settings that run a command disabled; an orphan worktree comes as it is.',
        ]
    else:
        out.append('None.')
    out += [f'- {code(w["source"])}: a worktree not copied, {w["why"]}' for w in model['left_worktrees']]
    out += ['', '## Branches of worktrees and work clones', '']
    if model['branches']:
        out += ['| Source | Ref | Into | As |', '| --- | --- | --- | --- |']
        for item in model['branches']:
            out.append(
                f'| {code(item["source"])} | {code(item["ref"])} | {code("projects/" + item["dest"])} '
                f'| {code(item["branch"])} |'
            )
    else:
        out.append('None.')
    out += [
        '',
        'The branch of a worktree comes with its repository; a branch here is made from a copy, in this workspace.',
    ]
    if model['skipped']:
        out += ['', 'Branches of work clones not brought:', '']
        out += [f'- {code(s)}: {code(b)}, {why}' for s, b, why in model['skipped']]
    out += ['', '## Links', '']
    out += link_rows(state, model)
    out += ['', '## Pending work', '']
    brought = brought_by_source(model)
    copies = {c['source']: c['at'] for c in model['copies']}
    taken = {where: path for path, (kind, where) in model['taken'].items() if kind == 'project'}
    for where, sources in sorted(model['pending'].items()):
        out += [f'### {where}: {code(pending_name(where))}', '']
        if f'projects/{where}' in taken:
            folder = code(os.path.join(source, taken['projects/' + where]))
            out.append(
                f'- Written only when something is left to review: what of {folder} is not committed (above), and what '
                'gitleaks finds in its history, file, commit and rule.'
            )
        for source_ in sources:
            out += source_lines(source_, brought, copies)
        out += [f'- {code(w["source"])} (worktree): not copied, {w["why"]}' for w in model['left_worktrees']
                if w['dest'] == where]  # fmt: skip
        out.append('')
    if not model['pending']:
        out += ['None.', '']
    out += ['## Backlog', '']
    if model['backlog']:
        out += ['| Item | Project | Title |', '| --- | --- | --- |']
        for question in model['backlog']:
            title = question.get('title') or question['evidence']['heading'] or 'untitled'
            out.append(f'| {code(question["evidence"]["file"])} | {question["answer"]} | {title} |')
    else:
        out.append('None.')
    if model['dropped']:
        out += ['', 'Dropped:', '']
        for question, why in model['dropped']:
            heading = question['evidence']['heading'] or 'untitled'
            out.append(f'- {code(question["evidence"]["file"])}: {heading} ({why})')
    out += ['', '## Not imported, for reference', '']
    out += not_imported(state, model)
    out += ['', '## Every folder of the older workspace', '']
    out += [
        "Each folder in one bucket: brought (with its kind), the older workspace's own, scratch, or left behind (with "
        'why). A folder that only holds others is listed by what it holds.',
        '',
        '| Folder | Bucket | Why |',
        '| --- | --- | --- |',
    ]
    out += [f'| {code(rel + "/")} | {bucket} | {why} |' for rel, bucket, why in folder_rows(state, model)]
    out += ['', '## Adjustments', '']
    out += [
        'Before you confirm, say what to change in your own words ("billing-tools is a tool", "leave old-scripts", '
        '"skip reports", "name billing-tools acme-billing"). Each becomes an answer: `answer --kind '
        '<poc|tool|project|leave> <C-n>...` (or `answer <C-n> <kind>`), `answer <C-n> <kind> --name <kebab-case name>` '
        '(its destination), `answer <D-n> candidate|leave`, `skip <project>`, `include <project>`, `answer <P-n> '
        '<path>`, another answer of its question; then `plan` writes this plan again. apply runs only on the plan you '
        'confirm.'
    ]
    return '\n'.join(out).rstrip('\n') + '\n'


def link_rows(state, model):
    """The links of what is copied: each one pointed at its copy (at most MAX_ENTRIES named), and each place a link
    names that this workspace will not hold, with its question (L-n) and its answer, or its recommendation while
    open."""
    source, retarget = state['source'], model['links']['retarget']
    out = [
        'Every link is copied as a link, in a git folder too. A link that names a place this import copies is pointed '
        'at its copy (a relative one stays relative); one that names any other place is asked about by that place: '
        f'bring (it is copied into `{LINKS_HOME}/` and the link pointed there), keep (it stays as it is, pointing out '
        'of this workspace; never for a link of a git folder) or remove.',
        '',
    ]
    if retarget:
        out += [f'Pointed at their copy: {len(retarget)} link(s).', '']
    rows = model['links'].get('rows') or []
    questions = model.get('link_questions') or []
    if rows:
        out += [f'Every link of what is copied, {len(rows)}, with the target it has in {code(source)} and the one it '
                'will have here (the pending-work request of each project says what was done):', '',
                '| Link here | Target in the older workspace | Target here |', '| --- | --- | --- |']  # fmt: skip
        asked = {q['subject']: q for q in questions}
        for row in rows:
            out.append(f'| {code(row["link"])} | {code(row["was"])} | {planned_target(row, asked.get(row["ask"]))} |')
        out.append('')
    if not questions:
        return out + ['No link names a place outside this workspace.']
    out += ['| Question | Place named | What | Links | Answer |', '| --- | --- | --- | --- | --- |']
    for question in questions:
        evidence = question['evidence']
        what = evidence['what'] + (f', {evidence["files"]} file(s)' if 'files' in evidence else '')
        what += f', {evidence["size"]}' if 'size' in evidence else ''
        what += f'; {evidence["where"]}' + ('; in a git folder' if evidence.get('git_folder') else '')
        links = ', '.join(code(link) for link in evidence['links']) + (
            f' and {evidence["count"] - len(evidence["links"])} more' if evidence['count'] > len(evidence['links'])
            else '')  # fmt: skip
        answer = question['answer'] if question['status'] == 'answered' else (
            f'open: recommended {evidence["recommended"]}; apply waits for it')  # fmt: skip
        out.append(f'| {question["id"]} | {code(evidence["target"])} | {what} | {links} | {answer} |')
    return out


def planned_target(row, question):
    """The target a link will have here, as the plan says it (link_plan rows): its copy, as it is, or what its L-n
    question says (open: its recommendation, and that apply waits for it)."""
    if row['to']:
        return f'{code(row["to"])} (its copy)'
    if not row['ask']:
        return 'as it is (it names its copy, or a place in this workspace)'
    if question is None:
        return 'asked once the rounds are closed'
    if question['status'] != 'answered':
        return f'open: {question["id"]}, recommended {question["evidence"]["recommended"]}; apply waits for it'
    if question['answer'] == 'bring':
        return f'{code(os.path.join(LINKS_HOME, brought_name(question)))} (bring, {question["id"]})'
    if question['answer'] == 'keep':
        return f'as it is, outside this workspace (keep, {question["id"]})'
    return f'removed (remove, {question["id"]})'


def brought_name(question):
    """The name of the copy of the place an L question is about, under LINKS_HOME: <l-n>-<its name>."""
    return f'{question["id"].lower()}-{kebab(os.path.basename(question["subject"]))}'


def candidate_rows(state, model):
    """The table of the candidates taken: folder, kind, destination, how its history comes, its files and what they
    leave out, evidence in one line; then the instruction files that come with one."""
    items = {item['path']: item for item in candidates(state)}
    taken = sorted(model['taken'].items(), key=lambda pair: (ROUNDS.index(pair[1][0]), pair[0]))
    if not taken:
        return ['None.']
    rows = [
        '| Folder | Kind | Destination | History | Files | Evidence |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for path, (kind, where) in taken:
        kind_of = where.split('/')[1] if where.startswith('custom/') else ''
        route = model.get('routes', {}).get(kind_of, 'custom')
        history = history_text(model['history'][path], route, kind_of)
        if path in model.get('refs', {}):
            clones = [c for c in model.get('custom_copies', []) if c.get('of') == path]
            history += '; ' + refs_text(model['refs'][path], clones)
        cells = [history, files_text(model['selection'][path])]
        cells += [evidence_line(items[path])]
        cells = ' | '.join(cell.replace('|', '/') for cell in cells)
        named = f' ({model["renamed"][path]})' if path in model.get('renamed', {}) else ''
        rows.append(f'| {code(os.path.join(state["source"], path))} | {kind} | {code(where)}{named} | {cells} |')
    notes = []
    for path, _ in taken:
        units = (model['selection'][path]['left'].get('nested') or {}).get('names') or []
        if units:
            where = code(os.path.join(state['source'], path))
            notes.append(
                f'- {where}: what it holds comes whole with it, never asked or copied on its own: the repositories and '
                f'worktrees {", ".join(code(u) for u in units)}, each with its own git folder (nothing of it run), '
                'none committed in its repository'
            )
        if items[path].get('instructions'):
            names = ', '.join(code(i[len(path) + 1 :]) for i in items[path]['instructions'])
            where = code(os.path.join(state['source'], path))
            notes.append(f'- {where}: its own instruction files come with it, as files: {names}')
    return rows + ([''] + notes if notes else [])


BROUGHT, OWN, SCRATCH, LEFT = 'brought', 'own', 'scratch', 'left behind'


def folder_rows(state, model):
    """Every folder of the older workspace that is a unit or a leaf (account), each in exactly one bucket: [(path,
    bucket, why)] by path; Refused (a defect) when one is put in two."""
    rows = {}

    def put(rel, bucket, why):
        """Records a folder's bucket, once."""
        if rel in rows:
            raise Refused(f'{rel} is in two buckets, {rows[rel][0]} and {bucket} (a defect of the plan: report it)')
        rows[rel] = (bucket, why)

    for repo in state['repos']:
        put(repo['path'], *repo_bucket(state, model, repo))
    for rel, tree in state.get('trees', {}).items():
        put(rel, *tree_bucket(state, model, tree, rel))
    docs = {d['path'] for d in candidates(state) if 'tree' in d}
    for item in state['code_folders'] + [d for d in state.get('doc_folders', []) if d['path'] in docs]:
        put(item['path'], *candidate_bucket(state, model, item))
    for item in state.get('doc_folders', []):
        if item['path'] not in docs:
            put(item['path'], LEFT, 'documents, judged neither a project of documents nor a guide')
    for item in state.get('own_folders', []):
        put(item['path'], OWN, item['why'])
    for leaf in state.get('folders', []):
        put(leaf['path'], *leaf_bucket(leaf))
    return [(rel, *rows[rel]) for rel in sorted(rows)]


def repo_bucket(state, model, repo):
    """(bucket, why) of a repository of the older workspace, from its role."""
    role, dest = model['role'][repo['path']], model['dest']
    if role == 'held':
        holder = nearest(repo['path'], holders_of(state))
        return (
            f'{BROUGHT} (with its folder)',
            f'a repository inside `{holder}`, which comes whole with it, to `{model["taken"][holder][1]}`: its git '
            'folder with it, nothing of it run, never asked or copied on its own',
        )
    if role == 'project':
        return f'{BROUGHT} (project)', f'a repository, into `projects/{dest[repo["path"]]}`'
    if role in ('poc', 'tool'):
        return f'{BROUGHT} ({role})', f'a repository, to `{model["taken"][repo["path"]][1]}`'
    if role == 'off' and model['role'].get(repo.get('clone_of')) in ('poc', 'tool'):
        kind = model['role'][repo['clone_of']]
        copy = next((c for c in model.get('custom_copies', []) if c.get('repo') == repo['path']), None)
        if copy is None:
            return LEFT, f'a work clone of `{repo["clone_of"]}`, which comes as a {kind}'
        return (
            f'{BROUGHT} (work clone)',
            f'a work clone of `{repo["clone_of"]}`, which comes as a {kind}: copied whole to `{copy["at"]}`, its '
            f'branches not in it on local refs under `{copy["ns"]}/` of custom/',
        )
    if role == 'clone':
        where = dest.get(repo['clone_of'])
        return (
            f'{BROUGHT} (work clone)',
            f'a work clone of `{repo["clone_of"]}`: copied whole under `projects/{IMPORTED}/{where}/`, its branches '
            f'not pushed into `projects/{where}`',
        )
    return {
        'skip': (LEFT, 'a project the person skipped'),
        'off': (LEFT, f'a work clone of `{repo.get("clone_of")}`, which is not imported'),
        'data': (OWN, 'data of the older workspace'),
        'backlog': (OWN, 'the backlog of the older workspace: its markdown files are the backlog items'),
        'self': (OWN, 'a clone of the older workspace itself'),
    }.get(role, (LEFT, 'git could not read it'))


def tree_bucket(state, model, tree, rel):
    """(bucket, why) of a folder holding a .git file: a worktree, an orphan worktree, or no repository's."""
    main = tree['main']
    if main == '.':
        return OWN, 'a worktree of the older workspace itself'
    holder = nearest(rel, holders_of(state))
    if holder:
        return (
            f'{BROUGHT} (with its folder)',
            f'a folder with a .git file inside `{holder}`, which comes whole with it, to '
            f'`{model["taken"][holder][1]}`: its .git file pointed at the copy, or set aside when what it names is not '
            'copied',
        )
    if main is None:
        holder = git_file_holder(state, model, rel)
        if holder:
            return f'{BROUGHT} (with its folder)', git_file_text(state, rel, holder)
        return (
            LEFT,
            'a .git file of no repository of the folder (a submodule, or a worktree of a repository outside it)',
        )
    brought = model['role'].get(main) in ('project', 'clone')
    copied = {os.path.realpath(c['source']): c['at'] for c in model.get('copies', []) + model.get('custom_copies', [])}
    at = copied.get(os.path.realpath(os.path.join(state['source'], rel)))
    if tree['orphan']:
        if at:
            return (
                f'{BROUGHT} (orphan worktree)',
                f'an orphan worktree of `{main}`: copied to `{at}`, to compare by hand',
            )
        return LEFT, f'an orphan worktree of `{main}`'
    if brought and at:
        return f'{BROUGHT} (worktree)', f'a worktree of `{main}`: copied to `{at}`, its branch with its repository'
    if brought:
        return f'{BROUGHT} (worktree)', f'a worktree of `{main}`: its branch comes with its repository'
    if model['role'].get(main) in ('poc', 'tool') and at:
        kind = model['role'][main]
        return (
            f'{BROUGHT} (worktree)',
            f'a worktree of `{main}`, which comes as a {kind}: copied to `{at}`, its head on a local ref of custom/',
        )
    if model['role'].get(main) in ('poc', 'tool'):
        return LEFT, f'a worktree of `{main}`, which comes as a {model["role"][main]}: not copied'
    if model['role'].get(main) == 'held':
        return LEFT, f'a worktree of `{main}`, which comes with the folder that holds it: not copied, it is outside it'
    return LEFT, f'a worktree of `{main}`, which is not imported'


def git_file_holder(state, model, rel):
    """The folder of the older workspace (relative) whose copy brings a folder with a .git file, from the places of
    the copies (copy_places: the deepest that holds it, a repository or worktree left out of a copy included), or
    None when no copy brings it."""
    places = model.get('places') or copy_places(state, model['role'], model['dest'], model.get('taken', {}))
    where = place_of(places, os.path.join(state['source'], rel))
    if not where or where[1] is None:
        return None
    return os.path.relpath(where[0], state['source'])


def git_file_text(state, rel, holder):
    """Why a folder with a .git file of no repository is brought with the one that holds it, and what its copy does
    with it (git_file_facts), by names and counts only."""
    facts = (state.get('git_file_facts') or {}).get(rel) or {}
    said = f'a .git file of no repository of the folder (a submodule or a separate git folder): copied with `{holder}`'
    kind = facts.get('gitdir')
    if kind == 'gone':
        return said + '; its gitdir names nothing: left as it is, git refuses it'
    if kind == 'worktree':
        return said + f'; its gitdir is a worktree entry of a repository outside it: moved to `.git{DISABLED}` there'
    if kind == 'git':
        hooks, settings = (len(facts.get(k) or []) for k in ('hooks', 'settings'))
        return (
            f'{said}; its git folder comes into the copy (its own `.git` there when it is outside the folder copied), '
            f'its {hooks} hook(s) and {settings} setting(s) that run a command disabled'
        )
    return said


def candidate_bucket(state, model, item):
    """(bucket, why) of a folder with no repository of its own: covered by a tool of tools/, or by its answer."""
    if item.get('covered'):
        how = 'its name' if item['how'] == 'name' else 'most of its files'
        return LEFT, f'already here: covered by `tools/{item["covered"]}` of this workspace ({how})'
    if item['path'] in model['taken']:
        kind, where = model['taken'][item['path']]
        return f'{BROUGHT} ({kind})', f'to `{where}`'
    return LEFT, left_reason(state, item)


def left_reason(state, item):
    """Why a candidate is left behind: taken by no round, or left by the person."""
    question = next(
        (q for q in state['questions'] if q['kind'] == 'C' and q['subject'] == item['path'] and q['status'] != 'moot'),
        None,
    )
    if question and question.get('by') == 'rounds':
        return 'taken by no round (POCs, tools, projects)'
    return 'left by the person'


def leaf_bucket(leaf):
    """(bucket, why) of a folder that holds no unit: build, scratch or no code."""
    if leaf['what'] == 'build':
        return LEFT, 'a build, data or dependency folder'
    if leaf['what'] == 'scratch':
        dot = any(part.startswith('.') for part in leaf['path'].split('/'))
        return SCRATCH, 'a dot folder' if dot else "a folder the older workspace's repository ignores"
    return LEFT, 'no code'


def human_size(count):
    """A size in bytes, readable: B, KB, MB, GB, TB."""
    size, unit = float(count), 'B'
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if size < 1024 or unit == 'TB':
            break
        size /= 1024
    return f'{int(size)} B' if unit == 'B' else f'{size:.1f} {unit}'


def project_rows(state, model):
    """The table of every project with its destination, remote, size and status (import or skip)."""
    role, dest, names = model['role'], model['dest'], model['names']
    repos = sorted(state['repos'], key=lambda r: depth(r['path']))
    repos = [r for r in repos if role[r['path']] in ('project', 'skip')]
    if not repos:
        return ['None.']
    rows = ['| Source | Destination | Remote | Files | .git | Status |', '| --- | --- | --- | --- | --- | --- |']
    by_path = {r['path']: r for r in state['repos']}
    for repo in repos:
        path = repo['path']
        where = dest.get(path) or names.get(path)
        status = 'import' if path in dest else 'skip'
        above = repo['nested_in']
        while above and status == 'import':
            if role[above] == 'skip':
                status = f'import (its parent {os.path.join(state["source"], above)} is not imported)'
                break
            above = by_path[above]['nested_in']
        size = repo.get('size', {})
        rows.append(
            f'| {code(os.path.join(state["source"], path))} | {code("projects/" + where) if where else "—"} '
            f'| {code(repo["remotes"].get("origin", "none"))} | {human_size(size.get("files", 0))} '
            f'| {human_size(size.get("git", 0))} | {status} |'
        )
    return rows


def not_imported(state, model):
    """The lines of what is not imported: the older workspace itself, data repositories, instruction files, code
    folders with no git, other .git files."""
    source, role = state['source'], model['role']
    lines = []
    if state['root_repo']:
        lines.append(f'- {code(source)}: the older workspace itself, a repository; not a project')
    lines += root_worktree_lines(state)
    for repo in state['repos']:
        origin = repo.get('remotes', {}).get('origin', '')
        why = {
            'self': f'a clone of the older workspace itself (origin {code(origin)}): its own work, not a project',
            'data': 'data of the older workspace',
            'backlog': 'the backlog of the older workspace: its markdown files are the backlog items above',
            'skip': 'a project not imported (skip)',
            'held': None,
            'off': None
            if role.get(repo.get('clone_of')) in ('poc', 'tool')
            else (f'a work clone of {code(os.path.join(source, repo.get("clone_of", "")))}, which is not imported'),
            'unreadable': 'git could not read it',
        }.get(role[repo['path']])
        if why:
            lines.append(f'- {code(os.path.join(source, repo["path"]))}: {why}')
    for worktree in state['worktrees']:
        if role.get(worktree['main']) not in ('project', 'clone'):
            main = os.path.join(source, worktree['main'])
            kind = 'an orphan worktree' if worktree.get('orphan') else 'a worktree'
            taken = role.get(worktree['main'])
            how = (
                f'which comes as a {taken}: copied, its head on a local ref of custom/'
                if taken in ('poc', 'tool')
                else ''
            )
            if taken == 'held' or nearest(os.path.relpath(worktree['path'], source), holders_of(state)):
                inner = nearest(os.path.relpath(worktree['path'], source), holders_of(state))
                how = 'which comes with the folder that holds it: ' + (
                    f'copied with `{inner}`' if inner else 'not copied, it is outside that folder')  # fmt: skip
            lines.append(f'- {code(worktree["path"])}: {kind} of {code(main)}, {how or "which is not imported"}')
    scratch = state.get('scratch') or {'count': 0}
    if scratch['count']:
        tops = ', '.join(code(top) for top in scratch['tops'])
        lines.append(f'- Scratch of the older workspace: {scratch["count"]} code folder(s) with no git under {tops}')
    if scratch.get('markdown'):
        tops = ', '.join(code(top) for top in scratch['markdown_tops'])
        lines.append(
            f'- Scratch of the older workspace: {scratch["markdown"]} markdown file(s) of backlog folders under '
            f'{tops}: never asked'
        )
    for folder in state['code_folders'] + [d for d in candidates(state) if 'tree' in d]:
        where = os.path.join(source, folder['path'])
        if folder.get('covered'):
            how = 'its name' if folder['how'] == 'name' else 'most of its files'
            lines.append(f'- {code(where)}: covered by `tools/{folder["covered"]}` of this workspace ({how})')
        elif folder['path'] in model['taken']:
            # Brought: listed under "Folders with no repository of their own", its own instruction files with it.
            continue
        else:
            lines.append(f'- {code(where)}: left behind, {left_reason(state, folder)}')
        if folder.get('instructions'):
            names = ', '.join(code(i[len(folder['path']) + 1 :]) for i in folder['instructions'])
            lines.append(f'  - its own instruction files, part of it: {names}')
    docs = {d['path'] for d in candidates(state) if 'tree' in d}
    for item in state.get('doc_folders', []):
        if item['path'] not in docs:
            lines.append(
                f'- {code(os.path.join(source, item["path"]))}: documents, judged neither a project of documents nor a '
                'guide: left behind'
            )
    lines += [
        f'- {code(os.path.join(source, i))}: an instruction file of the older workspace' for i in state['instructions']
    ]
    lines += [
        f'- {code(os.path.join(source, g))}: a .git file of no repository of the folder (a submodule, or a worktree '
        'of a repository outside it)'
        for g in state['other_git_files']
        if not git_file_holder(state, model, g)
    ]
    return lines or ['Nothing.']


def root_worktree_lines(state):
    """One line for the worktrees of the older workspace itself: their count and the folders they live under."""
    paths = state['root_worktrees']
    if not paths:
        return []
    source = state['source']
    here = [os.path.relpath(p, source) for p in paths if inside(os.path.normpath(p), source)]
    folders = sorted({(os.path.dirname(rel) or '.') + '/' for rel in here})
    shown = ', '.join(code(f) for f in folders[:MAX_ENTRIES]) + (' and others' if len(folders) > MAX_ENTRIES else '')
    gone = len(paths) - len(here)
    line = f'- {len(paths)} worktree(s) of the older workspace itself'
    line += f', under {shown}' if here else ''
    line += ': its own work, not projects'
    return [line + (f'; {gone} of them no longer there' if gone else '')]


def pending_name(where):
    """The file name of the pending-work request of a project, before the date and the suffix."""
    return f'{REQUESTS_TO_DO}/<date>-{where.replace("/", "-")}-pending-work.md'


def plan_steps(model):
    """The steps of apply, in order."""
    steps = [{'kind': 'copy', 'repo': rel, 'dest': where} for rel, where in model['projects']]
    steps += [{'kind': 'work', **item} for item in model['copies']]
    steps += model['branches']
    # The candidates: the new repositories of projects/, then every history into custom/ (git subtree add needs a
    # clean custom/), then the files of each POC and tool with its index row; the commit of custom/ stays last.
    taken = sorted(model['taken'].items(), key=lambda pair: (depth(pair[1][1]), pair[0]))
    for path, (kind, where) in taken:
        if kind == 'project':
            history = model['history'][path]
            steps.append({'kind': 'project', 'path': path, 'dest': where, 'how': history['how'], 'why': history['why']})
    steps += [
        {'kind': 'subtree', 'path': path, 'dest': where, 'take': kind}
        for path, (kind, where) in taken if kind != 'project' and model['history'][path]['how'] == 'subtree'
    ]  # fmt: skip
    steps += [{'kind': 'refs', 'path': path, 'dest': model['taken'][path][1], 'take': model['taken'][path][0],
               **refs} for path, refs in sorted(model.get('refs', {}).items())]  # fmt: skip
    steps += [{'kind': 'work', **item} for item in model.get('custom_copies', [])]
    steps += [
        {'kind': 'files', 'path': path, 'dest': where, 'take': kind, 'why': model['history'][path]['why']}
        for path, (kind, where) in taken if kind != 'project'
    ]  # fmt: skip
    if model['backlog']:
        steps.append({'kind': 'secrets'})
    steps += [{'kind': 'pending', 'dest': where} for where in sorted(model['pending'])]
    steps += [{'kind': 'backlog', 'question': q['id']} for q in model['backlog']]
    steps.append({'kind': 'commit'})
    # Last, the POCs and tools brought go into the repository of their type: made by scripts/custom-repos.sh apply,
    # or, when it exists, committed in its work clone.
    dests = sorted(where for _, (kind, where) in taken if kind != 'project')
    if dests:
        steps.append({'kind': 'repos', 'dests': dests})
    for item in steps:
        item.update(done=False, result='')
    return steps


def cmd_plan(root, path, state):
    """Writes the plan and records its steps."""
    stem = os.path.basename(path)[: -len('.json')]
    model = plan_model(root, state, os.path.join(root, 'tmp', f'import-{stem}-scan'))
    state['steps'] = plan_steps(model)
    state['pending_sources'] = model['pending']
    state['work'], state['left_worktrees'] = model['copies'] + model['custom_copies'], model['left_worktrees']
    state['places'] = model['places']
    state['plan_routes'] = model['routes']
    state['plan_key'] = answers_key(state)
    plan = path[: -len('.json')] + '.md'
    with open(plan, 'w', encoding='utf-8') as handle:
        handle.write(render_plan(root, state, path, model))
    state['plan'] = rel_to(root, plan)
    save(path, state)
    print(f'plan: {rel_to(root, plan)}')
    print(
        f'{len(model["projects"])} project(s) to copy, {len(model["copies"])} worktree(s) and work clone(s) to copy, '
        f'{len(model["branches"])} branch(es) of worktrees and work clones, {len(model["taken"])} candidate(s) taken, '
        f'{len(model["pending"])} pending-work request(s) at most, '
        f'{len(model["backlog"])} backlog request(s), {len(model["dropped"])} item(s) dropped, '
        f'{len(model["links"]["retarget"])} link(s) pointed at their copy, {len(model["link_questions"])} place(s) '
        'links name outside this workspace (L-n)'
    )
    waiting = [q['id'] for q in model['link_questions'] if q['status'] == 'open']
    if waiting:
        print(f'links to answer before apply: {", ".join(waiting)} (questions --json; each names its recommendation)')
    print('next: show the plan to the person; once confirmed, apply --yes')


def cmd_status(root, path, state):
    """Prints where the import is."""
    print(f'state: {rel_to(root, path)} (source: {state["source"]})')
    print(summary(state))
    questions = state['questions']
    open_ = [q['id'] for q in questions if q['status'] == 'open']
    answered = sum(q['status'] == 'answered' for q in questions)
    print(f'questions: {len(open_)} open' + (f' ({", ".join(open_)})' if open_ else '') + f', {answered} answered')
    if any(q['kind'] == 'C' for q in questions):
        current = current_round(state)
        print('rounds: ' + (f'the round of {ROUND_NAMES[current]} is open' if current else 'closed'))
    role = resolve(state, root)[0]
    print(f'projects: {list(role.values()).count("project")} import, {list(role.values()).count("skip")} skip')
    if not state['steps']:
        print('plan: not written' + ('' if open_ else '; next: plan'))
        return
    stale = state['plan_key'] != answers_key(state)
    print(f'plan: {state.get("plan")}' + (' (stale: the answers changed; run plan)' if stale else ''))
    done = sum(s['done'] for s in state['steps'])
    print(f'apply: {done} of {len(state["steps"])} steps done')
    left = next((s for s in state['steps'] if not s['done']), None)
    if left:
        print(f'next step: {describe(left)}' + (f' (failed: {left["error"]})' if left.get('error') else ''))


def describe(item):
    """One line naming a step."""
    kind = item['kind']
    if kind == 'copy':
        return f'copy {item["repo"]} into projects/{item["dest"]}'
    if kind == 'work':
        return f'copy the {item["what"]} {item["source"]} to {item["at"]}'
    if kind == 'branch':
        return f'branch {item["branch"]} of projects/{item["dest"]}, from {item["ref"]} of {item["source"]}'
    if kind == 'pending':
        return f'the pending-work request of {item["dest"]}'
    if kind == 'backlog':
        return f'the request of the backlog item {item["question"]}'
    if kind == 'project':
        return f'the new repository {item["dest"]} of {item["path"]}'
    if kind == 'subtree':
        return f'the history of {item["path"]} into {item["dest"]}'
    if kind == 'refs':
        return f'the refs of {item["path"]} into custom/, its git folder to {item["at"]}'
    if kind == 'files':
        return f'the files of {item["path"]} into {item["dest"]}'
    if kind == 'repos':
        return f'the POCs and tools in the repositories of their types: {", ".join(item["dests"])}'
    return {'secrets': 'the secret scan of the backlog items kept', 'commit': 'the commit of custom/'}[kind]


# apply


def cmd_apply(root, path, state, yes):
    """Runs the steps not done yet, in order, recording each; stops at the first failure."""
    if not yes:
        raise Refused('apply runs only with --yes, once the person confirmed the plan')
    if open_questions(state):
        raise Refused('questions are open: ' + ', '.join(q['id'] for q in open_questions(state)))
    if not state['steps'] or state['plan_key'] != answers_key(state) or 'places' not in state:
        raise Refused('no plan for the current answers: run plan, show it to the person, then apply --yes')
    if not os.path.isdir(state['source']):
        raise Refused(f'the source is gone: {state["source"]}')
    # A type whose repository was made, or removed, since the plan: the plan said another place; it is written again.
    homes, planned = state.get('homes', {}), state.get('plan_routes', {})
    left = {HOMES[s['take']].split('/')[1] for s in state['steps'] if s['kind'] == 'files' and not s['done']}
    for kind in sorted(left):
        now = 'clone' if type_repo(root, kind) else 'custom'
        if kind in planned and kind not in homes and planned[kind] != now:
            raise Refused(
                f'the plan is out of date: custom/{kind} '
                + ('is a repository now' if now == 'clone' else 'is no repository now')
                + ', so its POCs or tools would go elsewhere than the plan says: run plan, show it '
                'to the person, then apply --yes'
            )
    runner = Apply(root, path, state)
    try:
        for item in state['steps']:
            if item['done']:
                continue
            try:
                item['result'] = runner.run(item)
            except StepFailed as error:
                item['error'] = str(error)
                save(path, state)
                done = sum(s['done'] for s in state['steps'])
                print(f'failed: {describe(item)}: {error}', file=sys.stderr)
                print(f'{done} of {len(state["steps"])} steps done; apply --yes again resumes from this step')
                return 1
            item.update(done=True, error=None)
            save(path, state)
            print(f'done: {describe(item)}' + (f': {item["result"]}' if item['result'] else ''))
    finally:
        runner.close()
    clones = [h for h in state.get('homes', {}).values() if h.get('route') == 'clone']
    pushed = '; only the work branch of each work clone is pushed by its hooks' if clones else '; nothing was pushed'
    print(f'import applied: {len(state["steps"])} steps{pushed}')
    for kind, home in sorted(state.get('homes', {}).items()):
        if home.get('route') == 'clone':
            print(
                f'merge: the POCs and tools of custom/{kind} enter its developer by /merge of the work {home["work"]}'
            )
    for where, name, url in local_remotes(state):
        print(f'a remote that is a local path, kept as it is: {where}: {name} {url}')
    return 0


def local_remotes(state):
    """[(where, remote, url)] of the repositories copied into this workspace (projects, work clones, the git folders
    of POCs and tools, the repositories inside a folder taken) whose remote is a local path: kept as they are, named
    in the summary of apply (a fetch there reads that path)."""
    places, found = state.get('places') or {}, []
    for repo in state['repos']:
        path = os.path.join(state['source'], repo['path'])
        where = place_of(places, path)
        if not where or where[1] is None:
            continue
        at = os.path.normpath(os.path.join(where[1], os.path.relpath(path, where[0])))
        if at == os.path.normpath(where[1]) and where[1].startswith('custom/'):
            at = places.get(os.path.join(path, '.git'), at)
        for name, url in sorted((repo.get('remotes') or {}).items()):
            if url_key(url, path).startswith('local:'):
                found.append((at, name, url))
    return found


def exclude_line(rel):
    """The line of a .git/info/exclude that matches one path only, from the repository's root: its special characters
    escaped, a folder with its trailing /."""
    folder = rel.endswith('/')
    body = re.sub(r'([\\*?\[])', r'\\\1', rel.rstrip('/'))
    if body.endswith(' '):
        body = body[:-1] + '\\ '
    return '/' + body + ('/' if folder else '')


def write_exclude(git_dir, header, paths):
    """Appends the paths, one exact line each, under a comment line, to the info/exclude of a git folder; a line
    already there is not added again. Returns the number of lines added."""
    path = os.path.join(git_dir, 'info', 'exclude')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    have = set()
    if os.path.isfile(path):
        with open(path, encoding='utf-8', errors='replace') as handle:
            have = set(handle.read().splitlines())
    lines = [line for line in dict.fromkeys(exclude_line(p) for p in paths) if line not in have]
    if lines:
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write(f'\n# {header}\n' + '\n'.join(lines) + '\n')
    return len(lines)


def outside(path, root):
    """True when a path (made absolute from where it is read) resolves outside a folder (root: a real path)."""
    return not inside(os.path.realpath(path), root)


def uncontained(root, dest, git_dir=None, accepted=frozenset()):
    """[(path, why)] of what a copy under root (this workspace) could still run of the older workspace or reach
    outside root: in its git folders (its .git folders, a .git link into this workspace, its bare repositories and
    their submodules' git folders; git_dir: a bare git folder, the copy itself) an active hooks folder, a setting that
    runs a command, a core.worktree, a commondir or a worktree entry outside root, an alternates, a link that resolves
    outside root; a .git file whose gitdir exists outside root, a .git link that resolves there; and anywhere in the
    copy a link that names a place outside root, but those the person answered keep (accepted: their paths). Only
    names are read, and the configuration files as files (git config --file); nothing of them is shown."""
    root = os.path.realpath(root)
    found, files = [], []
    # The copy itself may be a git folder: a bare one given, or one brought for a .git link (bare_git).
    folders = [git_dir] if git_dir else [dest] if bare_git(dest) else []
    for top, dirs, names in os.walk(dest) if not git_dir else []:
        for name in sorted(dirs + names):
            full = os.path.join(top, name)
            if not os.path.islink(full):
                continue
            if name == '.git':
                if outside(full, root):
                    found.append((full, 'a .git link that resolves outside this workspace'))
                elif os.path.isdir(full):
                    folders.append(os.path.realpath(full))
            elif outside(full, root) and full not in accepted:
                found.append((full, 'a link that names a place outside this workspace, not answered (L-n)'))
        path = os.path.join(top, '.git')
        if '.git' in dirs and not os.path.islink(path):
            folders.append(path)
        elif '.git' in names and not os.path.islink(path):
            files.append(path)
        bare = [d for d in dirs if bare_git(os.path.join(top, d))]
        folders += [os.path.join(top, d) for d in bare]
        dirs[:] = [d for d in dirs if d != '.git' and d not in bare and not os.path.islink(os.path.join(top, d))]
    for path in files:
        text = read_text(path) or ''
        target = os.path.join(os.path.dirname(path), text[len('gitdir:') :].strip())
        if text.startswith('gitdir:') and os.path.exists(target) and outside(target, root):
            found.append((path, 'a gitdir outside this workspace'))
    for folder in folders:
        for top, dirs, names in os.walk(folder):
            for name in dirs + names:
                if os.path.islink(os.path.join(top, name)) and outside(os.path.join(top, name), root):
                    found.append((os.path.join(top, name), 'a link that resolves outside this workspace'))
        for _, path in git_dirs(folder):
            found += uncontained_git_dir(path, root)
    return found


def uncontained_git_dir(path, root):
    """[(path, why)] of one git folder (uncontained): its hooks, settings, core.worktree, alternates, commondir and
    worktree entries."""
    found = []
    if os.path.islink(os.path.join(path, 'hooks')) or hook_names(path):
        found.append((os.path.join(path, 'hooks'), 'an active hooks folder'))
    for config in config_files(path):
        if command_settings(config):
            found.append((config, 'a setting that runs a command'))
        worktree = run(['git', 'config', '--file', config, '--get-all', 'core.worktree']).stdout.splitlines()
        if any(outside(os.path.join(path, value), root) for value in worktree if value):
            found.append((config, 'a core.worktree outside this workspace'))
    if os.path.lexists(os.path.join(path, 'objects', 'info', 'alternates')):
        found.append((os.path.join(path, 'objects', 'info', 'alternates'), 'an alternates'))
    common = (read_text(os.path.join(path, 'commondir')) or '').strip()
    if common and outside(os.path.join(path, common), root):
        found.append((os.path.join(path, 'commondir'), 'a commondir outside this workspace'))
    base = os.path.join(path, 'worktrees')
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        pointer = (read_text(os.path.join(base, name, 'gitdir')) or '').strip()
        pointer = os.path.join(base, name, pointer) if pointer else ''
        if pointer and os.path.exists(pointer) and outside(pointer, root):
            found.append((os.path.join(base, name, 'gitdir'), 'a worktree entry outside this workspace'))
    return found


def blank_facts():
    """What a copy disabled, contained or pointed elsewhere, nothing yet: {hooks, settings, objects, worktrees,
    gitdirs, excluded, tracked, relinked, brought, kept, removed}."""
    return {'hooks': [], 'settings': [], 'objects': None, 'worktrees': [], 'gitdirs': [], 'excluded': [],
            'tracked': [], 'relinked': [], 'brought': [], 'kept': [], 'removed': []}  # fmt: skip


LINK_FACTS = ('relinked', 'brought', 'kept', 'removed')


def merge_facts(facts, more):
    """Adds the facts of another pass over a copy (blank_facts) to facts: lists extended, objects joined."""
    for key, value in more.items():
        if key == 'objects':
            facts['objects'] = '; '.join(filter(None, [facts.get('objects'), value]))
        elif isinstance(value, list):
            facts.setdefault(key, []).extend(value)
        else:
            facts[key] = value
    return facts


def hardening(made, facts):
    """What the copy of a candidate's folder changed so that nothing of the older workspace runs or is reached from it
    (hooks and settings disabled, .git files contained, alternates resolved, untracked secret files of a repository
    inside it excluded) and what it did with its links (pointed at their copy, at what was brought, kept, removed),
    for the section Applied of the plan and its pending-work request: {kind: [names]}, the empty kinds left out."""
    kinds = ('hooks', 'settings', 'gitdirs', 'excluded', 'tracked', *LINK_FACTS)
    found = {kind: facts.get(kind) or [] for kind in kinds}
    found['objects'] = [facts['objects']] if facts.get('objects') else []
    return {kind: names for kind, names in found.items() if names}


def hardening_text(hardened):
    """The hardening of a copy (hardening) in a few words, for the plan and a pending-work request."""
    labels = {
        'hooks': f'hooks moved to the hooks{DISABLED}/ of their git folder',
        'settings': f'settings that run a command moved to <config>{DISABLED}',
        'gitdirs': '.git files contained',
        'objects': 'alternates',
        'excluded': 'untracked .env, key or credential files of a repository inside it, listed in its '
        '.git/info/exclude',
        'tracked': '.env, key or credential files a repository inside it already tracked in the source, still tracked '
        'there as they were (the import commits none)',
        'relinked': 'links pointed at their copy in this workspace',
        'brought': f'links pointed at what they named, brought into {LINKS_HOME}/',
        'kept': 'links kept as they are, naming a place outside this workspace (answered keep)',
        'removed': 'links left out of the copy (answered remove)',
    }
    said = []
    for kind, label in labels.items():
        names = hardened.get(kind) or []
        if names:
            more = f' and {len(names) - MAX_ENTRIES} more' if len(names) > MAX_ENTRIES else ''
            shown = [code(n) for n in names[:MAX_ENTRIES]]
            if kind == 'objects':
                shown = names[:MAX_ENTRIES]
            elif kind in ('gitdirs', 'brought'):
                # A path, then what was done with it: only the path is code.
                shown = [code(n.split(': ', 1)[0]) + ': ' + n.split(': ', 1)[-1] if ': ' in n else n for n in
                         names[:MAX_ENTRIES]]  # fmt: skip
            said.append(f'{label}: {", ".join(shown)}{more}')
    return '; '.join(said)


def findings_text(findings, limit=MAX_ENTRIES):
    """The findings of a history in a few words: each file, commit and rule (never a value)."""
    shown = [f'{code(f["file"])} at {code(f["commit"])} ({f["rule"]})' for f in findings[:limit]]
    more = len(findings) - limit
    return ', '.join(shown) + (f' and {more} more' if more > 0 else '')


def applied_line(source, rel, done):
    """The line of the section Applied of the plan for one candidate: where it went, how its history came, its files:
    the copy, what was committed and what stays uncommitted."""
    how, count = done.get('history'), commits_text(done.get('commits'))
    findings = done.get('findings') or []
    commit = (
        f'the commit of the work clone of {code(HOMES[done["kind"]])}'
        if done.get('route') == 'clone'
        else "the import's commit of custom/"
    )
    if how == 'split':
        beyond = ', then one commit with what its files have beyond it' if done.get('committed') else (
            '; its files are that history: no commit more')  # fmt: skip
        history = f"{count} split from the older workspace's repository{beyond}"
        if findings:
            history += (
                f'; gitleaks found {len(findings)} finding(s) in that history, kept whole and named in its '
                f'pending-work request: {findings_text(findings, 5)}'
            )
    elif how == 'subtree':
        history = f'{count} of its HEAD added under that folder of the repository it went into (git subtree add)'
    elif how == 'ref':
        history = (
            f'{count} of its HEAD on the local ref {code(done.get("ref", ""))} of custom/, not on its branches: '
            f'gitleaks found {len(findings)} finding(s) in it ({findings_text(findings, 5)}); no branch push carries '
            f'that ref; its files came in {commit}'
        )
    elif how == 'commit':
        made = 'one commit "import from the older workspace"' if done.get('committed') else 'no commit, no file'
        history = f'{made}, with no history: {done.get("why")}'
    else:
        history = f'its files, in {commit}, with no history: {done.get("why")}'
    if 'refs' in done:
        failed = done.get('refs_failed') or []
        history += (
            f'; every other ref of its repository: {done["refs"]} on local refs under {code(done["ns"] + "/")} of '
            f'custom/, which no branch push carries'
            + (
                f' ({len(failed)} not fetched for a missing object: {", ".join(code(f) for f in failed[:5])})'
                if failed
                else ''
            )
            + f'; its git folder copied whole to {code(done["refs_at"])}'
        )
    for at, clone in sorted((done.get('clones') or {}).items()):
        fetched = ', '.join(code(r) for r in clone['refs']) or 'none'
        history += (
            f'; its work clone {code(clone["source"])} copied whole to {code(at)}, its branches not in its repository '
            f'({fetched}) on local refs under {code(clone["ns"] + "/")} of custom/'
            + (f', {len(clone["failed"])} not fetched for a missing object' if clone['failed'] else '')
        )
    if done.get('hardened'):
        hardened = hardening_text(done['hardened'])
        history += f'; not as in the source, so that nothing of the older workspace runs: {hardened}'
    line = f'- {code(os.path.join(source, rel))} to {code(done.get("dest", ""))}: {history}'
    if 'files' in done:
        line += f'; the folder copied whole; {done["files"]} file(s) committed'
        left = left_text(done.get('left') or {})
        where = done.get('exclude') or 'its .git/info/exclude'
        line += (
            f'; not committed, kept as they are in the working tree and listed in {code(where)}: {left}' if left else ''
        )
    local = done.get('local') or {}
    if local.get('copied'):
        line += (
            f'; those local files also copied to {code(done.get("dest", ""))} of the checkout, listed in its exclude'
        )
    if local.get('existing'):
        line += f'; not copied there over a path that exists: {", ".join(code(p) for p in local["existing"][:5])}'
    return line


class Apply:
    """Runs the steps of apply in a workspace."""

    def __init__(self, root, path, state):
        """Keeps the workspace root, the state and its path."""
        self.root, self.path, self.state = root, path, state
        self.repos = {r['path']: r for r in state['repos']}
        # (temporary repository, why not) of the older workspace's own repository, fetched once a run for its splits.
        self.root_history = None

    def run(self, item):
        """Runs one step; returns its result line, or raises StepFailed (a file the step could not write included)."""
        try:
            result = getattr(self, 'step_' + item['kind'])(item)
        except OSError as error:
            raise StepFailed(f'{error.strerror or error}: {scrub(str(error.filename or ""))}') from error
        if item['kind'] in ('project', 'subtree', 'refs', 'files'):
            self.applied()
        return result

    def close(self):
        """Removes the temporary folders of this run under tmp/: the history of the older workspace's repository."""
        remove_tree(self.temp('history', fresh=False))

    def temp(self, name, fresh=True):
        """A folder of this import under tmp/ of the workspace, tmp/import-<state>-<name>: emptied and made when
        fresh."""
        stem = os.path.basename(self.path)[: -len('.json')]
        path = os.path.join(self.root, 'tmp', f'import-{stem}-{name}')
        if fresh:
            remove_tree(path)
            os.makedirs(path)
        return path

    def git_ok(self, path, *args, stdin=None):
        """The output of a git command in a repository this import writes (never the older workspace); StepFailed
        when it fails."""
        result = run(['git', '-C', path, *args], stdin=stdin)
        if result.returncode != 0:
            last = ((result.stdout + result.stderr).strip().splitlines() or [f'exit {result.returncode}'])[-1]
            raise StepFailed(f'git {args[0]} failed in {rel_to(self.root, path)}: {scrub(last)}')
        return result.stdout

    def paths_of(self, repo, *args):
        """The NUL-separated paths a git listing of a repository of this workspace prints."""
        return [p for p in self.git_ok(repo, *args).split('\0') if p]

    def candidate(self, item):
        """The candidate of a step, as candidates() gives it."""
        return next(c for c in candidates(self.state) if c['path'] == item['path'])

    def record(self, rel, **facts):
        """Records what apply did with a candidate, for the section Applied of the plan."""
        self.state.setdefault('brought', {}).setdefault(rel, {}).update(facts)

    def home(self, take, name):
        """Where a POC or a tool (take: poc or tool) of this import goes: (repo, prefix, dest, route). The route of its
        type is chosen at its first use and kept in state['homes']: custom when custom/<type> is no repository yet
        (repo: custom/, None when it is no git repository; prefix <type>/<name>; scripts/custom-repos.sh apply makes
        the repository of the type after the import's commit), clone when it is one (repo: the work clone of it that
        open_clone gives; prefix <name>; the items enter its developer by the person's /merge of that work)."""
        kind = HOMES[take].split('/')[1]
        homes = self.state.setdefault('homes', {})
        if kind not in homes:
            homes[kind] = {'route': 'clone' if type_repo(self.root, kind) else 'custom'}
            save(self.path, self.state)
        if homes[kind]['route'] == 'custom':
            return custom_repo(self.root), f'{kind}/{name}', os.path.join(self.root, 'custom', kind, name), 'custom'
        clone = self.open_clone(kind)
        return clone, name, os.path.join(clone, name), 'clone'

    def open_clone(self, kind):
        """The work clone of the repository of a type (kind: pocs or tools) that this import brings its items into:
        .work/clones/<work>/custom--<kind> on its branch, both named by free_work (feat/import-<slug>, then -2, -3...;
        slug: the older workspace's folder name) and recorded in state['homes'] before scripts/aiwp-cmds.sh open runs
        (open <branch> custom/<kind> --work <work>: its hooks, its first push); a clone whose record
        (scripts/aiwp-cmds.sh record, read with --dry-run: nothing written) names that branch is reused as it is; a
        resumed apply reuses exactly what is recorded, opening it again with --resume when a run stopped before open
        ended. StepFailed when open refuses, with its error line."""
        home = self.state['homes'][kind]
        resume = 'work' in home
        if not resume:
            home.update(self.free_work(kind))
            save(self.path, self.state)
        clone = os.path.join(self.root, '.work', 'clones', home['work'], f'custom--{kind}')
        if os.path.isdir(clone):
            spec = f'{home["work"]}/custom--{kind}'
            said = run(['bash', 'scripts/aiwp-cmds.sh', '--dry-run', 'record', spec], cwd=self.root)
            recorded = [line[len('branch=') :] for line in said.stdout.splitlines() if line.startswith('branch=')]
            if said.returncode == 0 and recorded[:1] == [home['branch']]:
                return clone
        argv = ['bash', 'scripts/aiwp-cmds.sh', 'open', home['branch'], f'custom/{kind}', '--work', home['work']]
        opened = run(argv + (['--resume'] if resume else []), cwd=self.root)
        if opened.returncode != 0 or not os.path.isdir(clone):
            said = (opened.stderr + '\n' + opened.stdout).strip().splitlines()
            errors = [line for line in said if line.startswith('error:')]
            last = (errors or opened.stderr.strip().splitlines() or said or [f'exit {opened.returncode}'])[-1]
            raise StepFailed(f'the work clone of custom/{kind} could not be opened: {scrub(last)}')
        return clone

    def free_work(self, kind):
        """{work, branch} of a new work clone of the repository of a type: <yyyy-mm-dd>-import-<slug> and
        feat/import-<slug>, then -2, -3... until the branch is in neither the refs of the repository of the type nor
        its remote, and no folder of .work/clones/ holds that clone; the work folder of the other type of this import
        is shared. Another import's branch or clone is never reused."""
        slug = kebab(os.path.basename(os.path.normpath(self.state['source'])))
        typed = os.path.join(self.root, 'custom', kind)
        ours = {h.get('work') for k, h in self.state.get('homes', {}).items() if k != kind}
        remote = run(['git', '-C', typed, 'remote', 'get-url', 'origin']).returncode == 0
        number = 1
        while True:
            name = slug if number == 1 else f'{slug}-{number}'
            work, branch = f'{today()}-import-{name}', f'feat/import-{name}'
            folder = os.path.join(self.root, '.work', 'clones', work)
            clone = os.path.join(folder, f'custom--{kind}')
            taken = (os.path.lexists(folder) and work not in ours) or os.path.lexists(clone)
            for ref in (f'refs/heads/{branch}', f'refs/remotes/origin/{branch}'):
                taken = taken or run(['git', '-C', typed, 'show-ref', '--verify', '-q', ref]).returncode == 0
            if not taken and remote:
                listed = run(['git', '-C', typed, 'ls-remote', '--exit-code', 'origin', f'refs/heads/{branch}'])
                if listed.returncode not in (0, 2):
                    raise StepFailed(f'the remote of custom/{kind} could not be read to choose a free branch name')
                taken = listed.returncode == 0
            if not taken:
                return {'work': work, 'branch': branch}
            number += 1

    def checkout_free(self, take, name, where):
        """In the clone route: StepFailed when custom/<type>/<name> exists in the checkout of the repository of its
        type and this import did not put it there (keep_local records each folder it makes): the later /merge would
        meet it. where: the destination named in the message."""
        rel = f'{HOMES[take]}/{name}'
        if os.path.lexists(os.path.join(self.root, rel)) and rel not in self.state.get('local_dirs', []):
            raise StepFailed(
                f'{rel} exists in the checkout of {HOMES[take]}: it was made after the plan, and the merge of {where} '
                'would meet it; move it away (or answer the candidate again with another --name, then plan), then '
                'apply --yes again'
            )

    def inner(self, rel):
        """What a folder of the older workspace (rel) holds that is copied on its own, or that the person left out,
        relative to it: the repositories inside it (but one git could not read: it comes with the folder) and the
        worktrees inside it of a repository of the folder."""
        base = os.path.join(self.state['source'], rel) if rel != '.' else self.state['source']
        found = set()
        for repo in self.state['repos']:
            if repo['path'].startswith(rel + '/') and repo.get('kind') != 'unreadable':
                found.add(repo['path'][len(rel) + 1 :])
        for worktree in self.state['worktrees']:
            inner = os.path.relpath(os.path.normpath(worktree['path']), base)
            if inner != '.' and not inner.startswith('..') and worktree['main'] != '.':
                found.add(inner)
        return found

    def fetch_head(self, work, source, label):
        """(a temporary repository under work with the HEAD of a repository of the older workspace as
        refs/heads/import, None), or (None, why) when its objects are not whole or it cannot be fetched. The source is
        only read, with no optional lock and none of its fsmonitor; nothing of it runs."""
        if git(source, 'rev-parse', '-q', '--verify', 'HEAD^{commit}') is None:
            return None, HEAD_MISSING.format(label=label)
        if git(source, 'rev-list', '--objects', '--quiet', 'HEAD') is None:
            return None, f'{label} misses an object of its history (a missing object)'
        path = os.path.join(work, 'history')
        self.git_ok(work, 'init', '-q', 'history')
        fetched = run(
            ['git', '--no-optional-locks', *GIT_SAFE, '-C', path, 'fetch', '-q', '--no-tags', source,
             'HEAD:refs/heads/import']
        )  # fmt: skip
        if fetched.returncode != 0:
            last = (fetched.stderr.strip().splitlines() or [f'exit {fetched.returncode}'])[-1]
            return None, f'the HEAD of {label} could not be fetched: {scrub(last)}'
        return path, None

    def history_findings(self, repo, ref):
        """[{file, commit, rule}] of the history of a ref of a temporary repository under tmp/: each file it ever held
        that is never committed (a .env, a key, a credential file: by name, the oldest commit that has it), then what
        gitleaks finds in its commits. Never a value. StepFailed when gitleaks cannot run."""
        names = run(['git', '-C', repo, '-c', 'core.quotePath=false', 'log', '-z', '-m', '--no-renames',
                     '--diff-filter=AMR', '--format=%x01%H', '--name-only', ref])  # fmt: skip
        if names.returncode != 0:
            raise StepFailed(f'the history of {rel_to(self.root, repo)} could not be read')
        found, commit = {}, ''
        for entry in names.stdout.split('\0'):
            for part in entry.split('\n'):
                if part.startswith('\x01'):
                    commit = part[1:13]
                elif part and unsafe_name(part.rsplit('/', 1)[-1]):
                    rule = (
                        'a .env file' if unsafe_kind(part.rsplit('/', 1)[-1]) == 'env' else 'a key or credential file'
                    )
                    found[part] = {'file': scrub(part), 'commit': commit, 'rule': rule}
        head = self.git_ok(repo, 'rev-parse', '--verify', ref).strip()
        return sorted(found.values(), key=lambda f: f['file']) + gitleaks(self.root, 'git', repo, log_opts=head)

    def split(self, rel):
        """((temporary repository, ref), commits, findings, None) of the history of a folder split from the older
        workspace's repository (git subtree split, in a temporary clone under tmp/, never in the source), or (None,
        None, [], why). A history with findings comes whole: they are named, never a reason to leave it."""
        if self.root_history is None:
            self.root_history = self.fetch_head(
                self.temp('history'), self.state['source'], "the older workspace's repository"
            )
        repo, why = self.root_history
        if not repo:
            return None, None, [], why
        # git subtree split wants the folder in the work tree: an empty one, nothing of the source checked out.
        os.makedirs(os.path.join(repo, rel), exist_ok=True)
        split = run(['git', '-C', repo, 'subtree', 'split', '--prefix', rel, 'refs/heads/import'])
        sha = (split.stdout.strip().splitlines() or [''])[-1].strip()
        if split.returncode != 0 or not SHA.fullmatch(sha):
            text = split.stdout + split.stderr
            if 'not a git command' in text:
                return None, None, [], 'git subtree is not available on this machine'
            last = (text.strip().splitlines() or [f'exit {split.returncode}'])[-1]
            return None, None, [], f'git subtree split gave no history of it: {scrub(last)}'
        count = int(self.git_ok(repo, 'rev-list', '--count', sha).strip())
        ref = 'refs/split/' + hashlib.sha256(rel.encode()).hexdigest()[:16]
        self.git_ok(repo, 'update-ref', ref, sha)
        return (repo, ref), count, self.history_findings(repo, ref), None

    def chosen(self, candidate, base, work):
        """The files of a candidate (BR-8) judged again over its copy at base, right before they are committed:
        {files, left, flagged, unread, commit}: commit the files but those gitleaks flags and those not copied."""
        selection = select_files(self.state, candidate)
        flagged, unread = scan_files(self.root, work, {'c': (base, selection['files'])})
        selection['flagged'], selection['unread'] = flagged.get('c', {}), unread.get('c', [])
        selection['left'] = left_with(selection)
        out = set(selection['flagged']) | set(selection['unread'])
        selection['commit'] = [f for f in selection['files'] if f not in out]
        return selection

    def add_paths(self, repo, paths):
        """Stages exactly the paths given (a file of the selection, or one its history has and the copy has not),
        read literally, ignored or not."""
        if paths:
            self.git_ok(repo, '--literal-pathspecs', 'add', '-A', '-f', '--pathspec-from-file=-', '--pathspec-file-nul',
                        stdin='\0'.join(paths) + '\0')  # fmt: skip

    def gone(self, repo, prefix, kept):
        """The tracked files of a repository (under prefix) its working tree no longer has, but those the copy could
        not read (kept): their deletion is committed."""
        listed = self.paths_of(repo, '--literal-pathspecs', 'ls-files', '-z', '-d', '--', prefix or '.')
        return (
            [p for p in listed if p[len(prefix) + 1 :] not in kept] if prefix else [p for p in listed if p not in kept]
        )

    def exclude_rest(self, repo, prefix, dest):
        """Lists, by path, in the repository's .git/info/exclude, what is untracked in its working tree (under prefix):
        what the import copied and did not commit. Returns the path of that file, relative to the workspace."""
        git_dir = self.git_ok(repo, 'rev-parse', '--absolute-git-dir').strip()
        rest = self.paths_of(repo, '--literal-pathspecs', 'ls-files', '-z', '-o', '--directory', '--', prefix or '.')
        header = f'workspace-import: {dest}, copied from an older workspace and not committed (local files)'
        self.writable(os.path.join(git_dir, 'info', 'exclude'))
        write_exclude(git_dir, header, rest)
        return rel_to(self.root, os.path.join(git_dir, 'info', 'exclude'))

    def step_project(self, item):
        """A candidate taken as a project: its folder copied whole, as it is, to projects/<name>, a new local
        repository, branch main, no remote. Its history is split from the older workspace's repository when it tracks
        the folder and its objects are whole (whole, findings or not), then one commit adds the files of the selection
        it has beyond it; else one commit with them. What is not committed stays, listed in its .git/info/exclude."""
        dest = os.path.join(self.root, item['dest'])
        if os.path.lexists(dest):
            raise StepFailed(
                f'{item["dest"]} exists already: a stopped apply left it (remove it, then apply --yes again), or it '
                'was made after the plan'
            )
        candidate = self.candidate(item)
        folder = candidate_folder(self.state, candidate)
        work = self.temp('candidate')
        try:
            # What the person chose comes whole: the repositories and worktrees inside it with it.
            made = copy_tree(folder, dest)
            if os.path.lexists(os.path.join(dest, '.git')):
                raise StepFailed(f'{item["dest"]}: its copy has a .git of its own, which a new repository would use')
            hardened = self.relink(dest, folder, blank_facts())
            self.contain(dest, folder, hardened)
            self.contained(dest)
            chosen = self.chosen(candidate, dest, work)
            history, count, findings, why = None, None, [], item['why']
            if item['how'] == 'split':
                history, count, findings, why = self.split(item['path'])
            kept = set(made['unread']) | set(chosen['unread'])
            committed = self.new_repository(dest, history, chosen['commit'], kept, item, why)
            exclude = self.exclude_rest(dest, '', item['dest'])
        except BaseException:
            remove_tree(dest)
            raise
        finally:
            remove_tree(work)
        self.record(
            item['path'], dest=item['dest'], kind='project', history='split' if history else 'commit', commits=count,
            why=why, committed=committed, files=len(chosen['commit']), left=self.left_after(chosen, made),
            findings=findings, exclude=exclude, modified=self.modified(dest, ''), hardened=hardening(made, hardened),
        )  # fmt: skip
        found = f'; {len(findings)} finding(s) in its history, named in its pending-work request' if findings else ''
        if history:
            beyond = ', and one commit beyond them' if committed else ''
            return f'{item["dest"]}: copied whole; {count} commit(s) split{beyond}{found}'
        return f'{item["dest"]}: copied whole; ' + ('one commit' if committed else 'no file to commit') + f' ({why})'

    def left_after(self, chosen, made):
        """What a candidate's files leave uncommitted once copied: the kinds of the selection, and the entries the copy
        could not read or make (named; they are only in the source)."""
        unread = sorted(set(made['unread']) | set(chosen['unread']))
        left = {}
        for kind, entry in chosen['left'].items():
            # An entry the copy could not read is only in the source: named once, as such, never as kept here.
            names = [n for n in entry.get('names', []) if n not in unread]
            count = entry['count'] - (len(entry.get('names', [])) - len(names))
            if count > 0:
                left[kind] = {**entry, 'count': count, 'names': names}
        if unread:
            left['unread'] = {'count': len(unread), 'names': unread}
        special = sorted(set(made['special']) | set((left.get('special') or {}).get('names', [])))
        if special:
            left['special'] = {'count': len(special), 'names': special}
        return left

    def modified(self, repo, prefix):
        """The tracked files a copy holds changed and uncommitted (a file gitleaks flags, or one of a build folder,
        newer than its history), by path."""
        listed = self.paths_of(repo, '--literal-pathspecs', 'diff', '--name-only', '-z', '--', prefix or '.')
        return [scrub(p) for p in listed]

    def new_repository(self, dest, history, files, kept, item, why):
        """Makes the repository of a project over its copy: git init, branch main, no remote; the split history
        fetched as main, its index read with the working tree left as it is; the files of the selection and the
        deletions since committed when they differ. True when it committed."""
        self.git_ok(os.path.dirname(dest), 'init', '-q', os.path.basename(dest))
        self.git_ok(dest, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        if history:
            repo, ref = history
            self.git_ok(dest, 'fetch', '-q', '--no-tags', '--update-head-ok', repo, f'{ref}:refs/heads/main')
            self.git_ok(dest, 'reset', '-q')
        self.add_paths(dest, files + (self.gone(dest, '', kept) if history else []))
        if run(['git', '-C', dest, 'diff', '--cached', '--quiet']).returncode == 0:
            return False
        if history:
            message = (
                'chore(import): the files of the older workspace beyond its history\n\n'
                f'- What {item["path"]} has in the older workspace beyond its last commit there: files changed, new or '
                'deleted since (scripts/workspace-import.py).\n\n'
            )
        else:
            message = (
                'chore(import): import from the older workspace\n\n'
                f'- The files of {item["path"]} in the older workspace, with no history: {why} '
                '(scripts/workspace-import.py).\n\n'
            )
        self.git_ok(dest, 'commit', '-q', '--no-verify', '-F', '-', stdin=message + MARK + '\n')
        return True

    def step_subtree(self, item):
        """The history of a repository taken as a POC or a tool into the repository it goes to (Apply.home: the custom
        layer's repository under <type>/<name>, or the work clone of the repository of its type under <name>) by git
        subtree add from a temporary clone under tmp/, when its objects are whole; with findings (a file never
        committed, or a secret gitleaks finds) it goes to the local ref refs/imports/<kind>/<name>/HEAD of custom/
        instead, which no branch push carries, and its files come in the import's commit. No .git is brought."""
        name = os.path.basename(item['dest'])
        target, prefix, dest, route = self.home(item['take'], name)
        kind = HOMES[item['take']].split('/')[1]
        custom = custom_repo(self.root)
        subject = f'chore({kind}): import {name} with its history'
        base = {'dest': item['dest'], 'kind': item['take'], 'route': route}
        if route == 'clone':
            self.checkout_free(item['take'], name, f'{rel_to(self.root, target)}')
        if target is None:
            why = 'custom/ is no git repository, so no history can enter it'
            self.record(item['path'], history='files', why=why, **base)
            return f'its files only: {why}'
        if os.path.lexists(dest):
            if self.git_ok(target, 'log', '-1', '--format=%s', '--', prefix).strip() == subject:
                return f'{item["dest"]} was already added'
            raise StepFailed(f'{rel_to(self.root, dest)} exists already: it was made after the plan; tell the person')
        if custom_ignored(self.root, item['dest']):
            raise StepFailed(f'{item["dest"]} is ignored by the repository it goes into (its .gitignore keeps it out)')
        work = self.temp('candidate')
        try:
            folder = candidate_folder(self.state, self.candidate(item))
            repo, why = self.fetch_head(work, folder, 'its repository')
            count, findings = None, []
            if repo:
                count = int(self.git_ok(repo, 'rev-list', '--count', 'refs/heads/import').strip())
                findings = self.history_findings(repo, 'refs/heads/import')
            if why:
                self.record(item['path'], history='files', why=why, **base)
                return f'its files only: {why}'
            if findings and custom is None:
                why = 'its history holds findings, and custom/ is no git repository to keep it on a local ref'
                self.record(item['path'], history='files', why=why, **base)
                return f'its files only: {why}'
            if findings:
                ref = f'refs/imports/{item["take"]}/{name}/HEAD'
                self.git_ok(custom, 'fetch', '-q', '--no-tags', repo, f'+refs/heads/import:{ref}')
                self.record(item['path'], history='ref', ref=ref, commits=count, findings=findings, why=None, **base)
                found = f'{len(findings)} finding(s)'
                return f'{count} commit(s) on the local ref {ref} of custom/, not on its branches: {found}'
            message = (
                f'{subject}\n\n- {count} commit(s) of the HEAD of {item["path"]} in an older workspace, under '
                f'{prefix}/ (scripts/workspace-import.py); its .git is not brought.\n\n{MARK}\n'
            )
            added = run(['git', '-C', target, 'subtree', 'add', '--prefix', prefix, repo, 'refs/heads/import', '-m',
                         message])  # fmt: skip
        finally:
            remove_tree(work)
        if added.returncode != 0:
            text = added.stdout + added.stderr
            if 'not a git command' in text:
                why = 'git subtree is not available on this machine'
                self.record(item['path'], history='files', why=why, **base)
                return f'its files only: {why}'
            if 'modifications' in text:
                where = rel_to(self.root, target)
                raise StepFailed(f'{where}/ has uncommitted changes in its tracked files: commit or stash them there')
            last = (text.strip().splitlines() or [f'exit {added.returncode}'])[-1]
            raise StepFailed(f'git subtree add failed: {scrub(last)}')
        self.record(item['path'], history='subtree', commits=count, why=None, **base)
        return f'{count} commit(s) into {item["dest"]}'

    def step_files(self, item):
        """The folder of a POC or a tool copied whole, as it is (but its .git), to where it goes (Apply.home:
        custom/<type>/<name>, or <name> of the work clone of the repository of its type), over its history when the
        step subtree brought it; its index row; the files of the selection staged there, for the import's commit
        (custom/) or the commit of the work clone (step repos), the rest listed in that repository's .git/info/exclude
        and, in a work clone, also copied to custom/<type>/<name>/ (local files, never committed there)."""
        name = os.path.basename(item['dest'])
        repo, prefix, dest, route = self.home(item['take'], name)
        if route == 'clone':
            self.checkout_free(item['take'], name, f'{rel_to(self.root, repo)}')
        done = self.state.get('brought', {}).get(item['path'], {})
        over = done.get('history') == 'subtree'
        if os.path.lexists(dest) and not over:
            raise StepFailed(
                f'{rel_to(self.root, dest)} exists already: a stopped apply left it (remove it, then apply --yes '
                'again), or it was made after the plan'
            )
        if custom_ignored(self.root, item['dest']):
            raise StepFailed(f'{item["dest"]} is ignored by the repository it goes into (its .gitignore keeps it out)')
        candidate = self.candidate(item)
        folder = candidate_folder(self.state, candidate)
        work, made_here = self.temp('candidate'), not os.path.lexists(dest)
        local = []
        try:
            # Over its history the copy replaces the files git checked out: the working tree is the source's.
            remove_tree(dest)
            # What the person chose comes whole (but its own .git, copied to projects/.imported/.custom/ by refs).
            made = copy_tree(folder, dest, {'.git'} if candidate.get('repo') else frozenset())
            hardened = self.relink(dest, folder, blank_facts())
            self.contain(dest, folder, hardened)
            self.contained(dest)
            chosen = self.chosen(candidate, dest, work)
            index = self.index_row(item['take'], name, os.path.dirname(dest))
            files, exclude, modified = [f'{prefix}/{f}' for f in chosen['commit']], None, []
            if repo:
                kept = set(made['unread']) | set(chosen['unread'])
                files += self.gone(repo, prefix, kept) if over else []
                self.add_paths(repo, files)
                exclude = self.exclude_rest(repo, prefix, item['dest'])
                modified = self.modified(repo, prefix)
                if route == 'clone':
                    local = self.keep_local(repo, name, item['dest'])
        except BaseException:
            if made_here:
                remove_tree(dest)
            raise
        finally:
            remove_tree(work)
        if route == 'clone':
            listed = self.state.setdefault('clone_files', {}).setdefault(HOMES[item['take']].split('/')[1], [])
            listed += [p for p in [*files, os.path.relpath(index, repo)] if p not in listed]
        else:
            listed = self.state.setdefault('custom_files', [])
            listed += [p for p in files if p not in listed]
            paths = self.state.setdefault('custom_paths', [])
            paths += [p for p in (rel_to(self.root, index),) if p not in paths]
        self.record(
            item['path'], dest=item['dest'], kind=item['take'], history=done.get('history', 'files'),
            commits=done.get('commits'), why=done.get('why', item.get('why')), files=len(chosen['commit']),
            left=self.left_after(chosen, made), exclude=exclude, modified=modified, findings=done.get('findings', []),
            hardened=hardening(made, hardened), route=route, **({'local': local} if route == 'clone' else {}),
        )  # fmt: skip
        into = rel_to(self.root, dest)
        return f'copied whole into {into}; {len(chosen["commit"])} file(s) to commit'

    def keep_local(self, clone, name, dest):
        """What a work clone holds of an item and never commits (its untracked paths: .env files, files gitleaks
        flags, build folders) copied as they are to custom/<type>/<name>/ of the checkout of the repository of its
        type, so that they outlive the clone, each listed by path in that repository's .git/info/exclude; never over
        a path that exists there. Returns {copied, existing}: the paths relative to the item's folder."""
        checkout = os.path.join(self.root, dest)
        rest = self.paths_of(clone, '--literal-pathspecs', 'ls-files', '-z', '-o', '--directory', '--', name)
        out = {'copied': [], 'existing': []}
        made = self.state.setdefault('local_dirs', [])
        if rest and not os.path.lexists(checkout) and dest not in made:
            # Recorded before the first copy: a resumed apply knows this folder is its own (Apply.checkout_free).
            made.append(dest)
            save(self.path, self.state)
        for path in rest:
            rel = path[len(name) + 1 :].rstrip('/')
            source, target = os.path.join(clone, path.rstrip('/')), os.path.join(checkout, rel)
            if os.path.lexists(target):
                out['existing'].append(scrub(rel))
                continue
            os.makedirs(self.writable(os.path.dirname(target)), exist_ok=True)
            if os.path.isdir(source) and not os.path.islink(source):
                copy_tree(source, target)
            else:
                copy_entry(source, target)
            out['copied'].append(scrub(rel))
        if out['copied']:
            typed = os.path.dirname(checkout)
            git_dir = self.git_ok(typed, 'rev-parse', '--absolute-git-dir').strip()
            self.writable(os.path.join(git_dir, 'info', 'exclude'))
            header = f'workspace-import: {dest}, copied from an older workspace and not committed (local files)'
            write_exclude(git_dir, header, [f'{name}/{p}' for p in out['copied']])
        return out

    def index_row(self, take, name, folder):
        """The row of a POC or a tool in the index of its type (folder: custom/<type>, or the root of the work clone
        of the repository of its type), as scripts/init-repo.sh writes it: right below the last row of its first table
        (at the end when it has none), once per name; the index is made when missing. Returns the index's path."""
        path = os.path.join(folder, 'README.md')
        if not os.path.isfile(path):
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write(INDEX_HEADS[take])
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
        if not any(line.startswith(f'| {name} |') for line in lines):
            start = next((i for i, line in enumerate(lines) if line.startswith('|')), None)
            if start is None:
                lines.append(f'| {name} | {take} | |')
            else:
                end = start
                while end + 1 < len(lines) and lines[end + 1].startswith('|'):
                    end += 1
                lines.insert(end + 1, f'| {name} | {take} | |')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('\n'.join(lines) + '\n')
        return path

    def applied(self):
        """Writes the section Applied of the plan again, at its end: what apply did with each candidate taken, how its
        history came, its files: committed, and what stays uncommitted (named; never a value)."""
        if not self.state.get('plan'):
            return
        plan = os.path.join(self.root, self.state['plan'])
        try:
            with open(plan, encoding='utf-8') as handle:
                text = handle.read().split('\n## Applied\n', 1)[0].rstrip('\n')
        except OSError:
            return
        lines = [text, '', '## Applied', '', 'What apply did with each candidate taken, so far:', '']
        for rel, done in sorted(self.state.get('brought', {}).items()):
            lines.append(applied_line(self.state['source'], rel, done))
        with open(plan, 'w', encoding='utf-8') as handle:
            handle.write('\n'.join(lines) + '\n')

    # The repositories: each copied whole, as it is, then made to stand alone with nothing of it able to run.

    def step_copy(self, item):
        """A repository of the older workspace copied whole, as it is, into projects/<dest> (a file copy: no git runs
        on the source): its .git with every ref, stash and object, its working tree with its uncommitted, untracked
        and ignored files; the repositories and worktrees inside it copied on their own. Then made to stand alone:
        its hooks and the settings that run a command disabled, its alternates resolved, its worktrees' pointers
        pointed inside this workspace."""
        source = os.path.join(self.state['source'], item['repo'])
        dest = os.path.join(self.root, 'projects', item['dest'])
        done = self.state.setdefault('copied', {})
        if f'projects/{item["dest"]}' in done:
            return f'projects/{item["dest"]} was already copied'
        self.free(dest, f'projects/{item["dest"]}')
        try:
            made = copy_tree(source, dest, self.inner(item['repo']))
            links = self.relink(dest, source, {})
            facts = merge_facts(self.standalone(dest, source, f'projects/{item["dest"]}'), links)
            facts['excluded'] = self.exclude_secrets(dest, f'projects/{item["dest"]}') + facts['excluded']
            facts['tracked'] = self.tracked_secrets(dest) + facts['tracked']
            self.contained(dest)
        except BaseException:
            remove_tree(dest)
            raise
        done[f'projects/{item["dest"]}'] = {**made, **facts}
        return f'projects/{item["dest"]}: copied whole ({made["entries"]} entries)' + self.facts_text(made, facts)

    def exclude_secrets(self, dest, shown):
        """Lists, by path, in the .git/info/exclude of a repository copied whole, its untracked files that its own
        ignore rules leave visible and that are never committed by name (a .env, a key, a credential file: the same
        names as a candidate's), so that a commit there never takes one. Nothing is opened; git runs in the copy, whose
        hooks and command settings are disabled by then. Returns their paths ([] when git cannot list them)."""
        if not self.git_here(dest):
            return []
        # Never a repository above the copy: git looks no further than its folder.
        env = {'GIT_CEILING_DIRECTORIES': os.path.dirname(os.path.abspath(dest))}
        listed = run(['git', *GIT_SAFE, '-C', dest, 'ls-files', '-z', '-o', '--exclude-standard'], env=env)
        common = run(['git', *GIT_SAFE, '-C', dest, 'rev-parse', '--path-format=absolute', '--git-common-dir'], env=env)
        if listed.returncode != 0 or common.returncode != 0 or not common.stdout.strip():
            return []
        if outside(common.stdout.strip(), os.path.realpath(self.root)):
            return []
        paths = sorted(p for p in listed.stdout.split('\0') if p and unsafe_name(p.rsplit('/', 1)[-1]))
        header = f'workspace-import: {shown}, copied from an older workspace: local files never committed'
        if paths:
            self.writable(os.path.join(common.stdout.strip(), 'info', 'exclude'))
        write_exclude(common.stdout.strip(), header, paths)
        return [scrub(p) for p in paths]

    def writable(self, path, entry=False):
        """The path, when a write there stays in this workspace: what it resolves to is under root (entry: a rename
        or a removal, which acts on the entry itself, a link included, never on what it names: only the folder that
        holds it is resolved). Else StepFailed naming the path: no write of the import follows a link out of this
        workspace, into the older workspace least of all."""
        real = (
            os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path))
            if entry
            else os.path.realpath(path)
        )
        if not inside(real, os.path.realpath(self.root)):
            raise StepFailed(
                f'{rel_to(self.root, path)}: resolves outside this workspace through a link; nothing written there'
            )
        return path

    def links_inside(self, git_dir):
        """StepFailed, naming the path, when a link of a git folder of a copy resolves outside this workspace: git
        would write through it (refs, objects, the index, a config), so nothing runs or is written there. relink has
        pointed every link of a git folder at a place here, or removed it, by then."""
        root = os.path.realpath(self.root)
        for top, dirs, files in os.walk(git_dir):
            for name in dirs + files:
                full = os.path.join(top, name)
                if os.path.islink(full) and not inside(os.path.realpath(full), root):
                    raise StepFailed(
                        f'{rel_to(self.root, full)}: a link of a git folder that resolves outside this workspace; '
                        'nothing of that git folder was changed'
                    )

    def git_here(self, dest):
        """True when the git folder of a copy is in this workspace (a .git folder, a .git link or a .git file that
        names one here), so that git may run there; never through a pointer into the older workspace."""
        dotgit, root = os.path.join(dest, '.git'), os.path.realpath(self.root)
        if os.path.isfile(dotgit) and not os.path.islink(dotgit):
            text = read_text(dotgit) or ''
            target = os.path.join(dest, text[len('gitdir:') :].strip()) if text.startswith('gitdir:') else ''
            return bool(target) and os.path.isdir(target) and inside(os.path.realpath(target), root)
        return os.path.isdir(dotgit) and inside(os.path.realpath(dotgit), root)

    def tracked_secrets(self, dest):
        """The files a repository copied whole already tracks that are never committed by name (a .env, a key, a
        credential file): they stay tracked as in the source, and the pending-work request names them. Nothing is
        opened; [] when git cannot list them."""
        if not self.git_here(dest):
            return []
        env = {'GIT_CEILING_DIRECTORIES': os.path.dirname(os.path.abspath(dest))}
        listed = run(['git', *GIT_SAFE, '-C', dest, 'ls-files', '-z'], env=env)
        if listed.returncode != 0:
            return []
        return sorted(scrub(p) for p in listed.stdout.split('\0') if p and unsafe_name(p.rsplit('/', 1)[-1]))

    def free(self, dest, shown):
        """StepFailed when a destination exists and is not an empty folder (the checkout of a parent repository leaves
        one where it tracks a nested repository)."""
        if os.path.islink(dest) or (os.path.lexists(dest) and (not os.path.isdir(dest) or os.listdir(dest))):
            raise StepFailed(
                f'{shown} exists already: a stopped apply left it (remove it, then apply --yes again), or it was made '
                'after the plan'
            )

    def facts_text(self, made, facts):
        """What a copy left out or disabled, in a few words for the result line."""
        said = []
        if facts.get('hooks'):
            said.append(f'{len(facts["hooks"])} hook(s) disabled')
        if facts.get('settings'):
            said.append(f'{len(facts["settings"])} setting(s) that run a command disabled')
        if facts.get('objects'):
            said.append(facts['objects'])
        for kind, label in (
            ('relinked', 'pointed at their copy'),
            ('brought', 'pointed at what was brought'),
            ('kept', 'kept naming a place outside this workspace'),
            ('removed', 'removed'),
        ):
            if facts.get(kind):
                said.append(f'{len(facts[kind])} link(s) {label}')
        if facts.get('gitdirs'):
            said.append(f'{len(facts["gitdirs"])} .git file(s) contained')
        if facts.get('excluded'):
            said.append(f'{len(facts["excluded"])} untracked .env, key or credential file(s) listed in its exclude')
        if facts.get('tracked'):
            said.append(f'{len(facts["tracked"])} .env, key or credential file(s) its source already tracked, named')
        if made.get('unread'):
            said.append(f'{len(made["unread"])} entr(ies) that could not be read, not copied')
        if made.get('special'):
            said.append(f'{len(made["special"])} socket(s) or device(s) not copied')
        return ('; ' + '; '.join(said)) if said else ''

    def standalone(self, dest, source, at, git_dir=None):
        """Makes a copy of a repository stand alone, in the copy only (the source is only read): in its git folder and
        in every git folder of its submodules (modules/...), the hooks moved to hooks.disabled-by-import, the settings
        that run a command moved to <config>.disabled-by-import, the objects of the alternates brought in, the pointer
        of each worktree entry naming a place in this workspace; then every other git folder and .git file of the copy
        contained (contain). Returns {hooks, settings, objects, worktrees, gitdirs}."""
        git_dir = git_dir or os.path.join(dest, '.git')
        facts = blank_facts()
        # A .git that is a link names a git folder in this workspace by now (relink): that one is disarmed.
        real = os.path.realpath(git_dir)
        if os.path.isdir(real) and inside(real, os.path.realpath(self.root)):
            self.disarm(dest, real if os.path.islink(git_dir) else git_dir, os.path.realpath(
                os.path.join(source, '.git')), facts, at)  # fmt: skip
        if git_dir != dest:
            self.contain(dest, source, facts)
        return facts

    def disarm(self, dest, git_dir, source_git, facts, at=None):
        """Disables, in a git folder of a copy and in the git folders of its submodules, what would run a command or
        act on the older workspace (hooks, settings, alternates, worktree entries), adding each to facts by its path
        from dest (a submodule's of the copy's own git folder as modules/<name>/hooks/<hook>). source_git: that git
        folder in the source (the alternates read in its terms); at: where the copy is (its worktree copies), None for
        a git folder whose worktree entries all point nowhere."""
        # The hooks of the copy's own git folder by name, as the scan names them; any other's by its path from dest.
        own = git_dir in (dest, os.path.join(dest, '.git'))
        self.links_inside(git_dir)
        for rel, path in git_dirs(git_dir):
            hooks = hook_names(path)
            # A hooks folder that is a link is moved aside too, whatever it names now: it could name hooks later. The
            # rename moves the entry itself, never what a link names.
            if hooks or os.path.islink(os.path.join(path, 'hooks')):
                old, new = os.path.join(path, 'hooks'), os.path.join(path, 'hooks' + DISABLED)
                os.rename(self.writable(old, entry=True), self.writable(new, entry=True))
                self.links_moved(old, new)
            where = rel if own else os.path.relpath(path, dest)
            facts['hooks'] += [os.path.join(where, 'hooks', h) if where else h for h in hooks]
            for config in config_files(path):
                found = command_settings(config)
                if found:
                    self.writable(config)
                    self.writable(config + DISABLED)
                for name, value in found:
                    self.git_ok(dest, 'config', '--file', config + DISABLED, '--add', name, value)
                for name in dict.fromkeys(name for name, _ in found):
                    self.git_ok(dest, 'config', '--file', config, '--unset-all', name)
                facts['settings'] += [f'{scrub(name)} ({os.path.relpath(config, dest)})' for name in dict.fromkeys(
                    n for n, _ in found)]  # fmt: skip
            objects = self.own_objects(dest, os.path.join(source_git, rel), path)
            if objects:
                where = os.path.relpath(path, dest)
                facts['objects'] = '; '.join(filter(None, [facts['objects'], (f'{where}: ' if rel or not own else '')
                                                           + objects]))  # fmt: skip
            entries = self.point_worktrees(path, at if own and not rel else None)
            facts['worktrees'] += entries if own and not rel else []

    def contain(self, dest, source, facts):
        """Every git folder and .git file of a copy below its top (a repository git could not read, a submodule, a
        worktree of a repository not copied with it, a bare repository), made unable to act on the older workspace or
        run anything of it, in the copy only: a .git folder, a .git link into this workspace and a bare repository
        disarmed; a .git file whose gitdir is in this workspace kept; one whose gitdir is in the copied tree pointed
        at its copy; one whose gitdir is another git folder outside it (a submodule's, a --separate-git-dir) copied in
        as the copy's own .git folder (its core.worktree, which names the old place, moved aside), then disarmed; one
        whose gitdir is a worktree entry of a repository outside it moved aside to .git.disabled-by-import; one whose
        gitdir is gone left as it is (git refuses it). Each named in facts['gitdirs'] by its path from dest. Then
        each repository inside it gets its untracked .env, key and credential files listed in its .git/info/exclude
        (exclude_secrets), named in facts['excluded'] by their path from dest."""
        root, src_root = os.path.realpath(self.root), os.path.realpath(source)
        trees = []
        for top, dirs, files in os.walk(dest):
            rel = os.path.relpath(top, dest)
            here_ = os.path.join(source, rel) if rel != '.' else source
            dotgit = os.path.join(top, '.git')
            if rel != '.' and os.path.islink(dotgit):
                real = os.path.realpath(dotgit)
                if os.path.isdir(real) and inside(real, root):
                    self.disarm(dest, real, real, facts)
                    trees.append(top)
            elif '.git' in dirs and rel != '.':
                self.disarm(dest, dotgit, os.path.realpath(os.path.join(here_, '.git')), facts)
                trees.append(top)
            elif '.git' in files:
                said = self.point_gitdir(dotgit, here_, src_root, dest, root, facts)
                if said:
                    facts['gitdirs'].append(f'{os.path.normpath(os.path.join(rel, ".git"))}: {said}')
                if rel != '.' and os.path.lexists(dotgit):
                    trees.append(top)
            bare = [d for d in dirs if bare_git(os.path.join(top, d))]
            for name in bare:
                self.disarm(dest, os.path.join(top, name), os.path.realpath(os.path.join(here_, name)), facts)
            dirs[:] = [d for d in dirs if d != '.git' and d not in bare and not os.path.islink(os.path.join(top, d))]
        for top in trees:
            rel = os.path.relpath(top, dest)
            excluded = self.exclude_secrets(top, rel_to(self.root, top))
            facts.setdefault('excluded', []).extend(os.path.join(rel, p) for p in excluded)
            facts.setdefault('tracked', []).extend(os.path.join(rel, p) for p in self.tracked_secrets(top))

    def point_gitdir(self, dotgit, source_dir, src_root, dest, root, facts):
        """Contains one .git file of a copy (contain); returns what was done in a few words, or None when it was
        left as it is."""
        with open(dotgit, encoding='utf-8', errors='replace') as handle:
            text = handle.read(4096)
        if not text.startswith('gitdir:'):
            return None
        gitdir = text[len('gitdir:') :].strip()
        top = os.path.dirname(dotgit)
        now = os.path.normpath(os.path.join(top, gitdir))
        if os.path.exists(now) and inside(os.path.realpath(now), root):
            return None
        then = os.path.normpath(os.path.join(source_dir, gitdir))
        if not os.path.exists(then) and not os.path.exists(now):
            return None
        real = os.path.realpath(then)
        mapped = os.path.join(dest, os.path.relpath(real, src_root)) if inside(real, src_root) else None
        if mapped and os.path.isdir(mapped) and inside(os.path.realpath(mapped), root):
            with open(self.writable(dotgit), 'w', encoding='utf-8') as handle:
                handle.write(f'gitdir: {os.path.relpath(mapped, top)}\n')
            return 'its gitdir pointed at its copy'
        if os.path.isdir(real) and os.path.isfile(os.path.join(real, 'HEAD')) and not os.path.lexists(
                os.path.join(real, 'commondir')):  # fmt: skip
            made = os.path.join(top, '.git' + DISABLED + '-tmp')
            remove_tree(made)
            try:
                copied = copy_tree(real, made)
                self.relink(made, real, facts)
                config = os.path.join(made, 'config')
                worktree = run(['git', 'config', '--file', config, '--get-all', 'core.worktree'])
                if worktree.returncode == 0:
                    self.links_inside(made)
                    self.writable(config)
                    for value in worktree.stdout.splitlines():
                        self.git_ok(dest, 'config', '--file', config + DISABLED, '--add', 'core.worktree', value)
                    self.git_ok(dest, 'config', '--file', config, '--unset-all', 'core.worktree')
            except BaseException:
                remove_tree(made)
                raise
            os.rename(self.writable(dotgit, entry=True), dotgit + DISABLED)
            os.rename(made, dotgit)
            self.links_moved(made, dotgit)
            self.disarm(dest, dotgit, real, facts)
            lost = f'; {len(copied["unread"])} entr(ies) of it could not be read' if copied['unread'] else ''
            return (
                f'its git folder, outside the copied folder, copied in as its own .git (its .git file kept as '
                f'.git{DISABLED}){lost}'
            )
        os.rename(self.writable(dotgit, entry=True), dotgit + DISABLED)
        return (
            f'its gitdir names a git folder outside the copy (a worktree of a repository not copied with it): moved to '
            f'.git{DISABLED}, its files kept'
        )

    def contained(self, dest, git_dir=None):
        """The safety net after a copy into this workspace (BR-8d, BR-11): StepFailed, naming the paths (nothing of
        their content), when a git folder of the copy (its .git folders, their submodules' git folders and its bare
        repositories; git_dir: a bare one) still has a hook, a setting that runs a command, an alternates, a link, a
        commondir, a core.worktree or a worktree entry that resolves outside this workspace, when a .git file's gitdir
        exists outside it, or when a link of the copy names a place outside it that the person did not answer keep."""
        accepted = {os.path.join(self.root, p) for p in self.state.get('links_kept', [])}
        found = uncontained(self.root, dest, git_dir, accepted)
        problems = [rel_to(self.root, p) + ': ' + why for p, why in found]
        if problems:
            more = f' and {len(problems) - 5} more' if len(problems) > 5 else ''
            raise StepFailed(
                f'the copy could still run or reach something of the older workspace (BR-8d): {", ".join(problems[:5])}'
                + more
            )

    def relink(self, dest, source, facts, brought=False):
        """Every link of a copy (dest, copied from source), in a git folder too, pointed at a place this workspace
        holds, or as the person answered: one that names a place copied (the places of the plan) pointed at its
        copy, a relative one kept relative; one that names a place of an L question brought (bring: that place copied
        once into projects/.imported/.links/, the link pointed there), kept as it is (keep: recorded, the last check
        accepts it) or removed (remove). A link that already names a place in this workspace is left as it is; one
        the scan did not see is left too, and the last check (contained) names it. brought: dest is a place brought,
        whose links the scan never saw: one of them that names a place outside this workspace, out of a git folder,
        is kept as it is and named. Adds to facts the paths from dest: relinked, brought, kept, removed."""
        places, folder = self.state.get('places') or {}, self.state['source']
        answers = {q['subject']: q for q in self.state.get('questions', []) if q['kind'] == 'L'
                   and q['status'] == 'answered'}  # fmt: skip
        root = os.path.realpath(self.root)
        for key in LINK_FACTS:
            facts.setdefault(key, [])
        # A copy made again (a step resumed) records its links again.
        done, mine = self.state.setdefault('links_done', {}), rel_to(self.root, dest)
        for key in [k for k in done if k == mine or k.startswith(mine + '/')]:
            del done[key]
        for top, dirs, files in os.walk(dest):
            for name in sorted(dirs + files):
                full = os.path.join(top, name)
                if not os.path.islink(full):
                    continue
                rel, raw = os.path.relpath(full, dest), os.readlink(full)
                path = os.path.normpath(raw if os.path.isabs(raw) else os.path.join(source, os.path.dirname(rel), raw))
                target = here(path, folder, self.state.get('moved_from', []))
                named = place_of(places, target)
                how = None
                if named and named[1] is not None:
                    new = os.path.join(self.root, named[1], os.path.relpath(target, named[0]))
                    if self.point_link(full, raw, os.path.normpath(new)):
                        facts['relinked'].append(scrub(rel))
                        how = 'pointed at its copy'
                    else:
                        how = 'as it was: it names its copy'
                elif inside(os.path.realpath(target), root):
                    how = 'as it was: it names a place in this workspace'
                elif answers.get(target) is None:
                    if brought and '.git' not in rel.split('/') and not bare_git(dest):
                        self.keep_link(full)
                        facts['kept'].append(scrub(rel))
                        how = 'kept as it was: a link of a place brought, naming a place outside this workspace'
                    else:
                        how = 'not asked: it names a place outside this workspace, and the last check names it'
                else:
                    question = answers[target]
                    if question['answer'] == 'remove':
                        self.point_link(full, raw, None)
                        facts['removed'].append(scrub(rel))
                        how = f'removed ({question["id"]})'
                    elif question['answer'] == 'keep':
                        self.keep_link(full)
                        facts['kept'].append(scrub(rel))
                        how = f'kept as it was ({question["id"]})'
                    else:
                        self.point_link(full, raw, self.bring(question))
                        facts['brought'].append(f'{scrub(rel)}: {question["id"]}')
                        how = f'pointed at what was brought ({question["id"]})'
                self.record_link(full, os.path.join(source, rel), raw, how)
            dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(top, d))]
        return facts

    def record_link(self, link, source, raw, how):
        """The one record of a link of a copy, in the state (links_done, by its path from the workspace root): where
        it was (from the older workspace's root when it is in it), the target it had (was), the target it has now
        (now; None: removed) and what was done (how). The plan and the pending-work request read it."""
        folder = self.state['source']
        where = os.path.relpath(source, folder) if inside(source, folder) else source
        now = os.readlink(link) if os.path.islink(link) else None
        self.state.setdefault('links_done', {})[rel_to(self.root, link)] = {
            'from': where,
            'was': raw,
            'now': now,
            'how': how,
        }

    def links_moved(self, old, new):
        """The records of the links under a path of the workspace that was renamed (a place brought made final, a
        git folder copied in, a hooks folder moved aside) moved with it, the links kept too."""
        old, new = rel_to(self.root, old), rel_to(self.root, new)

        def moved(key):
            """The key under its new path, or as it was."""
            return new + key[len(old) :] if key == old or key.startswith(old + '/') else key

        self.state['links_kept'] = [moved(k) for k in self.state.get('links_kept', [])]
        done = self.state.get('links_done', {})
        self.state['links_done'] = {moved(k): v for k, v in done.items()}

    def point_link(self, link, raw, new):
        """Makes a link of a copy name another place (new: absolute; relative when the link was), or removes it (new
        None); the times of the folder that holds it kept. True when it changed."""
        value = None if new is None else (new if os.path.isabs(raw) else os.path.relpath(new, os.path.dirname(link)))
        if value == raw:
            return False
        parent = os.path.dirname(link)
        times = os.lstat(parent)
        os.remove(self.writable(link, entry=True))
        if value is not None:
            os.symlink(value, link)
        with contextlib.suppress(OSError):
            os.utime(parent, ns=(times.st_atime_ns, times.st_mtime_ns))
        return True

    def keep_link(self, link):
        """Records a link the person answered keep (or one of a place brought), so that the last check accepts it."""
        kept = self.state.setdefault('links_kept', [])
        if rel_to(self.root, link) not in kept:
            kept.append(rel_to(self.root, link))

    def bring(self, question):
        """The copy in this workspace of the place an L question is about (answered bring), made once:
        projects/.imported/.links/<l-n>-<name>, what the place resolves to copied as it is (a folder whole, by
        copy_tree, its links pointed as relink says and its git folders disarmed; a file with its bytes), the place
        itself only read. Returns its absolute path. Recorded in the state (links_brought)."""
        at = os.path.join(self.root, LINKS_HOME, brought_name(question))
        done = self.state.setdefault('links_brought', {})
        if question['id'] in done and os.path.lexists(at):
            return at
        real, partial = os.path.realpath(question['subject']), at + '.partial'
        remove_tree(partial)
        remove_tree(at)
        os.makedirs(os.path.dirname(at), exist_ok=True)
        facts = blank_facts()
        try:
            if os.path.isdir(real):
                made = copy_tree(real, partial)
                self.relink(partial, real, facts, brought=True)
                if bare_git(partial):
                    self.disarm(partial, partial, real, facts)
                merge_facts(facts, self.standalone(partial, real, None))
            else:
                made = {'entries': 1, 'unread': [], 'special': []}
                kind = copy_entry(real, partial)
                if kind:
                    raise StepFailed(f'{question["id"]}: what it names could not be copied ({kind})')
            os.rename(partial, at)
            # The links of it were recorded at their place while it was being made.
            self.links_moved(partial, at)
            self.contained(at)
        except BaseException:
            remove_tree(partial)
            remove_tree(at)
            raise
        done[question['id']] = {'at': rel_to(self.root, at), 'entries': made['entries'], 'unread': made['unread'],
                                **hardening(made, facts)}  # fmt: skip
        return at

    def own_objects(self, dest, source_git, git_dir=None):
        """Brings the objects a copy borrows through objects/info/alternates into it (a clone made with --shared or
        --reference): each folder it names, read in the source's terms (a relative path from the source's objects,
        a root it had before the older workspace was copied here), is packed into the copy by git repack, reading
        it only, else its object files copied; the alternates file is then moved aside. None when it has none; else
        what was done, in a few words."""
        objects = os.path.join(git_dir or os.path.join(dest, '.git'), 'objects')
        listing = os.path.join(objects, 'info', 'alternates')
        if not os.path.isfile(listing) or os.path.islink(listing):
            return None
        with open(listing, encoding='utf-8', errors='replace') as handle:
            lines = [line.strip() for line in handle if line.strip() and not line.startswith('#')]
        here_, gone = [], []
        for line in lines:
            path = line if os.path.isabs(line) else os.path.normpath(os.path.join(source_git, 'objects', line))
            moved = here(os.path.realpath(path), self.state['source'], self.state.get('moved_from', []))
            found = next((p for p in (path, moved) if os.path.isdir(p)), None)
            (here_ if found else gone).append(found or scrub(line))
        self.writable(objects)
        self.writable(listing)
        if here_:
            with open(listing, 'w', encoding='utf-8') as handle:
                handle.write(''.join(p + '\n' for p in here_))
            packed = run(['git', '-C', dest, f'--git-dir={os.path.dirname(objects)}', 'repack', '-A', '-d', '-q'])
            packed = packed.returncode == 0
            if not packed:
                for path in here_:
                    copy_objects(path, objects)
        os.rename(listing, self.writable(listing + DISABLED, entry=True))
        said = []
        if here_:
            how = 'packed into it' if packed else 'copied into it (git repack could not run on a missing object)'
            said.append(f'the objects of its alternates {how}')
        if gone:
            said.append(f'its alternates names {", ".join(gone)}, which is gone: those objects are missing')
        return '; '.join(said)

    def point_worktrees(self, git_dir, at):
        """Points each worktree entry of a copy (<copy>/.git/worktrees/<name>/gitdir) inside this workspace: at the
        copy of its worktree when apply makes one (projects/.imported/...), else at a place that does not exist in
        the copy (git takes it for gone): never at the older workspace, so no git command run here writes there.
        Returns [{name, at}] of the entries, at None for one not copied."""
        base = os.path.join(git_dir, 'worktrees')
        names = sorted(os.listdir(base)) if os.path.isdir(base) else []
        copies = {c.get('admin'): c['at'] for c in self.state.get('work', []) if at and c.get('into') == at
                  and c.get('admin')}  # fmt: skip
        found = []
        for name in names:
            entry = os.path.join(base, name)
            if not os.path.isdir(entry):
                continue
            target = os.path.join(self.root, copies[name], '.git') if name in copies else os.path.join(
                entry, 'not-copied', '.git')  # fmt: skip
            with open(self.writable(os.path.join(entry, 'gitdir')), 'w', encoding='utf-8') as handle:
                handle.write(target + '\n')
            found.append({'name': scrub(name), 'at': copies.get(name)})
        return found

    def step_work(self, item):
        """A worktree or a work clone of a project copied whole, as it is, to projects/.imported/<project>/<name>: a
        work clone made to stand alone like a project; a worktree pointed at the copy of its repository (both
        pointers written in this workspace, then git worktree repair run there, never in the source); an orphan
        worktree copied as it is. A work clone of a POC or a tool goes beside the copy of its git folder, and its
        branches not in it are fetched to local refs of custom/ (clone_refs)."""
        at = os.path.join(self.root, item['at'])
        done = self.state.setdefault('copied', {})
        if item['at'] in done:
            return f'{item["at"]} was already copied' + (self.clone_refs(item) if item.get('ns') else '')
        self.free(at, item['at'])
        rel = os.path.relpath(item['source'], self.state['source'])
        try:
            made = copy_tree(item['source'], at, self.inner(rel))
            links = self.relink(at, item['source'], {})
            facts = blank_facts()
            if item['what'] == 'work clone':
                facts = self.standalone(at, item['source'], item['at'])
                facts['excluded'] = self.exclude_secrets(at, item['at']) + facts['excluded']
                facts['tracked'] = self.tracked_secrets(at) + facts['tracked']
            elif item['what'] == 'worktree':
                facts['repaired'] = self.repair(item, at)
                facts['excluded'] = self.exclude_secrets(at, item['at']) if facts['repaired'] else []
                facts['tracked'] = self.tracked_secrets(at) if facts['repaired'] else []
            merge_facts(facts, links)
            if item['what'] != 'work clone':
                self.contain(at, item['source'], facts)
            self.contained(at)
        except BaseException:
            remove_tree(at)
            raise
        done[item['at']] = {**made, **facts}
        result = f'{item["at"]}: {item["what"]} copied whole ({made["entries"]} entries)'
        if item['what'] == 'worktree':
            result += ', its pointers repaired' if facts['repaired'] else ', its pointers not repaired: ' + (
                'its repository has no entry for it')  # fmt: skip
        return result + self.facts_text(made, facts) + (self.clone_refs(item) if item.get('ns') else '')

    def clone_refs(self, item):
        """The branches of a work clone of a POC or a tool not in its repository (and its detached HEAD with
        commits), fetched from its copy to <ns>/heads/<branch> (<ns>/HEAD) of custom/, which no branch push carries;
        one git cannot fetch (a missing object) is named, the copy keeps it. Recorded with the candidate."""
        custom = custom_repo(self.root)
        fetched, failed = [], []
        if custom is not None:
            for ref in item['refs']:
                target = f'+{ref}:{item["ns"]}/{ref[len("refs/") :] if ref.startswith("refs/") else ref}'
                ok = run(['git', '-C', custom, 'fetch', '-q', '--no-tags', os.path.join(self.root, item['at']), target])
                (fetched if ok.returncode == 0 else failed).append(scrub(ref))
        clones = self.state.setdefault('brought', {}).setdefault(item['of'], {}).setdefault('clones', {})
        clones[item['at']] = {'source': item['source'], 'ns': item['ns'], 'refs': fetched, 'failed': failed}
        if custom is None:
            return '; custom/ is no git repository: its branches stay in the copy'
        missing = f', {len(failed)} not fetched (a missing object), kept in the copy' if failed else ''
        return f'; {len(fetched)} ref(s) of it under {item["ns"]}/ of custom/{missing}'

    def repair(self, item, at):
        """Points a worktree copy and the copy of its repository at each other, in this workspace only, then runs git
        worktree repair in that repository (every entry of it points inside this workspace by then). False when the
        repository has no entry for it."""
        into = os.path.join(self.root, item['into'])
        # The copy of a project has a .git folder; the copy of the git folder of a POC or a tool is bare.
        git_dir = os.path.join(into, '.git') if os.path.isdir(os.path.join(into, '.git')) else into
        entry = os.path.join(git_dir, 'worktrees', item.get('admin') or '')
        if not item.get('admin') or not os.path.isdir(entry):
            return False
        dotgit = os.path.join(at, '.git')
        if os.path.lexists(dotgit) and not os.path.isdir(dotgit):
            os.remove(self.writable(dotgit, entry=True))
        with open(self.writable(dotgit), 'w', encoding='utf-8') as handle:
            handle.write(f'gitdir: {entry}\n')
        self.links_inside(git_dir)
        with open(self.writable(os.path.join(entry, 'gitdir')), 'w', encoding='utf-8') as handle:
            handle.write(dotgit + '\n')
        self.git_ok(into, 'worktree', 'repair', at)
        return True

    def ref_sha(self, repo, ref):
        """The sha of a ref of a repository of this workspace, or None."""
        found = run(['git', '-C', repo, 'rev-parse', '-q', '--verify', ref])
        return found.stdout.strip() if found.returncode == 0 else None

    def step_refs(self, item):
        """Every ref of a repository taken as a POC or a tool, beside its HEAD's history: its git folder copied whole,
        as a bare repository, to projects/.imported/.custom/<pocs|tools>/<name>.git (a file copy, made to stand alone:
        hooks and settings that run a command moved aside, alternates resolved), each stash entry and each detached
        worktree head made a ref there (refs/stashes/<n>, refs/worktree-heads/<name>), then every ref of it fetched
        to refs/imports/<kind>/<name>/<ref> of custom/, which no branch push carries. A ref git cannot fetch (a
        missing object) is named; the copy keeps it."""
        source = os.path.join(candidate_folder(self.state, self.candidate(item)), '.git')
        at, copied = os.path.join(self.root, item['at']), self.state.setdefault('copied', {})
        if not os.path.isdir(source):
            self.record(item['path'], refs=0, ns=item['ns'], refs_at=item['at'], refs_failed=[])
            return 'its .git is no folder: nothing copied, its history only'
        if item['at'] not in copied:
            self.free(at, item['at'])
            try:
                # The git folder (what a .git link names, for one) copied as a bare repository; its links kept as links.
                made = copy_tree(os.path.realpath(source), at)
                links = self.relink(at, os.path.realpath(source), {})
                self.links_inside(at)
                self.git_ok(at, 'config', '--file', self.writable(os.path.join(at, 'config')), 'core.bare', 'true')
                facts = merge_facts(self.standalone(at, os.path.dirname(source), item['at'], git_dir=at), links)
                self.extra_refs(at)
                self.contained(at, git_dir=at)
            except BaseException:
                remove_tree(at)
                raise
            copied[item['at']] = {**made, **facts}
        custom = custom_repo(self.root)
        if custom is None:
            self.record(item['path'], refs=0, ns=item['ns'], refs_at=item['at'], refs_failed=[])
            return f'custom/ is no git repository: every ref stays in {item["at"]}'
        spec = f'+refs/*:{item["ns"]}/*'
        failed = []
        if run(['git', '-C', custom, 'fetch', '-q', '--no-tags', at, spec]).returncode != 0:
            # A ref on a missing object fails the whole fetch: one by one, the others come.
            for ref in self.paths_of(at, 'for-each-ref', '--format=%(refname)%00'):
                ref = ref.strip()
                target = f'+{ref}:{item["ns"]}/{ref[len("refs/") :]}'
                if ref and run(['git', '-C', custom, 'fetch', '-q', '--no-tags', at, target]).returncode != 0:
                    failed.append(scrub(ref))
        listed = self.git_ok(custom, 'for-each-ref', '--format=%(refname)', item['ns'] + '/').splitlines()
        count = len([r for r in listed if r != f'{item["ns"]}/HEAD'])
        self.record(item['path'], refs=count, ns=item['ns'], refs_at=item['at'], refs_failed=failed)
        missing = f'; {len(failed)} not fetched (a missing object), kept in the copy' if failed else ''
        return f'{count} ref(s) under {item["ns"]}/ of custom/{missing}; its git folder copied whole to {item["at"]}'

    def extra_refs(self, at):
        """In the copy of a git folder: a ref per stash entry (refs/stashes/<n>, stash@{n}) and per detached worktree
        head (refs/worktree-heads/<name>), so that a fetch carries them."""
        if self.ref_sha(at, 'refs/stash'):
            shas = run(['git', '-C', at, 'log', '-g', '--format=%H', 'refs/stash']).stdout.split()
            for number, sha in enumerate(shas):
                run(['git', '-C', at, 'update-ref', f'refs/stashes/{number}', sha])
        base = os.path.join(at, 'worktrees')
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            head = (read_text(os.path.join(base, name, 'HEAD')) or '').strip()
            if SHA.fullmatch(head):
                run(['git', '-C', at, 'update-ref', f'refs/worktree-heads/{scrub(name)}', head])

    def step_branch(self, item):
        """One branch into a project copied, from a copy in this workspace: a commit already in the project's copy (a
        detached worktree) by its sha, or a branch or HEAD of a work clone's copy fetched. One already there at its sha
        is done; one whose commit is missing (a missing object) is recorded as not brought and the import goes on."""
        dest = os.path.join(self.root, 'projects', item['dest'])
        have = self.ref_sha(dest, f'refs/heads/{item["branch"]}')
        if have == item['sha']:
            return f'{item["branch"]} was already in projects/{item["dest"]}'
        if have:
            raise StepFailed(f'projects/{item["dest"]} has a branch {item["branch"]} already, at another commit')
        if item.get('copy'):
            copy = os.path.join(self.root, item['copy'])
            ref, temporary = item['ref'], None
            if SHA.fullmatch(ref):
                # A local repository serves refs, not bare shas: a ref of the copy, for the time of the fetch.
                temporary = 'refs/import-fetch/' + hashlib.sha256(item['branch'].encode()).hexdigest()[:16]
                if run(['git', '-C', copy, 'update-ref', temporary, ref]).returncode != 0:
                    return self.not_brought(item, copy)
                ref = temporary
            fetched = run(['git', '-C', dest, 'fetch', '-q', '--no-tags', copy, f'{ref}:refs/heads/{item["branch"]}'])
            if temporary:
                run(['git', '-C', copy, 'update-ref', '-d', temporary])
            if fetched.returncode != 0:
                return self.not_brought(item, copy, fetched)
        elif run(['git', '-C', dest, 'update-ref', f'refs/heads/{item["branch"]}', item['sha'], '']).returncode != 0:
            return self.not_brought(item, dest)
        return f'{item["branch"]} in projects/{item["dest"]}'

    def not_brought(self, item, repo, result=None):
        """Records a branch whose commit, or an object of its history, is missing in the copy: not brought, and the
        import goes on; StepFailed when the commit is whole and git failed for another reason."""
        whole = run(['git', '-C', repo, 'rev-list', '--objects', '--quiet', item['sha']]).returncode == 0
        if whole and result is not None:
            last = ((result.stdout + result.stderr).strip().splitlines() or [f'exit {result.returncode}'])[-1]
            raise StepFailed(f'git fetch failed in projects/{item["dest"]}: {scrub(last)}')
        if whole:
            raise StepFailed(f'git update-ref failed in projects/{item["dest"]} for {item["branch"]}')
        item['missing'] = f'{item["sha"][:12]} misses an object in it or in its history (a missing object)'
        return f'not brought: {item["missing"]}'

    def kept_items(self):
        """The backlog questions whose item becomes a request."""
        ids = {s['question'] for s in self.state['steps'] if s['kind'] == 'backlog'}
        return [q for q in self.state['questions'] if q['id'] in ids]

    def step_secrets(self, item):
        """The secret scan of each backlog item kept: its name, the core's patterns, then scripts/validate.sh
        --only secrets (gitleaks and trivy) on a copy under tmp/; a hit, or an item not read, keeps only its path."""
        found, clean = {}, []
        for question in self.kept_items():
            text = read_text(question['evidence']['file'])
            if secret_name(os.path.basename(question['evidence']['file'])):
                found[question['id']] = 'secret'
            elif text is None:
                found[question['id']] = 'unread'
            elif has_secret(text):
                found[question['id']] = 'secret'
            else:
                clean.append((question['id'], text))
        work = os.path.join(self.root, 'tmp', 'import-' + os.path.basename(self.path)[: -len('.json')])
        shutil.rmtree(work, ignore_errors=True)
        try:
            for qid in self.scan_copies(work, clean):
                found[qid] = 'secret'
        finally:
            shutil.rmtree(work, ignore_errors=True)
        self.state['secrets'] = found
        return f'{len(found)} item(s) keep only their source path' if found else 'no secret found'

    def scan_copies(self, work, items):
        """The ids of the items scripts/validate.sh finds a secret in: all at once, then one by one when it fails."""
        if not items:
            return []
        os.makedirs(work, exist_ok=True)
        names = []
        for qid, text in items:
            with open(os.path.join(work, qid + '.md'), 'w', encoding='utf-8') as handle:
                handle.write(text)
            names.append((qid, rel_to(self.root, os.path.join(work, qid + '.md'))))
        if self.validate(work, [n for _, n in names]):
            return []
        return [qid for qid, name in names if not self.validate(work, [name])]

    def validate(self, work, names):
        """True when scripts/validate.sh --only secrets passes on the files; StepFailed when it cannot run."""
        listing = os.path.join(work, 'files.txt')
        with open(listing, 'w', encoding='utf-8') as handle:
            handle.write('\n'.join(names) + '\n')
        result = run(
            ['bash', 'scripts/validate.sh', '--path', rel_to(self.root, work), '--only', 'secrets', '--files', listing],
            cwd=self.root,
        )
        output = result.stdout + result.stderr
        if result.returncode == 0:
            return True
        if result.returncode == 1 and 'FAIL secrets' in output:
            return False
        last = (output.strip().splitlines() or [f'exit {result.returncode}'])[-1]
        raise StepFailed(f'the secret scan could not run (scripts/validate.sh: {last}); is Docker up?')

    def write_request(self, name, text, fields):
        """Writes a request in custom/requests/to-do/ and creates its entry through the index (scripts/index.py add,
        with its fields: summary, keywords, focus, ready), never over another file or a name the index knows (-2,
        -3...); returns its path. The index refuses: the file is removed and the step fails with the reason."""
        base = os.path.join(self.root, REQUESTS_TO_DO)
        os.makedirs(base, exist_ok=True)
        number = 1
        while True:
            stem = name if number == 1 else f'{name}-{number}'
            path = os.path.join(base, f'{stem}.md')
            # Taken: a file there, or a request of that name in the index (show exits 0); unreadable: add says why.
            if not os.path.lexists(path) and run_index(self.root, 'show', f'request:{stem}')[0] != 0:
                break
            number += 1
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        pairs = [f'{key}={json.dumps(value, ensure_ascii=False)}' for key, value in fields.items()]
        code, out = run_index(self.root, 'add', 'request', stem, *pairs)
        if code != 0:
            os.remove(path)
            last = (out.strip().splitlines() or [f'exit {code}'])[-1]
            raise StepFailed(f'the index refused the request {stem}: {scrub(last)}')
        self.state.setdefault('written', []).append(rel_to(self.root, path))
        return rel_to(self.root, path)

    def step_pending(self, item):
        """The pending-work request of a project: of a repository copied, what came with the copy to review; of a
        candidate taken as a project, what stays uncommitted and what its history holds (none: no request)."""
        where = item['dest']
        candidate = next((p for p, d in self.state.get('brought', {}).items() if d.get('dest') == f'projects/{where}'),
                         None)  # fmt: skip
        if candidate is not None:
            return self.candidate_pending(where, candidate)
        steps = [other for other in self.state['steps'] if other['kind'] == 'branch' and other['dest'] == where]
        copies = {c['source']: c['at'] for c in self.state.get('work', []) if c['dest'] == where}
        lines = [
            f'# Pending work of {where} from an older workspace',
            '',
            'Adjustment.',
            '',
            '**What:** the work in progress an older workspace left for this project, copied with it: finish it, move '
            'it to a request of its own, or drop it. Compare each with the base when you work on it.',
            '',
            '**Where:**',
            '',
        ]
        for source in self.state['pending_sources'].get(where, []):
            lines += source_lines(source, brought_of(steps), copies)
        for other in [s for s in steps if s.get('missing')]:
            lines.append(
                f'- Not brought: {code(other["ref"])} of {code(other["source"])} as {code(other["branch"])}: '
                f'{other["missing"]}'
            )
        for left in [w for w in self.state.get('left_worktrees', []) if w.get('dest') == where]:
            lines.append(f'- {code(left["source"])} (worktree): not copied, {left["why"]}')
        lines += ['', *self.copy_lines(where), '', '**Done when:** each item above is merged, in a request of its own, '
                  'or dropped by the person.', '', '**Effort:** medium; it depends on each item.', '']  # fmt: skip
        return self.write_pending(where, lines)

    def write_pending(self, where, lines):
        """Writes the pending-work request of a project (write_request): ready, its focus the project."""
        fields = {'summary': f'Pending work of {where} from an older workspace', 'keywords': ['import', 'pending-work'],
                  'focus': where, 'ready': True}  # fmt: skip
        return self.write_request(f'{today()}-{where.replace("/", "-")}-pending-work', '\n'.join(lines), fields)

    def copy_lines(self, where):
        """The lines of a pending-work request on the copy of a project: where everything is, and what was disabled
        in it and in the copies of its work clones, to restore by hand once reviewed."""
        lines = [
            f'`projects/{where}` is a copy of its source, whole: its `.git` with every ref, stash and object, its '
            'working tree with its uncommitted, untracked and ignored files; its worktrees and work clones are copied '
            f'under `projects/{IMPORTED}/{where}/`. Review each item there: the older workspace is not needed for it.'
        ]
        copied = self.state.get('copied', {})
        places = [f'projects/{where}'] + [c['at'] for c in self.state.get('work', []) if c['dest'] == where]
        disabled = []
        for place in places:
            facts = copied.get(place) or {}
            top = [h for h in facts.get('hooks') or [] if '/' not in h]
            nested = [h for h in facts.get('hooks') or [] if '/' in h]
            if top:
                hooks = ', '.join(code(h) for h in top)
                disabled.append(f'- `{place}`: the hooks {hooks}, moved to `.git/hooks{DISABLED}/`')
            if nested:
                hooks = ', '.join(code(h) for h in nested)
                disabled.append(f'- `{place}`: the hooks {hooks} (of a submodule or an inner git folder), each moved '
                                f'to the `hooks{DISABLED}/` beside its `hooks/`')  # fmt: skip
            disabled += self.link_lines(place)
            for said in facts.get('gitdirs') or []:
                disabled.append(f'- `{place}`: `{said.split(": ", 1)[0]}`: {said.split(": ", 1)[-1]}')
            if facts.get('excluded'):
                names = ', '.join(code(n) for n in facts['excluded'][:MAX_ENTRIES])
                disabled.append(f'- `{place}`: untracked and not ignored, never to commit, listed in its '
                                f'`.git/info/exclude`: {names}')  # fmt: skip
            if facts.get('tracked'):
                names = ', '.join(code(n) for n in facts['tracked'][:MAX_ENTRIES])
                disabled.append(f'- `{place}`: already tracked by its repository in the source, still tracked as they '
                                'were (the import commits none of them; a push needs them handled first): '
                                f'{names}')  # fmt: skip
            if facts.get('settings'):
                names = ', '.join(code(s.rsplit(' (', 1)[0]) + ' in ' + code(s.rsplit(' (', 1)[-1].rstrip(')'))
                                  for s in facts['settings'])  # fmt: skip
                disabled.append(f'- `{place}`: the settings {names}, each moved to the same file with `{DISABLED}` '
                                'after its name')  # fmt: skip
            if facts.get('objects'):
                disabled.append(f'- `{place}`: {facts["objects"]}')
            gone = [w['name'] for w in facts.get('worktrees', []) if not w['at']]
            if gone:
                disabled.append(
                    f'- `{place}`: the worktree entries {", ".join(code(g) for g in gone)} name no copy (gone, or not '
                    'imported); each points inside this copy, never at the older workspace: `git worktree prune` there '
                    'removes them'
                )
            for kind, label in (('unread', 'could not be read, not copied'), ('special', 'a socket or a device, '
                                                                                         'not copied')):  # fmt: skip
                if facts.get(kind):
                    disabled.append(f'- `{place}`: {", ".join(code(n) for n in facts[kind][:MAX_ENTRIES])} {label}')
        if disabled:
            lines += [
                '',
                'Not as in the source: what was disabled in the copy so that nothing of the older workspace runs here '
                '(restore a hook or a setting by hand once you have read it), and what could not be copied:',
                '',
                *disabled,
            ]
        return lines

    def link_lines(self, place):
        """The lines of a pending-work request on the links of a copy (place: its path from the workspace root) and of
        the places its links brought: each link with the target it had in the older workspace and the one it has now,
        and what was done (record_link)."""
        done = self.state.get('links_done', {})
        mine = sorted(k for k in done if k.startswith(place + '/'))
        brought = self.state.get('links_brought', {})
        ids = {m.group(1) for k in mine if (m := re.search(r'\((L-\d+)\)$', done[k]['how']))}
        for qid in sorted(ids):
            at = (brought.get(qid) or {}).get('at')
            mine += sorted(k for k in done if at and k.startswith(at + '/'))
        if not mine:
            return []
        out = [f'- `{place}`: its {len(mine)} link(s), each with the target it had in the older workspace and the one '
               'it has now (a link kept naming a place outside this workspace: review it):']  # fmt: skip
        for key in mine:
            item = done[key]
            now = code(item['now']) if item['now'] is not None else 'none'
            out.append(f'  - {code(key)}: {code(item["was"])} to {now}, {item["how"]}')
        return out

    def candidate_pending(self, where, path):
        """The pending-work request of a candidate taken as a project: what of its folder stays uncommitted (listed in
        its .git/info/exclude) or changed, and the findings of its history; no request when there is neither."""
        done = self.state['brought'][path]
        left, findings, modified = left_text(done.get('left') or {}), done.get('findings') or [], done.get('modified')
        hardened = hardening_text(done.get('hardened') or {})
        if not (left or findings or modified or hardened):
            return 'nothing to review: every file of the copy is committed'
        lines = [
            f'# Pending work of {where} from an older workspace',
            '',
            'Adjustment.',
            '',
            f'**What:** what the import of {code(os.path.join(self.state["source"], path))}, a folder with no '
            f'repository of its own, left in `projects/{where}` to review: its folder came whole, as it was, and only '
            'its selection was committed.',
            '',
            '**Where:**',
            '',
        ]
        if left:
            lines.append(f'- Not committed, kept as they are in the working tree and listed in `{done.get("exclude")}` '
                         f'(local files, never shown): {left}')  # fmt: skip
        if modified:
            lines.append(f'- Changed and not committed (its history has another version): '
                         f'{", ".join(code(m) for m in modified[:MAX_FILES])}')  # fmt: skip
        if hardened:
            lines.append(f'- Not as in the source, so that nothing of the older workspace runs or is reached from here '
                         f'(restore by hand once read): {hardened}')  # fmt: skip
        lines += self.link_lines(f'projects/{where}')
        if findings:
            lines.append(
                f'- Its history holds {len(findings)} finding(s) of the secret scan (gitleaks, values never shown): '
                f'{findings_text(findings, MAX_FILES)}. It came whole: the pre-push hook of a clone refuses these '
                'commits until they are handled (the history rewritten without them, or each secret rotated and '
                'allowed)'
            )
        lines += ['', '**Done when:** each item above is committed, moved, rewritten or dropped by the person.', '',
                  '**Effort:** medium; it depends on each item.', '']  # fmt: skip
        return self.write_pending(where, lines)

    def step_backlog(self, item):
        """The request of a backlog item kept: an idea (ready false) whose focus is its project, the original text under
        Requested."""
        question = next(q for q in self.state['questions'] if q['id'] == item['question'])
        file = question['evidence']['file']
        title = question.get('title') or question['evidence']['heading'] or os.path.splitext(os.path.basename(file))[0]
        hit = self.state.get('secrets', {}).get(question['id'])
        text = None if hit else read_text(file)
        if hit == 'secret':
            body = SECRET_NOTE
        elif text is None:
            body = UNREAD_NOTE
        else:
            body = text.rstrip('\n')
        lines = [f'# {title}', '', '## Requested', '']
        lines += [f'Imported from {code(file)} of an older workspace.', '', body]
        slug = kebab(title)[:60].strip('-') or 'item'
        fields = {'summary': title, 'keywords': ['import', 'backlog'], 'focus': question['answer'], 'ready': False}
        return self.write_request(f'{today()}-{slug}', '\n'.join(lines).rstrip('\n') + '\n', fields)

    def step_commit(self, item):
        """One commit of custom/ by path, exactly: the files of the POCs and tools of the custom route staged by their
        steps (never one left uncommitted), their index rows, the requests, the plan and the state; never pushed. The
        items of a type whose repository exists are committed in its work clone by the step repos."""
        custom = custom_repo(self.root)
        if custom is None:
            return 'custom/ is no git repository: nothing committed'
        custom = os.path.join(self.root, 'custom')
        paths = [os.path.relpath(os.path.join(self.root, p), custom) for p in self.state.get('custom_paths', [])]
        paths += [os.path.relpath(os.path.join(self.root, p), custom) for p in self.state.get('written', [])]
        if self.state.get('written'):
            paths.append(os.path.relpath(os.path.join(self.root, REQUESTS_INDEX), custom))
        paths += [os.path.relpath(self.path, custom)]
        if self.state.get('plan'):
            paths.append(os.path.relpath(os.path.join(self.root, self.state['plan']), custom))
        files = list(self.state.get('custom_files', []))
        result = f'custom/ committed ({len(paths) + len(files)} path(s)), not pushed'
        item.update(done=True, result=result, error=None)
        save(self.path, self.state)
        homes = self.state.get('homes', {})
        items = [s for s in self.state['steps'] if s['kind'] == 'files'
                 and homes.get(HOMES[s['take']].split('/')[1], {}).get('route') != 'clone']  # fmt: skip
        brought = f', {len(items)} POC(s) and tool(s) with their index rows' if items else ''
        message = (
            'docs(requests): import the work of an older workspace\n\n'
            f'- {len(self.state.get("written", []))} request(s) of its pending work and backlog{brought}, and the '
            f'import plan of {os.path.basename(self.state["source"])} (scripts/workspace-import.py)\n\n'
            f'{MARK}\n'
        )
        listing = '\0'.join(paths + files) + '\0'
        committed = run(['git', '-C', custom, 'add', '--', *paths])
        if committed.returncode == 0:
            # The files of the POCs and tools were staged by their steps: only those paths, read literally.
            message_file = os.path.join(self.temp('message'), 'message.txt')
            with open(message_file, 'w', encoding='utf-8') as handle:
                handle.write(message)
            committed = run(['git', '-C', custom, '--literal-pathspecs', 'commit', '-q', '-F', message_file,
                             '--pathspec-from-file=-', '--pathspec-file-nul'], stdin=listing)  # fmt: skip
            remove_tree(os.path.dirname(message_file))
        if committed.returncode != 0:
            item.update(done=False, result='')
            save(self.path, self.state)
            last = ((committed.stdout + committed.stderr).strip().splitlines() or ['git failed'])[-1]
            raise StepFailed(f'the commit of custom/ failed: {last}')
        return result

    def step_repos(self, item):
        """The POCs and tools brought, in the repository of their type, per type of its dests (custom/<type>/<name>;
        the route Apply.home chose, custom when none was recorded): custom route, scripts/custom-repos.sh apply
        custom/<type> (never its logic here) makes the repository of the type from the history of custom/ (the items
        on its developer, main on the same commit), custom/ ignoring it, what custom/ left uncommitted listed in its
        .git/info/exclude; clone route, one commit in the work clone of the type, by path, its hooks pushing its branch
        as for any work, and the items enter developer by the person's /merge of that work. A second run changes
        nothing. The state, this step done, is then committed by path in custom/, so custom/ is left clean."""
        custom = custom_repo(self.root)
        homes = self.state.get('homes', {})
        kinds = sorted({dest.split('/')[1] for dest in item['dests']})
        made, results = [], []
        for kind in kinds:
            names = sorted(os.path.basename(d) for d in item['dests'] if d.split('/')[1] == kind)
            home = homes.get(kind, {'route': 'custom'})
            if home['route'] == 'custom':
                if custom is None:
                    results.append(f'custom/{kind}: custom/ is no git repository, the items stay folders of it')
                else:
                    made.append(kind)
                continue
            results.append(self.commit_clone(kind, home, names))
        if made:
            applied = run(['bash', 'scripts/custom-repos.sh', 'apply', *(f'custom/{k}' for k in made)], cwd=self.root)
            if applied.returncode != 0:
                last = ((applied.stderr + applied.stdout).strip().splitlines() or [f'exit {applied.returncode}'])[-1]
                raise StepFailed(f'scripts/custom-repos.sh apply failed: {scrub(last)}')
            for line in applied.stdout.splitlines():
                if line.startswith(('tags:', 'kept:', 'attention:')):
                    print(scrub(line))
            results.insert(0, f'{", ".join(f"custom/{k}" for k in made)}: the repository of its type, ignored by '
                              'custom/; nothing pushed')  # fmt: skip
        result = '; '.join(results)
        item.update(done=True, result=result, error=None)
        save(self.path, self.state)
        if custom is None:
            return result
        message = (
            'docs(requests): record the POCs and tools of the import in the repositories of their types\n\n'
            f'- {", ".join(item["dests"])}\n\n{MARK}\n'
        )
        committed = run(['git', '-C', custom, 'commit', '-q', '-F', '-', '--', os.path.relpath(self.path, custom)],
                        stdin=message)  # fmt: skip
        if committed.returncode != 0:
            item.update(done=False, result='')
            save(self.path, self.state)
            last = ((committed.stdout + committed.stderr).strip().splitlines() or ['git failed'])[-1]
            raise StepFailed(f'the commit of the state in custom/ failed: {scrub(last)}')
        return result

    def commit_clone(self, kind, home, names):
        """The one commit of the items of a type in its work clone (chore(<kind>): import <names> from an older
        workspace), by path, exactly the paths their steps staged, read literally; done already when the clone's
        last commit has that subject. Its hooks push the branch, after the secret scan, where the clone's remote is:
        the remote of the repository of the type, else that repository itself. Returns the result line, naming the
        /merge of the work."""
        clone = os.path.join(self.root, '.work', 'clones', home['work'], f'custom--{kind}')
        subject = f'chore({kind}): import {", ".join(names)} from an older workspace'
        where = f'.work/clones/{home["work"]}/custom--{kind}'
        after = f'it enters custom/{kind} by /merge of the work {home["work"]}'
        if self.git_ok(clone, 'log', '-1', '--format=%s').strip() == subject:
            return f'{where}: committed already on {home["branch"]}; {after}'
        paths = list(self.state.get('clone_files', {}).get(kind, []))
        message = (
            f'{subject}\n\n- The POCs and tools of {os.path.basename(self.state["source"])}, an older workspace, with '
            f'their index rows (scripts/workspace-import.py)\n\n{MARK}\n'
        )
        message_file = os.path.join(self.temp('message'), 'message.txt')
        with open(message_file, 'w', encoding='utf-8') as handle:
            handle.write(message)
        committed = run(['git', '-C', clone, '--literal-pathspecs', 'commit', '-q', '-F', message_file,
                         '--pathspec-from-file=-', '--pathspec-file-nul'], stdin='\0'.join(paths) + '\0')  # fmt: skip
        remove_tree(os.path.dirname(message_file))
        if committed.returncode != 0:
            last = ((committed.stdout + committed.stderr).strip().splitlines() or ['git failed'])[-1]
            raise StepFailed(f'the commit of the work clone of custom/{kind} failed: {scrub(last)}')
        pushed = 'aiwp: pushed' in committed.stdout + committed.stderr
        return f'{where}: committed on {home["branch"]}' + (', pushed by its hook' if pushed else '') + f'; {after}'


def parse_args(argv):
    """The parsed command line."""
    parser = argparse.ArgumentParser(
        prog='workspace-import.py',
        description=__doc__.split('\n\n', 1)[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split('\n\n', 1)[1],
    )
    parser.add_argument('--state', help='the state file (default: the latest custom/migrations/import-*.json)')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('scan').add_argument('folder')
    commands.add_parser('questions').add_argument('--json', action='store_true')
    answer = commands.add_parser('answer')
    answer.add_argument('args', nargs='*', metavar='<id> <value> | <id>...')
    answer.add_argument('--title')
    answer.add_argument('--name', help='the destination name of a candidate taken (C-n)')
    answer.add_argument('--kind', help='a round: the candidates (C-n) taken as poc, tool or project')
    for name in ('skip', 'include'):
        commands.add_parser(name).add_argument('project')
    commands.add_parser('plan')
    commands.add_parser('apply').add_argument('--yes', action='store_true')
    commands.add_parser('status')
    args = parser.parse_args(argv)
    if args.command == 'answer' and args.kind is None and len(args.args) != 2:
        parser.error('answer takes <id> <value>, or --kind <kind> <id>...')
    if args.command == 'answer' and args.kind is not None and (args.title is not None or args.name is not None):
        parser.error('--title and --name are not for a round: answer <C-n> <kind> --name <name>')
    return args


def main(argv=None, root=ROOT):
    """Runs one command; returns the exit code."""
    args = parse_args(argv)
    try:
        if args.command == 'scan':
            cmd_scan(root, args.folder)
            return 0
        path, state = load(root, args.state)
        if args.command == 'questions':
            cmd_questions(state, args.json)
        elif args.command == 'answer' and args.kind is not None:
            cmd_round(root, state, args.kind, args.args)
            save(path, state)
        elif args.command == 'answer':
            cmd_answer(root, state, *args.args, args.title, args.name)
            save(path, state)
        elif args.command in ('skip', 'include'):
            cmd_mark(root, state, args.project, args.command == 'skip')
            save(path, state)
        elif args.command == 'plan':
            cmd_plan(root, path, state)
        elif args.command == 'apply':
            return cmd_apply(root, path, state, args.yes)
        else:
            cmd_status(root, path, state)
        return 0
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

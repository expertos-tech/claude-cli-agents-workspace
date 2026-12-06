"""The index of the requests and plans of a data root: one index.json per collection folder, written only by this
script, which moves each file to the folder of its status in the same operation, answers the queries and checks the
invariants.

Usage: python3 -I -B scripts/index.py --root <data root> [--group-alias <from>=<to>]... <command> [args]
       python3 -I -B <absolute path>/scripts/index.py merge-driver %O %A %B %P     (run by git only)
       python3 -I -B scripts/index.py --help

--root <data root>   the folder holding the collections: custom/ in a workspace (bash scripts/aiwp-cmds.sh index),
                     maintainers/ in the maintenance repository (bash tests/caw-work.sh index). Given once.
--group-alias <f>=<t> the focus <f> counts as the group <t> in next and list --group (the maintenance passes all=prod).

Collections, under the data root, each with its index.json at its own root ({"version": 1, "items": [...]}), created
by the first write that needs it (a missing index is an empty collection):
  requests/   status folders to-do/ doing/ dev/ qa/ main/
  plans/      status folders planning/ promoted/
  archive/    requests/ and plans/ (status archived, by kind) and dropped/ (status dropped)
An item is a *.md file directly inside a status folder; a file at the root of a collection (README.md) is not one.
Its entry's path is relative to the folder above the data root (maintainers/requests/doing/x.md). The fields are
those of scripts/index.schema.json, which the script reads and validates (type, enum, required, properties,
additionalProperties, items, pattern, maxItems, minimum, $ref). history holds one entry per change, in UTC:
{"at": "YYYY-MM-DDTHH:MM:SSZ", "event": "status"|"step"|"effort", "from": ..., "to": ..., "step": <id, step and effort
only>}; a creation is {"event": "status", "from": null, "to": <first status>}.

Names: x, x.md, request:x or plan:x. Without the kind, a name both a plan and a request have is a usage error. A name
is unique per kind across the three collections.

Transitions (anything else is refused, naming the allowed ones):
  request  (new) -> to-do; to-do -> doing | dev | dropped; doing -> to-do | dev; dev -> qa; qa -> main;
           main -> archived
  plan     (new) -> planning; planning -> promoted | dropped; promoted -> archived

Commands:
  list [--status <s>[,<s>]] [--kind request|plan] [--group <g>] [--archive] [--json]
        One line per item, "kind:name  status  path  summary", sorted by kind and name; the archive only with
        --archive (or a --status of it). "items: none" when nothing matches.
  show <name> [--json]
        The fields of the index, one "field: value" line each, then "---" and the file's content. Archived items too.
        A request with repos also gets, read from git and never stored, one "repo: <repo> <sha> tag <tag>|no tag
        yet" line per entry (the oldest version tag holding its sha, as reached reads it), and, in dev or qa, one
        "missing: <repo> (...), ...: it stays in <status> until every one is in <qa|main>" line naming the
        repositories that do not hold it yet (reached). --json adds "repos": [{name, sha, tag, state}].
  find <word>... [--archive]
        The items whose name, summary and keywords hold every word (case aside), in the line format of list. No hit:
        says so in one line, then searches the content of the indexed files and prints each item whose file holds
        every word, with its first line holding one of them.
  next [<group>] [--all] [--json]
        The request to run next, per group (focus, after --group-alias; no focus: the group -). Eligible: a request in
        to-do, ready true, every required after satisfied (that request in dev, qa or main, or archived; never
        dropped, never missing) and no notWith with a request in doing, whichever side lists the other, across
        groups. Order among the eligible of a group: round ascending (none last), then priority high, medium, low
        (none: medium); within the same round and priority, an item never comes before a suggested predecessor
        eligible there too; then created, then name. Prints "<group>  kind:name  status  path  summary": the first
        of each group with a request in to-do ("<group>  none" when none is eligible), of <group> alone, or with
        --all every eligible one in order.
  add <kind> <name> [--file <path>] [<field>=<value>...]
        A new item, status to-do (request) or planning (plan), created and since today, its creation in history. The
        file must already be <collection>/<status>/<name>.md, or --file (a file inside the data root) moves there.
  set <name> <field>=<value>... [--step <id>]
        Changes planning and content fields: summary keywords focus criticality priority, and for a request ready
        type round after notWith branch plan repos steps, for a plan request; on an archived item only reason and by.
        by= on a dropped request also moves every after and notWith reference to it in requests/ to that item, as
        drop --by does (printed as "referenced by:"), so a drop can be the move alone and its reason and substitute a
        write of their own. status, path, since, history, kind, name and created are refused (move, drop and archive
        change them).
        --step <id>: status= and effort= of that step, each change appended to history (event step or effort).
  move <name> <status> [--request <request>]
        Moves an item within its collection: status, path, since, one history entry, and the file. to-do -> doing
        checks the eligibility of next (refused naming what fails); planning -> promoted needs --request, an existing
        request, stored in request. dropped and archived are refused: drop and archive.
  drop <name> [--reason <text>] [--by <name>]
        A request in to-do or a plan in planning goes to archive/dropped/: its entry leaves its index for the
        archive's (status dropped), with --reason and --by stored. Never refused for the items that reference it:
        prints them; with --by every after and notWith reference to it in requests/ moves to that item.
  archive [--plans|--requests] [--days <n>]
        The requests in main and the plans promoted since more than <n> days (default 7) go to archive/requests/ and
        archive/plans/ (status archived); prints them. Nothing to archive: says so and writes nothing.
  progress <name> [--json]
        A request's steps from the index and its history: one line per step "<id>  <status>  <effort>  <model>
        <time>", the time only when history has it (a step done: from its last start, the step event to doing, to its
        done; the step doing: since its start, "so far"), the current step (the one doing, else the first not done),
        the effort done over the total in units (low 1, medium 2, high 3) and the percent, the time running (the steps
        done plus the current one), and the forecast: the time per unit of the steps done with their start and end in
        history, times the units left; none such: "forecast: no basis yet"; every step done: "forecast: nothing
        left". Read only.
  eligible <name>
        Whether a request may start now, by the rules of next: "eligible: request:<name>" (exit 0) or "not eligible:
        request:<name>: <each reason>" (exit 1: a required after not in dev, qa, main or archived, named; ready not
        true; a notWith in doing; not in to-do). Before it, one "warning: suggested <x> is <status>: <name> runs out of
        that order" line per suggested after still in to-do or doing. Read only.
  history <name> [--git]
        One line per history entry: "<at>  <event>[ <step>]  <from> -> <to>" (- for null). --git adds the short sha
        and date of the commit that first held the entry in an index of the data root (read only); outside a git
        work tree it says so.
  reached qa|main [--at <repo>=<revision>[,...]] [--workspace <dir>] [--json]
        Read only, from git: per request in the status a promotion moves from (dev for qa, qa for main), sorted by
        name, whether its code is in the branch: "request:<name>  reached <branch>" when the sha of every entry of
        its repos is an ancestor of <branch> of that repository (origin/<branch> or the local one; --at: of the
        revision given for that repository instead, the candidate a production takes), else "request:<name>  stays:
        <repo> (not in <branch> yet | no such repository or commit here), ..." (no repos: "stays: no repos
        recorded"). A repository of repos is projects/<name> under the workspace (default: the folder above the
        data root), else <name> itself (custom, custom/pocs/<x>, custom/tools/<x>); one with no developer or no qa
        is outside the git flow and neither holds a request back nor moves it, so a request needs at least one
        repository of the flow. /promote qa and /promote main move the ones reached (scripts/lib/index-driver.sh
        index_promote_commit). The tag of a repository, here and in show, is the oldest version tag holding the sha
        (<prefix>X.Y.Z or <prefix>X.Y.Z-rc.N, the one fewest commits after it): never stored in the index.
  check
        The invariants, one "FAIL <id>: <detail>" line per failure, else OK:
          entry-file     every entry has its file
          file-entry     every file of a status folder has its entry
          folder-status  the path of an entry is the folder of its status
          unique         kind and name unique across the collections, and every path
          reference      plan, request, after, notWith and by resolve, in the collections or the archive
          schema         the index and each entry are valid against index.schema.json
          transition     the last status event of history is an allowed transition to the current status
          cycle          no cycle in the required afters
          steps          a request in to-do or doing: the ids of its "### stepN:" headings in the section
                         "11. Steps and effort" are the ids of steps, in order (both none is fine)
  shape <commit> <name>... [--to <status>] [--set <field>[,<field>...]] [--edited] | shape <commit> <name>... --add
        Read only: whether a commit of the git repository holding the data root, against its one parent, is the
        operation on those items and nothing else, compared field by field (a commit of an operation is checked
        before it is pushed: bash scripts/aiwp-cmds.sh open --request, close --discard, /merge's merged). Every path
        it changes is an index.json of the data root or a file of a named item; every other entry of every index,
        and each index's fields besides items, is equal. Each named item:
          a move (its status changed): only status, path, since and history differ, the status change an allowed
          transition (to --to when given), each path the folder of its status, since a date, history the parent's
          plus one entry at its end, {"at", "event": "status", "from": <old>, "to": <new>} and nothing else; its
          file renamed from the old path to the new, a regular file both sides with its content 100% equal (the
          same blob);
          --set <fields>: those fields may change too (/merge's repos); --edited: the file's content may change (a
          commit of content, /merge's Execution block), never its mode; with no status change, one of the two is
          needed and status, path, since and history stay as they were;
          --add: a new item, no entry in the parent, its entry in its first status with its creation alone in
          history, its file added at its path (open's commit of a request written by hand).
        Prints "shape: ok <sha> (<items>)" (exit 0), or "refused: <sha> is not that operation alone:" and one
        "FAIL shape: <difference>" line per difference (exit 1). A merge commit, or one with no parent, is refused.
  migrate --repo <name> [--base <ref>] [--answers <file>] [--theirs]
        The maintenance's one move to the index (bash tests/caw-work.sh index migrate ...), deterministic and
        idempotent: it reads the old layout (requests/*.md, requests/doing/, qa/, done/, plans/*.md, the tables and
        Round lines of requests/README.md and plans/README.md, the header lines) and git, writes only under the data
        root and never commits: the session commits its result as one commit. Every file move is a rename with its
        content as it is, but for the lines below. --repo names the repository a delivered request's sha is recorded
        for (repos: [{name, sha}]): the name the merges record and reached --at reads, claude-cli-agents-workspace
        in the maintenance. What it writes:
          requests/*.md -> to-do/ (ready: its README table, Ready true, Ideas false; else its **State:** ready or
          idea), doing/ stays (branch: its start commit "start <x> in <branch>", else the one remote branch
          origin/<type>/<name>; type: the branch's prefix), qa/ -> dev/, or qa/ or main/ when a candidate
          (X.Y.Z-rc.N) or a final (X.Y.Z) version tag holds its sha, done/ -> main/, or archive/dropped/ when its
          README row says incorporated into, absorbed into, folded into or replaced by (by: the last request the row
          names; reason: the row); plans/*.md -> planning/ (a row of the README's pending table, or a status line
          saying draft or ready) or promoted/ (request: the first request its README row or status line names);
        the index of each collection, every entry with: summary (the file's first heading, without "Functional
          request:", "Feature:", "Adjustment:" or "Fix:"), created (the first commit of a file of its name in a
          folder of its collection, old or new), since and
          history (its creation at that commit, then the allowed transitions to its status at the commit that
          brought the file where it is), round (README), criticality of a plan (README or its status line), plan of
          a request ("design" before a plans/<x>.md in its header or README row, else the plan whose request it is),
          repos of a delivered request ([{"name": --repo, "sha": ...}]: on the first-parent line of --base, default
          origin/developer else developer, the first commit that brought its file to requests/qa/, done/, dev/ or
          main/, the merged side of a merge), and after and notWith (below);
        the header lines removed: a request's **Project:** and **State:** sentences, a plan's Status: and
          Criticality: sentences (each from its label to the first period followed by a space or the paragraph's
          end, in the paragraphs before the first level-2 heading; a paragraph left empty goes), and anywhere
          outside a fence a line "Published in qa <tags>", "Released in <tag>..." or "Merge into developer pending.";
        in the two READMEs, every section (a heading and its lines up to the next heading) whose own lines hold a
          table with a column Request or Plan, or the list of rounds ("N. **Round M"); the rest stays.
        Dependencies, of a request not dropped, from its header and its README note: "after", "runs after",
        "needs" and "depends on" followed by backticked names (after), "before" (the named request comes after this
        one), "never at the same time as" (notWith). A part <x>-part-N comes after <x>-part-(N-1), required.
        Never invented: what it cannot determine is an open question, and while one is open (or a problem: an
        indexed item whose file is nowhere or in two places, a file out of its place that no allowed transition
        explains, an archive file with no entry) it writes nothing, prints one "problem: ..." line per problem and
        one "open <id>: <question> -- suggested: <answer>" line per question, and exits 1. The answers go in a JSON
        file outside the data root, {"<id>": "<answer>", ...}, given by --answers:
          after:<request>:<name>      required | suggested | none | <request> required|suggested (a name that is
                                      no request needs the last form); suggested: suggested when already broken
                                      (it started or was delivered while the other is not), required when its text
                                      says "(required", else suggested
          notWith:<request>:<name>    <request> | none (a name that is no request)
          created:<kind>:<name>       YYYY-MM-DD (a file with no commit)
          plan:<name>                 planning | promoted <request> | dropped [<reason>] (a plan naming no request,
                                      not pending)
          sha:<name>                  <commit> | none (a delivered request with no merge on the base: none leaves it
                                      in dev with no repos until a later run finds the merge)
          branch:<name>               <branch> | none (a request in doing)
          done:<name>                 main | dropped [<by>] (a request of done/ whose row says neither)
          ready:<name>                true | false (a request in to-do with no row and no **State:**)
          field:<kind>:<name>:<field> a value as set takes it, for any field set changes (focus, type, priority...)
        Once an item is in the index, a run keeps its fields and never asks about it again; it only reflects where
        its file went: back to its path when the old layout says the same status, else a move by the allowed
        transitions, now (to-do -> doing, doing -> to-do, doing or to-do -> dev and on), a delivered request getting
        its sha. A delivered request with no repos gets the sha once git gives it; a plan in planning whose README
        row or status line comes back naming a request is promoted. Nothing left to do: "already: ..." (exit 0).
        The result must pass check, else nothing is written. Printed: "migrated: ...", then one line per move, edited
        file, README, filled sha, the optional fields left unset, and the answers not used.
        --theirs: first resolves a merge in progress (the sync below): every conflicted path under the data root
        takes the side the merge brings (its content, staged; that side has none: removed); conflicts outside the
        data root are left to the person. Then an indexed item whose file the merge brought back at an old path
        (developer changed it, the migration had moved and edited it: a change against a deletion) keeps that one:
        the file at its index path goes, and the one brought moves there. Without it, a conflicted path under the
        data root refuses the run.
        The sync with developer, after every merge that brought changes to requests/ or plans/ while developer
        keeps the old layout, and once more right before the merge into developer, in the work clone:
          1. bash tests/caw-work.sh run <work> -- git fetch origin
          2. bash tests/caw-work.sh run <work> -- git merge --no-ff -m "Merge origin/developer into <branch>"
             origin/developer
          3. bash tests/caw-work.sh index migrate --repo claude-cli-agents-workspace --answers <file> --theirs (run
             in the clone): a file the migration changed takes developer's side (a content conflict, a rename on
             both sides, a rename against a deletion), then the run indexes what is new (a request added at
             requests/*.md, a row added), reflects what moved (a request started on developer, now in doing/; one
             merged there, now in qa/) and keeps every field it already holds; its open questions, answered in the
             same answers file, then run again.
          4. bash tests/caw-work.sh run <work> -- git add -A maintainers, then git commit --no-edit (the merge, with
             the run's result); a merge that went through with no conflict: run step 3 all the same and commit its
             result as its own commit.

The merge driver (git's merge driver aiwp-index, scripts/lib/index-driver.sh):
  merge-driver <base> <ours> <theirs> <path>
        The structured merge of one index.json, run by git (%O %A %B %P) whenever both sides of a merge changed it,
        with or without a text conflict, only with no --root (a wrapper that passes one never reaches it). Declared
        by a .gitattributes line "<index.json> merge=aiwp-index" (this repository: maintainers/requests/, plans/ and
        archive/; the custom layer: requests/, plans/ and archive/, written by aiwp new) and configured in the
        repository's own git config, merge.aiwp-index.name and merge.aiwp-index.driver = python3 -I -B '<absolute
        path of this script>' merge-driver %O %A %B %P: by bash scripts/aiwp-cmds.sh open in every clone, new or
        reused, by scripts/setup-claude.sh in custom/, and by tests/caw-work.sh open in the maintenance's clones.
        Records match by kind and name, never as lines; only each side's differences apply: an addition, a deletion,
        a field change; a change both sides made alike enters once. A move (status, path, since, history) is one
        unit, entering whole or not at all; the histories of the two sides merge as the base plus each side's
        appended entries, ordered by their at, an entry both appended once. It stops, as a conflict, on: the same
        field of a record changed two ways; a record changed on one side and removed from this index on the other
        (deleted, or moved to another collection: archived, dropped); two different transitions of one item (each
        side moved it, or appended its own status change); a history whose base entries a side rewrote; a side that
        is not an index. The result is written as every write (sorted, indented) and must pass what its own file can
        show of check (schema, unique, transition); the full check, files against entries, runs after the merge
        (below). A conflict leaves ours as it was, exits 1 (git marks the path conflicted) and prints on stderr one
        line per record and field ("<kind>:<name>: ..."): a person resolves it, never the model.
  Git falls back to a plain text merge, with no error, when the driver is declared and not configured. So the flow
  merges of a work branch (scripts/aiwp-gate.sh phase 1; the maintenance's bash tests/caw-work.sh run <work> -- git
  merge and its way down) first refuse, merging nothing, when a path changed on either side since the merge base has
  the attribute merge=aiwp-index and merge.aiwp-index.driver is not configured there, naming the configuration and
  the command that writes it; and after the merge they run check on the data root of each such index
  (<data root>/<collection>/index.json) and fail on a failure.

Values of <field>=<value>: JSON when they parse as JSON (lists, objects, numbers, true, false, null), else the text;
null removes the field.

Writes. Every write (add, set, move, drop, archive) computes the new state in memory, checks it with the files where
they would be, and is refused, writing nothing, when the result has a failure the indexes did not have before. An
index is written whole, indented, one field per line, items sorted by kind and name, UTF-8, through a temporary file
and a rename, and only when it still holds what was read: changed meanwhile (another session), the write is refused
and nothing is written. The indexes are written first, then the files move (on the filesystem only: the caller stages
and commits by path; git is only read, by history --git, but by migrate --theirs, which stages the resolution of a
merge). The same operation run again completes an interrupted one (an index written and its file not moved, a file
moved and its index not written, an entry in both indexes) without a second history entry; a completed one says
"already" and exits 0.

Environment: AIWP_INDEX_NOW=<YYYY-MM-DDTHH:MM:SSZ> replaces the clock (tests).
Exit codes: 0 ok (merge-driver: merged); 1 a refused operation, a failed check, an unreadable index or a merge
conflict; 2 usage error (an unknown or ambiguous name included).

Examples:
  python3 -I -B scripts/index.py --root custom next
  python3 -I -B scripts/index.py --root custom list --status to-do,doing
  python3 -I -B scripts/index.py --root custom find invoice export
  python3 -I -B scripts/index.py --root custom add request invoice-export summary="Export invoices as CSV" \\
      ready=true focus=billing
  python3 -I -B scripts/index.py --root custom move invoice-export doing
  python3 -I -B scripts/index.py --root custom set invoice-export --step step1 status=done
  python3 -I -B scripts/index.py --root custom drop plan:old-export --reason "absorbed" --by invoice-export
  python3 -I -B scripts/index.py --root maintainers --group-alias all=prod next prod --all
  python3 -I -B scripts/index.py --root maintainers migrate --repo claude-cli-agents-workspace --answers ../answers.json
"""

import copy
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(HERE, 'index.schema.json')
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
INDEX = 'index.json'
VERSION = 1
COLLECTIONS = ('requests', 'plans', 'archive')
KINDS = ('request', 'plan')
ACTIVE = {'request': 'requests', 'plan': 'plans'}
STATUSES = {'request': ('to-do', 'doing', 'dev', 'qa', 'main'), 'plan': ('planning', 'promoted')}
ARCHIVE_STATUSES = ('archived', 'dropped')
ALL_STATUSES = STATUSES['request'] + STATUSES['plan'] + ARCHIVE_STATUSES
INITIAL = {'request': 'to-do', 'plan': 'planning'}
# The one table of the allowed transitions: from (None: the creation) -> the statuses it may go to.
TRANSITIONS = {
    'request': {
        None: ('to-do',),
        'to-do': ('doing', 'dev', 'dropped'),
        'doing': ('to-do', 'dev'),
        'dev': ('qa',),
        'qa': ('main',),
        'main': ('archived',),
    },
    'plan': {None: ('planning',), 'planning': ('promoted', 'dropped'), 'promoted': ('archived',)},
}
# The status an item has when archive takes it.
ARCHIVE_FROM = {'request': 'main', 'plan': 'promoted'}
# A required after is satisfied by a request in one of these.
SATISFIED = ('dev', 'qa', 'main', 'archived')
DEFS = {
    ('requests', 'request'): 'request',
    ('plans', 'plan'): 'plan',
    ('archive', 'request'): 'archivedRequest',
    ('archive', 'plan'): 'archivedPlan',
}
SETTABLE = {
    'request': ('summary', 'keywords', 'focus', 'criticality', 'priority', 'ready', 'type', 'round', 'after',
                'notWith', 'branch', 'plan', 'repos', 'steps'),
    'plan': ('summary', 'keywords', 'focus', 'criticality', 'priority', 'request'),
}  # fmt: skip
ARCHIVE_SETTABLE = ('reason', 'by')
MOVED = ('status', 'path', 'since', 'history')
FIXED = ('kind', 'name', 'created')
STEP_SETTABLE = {'status': 'step', 'effort': 'effort'}
FIELD_ORDER = ('kind', 'name', 'path', 'status', 'summary', 'keywords', 'created', 'since', 'history', 'focus',
               'criticality', 'priority', 'ready', 'type', 'round', 'after', 'notWith', 'branch', 'plan', 'request',
               'repos', 'steps', 'reason', 'by')  # fmt: skip
HISTORY_ORDER = ('at', 'event', 'from', 'to', 'step')
STEP_ORDER = ('id', 'profile', 'model', 'effort', 'status')
CHECK_IDS = (
    'entry-file',
    'file-entry',
    'folder-status',
    'unique',
    'reference',
    'schema',
    'transition',
    'cycle',
    'steps',
)
PRIORITY_RANK = {'high': 0, 'medium': 1, 'low': 2}
NAME_RE = re.compile(r'(?!.*\.md$)[A-Za-z0-9][A-Za-z0-9._-]*')
NOW_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
SECTION_RE = re.compile(r'^(#{1,6})\s+11\.\s+Steps and effort\s*$', re.IGNORECASE)
HEADING_RE = re.compile(r'^(#{1,6})\s')
STEP_RE = re.compile(r'^###\s+(step[0-9]+):')
DEFAULT_DAYS = 7
# The units of effort of a step, for the progress of a request.
EFFORT_WEIGHT = {'low': 1, 'medium': 2, 'high': 3}
# The promotions of the git flow: the branch a request reaches -> the status it moves from (to the branch's name).
PROMOTION = {'qa': 'dev', 'main': 'qa'}
# The states of a repository that hold a request back from a promotion.
HELD = ('missing', 'not found')
# A version tag of any series: <prefix>X.Y.Z, or a candidate <prefix>X.Y.Z-rc.N.
VERSION_TAG_RE = re.compile(r'[A-Za-z]*(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-rc\.[0-9]+)?')


class Usage(Exception):
    """A usage error: exit 2."""


class Refused(Exception):
    """A refused operation or a failed check: exit 1."""


class Context:
    """The data root, the clock, the group aliases and the schema of one run."""

    def __init__(self, root, aliases, now, schema):
        """Keeps the absolute data root, its folder name and parent, the aliases, now and today, and the schema."""
        self.root = os.path.abspath(root)
        self.top = os.path.basename(self.root)
        self.parent = os.path.dirname(self.root)
        self.aliases = aliases
        self.now = now
        self.today = now[:10]
        self.schema = schema

    def index_file(self, coll):
        """The index file of a collection."""
        return os.path.join(self.root, coll, INDEX)

    def absolute(self, rel):
        """The absolute path of a path relative to the folder above the data root."""
        return os.path.join(self.parent, *rel.split('/'))

    def group(self, item):
        """The group of an item: its focus after the aliases, - with none."""
        focus = item.get('focus')
        if not isinstance(focus, str) or not focus:
            return '-'
        return self.aliases.get(focus, focus)


# ---------------------------------------------------------------------------------------------------------------------
# Paths and files


def folder_of(kind, status):
    """The folder of a status, relative to the data root; None for a status the kind does not have."""
    if kind in STATUSES and status in STATUSES[kind]:
        return f'{ACTIVE[kind]}/{status}'
    if kind in ACTIVE and status == 'archived':
        return f'archive/{ACTIVE[kind]}'
    if kind in ACTIVE and status == 'dropped':
        return 'archive/dropped'
    return None


def collection_of(kind, status):
    """The collection an item of that kind and status lives in."""
    return 'archive' if status in ARCHIVE_STATUSES else ACTIVE[kind]


def expected_path(ctx, kind, name, status):
    """The path an item must have, relative to the folder above the data root; None for an unknown status."""
    folder = folder_of(kind, status)
    return None if folder is None else f'{ctx.top}/{folder}/{name}.md'


def status_folders():
    """Every status folder, relative to the data root."""
    folders = [f'{ACTIVE[k]}/{s}' for k in KINDS for s in STATUSES[k]]
    return folders + ['archive/requests', 'archive/plans', 'archive/dropped']


def scan_files(ctx):
    """The item files on disk: {path relative to the folder above the data root: absolute path}."""
    files = {}
    for folder in status_folders():
        directory = os.path.join(ctx.root, *folder.split('/'))
        if os.path.islink(directory) or not os.path.isdir(directory):
            continue
        for entry in os.scandir(directory):
            if entry.name.endswith('.md') and not entry.is_dir(follow_symlinks=False):
                files[f'{ctx.top}/{folder}/{entry.name}'] = entry.path
    return files


def read_text(path):
    """The text of a file, or None when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def read_raw(path):
    """The bytes of a file, None when it does not exist."""
    try:
        with open(path, 'rb') as handle:
            return handle.read()
    except FileNotFoundError:
        return None


# ---------------------------------------------------------------------------------------------------------------------
# The schema subset


def json_type(value, name):
    """True when the value has the JSON Schema type name (a bool is never an integer or a number)."""
    checks = {
        'string': lambda v: isinstance(v, str),
        'integer': lambda v: isinstance(v, int) and not isinstance(v, bool),
        'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        'boolean': lambda v: isinstance(v, bool),
        'array': lambda v: isinstance(v, list),
        'object': lambda v: isinstance(v, dict),
        'null': lambda v: v is None,
    }
    return checks[name](value)


def same_json(a, b):
    """True when two JSON values are equal with the same types (1 is not true)."""
    return type(a) is type(b) and a == b


def resolve_ref(schema, ref):
    """The definition a $ref of the form #/$defs/<name> points to."""
    prefix = '#/$defs/'
    if not ref.startswith(prefix) or ref[len(prefix) :] not in schema.get('$defs', {}):
        raise Refused(f'index.schema.json: unsupported $ref {ref}')
    return schema['$defs'][ref[len(prefix) :]]


def validate(value, rule, schema, where):
    """The errors of the value against the rule, in the subset the script uses; each "<where>: <problem>"."""
    errors = []
    if '$ref' in rule:
        errors += validate(value, resolve_ref(schema, rule['$ref']), schema, where)
    if 'type' in rule:
        names = rule['type'] if isinstance(rule['type'], list) else [rule['type']]
        if not any(json_type(value, n) for n in names):
            return errors + [f'{where}: expected {" or ".join(names)}, got {json.dumps(value, ensure_ascii=False)}']
    if 'enum' in rule and not any(same_json(value, e) for e in rule['enum']):
        allowed = ', '.join(json.dumps(e) for e in rule['enum'])
        errors.append(f'{where}: {json.dumps(value, ensure_ascii=False)} is not one of {allowed}')
    if isinstance(value, str) and 'pattern' in rule and not re.search(rule['pattern'], value):
        errors.append(f'{where}: {json.dumps(value, ensure_ascii=False)} does not match {rule["pattern"]}')
    if json_type(value, 'number') and 'minimum' in rule and value < rule['minimum']:
        errors.append(f'{where}: {value} is below {rule["minimum"]}')
    if isinstance(value, list):
        if 'maxItems' in rule and len(value) > rule['maxItems']:
            errors.append(f'{where}: more than {rule["maxItems"]} items')
        if 'items' in rule:
            for pos, element in enumerate(value):
                errors += validate(element, rule['items'], schema, f'{where}[{pos}]')
    if isinstance(value, dict):
        errors += [f'{where}: {key} is required' for key in rule.get('required', ()) if key not in value]
        properties = rule.get('properties', {})
        for key, element in value.items():
            if key in properties:
                errors += validate(element, properties[key], schema, f'{where}.{key}')
            elif rule.get('additionalProperties') is False:
                errors.append(f'{where}: {key} is not a field here')
            elif isinstance(rule.get('additionalProperties'), dict):
                errors += validate(element, rule['additionalProperties'], schema, f'{where}.{key}')
    return errors


def load_schema(path=SCHEMA_FILE):
    """The schema the script validates with."""
    text = read_text(path)
    try:
        schema = json.loads(text) if text is not None else None
    except ValueError:
        schema = None
    if not isinstance(schema, dict) or not isinstance(schema.get('$defs'), dict):
        raise Refused(f'cannot read the schema {path}')
    return schema


# ---------------------------------------------------------------------------------------------------------------------
# State: the three indexes


def read_collection(ctx, coll):
    """One index as read: {file, raw (bytes or None), data (parsed or None), error (text or None)}."""
    path = ctx.index_file(coll)
    col = {'file': path, 'raw': None, 'data': None, 'error': None}
    if os.path.islink(path):
        col['error'] = 'is a link'
        return col
    try:
        col['raw'] = read_raw(path)
    except OSError as error:
        col['error'] = f'cannot be read: {error.strerror}'
        return col
    if col['raw'] is None:
        col['data'] = {'version': VERSION, 'items': []}
        return col
    try:
        col['data'] = json.loads(col['raw'].decode('utf-8'))
    except (ValueError, UnicodeDecodeError) as error:
        col['error'] = f'not valid JSON: {error}'
    return col


def items_of(col):
    """The entries of an index that are objects; none when it could not be read."""
    data = col['data']
    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
        return []
    return [item for item in data['items'] if isinstance(item, dict)]


def load_state(ctx, strict=True):
    """The three indexes; strict (every command but check): an index that is not readable as an index fails."""
    state = {coll: read_collection(ctx, coll) for coll in COLLECTIONS}
    if strict:
        for coll, col in state.items():
            data = col['data']
            shaped = isinstance(data, dict) and isinstance(data.get('items'), list)
            if col['error'] or not shaped or not all(isinstance(i, dict) for i in data['items']):
                problem = col['error'] or 'not an index of the form {"version": 1, "items": [{...}]}'
                raise Refused(f'{ctx.top}/{coll}/{INDEX}: {problem} (run check)')
    return state


def entries(state, colls=COLLECTIONS):
    """(collection, entry) of every entry of the collections given."""
    return [(coll, item) for coll in colls for item in items_of(state[coll])]


def label(item, pos=None):
    """kind:name of an entry, or its position when it has none."""
    kind, name = item.get('kind'), item.get('name')
    if isinstance(kind, str) and isinstance(name, str):
        return f'{kind}:{name}'
    return f'item {pos}' if pos is not None else 'an item with no kind or name'


def is_entry(item):
    """True when an entry has a known kind and a text name and status, the least the invariants read."""
    return item.get('kind') in KINDS and isinstance(item.get('name'), str) and isinstance(item.get('status'), str)


# ---------------------------------------------------------------------------------------------------------------------
# check


def steps_of_file(text):
    """The step ids of the "### stepN:" headings of the section "11. Steps and effort", in order."""
    ids, level = [], None
    for line in text.splitlines():
        if level is None:
            found = SECTION_RE.match(line)
            if found:
                level = len(found.group(1))
            continue
        heading = HEADING_RE.match(line)
        if heading and len(heading.group(1)) <= level:
            break
        step = STEP_RE.match(line)
        if step:
            ids.append(step.group(1))
    return ids


def schema_failures(ctx, state):
    """The schema failures of the three indexes, as (id, detail)."""
    fails = []
    for coll in COLLECTIONS:
        col = state[coll]
        where = f'{ctx.top}/{coll}/{INDEX}'
        if col['error']:
            fails.append(('schema', f'{where}: {col["error"]}'))
            continue
        fails += [('schema', e) for e in validate(col['data'], ctx.schema, ctx.schema, where)]
        data = col['data']
        if not isinstance(data, dict) or not isinstance(data.get('items'), list):
            continue
        for pos, item in enumerate(data['items']):
            if not isinstance(item, dict):
                continue
            name = f'{where}: {label(item, pos)}'
            kind = item.get('kind')
            if kind not in KINDS:
                fails.append(('schema', f'{name}: kind must be request or plan'))
                continue
            if coll != 'archive' and ACTIVE[kind] != coll:
                fails.append(('schema', f'{name}: a {kind} in the {coll} index'))
                continue
            rule = ctx.schema['$defs'][DEFS[(coll, kind)]]
            fails += [('schema', e) for e in validate(item, rule, ctx.schema, name)]
            history = item.get('history') if isinstance(item.get('history'), list) else []
            for at, event in enumerate(history):
                if isinstance(event, dict) and (('step' in event) != (event.get('event') in STEP_SETTABLE.values())):
                    fails.append(('schema', f'{name}.history[{at}]: step goes with the events step and effort only'))
    return fails


def reference_failures(listed, names):
    """The references of the entries that resolve nowhere, as (id, detail)."""
    fails = []

    def need(item, field, kind, target):
        """Records a reference that does not resolve."""
        if isinstance(target, str) and target not in names[kind]:
            fails.append(('reference', f'{label(item)}: {field} {kind}:{target} not found'))

    for _coll, item in listed:
        kind = item['kind']
        if kind == 'request':
            need(item, 'plan', 'plan', item.get('plan'))
            for after in item.get('after') if isinstance(item.get('after'), list) else []:
                if isinstance(after, dict):
                    need(item, 'after', 'request', after.get('name'))
            for other in item.get('notWith') if isinstance(item.get('notWith'), list) else []:
                need(item, 'notWith', 'request', other)
        else:
            need(item, 'request', 'request', item.get('request'))
        need(item, 'by', kind, item.get('by'))
    return fails


def transition_failures(listed):
    """The entries whose last status event is not an allowed transition to their status, as (id, detail)."""
    fails = []
    for _coll, item in listed:
        history = item.get('history') if isinstance(item.get('history'), list) else []
        events = [h for h in history if isinstance(h, dict) and h.get('event') == 'status']
        if not events:
            fails.append(('transition', f'{label(item)}: no status event in history'))
            continue
        last = events[-1]
        source, target = last.get('from'), last.get('to')
        allowed = TRANSITIONS[item['kind']].get(source, ()) if isinstance(source, (str, type(None))) else ()
        if target not in allowed:
            fails.append(('transition', f'{label(item)}: {source or "null"} -> {target} is not an allowed transition'))
        elif target != item['status']:
            fails.append(('transition', f'{label(item)}: the last status event goes to {target}, status is '
                                        f'{item["status"]}'))  # fmt: skip
    return fails


def required_of(item):
    """The names of the required afters of a request."""
    afters = item.get('after') if isinstance(item.get('after'), list) else []
    return [a['name'] for a in afters if isinstance(a, dict) and a.get('order') == 'required' and 'name' in a]


def cycle_failures(listed):
    """The cycles of the required afters among the requests, each once, as (id, detail)."""
    graph = {}
    for _coll, item in listed:
        if item['kind'] == 'request':
            graph.setdefault(item['name'], []).extend(n for n in required_of(item) if isinstance(n, str))
    fails, seen, done = [], set(), set()

    def visit(node, trail):
        """Walks the required afters from node, recording a cycle the first time it closes."""
        if node in done:
            return
        if node in trail:
            cycle = trail[trail.index(node) :] + [node]
            key = frozenset(cycle)
            if key not in seen:
                seen.add(key)
                fails.append(('cycle', 'required afters: ' + ' -> '.join(cycle)))
            return
        for nxt in graph.get(node, ()):
            visit(nxt, trail + [node])
        done.add(node)

    for node in sorted(graph):
        visit(node, [])
    return fails


def check_state(ctx, state, files):
    """Every failure of the invariants, as (id, detail), in the order of CHECK_IDS."""
    fails = schema_failures(ctx, state)
    listed = [(c, i) for c, i in entries(state) if is_entry(i)]
    names = {k: {i['name'] for _c, i in listed if i['kind'] == k} for k in KINDS}
    counts, paths = {}, {}
    for coll, item in listed:
        counts.setdefault((item['kind'], item['name']), []).append(coll)
        path = item.get('path')
        if isinstance(path, str):
            paths.setdefault(path, []).append(label(item))
    for (kind, name), colls in sorted(counts.items()):
        if len(colls) > 1:
            fails.append(('unique', f'{kind}:{name} is in {len(colls)} entries ({", ".join(colls)})'))
    for path, owners in sorted(paths.items()):
        if len(owners) > 1:
            fails.append(('unique', f'{path} is the path of {", ".join(owners)}'))
    for coll, item in listed:
        path = item.get('path')
        want = expected_path(ctx, item['kind'], item['name'], item['status'])
        if want is not None and collection_of(item['kind'], item['status']) == coll and path != want:
            fails.append(('folder-status', f'{label(item)}: path {path} is not {want} (status {item["status"]})'))
        if isinstance(path, str) and path not in files:
            fails.append(('entry-file', f'{label(item)}: no file {path}'))
    for path in sorted(set(files) - set(paths)):
        fails.append(('file-entry', f'{path} has no entry'))
    fails += reference_failures(listed, names)
    fails += transition_failures(listed)
    fails += cycle_failures(listed)
    for _coll, item in listed:
        if item['kind'] != 'request' or item['status'] not in ('to-do', 'doing') or item.get('path') not in files:
            continue
        text = read_text(files[item['path']])
        steps = item.get('steps') if isinstance(item.get('steps'), list) else []
        index_ids = [s.get('id') for s in steps if isinstance(s, dict)]
        file_ids = steps_of_file(text or '')
        if file_ids != index_ids:
            fails.append(('steps', f'{label(item)}: the file has {", ".join(file_ids) or "no step"}, the index '
                                   f'{", ".join(str(i) for i in index_ids) or "no step"}'))  # fmt: skip
    return sorted(fails, key=lambda f: CHECK_IDS.index(f[0]))


def fail_lines(fails):
    """The lines of failures."""
    return [f'FAIL {fid}: {detail}' for fid, detail in fails]


# ---------------------------------------------------------------------------------------------------------------------
# Writing


def ordered(item):
    """An entry with its fields in the order of the file, its history entries and steps too."""
    out = {k: item[k] for k in FIELD_ORDER if k in item}
    out.update({k: item[k] for k in sorted(item) if k not in out})
    if isinstance(out.get('history'), list):
        out['history'] = [_keys(h, HISTORY_ORDER) for h in out['history']]
    if isinstance(out.get('steps'), list):
        out['steps'] = [_keys(s, STEP_ORDER) for s in out['steps']]
    return out


def _keys(value, order):
    """A dict with the keys of order first, the rest sorted; anything else as it is."""
    if not isinstance(value, dict):
        return value
    out = {k: value[k] for k in order if k in value}
    out.update({k: value[k] for k in sorted(value) if k not in out})
    return out


def dump(items):
    """The text of an index holding the items: indented, sorted by kind and name, UTF-8, a final newline."""
    ordered_items = sorted((ordered(i) for i in items), key=lambda i: (str(i.get('kind')), str(i.get('name'))))
    return json.dumps({'version': VERSION, 'items': ordered_items}, indent=2, ensure_ascii=False) + '\n'


def write_index(ctx, col, items):
    """Writes an index through a temporary file and a rename, only when it still holds what was read."""
    text = dump(items).encode('utf-8')
    current = read_raw(col['file'])
    if current != col['raw']:
        raise Refused(f'{shown(ctx, col["file"])} changed since it was read (another session?): nothing more written; '
                      'run the command again')  # fmt: skip
    if current == text:
        return
    directory = os.path.dirname(col['file'])
    os.makedirs(directory, exist_ok=True)
    temporary = os.path.join(directory, f'.{INDEX}.{os.getpid()}.tmp')
    with open(temporary, 'wb') as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, col['file'])


def shown(ctx, path):
    """A path of the data root as messages name it: relative to the folder above the data root."""
    return os.path.relpath(path, ctx.parent).replace(os.sep, '/')


def move_file(ctx, source, target):
    """Moves an item file within the data root; refused when the source is a link or the target exists."""
    src, dst = ctx.absolute(source), ctx.absolute(target)
    if os.path.islink(src) or not os.path.isfile(src):
        raise Refused(f'{source} is not a regular file')
    if os.path.lexists(dst):
        raise Refused(f'{target} exists already')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    os.rename(src, dst)


def commit(ctx, state, files, changes, moves=()):
    """Writes a change: changes {collection: new items}, moves [(source, target)]. The result is checked first with
    the files where they would be; a failure it adds to the ones already there refuses it, writing nothing. Then the
    indexes (the archive first), then the files."""
    future_files = dict(files)
    for source, target in moves:
        future_files[target] = future_files.pop(source)
    future = {coll: dict(col) for coll, col in state.items()}
    for coll, items in changes.items():
        future[coll]['data'] = {'version': VERSION, 'items': items}
        future[coll]['error'] = None
    before = set(check_state(ctx, state, files))
    added = [f for f in check_state(ctx, future, future_files) if f not in before]
    if added:
        raise Refused('\n'.join(['the result would fail check; nothing written:', *fail_lines(added)]))
    for coll in COLLECTIONS:
        if coll in changes and read_raw(state[coll]['file']) != state[coll]['raw']:
            raise Refused(f'{ctx.top}/{coll}/{INDEX} changed since it was read (another session?): nothing written; '
                          'run the command again')  # fmt: skip
    for coll in COLLECTIONS:
        if coll in changes:
            write_index(ctx, state[coll], changes[coll])
    for source, target in moves:
        move_file(ctx, source, target)


def replaced(items, old, new):
    """The items with old (by identity) replaced by new, or removed when new is None."""
    out = []
    for item in items:
        if item is old:
            if new is not None:
                out.append(new)
        else:
            out.append(item)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Names and values


def parse_name(spec):
    """(kind or None, name) of x, x.md, request:x or plan:x."""
    kind = None
    if ':' in spec:
        kind, spec = spec.split(':', 1)
        if kind not in KINDS:
            raise Usage(f'unknown kind {kind!r}: request or plan')
    if spec.endswith('.md'):
        spec = spec[:-3]
    if not NAME_RE.fullmatch(spec):
        raise Usage(f'not a name: {spec!r}')
    return kind, spec


def resolve(state, spec, kind=None):
    """(kind, name, [(collection, entry)...]) of a name, in the collections and the archive; unknown or ambiguous: a
    usage error."""
    given, name = parse_name(spec)
    if kind and given and given != kind:
        raise Usage(f'{spec}: a {kind} is expected here')
    want = given or kind
    hits = [
        (c, i)
        for c, i in entries(state)
        if i.get('kind') in KINDS and i.get('name') == name and (want is None or i.get('kind') == want)
    ]
    if not hits:
        raise Usage(f'unknown {want or "name"}: {name}')
    kinds = sorted({i.get('kind') for _c, i in hits})
    if len(kinds) > 1:
        raise Usage(f'{name} is both a plan and a request: say plan:{name} or request:{name}')
    return kinds[0], name, hits


def parse_value(text):
    """A value of field=value: JSON when it parses, else the text."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def parse_pairs(pairs):
    """[(field, value)] of field=value arguments."""
    out = []
    for pair in pairs:
        field, sep, text = pair.partition('=')
        if not sep or not field:
            raise Usage(f'expected <field>=<value>, got {pair!r}')
        out.append((field, parse_value(text)))
    return out


def line(item):
    """The one-line form of an entry: kind:name  status  path  summary."""
    return f'{label(item)}  {item.get("status")}  {item.get("path")}  {item.get("summary", "")}'


# ---------------------------------------------------------------------------------------------------------------------
# Queries


def cmd_list(ctx, opts, _args):
    """Prints the items, filtered."""
    state = load_state(ctx)
    statuses = None
    if opts.get('--status'):
        statuses = [s for s in opts['--status'].split(',') if s]
        unknown = [s for s in statuses if s not in ALL_STATUSES]
        if unknown or not statuses:
            raise Usage(f'unknown status {", ".join(unknown) or "(none)"}: one of {", ".join(ALL_STATUSES)}')
    kind = opts.get('--kind')
    if kind is not None and kind not in KINDS:
        raise Usage(f'unknown kind {kind!r}: request or plan')
    archive = '--archive' in opts or any(s in ARCHIVE_STATUSES for s in statuses or ())
    group = opts.get('--group')
    group = ctx.aliases.get(group, group)
    colls = COLLECTIONS if archive else ACTIVE.values()
    found = [
        item
        for _c, item in entries(state, tuple(colls))
        if (statuses is None or item.get('status') in statuses)
        and (kind is None or item.get('kind') == kind)
        and (group is None or ctx.group(item) == group)
    ]
    found.sort(key=lambda i: (str(i.get('kind')), str(i.get('name'))))
    if '--json' in opts:
        print(json.dumps([ordered(i) for i in found], indent=2, ensure_ascii=False))
    elif not found:
        print('items: none')
    else:
        print('\n'.join(line(i) for i in found))
    return EXIT_OK


def cmd_show(ctx, opts, args):
    """Prints the fields of an item, where its repositories hold it (a request with repos), then its file."""
    state = load_state(ctx)
    _kind, _name, hits = resolve(state, args[0])
    if len(hits) > 1:
        print(f'note: {label(hits[0][1])} is in {len(hits)} entries: run check', file=sys.stderr)
    item = hits[0][1]
    path = expected_path(ctx, item.get('kind'), item.get('name'), item.get('status'))
    text = read_text(ctx.absolute(path)) if path else None
    branch = {source: target for target, source in PROMOTION.items()}.get(item.get('status'))
    states = repo_states(ctx.parent, item, branch) if item.get('kind') == 'request' else []
    if '--json' in opts:
        print(json.dumps({'item': ordered(item), 'content': text, 'repos': states}, indent=2, ensure_ascii=False))
    else:
        for key, value in ordered(item).items():
            shown_value = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
            print(f'{key}: {shown_value}')
        for repo in states:
            tag = f'tag {repo["tag"]}' if repo['tag'] else 'no tag yet'
            print(f'repo: {repo["name"]} {str(repo["sha"])[:12]} {tag}')
        missing = [f'{s["name"]} ({state_text(s["state"], branch)})' for s in states if s['state'] in HELD]
        if missing:
            print(f'missing: {", ".join(missing)}: it stays in {item.get("status")} until every one is in {branch}')
        print('---')
        sys.stdout.write(text if text is not None else f'(no file {path})\n')
    return EXIT_OK if text is not None else EXIT_FAILED


def cmd_find(ctx, opts, args):
    """Prints the items whose name, summary and keywords hold every word; else searches their files."""
    state = load_state(ctx)
    words = [w.casefold() for w in args]
    colls = COLLECTIONS if '--archive' in opts else tuple(ACTIVE.values())
    scope = sorted((i for _c, i in entries(state, colls)), key=lambda i: (str(i.get('kind')), str(i.get('name'))))
    hits = []
    for item in scope:
        keywords = item.get('keywords') if isinstance(item.get('keywords'), list) else []
        text = ' '.join([str(item.get('name', '')), str(item.get('summary', ''))] + [str(k) for k in keywords])
        if all(w in text.casefold() for w in words):
            hits.append(item)
    if hits:
        print('\n'.join(line(i) for i in hits))
        return EXIT_OK
    print('no match in name, summary or keywords; searching the content of the indexed files')
    found = False
    for item in scope:
        path = expected_path(ctx, item.get('kind'), item.get('name'), item.get('status'))
        content = read_text(ctx.absolute(path)) if path else None
        if content is None or not all(w in content.casefold() for w in words):
            continue
        found = True
        print(line(item))
        for number, text in enumerate(content.splitlines(), 1):
            if any(w in text.casefold() for w in words):
                print(f'    {number}: {text.strip()}')
                break
    if not found:
        print('no match in the content either')
    return EXIT_OK


def eligibility(state, item):
    """What keeps a request from starting: [] when it is eligible."""
    problems = []
    if item.get('status') != 'to-do':
        problems.append(f'status is {item.get("status")}, not to-do')
    if item.get('ready') is not True:
        problems.append('ready is not true')
    requests = [i for _c, i in entries(state) if i.get('kind') == 'request']
    for name in required_of(item):
        other = next((i for i in requests if i.get('name') == name), None)
        if other is None:
            problems.append(f'required {name} not found')
        elif other.get('status') not in SATISFIED:
            problems.append(f'required {name} is {other.get("status")}')
    mine = item.get('notWith') if isinstance(item.get('notWith'), list) else []
    for other in requests:
        if other.get('status') != 'doing' or other is item:
            continue
        theirs = other.get('notWith') if isinstance(other.get('notWith'), list) else []
        if other.get('name') in mine or item.get('name') in theirs:
            problems.append(f'notWith {other.get("name")}, which is doing')
    return problems


def order_group(items):
    """The eligible requests of one group in the order of next."""

    def tier(item):
        """round ascending (none last), then priority (none: medium)."""
        rnd = item.get('round')
        has_round = isinstance(rnd, int) and not isinstance(rnd, bool)
        return (0 if has_round else 1, rnd if has_round else 0, PRIORITY_RANK.get(item.get('priority'), 1))

    out = []
    for key in sorted({tier(i) for i in items}):
        rest = sorted((i for i in items if tier(i) == key), key=lambda i: (str(i.get('created', '')), i['name']))
        names = {i['name'] for i in rest}
        placed = set()
        while rest:
            for item in rest:
                afters = item.get('after') if isinstance(item.get('after'), list) else []
                before = {
                    a.get('name') for a in afters if isinstance(a, dict) and a.get('order', 'suggested') == 'suggested'
                }
                if not (before & names) - placed:
                    break
            else:
                item = rest[0]  # a cycle of suggested afters: the created order breaks it
            rest.remove(item)
            placed.add(item['name'])
            out.append(item)
    return out


def cmd_next(ctx, opts, args):
    """Prints the next request of each group, of one group, or every eligible one in order."""
    state = load_state(ctx)
    todo = [i for _c, i in entries(state, ('requests',)) if i.get('kind') == 'request' and i.get('status') == 'to-do']
    groups = {}
    for item in todo:
        groups.setdefault(ctx.group(item), [])
        if isinstance(item.get('name'), str) and not eligibility(state, item):
            groups[ctx.group(item)].append(item)
    if args:
        wanted = ctx.aliases.get(args[0], args[0])
        groups = {wanted: groups.get(wanted, [])}
    result = []
    for group in sorted(groups):
        ordered_items = order_group(groups[group])
        result.append((group, ordered_items if '--all' in opts else ordered_items[:1]))
    if '--json' in opts:
        print(json.dumps([{'group': g, 'items': [ordered(i) for i in its]} for g, its in result], indent=2,
                         ensure_ascii=False))  # fmt: skip
        return EXIT_OK
    if not result:
        print('next: none (no request in to-do)')
    for group, its in result:
        if not its:
            print(f'{group}  none')
        for item in its:
            print(f'{group}  {line(item)}')
    return EXIT_OK


def history_line(event):
    """One line of a history entry."""
    if not isinstance(event, dict):
        return json.dumps(event, ensure_ascii=False)
    step = f' {event["step"]}' if 'step' in event else ''
    source = event.get('from')
    return (
        f'{event.get("at")}  {event.get("event")}{step}  {source if source is not None else "-"} -> {event.get("to")}'
    )


def git(args, cwd):
    """The output of a read-only git command, or None when it fails."""
    try:
        done = subprocess.run(
            ['git', '-C', cwd, *args],
            capture_output=True,
            check=False,
            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'},
        )
    except OSError:
        return None
    return done.stdout.decode('utf-8', 'replace') if done.returncode == 0 else None


def git_commits(ctx, kind, name, history):
    """{position in history: "<short sha> <date>"} of the commit that first held each entry in an index of the data
    root; None outside a git work tree."""
    top = git(['rev-parse', '--show-toplevel'], ctx.root)
    if top is None:
        return None
    top = os.path.realpath(top.strip())
    rels = [os.path.relpath(os.path.realpath(ctx.index_file(c)), top).replace(os.sep, '/') for c in COLLECTIONS]
    log = git(['log', '--reverse', '--format=%H %h %ad', '--date=short', '--', *rels], top) or ''
    wanted = {pos: json.dumps(h, sort_keys=True) for pos, h in enumerate(history)}
    found = {}
    for record in log.splitlines():
        sha, short, date = record.split(' ', 2)
        for rel in rels:
            blob = git(['cat-file', 'blob', f'{sha}:{rel}'], top)
            try:
                data = json.loads(blob) if blob is not None else None
            except ValueError:
                continue
            items = data.get('items') if isinstance(data, dict) and isinstance(data.get('items'), list) else []
            for item in items:
                if isinstance(item, dict) and item.get('kind') == kind and item.get('name') == name:
                    held = {json.dumps(h, sort_keys=True) for h in item.get('history') or [] if isinstance(h, dict)}
                    for pos, key in wanted.items():
                        if pos not in found and key in held:
                            found[pos] = f'{short} {date}'
    return found


def cmd_history(ctx, opts, args):
    """Prints the history of an item, with the commit of each entry with --git."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0])
    history = hits[0][1].get('history') if isinstance(hits[0][1].get('history'), list) else []
    commits = git_commits(ctx, kind, name, history) if '--git' in opts else {}
    if commits is None:
        print(f'git: {ctx.top}/ is not in a git work tree')
        commits = {}
    for pos, event in enumerate(history):
        suffix = ''
        if '--git' in opts:
            suffix = f'  {commits.get(pos, "(not committed)")}'
        print(history_line(event) + suffix)
    if not history:
        print('history: none')
    return EXIT_OK


def cmd_check(ctx, _opts, _args):
    """Prints the failures of the invariants, or OK."""
    fails = check_state(ctx, load_state(ctx, strict=False), scan_files(ctx))
    if fails:
        print('\n'.join(fail_lines(fails)))
        return EXIT_FAILED
    print('OK')
    return EXIT_OK


def parse_at(text):
    """The datetime of a history at (YYYY-MM-DDTHH:MM:SSZ), or None."""
    try:
        return datetime.datetime.strptime(str(text), '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return None


def step_times(history, step_id):
    """(start, end) datetimes of a step from its history: its last start (to doing) and the done after it."""
    start = end = None
    for event in history:
        if not isinstance(event, dict) or event.get('event') != 'step' or event.get('step') != step_id:
            continue
        if event.get('to') == 'doing':
            start, end = parse_at(event.get('at')), None
        elif event.get('to') == 'done':
            end = parse_at(event.get('at'))
    return start, end


def duration(seconds):
    """A duration in whole minutes: 45m, 2h05m."""
    minutes = int(seconds) // 60
    return f'{minutes // 60}h{minutes % 60:02d}m' if minutes >= 60 else f'{minutes}m'


def progress_of(ctx, item):
    """The progress of a request from its steps and history: units by effort, time running and the forecast."""
    history = item.get('history') if isinstance(item.get('history'), list) else []
    steps = [s for s in item.get('steps') or [] if isinstance(s, dict)]
    now = parse_at(ctx.now)
    rows, total, done, basis_units, basis_seconds, running = [], 0, 0, 0, 0, 0
    current = None
    for step in steps:
        units = EFFORT_WEIGHT.get(step.get('effort'), EFFORT_WEIGHT['medium'])
        total += units
        start, end = step_times(history, step.get('id'))
        seconds = None
        if step.get('status') == 'done':
            done += units
            if start and end and end >= start:
                seconds = (end - start).total_seconds()
                basis_units += units
                basis_seconds += seconds
                running += seconds
        elif step.get('status') == 'doing':
            current = current or step.get('id')
            if start and now >= start:
                seconds = (now - start).total_seconds()
                running += seconds
        rows.append({**{k: step.get(k) for k in STEP_ORDER}, 'units': units, 'seconds': seconds})
    if current is None:
        current = next((s.get('id') for s in steps if s.get('status') != 'done'), None)
    left = total - done
    forecast = basis_seconds / basis_units * left if basis_units else None
    return {
        'item': label(item),
        'status': item.get('status'),
        'path': item.get('path'),
        'steps': rows,
        'current': current,
        'doneUnits': done,
        'totalUnits': total,
        'percent': done * 100 // total if total else None,
        'runningSeconds': running,
        'basisUnits': basis_units,
        'forecastSeconds': forecast,
    }


def cmd_progress(ctx, opts, args):
    """Prints the steps of a request, the effort done, the time running and the forecast."""
    state = load_state(ctx)
    _kind, _name, hits = resolve(state, args[0], kind='request')
    data = progress_of(ctx, hits[0][1])
    if '--json' in opts:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return EXIT_OK
    print(f'{data["item"]}  {data["status"]}  {data["path"]}')
    if not data['steps']:
        print('steps: none in the index')
    for row in data['steps']:
        time = ''
        if row['seconds'] is not None:
            time = f'  {duration(row["seconds"])}{" so far" if row["status"] == "doing" else ""}'
        print(f'{row["id"]}  {row["status"]}  {row["effort"]}  {row["model"]}{time}')
    print(f'current: {data["current"] or "none (every step done)"}')
    if data['totalUnits']:
        print(f'done: {data["doneUnits"]} of {data["totalUnits"]} effort units, {data["percent"]}% '
              '(weights low 1, medium 2, high 3)')  # fmt: skip
    print(f'running: {duration(data["runningSeconds"])} (the steps done, plus the current one since its start)')
    left = data['totalUnits'] - data['doneUnits']
    if data['steps'] and not left:
        print('forecast: nothing left')
    elif data['forecastSeconds'] is None:
        print('forecast: no basis yet (no step done with its start and end in history)')
    else:
        per_unit = duration(data['forecastSeconds'] / left)
        print(f'forecast: {duration(data["forecastSeconds"])} for the {left} units left ({per_unit} per unit, from '
              f'the {data["basisUnits"]} units done)')  # fmt: skip
    return EXIT_OK


def cmd_eligible(ctx, _opts, args):
    """Says whether a request in to-do may start now: what refuses it, and the suggested order it leaves."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0], kind='request')
    hit = active_hit(kind, name, hits)
    if hit is None:
        raise Refused(f'{kind}:{name} is {hits[0][1].get("status")} in the archive')
    item = hit[1]
    problems = eligibility(state, item)
    requests = {i.get('name'): i for _c, i in entries(state) if i.get('kind') == 'request'}
    afters = item.get('after') if isinstance(item.get('after'), list) else []
    for after in afters:
        if not isinstance(after, dict) or after.get('order', 'suggested') != 'suggested':
            continue
        other = requests.get(after.get('name'))
        if other is not None and other.get('status') not in SATISFIED:
            print(f'warning: suggested {after.get("name")} is {other.get("status")}: {name} runs out of that order')
    if problems:
        print(f'not eligible: {kind}:{name}: {"; ".join(problems)}')
        return EXIT_FAILED
    print(f'eligible: {kind}:{name}')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# The promotions: where the code of a request is, read from git (repos), never stored


def repo_location(workspace, name):
    """The folder of a repository of repos, below the workspace: projects/<name> (a repository of the git flow), else
    <name> itself (custom, custom/pocs/<x>, custom/tools/<x>); None when neither holds a .git, or for a name that
    leaves the workspace."""
    parts = name.split('/') if isinstance(name, str) else []
    if not parts or any(p in ('', '.', '..') for p in parts):
        return None
    for rel in (('projects', *parts), tuple(parts)):
        path = os.path.join(workspace, *rel)
        if os.path.lexists(os.path.join(path, '.git')):
            return path
    return None


def branch_tips(path, branch):
    """The commits of a branch of a repository: its remote-tracking origin/<branch> and its local <branch>, each that
    exists."""
    tips = []
    for ref in (f'refs/remotes/origin/{branch}', f'refs/heads/{branch}'):
        out = git(['rev-parse', '-q', '--verify', f'{ref}^{{commit}}'], path)
        if out and out.strip() not in tips:
            tips.append(out.strip())
    return tips


def oldest_tag(path, sha):
    """The oldest version tag holding a commit: the one fewest commits after it (then the name), among the tags that
    look like versions (<prefix>X.Y.Z or <prefix>X.Y.Z-rc.N); None when no tag holds it yet."""
    out = git(['for-each-ref', '--contains', sha, '--format=%(refname:short)', 'refs/tags'], path) or ''
    found = []
    for tag in out.split():
        if not VERSION_TAG_RE.fullmatch(tag):
            continue
        count = git(['rev-list', '--count', f'{sha}..refs/tags/{tag}^{{commit}}'], path)
        if count is not None and count.strip().isdigit():
            found.append((int(count), tag))
    return min(found)[1] if found else None


def repo_states(workspace, item, branch=None, at=None):
    """Per entry of an item's repos: {name, sha, tag, state}. tag: the oldest version tag holding its sha (None: no
    tag yet). state, with a branch: in (the sha is an ancestor of that branch of its repository, origin/<branch> or
    the local one, or of the revision at gives that repository), missing (not there yet), outside (a repository with
    no developer or no qa: outside the git flow, never promoted) or not found (no such repository, or no such
    commit in it); None with no branch."""
    states = []
    for repo in item.get('repos') or []:
        if not isinstance(repo, dict):
            continue
        name, sha = repo.get('name'), repo.get('sha')
        path = repo_location(workspace, name)
        known = path is not None and git(['cat-file', '-e', f'{sha}^{{commit}}'], path) is not None
        state = None
        if branch is not None:
            if not known:
                state = 'not found'
            elif not (branch_tips(path, 'developer') and branch_tips(path, 'qa')):
                state = 'outside'
            else:
                tips = [(at or {})[name]] if name in (at or {}) else branch_tips(path, branch)
                inside = any(git(['merge-base', '--is-ancestor', sha, tip], path) is not None for tip in tips)
                state = 'in' if inside else 'missing'
        states.append({'name': name, 'sha': sha, 'tag': oldest_tag(path, sha) if known else None, 'state': state})
    return states


def reach_of(states):
    """True when the states let a request move: at least one repository of the git flow holds it, and every one."""
    flow = [s for s in states if s['state'] != 'outside']
    return bool(flow) and all(s['state'] == 'in' for s in flow)


def state_text(state, branch):
    """The words of a state of a repository that keeps a request back."""
    return {'missing': f'not in {branch} yet', 'not found': 'no such repository or commit here'}.get(state, state)


def cmd_reached(ctx, opts, args):
    """Prints, per request in the status before a promotion (dev for qa, qa for main), whether every repository of
    its repos holds its sha in the branch of the promotion."""
    target = args[0]
    if target not in PROMOTION:
        raise Usage(f'reached qa or reached main, not {target!r}')
    source = PROMOTION[target]
    workspace = os.path.abspath(opts.get('--workspace', ctx.parent))
    if not os.path.isdir(workspace):
        raise Usage(f'--workspace {workspace}: not a folder')
    at = {}
    for pair in [p for p in opts.get('--at', '').split(',') if p]:
        repo, sep, rev = pair.partition('=')
        if not sep or not repo or not rev:
            raise Usage(f'--at needs <repo>=<revision>[,...], got {pair!r}')
        at[repo] = rev
    state = load_state(ctx)
    rows = []
    for _c, item in sorted(entries(state, ('requests',)), key=lambda e: str(e[1].get('name'))):
        if item.get('kind') != 'request' or item.get('status') != source:
            continue
        states = repo_states(workspace, item, target, at)
        rows.append({'name': item.get('name'), 'reached': reach_of(states), 'repos': states})
    if '--json' in opts:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return EXIT_OK
    for row in rows:
        label_ = f'request:{row["name"]}'
        held = [f'{s["name"]} ({state_text(s["state"], target)})' for s in row['repos'] if s['state'] in HELD]
        if row['reached']:
            print(f'{label_}  reached {target}')
        elif not row['repos']:
            print(f'{label_}  stays: no repos recorded')
        elif held:
            print(f'{label_}  stays: {", ".join(held)}')
        else:
            print(f'{label_}  stays: every repository is outside the git flow')
    if not rows:
        print(f'requests in {source}: none')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# Writes


def status_event(ctx, source, target):
    """A history entry of a status change."""
    return {'at': ctx.now, 'event': 'status', 'from': source, 'to': target}


def moved_entry(ctx, item, target):
    """A copy of an entry moved to the target status: status, path, since and one history entry."""
    new = copy.deepcopy(item)
    history = new.get('history') if isinstance(new.get('history'), list) else []
    new['history'] = history + [status_event(ctx, item.get('status'), target)]
    new['status'] = target
    new['path'] = expected_path(ctx, item['kind'], item['name'], target)
    new['since'] = ctx.today
    return new


def active_hit(kind, name, hits):
    """The one entry of an item in its active collection, or None; two are refused."""
    active = [(c, i) for c, i in hits if c != 'archive']
    if len(active) > 1:
        raise Refused(f'{kind}:{name} has {len(active)} entries: run check')
    return active[0] if active else None


def cmd_add(ctx, opts, args):
    """Adds an item in its first status."""
    kind = args[0]
    if kind not in KINDS:
        raise Usage(f'unknown kind {kind!r}: request or plan')
    given, name = parse_name(args[1])
    if given and given != kind:
        raise Usage(f'{args[1]}: a {kind} is expected here')
    fields = {}
    for field, value in parse_pairs(args[2:]):
        if field not in SETTABLE[kind]:
            raise Usage(f'unknown field {field} for a {kind}: one of {", ".join(SETTABLE[kind])}')
        if value is not None:
            fields[field] = value
    state = load_state(ctx)
    files = scan_files(ctx)
    status = INITIAL[kind]
    target = expected_path(ctx, kind, name, status)
    source = None
    if '--file' in opts:
        source = given_file(ctx, opts['--file'])
        if source == target:
            source = None
    has_source = source is not None and os.path.isfile(ctx.absolute(source))
    if has_source and source not in files:
        files = {**files, source: ctx.absolute(source)}
    existing = [(c, i) for c, i in entries(state) if i.get('kind') == kind and i.get('name') == name]
    if existing:
        item = existing[0][1]
        same = item.get('status') == status and all(same_json(item.get(f), v) for f, v in fields.items())
        if not same:
            raise Refused(f'{kind}:{name} exists already ({item.get("status")}, {item.get("path")}): set changes it')
        if target in files and not has_source:
            print(f'already: {kind}:{name} {status} {target}')
            return EXIT_OK
        if not has_source or target in files:
            raise Refused(f'{kind}:{name} is indexed but neither {target} nor --file holds its file alone')
        commit(ctx, state, files, {}, [(source, target)])
        print(f'completed: {kind}:{name} {status} {target}')
        return EXIT_OK
    moves = []
    if source is not None:
        if not has_source:
            raise Refused(f'no file {source}')
        if target in files:
            raise Refused(f'{target} exists already')
        moves = [(source, target)]
    elif target not in files:
        raise Refused(f'no file {target}: write it there, or give --file <path>')
    item = {'kind': kind, 'name': name, 'path': target, 'status': status, **fields, 'created': ctx.today,
            'since': ctx.today, 'history': [status_event(ctx, None, status)]}  # fmt: skip
    coll = ACTIVE[kind]
    commit(ctx, state, files, {coll: items_of(state[coll]) + [item]}, moves)
    print(f'added: {kind}:{name} {status} {target}')
    return EXIT_OK


def given_file(ctx, text):
    """The --file of add as a path relative to the folder above the data root: a regular *.md file inside the data
    root, or an item file of a status folder."""
    path = os.path.abspath(text)
    real_root = os.path.realpath(ctx.root)
    real = os.path.realpath(path)
    if os.path.islink(path) or not real.startswith(real_root + os.sep):
        raise Refused(f'--file {text}: not a file inside {ctx.top}/')
    if not real.endswith('.md'):
        raise Refused(f'--file {text}: not a .md file')
    rel = f'{ctx.top}/' + os.path.relpath(real, real_root).replace(os.sep, '/')
    if os.path.exists(path) and not os.path.isfile(path):
        raise Refused(f'--file {text}: not a regular file')
    return rel


def cmd_set(ctx, opts, args):
    """Changes fields of an item, or the status and effort of one of its steps."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0])
    if len(hits) > 1:
        raise Refused(f'{kind}:{name} has {len(hits)} entries: run the drop or archive that was interrupted again')
    coll, item = hits[0]
    pairs = parse_pairs(args[1:])
    new = copy.deepcopy(item)
    changed = []
    if '--step' in opts:
        step_id = opts['--step']
        if kind != 'request' or coll == 'archive':
            raise Refused(f'{kind}:{name}: only a request of the collection has steps to set')
        steps = new.get('steps') if isinstance(new.get('steps'), list) else []
        step = next((s for s in steps if isinstance(s, dict) and s.get('id') == step_id), None)
        if step is None:
            raise Usage(f'{kind}:{name} has no step {step_id}')
        for field, value in pairs:
            if field not in STEP_SETTABLE:
                raise Usage(f'--step sets status and effort only, not {field}')
            if not same_json(step.get(field), value):
                new['history'] = list(new.get('history') or []) + [
                    {
                        'at': ctx.now,
                        'event': STEP_SETTABLE[field],
                        'from': step.get(field),
                        'to': value,
                        'step': step_id,
                    }  # fmt: skip
                ]
                step[field] = value
                changed.append(f'{step_id} {field}')
    else:
        allowed = ARCHIVE_SETTABLE if coll == 'archive' else SETTABLE[kind]
        for field, value in pairs:
            if field in MOVED:
                raise Refused(f'{field} changes only by move, drop or archive')
            if field in FIXED:
                raise Refused(f'{field} never changes')
            if field not in allowed:
                raise Usage(f'unknown field {field} here: one of {", ".join(allowed)}')
            if field == 'by' and isinstance(value, str):
                value = resolve(state, value, kind=kind)[1]
            if value is None:
                new.pop(field, None)
            else:
                new[field] = value
            changed.append(field)
    changes = {coll: replaced(items_of(state[coll]), item, new)}
    refs = []
    by = new.get('by') if coll == 'archive' and new.get('status') == 'dropped' and kind == 'request' else None
    if isinstance(by, str) and by != name:
        refs = [(r, f) for r, f in references_to(state, kind, name) if f in ('after', 'notWith')]
        if refs:
            changes['requests'] = [
                rewritten(i, name, by) if any(i is r for r, _f in refs) else i for i in items_of(state['requests'])
            ]
    if new == item and not refs:
        print(f'already: {kind}:{name} has those values')
        return EXIT_OK
    files = scan_files(ctx)
    commit(ctx, state, files, changes)
    print(f'set: {kind}:{name} {", ".join(changed)}')
    for ref, field in refs:
        print(f'referenced by: {label(ref)} ({field}), now {by}')
    return EXIT_OK


def leftover(ctx, files, kind, name, target):
    """The one file of an item in another status folder of its collection, or None."""
    paths = [expected_path(ctx, kind, name, s) for s in STATUSES[kind] if s != target]
    found = [p for p in paths if p in files]
    return found[0] if len(found) == 1 else None


def cmd_move(ctx, opts, args):
    """Moves an item to another status of its collection."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0])
    target = args[1]
    if target in ARCHIVE_STATUSES:
        raise Refused(f'{target}: use {"drop" if target == "dropped" else "archive"}')
    if target not in STATUSES[kind]:
        raise Usage(f'unknown status {target!r} for a {kind}: one of {", ".join(STATUSES[kind])}')
    if '--request' in opts and not (kind == 'plan' and target == 'promoted'):
        raise Usage('--request goes only with a plan to promoted')
    hit = active_hit(kind, name, hits)
    if hit is None:
        raise Refused(f'{kind}:{name} is {hits[0][1].get("status")} in the archive: it does not move')
    coll, item = hit
    files = scan_files(ctx)
    current = item.get('status')
    target_path = expected_path(ctx, kind, name, target)
    if current == target:
        if target_path in files:
            print(f'already: {kind}:{name} {target} {target_path}')
            return EXIT_OK
        source = leftover(ctx, files, kind, name, target)
        if source is None:
            raise Refused(f'{kind}:{name} is {target}, but no file {target_path} nor one other file to move there')
        commit(ctx, state, files, {}, [(source, target_path)])
        print(f'completed: {kind}:{name} file moved to {target_path}')
        return EXIT_OK
    allowed = TRANSITIONS[kind].get(current, ())
    if target not in allowed:
        raise Refused(f'{kind}:{name} cannot go from {current} to {target}; allowed: {", ".join(allowed) or "none"}')
    new = moved_entry(ctx, item, target)
    if kind == 'plan' and target == 'promoted':
        if '--request' not in opts:
            raise Usage('a plan goes to promoted with --request <request>')
        new['request'] = resolve(state, opts['--request'], kind='request')[1]
    if kind == 'request' and current == 'to-do' and target == 'doing':
        problems = eligibility(state, item)
        if problems:
            raise Refused(f'{kind}:{name} cannot start: {"; ".join(problems)}')
    source = expected_path(ctx, kind, name, current)
    if source in files and target_path in files:
        raise Refused(f'both {source} and {target_path} exist')
    if source not in files and target_path not in files:
        raise Refused(f'no file {source}')
    moves = [(source, target_path)] if source in files else []
    commit(ctx, state, files, {coll: replaced(items_of(state[coll]), item, new)}, moves)
    print(f'moved: {kind}:{name} {current} -> {target} {target_path}')
    return EXIT_OK


def references_to(state, kind, name):
    """[(entry, field)] of the active entries that reference an item."""
    refs = []
    for _c, item in entries(state, tuple(ACTIVE.values())):
        if item.get('name') == name and item.get('kind') == kind:
            continue
        if kind == 'request' and item.get('kind') == 'request':
            if name in [a.get('name') for a in item.get('after') or [] if isinstance(a, dict)]:
                refs.append((item, 'after'))
            if name in (item.get('notWith') or []):
                refs.append((item, 'notWith'))
        if kind == 'plan' and item.get('kind') == 'request' and item.get('plan') == name:
            refs.append((item, 'plan'))
        if kind == 'request' and item.get('kind') == 'plan' and item.get('request') == name:
            refs.append((item, 'request'))
    return refs


def rewritten(item, old, by):
    """A copy of a request with its after and notWith references to old moved to by (never to itself, never twice:
    a required one wins)."""
    new = copy.deepcopy(item)
    if isinstance(new.get('after'), list):
        afters = []
        for after in new['after']:
            if isinstance(after, dict) and after.get('name') == old:
                after = {**after, 'name': by}
            if isinstance(after, dict) and after.get('name') == new.get('name'):
                continue
            twin = next((a for a in afters if isinstance(a, dict) and a.get('name') == after.get('name')), None)
            if twin is None:
                afters.append(after)
            elif after.get('order') == 'required':
                twin['order'] = 'required'
        new['after'] = afters
    if isinstance(new.get('notWith'), list):
        others = []
        for other in new['notWith']:
            other = by if other == old else other
            if other != new.get('name') and other not in others:
                others.append(other)
        new['notWith'] = others
    return new


def cmd_drop(ctx, opts, args):
    """Drops a request in to-do or a plan in planning into archive/dropped/."""
    state = load_state(ctx)
    kind, name, hits = resolve(state, args[0])
    files = scan_files(ctx)
    target = expected_path(ctx, kind, name, 'dropped')
    archived = next((i for c, i in hits if c == 'archive'), None)
    hit = active_hit(kind, name, hits)
    if archived is not None:
        if archived.get('status') != 'dropped':
            raise Refused(f'{kind}:{name} is {archived.get("status")} in the archive')
        changes, moves = {}, []
        if hit is not None:
            changes[hit[0]] = replaced(items_of(state[hit[0]]), hit[1], None)
        if target not in files:
            events = [h for h in archived.get('history') or [] if isinstance(h, dict) and h.get('event') == 'status']
            source = expected_path(ctx, kind, name, events[-1].get('from')) if events else None
            if source in files:
                moves.append((source, target))
        if not changes and not moves:
            print(f'already: {kind}:{name} dropped {target}')
            return EXIT_OK
        commit(ctx, state, files, changes, moves)
        print(f'completed: {kind}:{name} dropped {target}')
        return EXIT_OK
    coll, item = hit
    status = item.get('status')
    if 'dropped' not in TRANSITIONS[kind].get(status, ()):
        raise Refused(f'{kind}:{name} is {status}: only a request in to-do or a plan in planning is dropped')
    by = None
    if '--by' in opts:
        by = resolve(state, opts['--by'], kind=kind)[1]
        if by == name:
            raise Usage('--by names another item')
    refs = references_to(state, kind, name)
    new = moved_entry(ctx, item, 'dropped')
    if '--reason' in opts:
        new['reason'] = opts['--reason']
    if by is not None:
        new['by'] = by
    active = replaced(items_of(state[coll]), item, None)
    changes = {'archive': items_of(state['archive']) + [new], coll: active}
    if by is not None and kind == 'request':
        changes[coll] = [
            rewritten(i, name, by) if any(i is r for r, f in refs if f in ('after', 'notWith')) else i for i in active
        ]
    source = expected_path(ctx, kind, name, status)
    if source in files and target in files:
        raise Refused(f'both {source} and {target} exist')
    if source not in files and target not in files:
        raise Refused(f'no file {source}')
    moves = [(source, target)] if source in files else []
    commit(ctx, state, files, changes, moves)
    print(f'dropped: {kind}:{name} {status} -> dropped {target}')
    for ref, field in refs:
        moved = by is not None and field in ('after', 'notWith')
        print(f'referenced by: {label(ref)} ({field}){f", now {by}" if moved else ""}')
    return EXIT_OK


def days_since(ctx, date):
    """Whole days from a YYYY-MM-DD date to today; None when it is not a date."""
    try:
        then = datetime.datetime.strptime(str(date), '%Y-%m-%d').date()
    except ValueError:
        return None
    return (datetime.datetime.strptime(ctx.today, '%Y-%m-%d').date() - then).days


def cmd_archive(ctx, opts, _args):
    """Archives the requests in main and the plans promoted for more than N days."""
    if '--plans' in opts and '--requests' in opts:
        raise Usage('--plans or --requests, not both')
    days = DEFAULT_DAYS
    if '--days' in opts:
        if not re.fullmatch(r'[0-9]+', opts['--days']):
            raise Usage(f'--days needs a whole number, got {opts["--days"]!r}')
        days = int(opts['--days'])
    kinds = ('plan',) if '--plans' in opts else ('request',) if '--requests' in opts else KINDS
    state = load_state(ctx)
    files = scan_files(ctx)
    archive = list(items_of(state['archive']))
    changes, moves, done = {}, [], []
    for kind in kinds:
        coll, source_status = ACTIVE[kind], ARCHIVE_FROM[kind]
        active = list(items_of(state[coll]))
        archived = {a.get('name'): a for a in archive if a.get('kind') == kind and a.get('status') == 'archived'}
        for item in list(active):
            if item.get('kind') != kind or item.get('status') != source_status or not is_entry(item):
                continue
            if item['name'] in archived:  # interrupted: the archive written, its collection not
                done.append(archived[item['name']])
            else:
                age = days_since(ctx, item.get('since'))
                if age is None or age <= days:
                    continue
                new = moved_entry(ctx, item, 'archived')
                archive.append(new)
                done.append(new)
            active.remove(item)
            changes[coll] = active
            changes['archive'] = archive
        for item in archive:
            if item.get('kind') != kind or item.get('status') != 'archived' or not is_entry(item):
                continue
            source = expected_path(ctx, kind, item['name'], source_status)
            target = expected_path(ctx, kind, item['name'], 'archived')
            if source in files and target not in files:  # interrupted: the indexes written, the file not moved
                moves.append((source, target))
                if not any(item is d for d in done):
                    done.append(item)
    if not done:
        print('nothing to archive')
        return EXIT_OK
    commit(ctx, state, files, changes, moves)
    for item in sorted(done, key=lambda i: (i['kind'], i['name'])):
        print(f'archived: {label(item)} {item.get("path")}')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# migrate: the maintenance's one move from its folders, README tables and header lines to the index

# The header labels that leave the files: of a request, of a plan (its status line). Longest first.
HEADER_LABELS = {
    'request': ('**Project:**', '**State:**'),
    'plan': ('**Status:**', 'Status:', '**Criticality:**', 'Criticality:'),
}
SENTENCE_END_RE = re.compile(r'\.(?=\s|$)')
STATUS_LINE_RE = re.compile(
    r'^(?:Published in qa \S.*|Released in \S*[0-9]+\.[0-9]+\.[0-9]+.*|Merge into developer pending\.)\s*$'
)
FENCE_RE = re.compile(r'^\s*(```|~~~)')
H1_RE = re.compile(r'^#\s+(.+?)\s*#*\s*$')
H2_RE = re.compile(r'^##\s')
TITLE_PREFIX_RE = re.compile(r'^(?:functional request|feature|adjustment|fix)\s*:\s*', re.IGNORECASE)
TABLE_ROW_RE = re.compile(r'^\s*\|(.*)\|\s*$')
TABLE_RULE_RE = re.compile(r'^[\s|:-]*-{3,}[\s|:-]*$')
ROUND_LINE_RE = re.compile(r'^Round\s+([0-9]+)\s*:(.*)$')
ROUND_LIST_RE = re.compile(r'^\s*[0-9]+\.\s+\*\*Round\s+[0-9]+')
TICKED_RE = re.compile(r'`([^`\n]+)`')
_NAMES = r'((?:`[^`\n]+`(?:\s*,\s*(?:and\s+|or\s+)?|\s+and\s+|\s+or\s+)?)+)'
AFTER_RE = re.compile(r'\b(?:depends on:?|runs after|after|needs)\s+' + _NAMES, re.IGNORECASE)
BEFORE_RE = re.compile(r'\bbefore\s+' + _NAMES, re.IGNORECASE)
NOT_WITH_RE = re.compile(r'\bnever (?:at the same time as|together with|in parallel with)\s+' + _NAMES, re.IGNORECASE)
REQUIRED_HINT_RE = re.compile(r'^[^.;]{0,160}?\(required\b', re.IGNORECASE)
ABSORBED_RE = re.compile(r'\b(?:incorporated into|absorbed into|folded into|replaced by)\b', re.IGNORECASE)
VERSION_WORD_RE = re.compile(r'\b[A-Za-z]*[0-9]+\.[0-9]+\.[0-9]+\b')
DESIGN_RE = re.compile(
    r'\bdesign\b[*:]*\s*`?(?:[A-Za-z0-9._-]+/)?plans/([A-Za-z0-9][A-Za-z0-9._-]*)\.md', re.IGNORECASE
)
REQUEST_PATH_RE = re.compile(r'(?:^|[\s`(])(?:[A-Za-z0-9._-]+/)?requests/(?:[a-z-]+/)?([A-Za-z0-9][A-Za-z0-9._-]*)\.md')
START_SUBJECT_RE = re.compile(r'^chore\(requests\): start \S+ in (\S+)$')
PART_RE = re.compile(r'^(.+)-part-([0-9]+)$')
DATE_RE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
ORDERS = ('required', 'suggested')
DELIVERED = ('dev', 'qa', 'main')


def utc_at(stamp):
    """The history at of a unix time, in UTC."""
    return datetime.datetime.fromtimestamp(int(stamp), datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def stamps(out):
    """The unix times a git log --format=%ct printed."""
    return [int(t) for t in (out or '').split() if t.isdigit()]


def git_write(args, top):
    """Runs a git command that writes (only migrate --theirs does); a failure is refused."""
    done = subprocess.run(['git', '-C', top, *args], capture_output=True, check=False)
    if done.returncode != 0:
        raise Refused(f'git {" ".join(args)}: {done.stderr.decode("utf-8", "replace").strip()}')


def fenced_lines(lines):
    """Per line, True when it is inside (or opens or closes) a fenced code block."""
    inside, flags = False, []
    for text in lines:
        fence = FENCE_RE.match(text) is not None
        flags.append(inside or fence)
        if fence:
            inside = not inside
    return flags


def header_end(lines, fenced):
    """The index of the first level-2 heading outside a fence: the header is what comes before it."""
    return next((i for i, text in enumerate(lines) if not fenced[i] and H2_RE.match(text)), len(lines))


def md_title(text, name):
    """The summary of a file: its first-level heading without the request-kind prefix, else the name."""
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    for pos, line_ in enumerate(lines):
        found = None if fenced[pos] else H1_RE.match(line_)
        if found:
            return TITLE_PREFIX_RE.sub('', found.group(1)).strip() or name
    return name


def header_text(text):
    """The header of a file (before its first level-2 heading) as one line."""
    lines = text.split('\n')
    return ' '.join(lines[: header_end(lines, fenced_lines(lines))])


def strip_labels(text, labels):
    """(the rest, the labels removed) of a paragraph whose start holds labelled sentences: each "<label> ... ." at its
    start, up to the first period followed by a space or the end, goes, again while the rest starts with one."""
    removed = []
    rest = text
    while True:
        rest = rest.lstrip()
        label_ = next((lab for lab in labels if rest.startswith(lab)), None)
        if label_ is None:
            return rest, removed
        end = SENTENCE_END_RE.search(rest, len(label_))
        rest = rest[end.end() :] if end else ''
        removed.append(label_.strip('*'))


def strip_file(kind, text):
    """(the new text, the labels removed) of an item file: the labelled status sentences of its header paragraphs
    (a request: **Project:** and **State:**; a plan: Status: and Criticality:), and anywhere outside a fence a line
    "Published in qa <tags>", "Released in <tag> ..." or "Merge into developer pending."; a paragraph left empty goes
    with one blank line next to it. Nothing else changes."""
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    end = header_end(lines, fenced)
    out, removed, pos = [], [], 0
    while pos < len(lines):
        if lines[pos].strip() == '' or fenced[pos]:
            out.append(lines[pos])
            pos += 1
            continue
        stop = pos
        while stop < len(lines) and lines[stop].strip() != '' and not fenced[stop]:
            stop += 1
        block = lines[pos:stop]
        if pos < end:
            rest, gone = strip_labels('\n'.join(block), HEADER_LABELS[kind])
            if gone:
                removed += gone
                block = rest.split('\n') if rest else []
        kept = [b for b in block if not STATUS_LINE_RE.match(b)]
        removed += [b.split(' in ')[0] for b in block if STATUS_LINE_RE.match(b)]
        if kept:
            out += kept
        elif stop < len(lines) and lines[stop].strip() == '':
            stop += 1  # the blank line after the paragraph goes with it
        elif out and out[-1].strip() == '':
            out.pop()
        pos = stop
    return '\n'.join(out), removed


def table_cells(row):
    """The cells of a markdown table row, an escaped | kept."""
    inner = TABLE_ROW_RE.match(row).group(1)
    return [c.replace('\\|', '|').strip() for c in re.split(r'(?<!\\)\|', inner)]


def ticked_name(token):
    """The item name a backticked token gives: x, x.md or a path to x.md; None for anything else."""
    token = token.strip()
    if not token or ' ' in token or token.startswith('/'):
        return None
    base = token.rsplit('/', 1)[-1]
    if '/' in token and not base.endswith('.md'):
        return None
    base = base[:-3] if base.endswith('.md') else base
    return base if NAME_RE.fullmatch(base) else None


def readme_sections(text):
    """The tables of a README with the heading over each, and its "Round N: `x`" lines:
    ([{heading, headers (lower case), rows}], {name: round})."""
    tables, rounds, heading = [], {}, ''
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    pos = 0
    while pos < len(lines):
        text_ = lines[pos]
        if fenced[pos]:
            pos += 1
            continue
        found = HEADING_RE.match(text_)
        if found:
            heading = text_[len(found.group(0)) :].strip()
        round_ = ROUND_LINE_RE.match(text_.strip())
        if round_:
            for token in TICKED_RE.findall(round_.group(2)):
                name = ticked_name(token)
                if name:
                    rounds.setdefault(name, int(round_.group(1)))
        if TABLE_ROW_RE.match(text_) and pos + 1 < len(lines) and TABLE_RULE_RE.match(lines[pos + 1]):
            headers = [c.strip('`').lower() for c in table_cells(text_)]
            rows, pos = [], pos + 2
            while pos < len(lines) and TABLE_ROW_RE.match(lines[pos]):
                rows.append(table_cells(lines[pos]))
                pos += 1
            tables.append({'heading': heading, 'headers': headers, 'rows': rows})
            continue
        pos += 1
    return tables, rounds


def operational_section(body):
    """True when the own lines of a README section hold a table of items (a column Request or Plan) or a list of
    rounds ("N. **Round M ...")."""
    for pos, text in enumerate(body):
        if ROUND_LIST_RE.match(text):
            return True
        if TABLE_ROW_RE.match(text) and pos + 1 < len(body) and TABLE_RULE_RE.match(body[pos + 1]):
            if {c.strip('`').lower() for c in table_cells(text)} & {'request', 'plan'}:
                return True
    return False


def strip_readme(text):
    """(the new text, the headings removed) of a README: every section whose own lines (up to the next heading of any
    level) hold a table of items or the list of rounds goes, heading and lines; the rest stays as it is."""
    lines = text.split('\n')
    fenced = fenced_lines(lines)
    starts = [i for i, t in enumerate(lines) if not fenced[i] and HEADING_RE.match(t)] + [len(lines)]
    out = lines[: starts[0]]
    removed = []
    for start, stop in zip(starts, starts[1:]):
        if operational_section(lines[start + 1 : stop]):
            removed.append(lines[start].lstrip('#').strip())
        else:
            out += lines[start:stop]
    while len(out) > 1 and out[-1].strip() == '' and out[-2].strip() == '':
        out.pop()
    return '\n'.join(out), removed


def dependencies_in(text):
    """The dependencies a text states, as (kind, [names], required hint, snippet): after (after, needs, depends on,
    runs after), before (the others come after it) and notWith (never at the same time as)."""
    found = []
    for kind, pattern in (('after', AFTER_RE), ('before', BEFORE_RE), ('notWith', NOT_WITH_RE)):
        for match in pattern.finditer(text):
            names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(match.group(1))) if n]
            if names:
                hint = REQUIRED_HINT_RE.match(text[match.end() :]) is not None
                snippet = ' '.join(match.group(0).split())
                found.append((kind, names, hint, snippet[:120]))
    return found


def transition_path(kind, source, target):
    """The statuses from source to target through allowed transitions (the shortest), None when there is none."""
    paths, seen = [[source]], {source}
    while paths:
        trail = paths.pop(0)
        if trail[-1] == target:
            return trail
        for nxt in TRANSITIONS[kind].get(trail[-1], ()):
            if nxt not in seen and nxt != 'archived':
                seen.add(nxt)
                paths.append(trail + [nxt])
    return None


def write_text(path, text):
    """Writes a file through a temporary file and a rename, keeping its mode."""
    mode = os.stat(path).st_mode & 0o7777 if os.path.exists(path) else 0o644
    temporary = os.path.join(os.path.dirname(path), f'.{os.path.basename(path)}.{os.getpid()}.tmp')
    with open(temporary, 'w', encoding='utf-8', newline='') as handle:
        handle.write(text)
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def migrate_entry(ctx, kind, name, status, created_at, moved_at, fields):
    """A new entry: its fields, its creation at created_at and the allowed transitions to its status at moved_at."""
    initial = INITIAL[kind]
    trail = transition_path(kind, initial, status)
    history = [{'at': created_at, 'event': 'status', 'from': None, 'to': initial}]
    history += [{'at': moved_at, 'event': 'status', 'from': a, 'to': b} for a, b in zip(trail, trail[1:])]
    since = (moved_at if status != initial else created_at)[:10]
    return {'kind': kind, 'name': name, 'path': expected_path(ctx, kind, name, status), 'status': status, **fields,
            'created': created_at[:10], 'since': since, 'history': history}  # fmt: skip


def order_suggestion(dependent_status, target_status, required_hint):
    """The order suggested for a dependency: suggested when it is already broken (the dependent started or was
    delivered while the other is not delivered), else required when its text says so, else suggested."""
    if dependent_status != 'to-do' and target_status not in (*DELIVERED, 'archived'):
        return 'suggested'
    return 'required' if required_hint else 'suggested'


def parse_dependency_answer(value, names):
    """(name or None, order) of an answer to after:<x>:<y>: required, suggested, none, or <request> <order>; None when
    it is none of them."""
    if value in ORDERS:
        return None, value
    if value == 'none':
        return None, 'none'
    target, _sep, order = value.partition(' ')
    if target in names and order in ORDERS:
        return target, order
    return None


class Migration:
    """One run of migrate: what is on disk, in git and in the indexes, the answers given, and what it found open."""

    def __init__(self, ctx, top, repo, base, answers, theirs=()):
        """Keeps the run's context (theirs: the paths --theirs took from the merged side, relative to the folder
        above the data root); reads nothing yet."""
        self.ctx, self.top, self.repo, self.base, self.answers = ctx, top, repo, base, answers
        self.theirs, self.removals = set(theirs), []
        prefix = os.path.relpath(os.path.realpath(ctx.parent), top).replace(os.sep, '/')
        self.prefix = '' if prefix == '.' else prefix + '/'
        self.revs = ['HEAD'] + (['MERGE_HEAD'] if git(['rev-parse', '-q', '--verify', 'MERGE_HEAD'], top) else [])
        self.asks, self.problems, self.used, self.filled = [], [], set(), []
        self.texts, self.answered = {}, set()

    # Answers and questions

    def ask(self, qid, question, suggestion):
        """The answer given to an open question, else None after recording the question."""
        if qid in self.answers:
            self.used.add(qid)
            return self.answers[qid]
        self.asks.append((qid, question, suggestion))
        return None

    def bad(self, qid, value, allowed):
        """Records an answer that is not one of the allowed forms."""
        self.problems.append(f'answer {qid}: {value!r} is not {allowed}')

    # Git

    def gpath(self, rel):
        """A path relative to the folder above the data root, as git names it from the top of the repository."""
        return self.prefix + rel

    def first_at(self, kind, name):
        """When a file of that name was first committed in any folder of its collection, the old layout's and the
        new's (so its moves between them are followed, never a rename to another name), in HEAD (and MERGE_HEAD);
        None: not in git."""
        coll = ACTIVE[kind]
        folders = ['', *STATUSES[kind], *(('done',) if kind == 'request' else ()), f'../archive/{coll}',
                   '../archive/dropped']  # fmt: skip
        paths = [self.gpath(os.path.normpath(f'{self.ctx.top}/{coll}/{f}/{name}.md').replace(os.sep, '/'))
                 for f in folders]  # fmt: skip
        found = stamps(git(['log', '--no-renames', '--diff-filter=A', '--format=%ct', *self.revs, '--', *paths],
                           self.top))  # fmt: skip
        return utc_at(min(found)) if found else None

    def arrived_at(self, rel):
        """When the file last arrived at that very path in HEAD (and MERGE_HEAD); None: not in git."""
        args = ['log', '--no-renames', '--diff-filter=A', '--format=%ct', *self.revs, '--', self.gpath(rel)]
        found = stamps(git(args, self.top))
        return utc_at(max(found)) if found else None

    def base_sha(self, name):
        """The sha a request's merge recorded, from git: on the first-parent line of the base, the first commit that
        brought its file to requests/qa/, done/, dev/ or main/; a merge gives its merged side, the commit it merged.
        None: no base, or no such commit."""
        if self.base is None:
            return None
        paths = [self.gpath(f'{self.ctx.top}/requests/{f}/{name}.md') for f in ('qa', 'done', 'dev', 'main')]
        args = ['log', '--first-parent', '--diff-merges=first-parent', '--no-renames', '--diff-filter=A', '--no-patch']
        out = git([*args, '--format=@@ %H %P', self.base, '--', *paths], self.top)
        records = [r.split()[1:] for r in (out or '').splitlines() if r.startswith('@@ ')]
        if not records:
            return None
        first = records[-1]
        return first[2] if len(first) > 2 else first[0]

    def tag_status(self, sha):
        """dev, qa or main by the version tags holding a sha: a final tag (X.Y.Z) main, a candidate (X.Y.Z-rc.N) qa."""
        tags = [t for t in (git(['tag', '--contains', sha], self.top) or '').split() if VERSION_TAG_RE.fullmatch(t)]
        if any('-rc.' not in t for t in tags):
            return 'main'
        return 'qa' if tags else 'dev'

    def start_branch(self, name):
        """The branch a request in doing works on: its start commit's subject ("start <x> in <branch>"), else the
        one remote branch origin/<type>/<name>; None when neither says."""
        rel = self.gpath(f'{self.ctx.top}/requests/doing/{name}.md')
        out = git(['log', '-1', '--no-renames', '--diff-filter=A', '--format=%s', *self.revs, '--', rel], self.top)
        found = START_SUBJECT_RE.match((out or '').strip())
        if found:
            return found.group(1)
        refs = (git(['for-each-ref', '--format=%(refname:short)', 'refs/remotes/origin/'], self.top) or '').split()
        types = self.ctx.schema['$defs']['type']['enum']
        hits = [r[len('origin/') :] for r in refs if r.split('/')[1:] in ([t, name] for t in types)]
        return hits[0] if len(hits) == 1 else None

    def commit_of(self, value):
        """The full sha of a commit an answer names, or None."""
        if not re.fullmatch(r'[0-9a-f]{7,40}', value):
            return None
        out = git(['rev-parse', '-q', '--verify', f'{value}^{{commit}}'], self.top)
        return out.strip() if out else None

    # Files

    def text(self, rel):
        """The text of a file of the data root (read once)."""
        if rel not in self.texts:
            self.texts[rel] = read_text(self.ctx.absolute(rel)) or ''
        return self.texts[rel]

    def survey(self):
        """{(kind, name): [(path, location)]} of every item file, in the old layout or the new: requests/*.md
        (old-to-do), requests/done/ (old-done), plans/*.md (old-plan), the status folders, the archive."""
        top, found = self.ctx.top, {}

        def add(kind, name, rel, loc):
            """Records one file."""
            if not NAME_RE.fullmatch(name):
                self.problems.append(f'{rel}: {name!r} is not an item name')
                return
            found.setdefault((kind, name), []).append((rel, loc))

        for kind, folder, loc in (('request', 'requests', 'old-to-do'), ('request', 'requests/done', 'old-done'),
                                  ('plan', 'plans', 'old-plan')):  # fmt: skip
            directory = os.path.join(self.ctx.root, *folder.split('/'))
            if os.path.isdir(directory) and not os.path.islink(directory):
                for entry in sorted(os.scandir(directory), key=lambda e: e.name):
                    if (
                        entry.name.endswith('.md')
                        and entry.name != 'README.md'
                        and entry.is_file(follow_symlinks=False)
                    ):
                        add(kind, entry.name[:-3], f'{top}/{folder}/{entry.name}', loc)
        for rel in sorted(scan_files(self.ctx)):
            parts = rel.split('/')
            coll, status, name = parts[1], parts[2], parts[3][:-3]
            if coll == 'archive':
                kinds = {'requests': ('request',), 'plans': ('plan',)}.get(status, KINDS)
                loc = 'dropped' if status == 'dropped' else 'archived'
                for kind in kinds:
                    add(kind, name, rel, loc)
            else:
                add('request' if coll == 'requests' else 'plan', name, rel, status)
        return found

    def readmes(self):
        """What the two READMEs say, while their tables are there: the rows of the requests and of the plans, the
        Round lines."""
        requests, plans = {}, {}
        tables, rounds = readme_sections(read_text(os.path.join(self.ctx.root, 'requests', 'README.md')) or '')
        for table in tables:
            heads = table['headers']
            if 'request' not in heads:
                continue
            heading = table['heading'].lower()
            ready = False if 'idea' in heading else True if 'ready' in heading else None
            notes = [
                i for i, h in enumerate(heads) if h in ('notes', 'what it fixes', 'what is missing', 'released in')
            ]
            for row in table['rows']:
                cells = row + [''] * (len(heads) - len(row))
                names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(cells[heads.index('request')])) if n]
                if not names:
                    continue
                round_ = cells[heads.index('round')].strip() if 'round' in heads else ''
                info = requests.setdefault(names[0], {})
                info.setdefault('ready', ready)
                if round_.isdigit():
                    info.setdefault('round', int(round_))
                info.setdefault('note', ' '.join(cells[i] for i in notes).strip())
                info.setdefault('done', 'done' in heading)
        for name, round_ in rounds.items():
            requests.setdefault(name, {}).setdefault('round', round_)
        tables, _rounds = readme_sections(read_text(os.path.join(self.ctx.root, 'plans', 'README.md')) or '')
        for table in tables:
            heads = table['headers']
            if 'plan' not in heads:
                continue
            for row in table['rows']:
                cells = row + [''] * (len(heads) - len(row))
                names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(cells[heads.index('plan')])) if n]
                if not names:
                    continue
                info = plans.setdefault(names[0], {})
                info.setdefault('pending', 'pending' in table['heading'].lower())
                crit = cells[heads.index('criticality')].strip().lower() if 'criticality' in heads else ''
                if crit in PRIORITY_RANK:
                    info.setdefault('criticality', crit)
                if 'request' in heads:
                    cell = cells[heads.index('request')]
                    info.setdefault('requests', [m for m in REQUEST_PATH_RE.findall(' ' + cell)])
        return requests, plans

    # Status of a file found out of the index, or out of its entry's place

    def delivered_sha(self, name):
        """(sha, answered) of a delivered request: from git, else the answer to sha:<name> (a commit, or none)."""
        sha = self.base_sha(name)
        if sha is not None:
            return sha, False
        qid = f'sha:{name}'
        question = f'request:{name} is delivered and no merge of it is on {self.base or "the base"}: the sha its merge '
        given = self.ask(qid, question + 'recorded?', 'none (it stays in dev until one is recorded)')
        if given is None:
            return None, None
        if given == 'none':
            return None, True
        full = self.commit_of(given)
        if full is None:
            self.bad(qid, given, 'a commit of this repository or none')
        return full, True

    def done_status(self, name, readme):
        """(status, by, reason) of a request of the old done/: its README row names a version (main) or the request
        that absorbed or replaced it (dropped, by the last request it names); else the answer to done:<name>."""
        note = readme.get('note', '') if readme.get('done') else ''
        if note and ABSORBED_RE.search(note):
            names = [n for n in (ticked_name(t) for t in TICKED_RE.findall(note)) if n and n != name]
            return 'dropped', (names[-1] if names else None), note
        if note and VERSION_WORD_RE.search(note):
            return 'main', None, None
        qid = f'done:{name}'
        given = self.ask(qid, f'request:{name} is in requests/done/ and its README row names neither a version nor '
                              'what absorbed it: main, or dropped [<by>]?', 'main')  # fmt: skip
        if given is None:
            return None, None, None
        if given == 'main':
            return 'main', None, None
        word, _sep, by = given.partition(' ')
        if word != 'dropped':
            self.bad(qid, given, 'main, dropped or dropped <by>')
            return None, None, None
        return 'dropped', (by.strip() or None), note or None

    def request_status(self, name, loc, readme):
        """{status, sha?, by?, reason?} a request's file location says, or None while a question is open."""
        if loc in ('old-to-do', 'to-do'):
            return {'status': 'to-do'}
        if loc in ('doing', 'dev', 'main'):
            out = {'status': loc}
        elif loc == 'qa':
            out = {'status': None}
        elif loc == 'old-done':
            status, by, reason = self.done_status(name, readme)
            if status is None:
                return None
            if status == 'dropped':
                return {'status': 'dropped', 'by': by, 'reason': reason}
            out = {'status': 'main'}
        else:
            return {'status': loc}
        if out['status'] in (None, *DELIVERED):
            sha, answered = self.delivered_sha(name)
            if sha is None and answered is None:
                return None
            out['sha'] = sha
            if out['status'] is None:
                out['status'] = self.tag_status(sha) if sha else 'dev'
        return out

    @staticmethod
    def plan_links(readme_plan, text):
        """The requests a plan's README row (its Request cell) and its status line name, in that order."""
        links = list(readme_plan.get('requests') or [])
        lines = text.split('\n')
        fenced = fenced_lines(lines)
        for pos in range(header_end(lines, fenced)):
            if lines[pos].lstrip('*').startswith('Status:'):
                stop = pos
                while stop < len(lines) and lines[stop].strip():
                    stop += 1
                links += REQUEST_PATH_RE.findall(' ' + ' '.join(lines[pos:stop]))
                break
        return links

    def plan_status(self, name, loc, readme_plan, text, requests):
        """{status, request?, reason?} of a plan, or None while a question is open: a row of the README's pending
        table is planning; a request its row or status line names is promoted; a status line saying draft or ready
        is planning; else the answer to plan:<name>."""
        links = [n for n in self.plan_links(readme_plan, text) if n in requests]
        if loc == 'planning' or (loc == 'old-plan' and readme_plan.get('pending')):
            return {'status': 'planning'}
        if links:
            return {'status': 'promoted', 'request': links[0]}
        status_word = re.search(r'^\**Status:\**\s*([A-Za-z]+)', text, re.MULTILINE)
        if loc == 'old-plan' and status_word and status_word.group(1).lower() in ('draft', 'ready'):
            return {'status': 'planning'}
        qid = f'plan:{name}'
        given = self.ask(qid, f'plan:{name} names no request and is not pending in the README: planning, '
                              'promoted <request>, or dropped [<reason>]?', 'planning')  # fmt: skip
        if given is None:
            return None
        word, _sep, rest = given.partition(' ')
        if word == 'planning' and not rest:
            return {'status': 'planning'}
        if word == 'promoted' and rest.strip() in requests:
            return {'status': 'promoted', 'request': rest.strip()}
        if word == 'dropped':
            return {'status': 'dropped', 'reason': rest.strip() or None}
        self.bad(qid, given, 'planning, promoted <an existing request> or dropped [<reason>]')
        return None

    # Fields of a new item

    def created(self, kind, name, rel):
        """The at of a new item's creation: its first commit, else the answer to created:<kind>:<name>."""
        at = self.first_at(kind, name)
        if at is not None:
            return at
        qid = f'created:{kind}:{name}'
        given = self.ask(qid, f'{kind}:{name} ({rel}) has no commit in git: its creation date (YYYY-MM-DD)?',
                         self.ctx.today)  # fmt: skip
        if given is None:
            return None
        if not DATE_RE.fullmatch(given):
            self.bad(qid, given, 'a date YYYY-MM-DD')
            return None
        return f'{given}T00:00:00Z'

    def ready(self, name, text, readme):
        """ready of a request in to-do: its README table (Ready true, Ideas false), else its **State:** (ready,
        idea), else the answer to ready:<name>."""
        if readme.get('ready') is not None:
            return readme['ready']
        found = re.search(r'^\*\*State:\*\*\s*([A-Za-z]+)', text, re.MULTILINE)
        word = found.group(1).lower() if found else ''
        if word in ('ready', 'idea'):
            return word == 'ready'
        qid = f'ready:{name}'
        given = self.ask(qid, f'request:{name} is in to-do with no README row and no **State:**: ready?', 'false')
        if given in ('true', 'false'):
            return given == 'true'
        if given is not None:
            self.bad(qid, given, 'true or false')
        return None

    def branch(self, name, siblings):
        """(branch, type) of a request in doing: its start commit or remote branch, else the answer to
        branch:<name> (a branch or none; suggested: the branch of another part of the same request in doing)."""
        branch = self.start_branch(name)
        if branch is None:
            family = PART_RE.match(name)
            kin = [n for n in siblings if n != name and family and PART_RE.match(n)
                   and PART_RE.match(n).group(1) == family.group(1)]  # fmt: skip
            guess = next((b for b in (self.start_branch(n) for n in sorted(kin)) if b), None)
            qid = f'branch:{name}'
            given = self.ask(qid, f'request:{name} is in doing and neither its start commit nor a remote branch names '
                                  'its branch: the branch?', guess or 'none')  # fmt: skip
            if given is None or given == 'none':
                return None, None
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]*', given):
                self.bad(qid, given, 'a branch name or none')
                return None, None
            branch = given
        prefix = branch.split('/', 1)[0]
        return branch, (prefix if prefix in self.ctx.schema['$defs']['type']['enum'] else None)

    def field_answers(self, kind, name, fields):
        """Applies the answers field:<kind>:<name>:<field> (any field set may change) to a new item's fields."""
        for qid, value in self.answers.items():
            head = f'field:{kind}:{name}:'
            if not qid.startswith(head):
                continue
            self.used.add(qid)
            field = qid[len(head) :]
            if field not in SETTABLE[kind]:
                self.bad(qid, field, f'a field of a {kind}: {", ".join(SETTABLE[kind])}')
                continue
            parsed = parse_value(value)
            self.answered.add((kind, name, field))
            if parsed is None:
                fields.pop(field, None)
            else:
                fields[field] = parsed

    def classify(self, state):
        """{(kind, name): {entry?, coll?, rel, keep?, derived?}} of every item, and the request and plan names."""
        found = self.survey()
        indexed = {}
        for coll, item in entries(state):
            if not is_entry(item):
                self.problems.append(f'{self.ctx.top}/{coll}/{INDEX}: {label(item)} is not an entry (run check)')
                continue
            key = (item['kind'], item['name'])
            if key in indexed:
                self.problems.append(f'{label(item)} has two entries (run check)')
            indexed[key] = (coll, item)
        for key, locs in list(found.items()):
            kept = [(rel, loc) for rel, loc in locs if loc not in ARCHIVE_STATUSES or
                    (key in indexed and indexed[key][1].get('path') == rel)]  # fmt: skip
            orphans = [rel for rel, loc in locs if loc in ARCHIVE_STATUSES and (rel, loc) not in kept]
            other = ('plan' if key[0] == 'request' else 'request', key[1])
            for rel in orphans:
                owned = other in indexed and indexed[other][1].get('path') == rel
                if not owned and key[0] == 'request':
                    self.problems.append(f'{rel} is in the archive with no entry: an archived file is never guessed')
            if kept:
                found[key] = kept
            else:
                del found[key]
        names = {k: {n for kk, n in set(indexed) | set(found) if kk == k} for k in KINDS}
        return found, indexed, names

    def build(self):
        """(state, changes, moves, edits, readme edits, report) of the run; self.asks and self.problems say what is
        open, in which case nothing of it is written."""
        ctx = self.ctx
        state = load_state(ctx)
        found, indexed, names = self.classify(state)
        req_readme, plan_readme = self.readmes()
        report, items, moves, sources = [], {}, [], {}
        status_of = {key: hit[1]['status'] for key, hit in indexed.items()}
        derived = {}
        for key in sorted(set(indexed) | set(found), key=lambda k: (k[0] != 'request', k)):
            kind, name = key
            locs = found.get(key, [])
            hit = indexed.get(key)
            if hit and not locs:
                where = hit[1].get('path')
                self.problems.append(f'{kind}:{name} is indexed ({where}) and its file is nowhere: restore it '
                                     '(git show ORIG_HEAD:<path>, or the merged side) and run again')  # fmt: skip
                continue
            if hit and len(locs) == 2 and hit[1].get('path') in [r for r, _l in locs]:
                other = [(r, lo) for r, lo in locs if r != hit[1].get('path')]
                if other[0][0] in self.theirs:
                    self.removals.append(hit[1]['path'])
                    report.append(f'replaced: {hit[1]["path"]} by {other[0][0]}, the side the merge brought')
                    locs = other
            if len(locs) > 1:
                self.problems.append(f'{kind}:{name} has {len(locs)} files ({", ".join(r for r, _l in locs)}): keep '
                                     'one and run again')  # fmt: skip
                continue
            rel, loc = locs[0]
            sources[key] = rel
            if hit and rel == hit[1].get('path'):
                items[key] = hit[1]
                continue
            text = self.text(rel)
            if kind == 'request':
                info = self.request_status(name, loc, req_readme.get(name, {}))
            else:
                info = self.plan_status(name, loc, plan_readme.get(name, {}), text, names['request'])
            if info is not None:
                derived[key] = info
                status_of[key] = info['status']
        created = {key: hit[1]['history'][0]['at'] for key, hit in indexed.items()
                   if isinstance(hit[1].get('history'), list) and hit[1]['history']
                   and isinstance(hit[1]['history'][0], dict)}  # fmt: skip
        for key, info in sorted(derived.items(), key=lambda e: (e[0][0] != 'request', e[0])):
            kind, name = key
            if key in indexed:
                entry = self.moved_existing(indexed[key][1], info, sources[key])
                if entry is not None:
                    items[key] = entry
                continue
            entry = self.new_entry(kind, name, info, sources[key], req_readme, plan_readme, derived, created)
            if entry is not None:
                items[key] = entry
                created[key] = entry['history'][0]['at']
        for key, entry in list(items.items()):
            if key in indexed and entry is indexed[key][1]:
                items[key] = self.refreshed(entry, plan_readme.get(key[1], {}), names['request'])
        for key, entry in sorted(items.items()):
            if key not in indexed and entry.get('by') and entry['by'] not in names[key[0]]:
                report.append(f'note: {key[0]}:{key[1]} by {entry.pop("by")}: no {key[0]} by that name, not recorded')
        self.links(items, indexed, sources, req_readme, status_of, names)
        changes = self.collections(state, items)
        for key, entry in items.items():
            if sources.get(key) and sources[key] != entry['path']:
                moves.append((sources[key], entry['path']))
                report.append(f'moved: {sources[key]} -> {entry["path"]}')
        edits = []
        for key, entry in sorted(items.items()):
            if key not in sources:
                continue
            text = self.text(sources[key])
            new, removed = strip_file(key[0], text)
            if new != text:
                edits.append((entry['path'], new))
                report.append(f'edited: {entry["path"]} (removed: {", ".join(removed)})')
        readme_edits = []
        for coll in ('requests', 'plans'):
            path = os.path.join(ctx.root, coll, 'README.md')
            text = read_text(path)
            if text is None:
                continue
            new, removed = strip_readme(text)
            if new != text:
                readme_edits.append((path, new))
                report.append(f'readme: {shown(ctx, path)} (removed: {"; ".join(removed)})')
        return state, changes, moves, edits, readme_edits, report

    def moved_existing(self, entry, info, rel):
        """An indexed item whose file is elsewhere: the same status, its file goes back to its path; another status
        reachable by allowed transitions, the entry moves there now (status, path, since, history; a delivered
        request gets its sha); else a problem."""
        kind, name, status = entry['kind'], entry['name'], entry['status']
        if info['status'] == status:
            return entry
        trail = transition_path(kind, status, info['status'])
        if trail is None:
            self.problems.append(f'{kind}:{name} is {status} in the index and its file {rel} says {info["status"]}: '
                                 'no allowed transition leads there; move the file back and run again')  # fmt: skip
            return None
        new = copy.deepcopy(entry)
        new['history'] = list(new.get('history') or []) + [
            status_event(self.ctx, a, b) for a, b in zip(trail, trail[1:])
        ]
        new.update(
            status=info['status'], path=expected_path(self.ctx, kind, name, info['status']), since=self.ctx.today
        )
        if info.get('sha') and not new.get('repos'):
            new['repos'] = [{'name': self.repo, 'sha': info['sha']}]
        if info.get('request'):
            new['request'] = info['request']
        for field in ('reason', 'by'):
            if info.get(field):
                new[field] = info[field]
        return new

    def refreshed(self, entry, readme_plan, requests):
        """An indexed item in its place: a delivered request with no repos gets the sha git now gives; a plan in
        planning whose README row or status line now names a request is promoted. Else the entry as it is."""
        if entry['kind'] == 'request' and entry['status'] in DELIVERED and not entry.get('repos'):
            sha = self.base_sha(entry['name'])
            if sha is not None:
                self.filled.append(f'filled: request:{entry["name"]} repos {self.repo} {sha}')
                return {**entry, 'repos': [{'name': self.repo, 'sha': sha}]}
        if entry['kind'] == 'plan' and entry['status'] == 'planning':
            links = [n for n in self.plan_links(readme_plan, self.text(entry['path'])) if n in requests]
            if links and not readme_plan.get('pending'):
                return self.moved_existing(entry, {'status': 'promoted', 'request': links[0]}, entry['path'])
        return entry

    def new_entry(self, kind, name, info, rel, req_readme, plan_readme, derived, created):
        """The entry of an item the index does not hold yet, or None while a question is open."""
        text = self.text(rel)
        created_at = self.created(kind, name, rel)
        if created_at is None:
            return None
        moved_at = max(created_at, self.arrived_at(rel) or created_at)
        fields = {'summary': md_title(text, name)}
        status = info['status']
        if kind == 'request':
            readme = req_readme.get(name, {})
            if status == 'to-do':
                ready = self.ready(name, text, readme)
                if ready is None:
                    return None
                fields['ready'] = ready
            if readme.get('round') is not None and status in ('to-do', 'doing'):
                fields['round'] = readme['round']
            if status == 'doing':
                siblings = sorted(k[1] for k, d in derived.items() if k[0] == 'request' and d['status'] == 'doing')
                branch, type_ = self.branch(name, siblings)
                if branch:
                    fields['branch'] = branch
                if type_:
                    fields['type'] = type_
            if info.get('sha'):
                fields['repos'] = [{'name': self.repo, 'sha': info['sha']}]
        else:
            crit = plan_readme.get(name, {}).get('criticality')
            found = re.search(r'Criticality:\**\s*(high|medium|low)\b', '\n'.join(text.split('\n')[:12]))
            crit = crit or (found.group(1) if found else None)
            if crit:
                fields['criticality'] = crit
            if info.get('request'):
                fields['request'] = info['request']
                other = created.get(('request', info['request']))
                moved_at = max(created_at, other or created_at)
            else:
                moved_at = created_at if status == 'planning' else moved_at
        for field in ('reason', 'by'):
            if info.get(field):
                fields[field] = info[field]
        self.field_answers(kind, name, fields)
        return migrate_entry(self.ctx, kind, name, status, created_at, moved_at, fields)

    def links(self, items, indexed, sources, req_readme, status_of, names):
        """The plan of each new request, then the after and notWith of each new request not dropped, from its README
        note and its header: a part (<x>-part-N) comes after <x>-part-(N-1), required; every other after is asked
        (after:<request>:<name>), a notWith naming no request too (notWith:<request>:<name>)."""
        new = {k[1]: items.get(k) for k in sources if k[0] == 'request' and k not in indexed}
        texts = {
            n: (header_text(self.text(sources[('request', n)])), req_readme.get(n, {}).get('note', '')) for n in new
        }
        plans = {k[1]: e for k, e in items.items() if k[0] == 'plan'}
        active = {n for n in new if status_of.get(('request', n)) != 'dropped'}
        for name, entry in sorted(new.items()):
            if entry is None or 'plan' in entry or ('request', name, 'plan') in self.answered:
                continue
            header, note = texts[name]
            plan = next((p for p in DESIGN_RE.findall(header) + DESIGN_RE.findall(note) if p in names['plan']), None)
            plan = plan or next((p for p, e in sorted(plans.items()) if e.get('request') == name), None)
            if plan:
                entry['plan'] = plan
        pairs = {}
        for name in sorted(active):
            part = PART_RE.match(name)
            if part and int(part.group(2)) > 1 and f'{part.group(1)}-part-{int(part.group(2)) - 1}' in names['request']:
                pairs[('after', name, f'{part.group(1)}-part-{int(part.group(2)) - 1}')] = {'parts': True}
            for source, text in zip(('header', 'README'), texts[name]):
                for kind, written_names, hint, snippet in dependencies_in(text):
                    for written in written_names:
                        dep, target = (written, name) if kind == 'before' else (name, written)
                        if dep == target or (kind == 'before' and dep not in active):
                            continue
                        key = ('notWith' if kind == 'notWith' else 'after', dep, target)
                        found = pairs.setdefault(
                            key, {'hint': False, 'source': f'{source} of {name}', 'snippet': snippet}
                        )
                        found['hint'] = found.get('hint', False) or hint
        for (kind, dep, target), found in sorted(pairs.items()):
            entry = new[dep] if new[dep] is not None else {'name': dep}
            if ('request', dep, kind) in self.answered:
                continue
            if found.get('parts'):
                self.add_after(entry, target, 'required')
                continue
            resolved = target in names['request']
            where = f'{found["source"]}: "{found["snippet"]}"'
            if kind == 'notWith':
                if resolved:
                    self.add_not_with(entry, target)
                    continue
                qid = f'notWith:{dep}:{target}'
                given = self.ask(qid, f'request:{dep} never at the same time as `{target}`, no request by that name: '
                                      f'which request, or none? ({where})', 'none')  # fmt: skip
                if given is None or given == 'none':
                    continue
                if given in names['request']:
                    self.add_not_with(entry, given)
                else:
                    self.bad(qid, given, 'a request or none')
                continue
            qid = f'after:{dep}:{target}'
            if resolved:
                suggestion = order_suggestion(status_of.get(('request', dep)), status_of.get(('request', target)),
                                              found['hint'])  # fmt: skip
                question = f'request:{dep} after request:{target}: required, suggested or none? ({where})'
            else:
                family = sorted((int(PART_RE.match(n).group(2)), n) for n in names['request']
                                if PART_RE.match(n) and PART_RE.match(n).group(1) == target)  # fmt: skip
                order = 'required' if found['hint'] else 'suggested'
                suggestion = f'{family[-1][1]} {order}' if family else 'none'
                question = (f'request:{dep} after `{target}`, no request by that name: <request> required|suggested, '
                            f'or none? ({where})')  # fmt: skip
            given = self.ask(qid, question, suggestion)
            if given is None:
                continue
            parsed = parse_dependency_answer(given, names['request'])
            if parsed is None or (not resolved and parsed[1] in ORDERS and parsed[0] is None):
                self.bad(qid, given, 'required, suggested, none or <request> required|suggested')
                continue
            other, order = parsed
            if order != 'none':
                self.add_after(entry, other or target, order)

    @staticmethod
    def add_after(entry, name, order):
        """Adds an after to an entry, once per name (required wins), sorted by name."""
        if name == entry['name']:
            return
        afters = [dict(a) for a in entry.get('after') or []]
        twin = next((a for a in afters if a.get('name') == name), None)
        if twin is None:
            afters.append({'name': name, 'order': order})
        elif order == 'required':
            twin['order'] = 'required'
        entry['after'] = sorted(afters, key=lambda a: a['name'])

    @staticmethod
    def add_not_with(entry, name):
        """Adds a notWith to an entry, once, sorted."""
        if name != entry['name']:
            entry['notWith'] = sorted(set(entry.get('notWith') or []) | {name})

    def collections(self, state, items):
        """{collection: its entries} of the collections whose entries the run changes."""
        out = {}
        for coll in COLLECTIONS:
            want = [e for (kind, _n), e in sorted(items.items()) if collection_of(kind, e['status']) == coll]
            if dump(want) != dump(items_of(state[coll])):
                out[coll] = want
        return out


def take_theirs(ctx, top):
    """Resolves every conflicted path under the data root of a merge in progress to the side the merge brings (stage
    3: its content, staged; no stage 3: the path removed), and stages it: (the lines it prints, the paths it took
    from that side, relative to the folder above the data root)."""
    rel = os.path.relpath(os.path.realpath(ctx.root), top).replace(os.sep, '/')
    out = git_raw(['ls-files', '-u', '-z', '--', rel], top)
    stages = {}
    for record in (out or b'').decode('utf-8', 'surrogateescape').split('\0'):
        if record:
            meta, path = record.split('\t', 1)
            stages.setdefault(path, set()).add(meta.split()[2])
    if stages and git(['rev-parse', '-q', '--verify', 'MERGE_HEAD'], top) is None:
        raise Refused(f'conflicted paths under {ctx.top}/ and no merge in progress (a rebase or a cherry-pick?): '
                      '--theirs takes the side a merge of developer brings, only in a merge')  # fmt: skip
    lines, taken = [], []
    above = os.path.relpath(os.path.realpath(ctx.parent), top).replace(os.sep, '/')
    for path in sorted(stages):
        if '3' in stages[path]:
            git_write(['checkout', '--theirs', '--', path], top)
            git_write(['add', '--', path], top)
            lines.append(f'theirs: {path}')
            taken.append(path if above == '.' else os.path.relpath(path, above).replace(os.sep, '/'))
        else:
            git_write(['rm', '-q', '-f', '--ignore-unmatch', '--', path], top)
            lines.append(f'theirs: {path} removed (the merged side has none)')
    return lines, taken


def read_answers(ctx, path):
    """The answers of --answers: a JSON object of question id -> answer (text), in a file outside the data root."""
    if path is None:
        return {}
    real, root = os.path.realpath(path), os.path.realpath(ctx.root)
    if real == root or real.startswith(root + os.sep):
        raise Usage(f'--answers {path}: a file outside {ctx.top}/, never part of the migration')
    text = read_text(path)
    try:
        data = json.loads(text) if text is not None else None
    except ValueError as error:
        raise Usage(f'--answers {path}: not JSON: {error}') from error
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        raise Usage(f'--answers {path}: expected {{"<id>": "<answer>", ...}}, each answer a text')
    return data


def migrate_base(ctx, top, given):
    """The base whose first-parent line gives the sha of a delivered request: --base, else origin/developer, else
    developer; None when there is none."""
    candidates = [given] if given else ['origin/developer', 'developer']
    for ref in candidates:
        if git(['rev-parse', '-q', '--verify', f'{ref}^{{commit}}'], top):
            return ref
    if given:
        raise Usage(f'--base {given}: no such commit')
    return None


def cmd_migrate(ctx, opts, _args):
    """The maintenance's one move to the index: computed whole, written only when nothing is open and the result
    passes check; it never commits."""
    repo = opts.get('--repo', '')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]*', repo):
        raise Usage('migrate needs --repo <name>: the repository the sha of a delivered request is recorded for')
    top = git(['rev-parse', '--show-toplevel'], ctx.root)
    if top is None:
        raise Refused(f'migrate reads git: {ctx.top}/ is not in a git work tree')
    top = os.path.realpath(top.strip())
    lines, theirs = take_theirs(ctx, top) if '--theirs' in opts else ([], [])
    for line_ in lines:
        print(line_)
    rel = os.path.relpath(os.path.realpath(ctx.root), top).replace(os.sep, '/')
    if git(['ls-files', '-u', '--', rel], top):
        raise Refused(f'a merge left conflicted paths under {ctx.top}/: run migrate --theirs (the sync, in --help)')
    answers = read_answers(ctx, opts.get('--answers'))
    run = Migration(ctx, top, repo, migrate_base(ctx, top, opts.get('--base')), answers, theirs)
    state, changes, moves, edits, readmes, report = run.build()
    unused = sorted(set(answers) - run.used)
    if run.problems or run.asks:
        for problem in run.problems:
            print(f'problem: {problem}')
        for qid, question, suggestion in run.asks:
            print(f'open {qid}: {question} -- suggested: {suggestion}')
        if unused:
            print(f'note: answers not used: {", ".join(unused)}')
        raise Refused(f'{len(run.asks)} open questions, {len(run.problems)} problems: nothing written. Answer each '
                      f'in a JSON file outside {ctx.top}/, {{"<id>": "<answer>", ...}}, and run again with --answers '
                      '<file>')  # fmt: skip
    if not (changes or moves or edits or readmes or run.removals):
        print(f'already: {ctx.top}/ is on the index; nothing to change')
        return EXIT_OK
    files = scan_files(ctx)
    future_files = dict(files)
    for path in run.removals:
        future_files.pop(path, None)
    for source, target in moves:
        future_files.pop(source, None)
        future_files[target] = ctx.absolute(source)
    future = {coll: dict(col) for coll, col in state.items()}
    for coll, items in changes.items():
        future[coll]['data'] = {'version': VERSION, 'items': items}
        future[coll]['error'] = None
    fails = check_state(ctx, future, future_files)
    if fails:
        raise Refused('\n'.join(['the result would fail check; nothing written:', *fail_lines(fails)]))
    for coll in COLLECTIONS:
        if coll in changes:
            write_index(ctx, state[coll], changes[coll])
    for path in run.removals:
        os.remove(ctx.absolute(path))
    for source, target in moves:
        move_file(ctx, source, target)
    for path, text in edits:
        write_text(ctx.absolute(path), text)
    for path, text in readmes:
        write_text(path, text)
    old = os.path.join(ctx.root, 'requests', 'done')
    if os.path.isdir(old) and not os.path.islink(old) and not os.listdir(old):
        os.rmdir(old)
    counts = {coll: len(items_of(future[coll])) for coll in COLLECTIONS}
    print(f'migrated: {counts["requests"]} requests, {counts["plans"]} plans, {counts["archive"]} archived or dropped; '
          f'{len(moves)} moved, {len(edits)} edited, {len(readmes)} READMEs; check OK')  # fmt: skip
    for line_ in report + run.filled:
        print(line_)
    unset = {}
    for coll in ('requests', 'plans'):
        for item in items_of(future[coll]):
            for field in ('focus', 'criticality', 'priority') + (('type',) if item['kind'] == 'request' else ()):
                if field not in item:
                    unset[field] = unset.get(field, 0) + 1
    if unset:
        print('unset (optional; set <name> <field>=<value> in a branch): '
              + ', '.join(f'{f} on {n}' for f, n in sorted(unset.items())))  # fmt: skip
    if unused:
        print(f'note: answers not used: {", ".join(unused)}')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# The shape of a commit

ITEM_MODE = '100644'


def git_raw(args, cwd):
    """The bytes a read-only git command prints, or None when it fails."""
    try:
        done = subprocess.run(
            ['git', '-C', cwd, *args],
            capture_output=True,
            check=False,
            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'},
        )
    except OSError:
        return None
    return done.stdout if done.returncode == 0 else None


def commit_changes(top, parent, sha):
    """{path: (old mode, new mode, old blob, new blob)} of every path a commit changes against its parent, renames
    seen as a deletion and an addition (an absent side: mode 000000)."""
    raw = git_raw(['diff-tree', '-r', '-z', '--no-renames', '--raw', parent, sha], top)
    if raw is None:
        raise Refused(f'git cannot read the changes of {sha[:12]}')
    fields = raw.decode('utf-8', 'surrogateescape').split('\0')
    changes = {}
    for pos in range(0, len(fields) - 1, 2):
        old_mode, new_mode, old_blob, new_blob, _status = fields[pos].lstrip(':').split(' ')
        changes[fields[pos + 1]] = (old_mode, new_mode, old_blob, new_blob)
    return changes


def tree_records(top, rev, prefix):
    """({(kind, name): (collection, entry)}, {collection: the index without its items}, [failures]) of the indexes of
    the data root at a commit (prefix: the data root's path in the repository, with its final /)."""
    records, docs, fails = {}, {}, []
    for coll in COLLECTIONS:
        rel = f'{prefix}{coll}/{INDEX}'
        blob = git_raw(['cat-file', 'blob', f'{rev}:{rel}'], top)
        if blob is None:
            docs[coll] = None
            continue
        try:
            data = json.loads(blob.decode('utf-8'))
        except (ValueError, UnicodeDecodeError) as error:
            fails.append(f'{rel} at {rev[:12]}: not valid JSON ({error})')
            continue
        if not isinstance(data, dict) or not isinstance(data.get('items'), list):
            fails.append(f'{rel} at {rev[:12]}: not an index')
            continue
        docs[coll] = {k: v for k, v in data.items() if k != 'items'}
        for item in data['items']:
            if not is_named(item):
                fails.append(f'{rel} at {rev[:12]}: an item with no kind and name')
                continue
            key = (item['kind'], item['name'])
            if key in records:
                fails.append(f'{rel} at {rev[:12]}: {label(item)} is there twice')
            records[key] = (coll, item)
    return records, docs, fails


def is_named(item):
    """True when an entry is an object with a text kind and name."""
    return isinstance(item, dict) and isinstance(item.get('kind'), str) and isinstance(item.get('name'), str)


def appended(history, before, event):
    """True when a history is the one before plus one entry at its end: the event given and an at of the clock's
    form, nothing else."""
    if not isinstance(history, list) or not isinstance(before, list) or len(history) != len(before) + 1:
        return False
    last = history[-1]
    if not isinstance(last, dict) or not NOW_RE.fullmatch(str(last.get('at'))):
        return False
    return same_json(history[:-1], before) and same_json(last, {'at': last['at'], **event})


def shape_key(spec, old, new):
    """The (kind, name) a name of shape names among the entries of the two sides; unknown or ambiguous: usage."""
    given, name = parse_name(spec)
    keys = sorted({k for k in (*old, *new) if k[0] in KINDS and k[1] == name and given in (None, k[0])})
    if not keys:
        raise Usage(f'shape: no entry {spec} in the commit or its parent')
    if len(keys) > 1:
        raise Usage(f'{name} is both a plan and a request: say plan:{name} or request:{name}')
    return keys[0]


def item_file(ctx, prefix, path):
    """The repository path of an entry's path (relative to the folder above the data root), or None for a path
    outside the data root."""
    if not isinstance(path, str) or not path.startswith(f'{ctx.top}/'):
        return None
    return prefix + path[len(ctx.top) + 1 :]


def shape_item(ctx, prefix, key, old, new, changes, opts):
    """The failures of one item of the operation: its entry and its file. Returns (failures, its repository paths)."""
    who = f'{key[0]}:{key[1]}'
    if '--add' in opts:
        if old is not None:
            return [f'{who}: already in the indexes of the parent, not an addition'], set()
        if new is None:
            return [f'{who}: no entry in the commit'], set()
        _coll, entry = new
        fails = []
        status = INITIAL[key[0]]
        if entry.get('status') != status:
            fails.append(f'{who}: an addition is {status}, not {entry.get("status")}')
        if not appended(entry.get('history'), [], {'event': 'status', 'from': None, 'to': status}):
            fails.append(f'{who}: the history of an addition is its creation alone')
        path = item_file(ctx, prefix, entry.get('path'))
        if path is None or entry.get('path') != expected_path(ctx, key[0], key[1], status):
            fails.append(f'{who}: path {entry.get("path")} is not the folder of {status}')
            return fails, set()
        change = changes.get(path)
        if change is None or change[0] != '000000' or change[1] != ITEM_MODE:
            fails.append(f'{who}: its file {path} is not added, as a regular file, by the commit')
        return fails, {path}
    if old is None:
        return [f'{who}: no entry in the parent: an addition is shape --add'], set()
    if new is None:
        return [f'{who}: its entry left the indexes'], set()
    (_old_coll, before), (new_coll, after) = old, new
    fails = []
    extra = set(opts.get('--set', '').split(',')) - {''}
    for field in sorted(set(before) | set(after)):
        if field in MOVED or field in extra:
            continue
        if not same_json(before.get(field, MISSING), after.get(field, MISSING)):
            was, now = shown_value(before.get(field, MISSING)), shown_value(after.get(field, MISSING))
            fails.append(f'{who}: field {field} changed ({was} -> {now}), not a field of this operation')
    source, target = before.get('status'), after.get('status')
    old_path, new_path = item_file(ctx, prefix, before.get('path')), item_file(ctx, prefix, after.get('path'))
    if source == target:
        for field in MOVED:
            if not same_json(before.get(field, MISSING), after.get(field, MISSING)):
                fails.append(f'{who}: {field} changed with no status change')
        if '--to' in opts and target != opts['--to']:
            fails.append(f'{who}: is {target}, not {opts["--to"]}')
        if not extra and '--edited' not in opts:
            fails.append(f'{who}: its status did not change: not a move')
        change = changes.get(old_path) if old_path else None
        if change is not None and ('--edited' not in opts or change[0] != ITEM_MODE or change[1] != ITEM_MODE):
            fails.append(f'{who}: its file {old_path} changed (content or mode), not part of this operation')
        return fails, {old_path} if old_path else set()
    allowed = TRANSITIONS.get(key[0], {}).get(source, ())
    if target not in allowed:
        fails.append(f'{who}: {source} -> {target} is not an allowed transition')
    if '--to' in opts and target != opts['--to']:
        fails.append(f'{who}: moved to {target}, not {opts["--to"]}')
    if target not in ALL_STATUSES or new_coll != collection_of(key[0], target):
        fails.append(f'{who}: its entry is in {new_coll}/{INDEX}, not the collection of {target}')
    for side, item, status in (('parent', before, source), ('commit', after, target)):
        if item.get('path') != expected_path(ctx, key[0], key[1], status):
            fails.append(f'{who}: path {item.get("path")} in the {side} is not the folder of {status}')
    if not isinstance(after.get('since'), str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', after['since']):
        fails.append(f'{who}: since {shown_value(after.get("since"))} is not a date')
    if not appended(after.get('history'), before.get('history'), {'event': 'status', 'from': source, 'to': target}):
        event = f'{{"at", "event": "status", "from": {shown_value(source)}, "to": {shown_value(target)}}}'
        fails.append(f'{who}: history must gain exactly one entry, {event}, and keep the others as they were')
    if old_path is None or new_path is None or old_path == new_path:
        return fails, set()
    gone, came = changes.get(old_path), changes.get(new_path)
    if gone is None or gone[1] != '000000' or came is None or came[0] != '000000':
        fails.append(f'{who}: its file does not move from {old_path} to {new_path} in the commit')
    elif gone[0] != ITEM_MODE or came[1] != ITEM_MODE:
        fails.append(f'{who}: its file is not a regular file on both sides ({gone[0]} -> {came[1]})')
    elif gone[2] != came[3] and '--edited' not in opts:
        fails.append(f'{who}: its file {old_path} -> {new_path} is not a pure rename: its content changed')
    return fails, {old_path, new_path}


def cmd_shape(ctx, opts, args):
    """Says whether a commit of the repository holding the data root is the operation on the items given and nothing
    else."""
    if '--add' in opts and ('--to' in opts or '--set' in opts):
        raise Usage('shape: --add goes alone (an addition is in its first status)')
    for field in opts.get('--set', '').split(','):
        if field and (field in MOVED or field in FIXED or field not in SETTABLE['request'] + SETTABLE['plan']):
            raise Usage(f'shape --set: {field} is not a field set by set')
    if '--to' in opts and opts['--to'] not in ALL_STATUSES:
        raise Usage(f'shape --to: unknown status {opts["--to"]!r}')
    top = git(['rev-parse', '--show-toplevel'], ctx.root)
    if top is None:
        raise Refused(f'{ctx.top}/ is not in a git work tree')
    top = os.path.realpath(top.strip())
    prefix = os.path.relpath(os.path.realpath(ctx.root), top).replace(os.sep, '/')
    prefix = '' if prefix == '.' else prefix + '/'
    revs = (git(['rev-list', '--parents', '-n', '1', f'{args[0]}^{{commit}}', '--'], top) or '').split()
    if not revs:
        raise Usage(f'shape: not a commit: {args[0]}')
    if len(revs) != 2:
        raise Refused(f'{revs[0][:12]} has {len(revs) - 1} parents: a commit of an operation has one')
    sha, parent = revs
    old, old_docs, fails = tree_records(top, parent, prefix)
    new, new_docs, new_fails = tree_records(top, sha, prefix)
    fails += new_fails
    keys = [shape_key(spec, old, new) for spec in args[1:]]
    for coll in COLLECTIONS:
        before, after = old_docs.get(coll), new_docs.get(coll)
        if before is not None and after is not None and not same_json(before, after):
            fails.append(f'{prefix}{coll}/{INDEX}: its fields besides items changed')
    for key in sorted(set(old) | set(new)):
        if key in keys:
            continue
        before, after = old.get(key), new.get(key)
        if before is None or after is None or before[0] != after[0] or canonical(before[1]) != canonical(after[1]):
            fails.append(f'{key[0]}:{key[1]}: its entry changed, and it is not an item of this operation')
    changes = commit_changes(top, parent, sha)
    allowed = {f'{prefix}{coll}/{INDEX}' for coll in COLLECTIONS}
    for key in keys:
        item_fails, paths = shape_item(ctx, prefix, key, old.get(key), new.get(key), changes, opts)
        fails += item_fails
        allowed |= paths
    for path in sorted(changes):
        if path not in allowed:
            fails.append(f'{path}: changed by the commit, and not a file of this operation')
        elif path.endswith(f'/{INDEX}') and changes[path][1] not in (ITEM_MODE, '000000'):
            fails.append(f'{path}: not a regular file')
    if fails:
        lines = fail_lines([('shape', f) for f in fails])
        raise Refused('\n'.join([f'{sha[:12]} is not that operation alone:', *lines]))
    print(f'shape: ok {sha[:12]} ({", ".join(f"{k}:{n}" for k, n in keys)})')
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# The merge driver


class Conflict(Exception):
    """An index merge that stops: the records and fields that conflict, for a person."""

    def __init__(self, lines):
        """Keeps one line per conflict."""
        super().__init__('\n'.join(lines))
        self.lines = lines


def canonical(value):
    """A JSON value as comparable text: keys sorted, types kept (1 is not true)."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def read_side(path, side):
    """The entries of one side of a merge, {(kind, name): entry}: an empty or missing file is an empty index (git
    gives an empty base when both sides added the file). Unreadable, not an index or a duplicated record: Conflict."""
    raw = read_raw(path)
    text = raw.decode('utf-8', 'replace') if raw is not None else ''
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError as error:
        raise Conflict([f'{side}: not valid JSON ({error})']) from error
    if not isinstance(data, dict) or not isinstance(data.get('items'), list) or data.get('version') != VERSION:
        raise Conflict([f'{side}: not an index of the form {{"version": {VERSION}, "items": [...]}}'])
    records = {}
    for pos, item in enumerate(data['items']):
        if not isinstance(item, dict) or not isinstance(item.get('kind'), str) or not isinstance(item.get('name'), str):
            raise Conflict([f'{side}: item {pos} has no kind and name'])
        key = (item['kind'], item['name'])
        if key in records:
            raise Conflict([f'{side}: {label(item)} is there twice'])
        records[key] = item
    return records


MISSING = object()


def pick(base, ours, theirs):
    """The merge of one value of three: (True, value) when at most one side changed it or both changed it alike;
    (False, None) when the two sides changed it two ways. MISSING stands for an absent field or record."""
    if pick_same(ours, theirs):
        return True, ours
    if pick_same(ours, base):
        return True, theirs
    if pick_same(theirs, base):
        return True, ours
    return False, None


def pick_same(a, b):
    """True when two values (or MISSING) are equal."""
    if a is MISSING or b is MISSING:
        return a is b
    return canonical(a) == canonical(b)


def shown_value(value):
    """A value as a conflict line names it."""
    if value is MISSING:
        return '(none)'
    return value if isinstance(value, str) else canonical(value)


def merge_history(name, base, ours, theirs):
    """The history of a record both sides changed: the base, then the entries each side appended, ordered by their at
    (ours first at the same second), an entry both appended once. A side that did not keep the base history, or two
    sides that both appended a status change, conflict."""
    base_list = base if isinstance(base, list) else []
    lists = {'ours': ours if isinstance(ours, list) else [], 'theirs': theirs if isinstance(theirs, list) else []}
    appended = {}
    for side, values in lists.items():
        if [canonical(v) for v in values[: len(base_list)]] != [canonical(v) for v in base_list]:
            raise Conflict([f'{name}: history rewritten in {side} (the entries of the common base changed)'])
        appended[side] = values[len(base_list) :]
    mine = [canonical(v) for v in appended['ours']]
    rest = list(appended['ours'])
    for entry in appended['theirs']:
        key = canonical(entry)
        if key in mine:
            mine.remove(key)
        else:
            rest.append(entry)
    ours_status = [e for e in appended['ours'] if isinstance(e, dict) and e.get('event') == 'status']
    theirs_only = rest[len(appended['ours']) :]
    theirs_status = [e for e in theirs_only if isinstance(e, dict) and e.get('event') == 'status']
    if ours_status and theirs_status:
        return None
    order = sorted(range(len(rest)), key=lambda i: (str(rest[i].get('at')) if isinstance(rest[i], dict) else '', i))
    return base_list + [rest[i] for i in order]


def merge_transition(name, base, ours, theirs):
    """The fields of a move (status, path, since, history) of a record both sides changed, as one unit: {field:
    value or MISSING}. Two different moves, or a move on one side whose status fields the other also changed, conflict,
    naming the fields."""

    def unit(record):
        """The status fields of a record, MISSING for an absent one."""
        return {f: record.get(f, MISSING) for f in MOVED}

    units = {'base': unit(base), 'ours': unit(ours), 'theirs': unit(theirs)}
    if all(canonical_unit(units[s]) == canonical_unit(units['base']) for s in ('ours', 'theirs')):
        return units['base']
    status_fields = [f for f in MOVED if f != 'history']
    moved = {s: any(not pick_same(units[s][f], units['base'][f]) for f in status_fields) for s in ('ours', 'theirs')}
    if moved['ours'] and moved['theirs']:
        alike = all(pick_same(units['ours'][f], units['theirs'][f]) for f in status_fields)
        if not alike:
            changed = [f for f in status_fields if not pick_same(units['ours'][f], units['theirs'][f])]
            raise Conflict([
                f'{name}: two different transitions ({", ".join(changed)}): {shown_value(units["base"]["status"])} -> '
                f'{shown_value(units["ours"]["status"])} in ours, -> {shown_value(units["theirs"]["status"])} in '
                'theirs'
            ])  # fmt: skip
    history = merge_history(name, units['base']['history'], units['ours']['history'], units['theirs']['history'])
    if history is None:
        raise Conflict([
            f'{name}: two different transitions (status, history): each side appended its own status change '
            f'({shown_value(units["base"]["status"])} -> {shown_value(units["ours"]["status"])} in ours, -> '
            f'{shown_value(units["theirs"]["status"])} in theirs)'
        ])  # fmt: skip
    source = units['ours'] if moved['ours'] else units['theirs']
    result = {f: source[f] for f in status_fields}
    absent = all(units[s]['history'] is MISSING for s in units)
    result['history'] = MISSING if absent else history
    return result


def canonical_unit(unit):
    """The status fields of a record as comparable text."""
    return canonical({f: ('\0missing' if v is MISSING else v) for f, v in unit.items()})


def merge_record(key, base, ours, theirs):
    """The merge of one record both sides changed, two ways: the move as one unit (merge_transition), every other
    field on its own. Returns the record; Conflict names each field changed two ways."""
    name = f'{key[0]}:{key[1]}'
    base = base if base is not MISSING else {}
    conflicts, result = [], {}
    try:
        unit = merge_transition(name, base, ours, theirs)
    except Conflict as error:
        conflicts += error.lines
        unit = {}
    result.update({f: v for f, v in unit.items() if v is not MISSING})
    fields = sorted({*base, *ours, *theirs} - set(MOVED))
    for field in fields:
        ok, value = pick(base.get(field, MISSING), ours.get(field, MISSING), theirs.get(field, MISSING))
        if not ok:
            conflicts.append(
                f'{name}: field {field} changed two ways: {shown_value(base.get(field, MISSING))} -> '
                f'{shown_value(ours.get(field, MISSING))} in ours, -> {shown_value(theirs.get(field, MISSING))} in '
                'theirs'
            )  # fmt: skip
        elif value is not MISSING:
            result[field] = value
    if conflicts:
        raise Conflict(conflicts)
    return result


def merge_indexes(base, ours, theirs):
    """The merged entries of one index from its three states ({(kind, name): entry} each): what changed on one side
    only is applied, a change both made alike enters once, a record both changed is merged field by field. A record
    changed on one side and removed from this index on the other (deleted, or moved to another collection: archived,
    dropped) conflicts, and so does a record both sides added differently in a field they both set. Returns the
    items; Conflict lists every conflict."""
    conflicts, items = [], []
    for key in sorted({*base, *ours, *theirs}):
        b, o, t = (side.get(key, MISSING) for side in (base, ours, theirs))
        ok, value = pick(b, o, t)
        if ok:
            if value is not MISSING:
                items.append(value)
            continue
        name = f'{key[0]}:{key[1]}'
        if o is MISSING or t is MISSING:
            kept, gone = ('theirs', 'ours') if o is MISSING else ('ours', 'theirs')
            conflicts.append(
                f'{name}: changed in {kept} and removed from this index in {gone} (deleted, or moved to another '
                'collection: archived or dropped)'
            )  # fmt: skip
            continue
        try:
            items.append(merge_record(key, b, o, t))
        except Conflict as error:
            conflicts += error.lines
    if conflicts:
        raise Conflict(conflicts)
    return items


def merged_failures(schema, rel, items):
    """The failures of a merged index that its own file can show (the files and the other indexes are the full check's,
    after the merge): the schema, kind and name unique and every path once, the last status change an allowed
    transition. rel is the index's path in the repository (<data root>/<collection>/index.json)."""
    coll = os.path.basename(os.path.dirname(rel))
    if coll not in COLLECTIONS:
        return [('schema', f'{rel}: not the index of a collection ({", ".join(COLLECTIONS)})')]
    top = os.path.basename(os.path.dirname(os.path.dirname(rel))) or '.'
    ctx = Context(os.path.join(os.sep, 'merge', top), {}, '', schema)
    state = {
        c: {'file': '', 'raw': None, 'data': {'version': VERSION, 'items': []}, 'error': None} for c in COLLECTIONS
    }
    state[coll]['data'] = json.loads(dump(items))
    fails = schema_failures(ctx, state)
    listed = [(coll, i) for i in items_of(state[coll]) if is_entry(i)]
    keys, paths = {}, {}
    for _c, item in listed:
        keys[(item['kind'], item['name'])] = keys.get((item['kind'], item['name']), 0) + 1
        if isinstance(item.get('path'), str):
            paths.setdefault(item['path'], []).append(label(item))
    fails += [('unique', f'{k}:{n} is there {c} times') for (k, n), c in sorted(keys.items()) if c > 1]
    fails += [('unique', f'{p} is the path of {", ".join(o)}') for p, o in sorted(paths.items()) if len(o) > 1]
    fails += transition_failures(listed)
    return fails


def merge_driver(argv, schema_file=SCHEMA_FILE):
    """git's merge driver of an index: merge-driver <base> <ours> <theirs> <path> (%O %A %B %P). Writes the merged
    index into <ours> and returns 0; on a conflict leaves <ours> as it was, names each record and field on stderr and
    returns 1 (git marks the path conflicted)."""
    if len(argv) != 4:
        raise Usage('merge-driver <base> <ours> <theirs> <path> (git gives %O %A %B %P)')
    base_file, ours_file, theirs_file, rel = argv
    rel = rel.replace(os.sep, '/')
    try:
        sides = [read_side(f, s) for f, s in ((base_file, 'base'), (ours_file, 'ours'), (theirs_file, 'theirs'))]
        items = merge_indexes(*sides)
        fails = merged_failures(load_schema(schema_file), rel, items)
        if fails:
            raise Conflict(['the merged index would fail check:', *fail_lines(fails)])
    except (Conflict, Refused) as error:
        lines = error.lines if isinstance(error, Conflict) else [str(error)]
        print(f'index merge: {rel}: CONFLICT, the merge stops here for a person to resolve:', file=sys.stderr)
        for text in lines:
            print(f'  {text}', file=sys.stderr)
        print(f'  ours (HEAD) is left as it was in {rel}; theirs is the commit merged in. The model never resolves an '
              'index conflict: a person keeps one side (git checkout --ours or --theirs -- <path>), runs again with '
              'scripts/index.py the operations of the other side, then git add <path> and commits.',
              file=sys.stderr)  # fmt: skip
        return EXIT_FAILED
    text = dump(items).encode('utf-8')
    with open(ours_file, 'wb') as handle:
        handle.write(text)
    return EXIT_OK


# ---------------------------------------------------------------------------------------------------------------------
# Command line

# Per command: its options (name -> takes a value) and its number of arguments (least, most or None).
COMMANDS = {
    'list': ({'--status': True, '--kind': True, '--group': True, '--archive': False, '--json': False}, 0, 0),
    'show': ({'--json': False}, 1, 1),
    'find': ({'--archive': False}, 1, None),
    'next': ({'--all': False, '--json': False}, 0, 1),
    'add': ({'--file': True}, 2, None),
    'set': ({'--step': True}, 2, None),
    'move': ({'--request': True}, 2, 2),
    'drop': ({'--reason': True, '--by': True}, 1, 1),
    'archive': ({'--plans': False, '--requests': False, '--days': True}, 0, 0),
    'history': ({'--git': False}, 1, 1),
    'progress': ({'--json': False}, 1, 1),
    'eligible': ({}, 1, 1),
    'check': ({}, 0, 0),
    'shape': ({'--to': True, '--add': False, '--set': True, '--edited': False}, 2, None),
    'reached': ({'--at': True, '--workspace': True, '--json': False}, 1, 1),
    'migrate': ({'--repo': True, '--base': True, '--answers': True, '--theirs': False}, 0, 0),
}
HANDLERS = {
    'list': cmd_list,
    'show': cmd_show,
    'find': cmd_find,
    'next': cmd_next,
    'add': cmd_add,
    'set': cmd_set,
    'move': cmd_move,
    'drop': cmd_drop,
    'archive': cmd_archive,
    'history': cmd_history,
    'progress': cmd_progress,
    'eligible': cmd_eligible,
    'check': cmd_check,
    'shape': cmd_shape,
    'reached': cmd_reached,
    'migrate': cmd_migrate,
}


def parse_command(command, tokens):
    """(options, arguments) of a command; -- ends the options."""
    if command not in COMMANDS:
        raise Usage(f'unknown command: {command}')
    spec, least, most = COMMANDS[command]
    opts, args = {}, []
    pos = 0
    while pos < len(tokens):
        token = tokens[pos]
        pos += 1
        if token == '--':
            args += tokens[pos:]
            break
        if token.startswith('--'):
            option, sep, value = token.partition('=')
            if option not in spec:
                raise Usage(f'{command}: unknown option {option}')
            if option in opts:
                raise Usage(f'{command}: {option} given twice')
            if spec[option] and not sep:
                if pos >= len(tokens):
                    raise Usage(f'{command}: {option} needs a value')
                value = tokens[pos]
                pos += 1
            elif not spec[option] and sep:
                raise Usage(f'{command}: {option} takes no value')
            opts[option] = value
        else:
            args.append(token)
    if len(args) < least or (most is not None and len(args) > most):
        raise Usage(f'{command}: wrong number of arguments (python3 -I -B scripts/index.py --help)')
    return opts, args


def clock():
    """Now in UTC, YYYY-MM-DDTHH:MM:SSZ, from AIWP_INDEX_NOW when it is set."""
    given = os.environ.get('AIWP_INDEX_NOW')
    if given is None:
        return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if not NOW_RE.fullmatch(given):
        raise Usage(f'AIWP_INDEX_NOW must be YYYY-MM-DDTHH:MM:SSZ, got {given!r}')
    return given


def parse_global(argv):
    """(root, aliases, rest) of the options before the command."""
    root, aliases = None, {}
    pos = 0
    while pos < len(argv) and argv[pos] in ('--root', '--group-alias'):
        if pos + 1 >= len(argv):
            raise Usage(f'{argv[pos]} needs a value')
        option, value = argv[pos], argv[pos + 1]
        pos += 2
        if option == '--root':
            if root is not None:
                raise Usage('--root given twice')
            root = value
            continue
        source, sep, target = value.partition('=')
        if not sep or not source or not target:
            raise Usage(f'--group-alias needs <from>=<to>, got {value!r}')
        aliases[source] = target
    if root is None:
        raise Usage('--root <data root> is required')
    if not os.path.isdir(root):
        raise Usage(f'--root {root}: not a folder')
    return root, aliases, argv[pos:]


def main(argv=None, schema_file=SCHEMA_FILE):
    """Runs one command; returns the exit code."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv:
        print(__doc__, file=sys.stderr)
        return EXIT_USAGE
    if argv[0] in ('--help', '-h') or '--help' in argv or '-h' in argv:
        print(__doc__)
        return EXIT_OK
    try:
        if argv[0] == 'merge-driver':
            return merge_driver(argv[1:], schema_file)
        root, aliases, rest = parse_global(argv)
        if not rest:
            raise Usage('a command is required (python3 -I -B scripts/index.py --help)')
        if rest[0] == 'merge-driver':
            # Only git runs it, with no data root: the wrappers that pass --root never reach it.
            raise Usage('merge-driver takes no --root: git runs it (python3 -I -B scripts/index.py --help)')
        opts, args = parse_command(rest[0], rest[1:])
        ctx = Context(root, aliases, clock(), load_schema(schema_file))
        return HANDLERS[rest[0]](ctx, opts, args)
    except Usage as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_USAGE
    except Refused as error:
        print(f'refused: {error}', file=sys.stderr)
        return EXIT_FAILED
    except OSError as error:
        print(f'error: {error}', file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    sys.exit(main())

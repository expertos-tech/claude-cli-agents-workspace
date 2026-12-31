#!/usr/bin/env python3
"""publication: publish a git flow to its remote: promotions up a chain of branches with their version tags, a fix on
a branch above the first and its way down, each in one atomic push, never forced; one ref at a time, each checked,
when the remote takes no atomic push.

Usage:
  publication.py status  <repo> --flow <file> [--timeout <s>] [--dry-run]
  publication.py prove   <repo> --flow <file> --plan <program> --commit <rev> --base <rev> [--untested] [--dry-run]
  publication.py promote <repo> --flow <file> --plan <program> --to <branch> [--ref <rev> [--from <path>]]
                         [--untested] [--close [--close-program <program>]] [--timeout <s>] [--dry-run]
  publication.py fix     <repo> --flow <file> --plan <program> --on <branch> --ref <rev> [--from <path>]
                         [--hold-down] [--branch <work branch>] [--untested] [--timeout <s>] [--dry-run]
  publication.py down    <repo> --flow <file> [--into <branch> --ref <rev> --plan <program>] [--carries <tag>]
                         [--timeout <s>] [--dry-run]
  publication.py check   <repo> --flow <file> --branch <b>=<sha>... [--tag <t>=<sha>...] [--local] [--clean]
                         [--down] [--gone <branch>...] [--pr-branch <b>...] [--timeout <s>] [--dry-run]
  publication.py lock    <folder> --what <text> [--session <id>] [--dry-run] -- <command...>
  publication.py log     <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha> [--dry-run]
  publication.py order-check <file> --kind promote|bugfix --target <branch>|--order-target <word>...
                         [--order-work <name>] [--order-max-age <hours>] [--order-hint <text>] [--dry-run]
  publication.py adopt   <repo> --flow <file> --branch <name> --at <rev> [--timeout <s>] [--dry-run]
  publication.py regularize <repo> --flow <file> --upper <branch> --lower <branch> [--carries <tag>]
                         [--order <file> <order options>] [--timeout <s>] [--dry-run]
  promote, fix, down, prove, adopt and regularize also take: [--lock <folder> [--session <id>]] [--log <file>]
  promote, fix and down also take: [--order <file> <order options>] [--tag <name>...]
                         [--tag-message <name>=<text>...] [--pull-request <program> [--who <text>]]
  <order options>: [--order-max-age <hours>] [--order-hint <text>] [--order-target <word>...] [--order-work <name>]
  fix and down also take: [--down-program <program>]
  fix, down and regularize also take: [--carries <tag> | --carries <series>...]
  status, promote, fix, down, check, adopt and regularize also take: [--merge-config <file> [--merge-attributes <file>]]
  promote, fix, down and adopt also take: [--follow-local]

Inputs, the paths absolute:
  <repo>              the git repository that publishes; it never checks out, commits or moves a branch there (but
                      with --follow-local, and with "remote": null, where its local branches and tags are the ones
                      published)
  --flow <file>       the flow, a JSON file:
                        {"remote": "origin", "branches": ["developer", "qa", "main"],
                         "tags": {"qa": "v{version}-rc.{n}", "main": "v{version}"},
                         "changelog": "CHANGELOG.md", "proofs": "refs/notes/proofs", "descent": "down/{tag}"}
                      remote: the remote it publishes to, or null for a repository with no remote: the local
                      branches and tags are then the published ones, named "local" in every line in place of the
                      remote; nothing is fetched or pushed, and each ref is moved by its own git update-ref,
                      the branches first, then the tags (each branch with its old value as a lease, the moves of
                      --close among them, each tag created only when absent); when one fails, the ones already
                      moved are put back, so nothing is published, with the same checks and the same lines. A
                      branch it moves
                      that is checked out in a worktree of <repo> is refused while that worktree has changes not
                      committed, and its files are brought to the new commit otherwise. --pull-request needs a
                      remote; branches: the chain, lowest first, each promoted from the one below it; tags: the
                      tag of a publication on a branch, {version} from the changelog, {n} the next number of that
                      version (a branch with no template gets no tag; the last branch's template,
                      with no {n}, names the released versions); changelog: its path in the repository; proofs: the
                      notes ref where the proofs are recorded; descent, optional: the template of a descent tag, {tag}
                      once with a prefix or a suffix ("down/{tag}"), {tag} the version tag a way down carries
                      (down/v1.4.8-rc.1 for v1.4.8-rc.1). A descent tag is never a version: the version reading
                      (the changelog's version, the next {n}, the released versions) leaves it out. A version tag, for
                      a descent, is a tag whose name holds a version X.Y.Z and that is no descent tag (any series).
                      With descent, every judgment of a way down (status, down, the way down of fix, check --down,
                      adopt, the close of --close, and the refusal of a promote or a fix while a way down is pending)
                      counts <lower> as holding <upper> only when the tip of <upper> is an ancestor of <lower>, or when
                      <lower> holds (by ancestry) the descent tag of the newest version tag <upper> holds, or of
                      another version tag on that same commit (a descent tag <upper> holds reads as the version it
                      names; a version tag on the same commit wins): a squash merge with no descent tag no longer
                      counts (way down: pending). A promotion makes no descent tag.
                      A way down into the lowest branch of the chain (down, and the way down of fix, in its own push)
                      makes the descent tag of the version it carries (--carries) on the commit that branch takes,
                      annotated "<descent>: the way down of <version> into <branch>", in the same push; a way down
                      whose pull request (--pull-request) was merged by a squash makes it on the commit the branch
                      took, annotated "..., its pull request merged by a squash", before the rest is judged. A
                      descent tag that a commit the branch holds already carries (an earlier step for the same
                      version) is kept where it is, never made again (kept: ...); one on any other commit is refused
                      as any tag is. Without descent, everything as before
  --plan <program>    the planned proof: an executable run as <program> <worktree> <base> <commit>, in a temporary
                      worktree of the commit; exit 0 is a pass, but a plan that leaves a tracked file of the worktree
                      changed fails, whatever its exit (its "status --short" lines printed; an untracked file it writes
                      is not a change). It is the same program at the proof and at the publish
  --untested          prove: the plan is not run; the record says result "untested", never a pass (exit 0). promote
                      and fix: a commit whose last record of the plan, against the base it is published over, is
                      untested is published, with the line "untested, not run: <sha> against <base>, plan <program>;
                      never counted passed"; a record failed is refused as before. Without it, an untested record is
                      refused as a missing pass. Every promote or fix command it prints keeps it
  --ref <rev>         promote: the version commit its caller made, one commit on the remote tip of the branch below
                      --to (its only parent) with the subject "chore(release): <tags>", the tags of the publication
                      (the --tag names, or the flow's tag of --to), in any order. The branch below and --to move to it
                      together, with the tags, in one atomic push; a branch or a tag the remote holds at its value
                      already is left out (branch <name> <sha> (already on <remote>)), so the same command resumes a
                      run by the state of the remote. Not built on that tip: refused, with the commands that build it
                      again, never a forced push. Without --ref, promote moves --to alone, as before.
                      Fixes made on the version commit before its publication, commits of one parent each in one line
                      (no merge): --ref the last of them; the version commit under them is the one judged, in every
                      shape below too, the branches and the tags go to --ref, the pass of the plan is asked on --ref
                      alone, and one "fix: <sha> on the version commit <sha>: <subject>" line per fix is printed.
                      A join, --to the last branch only: the first production of a last branch that holds commits the
                      candidate lacks. The version commit's only parent may be a join J, judged after the fetch: J has
                      exactly two parents, the remote tips of --to and of the branch below (the candidate), in any
                      order, and the candidate's tree, and the tip of --to is not an ancestor of the candidate (else
                      refused: "a join is only for a <last> that holds commits <below> lacks"). It prints "join: <last>
                      <sha> joined to <below> <sha> (a first production: <last> holds commits never homologated)"
                      before the usual lines (a dry run too) and publishes as any version commit, a fast-forward of
                      --to; what --to holds is no way down pending then. Any other shape is refused as above.
                      A candidate the branch below went past, --to the last branch only: --ref a commit in the history
                      of the remote tip of the branch below (an ancestor of it, the candidate homologated) that holds
                      the remote tip of --to; its subject is not read. --to alone moves to it, a fast-forward, with
                      its tags (the --tag names, or the flow's tag for the changelog's version there); the branch below
                      is not moved, and "kept: <below> holds <n> commit(s) after <sha12>: they stay out" is printed
                      after the promote line (a dry run too). The closing check judges --to at that commit and the
                      branch below still holding it; --close closes a branch below only where it does not hold the
                      new tip already. The same for a version commit made on such a candidate: one commit whose only
                      parent is in that history (not the tip), that holds the tip of --to, its subject "chore(release):
                      <tags>" as above (any other commit on the candidate refused as above); the promote line names it
                      "<sha> on <candidate> in the history of <below> <tip>", and "kept:" counts the commits after the
                      candidate. The branch below lacks that commit then: with --close it gets the close merge of --to
                      (the closing check judges every branch holding it); without --close the closing check judges the
                      branch below holding the candidate and leaves the way down out, pending: "way down left: <last>
                      holds <n> commit(s) <below> lacks: <the down command>", named by status, and the next promotion
                      refused until it comes down. A commit outside that history (two commits past the candidate, a side
                      branch), or that does not hold the tip of --to (and no join): refused as above
  --from <path>       promote and fix, with --ref: a work branch path of the same repository, absolute; --ref is read
                      there and its commit fetched from it into <repo> first (a local fetch, within --timeout), unless
                      <repo> holds it already (fetched <sha> from <path>). A dry run fetches nothing: the commit must
                      be in <repo> already
  --hold-down         fix: publishes --on and its tags only, the way down left for a later down: prints
                      "pending: <upper> holds <n> commits <lower> lacks" and the down command that clears it (the --log
                      and --order of the run kept), exit 0; status then says "way down: pending". The closing check
                      leaves the way down out, and the order of --order stays unspent until the down that brings it
                      down. Without it, fix brings the fix down in the same push, as before
  --branch <work>     fix: the work branch the fix came from, given once, never a branch of the chain or a tag (a
                      usage error, exit 2, nothing published). After the push (by --pull-request, after the merge, on
                      the rerun that completes the publication) it is deleted on the remote by a plain push of its
                      deletion, never forced, only when the remote --on holds the commit published: "deleted: work
                      branch <work>", the step deleted in the log, and the closing check checks it gone (as check
                      --gone). Already gone: "already gone from the remote: <work>". The remote --on not showing the
                      commit: "attention: <on> of the remote does not show <sha12>: <work> stays on the remote", the
                      exit unchanged. A dry run says "would delete: work branch <work>" and deletes nothing; a flow
                      with no remote says "no remote: nothing to delete for the work branch <work>". The record of a
                      publication one ref at a time names it. Without it, as before
  --timeout <s>       the time limit of each network call (every fetch, ls-remote and push), in seconds, a whole
                      number from 1; default 120. A call that passes it is stopped and the run refused
  --dry-run           runs every check and says what it would publish; fetches, records, pushes and writes nothing
  --lock <folder>     the lock of the repository: <folder>/lock, made with mkdir, holding the file owner with the line
                      "pid=<n> host=<name> session=<id> what=<text> since=<ISO time>". Held by a live process: refused,
                      nothing done; held by a process that is gone (same host): taken over, with an attention line on
                      stderr. Released at the end, whatever the exit. A dry run only checks it
  --session <id>      the session written in the lock line, with no blank; empty when not given
  --log <file>        the log of the run: one JSON line per step done (keys branch, repo, run, sha, step, target), so
                      the same command resumes a run that stopped after its push and before its tag (a fix also when
                      its push is not logged: --ref the tip of --on, its tested step logged, a --tag not on the
                      remote), and down finds the fix whose way down is pending; a target that no longer holds the
                      logged commit is refused.
                      Steps: version, tested, pushed, tagged, close, pr, recorded, deleted; this script writes tested,
                      pushed and tagged, a caller appends the others with the log command. A dry run writes nothing
  --order <file>      a person's order the publication requires, an absolute path: one JSON object per line, an order
                      {"kind": "promote"|"bugfix", "target": "<branch>", "at": "<ISO time>"} (a time with no offset is
                      UTC) or a spent one {"spent": <line number>, "by": "<what published>"}. promote needs an order of
                      kind promote and target --to; fix, of kind bugfix and target --on; down, of kind bugfix and target
                      the branch whose way down it brings (the fix of the log, else the highest branch that holds
                      commits the one below it lacks). The order must be younger than --order-max-age and not spent;
                      otherwise refused, nothing published. It is spent (a spent line appended) only after the push
                      and a passed closing check; a refusal, a failed proof or check, a way down stopped by a conflict
                      (a fix's too) or nothing to publish leave it unspent. Without --order nothing is asked
  --order-max-age <h> the maximum age of an order, in hours, a positive number; default 12. Only with --order
  --order-hint <text> who gives an order and with what command, shown in the refusal; only with --order
  --order-target <word>
                      repeatable, only with --order (order-check: in place of --target): the order must hold one of
                      these targets instead of the branch the command needs, a word that need not be a branch ("merge":
                      one order for every command of one fix, whatever its branch; qa, main and merge: a command any of
                      them allows). With it, or with --order-work, the newest order of the kind is the one judged,
                      whatever its target: an order of another target refuses it ("the order on line <n> is for
                      <target>, not <word>"), so a newer order of another target replaces an older valid one, and a
                      spent or old newest order is not passed over for an older one. Without both, as above
  --order-work <name> only with --order: an order line may hold "work": "<name>"; the newest order of the kind counts
                      only when it names no work or <name>; one naming another work is refused ("the order on line <n>
                      names the work <other>, not <name>"). Without it, the work of a line is ignored. Both options are
                      kept in every command printed for a person with --order, and are part of the identity of a
                      record of a publication one ref at a time (a rerun with other ones is refused)
  --tag <name>        promote, fix and down, repeatable: the tags of this publication, given by the caller (several
                      series in one publication), all annotated, on the commit published (down: the commit of the
                      highest branch it moves), in its one atomic push; the changelog is not read and the flow's
                      templates are not used. Each is checked before anything moves, here and on the remote: the same
                      name on another commit, a lightweight tag, or a tag object that is not that tag on that commit is
                      refused, nothing moved; a tag the remote holds on that commit already is left out of the push
                      (tag <name> <sha> (already on <remote>)), a local tag object already right is reused. Without
                      --tag, the tag of the flow's template
  --tag-message <name>=<text>
                      promote, fix and down, repeatable: the annotated tag <name>, one of the --tag names of the run,
                      is made with <text>, one line, as its message; a tag with none has its name as its message.
                      A name not among the --tag names, given twice, or an empty or multi-line text is a usage error
                      (exit 2), nothing published. A tag object reused (here, or on the remote on that commit) is
                      reused whatever its message; a rerun of a publication left halfway needs the same
                      --tag-message, its tag objects the recorded ones
  --pull-request <p>  promote, fix and down: an executable, an absolute path, that opens a pull request, run as
                      <p> <repo> <side branch> <branch> <title> within --timeout; exit 0 is opened. When the remote
                      refuses the atomic push and a branch's line is [remote rejected] with a reason of its own (not the
                      atomic failure the other refs share; a tag with a reason of its own is a plain refusal), that
                      branch is protected; a remote that declines the whole push (a hook) rejects every ref, the tags
                      too, with one same reason: then the branch its "remote:" lines name (refs/heads/<branch>) is
                      protected, else the last branch of the chain, with that reason; the other branches are not
                      pushed before its merge, and the rerun after it pushes them directly (other reasons, or no such
                      branch in the push: a plain refusal). Nothing is published; the commit
                      it was to take is pushed to the side branch <command>-<branch>/<tag or short sha> (a plain push),
                      the program is run for it, and the run prints "pending: pull request <side branch> -> <branch>",
                      exit 0, nothing tagged, the order left unspent. A fix whose protected branch is a step of its
                      way down below --on (not --on itself) publishes anyway, in one new atomic push: --on at --ref with
                      its tags and each step above the protected branch with the tags it took; the protected branch
                      and every branch below it are held, as with --hold-down (protected: <remote>/<branch> (<reason>),
                      its pending: lines and a next: line with the down command, its --pull-request kept), no side
                      branch and no pull request for them, the order left unspent; a later down --pull-request takes
                      the protected step by its own pull request. The rerun of such a fix once the pull request of
                      --on merged follows the same rule for a branch below --on that no pull request took: the tags of
                      --on and the steps above it in one new atomic push, the protected branch and those below it held,
                      the work branch of --branch deleted, --on holding the fix. A dry run cannot know the protection:
                      it prints the whole plan.
                      A promotion whose target took its last commits by a squash merge (no fast-forward
                      reaches it) goes the same way at once,
                      its proof against their merge base. The side branches are recorded in the repository's git
                      folder (publication-sides/) as they are pushed, and removed once deleted: only those, and those
                      a pr step of --log names, are ever read as pull requests (a branch of that name the script did
                      not make, a work branch fix-qa/<slug>, never is). The same command run again finds its side
                      branches, into
                      every branch it can move (promote: --to and the branches below it; fix: --on and the branches
                      below it; down: all but the last): one whose branch tip is not its commit nor has its tree, and
                      that holds the tip (its ancestor, even at the same tree), is still open (pending again, the
                      program not run again, exit 0); every one merged (the tip has its tree and is not its ancestor:
                      a merge, or a squash merge), the
                      rest of the publication goes in one atomic push (the branches no pull request took, the way down,
                      and every tag on the commit the branch holds now; a promotion merged by a merge commit, its tip
                      not the side branch's commit, brings that tip down to the branches below), the side branches are
                      deleted (a plain push, logged deleted) and the closing check checks them gone; a branch at another
                      tree is refused, nothing published. With --ref, a merged side branch made for another --ref (an
                      earlier publication) is refused, nothing published, naming it and the command that completes it.
                      Without --pull-request nothing changes
  --who <text>        who merges the pull requests, in the next: line; default "the person"; only with --pull-request
  --carries <tag>     down and regularize, with a descent template in the flow: the version tag the way down carries,
                      held by the commit it brings (else refused); a descent tag is no version (exit 2). Default: the
                      newest version tag that commit holds: of the tagged commits it holds, the newest (none of the
                      others holds them), the ones the branch below lacks first; then a tag of this publication, a tag
                      of the flow's templates, the highest version. The way down of fix carries that default. A commit
                      that holds no version tag: "attention: <sha12> holds no version tag: <branch> gets no descent
                      tag" on stderr, and the way down goes on.
  --carries <series>  fix, down and regularize, repeatable, with a descent template: a series, the part of a version
                      tag's name before X.Y.Z (v, vm), in place of one tag: the way down into the lowest branch (and
                      regularize) makes one descent tag per series carried, in the order given, all in the one push:
                      for each series, the highest version tag of that series the step above took from --down-program,
                      else the newest version tag of that series the commit it brings holds; a series with neither:
                      "attention: <sha12> holds no version tag of the series <s>: no descent tag of it". A way down is
                      judged done by the descent tag of any version tag of the newest tagged commit, so each of them
                      counts. A tag and a series, or two tags: exit 2. One --carries <tag>: as above
  --merge-config <f>  the merge drivers the repository declares, a git config file, absolute, holding only
                      merge.<name>.name and merge.<name>.driver lines (every name with its driver; no include read):
                      every merge this script makes or judges (a way down's merge commit, and the merges that judge a
                      squash merge, in status, the pending ways down and the closing check too) applies them, the
                      attributes (.gitattributes) read from the commit merged into (the branch's tip, the squash's
                      parent), so a changelog changed on both branches merges by its driver. A driver that fails is a
                      conflict as any other. Every command it prints for the person keeps it (but prove, which does
                      not take it). Needs git 2.40 or newer (--attr-source). Without it, git's own merges with no
                      driver, as before
  --merge-attributes <f>
                      only with --merge-config: a gitattributes file, absolute, of "<pattern> merge=<name>" lines, each
                      name a driver --merge-config sets (a line of another shape or a name with no driver: exit 2,
                      nothing done). Every merge the script makes or judges (as --merge-config says, a dry run too)
                      reads them over the .gitattributes of the commit merged into: they are read as the last lines of
                      its .gitattributes at the root (the attributes tree, made from its tree in an object folder of
                      its own, removed at the end, given to git by --attr-source), so they win over every line there; a
                      .gitattributes of a subfolder still decides for the paths below it. Nothing is written in the
                      repository or its config. Kept in every command printed for a person, and part of the identity
                      of a record of a publication one ref at a time. Without it, the attributes of that commit alone,
                      as before
  --follow-local      promote, fix, down and adopt: after the push, each local branch the publication moved is
                      brought to the commit the remote holds now: absent, created (update-ref, must not exist);
                      an ancestor of it, a fast-forward (checked out in a worktree of <repo>: merge --ff-only there;
                      else update-ref with its old value); there already, left. Each tag of the publication absent
                      here is fetched from the remote (within --timeout). A local branch holding commits the remote
                      lacks, a fast-forward refused (uncommitted changes it would touch), a move or a tag that fails,
                      or a local tag on another commit: an attention line on stderr with the command for a person,
                      the branch or tag left as it is, never fatal (the exit code is the closing check's). A dry run
                      says what it would do. With a flow whose remote is null the publication moves the local
                      branches itself: nothing more to do. promote with nothing to push (the remote holds the
                      promotion already): "nothing to push: ..." and the local branches below --to and --to, with the
                      tags the remote holds on that commit, follow the remote the same way ("local <branch>
                      <old>..<new> (fast-forward)"), exit 0, in place of "nothing to promote". Without it, the local
                      branches are never moved, as before
  --close             promote --to <the last branch>: after the publication, in its same atomic push, every branch
                      below closes, from the top, onto the new tip of the branch right above it (onto): the branch
                      right under the last onto the final commit (the commit the last branch holds), the next one onto
                      that branch's new tip (its close commit, or the final when it fast-forwarded), and so on (onto
                      the final when the branch above was left to a person). Nothing when it holds onto already
                      (close: <b> holds <last> already), a fast-forward to onto when it holds nothing of its own,
                      otherwise a close commit whose parents are its tip and onto, its tree printed by --close-program,
                      or with no program the merge of onto a way down makes (--merge-config applied). A branch below
                      the one right under the last is fast-forwarded only when its tip is also an ancestor of the
                      branch above it as that branch was before the publication; its tip an ancestor of the final but
                      not of that (a join took it as a parent and kept another tree), it gets the close commit, its
                      tree the program's, or with no program its tip's: "branch <b> <old>..<new> (close of <last>: a
                      join holds its commits without their code)". Each move is logged as the step close. A branch
                      whose close conflicts is left as it is: the publication and every other close go in the push all
                      the same, then its pending lines and the down --into command for a person (the --log, --order and
                      --merge-config of the run kept), the order unspent, exit 1; a program that fails (what it needs is
                      missing) or prints no tree is refused before anything moves, exit 1. Run again with only that
                      close left, with --ref or without: "nothing published: ...", exit 1; with nothing left: "already
                      closed: ...", exit 0. Without it, nothing changes
  --close-program <p> with --close: an executable, an absolute path, run as <p> <repo> <branch tip> <final> within
                      --timeout before anything moves; it prints the tree id of the close commit (exit 0), its stderr
                      shown. When the final holds fixes made on its version commit, <branch tip> is a commit on the
                      tip that has them merged in, the changelog left to the program; a fix that conflicts leaves the
                      branch to a person, as a close that conflicts (git 2.40 or newer, only with such fixes)
  --down-program <p>  fix and down: an executable, an absolute path, that decides the version of each step of the way
                      down (each branch that gets a new tip, a step resolved with down --into --ref among them): after
                      the step's fast-forward or merge is made (by the drivers of --merge-config too) and before
                      anything is pushed, it runs within --timeout as
                        <p> --repo <repo> --branch <branch> --commit <sha> [--carries <tag>]...
                      --carries: the version tags the step carries: for the first step, the version tags of the fix's
                      own tags (--tag, else the flow's), for down the newest version tag of each series (the part of
                      the name before X.Y.Z) the commit it brings holds; for a next step, the version tags the step
                      above got from the program, else what that step carried. It prints one JSON object on stdout:
                        {"tags": [{"name": "<tag>", "message": "<one line>"}...], "tree": "<tree id>" or null,
                         "say": ["<line>"...]}
                      each key optional: each line of say printed as given; tree, when not the step commit's own: the
                      step's commit made with that tree instead (a merge, or a resolved commit, keeps its parents and
                      its message; a fast-forward becomes one commit on top of the tip it took, its message the first
                      line of say or "chore(release): the version of <branch>"), the step below built on it (a step
                      below that fast-forwards onto that commit takes it as it is: the program is not run for it, no
                      commit of its own on top); tags:
                      annotated tags on the step's final commit, each with its message (none: its name), carried to
                      the next step. An empty object changes nothing. Its tags and commits go in the same atomic push
                      as the rest (and in the record of a publication one ref at a time, its identity naming the
                      program, with the program's answers: a rerun takes them from the record and runs the program for
                      no step the record holds), each tag checked as any --tag (one on another commit, or a name the
                      publication makes already, refused), and a dry run prints them (would tag <name> <sha12>:
                      <message>), its commits shown as "version". With descent in the flow, the descent tag of the
                      lowest branch carries the version tag the step above it took from the program, when it took one. A
                      step that goes by pull request (--pull-request) keeps its answer, by its side branch, in
                      publication-pending/ of the repository's git folder (the side branch carries the commit made with
                      its tree): the rerun after the merge makes its tags on the commit the branch took (the merge, the
                      fast-forward or the squash commit), asks the program nothing for that step and carries them to the
                      step below; the answer is removed once the publication is complete. A program that exits
                      non-zero, prints no such object, or a tree that is not one: refused, exit 1, nothing published:
                      "the version of <branch> on the way down could not be decided: <its first line of stderr>".
                      Every fix or down command it prints keeps it. Without it, everything as before
  check's options, each repeatable but the booleans:
    --branch <b>=<sha>  the commit must be on the remote branch b (its tip or one of its ancestors)
    --tag <t>=<sha>     the tag t must be on the remote, on that commit
    --local             each --branch commit must be on the local branch b too
    --clean             nothing left uncommitted in the working tree of <repo> (untracked files included; a
                        repository inside it that it does not track, and a submodule's commit, are no change)
    --down              no way down pending on the remote (as status says)
    --gone <branch>     the branch must no longer be on the remote; --pr-branch <b>, the same for a pull-request branch
  adopt's options:
    --branch <name>     a branch of the chain, but the last, given once: the branch to create on the remote
    --at <rev>          the commit it is created at, a revision of <repo> read after the fetch (origin/main works); the
                        branch above <name> on the remote must hold it (its tip, an ancestor, or a squash merge of it),
                        or else the branch below it (a commit only the branch below has, such as qa at a developer
                        commit main lacks: the way down from above stays pending); a commit neither holds is refused.
                        Where the branch goes is the caller's choice; adopt takes no --order and no --tag

Commands:
  status   the remote tip of each branch, its tags, and the ways down pending; reads the remote, fetches nothing
  prove    runs the plan on --commit against --base and records the result on the commit, in the proofs notes ref;
           only a recorded pass of the same plan, for the commit and the base it is published over, lets it publish
  promote  moves --to to the tip of the branch below it, a fast-forward, with the tag of --to for the version the
           changelog holds at that commit; with --ref, moves the branch below and --to together to the version commit
  fix      moves --on to --ref, a commit built on its tip, with its tag, and brings it down to every branch below
           (a fast-forward or a merge commit), in the same atomic push; a way down that conflicts is left pending;
           with --hold-down, --on and its tags only, the way down left pending for a later down
  down     brings down what a branch holds and the one below it lacks, from the top of the chain; with --into and
           --ref, a merge the person resolved for that branch, proven against its tip
  lock     runs <command...> under the lock of <folder> (the same lock --lock takes), so another program shares it;
           the command's exit code passed through, or 1 when the lock is held
  order-check  answers whether <file> holds an order of --kind and --target (or of one of --order-target, with
           --order-work as above) younger than --order-max-age and not spent, as --order requires it: exit 0 and the
           line "order: <kind> <target> on line <n> of <file>" (the target of the order found), or the refusal and
           exit 1; it writes nothing, so a caller checks the order before its own steps
  regularize  ends a way down a person made outside the flow (a squash merge by hand): --upper and --lower adjacent
           in the chain, --lower right below (else exit 2); needs descent in the flow (else exit 2). After the fetch, a
           way down already done as the flow judges it: "regularized already: <lower> holds <upper> (<sha12>); nothing
           moved", exit 0. Otherwise, when git merge-tree --write-tree <lower> <upper> gives exactly the tree of
           <lower>, the descent tag of --carries (default: the newest version tag of <upper>) is made on the tip of
           <lower>, annotated "<descent>: the way down of <version> into <lower>, regularized (made outside the flow;
           its changes already in <lower>)", and pushed alone: "regularized: <descent> on <lower> at <sha12>", then
           the closing check of that tag, exit 0. Its order, with --order, is of kind bugfix and target <upper>
  adopt    creates on the remote a branch of the chain it lacks, so the other commands, which need every branch of the
           chain there, can run: the branch absent, it is created at --at by a plain push of a creation (never forced),
           then the branch that holds --at (the branch above, else the branch below) is read again (refused if it moved
           during the adoption), and so is the branch created (refused if someone moved it meanwhile), and the closing
           check runs; present at --at, nothing moves (present); present elsewhere, refused. It prints the pending lines
           of the way down it leaves (the branch above holding commits it lacks, or it holding commits the branch below
           lacks). The other branches of the chain may be absent too; only the branch that holds --at must be there
  log      appends one step to the log <file>, for a step this script does not perform (version, close, pr, recorded,
           deleted) or any other of the steps
  check    the closing check, read only (one ls-remote, nothing fetched or written): one pending line per thing
           missing, then the verdict. promote, fix and down run it at their end on what they published (its branches,
           its tags and, but after a way down stopped by a conflict, no way down pending); a check that fails there
           makes the command exit 1 after the publication, nothing undone

Refused (exit 1), nothing published:
  - with --order, no order of its kind and target, young enough and not spent:
    refused: no order <kind> <target> in <file> (<--order-hint>); with --order-target or --order-work, a newest order
    of another target or work: refused: the order on line <n> is for <target>, not <word> (or names the work
    <other>, not <name>);
  - a promotion or a fix while a way down is pending (a branch holds commits a branch below it lacks);
  - fix, and down --into, a --ref that carries another branch's work: commits of a branch below the target (--on,
    --into) that the target lacks (a squash merge holds them), down's besides the branches above it; checked after
    the fetch, before the order and before anything moves (not again on the rerun of a fix whose --pull-request side
    branches are on the remote):
    refused: --ref carries <n> commit(s) of <branch> that <target> lacks; nothing published;
  - a commit with no recorded pass of the plan against the tip it is published over (promote --ref with --to at
    the commit already: a recorded pass of the plan on it, against any base); a recorded untested is a pass only
    with --untested;
  - promote --ref: a commit that is not one commit on the remote tip of the branch below (or, --to the last branch, on
    a join of the two remote tips with the candidate's tree, for a last branch holding commits the candidate lacks,
    or a commit of the history of the branch below that holds the tip of --to, or one commit on such a commit), nor
    the last of the fixes in one line on such a version commit, or
    whose subject is not chore(release): <its tags> (but such a candidate or a commit on it); nothing left to publish;
  - a changelog with entries under Unreleased, with no version, or a version not newer than the last released
    (without --tag);
  - a --tag on another commit, here or on the remote, a lightweight one, or a tag object that differs;
  - nothing to publish; a push the remote rejects (the push is atomic: all of it or nothing);
  - anything that would need a forced push: it says why and prints the command for the person to run;
  - a network call that passes --timeout: it names the call; a fetch or ls-remote stops before anything is pushed,
    and a push stopped by it is atomic, so the remote took all of it or nothing (status says which);
  - fix and down with --down-program: a program that exits non-zero, prints no such object or a tree that is not one,
    or gives a tag on another commit or one the publication makes already;
  - regularize: <upper> with no version tag; a merge of <upper> into <lower> that conflicts or changes a file (up
    to ten files named); a descent tag on another commit;
  - adopt: the branch on the remote at another commit than --at; --at held neither by the branch above nor by the
    branch below; the branch above not on the remote, the branch below not holding --at; the branch that holds --at
    moved during the adoption, or the branch created moved by someone else right after its push (the branch is
    created then, said in the refusal).
  - promote --ref and fix with --pull-request, run again: a merged pull request whose side branch was made for
    another --ref (an earlier publication not completed):
    refused: the pull request <side> -> <branch> merged is of an earlier publication, not of --ref <sha>: ...,
    with the command that completes it (its --ref; for fix, the --on of that publication, from the pr step of the
    log or the merges of its commit; the --pull-request, --who, --log and --order of the run; for promote, its --close
    and --close-program).

A remote that takes no atomic push (git: "the receiving end does not support --atomic push"): the same refs go one
at a time, the branches first, then each tag, each checked on the remote before the next, so a tag never points at
a commit outside its branch; the side branches of --pull-request, and their deletion, go one at a time too. The
publication is recorded first in the repository's git folder (publication-pending/); a push that stops halfway exits
1 and keeps it. Then only the same command runs (any other promote, fix or down is refused, naming it): it reads the
remote as it was before that publication, must find the same refs to publish (a merge or close commit it makes again
is replaced by the recorded one, same tree and parents, a parent made again read as its recorded commit; anything
else differing is refused, nothing moved), skips a ref already on the remote at its new sha, pushes the rest, and
stops, moving nothing, when a ref is on the remote at another sha; then it ends as any publication (the log, the closing
check, the order spent). A branch refused as protected before any ref moved goes by pull request with --pull-request,
the record removed. A remote that takes an atomic push, and a flow with no remote, never get a record.

What it prints, on stdout, with no clock and no environment in it:
  branch <name> <old>..<new> [(<how>)]   a branch it publishes (status: branch <name> <sha> [<tags>]); "<name> <sha>
                                         (already on <remote>)": promote --ref, a branch at the commit already; a step
                                         whose commit --down-program made again: (<how>, its version decided)
  fetched <sha> from <path>              --from: the commit fetched into <repo>
  join: <last> <sha> joined to <below> <sha> (a first production: ...)   promote --ref: a version commit on a join
  kept: <below> holds <n> commit(s) after <sha12>: they stay out   promote --ref: a candidate the branch below went
                                         past, published on the last branch alone (or a version commit on it)
  way down left: <last> holds <n> commit(s) <below> lacks: <command>   promote --ref, a version commit on a candidate
                                         the branch below went past, without --close: the way down left pending
  proof <result>: <sha> against <base>...  prove: pass, fail or untested (not run), then recorded: <ref> on <sha>;
                                         a plan that changed tracked files prints "plan changed tracked files in the
                                         worktree:" and the "status --short" lines first
  untested, not run: <sha> ...           promote and fix --untested: a commit published on an untested record
  tag <name> <commit>                    a tag it publishes, annotated; "(already on <remote>)": a --tag the remote
                                         holds on that commit, not pushed again
  would tag <name> <sha12>: <text>       a dry run: under its tag line, the message the tag would carry (its
                                         --tag-message, else its name; a tag object reused: its own message)
  pending: ...                           a way down left to do, with the next commands
  protected: <remote>/<branch> (<reason>)  --pull-request: a branch the remote refused for a reason of its own
  side branch <name> <sha>               --pull-request: the side branch pushed for a protected branch
  opened: pull request <side> -> <b>     --pull-request: the program opened it (its own output goes to stderr)
  merged: pull request <side> -> <b> (<sha>)   --pull-request, run again: a pull request merged, the tip of <b>
  next: <who> merges the pull request... --pull-request: what the person does, then the pending lines
  pending: pull request <side> -> <b>    --pull-request: a pull request open, the last lines, exit 0
  deleted: side branch <name>            --pull-request: a side branch deleted once the publication completed
  no atomic push: ...                    the remote takes none: one ref at a time
  pushed <ref> <commit>: checked on ...  a ref pushed alone and found on the remote (skip <ref> ...: already there)
  resume: ...                            a rerun finishing a publication left halfway
  published: ... | dry run: ...          the last line of the publication
  pending: <what>                        check: a thing missing; a remote that cannot be read is one too
  local <b> <old>..<new> (fast-forward[, in <path>])   --follow-local: a local branch moved ("would be moved" in a
                                         dry run); "local <b> created at <sha>", "local <b> <sha> (already there)"
  local tag <name> <sha> (fetched)       --follow-local: a tag of the publication written locally
  close: <b> holds <last> already (<sha>)   --close: a branch below that holds the final commit already
  already closed: every branch below <last> holds <sha>   --close: nothing left to publish or close, exit 0
  nothing published: nothing left to publish but the close of ...   --close: only a close a person resolves left, exit 1
  closing check: passed | failed (<n> pending)   the closing check's verdict, the last line after a publication
                                                 (but the order spent line)
  resume <run>: ... | fix <branch>: ...  a run of the log resumed; the fix of the log a down brings down
  logged: <step> ...                     the log command
  order spent: line <n> of <file>        --order: the order spent, after the closing check passed
  order: <kind> <target> on line <n> of <file>   order-check: the order found
  branch <name> created at <sha>         adopt: the branch created on the remote (dry run: "would create")
  branch <name> present at <sha>         adopt: the branch on the remote at --at already, nothing moved
  kept: <descent> on <sha12>, which <b> holds now   a descent tag an earlier step made, not made again
  deleted: work branch <work>            fix --branch: the work branch deleted on the remote ("already gone from the
                                         remote: <work>" when it was gone; a dry run: "would delete: work branch ...")
  regularized: <descent> on <b> at <sha12>   regularize: the descent tag made ("regularized already: ..." when the
                                         way down was done; a dry run: "dry run: would regularize: ...")
  A refusal goes to stderr as refused: <reason>, with what to do; an error as publication: <reason>.

Exit: 0 done (a fix whose way down conflicts is published, its way down pending, and a fix --hold-down; with
--pull-request, a pull request pending; with --close, already closed); 1 refused (a lock held by a live process
among them), or a proof that failed, or a way down or a close stopped by a conflict (a close's after the rest is
published), or a closing check that failed, or a publication one ref at a time stopped halfway; 2
a usage or environment error. lock: the command's own exit code, 1 when the lock is held, 2 a usage error.

Examples:
  publication.py status  /srv/acme --flow /srv/acme-flow.json
  publication.py prove   /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --commit origin/developer \\
    --base origin/qa
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --dry-run
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --ref 3f2a9c1 \\
    --from /srv/work/acme-release --tag v1.2.0-rc.1 --tag vm1.4.0-rc.1
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \\
    --hold-down
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \\
    --branch fix/billing-api
  publication.py check   /srv/acme --flow /srv/acme-flow.json --branch main=<sha> --tag v1.2.1=<sha> --down \\
    --gone fix/billing-api
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa --lock /srv/locks/acme \\
    --session s-42 --log /srv/logs/acme-promote.log
  publication.py lock    /srv/locks/acme --what "merge into developer" -- git -C /srv/acme merge --ff-only work
  publication.py order-check /srv/orders/acme.jsonl --kind promote --target qa
  publication.py order-check /srv/orders/acme.jsonl --kind bugfix --order-target qa --order-target main \\
    --order-target merge
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \\
    --order /srv/orders/acme.jsonl --order-target merge --order-work 2026-12-05-total-cents
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa \\
    --order /srv/orders/acme.jsonl --order-hint "the owner gives it with /promote qa"
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to qa \\
    --tag v1.2.0-rc.1 --tag vm1.4.0-rc.1
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to main \\
    --pull-request /srv/bin/open-pr.sh --who "the owner"
  publication.py adopt   /srv/acme --flow /srv/acme-flow.json --branch qa --at origin/main
  publication.py regularize /srv/acme --flow /srv/acme-flow.json --upper qa --lower developer
  publication.py down    /srv/acme --flow /srv/acme-flow.json --carries v1.4.8-rc.1
  publication.py promote /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --to main --ref 3f2a9c1 \\
    --close --close-program /srv/bin/close-tree.sh
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \\
    --merge-config /srv/acme-merge.gitconfig
  publication.py down    /srv/acme --flow /srv/acme-flow.json --merge-config /srv/acme-merge.gitconfig \\
    --merge-attributes /srv/acme-merge.attributes
  publication.py fix     /srv/acme --flow /srv/acme-flow.json --plan /srv/plan.sh --on main --ref fix/billing-api \\
    --tag v1.4.7 --down-program /srv/bin/down-version.sh
"""

import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
# The package is this file's own folder, imported from the folder above it; the entry's own folder never shadows it.
sys.path[:] = [p for p in sys.path if os.path.realpath(p or os.curdir) != HERE]
sys.path.insert(0, os.path.dirname(HERE))

from publication.adopt import run_adopt  # noqa: E402
from publication.arguments import (  # noqa: E402
    ORDERED,
    check_args,
    check_tag_messages,
    check_tags,
    command_parser,
    parse_lock,
    parse_log,
    parse_order_check,
)
from publication.closing_check import run_check  # noqa: E402
from publication.common import Refused, Usage, absolute, git, ref_ok  # noqa: E402
from publication.descent import is_descent, is_version  # noqa: E402
from publication.down import run_down, run_status  # noqa: E402
from publication.ending import check_work_branch, local_tags  # noqa: E402
from publication.fix import run_fix  # noqa: E402
from publication.flow import check_repo, load_flow  # noqa: E402
from publication.lock import Stopped, holding, locks_of, run_lock, what_of  # noqa: E402
from publication.log import run_log  # noqa: E402
from publication.merges import ATTRIBUTES, DRIVERS, merge_attributes, merge_config  # noqa: E402
from publication.order import run_order_check  # noqa: E402
from publication.promote import run_promote  # noqa: E402
from publication.proofs import run_prove  # noqa: E402
from publication.record import halfway  # noqa: E402
from publication.regularize import run_regularize  # noqa: E402
from publication.state import MESSAGES  # noqa: E402

USAGE = (
    'usage: publication.py status|prove|promote|fix|down|check|adopt|regularize <repo> --flow <file> '
    '[--plan <program>] [--to <branch>] [--on <branch>] [--into <branch>] [--ref <rev>] [--from <path>] '
    '[--commit <rev>] [--base <rev>] [--at <rev>] '
    '[--branch <b>=<sha>]... [--tag <t>=<sha>]... [--local] [--clean] [--down] [--gone <branch>]... '
    '[--pr-branch <b>]... [--timeout <s>] [--lock <folder> [--session <id>]] [--log <file>] '
    '[--order <file> [--order-max-age <hours>] [--order-hint <text>] [--order-target <word>]... '
    '[--order-work <name>]] [--tag <name>]... '
    '[--tag-message <name>=<text>]... '
    '[--pull-request <program> [--who <text>]] [--hold-down] [--branch <work branch>] '
    '[--merge-config <file> [--merge-attributes <file>]] '
    '[--follow-local] '
    '[--untested] [--close [--close-program <program>]] [--down-program <program>] '
    '[--carries <tag>] [--upper <branch> --lower <branch>] '
    '[--dry-run]; '
    'lock <folder> --what <text> [--session <id>] [--dry-run] -- <command...>; '
    'log <file> <step> --repo <repo> --run <run> --branch <b> --target <t> --sha <sha> [--dry-run]; '
    'order-check <file> --kind <kind> --target <branch>|--order-target <word>... [--order-work <name>] '
    '[--order-max-age <hours>] [--order-hint <text>] '
    '[--dry-run] (--help)'
)


def main(argv):
    """Parse the arguments and run the command; the exit code says how it went."""
    head = argv[: argv.index('--')] if '--' in argv else argv
    if '-h' in head or '--help' in head:
        print(__doc__.strip())
        return 0
    if argv and argv[0] in ('lock', 'log', 'order-check'):
        return run_other(argv)
    try:
        args = command_parser().parse_args(argv)
    except SystemExit:
        print(f'publication: {USAGE}', file=sys.stderr)
        return 2
    try:
        flow = inputs(args)
        run = {
            'status': run_status,
            'prove': run_prove,
            'promote': run_promote,
            'fix': run_fix,
            'down': run_down,
            'check': run_check,
            'adopt': run_adopt,
            'regularize': run_regularize,
        }
        with holding(locks_of(args), what_of(args), args.session, args.dry_run):
            if args.command in ('promote', 'fix', 'down', 'regularize') and not flow['local']:
                halfway(args, flow, argv)
            return run[args.command](args, flow)
    except (Refused, Stopped) as err:
        return refusal(err)
    except Usage as err:
        return usage_error(err)


def run_other(argv):
    """The commands lock, log and order-check, each with its own arguments; the exit code says how it went."""
    try:
        if argv[0] == 'lock':
            return run_lock(parse_lock(argv[1:]))
        if argv[0] == 'order-check':
            return run_order_check(parse_order_check(argv[1:]))
        return run_log(parse_log(argv[1:]))
    except (Refused, Stopped) as err:
        return refusal(err)
    except Usage as err:
        return usage_error(err)


def inputs(args):
    """The inputs of a command that publishes or reads, checked (check_args) and made absolute; the merge drivers of
    --merge-config and --merge-attributes (merges.DRIVERS, merges.ATTRIBUTES) and the messages of --tag-message
    (state.MESSAGES) set for the run. Returns the flow, read and checked (load_flow)."""
    check_args(args)
    args.repo = absolute('<repo>', args.repo)
    args.flow = absolute('--flow', args.flow)
    if args.plan is not None:
        args.plan = absolute('--plan', args.plan)
    for name in ('lock', 'log'):
        if getattr(args, name) is not None:
            setattr(args, name, absolute(f'--{name}', getattr(args, name)))
    check_repo(args.repo)
    if args.merge_config is not None:
        args.merge_config = absolute('--merge-config', args.merge_config)
        DRIVERS[:] = merge_config(args.repo, args.merge_config)
    if args.merge_attributes is not None:
        args.merge_attributes = absolute('--merge-attributes', args.merge_attributes)
        ATTRIBUTES['lines'] = merge_attributes(args.merge_attributes)
    if args.from_path is not None:
        args.from_path = absolute('--from', args.from_path)
        if not os.path.isdir(args.from_path):
            raise Usage(f'--from is not a folder: {args.from_path}')
        git(args.from_path, 'rev-parse', '--git-dir')
    if args.command in ORDERED:
        check_tags(args.repo, args.tag)
        MESSAGES.update(check_tag_messages(args.tag, args.tag_message))
    flow = load_flow(args.repo, args.flow)
    if flow['local'] and args.pull_request:
        raise Usage('--pull-request needs a remote: the flow has "remote": null')
    if args.command == 'fix' and args.branch:
        check_work_branch(args.repo, flow, args.branch[0], local_tags(args.repo))
    if (args.carries is not None or args.carries_series) and not flow['descent']:
        raise Usage('--carries needs a descent template in the flow ("descent": "down/{tag}")')
    if args.carries is not None and (is_descent(flow, args.carries) or not is_version(flow, args.carries)):
        raise Usage(f'--carries {args.carries}: not a version tag (a descent tag is never a version)')
    if args.carries is not None and not ref_ok(args.repo, f'refs/tags/{args.carries}'):
        raise Usage(f'--carries: not a tag name: {args.carries!r}')
    return flow


def usage_error(err):
    """Prints a usage error and the usage line; exit 2."""
    sys.stdout.flush()
    print(f'publication: {err}\n{USAGE}', file=sys.stderr)
    return 2


def refusal(err):
    """Prints a refusal and what to do; exit 1."""
    sys.stdout.flush()
    print(f'refused: {err}', file=sys.stderr)
    for line in getattr(err, 'lines', []):
        print(f'  {line}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

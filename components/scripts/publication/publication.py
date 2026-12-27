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
                      shown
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
    or a commit of the history of the branch below that holds the tip of --to, or one commit on such a commit), or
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

import argparse
import atexit
import contextlib
import datetime
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile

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
TIMEOUT = 120
LOCAL = 'local'  # the name of a flow with no remote ("remote": null), in every line in place of the remote
COMMANDS = ('status', 'prove', 'promote', 'fix', 'down', 'check', 'adopt', 'regularize')
FLOW_KEYS = ('branches', 'changelog', 'proofs', 'remote', 'tags')
FLOW_OPTIONAL = ('descent',)  # keys a flow may leave out; without descent, every judgment of a way down as before
VERSION_HEADING = re.compile(r'^##\s+\[?v?(\d+)\.(\d+)\.(\d+)\]?(?:\s|$)')
UNRELEASED_HEADING = re.compile(r'^##\s+\[?unreleased\]?\s*$', re.I)
SHORT = 7
LOCKED = ('promote', 'fix', 'down', 'prove', 'adopt', 'regularize')  # the commands that take --lock, --session, --log
STEPS = ('version', 'tested', 'pushed', 'tagged', 'close', 'pr', 'recorded', 'deleted')
ORDERED = (
    'promote',
    'fix',
    'down',
)  # the commands that take --order, --order-max-age and --order-hint; adopt does not:
# where a branch is created is the caller's choice, and it publishes no version
FOLLOWED = ('promote', 'fix', 'down', 'adopt')  # the commands that take --follow-local
UNTESTED = ('prove', 'promote', 'fix')  # the commands that take --untested
ORDER_KINDS = ('promote', 'bugfix')
ORDER_MAX_AGE = 12
LOCK_LINE = re.compile(r'^pid=(\d+) host=(\S*) session=(\S*) what=(.+) since=(\S+)$')
NO_ATOMIC = 'the receiving end does not support --atomic push'
C_LOCALE = dict(os.environ, LC_ALL='C', LANGUAGE='')
HALFWAY = {}  # set by main: record, the publication left halfway this same command finishes; atomic, False once a
# publication went one ref at a time
MESSAGES = {}  # set by main: the message of each --tag given a --tag-message, by tag name; a tag with none: its name
ANSWERS = {}  # set by down_program: the answer of --down-program for each step of this run's way down, by branch; kept
# in the record of a publication one ref at a time and, for a step that goes by pull request, in its answers file
KNOWN = {}  # the tags a way down is judged by, {name: commit}: the remote's as read last (a rerun of a publication left
# halfway: as before it), with the descent tags a publication makes on a squash merge before its way down is judged


class Refused(Exception):
    """Nothing published, by rule: exit 1. lines: what to do, printed under the reason."""

    def __init__(self, message, lines=()):
        super().__init__(message)
        self.lines = list(lines)


class Usage(Exception):
    """A wrong call or an environment that cannot be used: exit 2."""


# ---------- Git ----------


def git(repo, *args, data=None, env=None, ok=(0,)):
    """Runs git -C <repo> <args>; a return code outside ok is a Usage error with git's message."""
    try:
        done = subprocess.run(
            ['git', '-C', repo, *args], input=data, capture_output=True, text=True, env=env, check=False
        )
    except OSError as err:
        raise Usage(f'git cannot run: {err}') from err
    if done.returncode not in ok:
        message = (done.stderr or done.stdout).strip().splitlines()
        raise Usage(f'git {subcommand(args)}: {message[-1] if message else f"exit {done.returncode}"}')
    return done


def subcommand(args):
    """The git command of args, named in an error: the first argument that is not an option, the value of a -c taken
    with it (the -c options of --merge-config come first)."""
    words = iter(args)
    for word in words:
        if word == '-c':
            next(words, None)
        elif not word.startswith('-'):
            return word
    return args[0] if args else ''


def network(argv, timeout, call, data=None, env=None, ok=(0,), label=None):
    """Runs argv, a call that reaches the network (a fetch, an ls-remote, a push, a pull-request program), with a time
    limit of timeout seconds: past it, the call is stopped and the run is refused, naming the call. It keeps the
    terminal and the standard input of the caller, so a prompt for a password still reaches the person, within the
    limit. A return code outside ok is a Usage error with the program's message, after label (call when none). Every
    network call goes through here, so none waits forever on a remote that never answers."""
    try:
        process = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE if data is not None else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
    except OSError as err:
        raise Usage(f'{call} cannot run: {err}') from err
    try:
        out, err_out = process.communicate(data, timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise Refused(
            f'{call} did not answer within {timeout} s: stopped',
            ['retry when the remote answers, or give a longer --timeout'],
        ) from None
    done = subprocess.CompletedProcess(argv, process.returncode, out, err_out)
    if done.returncode not in ok:
        message = (done.stderr or done.stdout).strip().splitlines()
        raise Usage(f'{label or call}: {message[-1] if message else f"exit {done.returncode}"}')
    return done


def git_network(repo, timeout, *args, ok=(0,), env=None):
    """git -C <repo> <args>, a call to the remote, through network() with its time limit; the call is named by its
    command and its remote, the first argument that is not an option. env: its environment (C_LOCALE for a push, so
    git's own message about atomic pushes can be read)."""
    target = next((arg for arg in args[1:] if not arg.startswith('-')), '')
    return network(
        ['git', '-C', repo, *args], timeout, f'git {args[0]} {target}'.strip(), env=env, ok=ok, label=f'git {args[0]}'
    )


def short(sha):
    """The short form of a commit id, fixed length."""
    return sha[:SHORT]


def resolve(repo, rev, name):
    """The commit id of rev in repo; a rev that names no commit is a usage error."""
    done = git(repo, 'rev-parse', '--verify', '--quiet', f'{rev}^{{commit}}', ok=(0, 1, 128))
    if done.returncode != 0:
        raise Usage(f'{name} {rev}: no such commit in the repository')
    return done.stdout.strip()


def ancestor(repo, older, newer, env=None):
    """True when older is newer or one of its ancestors; env: the objects of a Quarantine."""
    return git(repo, 'merge-base', '--is-ancestor', older, newer, env=env, ok=(0, 1)).returncode == 0


def count(repo, lower, upper):
    """The number of commits upper holds and lower lacks."""
    return int(git(repo, 'rev-list', '--count', f'{lower}..{upper}').stdout.strip())


def commits(number):
    """'1 commit', '2 commits'."""
    return f'{number} commit' + ('' if number == 1 else 's')


# ---------- Inputs ----------


def absolute(name, value):
    """A path input: given, absolute, on one line."""
    if not value:
        raise Usage(f'{name} is missing or empty')
    if '\n' in value or '\r' in value:
        raise Usage(f'{name} holds a line break: {value!r}')
    if not os.path.isabs(value):
        raise Usage(f'{name} is not an absolute path: {value}')
    return os.path.normpath(value)


def check_repo(repo):
    """repo is a git repository."""
    if not os.path.isdir(repo):
        raise Usage(f'<repo> is not a folder: {repo}')
    git(repo, 'rev-parse', '--git-dir')


def ref_ok(repo, ref):
    """True when ref is a valid full ref name."""
    return git(repo, 'check-ref-format', ref, ok=(0, 1)).returncode == 0


def load_flow(repo, path):
    """The flow file, checked: its keys, the remote, the chain of branches, the tag templates, the changelog path and
    the notes ref of the proofs. A remote null is a repository with no remote: flow['local'] true, and flow['remote']
    'local', the name every line gives it in place of a remote."""
    try:
        with open(path, encoding='utf-8') as handle:
            flow = json.load(handle)
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'--flow {path}: cannot be read as JSON: {err}') from err
    if not isinstance(flow, dict):
        raise Usage(f'--flow {path}: not a JSON object')
    unknown = sorted(set(flow) - set(FLOW_KEYS) - set(FLOW_OPTIONAL))
    missing = sorted(set(FLOW_KEYS) - set(flow))
    if unknown or missing:
        raise Usage(
            f'--flow {path}: '
            + '; '.join(
                ([f'unknown keys: {", ".join(unknown)}'] if unknown else [])
                + ([f'missing keys: {", ".join(missing)}'] if missing else [])
            )
        )
    remote, branches, tags = flow['remote'], flow['branches'], flow['tags']
    flow['local'] = remote is None
    if remote is None:
        flow['remote'] = LOCAL
    elif not isinstance(remote, str) or not remote or git(repo, 'remote', 'get-url', remote, ok=(0, 2, 128)).returncode:
        raise Usage(f'--flow {path}: remote {remote!r} is not a remote of the repository')
    if (
        not isinstance(branches, list)
        or len(branches) < 2
        or len(set(map(str, branches))) != len(branches)
        or not all(isinstance(b, str) and b and ref_ok(repo, f'refs/heads/{b}') for b in branches)
    ):
        raise Usage(f'--flow {path}: branches must be a list of two or more distinct branch names, lowest first')
    if not isinstance(tags, dict):
        raise Usage(f'--flow {path}: tags must be an object of a branch and its tag template')
    for branch, template in sorted(tags.items()):
        if branch not in branches[1:]:
            raise Usage(f'--flow {path}: tags: {branch} is not a branch of the chain above the first')
        if (
            not isinstance(template, str)
            or '{version}' not in template
            or re.sub(r'\{version\}|\{n\}', '', template).count('{')
            or not ref_ok(repo, 'refs/tags/' + tag_name(template, '0.0.0', 1))
        ):
            raise Usage(
                f'--flow {path}: tags: {branch}: a template with {{version}}, and {{n}} optional, '
                f'that makes a valid tag name: {template!r}'
            )
    changelog = flow['changelog']
    if (
        not isinstance(changelog, str)
        or not changelog
        or changelog.startswith('/')
        or '..' in changelog.split('/')
        or '\n' in changelog
    ):
        raise Usage(f'--flow {path}: changelog must be a path inside the repository: {changelog!r}')
    proofs = flow['proofs']
    if not isinstance(proofs, str) or not proofs.startswith('refs/notes/') or not ref_ok(repo, proofs):
        raise Usage(f'--flow {path}: proofs must be a notes ref, refs/notes/<name>: {proofs!r}')
    descent = flow.get('descent')
    if 'descent' in flow and (
        not isinstance(descent, str)
        or descent.count('{tag}') != 1
        or descent == '{tag}'
        or descent.replace('{tag}', '').count('{')
        or not ref_ok(repo, 'refs/tags/' + descent.replace('{tag}', 'v0.0.0'))
    ):
        raise Usage(
            f'--flow {path}: descent must be a template with {{tag}} once and a prefix or a suffix, that makes a '
            f'valid tag name ("down/{{tag}}"): {descent!r}'
        )
    flow['descent'] = descent
    return flow


def plan_identity(plan):
    """The identity of the plan: the sha256 of its content. It must be an executable file."""
    if not os.path.isfile(plan) or not os.access(plan, os.X_OK):
        raise Usage(f'--plan {plan}: not an executable file')
    try:
        with open(plan, 'rb') as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError as err:
        raise Usage(f'--plan {plan}: cannot be read: {err}') from err


# ---------- The remote ----------


def local_refs(repo):
    """The lines ls-remote would give for the repository itself: every local branch and tag, an annotated tag twice
    (its object, then the commit it points to, as <tag>^{})."""
    out = git(repo, 'for-each-ref', '--format=%(objectname) %(refname) %(*objectname)', 'refs/heads', 'refs/tags')
    lines = []
    for row in out.stdout.splitlines():
        sha, ref, peeled = (row.split(' ') + [''])[:3]
        lines.append(f'{sha}\t{ref}')
        if peeled:
            lines.append(f'{peeled}\t{ref}^{{}}')
    return lines


def remote_refs(repo, flow, timeout):
    """Every branch tip and every tag of the remote, read with one ls-remote within timeout seconds (a flow with no
    remote: the local branches and tags, read with no network call): the heads and the tags, two dicts of a name and
    its commit (an annotated tag given by the commit it points to), and the tag refs as they are, a dict of a name and
    (the object the ref holds, whether it is annotated)."""
    heads, tags, peeled = {}, {}, {}
    lines = (
        local_refs(repo)
        if flow['local']
        else git_network(repo, timeout, 'ls-remote', '--heads', '--tags', flow['remote']).stdout.splitlines()
    )
    for line in lines:
        sha, _, ref = line.partition('\t')
        if ref.startswith('refs/heads/'):
            heads[ref[len('refs/heads/') :]] = sha
        elif ref.startswith('refs/tags/') and ref.endswith('^{}'):
            peeled[ref[len('refs/tags/') : -3]] = sha
        elif ref.startswith('refs/tags/'):
            tags[ref[len('refs/tags/') :]] = sha
    objects = {name: (obj, name in peeled) for name, obj in tags.items()}
    tags.update(peeled)
    KNOWN.clear()
    KNOWN.update(tags)
    return heads, tags, objects


def read_remote(repo, flow, timeout):
    """Every branch tip and every tag of the remote, read with one ls-remote within timeout seconds (no remote: the
    local ones): two dicts of a name and its commit, an annotated tag given by the commit it points to."""
    heads, tags, _objects = remote_refs(repo, flow, timeout)
    return heads, tags


def remote_state(repo, flow, fetch, timeout):
    """The tips of the chain's branches and the tags on the remote, read with ls-remote; with fetch, the branches'
    objects are fetched first, otherwise they must be in the repository already; each call within timeout seconds. No
    remote: the local branches and tags, nothing fetched."""
    remote, branches = flow['remote'], flow['branches']
    if fetch and not flow['local']:
        git_network(repo, timeout, 'fetch', '--quiet', '--no-tags', remote, *[f'refs/heads/{b}' for b in branches])
    heads, tags, objects = remote_refs(repo, flow, timeout)
    if HALFWAY.get('record') and not flow['local']:
        heads, tags, objects = as_before(HALFWAY['record'], heads, tags, objects)
        KNOWN.clear()
        KNOWN.update(tags)
    missing = [b for b in branches if b not in heads]
    if missing:
        raise Usage(f'the remote {remote} holds no branch {", ".join(missing)}')
    for branch in branches:
        if git(repo, 'cat-file', '-e', f'{heads[branch]}^{{commit}}', ok=(0, 1, 128)).returncode:
            raise Usage(
                f'{remote}/{branch} {short(heads[branch])} is not in the repository: '
                f'run git -C {shlex.quote(repo)} fetch {remote} first'
            )
    return {'heads': {b: heads[b] for b in branches}, 'tags': tags, 'objects': objects, 'all': heads}


def tree_of(repo, rev, env=None):
    """The tree id of the commit rev."""
    return git(repo, 'rev-parse', f'{rev}^{{tree}}', env=env).stdout.strip()


DRIVERS = []  # the -c options of --merge-config, set once by main; empty: git's own merges, as before
MERGE_KEY = re.compile(r'merge\.([^=\n]+)\.(name|driver)')


def merge_config(repo, path):
    """--merge-config: a git config file holding only merge.<name>.name and merge.<name>.driver lines (each name with
    its driver), read with no includes; the -c options that declare those drivers to the merges. Needs a git that
    takes --attr-source (2.40 or newer)."""
    if not os.path.isfile(path):
        raise Usage(f'--merge-config is not a file: {path}')
    done = git(repo, 'config', '--file', path, '--no-includes', '--list', '-z', ok=(0, 1, 128))
    if done.returncode:
        raise Usage(f'--merge-config {path}: not a git config file')
    options, names, drivers = [], set(), set()
    for entry in [e for e in done.stdout.split('\0') if e]:
        key, _, value = entry.partition('\n')
        found = MERGE_KEY.fullmatch(key)
        if not found or not value or '\n' in value:
            raise Usage(
                f'--merge-config {path}: only merge.<name>.name and merge.<name>.driver lines, '
                f'each with a value: {key!r}'
            )
        (drivers if found.group(2) == 'driver' else names).add(found.group(1))
        options += ['-c', f'{key}={value}']
    if not drivers:
        raise Usage(f'--merge-config {path}: no merge.<name>.driver in it')
    if names - drivers:
        raise Usage(f'--merge-config {path}: merge.{sorted(names - drivers)[0]}.name with no driver')
    if git(
        repo, '--attr-source=4b825dc642cb6eb9a060e54bf8d69288fbee4904', 'rev-parse', '--git-dir', ok=(0, 128, 129)
    ).returncode:
        raise Usage('--merge-config needs a git that takes --attr-source (2.40 or newer)')
    return options


ATTRIBUTES = {}  # --merge-attributes, set once by main: 'lines', its text; 'folder', the objects of its trees
ATTRIBUTE_LINE = re.compile(r'(?!\[attr\])([^\s"#!]\S*)[ \t]+merge=([^\s=]+)')


def merge_attributes(path):
    """--merge-attributes: a gitattributes file of '<pattern> merge=<name>' lines, each name a driver of
    --merge-config (DRIVERS); its text, each line ended by a newline."""
    if not os.path.isfile(path):
        raise Usage(f'--merge-attributes is not a file: {path}')
    try:
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as err:
        raise Usage(f'--merge-attributes {path}: cannot be read: {err}') from err
    drivers = set()
    for option in DRIVERS[1::2]:
        key = option.partition('=')[0]
        if key.endswith('.driver'):
            drivers.add(MERGE_KEY.fullmatch(key).group(1))
    lines = text.split('\n')
    if lines[-1] == '':
        lines.pop()
    if not lines:
        raise Usage(f'--merge-attributes {path}: no line in it')
    for number, line in enumerate(lines, 1):
        found = ATTRIBUTE_LINE.fullmatch(line)
        if not found:
            raise Usage(f'--merge-attributes {path}: line {number} is not "<pattern> merge=<name>": {line!r}')
        if found.group(2) not in drivers:
            raise Usage(f'--merge-attributes {path}: line {number}: no driver {found.group(2)} in --merge-config')
    return ''.join(f'{line}\n' for line in lines)


def attributes_tree(repo, ours, env):
    """With --merge-attributes, the tree the attributes of a merge into ours are read from: the tree of ours, its
    .gitattributes (at the root) followed by the lines of --merge-attributes, so they win over its lines. Its objects
    go into an object folder of their own, removed at the end, read by the merge as an alternate: nothing is written in
    the repository. Returns the tree id and the env of the merge (env: the objects of the caller's Quarantine)."""
    base = os.environ if env is None else env
    if 'folder' not in ATTRIBUTES:
        ATTRIBUTES['folder'] = tempfile.mkdtemp(prefix='publication-attributes-')
        atexit.register(shutil.rmtree, ATTRIBUTES['folder'], True)
    folder = ATTRIBUTES['folder']
    objects = (
        base.get('GIT_OBJECT_DIRECTORY')
        or git(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects', env=env).stdout.strip()
    )
    alternates = [a for a in base.get('GIT_ALTERNATE_OBJECT_DIRECTORIES', '').split(os.pathsep) if a]
    own = dict(
        base, GIT_OBJECT_DIRECTORY=folder, GIT_ALTERNATE_OBJECT_DIRECTORIES=os.pathsep.join([objects, *alternates])
    )
    kept, text = [], ''
    for entry in git(repo, 'ls-tree', '-z', ours, env=own).stdout.split('\0'):
        info, _, name = entry.partition('\t')
        if not entry:
            continue
        if name != '.gitattributes':
            kept.append(entry)
        elif info.split()[:2] in (['100644', 'blob'], ['100755', 'blob']):
            text = git(repo, 'cat-file', 'blob', info.split()[2], env=own).stdout
    if text and not text.endswith('\n'):
        text += '\n'
    blob = git(repo, 'hash-object', '-w', '--stdin', data=text + ATTRIBUTES['lines'], env=own).stdout.strip()
    listing = ''.join(f'{entry}\0' for entry in [*kept, f'100644 blob {blob}\t.gitattributes'])
    tree = git(repo, 'mktree', '-z', data=listing, env=own).stdout.strip()
    return tree, dict(base, GIT_ALTERNATE_OBJECT_DIRECTORIES=os.pathsep.join([*alternates, folder]))


def merge_tree(repo, ours, theirs, *options, env=None):
    """git merge-tree --write-tree of theirs into ours (exit 0 merged, 1 a conflict); with --merge-config, the drivers
    it declares applied, the attributes (.gitattributes) read from the commit ours, with --merge-attributes the lines
    of that file over them (attributes_tree), so a driver that fails is a conflict as any other."""
    drivers = []
    if DRIVERS:
        source = ours
        if ATTRIBUTES:
            source, env = attributes_tree(repo, ours, env)
        drivers = [*DRIVERS, f'--attr-source={source}']
    return git(repo, *drivers, 'merge-tree', '--write-tree', *options, ours, theirs, env=env, ok=(0, 1))


def took(repo, upper, lower, env=None):
    """True when the commit lower holds the commit upper: upper is lower or one of its ancestors, or lower took it by a
    squash merge, a commit on the first-parent line of lower that upper lacks whose tree is the merge of upper into its
    parent (a squash of upper's own tip into the branch, or of a merge of it). The merges are tried in a Quarantine of
    their own, so nothing is written in the repository; env: the objects of the caller's Quarantine."""
    if ancestor(repo, upper, lower, env):
        return True
    lines = git(repo, 'log', '--first-parent', '--format=%H %T %P', f'{upper}..{lower}', env=env).stdout.splitlines()
    rows = [line.split() for line in lines]
    want = tree_of(repo, upper, env)
    if any(row[1] == want for row in rows):
        return True
    with Quarantine(repo, env is None) as own:
        use = own if env is None else env
        for row in rows:
            if len(row) < 3:
                continue
            done = merge_tree(repo, row[2], upper, '--no-messages', env=use)
            if done.returncode == 0 and done.stdout.split('\n', 1)[0].strip() == row[1]:
                return True
    return False


def pending(repo, flow, heads, joined=None):
    """The ways down left to do: each branch that holds commits the branch below it lacks, from the top; a branch that
    took them by a squash merge holds them (held_down: with a descent template, only by its descent tag). joined: the
    branch whose commits the version commit of a promote --ref takes by a join (join_of), not pending."""
    chain, found = flow['branches'], []
    for i in range(len(chain) - 1, 0, -1):
        upper, lower = chain[i], chain[i - 1]
        if upper != joined and not held_down(repo, flow, heads[upper], heads[lower]):
            found.append(f'{upper} holds {commits(count(repo, heads[lower], heads[upper]))} {lower} lacks')
    return found


# ---------- Descent tags ----------

VERSION_IN = re.compile(r'(\d+)\.(\d+)\.(\d+)(.*)')


def named_by(flow, name):
    """The version tag the descent tag name names (down/v1.4.8-rc.1 names v1.4.8-rc.1), or None when name is no
    descent tag of the flow (or the flow has no descent template)."""
    template = flow.get('descent')
    if not template:
        return None
    head, _, tail = template.partition('{tag}')
    if len(name) <= len(head) + len(tail) or not name.startswith(head) or not name.endswith(tail):
        return None
    inner = name[len(head) : len(name) - len(tail)]
    return inner if VERSION_IN.search(inner) else None


def is_descent(flow, name):
    """True when name is a descent tag of the flow: never a version."""
    return named_by(flow, name) is not None


def is_version(flow, name):
    """True when name is a version tag: a tag whose name holds a version X.Y.Z and that is no descent tag."""
    return not is_descent(flow, name) and VERSION_IN.search(name) is not None


def descent_of(flow, version):
    """The descent tag of the version tag version: the flow's descent template with {tag} replaced."""
    return flow['descent'].replace('{tag}', version)


def held_down(repo, flow, upper, lower, env=None):
    """True when the commit lower holds the commit upper, as a way down is judged. With no descent template: took (an
    ancestor, or a squash merge). With one: upper is lower or one of its ancestors, or lower holds (by ancestry) the
    descent tag of the newest version tag upper holds (newest_tagged), or of another version tag on that same commit;
    a squash merge with no descent tag does not count. The tags read are KNOWN."""
    if not flow.get('descent'):
        return took(repo, upper, lower, env)
    if ancestor(repo, upper, lower, env):
        return True
    tagged, at = newest_tagged(repo, flow, KNOWN, upper, env=env)
    for version in tagged.get(at, []):
        found = KNOWN.get(descent_of(flow, version))
        if found and has_commit(repo, found, env) and ancestor(repo, found, lower, env):
            return True
    return False


def by_commit(flow, tags):
    """{commit: [version tags]} of tags: the version tags on each commit; a commit with no version tag but descent tags
    reads as the versions they name (a version tag on the same commit wins)."""
    own, named = {}, {}
    for name, at in tags.items():
        version = named_by(flow, name)
        if version is not None:
            named.setdefault(at, []).append(version)
        elif is_version(flow, name):
            own.setdefault(at, []).append(name)
    return {at: sorted(own.get(at) or named[at]) for at in set(own) | set(named)}


def templated(flow, name):
    """True when name is a tag one of the flow's templates makes."""
    for template in flow['tags'].values():
        pattern = (
            re.escape(template).replace(re.escape('{version}'), r'\d+\.\d+\.\d+').replace(re.escape('{n}'), r'\d+')
        )
        if re.fullmatch(pattern, name):
            return True
    return False


def rank(name):
    """The order of a version tag among others: its version, a final above its candidates, then its numbers."""
    found = VERSION_IN.search(name)
    rest = found.group(4)
    return tuple(int(p) for p in found.groups()[:3]), rest == '', tuple(int(n) for n in re.findall(r'\d+', rest))


def newest_tagged(repo, flow, tags, sha, lacking=None, made=(), env=None):
    """The tagged commit of the newest version tag the commit sha holds: (by_commit of tags, that commit), the commit
    None when sha holds no version tag. Among the tagged commits sha holds, the newest ones (no other of them holds
    them); of those, the ones the commit lacking lacks, when there are; then the commit of the tag first by a tag of
    made (this publication's), a tag of the flow's templates, the highest version, the name."""
    tagged = by_commit(flow, tags)
    held = set(git(repo, 'rev-list', sha, env=env).stdout.split()) & set(tagged)
    if not held:
        return tagged, None
    tops = sorted(held)
    if len(tops) > 1:
        tops = git(repo, 'merge-base', '--independent', *tops, env=env).stdout.split()
    if lacking:
        tops = [c for c in tops if not ancestor(repo, c, lacking, env)] or tops
    pairs = [(name, at) for at in tops for name in tagged[at]]
    return tagged, max(pairs, key=lambda p: (p[0] in made, templated(flow, p[0]), rank(p[0]), p[0]))[1]


def newest_version(repo, flow, tags, sha, lacking=None, made=(), env=None):
    """The newest version tag the commit sha holds (newest_tagged), or None; of several on that commit, the first by
    a tag of made, a tag of the flow's templates, the highest version, the name."""
    tagged, at = newest_tagged(repo, flow, tags, sha, lacking, made, env)
    if at is None:
        return None
    return max(tagged[at], key=lambda n: (n in made, templated(flow, n), rank(n), n))


def carried_version(args, flow, tags, sha, lacking, made, env):
    """The version a way down of sha carries: --carries, which sha must hold (a version tag of tags on sha or one of
    its ancestors), else the newest version tag sha holds (newest_version), or None."""
    given = getattr(args, 'carries', None)
    if not given:
        return newest_version(args.repo, flow, tags, sha, lacking, made, env)
    at = tags.get(given)
    if at is None or not has_commit(args.repo, at, env) or not ancestor(args.repo, at, sha, env):
        raise Refused(
            f'--carries {given}: not a version tag {short(sha)} holds' + ('' if at else ' (no such tag)'),
            ['give a version tag of the commit the way down brings, or leave --carries out'],
        )
    return given


def series_of(name):
    """The series of a version tag: the part of its name before X.Y.Z (v, vm)."""
    return name[: VERSION_IN.search(name).start()]


def carried_versions(args, flow, tags, sha, lacking, made, env, taken=None):
    """The versions a way down of sha carries, one descent tag each. With --carries <series> (args.carries_series),
    one per series, in the order given: of the version tags taken (the step above took from --down-program) in that
    series, the highest; else the newest version tag of that series sha holds (series_newest); a series with neither:
    an attention line, no descent tag of it. Otherwise one: the first of taken by a tag of the flow's templates, the
    highest version, else carried_version; none when there is no version."""
    series = getattr(args, 'carries_series', None) or []
    if series:
        found = []
        for word in series:
            mine = [t for t in taken or [] if series_of(t) == word]
            held = [t for t in series_newest(args.repo, flow, tags, sha, env) if series_of(t) == word]
            version = max(mine, key=lambda n: (rank(n), n)) if mine else (held[0] if held else None)
            if version is None:
                attention(f'{sha[:12]} holds no version tag of the series {word}: no descent tag of it')
                continue
            found.append(version)
        return found
    if taken:
        return [max(taken, key=lambda n: (templated(flow, n), rank(n), n))]
    version = carried_version(args, flow, tags, sha, lacking, made, env)
    return [version] if version else []


def lowest_descent(args, flow, after, before, tags, made, env, taken=None):
    """The descent tag a way down into the lowest branch of the chain makes, as [(branch, commit, version, note)]:
    the version the commit it brings (the new tip of the branch above it) carries (carried_version), or, when the step
    above it took version tags from --down-program (taken, {branch: [version tags]}), the first of them by a tag of the
    flow's templates, the highest version; none when the way down does not move the lowest branch (after equals before
    there) or the flow has no descent template. A commit that holds no version tag: an attention line, no descent tag,
    the way down goes on."""
    chain = flow['branches']
    low = chain[0]
    if not flow.get('descent') or after[low] == before[low]:
        return []
    brought = after[chain[1]]
    versions = carried_versions(args, flow, tags, brought, before[low], made, env, (taken or {}).get(chain[1]))
    if not versions and not getattr(args, 'carries_series', None):
        attention(f'{brought[:12]} holds no version tag: {low} gets no descent tag')
    return [(low, after[low], version, '') for version in versions]


def squash_descents(args, flow, merged, heads, after, below, tags, made, env):
    """The descent tags of the ways down a pull request took by a squash merge, as [(branch, commit, version, note)],
    from the top: each branch of merged under the index below in the chain whose tip is not the side branch's commit
    and does not hold it gets the descent tag of the version the branch above it carries (its tip in after), on the
    commit the branch took. Each is added to tags, so a branch lower down reads it."""
    chain, found = flow['branches'], []
    if not flow.get('descent'):
        return found
    for _side, branch, sha in sorted(merged, key=lambda item: -chain.index(item[1])):
        at = chain.index(branch)
        tip = heads[branch]
        if at >= below or tip == sha or ancestor(args.repo, sha, tip, env):
            continue
        brought = after[chain[at + 1]]
        version = carried_version(args, flow, tags, brought, tip, made, env)
        if version is None:
            attention(f'{brought[:12]} holds no version tag: {branch} gets no descent tag')
            continue
        tags[descent_of(flow, version)] = tip
        found.append((branch, tip, version, ', its pull request merged by a squash'))
    return found


def descents(args, flow, state, wanted, env=None):
    """The descent tags of wanted ([(branch, commit, version, note)]) checked as any tag of a publication is
    (caller_tags), each made with the message '<descent>: the way down of <version> into <branch><note>'. One that a
    commit the branch holds there already carries (an earlier step for the same version, on the remote or in this
    publication) is kept where it is, never made again: 'kept: <descent> on <sha12>, which <branch> holds now'. Returns
    the tags to push, those the remote holds already, the local objects reused."""
    push, present, reuse, planned = [], [], {}, {}
    for branch, sha, version, note in wanted:
        name = descent_of(flow, version)
        at = planned.get(name) or state['tags'].get(name)
        if planned.get(name) == sha:
            continue
        if at and at != sha and has_commit(args.repo, at, env) and ancestor(args.repo, at, sha, env):
            print(f'kept: {name} on {at[:12]}, which {branch} holds now')
            continue
        MESSAGES[name] = f'{name}: the way down of {version} into {branch}{note}'
        more, there, objects = caller_tags(args.repo, flow, state, [name], sha)
        push += more
        present += there
        reuse.update(objects)
        planned[name] = sha
    return push, present, reuse


def squash_descents_of(args, flow, state, merged, after, below, made, env):
    """squash_descents() for a publication whose pull requests were merged, before its way down is judged: the tags
    read are the remote's and made, the tags of this publication [(name, sha)]; made and each descent tag found are
    added to KNOWN, so the way down counts the branch that took it as holding the branch above."""
    if not flow.get('descent'):
        return []
    known = dict(state['tags'], **dict(made))
    names = {name for name, _sha in made}
    wanted = squash_descents(args, flow, merged, state['heads'], after, below, known, names, env)
    KNOWN.update(dict(made))
    for _branch, sha, version, _note in wanted:
        KNOWN[descent_of(flow, version)] = sha
    return wanted


def with_descents(args, flow, state, heads, updates, tagging, env, squashed=(), decided=()):
    """The tags of a publication (tagging: the tags to push, those the remote holds, the local objects reused) with
    the tags --down-program gave the steps of its way down (decided: [(branch, commit, [(tag, message)])],
    decided_tags) and its descent tags in the same push: those of squashed (squash_descents_of) and the one of a way
    down into the lowest branch (lowest_descent, the version the step above it took from the program first), read
    against the remote's tags and this publication's. With no descent template, the descent tags left out."""
    tagging = decided_tags(args, flow, state, decided, tagging)
    tags, present, reuse = tagging
    if not flow.get('descent'):
        return tagging
    after = dict(heads, **{name: new for name, _old, new, _how in updates})
    known = dict(state['tags'], **dict(tags + present))
    known.update({descent_of(flow, version): sha for _branch, sha, version, _note in squashed})
    made = {name for name, _sha in tags + present}
    taken = {branch: [t for t, _m in given if is_version(flow, t)] for branch, _sha, given in decided}
    wanted = list(squashed) + lowest_descent(args, flow, after, heads, known, made, env, taken)
    more, there, objects = descents(args, flow, state, wanted, env)
    return tags + more, present + there, dict(reuse, **objects)


def decided_tags(args, flow, state, decided, tagging):
    """tagging with the tags --down-program gave the steps of a way down (decided: [(branch, commit, [(tag,
    message)])]), each on the step's final commit with its message (MESSAGES), checked as any tag of a publication is
    (caller_tags); a name given twice in the publication is refused."""
    tags, present, reuse = tagging
    names = {name for name, _sha in tags + present}
    for branch, sha, given in decided:
        for name, message in given:
            if name in names:
                raise Refused(
                    f'the down program gave {branch} the tag {name}, which this publication makes already: '
                    'nothing published',
                    ['a tag is made once: give another tag name'],
                )
            names.add(name)
            MESSAGES[name] = message
            more, there, objects = caller_tags(args.repo, flow, state, [name], sha)
            tags, present, reuse = tags + more, present + there, dict(reuse, **objects)
    return tags, present, reuse


# ---------- Versions and tags ----------


def carried(repo, flow, heads, sha, target, above=()):
    """Refuses a --ref sha that carries another branch's work: a commit of a branch below target on the chain that
    target lacks (a commit target took by a squash merge is not lacked, took); above: the branches whose commits the
    ref may hold (down --into: the branches above it). The lowest such branch is named."""
    chain = flow['branches']
    lacked = set(git(repo, 'rev-list', sha, '--not', heads[target], *[heads[b] for b in above]).stdout.split())
    for lower in chain[: chain.index(target)] if lacked else []:
        theirs = lacked & set(git(repo, 'rev-list', heads[lower], '--not', heads[target]).stdout.split())
        found = [c for c in sorted(theirs) if not took(repo, c, heads[target])]
        if found:
            raise Refused(
                f'--ref carries {commits(len(found))} of {lower} that {target} lacks; nothing published',
                [
                    f'build --ref on {flow["remote"]}/{target} ({short(heads[target])}) with its own commits '
                    f'only, prove it and run {"fix" if not above else "down"} again'
                ],
            )


def tag_name(template, version, number):
    """The tag a template makes for a version and a number."""
    return template.replace('{version}', version).replace('{n}', str(number))


def version_at(repo, flow, sha):
    """The version of the changelog at sha: its first version heading. Entries under an Unreleased section above it are
    refused: the version must be cut first."""
    path = flow['changelog']
    done = git(repo, 'show', f'{sha}:{path}', ok=(0, 128))
    if done.returncode:
        raise Refused(f'{path} does not exist at {short(sha)}: the version is taken from it')
    unreleased, entries = False, False
    for line in done.stdout.splitlines():
        match = VERSION_HEADING.match(line)
        if match:
            if entries:
                raise Refused(f'{path} at {short(sha)} has entries under Unreleased: cut its version first')
            return tuple(int(part) for part in match.groups())
        if UNRELEASED_HEADING.match(line):
            unreleased = True
        elif line.startswith('## '):
            unreleased = False
        elif unreleased and line.strip() and not line.startswith('#'):
            entries = True
    if entries:
        raise Refused(f'{path} at {short(sha)} has entries under Unreleased: cut its version first')
    raise Refused(f'{path} at {short(sha)} has no version heading (## X.Y.Z)')


def dotted(version):
    """'1.2.3'."""
    return '.'.join(map(str, version))


def released(flow, tags):
    """The released versions: the tags of the last branch's template, when it has no {n}; a descent tag never."""
    template = flow['tags'].get(flow['branches'][-1])
    if not template or '{n}' in template:
        return []
    pattern = re.compile('^' + re.escape(template).replace(re.escape('{version}'), r'(\d+)\.(\d+)\.(\d+)') + '$')
    names = [name for name in tags if not is_descent(flow, name)]
    return sorted(tuple(int(p) for p in m.groups()) for m in map(pattern.match, names) if m)


def next_tag(flow, tags, branch, version):
    """The tag of a publication of version on branch, or None when the branch has no template. A version not newer
    than the last released one is refused."""
    done = released(flow, tags)
    if done and version <= done[-1]:
        raise Refused(
            f'version {dotted(version)} is not newer than the released {dotted(done[-1])}: '
            f'cut a new version in {flow["changelog"]}'
        )
    template = flow['tags'].get(branch)
    if not template:
        return None
    if '{n}' not in template:
        name = tag_name(template, dotted(version), 0)
        if name in tags and not is_descent(flow, name):
            raise Refused(
                f'the tag {name} already exists on {flow["remote"]}: cut a new version in {flow["changelog"]}'
            )
        return name
    head = re.escape(template.replace('{version}', dotted(version))).replace(re.escape('{n}'), r'(\d+)')
    names = [name for name in tags if not is_descent(flow, name)]
    used = [int(m.group(1)) for m in map(re.compile(f'^{head}$').match, names) if m]
    return tag_name(template, dotted(version), max(used, default=0) + 1)


def tag_fields(repo, obj):
    """The headers of the tag object obj (object, type, tag), or None when obj is not a tag object of the repository
    (a lightweight tag, or an object the repository lacks)."""
    if git(repo, 'cat-file', '-t', obj, ok=(0, 1, 128)).stdout.strip() != 'tag':
        return None
    fields = {}
    for line in git(repo, 'cat-file', 'tag', obj).stdout.splitlines():
        if not line:
            break
        key, _, value = line.partition(' ')
        fields.setdefault(key, value)
    return fields


def tag_right(fields, name, sha):
    """True when the tag object of fields is the annotated tag name on the commit sha."""
    return fields.get('object') == sha and fields.get('type') == 'commit' and fields.get('tag') == name


def caller_tags(repo, flow, state, names, sha):
    """The tags a caller gives (--tag) for the commit sha, each checked here and on the remote before anything moves:
    the same name on another commit, a lightweight tag, or a tag object that is not that tag on that commit is
    refused. Returns the tags to push [(name, sha)], those the remote already holds on sha [(name, sha)], and the
    local tag objects already right, reused {name: object}."""
    remote, push, present, reuse = flow['remote'], [], [], {}
    never = 'a tag is never moved or replaced: give another tag name'
    for name in names:
        local = git(repo, 'rev-parse', '--verify', '--quiet', f'refs/tags/{name}', ok=(0, 1)).stdout.strip()
        if local:
            fields = tag_fields(repo, local)
            if fields is None:
                at = git(repo, 'rev-parse', '--verify', '--quiet', f'{local}^{{commit}}', ok=(0, 1)).stdout.strip()
                raise Refused(
                    f'the tag {name} is a lightweight tag here, on {short(at or local)}: the tags of a '
                    'publication are annotated',
                    [never],
                )
            at = git(repo, 'rev-parse', '--verify', '--quiet', f'{local}^{{commit}}', ok=(0, 1)).stdout.strip()
            if at != sha:
                raise Refused(f'the tag {name} is on {short(at or local)} here, not on {short(sha)}', [never])
            if not tag_right(fields, name, sha):
                raise Refused(
                    f'the tag {name} here is a tag object that differs: it names {fields.get("tag")!r} '
                    f'on {fields.get("type")} {short(fields.get("object", ""))}',
                    [never],
                )
            reuse[name] = local
        if name not in state['objects']:
            push.append((name, sha))
            continue
        obj, annotated = state['objects'][name]
        at = state['tags'][name]
        if not annotated:
            raise Refused(
                f'the tag {name} is a lightweight tag on {remote}, on {short(at)}: the tags of a '
                'publication are annotated',
                [never],
            )
        if at != sha:
            raise Refused(f'the tag {name} is on {short(at)} on {remote}, not on {short(sha)}', [never])
        fields = tag_fields(repo, obj)
        if (local and local != obj) or (fields is not None and not tag_right(fields, name, sha)):
            raise Refused(
                f'the tag {name} on {remote} is a tag object that differs from '
                + (f'the one here ({short(local)})' if local and local != obj else f'the tag {name}'),
                [never],
            )
        present.append((name, sha))
    return push, present, reuse


# ---------- Proofs ----------


def records(repo, flow, sha):
    """The proof records on sha, oldest first: JSON objects, one a line, in the notes of the proofs ref."""
    done = git(repo, 'notes', '--ref', flow['proofs'], 'show', sha, ok=(0, 1))
    found = []
    for line in done.stdout.splitlines() if done.returncode == 0 else []:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def require_proof(repo, flow, args, sha, base, hint=None):
    """A recorded pass of the plan for sha against base; otherwise refused, with the command that records one. base
    None: against any base (a commit already on its branch, the tip it was published over gone); hint, the base of the
    command then."""
    identity = plan_identity(args.plan)
    mine = [r for r in records(repo, flow, sha) if base in (None, r.get('base')) and r.get('plan') == identity]
    if mine and mine[-1].get('result') == 'pass':
        return
    against = f'against {short(base)}' if base else 'against any base'
    if mine and mine[-1].get('result') == 'untested' and args.untested:
        print(f'untested, not run: {short(sha)} {against}, plan {args.plan}; never counted passed')
        return
    state = f'its last proof {mine[-1].get("result")}' if mine else 'no proof recorded'
    lines = ['record it first:', '  ' + command(args, 'prove', '--commit', sha, '--base', base or hint, plan=True)]
    if mine and mine[-1].get('result') == 'untested':
        lines.append('an untested record is published only with --untested, never counted passed')
    raise Refused(f'{short(sha)} has no recorded pass of the plan {args.plan} {against} ({state})', lines)


def command(args, name, *extra, plan=False):
    """The command line of this script for the person to run, the inputs of this run kept."""
    words = ['python3', '-I', sys.argv[0], name, args.repo, '--flow', args.flow]
    words += ['--plan', args.plan] if plan and args.plan else []
    keep = getattr(args, 'merge_config', None) and name != 'prove'  # prove merges nothing
    words += ['--merge-config', args.merge_config] if keep else []
    words += ['--merge-attributes', args.merge_attributes] if keep and args.merge_attributes else []
    words += ['--follow-local'] if getattr(args, 'follow_local', False) and name in FOLLOWED else []
    words += ['--untested'] if getattr(args, 'untested', False) and name in ('promote', 'fix') else []
    down = getattr(args, 'down_program', None) and name in ('fix', 'down')
    words += ['--down-program', args.down_program] if down else []
    return ' '.join(shlex.quote(w) for w in [*words, *extra])


def run_prove(args, flow):
    """Runs the plan on --commit against --base in a temporary worktree and records the result on the commit."""
    repo = args.repo
    sha = resolve(repo, args.commit, '--commit')
    base = resolve(repo, args.base, '--base')
    identity = plan_identity(args.plan)
    if not ancestor(repo, base, sha):
        raise Refused(
            f'--base {short(base)} is not an ancestor of --commit {short(sha)}: the proof is of the '
            'difference from the base'
        )
    if args.dry_run:
        would = 'would record untested (not run)' if args.untested else 'would prove'
        print(f'{would}: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]})')
        print(f'dry run: nothing run, nothing recorded in {flow["proofs"]}')
        return 0
    if args.untested:
        entry = json.dumps({'base': base, 'commit': sha, 'plan': identity, 'result': 'untested'}, sort_keys=True)
        git(repo, 'notes', '--ref', flow['proofs'], 'append', '-m', entry, sha)
        print(
            f'proof untested: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]}), not run, '
            'never counted passed'
        )
        print(f'recorded: {flow["proofs"]} on {short(sha)}')
        return 0
    folder = tempfile.mkdtemp(prefix='publication-')
    tree = os.path.join(folder, 'tree')
    try:
        git(repo, 'worktree', 'add', '--quiet', '--detach', tree, sha)
        try:
            code = subprocess.run([args.plan, tree, base, sha], cwd=tree, stdout=sys.stderr, check=False).returncode
        except OSError as err:
            raise Usage(f'--plan {args.plan}: cannot run: {err}') from err
        changed = git(tree, 'status', '--short', '--untracked-files=no').stdout.splitlines()
    finally:
        git(repo, 'worktree', 'remove', '--force', tree, ok=(0, 128))
        shutil.rmtree(folder, ignore_errors=True)
        git(repo, 'worktree', 'prune')
    result = 'pass' if code == 0 and not changed else 'fail'
    record = {'base': base, 'commit': sha, 'exit': code, 'plan': identity, 'result': result}
    if changed:
        record['changed'] = changed
        print('plan changed tracked files in the worktree:')
        for line in changed:
            print(f'  {line}')
    entry = json.dumps(record, sort_keys=True)
    git(repo, 'notes', '--ref', flow['proofs'], 'append', '-m', entry, sha)
    print(f'proof {result}: {short(sha)} against {short(base)}, plan {args.plan} ({identity[:12]}), exit {code}')
    print(f'recorded: {flow["proofs"]} on {short(sha)}')
    if result == 'pass':
        logged(args, 'tested', 'prove', args.commit, base, sha)
    return 0 if result == 'pass' else 1


# ---------- Publishing ----------


def forced(args, flow, branch, old, new, reason, instead):
    """The refusal of anything that would need a forced push: why, the command for the person, and the way that needs
    none; with no remote, the update-ref that moves the local branch, its old value the lease."""
    remote = flow['remote']
    run = (
        f'  git -C {shlex.quote(args.repo)} update-ref refs/heads/{branch} {new} {old}'
        if flow['local']
        else f'  git -C {shlex.quote(args.repo)} push --force-with-lease=refs/heads/{branch}:{old} {remote} '
        f'{new}:refs/heads/{branch}'
    )
    return Refused(
        reason,
        [
            f'publishing it would need a forced push, which rewrites the published history of {remote}/{branch}: '
            'this script never does it.',
            'if you decide to rewrite it, run it yourself:',
            run,
            f'otherwise: {instead}',
        ],
    )


class Quarantine:
    """With dry, git writes its new objects into a temporary object folder of its own, removed at the end, reading the
    repository's objects as alternates: nothing is written in the repository."""

    def __init__(self, repo, dry):
        self.env, self.folder = None, None
        if dry:
            objects = git(repo, 'rev-parse', '--path-format=absolute', '--git-path', 'objects').stdout.strip()
            self.folder = tempfile.mkdtemp(prefix='publication-objects-')
            self.env = dict(os.environ, GIT_OBJECT_DIRECTORY=self.folder, GIT_ALTERNATE_OBJECT_DIRECTORIES=objects)

    def __enter__(self):
        return self.env

    def __exit__(self, *_):
        if self.folder:
            shutil.rmtree(self.folder, ignore_errors=True)


def merge(repo, ours, theirs, message, env):
    """The merge commit of theirs into ours, made from git objects (no worktree, no ref); None and the conflicting
    paths when it conflicts."""
    done = merge_tree(repo, ours, theirs, '--name-only', '--no-messages', env=env)
    lines = done.stdout.splitlines()
    if done.returncode == 1:
        return None, sorted({line for line in lines[1:] if line})
    made = git(repo, 'commit-tree', lines[0], '-p', ours, '-p', theirs, '-m', message, env=env)
    return made.stdout.strip(), []


DECIDED = ', its version decided'  # the end of the how of a step whose commit the down program made again
DOWN_KEYS = ('say', 'tags', 'tree')


def one_line(text):
    """True when text is a string of one line, not blank."""
    return isinstance(text, str) and bool(text.strip()) and '\n' not in text


def series_newest(repo, flow, tags, sha, env=None):
    """The newest version tag of each series the commit sha holds (a tag of tags on sha or one of its ancestors), the
    series the part of its name before X.Y.Z (v, vm), sorted by name."""
    held = set(git(repo, 'rev-list', sha, env=env).stdout.split())
    best = {}
    for name, at in tags.items():
        if at not in held or not is_version(flow, name):
            continue
        series = name[: VERSION_IN.search(name).start()]
        if series not in best or (rank(name), name) > (rank(best[series]), best[series]):
            best[series] = name
    return sorted(best.values())


def down_program(args, flow, name, new, how, above, carries, env):
    """The version of the step of a way down into name, decided by --down-program, run as <program> --repo <repo>
    --branch <name> --commit <new> [--carries <tag>]... within --timeout (env: the objects of a dry run's Quarantine),
    after the step's fast-forward or merge is made and before anything is pushed. It prints one JSON object
    {"tags": [{"name", "message"}...], "tree": <tree id> or null, "say": [<line>...]}: each line of say printed as
    given; a tree other than the commit's: the commit made again with it (a merge or a resolved commit keeps its parents
    and its message; a fast-forward becomes one commit on top of the tip it took, its message the first line of say or
    'chore(release): the version of <name>'). Returns the step's final commit, its how, and its tags [(name, message)].
    A program that fails, prints no such object or a tree that is not one is refused: nothing has moved. A rerun of a
    publication left halfway takes the answer of name from its record (HALFWAY['record']['answers']) and runs no
    program for it. Each answer is kept in ANSWERS, by branch, for the record and the pull-request route."""
    program, repo = args.down_program, args.repo
    recorded = (HALFWAY.get('record') or {}).get('answers') or {}
    if name in recorded:
        done = subprocess.CompletedProcess([program], 0, json.dumps(recorded[name]), '')
    else:
        argv = [program, '--repo', repo, '--branch', name, '--commit', new]
        for tag in carries:
            argv += ['--carries', tag]
        done = network(argv, args.timeout, f'the down program for {name}', env=env, ok=ANY_EXIT)
    errors = [line for line in done.stderr.splitlines() if line.strip()]

    def refuse(reason):
        raise Refused(
            f'the version of {name} on the way down could not be decided: {errors[0] if errors else reason}',
            [f'the down program {program}: {reason}; nothing published', 'give it what it needs, then run again']
            + ['  ' + line for line in errors[1:]],
        )

    if done.returncode:
        refuse(f'exit {done.returncode}')
    try:
        given = json.loads(done.stdout)
    except ValueError:
        given = None
    if not isinstance(given, dict) or set(given) - set(DOWN_KEYS):
        refuse('it printed no JSON object {"tags": [...], "tree": ..., "say": [...]}')
    tags, tree, say = given.get('tags') or [], given.get('tree'), given.get('say') or []
    if not isinstance(say, list) or not all(isinstance(line, str) and '\n' not in line for line in say):
        refuse('"say" is not a list of lines')
    if not isinstance(tags, list) or not all(
        isinstance(t, dict)
        and not set(t) - {'name', 'message'}
        and one_line(t.get('name'))
        and not t['name'].startswith('-')
        and ref_ok(repo, f'refs/tags/{t["name"]}')
        and one_line(t.get('message', t['name']))
        for t in tags
    ):
        refuse('"tags" is not a list of {"name": <tag name>, "message": <one line>}')
    if tree is not None and not (
        isinstance(tree, str)
        and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', tree)
        and git(repo, 'cat-file', '-t', tree, env=env, ok=(0, 1, 128)).stdout.strip() == 'tree'
    ):
        refuse(f'"tree" is not a tree of the repository: {tree!r}')
    ANSWERS[name] = {'tags': tags, 'tree': tree, 'say': say}
    for line in say:
        print(line)
    if tree and tree != tree_of(repo, new, env):
        if how.startswith('fast-forward'):
            parents, message = [above], (say[0] if say else f'{RELEASE} the version of {name}') + '\n'
        else:
            parents = git(repo, 'rev-list', '--no-walk', '--parents', new, env=env).stdout.split()[1:]
            message = git(repo, 'cat-file', 'commit', new, env=env).stdout.partition('\n\n')[2]
        options = [word for parent in parents for word in ('-p', parent)]
        new = git(repo, 'commit-tree', tree, *options, data=message, env=env).stdout.strip()
        how += DECIDED
    return new, how, [(t['name'], t.get('message', t['name'])) for t in tags]


def way_down(args, flow, heads, start, resolved, env, carries=None, decided=None):
    """Brings what branch start holds down the chain, each branch taking the new tip of the one above it: nothing when
    it holds it already, a fast-forward when it has nothing of its own, a merge commit otherwise. resolved: the
    (branch, commit) a person resolved. With --down-program and decided (a list): each step's version decided by the
    program (down_program), the step taking its final commit, and (branch, commit, tags) appended to decided (a branch
    already in decided, a step a pull request took (kept_answers), is not asked again: held, it carries its tags);
    carries:
    the version tags the first step carries (None: the newest of each series the commit it brings holds, of KNOWN),
    each next step carrying the version tags the step above got, else what it carried. A step that fast-forwards onto
    the commit the step above made again with the program's tree (its how ends with DECIDED) takes that commit as it
    is: the program is not asked for it, so no commit of its own goes on top. Returns the updates (branch, old, new,
    how) and the conflict that stopped it."""
    repo, chain, updates = args.repo, flow['branches'], []
    decide = decided is not None and getattr(args, 'down_program', None)
    above_name, above = chain[start], heads[chain[start]]
    for i in range(start - 1, -1, -1):
        name, tip = chain[i], heads[chain[i]]
        if resolved and resolved[0] == name:
            ref = resolved[1]
            if held_down(repo, flow, above, tip, env):
                raise Refused(f'{name} already holds {above_name}: there is nothing to bring down into it')
            if not ancestor(repo, tip, ref, env):
                raise forced(
                    args,
                    flow,
                    name,
                    tip,
                    ref,
                    f'--ref {short(ref)} is not built on {flow["remote"]}/'
                    f'{name} ({short(tip)}): publishing it would drop the commits of {name} it lacks',
                    f'merge {above_name} into {flow["remote"]}/{name} ({short(tip)}) and run down again',
                )
            if not ancestor(repo, above, ref, env):
                raise Refused(f'--ref {short(ref)} does not hold {above_name} ({short(above)}): merge it first')
            new, how = ref, f'merge of {above_name}, resolved'
        elif held_down(repo, flow, above, tip, env):
            kept = [given for branch, _sha, given in decided or [] if branch == name]
            if decide and kept:  # a step a pull request took: the answer it kept, carried down
                carries = sorted(t for t, _m in kept[-1] if is_version(flow, t)) or carries
            above_name, above = name, tip
            continue
        elif ancestor(repo, tip, above, env):
            new, how = above, f'fast-forward to {above_name}'
        else:
            new, conflict = merge(repo, tip, above, f"Merge branch '{above_name}' into {name}", env)
            if new is None:
                return updates, {'branch': name, 'tip': tip, 'from': above_name, 'sha': above, 'paths': conflict}
            how = f'merge of {above_name}'
        remade = bool(updates) and updates[-1][2] == above == new and updates[-1][3].endswith(DECIDED)
        if decide and not remade:
            if carries is None:
                carries = series_newest(repo, flow, KNOWN, above, env)
            new, how, given = down_program(args, flow, name, new, how, above, carries, env)
            decided.append((name, new, given))
            carries = sorted(t for t, _m in given if is_version(flow, t)) or carries
        updates.append((name, tip, new, how))
        above_name, above = name, new
    if resolved and resolved[0] not in [u[0] for u in updates]:
        raise Refused(f'--into {resolved[0]}: it is not below a branch that holds what it lacks')
    return updates, None


def make_tag(repo, name, sha):
    """An annotated tag object for sha, made with no ref, its message the --tag-message of name (MESSAGES), else
    name; its id."""
    ident = git(repo, 'var', 'GIT_COMMITTER_IDENT').stdout.strip()
    body = f'object {sha}\ntype commit\ntag {name}\ntagger {ident}\n\n{MESSAGES.get(name, name)}\n'
    return git(repo, 'mktag', data=body).stdout.strip()


def tag_message(repo, obj):
    """The first line of the message of the tag object obj (its subject), or '' when it has none."""
    text = git(repo, 'cat-file', 'tag', obj).stdout
    lines = text.partition('\n\n')[2].splitlines()
    return lines[0] if lines else ''


def publish(repo, flow, updates, tags, dry, timeout, pushed=None, present=(), reuse=None, route=None, squashed=()):
    """Prints and, but with dry, pushes the branch updates and the tags in one atomic push, never forced; then fetches
    the branches and writes the local tags; each network call within timeout seconds. pushed: called right after a
    push the remote took, before anything else (the steps of the log). present: tags the remote holds already, only
    printed; reuse: the local tag objects already right, pushed as they are. route (--pull-request): called with the
    protected branches, {name: reason}, when the remote refuses the push of a branch of updates for a reason of its
    own (protected), or at once for the branches of squashed (no fast-forward can reach them); nothing is published
    then and its result is returned. Otherwise None. A flow with no remote: publish_local(), the same lines, the local
    branches and tags moved one per git update-ref, put back when one fails, a branch checked out in a worktree with
    changes refused first. When the remote takes no atomic push, one ref at a time (one_ref_at_a_time), the
    publication recorded first; a rerun of the same command (HALFWAY['record']) finishes it, its refs matched against
    the record first."""
    record = HALFWAY.get('record') if not flow['local'] else None
    kept = matched(repo, flow, record, updates, tags) if record else None
    labels = {}  # a commit a dry run makes, by its id: the word it is shown by (no clock in the output)
    for name, old, new, how in updates:
        made = how.startswith('close of') or (how.startswith('merge of') and not how.endswith('resolved'))
        if dry and how.endswith(DECIDED):
            labels[new] = 'version'
        elif dry and made:
            labels[new] = how.split()[0]
        shown = labels.get(new, short(new)) if dry else short(new)  # a fast-forward onto one: the same word
        print(f'branch {name} {short(old)}..{shown}' + (f' ({how})' if how else ''))
    objects = dict(kept or []) if record else dict(reuse or {})
    for name, sha in tags:
        print(f'tag {name} {short(sha)}')
        if dry:
            text = tag_message(repo, objects[name]) if name in objects else MESSAGES.get(name, name)
            print(f'would tag {name} {sha[:12]}: {text}')
    for name, sha in present:
        print(f'tag {name} {short(sha)} (already on {flow["remote"]})')
    if route and squashed:
        return route(
            {
                name: f'not a fast-forward: {flow["remote"]}/{name} took its last commits by a squash merge'
                for name in squashed
            }
        )
    trees = local_trees(repo, updates) if flow['local'] else []
    if record:
        print(f'resume: the publication to {flow["remote"]} left halfway ({" ".join(record["words"])})')
        return one_ref_at_a_time(repo, flow, record, kept, dry, timeout, pushed, route, updates)
    if dry or not (updates or tags):
        return None
    reuse = reuse or {}
    made = [(name, reuse.get(name) or make_tag(repo, name, sha)) for name, sha in tags]
    if flow['local']:
        return publish_local(repo, updates, made, pushed, trees)
    specs = [f'{new}:refs/heads/{name}' for name, _old, new, _how in updates]
    specs += [f'{obj}:refs/tags/{name}' for name, obj in made]
    try:
        done = git_network(
            repo, timeout, 'push', '--atomic', '--porcelain', flow['remote'], *specs, ok=(0, 1, 128), env=C_LOCALE
        )
    except Refused as err:
        raise Refused(
            f'{err}; the push is atomic: {flow["remote"]} took all of it or nothing',
            ['see which with the status command'] + err.lines,
        ) from err
    if done.returncode and NO_ATOMIC in done.stderr:
        record = {
            'words': identity(),
            'again': HALFWAY.get('again', ''),
            'branches': len(updates),
            'tags': len(tags),
            'refs': [
                {'ref': f'refs/heads/{name}', 'old': old, 'new': new, 'commit': new} for name, old, new, _how in updates
            ]
            + [
                {'ref': f'refs/tags/{name}', 'old': None, 'new': obj, 'commit': sha}
                for (name, obj), (_name, sha) in zip(made, tags)
            ],
        }
        if ANSWERS:
            record['answers'] = dict(ANSWERS)
        save_record(repo, flow['remote'], record)
        print(
            f'no atomic push: {flow["remote"]} does not take one; one ref at a time, the branches first, each '
            f'checked on {flow["remote"]} before the next'
        )
        return one_ref_at_a_time(repo, flow, record, made, False, timeout, pushed, route, updates)
    if done.returncode:
        found = protected(done.stdout, updates, flow['branches'], done.stderr) if route else {}
        if found:
            return route(found)
        said = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        raise Refused(
            f'{flow["remote"]} rejected the push: nothing published (the push is atomic)',
            ['  ' + line for line in said],
        )
    return after_push(repo, flow, made, timeout, pushed)


def after_push(repo, flow, made, timeout, pushed):
    """What follows a push the remote took whole: pushed() (the steps of the log), the local tags written (made: the
    tags and the objects pushed), the branches fetched; None."""
    if pushed:
        pushed()
    for name, obj in made:
        git(repo, 'update-ref', f'refs/tags/{name}', obj, '', ok=(0, 128))
    try:
        git_network(
            repo,
            timeout,
            'fetch',
            '--quiet',
            '--no-tags',
            flow['remote'],
            *[f'refs/heads/{b}' for b in flow['branches']],
        )
    except Refused as err:
        raise Refused(
            f'{err}, after the push: published, the remote-tracking refs not updated',
            [f'run git -C {shlex.quote(repo)} fetch {flow["remote"]}'],
        ) from err
    return None


def local_trees(repo, updates):
    """A flow with no remote: the worktrees of the repository that have a branch of updates checked out, [(path, old,
    new)], so publish_local() brings their files along, as a push to a checked-out branch with updateInstead does. One
    with a change not committed (untracked files included) is refused, nothing published."""
    places = checked_out(repo)
    found = [
        (places[name], old, new) for name, old, new, _how in updates if name in places and os.path.isdir(places[name])
    ]
    for path, _old, _new in found:
        changes = git(path, 'status', '--porcelain=v1', '--untracked-files=all').stdout.splitlines()
        if changes:
            branch = git(path, 'symbolic-ref', '--short', 'HEAD').stdout.strip()
            raise Refused(
                f'{branch} is checked out in {path} with changes not committed: nothing published',
                ['commit or remove them there, or switch that worktree to another branch, then run again']
                + [f'  {line}' for line in sorted(changes)],
            )
    return found


def publish_local(repo, updates, made, pushed, trees):
    """A flow with no remote: the branch updates, each by its own git update-ref with its old value as a lease, then
    the tags made, each created by its own git update-ref only when absent, never forced. When one fails, the refs
    this call moved are put back, in reverse order, and nothing is published; a ref that cannot be put back is named
    with the command that does it. Then pushed() (the steps of the log), and the files of each worktree in trees
    brought from the old commit to the new one."""
    moves = []
    for name, old, new, _how in updates:
        ref = f'refs/heads/{name}'
        moves.append((ref, [ref, new, old], [ref, old, new]))
    for name, obj in made:
        ref = f'refs/tags/{name}'
        moves.append((ref, [ref, obj, ''], ['-d', ref, obj]))
    moved = []
    for ref, forward, back in moves:
        done = git(repo, 'update-ref', *forward, ok=(0, 1, 128))
        if not done.returncode:
            moved.append((ref, back))
            continue
        said = ['  ' + line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        left = [
            f'  left moved: {ref}; put it back with git -C {shlex.quote(repo)} update-ref {shlex.join(back)}'
            for ref, back in reversed(moved)
            if git(repo, 'update-ref', *back, ok=(0, 1, 128)).returncode
        ]
        if left:
            raise Refused(
                f'{LOCAL} rejected the push, and {len(left)} refs it moved could not be put back', said + left
            )
        raise Refused(f'{LOCAL} rejected the push: nothing published (the push is atomic)', said)
    if pushed:
        pushed()
    for path, old, new in trees:
        tree = git(path, 'read-tree', '-u', '-m', old, new, ok=(0, 1, 128))
        if tree.returncode:
            print(
                f'attention: the files of {path} were not brought to {short(new)}: '
                f'{(tree.stderr or tree.stdout).strip()}',
                file=sys.stderr,
            )
    return None


ATOMIC = re.compile(r'atomic (push|transaction) fail', re.I)
PENDING = 'pending'
HELD = 'held'  # fix --pull-request: a protected branch below --on, held (fix_held)


def protected(output, updates, chain, said=''):
    """The protected branches of a rejected atomic push, from its porcelain output: {branch: reason} for each branch of
    updates whose line is [remote rejected] with a reason of its own (not the atomic failure the other refs share). A
    remote that declines the whole push (a hook) rejects every ref with one same reason: then the branches of updates
    its "remote:" lines of said (the push's stderr) name as refs/heads/<branch>, else the last branch of chain when
    updates move it, with that reason; the other branches wait for its merge. Empty when no such branch, or when the
    reasons differ and a ref that is not a branch of updates (a tag) gives a reason of its own: then the refusal is
    not a protection."""
    reasons, rows = {}, 0
    for line in output.splitlines():
        parts = line.split('\t')
        if len(parts) != 3 or parts[0] not in ' +-*=!':
            continue
        rows += 1
        match = re.fullmatch(r'\[remote rejected\] \((.*)\)', parts[2].strip())
        if parts[0] == '!' and match and not ATOMIC.search(match.group(1)):
            reasons[parts[1].rpartition(':')[2]] = match.group(1)
    names = {f'refs/heads/{name}': name for name, _old, _new, _how in updates}
    if reasons and len(reasons) == rows and len(set(reasons.values())) == 1:  # the whole push declined
        reason = next(iter(reasons.values()))
        named = {
            ref.rstrip('.,;:)\'"')
            for line in said.splitlines()
            if line.startswith('remote:')
            for ref in re.findall(r'refs/heads/\S+', line)
        }
        found = {names[ref]: reason for ref in sorted(named) if ref in names and ref in reasons}
        if not found and f'refs/heads/{chain[-1]}' in reasons and f'refs/heads/{chain[-1]}' in names:
            found = {chain[-1]: reason}
        return found
    if not reasons or any(ref not in names for ref in reasons):
        return {}
    return {names[ref]: reason for ref, reason in sorted(reasons.items())}


# ---------- A publication one ref at a time ----------


def identity():
    """The command a record belongs to: its name and the options that choose what it publishes, as given."""
    args = HALFWAY['args']
    words = [args.command]
    for name in ('to', 'on', 'into', 'ref', 'upper', 'lower', 'carries'):
        value = getattr(args, name, None)
        words += [f'--{name}', value] if value is not None else []
    for word in getattr(args, 'carries_series', None) or []:
        words += ['--carries', word]
    for name in args.tag or []:
        words += ['--tag', name]
    for name in (args.branch or []) if args.command == 'fix' else []:
        words += ['--branch', name]
    words += ['--down-program', args.down_program] if getattr(args, 'down_program', None) else []
    words += ['--merge-attributes', args.merge_attributes] if getattr(args, 'merge_attributes', None) else []
    for value in args.tag_message or []:
        words += ['--tag-message', value]
    for word in getattr(args, 'order_target', None) or []:
        words += ['--order-target', word]
    words += ['--order-work', args.order_work] if getattr(args, 'order_work', None) is not None else []
    return words


def halfway(args, flow, argv):
    """Before promote, fix or down: the publication of the remote left halfway, when there is one. Another command is
    refused, naming the one that finishes it; the same command finishes it (HALFWAY['record'])."""
    HALFWAY['args'] = args
    HALFWAY['again'] = ' '.join(shlex.quote(w) for w in ['python3', '-I', sys.argv[0], *argv])
    record = load_record(args.repo, flow['remote'])
    if record is None:
        return
    if identity() != record['words']:
        raise Refused(
            f'a publication to {flow["remote"]} was left halfway ({" ".join(record["words"])}): finish it first',
            ['rerun it:', '  ' + (record.get('again') or ' '.join(record['words']))],
        )
    HALFWAY['record'] = record


def record_path(repo, remote):
    """The file of the publication of remote left halfway, in the repository's git folder."""
    common = git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir').stdout.strip()
    return os.path.join(common, 'publication-pending', hashlib.sha256(remote.encode()).hexdigest()[:16] + '.json')


def load_record(repo, remote):
    """The publication of remote left halfway, or None."""
    path = record_path(repo, remote)
    try:
        with open(path, encoding='utf-8') as handle:
            record = json.load(handle)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'{path}: cannot be read as JSON: {err}; it records a publication left halfway') from err
    if not isinstance(record, dict) or not isinstance(record.get('refs'), list) or not record.get('words'):
        raise Usage(f'{path}: not the record of a publication left halfway')
    return record


def save_record(repo, remote, record):
    """Writes the record of the publication of remote, whole or not at all."""
    path = record_path(repo, remote)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(dict(record, remote=remote), handle, indent=1, sort_keys=True)
    os.replace(temporary, path)


def drop_record(repo, remote):
    """The record removed: the publication is on the remote, or it goes by pull request."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(record_path(repo, remote))
    HALFWAY['record'] = None


def remote_objects(repo, remote, timeout):
    """Every branch and tag on the remote, by full ref name, each with the object it holds (a tag: the tag object),
    read with one ls-remote within timeout seconds."""
    found = {}
    for line in git_network(repo, timeout, 'ls-remote', '--heads', '--tags', remote).stdout.splitlines():
        sha, _, ref = line.partition('\t')
        if not ref.endswith('^{}'):
            found[ref] = sha
    return found


def as_before(record, heads, tags, objects):
    """The remote as it was before the publication of record: each of its branches at its old commit, its tags
    absent; so the same command computes the same publication again."""
    heads = dict(heads)
    tags, objects = dict(tags), dict(objects)
    for item in record['refs']:
        kind, _, name = item['ref'][len('refs/') :].partition('/')
        if kind == 'heads':
            heads[name] = item['old']
        else:
            tags.pop(name, None)
            objects.pop(name, None)
    return heads, tags, objects


def same_commit(repo, recorded, made, swap=None):
    """True when the recorded commit is in the repository with the tree and the parents of the commit made again;
    swap: the commits made again already matched, {made: recorded}, a parent of made read as its recorded commit (a
    close commit made onto the close commit of the branch above)."""
    if git(repo, 'cat-file', '-e', f'{recorded}^{{commit}}', ok=(0, 1, 128)).returncode:
        return False
    swap = swap or {}
    shape = [git(repo, 'rev-list', '--no-walk', '--parents', sha).stdout.split()[1:] for sha in (recorded, made)]
    return shape[0] == [swap.get(p, p) for p in shape[1]] and tree_of(repo, recorded) == tree_of(repo, made)


def matched(repo, flow, record, updates, tags):
    """The publication computed again against the record of the one left halfway: the same refs, each branch from the
    same commit to the same commit (a merge or close commit made again: the recorded one, same tree and parents, its
    parents made again read as their recorded commits, put in updates in its place), each tag on the same commit (one
    on a commit made again: on the recorded one, put in tags in its place). Returns the tags with their recorded
    objects; anything else is refused, nothing moved."""
    remote, refs = flow['remote'], {item['ref']: item for item in record['refs']}
    wanted = [f'refs/heads/{name}' for name, _old, _new, _how in updates] + [f'refs/tags/{name}' for name, _sha in tags]
    differ = [] if sorted(wanted) == sorted(refs) else [f'refs now: {" ".join(sorted(wanted)) or "none"}']
    swap = {}
    for i, (name, old, new, how) in enumerate(updates):
        item = refs.get(f'refs/heads/{name}')
        if item is None:
            continue
        if item['old'] != old or (item['new'] != swap.get(new, new) and not same_commit(repo, item['new'], new, swap)):
            differ.append(f'{name} {short(old)}..{short(new)} now, {short(item["old"])}..{short(item["new"])} recorded')
        else:
            swap[new] = item['new']
            updates[i] = (name, old, item['new'], how)
    for i, (name, sha) in enumerate(tags):
        item = refs.get(f'refs/tags/{name}')
        if item is not None and item['commit'] != swap.get(sha, sha):
            differ.append(f'tag {name} on {short(sha)} now, on {short(item["commit"])} recorded')
        elif item is not None:
            tags[i] = (name, item['commit'])  # a tag on a commit made again: on the recorded one
    if differ:
        raise Refused(
            f'the publication to {remote} left halfway ({" ".join(record["words"])}) is not what this command '
            'publishes now: nothing moved',
            [
                *differ,
                f'recorded: {" ".join(sorted(refs))}',
                'find out what changed; to give up on finishing it, remove its record:',
                f'  rm {shlex.quote(record_path(repo, remote))}',
            ],
        )
    return [(name, refs[f'refs/tags/{name}']['new']) for name, _sha in tags]


def push_alone(repo, timeout, remote, spec):
    """One ref pushed alone (never forced) and checked on the remote: the push's result, its return code 1 when the
    remote does not hold the ref as the spec says (a deletion: the ref absent)."""
    done = git_network(repo, timeout, 'push', '--porcelain', remote, spec, ok=(0, 1, 128), env=C_LOCALE)
    if done.returncode:
        return done
    obj, _, ref = spec.partition(':')
    if remote_objects(repo, remote, timeout).get(ref) != (obj or None):
        return subprocess.CompletedProcess(done.args, 1, done.stdout, f'{ref} is not as pushed on {remote}')
    return done


def push_specs(repo, timeout, remote, specs):
    """The refs of specs in one atomic push, never forced; when the remote takes no atomic push, one at a time, each
    checked on the remote before the next, stopping at the first that fails. The result of the atomic push, or of the
    last push alone."""
    done = git_network(repo, timeout, 'push', '--atomic', '--porcelain', remote, *specs, ok=(0, 1, 128), env=C_LOCALE)
    if not (done.returncode and NO_ATOMIC in done.stderr):
        return done
    print(f'no atomic push: {remote} does not take one; one ref at a time, each checked on {remote} before the next')
    for spec in specs:
        done = push_alone(repo, timeout, remote, spec)
        if done.returncode:
            return done
        print(f'pushed {spec.partition(":")[2]}: checked on {remote}')
    return done


def one_ref_at_a_time(repo, flow, record, made, dry, timeout, pushed, route, updates):
    """Pushes the refs of a record one at a time, in its order (the branches, then the tags), each checked on the
    remote before the next, never forced. A ref already on the remote at its new sha is skipped; a ref on the remote
    at a sha that is neither its old nor its new one stops it before anything moves. A branch refused as protected
    before any ref moved goes to route (--pull-request), the record removed. Once all are there: the record removed,
    then what follows a push (after_push). Returns what publish() returns."""
    remote = flow['remote']
    HALFWAY['atomic'] = False
    there = remote_objects(repo, remote, timeout)
    todo, other = [], []
    for item in record['refs']:
        now = there.get(item['ref'])
        if now == item['new']:
            print(f'skip {item["ref"]} {short(item["commit"])}: already on {remote}')
        elif now == item['old']:
            todo.append(item)
        else:
            other.append(
                f'{item["ref"]} is on {remote} at {short(now) if now else "nothing"}, not at '
                f'{short(item["old"]) if item["old"] else "nothing"} (before) or {short(item["new"])} (this '
                'publication)'
            )
    if other:
        raise Refused(
            f'a ref is on {remote} at another sha: stopped, nothing moved',
            [
                *other,
                'find out who moved it; to give up on finishing this publication, remove its record:',
                f'  rm {shlex.quote(record_path(repo, remote))}',
            ],
        )
    for done, item in enumerate(todo):
        if dry:
            print(f'would push {item["ref"]} {short(item["commit"])}')
            continue
        result = push_alone(repo, timeout, remote, f'{item["new"]}:{item["ref"]}')
        if result.returncode:
            found = protected(result.stdout, updates, flow['branches'], result.stderr) if route else {}
            if found and done == 0 and len(todo) == len(record['refs']):
                drop_record(repo, remote)
                return route(found)
            said = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
            raise Refused(
                f'{item["ref"]} {short(item["commit"])} is not on {remote}: the publication stopped after '
                f'{done} of {len(todo)} refs',
                ['  ' + line for line in said]
                + [
                    'rerun the same command to finish it; it skips what is on the remote already:',
                    '  ' + (record.get('again') or ' '.join(record['words'])),
                ],
            )
        print(f'pushed {item["ref"]} {short(item["commit"])}: checked on {remote}')
    if dry:
        return None
    drop_record(repo, remote)
    return after_push(repo, flow, made, timeout, pushed)


# ---------- Pull requests ----------


def side_name(args, branch, sha, tags):
    """The side branch of a protected branch: <command>-<branch>/<the first tag of sha, or its short id>."""
    names = sorted(name for name, at in tags if at == sha)
    return f'{args.command}-{branch}/{names[0] if names else short(sha)}'


def answers_path(repo, remote):
    """The file of the --down-program answers of the steps that went by pull request to remote, beside the record of
    a publication left halfway, in the repository's git folder."""
    return record_path(repo, remote)[: -len('.json')] + '.answers.json'


def load_answers(repo, remote):
    """The kept answers {side branch: {"branch", "commit", "answer"}}; empty when there are none."""
    path = answers_path(repo, remote)
    try:
        with open(path, encoding='utf-8') as handle:
            found = json.load(handle)
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'{path}: cannot be read as JSON: {err}; it keeps the answers of --down-program') from err
    if not isinstance(found, dict):
        raise Usage(f'{path}: not the answers of --down-program')
    return found


def save_answers(repo, remote, found):
    """Writes the kept answers whole, or removes the file when none is left."""
    path = answers_path(repo, remote)
    if not found:
        with contextlib.suppress(FileNotFoundError):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(found, handle, indent=1, sort_keys=True)
    os.replace(temporary, path)


def sides_path(repo, remote):
    """The file of the side branches this script pushed for pull requests to remote ({side: {"branch", "commit"}}),
    in the repository's git folder, beside (not in) the folder of the record of a publication left halfway."""
    common = git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir').stdout.strip()
    return os.path.join(common, 'publication-sides', hashlib.sha256(remote.encode()).hexdigest()[:16] + '.json')


def load_sides(repo, remote):
    """The side branches this script pushed and has not deleted yet; empty when there are none."""
    path = sides_path(repo, remote)
    try:
        with open(path, encoding='utf-8') as handle:
            found = json.load(handle)
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, ValueError) as err:
        raise Usage(f'{path}: cannot be read as JSON: {err}; it keeps the side branches of the pull requests') from err
    if not isinstance(found, dict):
        raise Usage(f'{path}: not the side branches of the pull requests')
    return found


def save_sides(repo, remote, found):
    """Writes the side branches whole, or removes the file when none is left."""
    path = sides_path(repo, remote)
    if not found:
        with contextlib.suppress(FileNotFoundError):
            os.remove(path)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + '.tmp'
    with open(temporary, 'w', encoding='utf-8') as handle:
        json.dump(found, handle, indent=1, sort_keys=True)
    os.replace(temporary, path)


def own_sides(args, flow):
    """The names of the side branches this script made for its pull requests: those of its record (save_sides) and
    those a pr step of the --log names for this repository."""
    names = set(load_sides(args.repo, flow['remote']))
    for entry in log_read(args.log) if getattr(args, 'log', None) else []:
        if entry.get('repo') == args.repo and entry.get('step') == 'pr' and isinstance(entry.get('branch'), str):
            names.add(entry['branch'])
    return names


def keep_answers(repo, remote, sides):
    """The --down-program answer (ANSWERS) of each step that goes by pull request ([(side, branch, sha)]) kept by its
    side branch, with the commit the side branch carries, so the rerun after the merge (another process too) makes its
    tags on the commit the branch took and asks the program nothing for that step."""
    found = load_answers(repo, remote)
    more = {
        side: {'branch': name, 'commit': sha, 'answer': ANSWERS[name]} for side, name, sha in sides if name in ANSWERS
    }
    if more:
        save_answers(repo, remote, dict(found, **more))


def kept_answers(args, flow, state, merged):
    """The steps of a way down its merged pull requests took ([(side, branch, sha)]) whose --down-program answer was
    kept (keep_answers) for that side branch and its commit, as [(branch, the commit the branch took, [(tag,
    message)])], decided before the way down: their tags made on that commit (the merge, the fast-forward or the
    squash commit), the program not asked again. Empty without --down-program."""
    if not getattr(args, 'down_program', None):
        return []
    found, decided = load_answers(args.repo, flow['remote']), []
    for side, branch, sha in merged:
        item = found.get(side)
        if not isinstance(item, dict) or item.get('branch') != branch or item.get('commit') != sha:
            continue
        answer = item.get('answer') or {}
        ANSWERS[branch] = answer
        tags = [(t['name'], t.get('message', t['name'])) for t in answer.get('tags') or []]
        decided.append((branch, state['heads'][branch], tags))
    return decided


def forget_answers(args, flow, merged):
    """The kept answers of the side branches of merged removed, once their publication is complete."""
    if args.dry_run or not getattr(args, 'down_program', None) or flow['local']:
        return
    found = load_answers(args.repo, flow['remote'])
    left = {side: item for side, item in found.items() if side not in {s for s, _b, _sha in merged}}
    if left != found:
        save_answers(args.repo, flow['remote'], left)


def route_of(args, flow, run, updates, tags):
    """The route of publish() to a protected branch: with --pull-request, open_pull_requests() for these updates and
    tags; without it, None (the refusal of today)."""
    if not args.pull_request:
        return None
    return lambda found: open_pull_requests(args, flow, run, updates, tags, found)


def open_pull_requests(args, flow, run, updates, tags, found):
    """--pull-request, a protected branch: nothing published; the commit each branch of found ({branch: reason}) was to
    take is pushed to its side branch (one plain push, never forced), and the program opens a pull request from it
    into the branch, through network() and its time limit. Nothing is tagged. Prints the pending lines; returns
    PENDING."""
    repo, remote = args.repo, flow['remote']
    tags = [(name, sha) for name, sha in tags if not is_descent(flow, name)]  # a side branch is named by its version
    sides = [(side_name(args, name, new, tags), name, new) for name, _old, new, _how in updates if name in found]
    for side, _name, _sha in sides:
        if not ref_ok(repo, f'refs/heads/{side}'):
            raise Usage(f'the side branch {side!r} is not a valid branch name')
    for _side, name, _sha in sides:
        print(f'protected: {remote}/{name} ({found[name]})')
    print('nothing published: the push is atomic; the protected branches go by pull request, nothing tagged')
    if not args.dry_run:
        specs = [f'{sha}:refs/heads/{side}' for side, _name, sha in sides]
        done = push_specs(repo, args.timeout, remote, specs)
        if done.returncode:
            said = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
            raise Refused(
                f'{remote} rejected the push of the side branches: nothing published', ['  ' + line for line in said]
            )
        kept = load_sides(repo, remote)
        save_sides(repo, remote, dict(kept, **{side: {'branch': name, 'commit': sha} for side, name, sha in sides}))
        keep_answers(repo, remote, sides)
    for side, _name, sha in sides:
        print(f'side branch {side} {short(sha)}' + (' (dry run: not pushed)' if args.dry_run else ''))
    for side, name, sha in sides:
        if args.dry_run:
            print(f'would open: pull request {side} -> {name}')
            continue
        title = f'{run}: {name} to {short(sha)}' + ''.join(f' {t}' for t, at in sorted(tags) if at == sha)
        try:
            done = network(
                [args.pull_request, repo, side, name, title], args.timeout, f'the pull-request program for {side}'
            )
        except Usage as err:
            raise Refused(
                f'{err}: the pull request {side} -> {name} is not open',
                [
                    f'the side branch {side} is on {remote}: open a pull request from it into {name}, then run '
                    'the same command again'
                ],
            ) from err
        if done.stdout.strip():
            print(done.stdout.rstrip(), file=sys.stderr)
        logged(args, 'pr', run, side, name, sha)
        print(f'opened: pull request {side} -> {name}')
    next_line(args, len(sides))
    for side, name, _sha in sides:
        print(f'pending: pull request {side} -> {name}')
    return PENDING


def next_line(args, number):
    """What the person (--who) does next while pull requests are open."""
    plural = number > 1
    print(
        f'next: {args.who} merges the pull request' + ('s' if plural else '') + '; the same command, run again, '
        'tags what was merged and deletes the side branch' + ('es' if plural else '')
    )


def pull_requests(args, flow, state, branches):
    """--pull-request: the side branches of this command into branches on the remote (<command>-<branch>/...), only
    those this script made (own_sides: a branch of that name it did not make, a work branch, is never one), judged
    against the branch tips: merged when the tip is the side branch's commit, or has its tree (a merge commit, a squash
    merge) and is not one of its ancestors; still open when the side branch holds the tip (the tip is one of its
    ancestors, even with the same tree, as a way down that changes no file makes; or it took it by a squash merge),
    refused otherwise. Returns None when there is none (or no --pull-request), PENDING after printing the open ones,
    or the merged ones [(side, branch, sha)]."""
    if not args.pull_request:
        return None
    repo, remote, heads = args.repo, flow['remote'], state['heads']
    mine = own_sides(args, flow)
    sides = sorted(
        (name, branch, sha)
        for name, sha in state['all'].items()
        for branch in branches
        if name.startswith(f'{args.command}-{branch}/') and name in mine
    )
    if not sides:
        return None
    for side, _branch, sha in sides:
        if has_commit(repo, sha):
            continue
        if args.dry_run:
            raise Usage(
                f'{remote}/{side} {short(sha)} is not in the repository and a dry run fetches nothing: run '
                f'git -C {shlex.quote(repo)} fetch {remote} {side} first'
            )
        git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', remote, f'refs/heads/{side}')
        if not has_commit(repo, sha):
            raise Usage(f'the fetch of {remote}/{side} did not bring {short(sha)} into the repository')
    merged, still = [], []
    for side, branch, sha in sides:
        tip = heads[branch]
        if tip == sha:
            merged.append((side, branch, sha))
        elif ancestor(repo, tip, sha):  # the tip is behind the side branch: nothing merged yet, whatever its tree
            still.append((side, branch, sha))
        elif tree_of(repo, tip) == tree_of(repo, sha):
            merged.append((side, branch, sha))
        elif took(repo, tip, sha):
            still.append((side, branch, sha))
        else:
            raise Refused(
                f'{remote}/{branch} ({short(tip)}) holds neither the side branch {side} ({short(sha)}) nor '
                f'its tree: the pull request merged another tree, or {branch} moved since; nothing tagged',
                [
                    f'see the pull request {side} -> {branch}; once it is settled, delete the side branch '
                    f'(git -C {shlex.quote(repo)} push {remote} --delete {side}) and publish again'
                ],
            )
    for side, branch, _sha in merged:
        print(f'merged: pull request {side} -> {branch} ({short(heads[branch])})')
    if still:
        print('nothing published: a pull request is still open, nothing tagged')
        next_line(args, len(still))
        for side, branch, _sha in still:
            print(f'pending: pull request {side} -> {branch}')
        return PENDING
    return merged


MADE_MERGE = re.compile(r"Merge branch '([^']+)' into (\S+)")


def ref_of_side(repo, flow, sha):
    """The --ref a side branch's commit sha was made for, and the branch it was published on: the commit itself and
    None, or, for a merge a way down or a close made (subject "Merge branch '<a>' into <b>", a and b branches of the
    chain), the --ref of the commit it merged and the topmost <a> of those merges."""
    chain, top = flow['branches'], None
    for _hop in chain:
        line = git(repo, 'log', '-1', '--format=%P%n%s', sha).stdout.split('\n', 1)
        parents, subject = line[0].split(), line[1].strip() if len(line) > 1 else ''
        found = MADE_MERGE.fullmatch(subject)
        if len(parents) != 2 or not found or found.group(1) not in chain or found.group(2) not in chain:
            break
        sha, top = parents[1], found.group(1)
    return sha, top


def level_of_side(args, flow, side, branch, top):
    """The branch an earlier run of this command published on, for its side branch side into branch: the run of the
    pr step of the log for that side branch (<command> <branch>), else top, the branch the merges of its commit came
    from (ref_of_side), else branch itself when it is above the first of the chain (the side branch of that branch's
    own commit), else this run's."""
    chain = flow['branches']
    found = [
        e.get('run')
        for e in (log_read(args.log) if args.log else [])
        if e.get('repo') == args.repo
        and e.get('step') == 'pr'
        and e.get('branch') == side
        and isinstance(e.get('run'), str)
        and e['run'].startswith(f'{args.command} ')
    ]
    level = found[-1].partition(' ')[2] if found else None
    if level in chain[1:]:
        return level
    if top in chain[1:]:
        return top
    return branch if branch in chain[1:] else None


def foreign_sides(args, flow, merged, sha, again):
    """--pull-request, run again with --ref sha: every merged side branch must have been made for sha (its commit holds
    sha, or took it by a squash merge: took). One of an earlier publication with another --ref is refused, nothing
    published: it names that side branch and the command that completes its publication (again(ref, level): the
    command for that ref, level the branch that publication was on, level_of_side, or None when it cannot be told);
    this run's --ref is published after it."""
    repo = args.repo
    other = [(side, branch, made) for side, branch, made in merged if not took(repo, sha, made)]
    if not other:
        return
    side, branch, made = other[0]
    ref, top = ref_of_side(repo, flow, made)
    lines = [
        f'complete that publication first, then run this command again: the same command with its --ref {short(ref)}:',
        '  ' + again(ref, level_of_side(args, flow, side, branch, top)),
    ]
    if args.tag:
        lines.append('  (with the --tag of that publication, if it was given any)')
    names = ', '.join(f'{s} -> {b} ({short(m)})' for s, b, m in other)
    raise Refused(
        f'the pull request {side} -> {branch} merged is of an earlier publication, not of --ref {short(sha)}'
        f': nothing published (side branches: {names})',
        lines,
    )


def again_words(args, close=True):
    """The options of this run that a command completing an earlier publication keeps: --pull-request and --who,
    --log and --order; for promote, --close and --close-program, so a production completed is closed too, unless
    close is False (that publication was not on the last branch, where --close is a usage error)."""
    words = ['--pull-request', args.pull_request] + (['--who', args.who] if args.who != WHO else [])
    words += (['--log', args.log] if args.log else []) + order_words(args)
    if close and getattr(args, 'close', False):
        words += ['--close'] + (['--close-program', args.close_program] if args.close_program else [])
    return words


def resume_tags(args, flow, state, branch, sha):
    """tags_of() for a publication whose pull requests were merged, on the commit the branch holds now: a tag of the
    flow's template for that version, on that commit on the remote already, is left out and not numbered again."""
    template = flow['tags'].get(branch)
    if not args.tag and template:
        version = version_at(args.repo, flow, sha)
        head = re.escape(template.replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
        there = sorted(
            name
            for name, at in state['tags'].items()
            if at == sha and re.fullmatch(head, name) and not is_descent(flow, name)
        )
        if there:
            return [], [(there[-1], sha)], {}, f'version {dotted(version)}'
    return tags_of(args, flow, state, branch, sha)


def delete_sides(args, flow, run, merged):
    """Deletes the side branches of the merged pull requests on the remote, one plain atomic push of deletions (never
    forced), and logs deleted for each; one it cannot delete is left to the closing check, which names it."""
    if not merged:
        return
    if args.dry_run:
        for side, _branch, _sha in merged:
            print(f'would delete: side branch {side}')
        return
    specs = [f':refs/heads/{side}' for side, _branch, _sha in merged]
    try:
        done = push_specs(args.repo, args.timeout, flow['remote'], specs)
    except (Refused, Usage) as err:
        print(f'attention: the side branches were not deleted: {err}', file=sys.stderr)
        return
    if done.returncode:
        print(
            f'attention: {flow["remote"]} kept the side branches: {(done.stderr or done.stdout).strip()}',
            file=sys.stderr,
        )
        return
    for side, branch, sha in merged:
        logged(args, 'deleted', run, side, branch, sha)
        print(f'deleted: side branch {side}')
    kept = load_sides(args.repo, flow['remote'])
    save_sides(args.repo, flow['remote'], {k: v for k, v in kept.items() if k not in {s for s, _b, _sha in merged}})


def local_tags(repo):
    """The names of the tags of the repository."""
    return set(git(repo, 'for-each-ref', '--format=%(refname:strip=2)', 'refs/tags').stdout.split())


def check_work_branch(repo, flow, name, tags):
    """fix --branch: a valid branch name, never a branch of the chain or a tag (of tags, or a name the flow's tag or
    descent templates make); a usage error otherwise."""
    if name.startswith('-') or not ref_ok(repo, f'refs/heads/{name}'):
        raise Usage(f'--branch {name!r}: not a branch name')
    if name in flow['branches']:
        raise Usage(f'--branch {name}: a branch of the flow, never deleted')
    if name in tags or is_descent(flow, name) or templated(flow, name):
        raise Usage(f'--branch {name}: a tag, not a work branch')


def delete_work(args, flow, run, target, sha):
    """fix --branch: the work branch of the fix deleted on the remote, by a plain push of its deletion (never forced),
    once target on the remote holds sha, the commit published; logs deleted. Returns the branch for the closing check
    to see gone, or [] (no --branch, a dry run, a flow with no remote, already gone, target not holding sha)."""
    if args.command != 'fix' or not args.branch:
        return []
    branch, remote = args.branch[0], flow['remote']
    if flow['local']:
        print(f'no remote: nothing to delete for the work branch {branch}')
        return []
    if args.dry_run:
        print(f'would delete: work branch {branch}')
        return []
    try:
        there = remote_objects(args.repo, remote, args.timeout)
    except (Refused, Usage) as err:
        attention(f'{remote} cannot be read: {branch} stays on the remote: {err}')
        return []
    if f'refs/heads/{branch}' not in there:
        print(f'already gone from the remote: {branch}')
        return []
    tip = there.get(f'refs/heads/{target}')
    if tip is None or not holds(args.repo, tip, sha):
        attention(f'{target} of the remote does not show {sha[:12]}: {branch} stays on the remote')
        return []
    try:
        done = push_alone(args.repo, args.timeout, remote, f':refs/heads/{branch}')
    except (Refused, Usage) as err:
        attention(f'the work branch {branch} was not deleted: {err}')
        return [branch]
    if done.returncode:
        said = (done.stderr or done.stdout).strip().splitlines()
        attention(f'{remote} kept the work branch {branch}' + (f': {said[-1]}' if said else ''))
        return [branch]
    logged(args, 'deleted', run, branch, target, sha)
    print(f'deleted: work branch {branch}')
    return [branch]


def complete(
    args,
    flow,
    state,
    run,
    merged,
    updates,
    tags,
    extra,
    steps_of,
    conflict,
    order,
    closes_left=(),
    squashed=(),
    work=None,
    rebuild=None,
):
    """The end of a publication whose pull requests were all merged: the rest of it (the updates, the branches no pull
    request took, and the tags, on the commits the branches hold now) in one atomic push; then the side branches
    deleted, the closing check (the side branches gone among it) and the order spent. extra: (present, reuse) of the
    tags; steps_of(updates, tags) logs the push. A branch refused again as protected goes by pull request too.
    closes_left: the closes of --close stopped by a conflict, left to a person: their lines printed, exit 1, the order
    unspent. squashed: the branches no fast-forward can reach, sent to a pull request at once (publish). work: the
    target and the commit of a fix, whose work branch (fix --branch) is deleted then (delete_work). rebuild (a fix's
    resume): the rule of fix_route, a protected branch of the way down below the target that no pull request took held
    and the rest published in one new atomic push, rebuild(held, updates) giving its updates and tags (fix_held); the
    target its pull request took is logged pushed at its tip first, so down finds the fix whose way down is held."""
    heads, (present, reuse) = state['heads'], extra
    held_down_now, taken = {}, [branch for _side, branch, _sha in merged]
    route = route_of(args, flow, run, updates, tags + present)
    if rebuild and work:
        route = fix_route(args, flow, run, work[0], updates, tags + present, held_down_now, taken)
    status = publish(
        args.repo,
        flow,
        updates,
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: steps_of(updates, tags + present),
        present=present,
        reuse=reuse,
        route=route,
        squashed=squashed,
    )
    if status == HELD:
        target = work[0]
        took_it = [(target, heads[target], heads[target], 'merged')] if target in taken else []

        def logs(done, tagged):
            steps_of(took_it + done, tagged)

        conflict = None
    while status == HELD:
        built = rebuild(held_down_now, updates)
        status, updates, tags, present = held_publish(args, flow, run, target, held_down_now, built, logs, taken)
    if status == PENDING:
        return 0
    for line in conflict_lines(args, flow, conflict) if conflict else []:
        print(line)
    for line in close_conflict_lines(args, flow, closes_left) if closes_left else []:
        print(line)
    hold = getattr(args, 'hold_down', False) or bool(held_down_now)
    for line in held_lines(args, flow, heads, updates, held_down_now) if hold else []:
        print(line)
    delete_sides(args, flow, run, merged)
    forget_answers(args, flow, merged)
    gone = delete_work(args, flow, run, *work) if work else []
    print(summary(flow, updates, tags, args.dry_run))
    held = [(branch, heads[branch], heads[branch], '') for _side, branch, _sha in merged]
    done = conflict is None and not hold
    pr = [side for side, _branch, _sha in merged]
    code = closing(args, flow, updates + held, tags + present, done, pr=pr, gone=gone)
    if closes_left:
        return max(code, 1)
    return order_spend(args, order, code, order_by(args, updates + held, tags) if done else [])


def summary(flow, updates, tags, dry):
    """The last line."""
    what = (
        f'{len(updates)} branch'
        + ('' if len(updates) == 1 else 'es')
        + f' and {len(tags)} tag'
        + ('' if len(tags) == 1 else 's')
    )
    remote, atomic = flow['remote'], HALFWAY.get('atomic', True)
    if dry and not atomic:
        return f'dry run: would finish publishing {what} to {remote}, one ref at a time; nothing published'
    if dry:
        return f'dry run: would publish {what} to {remote} in one atomic push; nothing published'
    if not atomic:
        return f'published: {what} to {remote}, one ref at a time ({remote} takes no atomic push)'
    return f'published: {what} to {remote} in one atomic push'


def steps(args, run, branch, updates, tags, chain=None):
    """Logs the steps of a push the remote took: pushed for each branch updated, its branch what it came from (branch,
    or with chain the branch above it in the chain for a way down), then tagged for each tag."""
    for name, _old, new, _how in updates:
        source = branch
        if chain and (branch is None or name != updates[0][0]):
            source = chain[chain.index(name) + 1]
        logged(args, 'pushed', run, source, name, new)
    for name, sha in tags:
        logged(args, 'tagged', run, branch or '', name, sha)


def no_pending(repo, flow, heads, args, what, joined=None):
    """Refused while a way down is pending (joined: pending())."""
    left = pending(repo, flow, heads, joined)
    if left:
        raise Refused(
            f'{what} while a way down is pending: ' + '; '.join(left),
            ['bring it down first:', '  ' + command(args, 'down')],
        )


def conflict_lines(args, flow, conflict):
    """What to do about a way down stopped by a conflict."""
    remote, name, tip = flow['remote'], conflict['branch'], conflict['tip']
    return [
        f'pending: {name} cannot take {conflict["from"]} ({short(conflict["sha"])}) without a person: conflict in '
        + ', '.join(conflict['paths']),
        'next: resolve the merge in a worktree of your choice, then prove it and bring it down:',
        f'  git -C {shlex.quote(args.repo)} worktree add --detach <path> {tip}',
        f'  git -C <path> merge {conflict["sha"]}  # resolve, then commit',
        '  ' + command(args, 'prove', '--commit', '<merge>', '--base', tip, plan=True).replace("'<merge>'", '<merge>'),
        '  ' + command(args, 'down', '--into', name, '--ref', '<merge>', plan=True).replace("'<merge>'", '<merge>'),
        f'  (the plan: any planned proof of {remote}/{name}; --plan is needed only with --ref)',
    ]


def run_promote(args, flow):
    """Moves --to to the tip of the branch below it, a fast-forward, with its tag."""
    repo, chain = args.repo, flow['branches']
    target = args.to
    if target not in chain[1:]:
        raise Usage(f'--to {target}: not a branch of the chain above the first ({", ".join(chain[1:])})')
    if args.close and target != chain[-1]:
        raise Usage(f'--close goes with --to {chain[-1]}, the last branch of the chain: the close follows a production')
    source = chain[chain.index(target) - 1]
    run = f'promote {target}'
    order = order_take(args, 'promote', target)
    sha = fetch_from(args) if args.from_path else None
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    merged = pull_requests(args, flow, state, chain[: chain.index(target) + 1])
    if merged == PENDING:
        return 0
    if merged:
        return promote_resume(args, flow, state, run, source, target, merged, order, sha)
    left = unfinished(args, flow, run, target)
    if left:
        return finish(args, flow, state, run, left, True, order)
    if args.ref is not None:
        return promote_ref(args, flow, state, run, source, target, sha or resolve(repo, args.ref, '--ref'), order)
    new, old = heads[source], heads[target]
    if new == old and args.close:
        close_only(args, flow, heads, new, target)
        return closed_publish(args, flow, run, source, heads, [], ([], [], {}), [], new, order, None)
    no_pending(repo, flow, heads, args, f'no promotion to {target}')
    if new == old and getattr(args, 'follow_local', False) and not flow['local']:
        return caught_up(args, flow, state, [source, target], new)
    if new == old:
        raise Refused(f'nothing to promote: {target} already holds {source} ({short(new)})')
    squashed = squash_only(
        args,
        flow,
        target,
        old,
        new,
        f'{target} is not an ancestor of {source}',
        f'bring {target} down into {source} first: ' + command(args, 'down'),
    )
    tags, present, reuse, what = tags_of(args, flow, state, target, new)
    require_proof(repo, flow, args, new, proof_base(repo, old, new, squashed))
    logged(args, 'tested', run, source, target, new)
    print(f'promote {target}: {source} {short(new)}, {what}')
    updates = [(target, old, new, f'fast-forward to {source}')]
    return closed_publish(args, flow, run, source, heads, updates, (tags, present, reuse), squashed, new, order, None)


def caught_up(args, flow, state, names, sha):
    """promote --follow-local with nothing to push, the remote holding the promotion already: the local branches names
    and the tags the remote holds on sha follow the remote (follow_local), nothing pushed; exit 0."""
    remote = flow['remote']
    print(f'nothing to push: {remote} holds the promotion already ({short(sha)}); the local refs follow it')
    tags = sorted((name, at) for name, at in state['tags'].items() if at == sha)
    follow_local(args, flow, [(name, sha, state['heads'][name], '') for name in names], tags)
    return 0


def closed_publish(args, flow, run, source, heads, updates, tagging, squashed, final, order, checked, down=True):
    """The end of a promotion (down False: the closing check leaves the ways down out, promote_ref of a version commit
    on a candidate the branch below went past, without --close): its updates and its tags (tagging: the tags to push,
    those the remote holds, the local
    objects reused) published in one atomic push, with --close the close of every branch below the last (close_moves)
    in the same push; then the summary, the closing check (of checked, the branches to check, or of the updates) and
    the order spent. A branch whose close conflicts is left as it is, the rest published all the same: its pending
    lines and the commands for a person printed, exit 1, the order unspent; a close with nothing to do after a
    publication with nothing to do is already closed, exit 0. Without --close, the publication as before."""
    repo = args.repo
    tags, present, reuse = tagging
    after = dict(heads, **{name: new for name, _old, new, _how in updates})
    with Quarantine(repo, args.dry_run) as env:
        closes, conflicts = close_moves(args, flow, heads, after, final, env) if args.close else ([], [])
        every = updates + closes
        if args.close and not every and not tags:
            if conflicts:
                for line in close_conflict_lines(args, flow, conflicts):
                    print(line)
                print(
                    f'nothing published: nothing left to publish but the close of {flow["remote"]}/'
                    + f', {flow["remote"]}/'.join(c['branch'] for c in conflicts)
                    + ', which waits for a person'
                )
                return 1
            print(f'already closed: every branch below {flow["branches"][-1]} holds {short(final)}')
            return 0
        status = publish(
            repo,
            flow,
            every,
            tags,
            args.dry_run,
            args.timeout,
            pushed=lambda: close_steps(
                args, flow, run, source, every[: len(updates)], tags + present, every[len(updates) :]
            ),
            present=present,
            reuse=reuse,
            route=route_of(args, flow, run, every, tags + present),
            squashed=squashed,
        )
    updates, closes = every[: len(updates)], every[len(updates) :]  # a resume's recorded commits (matched)
    if status == PENDING:
        return 0
    for line in close_conflict_lines(args, flow, conflicts) if conflicts else []:
        print(line)
    print(summary(flow, every, tags, args.dry_run))
    code = closing(args, flow, (updates if checked is None else checked) + closes, tags + present, down)
    if conflicts:
        return max(code, 1)
    return order_spend(args, order, code, order_by(args, every, tags))


# ---------- The close (--close) ----------


def close_moves(args, flow, before, after, final, env):
    """--close, after a publication on the last branch of the chain: final, the commit the last branch holds; before,
    the tips before the publication; after, the tips once its updates are made. Every branch below closes, from the
    top, onto the new tip of the branch right above it (onto): the branch right under the last onto final, the next
    one onto that branch's new tip (its close commit, or final when it fast-forwarded), and so on; a branch whose
    branch above was left to a person by a conflict closes onto final. Nothing when it holds onto already (close: <b>
    holds <last> already); a fast-forward to onto when its tip is an ancestor of onto and, below the branch right
    under the last, of the branch above as it was before the publication; otherwise a close commit whose parents are
    its tip and onto: its tree printed by --close-program, run as <program> <repo> <tip> <final> before anything
    moves, or with no program the merge of onto a way down makes (merge(), the drivers of --merge-config applied); a
    merge that conflicts leaves that branch as it is and the close goes on below it. A branch below the one right
    under the last whose tip is an ancestor of final but not of the branch above as it was before: a join holds its
    commits without their code (a merge that took the tip as a parent and kept another tree), so it gets the close
    commit, its tree the program's, or with no program the tip's. Returns the updates (branch, old, new, how) and the
    conflicts, from the top, each {branch, tip, from, sha, paths}."""
    repo, chain = args.repo, flow['branches']
    last, updates, conflicts = chain[-1], [], []
    onto = final
    for i in range(len(chain) - 2, -1, -1):
        name = chain[i]
        tip = after[name]
        right_under = i == len(chain) - 2
        if held_down(repo, flow, onto, tip, env):
            print(f'close: {name} holds {last} already ({short(tip)})')
            onto = tip
            continue
        under_before = right_under or ancestor(repo, tip, before[chain[i + 1]], env)
        if ancestor(repo, tip, onto, env) and under_before:
            updates.append((name, tip, onto, f'fast-forward to {last}'))
            continue
        joined = not under_before and ancestor(repo, tip, final, env)
        message = f"Merge branch '{last}' into {name}"
        if args.close_program or joined:
            tree = close_tree(args, name, tip, final, env) if args.close_program else tree_of(repo, tip, env)
            new = git(repo, 'commit-tree', tree, '-p', tip, '-p', onto, '-m', message, env=env).stdout.strip()
            how = f'close of {last}: a join holds its commits without their code' if joined else f'close of {last}'
            updates.append((name, tip, new, how))
            onto = new
            continue
        new, paths = merge(repo, tip, onto, message, env)
        if new is None:
            conflicts.append({'branch': name, 'tip': tip, 'from': last, 'sha': onto, 'paths': paths})
            onto = final
            continue
        updates.append((name, tip, new, f'merge of {last}'))
        onto = new
    return updates, conflicts


ANY_EXIT = range(-255, 256)


def close_tree(args, name, tip, final, env):
    """The tree of the close commit of name, printed by --close-program, run as <program> <repo> <tip> <final> within
    --timeout (env: the objects of a dry run's Quarantine). A program that fails (what it needs is missing) or prints
    no tree of the repository is refused, its output shown: nothing has moved."""
    program = args.close_program
    done = network(
        [program, args.repo, tip, final], args.timeout, f'the close program for {name}', env=env, ok=ANY_EXIT
    )
    said = ['  ' + line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    if done.returncode:
        raise Refused(
            f'the close program {program} did not close {name} (exit {done.returncode}): nothing published',
            said + ['give it what it needs, then run the same command again'],
        )
    tree = done.stdout.strip()
    kind = (
        git(args.repo, 'cat-file', '-t', tree, env=env, ok=(0, 1, 128)).stdout.strip()
        if re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', tree)
        else ''
    )
    if kind != 'tree':
        raise Refused(
            f'the close program {program} printed no tree of the repository for {name}: nothing published',
            said or ['  (it printed nothing)'],
        )
    if done.stderr.strip():
        print(done.stderr.rstrip(), file=sys.stderr)
    return tree


def close_steps(args, flow, run, source, updates, tags, closes):
    """Logs a promotion's push: its steps (steps()), then close for each branch the close moved, from the last
    branch."""
    steps(args, run, source, updates, tags)
    for name, _old, new, _how in closes:
        logged(args, 'close', run, flow['branches'][-1], name, new)


def close_conflict_lines(args, flow, conflicts):
    """What to do about the closes stopped by a conflict, the rest published: a pending line for each branch left as
    it is; then, for the highest of them, the merge to resolve, prove and bring down with down --into (the --log, the
    --order and the --merge-config of the run kept); the ones below it, by down again once it is down."""
    extra = (['--log', args.log] if args.log else []) + order_words(args)
    lines = [
        f'pending: {c["branch"]} cannot take {c["from"]} ({short(c["sha"])}) without a person: conflict in '
        + ', '.join(c['paths'])
        for c in conflicts
    ]
    name, tip, final = conflicts[0]['branch'], conflicts[0]['tip'], conflicts[0]['sha']
    lines += [
        f'next: the close of {name} waits for a person: resolve the merge in a worktree of your choice, prove it and '
        'bring it down:',
        f'  git -C {shlex.quote(args.repo)} worktree add --detach <path> {tip}',
        f'  git -C <path> merge {final}  # resolve, then commit',
        '  ' + command(args, 'prove', '--commit', '<merge>', '--base', tip, plan=True).replace("'<merge>'", '<merge>'),
        '  '
        + command(args, 'down', '--into', name, '--ref', '<merge>', *extra, plan=True).replace("'<merge>'", '<merge>'),
    ]
    if len(conflicts) > 1:
        lines.append(
            '  then ' + ', '.join(c['branch'] for c in conflicts[1:]) + ': run down again once '
            f'{name} is down; it brings each down or names its conflict'
        )
    return lines


def close_pending(repo, flow, after, final):
    """The ways down a close leaves: a branch below the last that holds commits beyond final which the branch below it
    lacks (every branch takes final, not what the one above it holds of its own)."""
    chain, found = flow['branches'], []
    for i in range(len(chain) - 2, 0, -1):
        upper, lower = chain[i], chain[i - 1]
        if not held_down(repo, flow, after[upper], final) and not held_down(repo, flow, after[upper], after[lower]):
            found.append(f'{upper} holds {commits(count(repo, after[lower], after[upper]))} {lower} lacks')
    return found


def close_only(args, flow, heads, final, target):
    """--close, the last branch at final already (published, its close left or stopped): only the ways down the
    close leaves count as pending (close_pending), refused like any other; the rest the close takes."""
    left = close_pending(args.repo, flow, heads, final)
    if left:
        raise Refused(
            f'no promotion to {target} while a way down is pending: ' + '; '.join(left),
            ['bring it down first:', '  ' + command(args, 'down')],
        )


RELEASE = 'chore(release):'


def squash_only(args, flow, branch, old, new, reason, instead):
    """old, the remote tip of branch, must be an ancestor of new, or the move would need a forced push: refused. With
    --pull-request, a tip that new took by a squash merge (took) is no refusal: the branch goes by pull request,
    [branch] returned; otherwise []."""
    if ancestor(args.repo, old, new):
        return []
    if args.pull_request and took(args.repo, old, new):
        return [branch]
    raise forced(args, flow, branch, old, new, reason, instead)


def proof_base(repo, old, new, squashed):
    """The base a proof of new is recorded against: old, the tip it is published over; for a target that took its
    last commits by a squash merge (squashed), not an ancestor of new, their merge base."""
    if not squashed:
        return old
    return git(repo, 'merge-base', old, new).stdout.strip()


def promote_resume(args, flow, state, run, source, target, merged, order, sha):
    """promote, its pull requests merged (of --to, or of a branch below it its way down or its close moved): --to
    keeps the commit its pull request merged, and the tags go on it (with --ref, the branch below takes the version
    commit too, unless its own pull request took it; a side branch of an earlier publication with another --ref is
    refused, foreign_sides); a --to no pull request took moves as a promotion does, to the tip of the branch below
    (with --ref, to the version commit), its proof asked. A branch below that a pull request took keeps the commit it
    merged, which holds what it was to take. A pull request merged by a merge commit (or a
    squash merge), a tip that is not the side branch's commit, may leave the branches below without that tip: its way
    down (way_down: nothing where a branch holds it, a fast-forward where it can) goes in the same push, or with
    --close the close brings the tip down; then complete(), a close that conflicts left to a person (exit 1)."""
    repo, chain, heads = args.repo, flow['branches'], state['heads']
    held = {branch for _side, branch, _sha in merged}
    updates, squashed = [], []
    if args.ref is not None:
        sha = sha or resolve(repo, args.ref, '--ref')
        foreign_sides(
            args,
            flow,
            merged,
            sha,
            lambda ref, level: command(
                args,
                'promote',
                '--to',
                level or target,
                '--ref',
                ref,
                *again_words(args, close=(level or target) == chain[-1]),
                plan=True,
            ),
        )
        past = past_candidate(repo, flow, target, heads[source], sha) is not None  # went_past
        for name, how in ((source, f'version commit on {source}'), (target, f'fast-forward to {source}')):
            if name in held or heads[name] == sha or (past and name == source):
                continue
            if not ancestor(repo, heads[name], sha):
                raise forced(
                    args,
                    flow,
                    name,
                    heads[name],
                    sha,
                    f'{name} is not an ancestor of --ref {short(sha)}',
                    f'see what moved {name}, then publish again',
                )
            updates.append((name, heads[name], sha, how))
        if updates:
            require_proof(repo, flow, args, sha, None, hint=f'{sha}^')
    elif target not in held:
        sha, old = heads[source], heads[target]
        if sha != old:
            squashed = squash_only(
                args,
                flow,
                target,
                old,
                sha,
                f'{target} is not an ancestor of {source}',
                f'bring {target} down into {source} first: ' + command(args, 'down'),
            )
            require_proof(repo, flow, args, sha, proof_base(repo, old, sha, squashed))
            logged(args, 'tested', run, source, target, sha)
            updates.append((target, old, sha, f'fast-forward to {source}'))
    top = heads[target] if target in held else sha
    tags, present, reuse, what = resume_tags(args, flow, state, target, top)
    print(f'promote {target}: {short(top)}, {what}, its pull request merged')
    with Quarantine(repo, args.dry_run) as env:
        after = dict(heads, **{name: new for name, _old, new, _how in updates})
        down, conflict, closes, conflicts = [], None, [], []
        if args.close:
            closes, conflicts = close_moves(args, flow, heads, after, top, env)
        elif any(heads[branch] != made for _side, branch, made in merged):
            down, conflict = way_down(args, flow, after, chain.index(target), None, env)
        updates, closes = fold(updates, closes)
        updates, down = fold(updates, down)

        def logged_push(_done, tagged):
            """The steps of the push: the version commit's branches and the tags, the way down, the closes."""
            close_steps(args, flow, run, source, updates, tagged, closes)
            steps(args, run, None, down, [], chain)

        return complete(
            args,
            flow,
            state,
            run,
            merged,
            updates + down + closes,
            tags,
            (present, reuse),
            logged_push,
            conflict,
            order,
            conflicts,
            squashed,
        )


def fold(updates, more):
    """updates with the moves of more on the same branches folded in (the old value of updates, the new value and the
    how of more), and the moves of more on other branches: one move per branch in a push."""
    news = {name: (new, how) for name, _old, new, how in more}
    names = {name for name, _old, _new, _how in updates}
    return (
        [(name, old, *news[name]) if name in news else (name, old, new, how) for name, old, new, how in updates],
        [move for move in more if move[0] not in names],
    )


def fetch_from(args):
    """--from: the commit --ref names in that path, fetched into <repo> through git_network() (a local fetch, within
    --timeout) unless <repo> holds it already; its id. A dry run fetches nothing: the commit must be in <repo>."""
    path, repo = args.from_path, args.repo
    found = git(path, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}', ok=(0, 1, 128))
    if found.returncode:
        raise Usage(f'--ref {args.ref}: no such commit in --from {path}')
    sha = found.stdout.strip()
    if has_commit(repo, sha):
        return sha
    if args.dry_run:
        raise Usage(
            f'--ref {short(sha)} of --from {path} is not in the repository and a dry run fetches nothing: '
            f'run git -C {shlex.quote(repo)} fetch {shlex.quote(path)} {sha} first'
        )
    git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', path, sha)
    if not has_commit(repo, sha):
        raise Usage(f'--from {path}: the fetch did not bring {short(sha)} into the repository')
    print(f'fetched {short(sha)} from {path}')
    return sha


def join_of(args, flow, target, tip, old, sha):
    """promote --to the last branch --ref: the join sha is built on, or None. A join is the only parent of sha, with
    exactly two parents, old (the remote tip of target) and tip (the remote tip of the branch below, the candidate), in
    any order, and the tree of tip: the first production of a target that holds commits the candidate lacks."""
    repo = args.repo
    if target != flow['branches'][-1] or old == tip:
        return None
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    if len(parents) != 1:
        return None
    join = parents[0]
    two = git(repo, 'rev-list', '--parents', '-n', '1', join).stdout.split()[1:]
    if sorted(two) != sorted([old, tip]) or tree_of(repo, join) != tree_of(repo, tip):
        return None
    return join


def built_on(args, flow, source, target, tip, old, sha, join=None):
    """promote --ref: sha must be one commit on tip, the remote tip of source, its only parent, or on join (join_of),
    when target holds commits source lacks; otherwise refused, with why and the commands that build it again (never a
    forced push)."""
    repo, remote = args.repo, flow['remote']
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    if parents == [tip]:
        return
    if join is not None:
        if ancestor(repo, old, tip):
            raise Refused(
                f'--ref {short(sha)} is built on a join of {remote}/{target} ({short(old)}) and {remote}/{source} '
                f'({short(tip)}): a join is only for a {target} that holds commits {source} lacks',
                [f'build the version commit on {remote}/{source} ({short(tip)}) itself, prove it and promote it'],
            )
        return
    again = [
        f'build the version commit again on {remote}/{source} ({short(tip)}), prove it and promote it:',
        f'  git -C {shlex.quote(repo)} worktree add --detach <path> {tip}',
        f'  git -C <path> cherry-pick {sha}  # or make the version commit there again',
        '  ' + command(args, 'prove', '--commit', '<new>', '--base', old, plan=True).replace("'<new>'", '<new>'),
        '  ' + command(args, 'promote', '--to', target, '--ref', '<new>', plan=True).replace("'<new>'", '<new>'),
    ]
    if not ancestor(repo, tip, sha):
        raise Refused(
            f'--ref {short(sha)} is not built on {remote}/{source} ({short(tip)}): publishing it would drop '
            f'the {commits(count(repo, sha, tip))} of {source} it lacks, and this script never forces a push',
            again,
        )
    said = ', '.join(short(p) for p in parents) or 'none'
    raise Refused(
        f'--ref {short(sha)} is not one commit on {remote}/{source} ({short(tip)}): its parents are {said}', again
    )


def past_candidate(repo, flow, target, tip, sha):
    """promote --to the last branch --ref: the candidate the branch below went past that sha publishes, or None: sha
    itself, a commit of the history of tip (the remote tip of the branch below) other than tip; or the only parent of
    sha, a commit of that history other than tip, when sha is a version commit made on that candidate (its subject
    chore(release): ..., judged in full by promote_ref as on any version commit); any other commit on it: None."""
    if target != flow['branches'][-1] or sha == tip:
        return None
    if ancestor(repo, sha, tip):
        return sha
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    subject = git(repo, 'log', '-1', '--format=%s', sha).stdout.strip()
    if len(parents) == 1 and parents[0] != tip and subject.startswith(RELEASE) and ancestor(repo, parents[0], tip):
        return parents[0]
    return None


def went_past(args, flow, source, target, tip, old, sha):
    """promote --to the last branch --ref: the candidate (past_candidate) when sha publishes a candidate the branch
    below went past and holds old (the remote tip of target); else None."""
    repo = args.repo
    candidate = past_candidate(repo, flow, target, tip, sha)
    return candidate if candidate and ancestor(repo, old, sha) else None


def promote_ref(args, flow, state, run, source, target, sha, order):
    """promote --ref: the branch below --to and --to move together to the version commit sha, with the tags, in one
    atomic push; a branch or a tag the remote holds at its value already is left out, so a run resumes by the state
    of the remote. A candidate the branch below went past (went_past, --to the last branch), sha itself (any commit,
    its subject not read) or a version commit on it (its subject judged as above): only --to moves to sha, with its
    tags; the branch below keeps the commits after the candidate (kept: ...). A version commit on it, without --close:
    the closing check judges the branch below holding the candidate and leaves the way down of that commit out,
    pending (way down left: ...)."""
    repo, remote, heads = args.repo, flow['remote'], state['heads']
    tip, old = heads[source], heads[target]
    join = join_of(args, flow, target, tip, old, sha) if tip != sha else None
    past = None if join else went_past(args, flow, source, target, tip, old, sha)
    above = past is not None and past != sha  # a version commit on the candidate, not in the history below
    if args.close and old == sha == tip:
        close_only(args, flow, heads, sha, target)
    else:
        no_pending(repo, flow, heads, args, f'no promotion to {target}', target if join else None)
    if tip != sha and not past:
        built_on(args, flow, source, target, tip, old, sha, join)
    squashed = (
        []
        if old == sha
        else squash_only(
            args,
            flow,
            target,
            old,
            sha,
            f'{target} is not an ancestor of --ref {short(sha)}',
            f'bring {target} down into {source} first: ' + command(args, 'down'),
        )
    )
    there = []
    if old == sha and not args.tag and flow['tags'].get(target):
        version = version_at(repo, flow, sha)
        head = re.escape(flow['tags'][target].replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
        there = sorted(
            name
            for name, at in state['tags'].items()
            if at == sha and re.fullmatch(head, name) and not is_descent(flow, name)
        )
    if there:
        tags, present, reuse, what = [], [(there[-1], sha)], {}, f'version {dotted(version)}'
    else:
        tags, present, reuse, what = tags_of(args, flow, state, target, sha)
    names = sorted(name for name, _sha in tags + present)
    subject = git(repo, 'log', '-1', '--format=%s', sha).stdout.strip()
    words = subject[len(RELEASE) :].split() if subject.startswith(RELEASE) else None
    if (not past or above) and (words is None or sorted(words) != names):
        raise Refused(
            f'--ref {short(sha)} is not the version commit of this publication: its subject is '
            f'{subject!r}, not {" ".join([RELEASE, *names])!r}',
            ['give the version commit of these tags, or the tags of that commit'],
        )
    moves = [(source, f'version commit on {source}'), (target, f'fast-forward to {source}')]
    if past:
        moves = [(target, f'fast-forward to {short(sha)} of {source}')]
    updates = [(name, heads[name], sha, how) for name, how in moves if heads[name] != sha]
    if not updates and not tags and not args.close and getattr(args, 'follow_local', False) and not flow['local']:
        return caught_up(args, flow, state, [name for name, _how in moves], sha)
    if not updates and not tags and not args.close:
        if past:
            raise Refused(f'nothing to promote: {target} is at {short(sha)} on {remote}, with its tags')
        raise Refused(f'nothing to promote: {source} and {target} are at {short(sha)} on {remote}, with its tags')
    require_proof(
        repo,
        flow,
        args,
        sha,
        proof_base(repo, old, sha, squashed) if old != sha else None,
        hint=tip if tip != sha else f'{sha}^',
    )
    if updates or tags:
        logged(args, 'tested', run, source, target, sha)
        if join:
            print(
                f'join: {target} {short(old)} joined to {source} {short(tip)} (a first production: {target} holds '
                'commits never homologated)'
            )
        if above:
            print(f'promote {target}: {short(sha)} on {short(past)} in the history of {source} {short(tip)}, {what}')
        elif past:
            print(f'promote {target}: {short(sha)} in the history of {source} {short(tip)}, {what}')
        if past:
            print(f'kept: {source} holds {commits(count(repo, past, tip))} after {past[:12]}: they stay out')
        if above and not args.close:
            print(
                f'way down left: {target} holds {commits(count(repo, tip, sha))} {source} lacks: '
                + command(args, 'down')
            )
        else:
            print(f'promote {target}: {short(sha)} on {source} {short(tip)}, {what}')
    for name, _how in moves:
        if heads[name] == sha:
            print(f'branch {name} {short(sha)} (already on {remote})')
    return closed_publish(
        args,
        flow,
        run,
        source,
        heads,
        updates,
        (tags, present, reuse),
        squashed,
        sha,
        order,
        [(source, past, past, '') if above else (source, sha, sha, ''), (target, sha, sha, '')],
        down=not above or args.close,
    )


def tags_of(args, flow, state, branch, sha):
    """The tags of a publication of sha on branch: with --tag, the caller's, checked (caller_tags), and no version
    read; otherwise the template's of branch for the version of the changelog at sha. Returns the tags to push, those
    the remote holds already, the local tag objects reused, and the words of the publication's line (its version, or
    its tags)."""
    if args.tag:
        push, present, reuse = caller_tags(args.repo, flow, state, args.tag, sha)
        return push, present, reuse, 'tags ' + ' '.join(args.tag)
    version = version_at(args.repo, flow, sha)
    tag = next_tag(flow, state['tags'], branch, version)
    return ([(tag, sha)] if tag else []), [], {}, f'version {dotted(version)}'


def run_fix(args, flow):
    """Moves --on to --ref with its tag and brings it down the chain, in one atomic push."""
    repo, chain = args.repo, flow['branches']
    level = args.on
    if level not in chain[1:]:
        raise Usage(
            f'--on {level}: not a branch of the chain above the first ({", ".join(chain[1:])}); '
            f'work on {chain[0]} is not a fix'
        )
    run = f'fix {level}'
    if args.from_path:
        sha = fetch_from(args)
    else:
        found = git(repo, 'rev-parse', '--verify', '--quiet', f'{args.ref}^{{commit}}', ok=(0, 1, 128))
        sha = found.stdout.strip() if found.returncode == 0 else None
    if sha is None and not args.log:
        resolve(repo, args.ref, '--ref')
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    if args.branch:
        check_work_branch(repo, flow, args.branch[0], state['tags'])
    # side branches of an earlier run: a branch below that merged one by a merge commit holds --ref, which is not
    # another branch's work; that run checked it, and pull_requests() judges them
    sides = args.pull_request and any(
        name.startswith(f'fix-{b}/') for name in state['all'] for b in chain[: chain.index(level) + 1]
    )
    if sha is not None and not sides and not took(repo, sha, heads[level]):
        carried(repo, flow, heads, sha, level)
    order = order_take(args, 'bugfix', level)
    merged = pull_requests(args, flow, state, chain[: chain.index(level) + 1])
    if merged == PENDING:
        return 0
    if merged:
        sha = sha or resolve(repo, args.ref, '--ref')
        foreign_sides(
            args,
            flow,
            merged,
            sha,
            lambda ref, on: command(args, 'fix', '--on', on or level, '--ref', ref, *again_words(args), plan=True),
        )
        return fix_resume(args, flow, state, run, level, sha, merged, order)
    left = unfinished(args, flow, run, level) or pushed_unlogged(args, flow, state, run, level, sha)
    if left and (args.ref == left[0].get('branch') or sha == left[0].get('sha')):
        return finish(args, flow, state, run, left, False, None if args.hold_down else order)
    if sha is None:
        sha = resolve(repo, args.ref, '--ref')
    no_pending(repo, flow, heads, args, f'no fix on {level}')
    tip = heads[level]
    if sha == tip:
        raise Refused(f'nothing to fix: --ref is the tip of {flow["remote"]}/{level} ({short(tip)})')
    if not ancestor(repo, tip, sha):
        raise forced(
            args,
            flow,
            level,
            tip,
            sha,
            f'--ref {short(sha)} is not built on {flow["remote"]}/{level} ({short(tip)}): publishing it '
            f'would drop the {commits(count(repo, sha, tip))} of {level} it lacks',
            f'build the fix on {flow["remote"]}/{level} ({short(tip)}), prove it and run fix again',
        )
    tags, present, reuse, what = tags_of(args, flow, state, level, sha)
    require_proof(repo, flow, args, sha, tip)
    logged(args, 'tested', run, args.ref, level, sha)
    print(f'fix {level}: {short(sha)}, {what}')
    after = dict(heads, **{level: sha})
    KNOWN.update(dict(tags + present) if flow['descent'] else {})  # the way down judged with the fix's own tags
    own = sorted(name for name, _sha in tags + present if is_version(flow, name))
    decided, held = [], {}
    with Quarantine(repo, args.dry_run) as env:
        down, conflict = (
            ([], None) if args.hold_down else way_down(args, flow, after, chain.index(level), None, env, own, decided)
        )
        updates = [(level, tip, sha, 'fix')] + down
        first = (tags, present, reuse)
        tags, present, reuse = with_descents(args, flow, state, heads, updates, first, env, decided=decided)
        status = publish(
            repo,
            flow,
            updates,
            tags,
            args.dry_run,
            args.timeout,
            pushed=lambda: steps(args, run, args.ref, updates, tags + present, flow['branches']),
            present=present,
            reuse=reuse,
            route=fix_route(args, flow, run, level, updates, tags + present, held),
        )

        def logs(done, tagged):
            steps(args, run, args.ref, done, tagged, chain)

        while status == HELD:
            built = fix_held(args, flow, state, level, held, updates, decided, first, env)
            status, updates, tags, present = held_publish(args, flow, run, level, held, built, logs)
            conflict = None
    if status == PENDING:
        return 0
    for line in conflict_lines(args, flow, conflict) if conflict else []:
        print(line)
    if args.hold_down or held:
        for line in held_lines(args, flow, heads, updates, held):
            print(line)
    gone = delete_work(args, flow, run, level, sha)
    print(summary(flow, updates, tags, args.dry_run))
    done = conflict is None and not args.hold_down and not held
    code = closing(args, flow, updates, tags + present, done, gone=gone)
    return order_spend(args, order, code, order_by(args, updates, tags) if done else [])


def held_lines(args, flow, heads, updates, held=None):
    """fix --hold-down, or a protected branch below --on (held, {branch: reason}, fix_held): the way down it leaves,
    after heads take updates (pending: <upper> holds <n> commits <lower> lacks), and the down command that clears it,
    the --log, the --order and the --pull-request of this run kept."""
    after = dict(heads, **{name: new for name, _old, new, _how in updates})
    extra = (['--log', args.log] if args.log else []) + order_words(args)
    if held:
        extra = ['--pull-request', args.pull_request] + (['--who', args.who] if args.who != WHO else []) + extra
        why = f'{", ".join(sorted(held, key=flow["branches"].index))} protected, by pull request'
    else:
        why = '--hold-down'
    return [f'pending: {line}' for line in pending(args.repo, flow, after)] + [
        f'next: the way down is held ({why}); bring it down with:',
        '  ' + command(args, 'down', *extra),
    ]


def fix_route(args, flow, run, level, updates, tags, held, taken=()):
    """The route of a fix's publish() to a protected branch, with --pull-request (else None, the refusal of today):
    --on among the protected branches, a branch a pull request already took (taken, at the resume) or one above --on,
    open_pull_requests() as for any publication; only branches of its way down below --on, they are kept in held
    ({branch: reason}) and HELD is returned, so the fix publishes the rest (fix_held), at its first call or at its
    resume after the pull request of --on merged."""
    if not args.pull_request:
        return None
    chain = flow['branches']

    def route(found):
        if level in found or set(found) & set(taken) or any(chain.index(b) > chain.index(level) for b in found):
            return open_pull_requests(args, flow, run, updates, tags, found)
        held.update(found)
        return HELD

    return route


def held_publish(args, flow, run, level, held, built, logs, taken=()):
    """One new atomic push of a fix whose way down a protected branch holds: built, the updates and the tags of
    fix_held; logs(updates, tags) logs it; the route fix_route's, so a branch refused in it is held too (HELD again) or
    goes by pull request. Returns (status, updates, tags to push, tags the remote holds)."""
    updates, (tags, present, reuse) = built
    status = publish(
        args.repo,
        flow,
        updates,
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: logs(updates, tags + present),
        present=present,
        reuse=reuse,
        route=fix_route(args, flow, run, level, updates, tags + present, held, taken),
    )
    return status, updates, tags, present


def fix_held(args, flow, state, level, held, updates, decided, first, env, squashed=()):
    """A fix whose atomic push was refused for a protected branch of its way down below --on (held): that branch and
    every branch below it are held, as with --hold-down, and the rest, --on at --ref with its tags and each step above
    the protected branch with the tags it took, goes in one new atomic push. Returns its updates and its tags (to
    push, those the remote holds, the local objects reused); first: the fix's own tags; squashed: the descent tags of
    the branches a pull request merged by a squash (fix_resume), kept, those branches holding their commit already."""
    chain, remote = flow['branches'], flow['remote']
    cut = max(chain.index(b) for b in held)
    for name in sorted(held, key=chain.index, reverse=True):
        print(f'protected: {remote}/{name} ({held[name]})')
    print(
        f'nothing published: the push is atomic; {chain[cut]} and the branches below it are held, '
        f'the rest goes in one new atomic push'
    )
    keep = [u for u in updates if chain.index(u[0]) > cut]
    steps_kept = [d for d in decided if chain.index(d[0]) > cut]
    return keep, with_descents(args, flow, state, state['heads'], keep, first, env, squashed, steps_kept)


def fix_resume(args, flow, state, run, level, sha, merged, order):
    """fix, its pull requests merged: each branch a pull request took keeps the commit it merged; --on takes --ref
    when no pull request took it; the way down goes on from there (a branch that took it by a squash merge holds it),
    and the tags go on the commit --on holds; then complete()."""
    repo, chain, heads = args.repo, flow['branches'], state['heads']
    held = {branch for _side, branch, _sha in merged}
    after, updates = dict(heads), []
    if level not in held and heads[level] != sha:
        tip = heads[level]
        if not ancestor(repo, tip, sha):
            raise forced(
                args,
                flow,
                level,
                tip,
                sha,
                f'--ref {short(sha)} is not built on {flow["remote"]}/{level} ({short(tip)})',
                f'see what moved {level}, then publish again',
            )
        require_proof(repo, flow, args, sha, tip)
        updates.append((level, tip, sha, 'fix'))
        after[level] = sha
    tags, present, reuse, what = resume_tags(args, flow, state, level, after[level])
    print(f'fix {level}: {short(after[level])}, {what}, its pull request merged')
    with Quarantine(repo, args.dry_run) as env:
        squashed = squash_descents_of(args, flow, state, merged, after, chain.index(level), tags + present, env)
        own = sorted(name for name, _sha in tags + present if is_version(flow, name))
        decided = kept_answers(args, flow, state, merged)
        down, conflict = (
            ([], None) if args.hold_down else way_down(args, flow, after, chain.index(level), None, env, own, decided)
        )
        first = (tags, present, reuse)
        tags, present, reuse = with_descents(args, flow, state, heads, updates + down, first, env, squashed, decided)
        return complete(
            args,
            flow,
            state,
            run,
            merged,
            updates + down,
            tags,
            (present, reuse),
            lambda done, tagged: steps(args, run, args.ref, done, tagged, chain),
            conflict,
            order,
            work=(level, after[level]),
            rebuild=lambda held, ups: fix_held(args, flow, state, level, held, ups, decided, first, env, squashed),
        )


def pr_run(args, merged):
    """The run and the target of the last pr step the log holds for the side branches of merged: (run, target), or
    None without a log or such a step."""
    if not args.log:
        return None
    names = {side for side, _branch, _sha in merged}
    found = [
        e
        for e in log_read(args.log)
        if e.get('repo') == args.repo
        and e.get('step') == 'pr'
        and e.get('branch') in names
        and isinstance(e.get('run'), str)
    ]
    return (found[-1]['run'], found[-1]['run'].partition(' ')[2] or None) if found else None


def down_resume(args, flow, state, resolved, merged):
    """down, its pull requests merged: each branch a pull request took keeps the commit it merged, the way down goes on
    from the top (a branch that took it by a squash merge holds it), --tag on the commit of the highest branch moved or
    taken; then complete(). The run and the order's target: the pr step of the log (the fix whose way down it is),
    else down and the branch above the highest branch a pull request took."""
    repo, chain, heads = args.repo, flow['branches'], state['heads']
    held = {branch for _side, branch, _sha in merged}
    found = pr_run(args, merged)
    top = chain[max(chain.index(b) for b in held) + 1]
    run, target = found if found and found[1] in chain else ('down', top)
    order = order_take(args, 'bugfix', target)
    if resolved and resolved[0] in held:
        resolved = None
    if resolved:
        require_proof(repo, flow, args, resolved[1], heads[resolved[0]])
    print(f'{run}: its pull request merged, the way down goes on')
    with Quarantine(repo, args.dry_run) as env:
        squashed = squash_descents_of(args, flow, state, merged, heads, len(chain), [], env)
        decided = kept_answers(args, flow, state, merged)
        updates, conflict = way_down(args, flow, heads, len(chain) - 1, resolved, env, None, decided)
        tags, present, reuse = [], [], {}
        if args.tag:
            moved = [(chain.index(n), new) for n, _old, new, _how in updates]
            moved += [(chain.index(b), heads[b]) for b in held]
            tags, present, reuse = caller_tags(repo, flow, state, args.tag, max(moved)[1])
        tags, present, reuse = with_descents(
            args, flow, state, heads, updates, (tags, present, reuse), env, squashed, decided
        )
        code = complete(
            args,
            flow,
            state,
            run,
            merged,
            updates,
            tags,
            (present, reuse),
            lambda done, tagged: steps(args, run, None, done, tagged, chain),
            conflict,
            order,
        )
    return 1 if conflict else code


def run_down(args, flow):
    """Brings down the chain what a branch holds and the one below it lacks."""
    repo, chain = args.repo, flow['branches']
    resolved = None
    if args.into is not None:
        if args.into not in chain[:-1]:
            raise Usage(f'--into {args.into}: not a branch of the chain below the last ({", ".join(chain[:-1])})')
        resolved = (args.into, resolve(repo, args.ref, '--ref'))
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    if resolved and not took(repo, resolved[1], heads[resolved[0]]):
        carried(repo, flow, heads, resolved[1], resolved[0], chain[chain.index(resolved[0]) + 1 :])
    merged = pull_requests(args, flow, state, chain[:-1])
    if merged == PENDING:
        return 0
    if merged:
        return down_resume(args, flow, state, resolved, merged)
    if not pending(repo, flow, heads):
        raise Refused('nothing to bring down: every branch holds the branches above it')
    fix = logged_fix(args, flow, heads)
    run = fix['run'] if fix else 'down'
    order = order_take(args, 'bugfix', fix['target'] if fix else top_pending(repo, flow, heads))
    if fix:
        print(f'{run}: {fix.get("branch", "")} {short(fix["sha"])}, from the log, its way down pending')
    if resolved:
        require_proof(repo, flow, args, resolved[1], heads[resolved[0]])
        logged(args, 'tested', run, chain[chain.index(resolved[0]) + 1], resolved[0], resolved[1])
    with Quarantine(repo, args.dry_run) as env:
        decided = []
        updates, conflict = way_down(args, flow, heads, len(chain) - 1, resolved, env, None, decided)
        tags, present, reuse = [], [], {}
        if args.tag and updates:
            tags, present, reuse = caller_tags(repo, flow, state, args.tag, updates[0][2])
        tags, present, reuse = with_descents(
            args, flow, state, heads, updates, (tags, present, reuse), env, decided=decided
        )
        status = publish(
            repo,
            flow,
            updates,
            tags,
            args.dry_run,
            args.timeout,
            pushed=lambda: steps(args, run, None, updates, tags + present, chain),
            present=present,
            reuse=reuse,
            route=route_of(args, flow, run, updates, tags + present),
        )
    if status == PENDING:
        return 0
    if conflict:
        for line in conflict_lines(args, flow, conflict):
            print(line)
    if updates or not conflict:
        print(summary(flow, updates, tags, args.dry_run))
    code = closing(args, flow, updates, tags + present, conflict is None)
    return 1 if conflict else order_spend(args, order, code, order_by(args, updates, tags))


def top_pending(repo, flow, heads):
    """The highest branch of the chain that holds commits the branch below it lacks, or None: where a way down
    starts."""
    chain = flow['branches']
    for i in range(len(chain) - 1, 0, -1):
        if not held_down(repo, flow, heads[chain[i]], heads[chain[i - 1]]):
            return chain[i]
    return None


def run_status(args, flow):
    """The remote tip of each branch with its tags, and the ways down pending."""
    repo = args.repo
    state = remote_state(repo, flow, False, args.timeout)
    heads, tags = state['heads'], state['tags']
    print(f'remote: {flow["remote"]}')
    for branch in flow['branches']:
        here = sorted(name for name, sha in tags.items() if sha == heads[branch])
        print(f'branch {branch} {short(heads[branch])}' + (f' {" ".join(here)}' if here else ''))
    left = pending(repo, flow, heads)
    for line in left:
        print(f'pending: {line}')
    print('way down: ' + ('pending' if left else 'none'))
    return 0


# ---------- Adopt ----------


def chain_state(repo, flow, fetch, timeout):
    """The tips of the chain's branches the remote holds, the others left out: read with one ls-remote, then, with
    fetch, the objects of those branches fetched; each one must be in the repository. Each call within timeout
    seconds."""
    remote, chain = flow['remote'], flow['branches']
    heads, _tags = read_remote(repo, flow, timeout)
    present = [b for b in chain if b in heads]
    if fetch and present and not flow['local']:
        git_network(repo, timeout, 'fetch', '--quiet', '--no-tags', remote, *[f'refs/heads/{b}' for b in present])
    for branch in present:
        if not has_commit(repo, heads[branch]):
            raise Usage(
                f'{remote}/{branch} {short(heads[branch])} is not in the repository: '
                f'run git -C {shlex.quote(repo)} fetch {remote} first'
            )
    return {b: heads[b] for b in present}


def left_down(repo, flow, heads, name):
    """The ways down the branch name leaves, between it and its neighbours in the chain the remote holds: the branch
    above holding commits it lacks, and it holding commits the branch below lacks (a squash merge holds them, took)."""
    chain, found = flow['branches'], []
    at = chain.index(name)
    for upper, lower in ((chain[at + 1], name), (name, chain[at - 1] if at else None)):
        if lower in heads and upper in heads and not held_down(repo, flow, heads[upper], heads[lower]):
            found.append(f'{upper} holds {commits(count(repo, heads[lower], heads[upper]))} {lower} lacks')
    return found


def run_adopt(args, flow):
    """Creates on the remote a branch of the chain it lacks, at --at, which the branch above holds, or else the branch
    below it (a commit only the branch below has: the way down from above left pending): a plain push of a creation,
    never forced; the branch that holds --at and the branch created read again after it. Present at --at: nothing
    moves."""
    repo, remote, chain = args.repo, flow['remote'], flow['branches']
    name = args.branch[0]
    if name not in chain[:-1]:
        raise Usage(
            f'--branch {name}: not a branch of the chain below the last ({", ".join(chain[:-1])}): the branch '
            'above it holds --at'
        )
    above = chain[chain.index(name) + 1]
    below = chain[chain.index(name) - 1] if chain.index(name) else None
    run = f'adopt {name}'
    heads = chain_state(repo, flow, not args.dry_run, args.timeout)
    sha = resolve(repo, args.at, '--at')
    holder = next((b for b in (above, below) if b in heads and held_down(repo, flow, sha, heads[b])), None)
    nor = f' nor by {remote}/{below} ({short(heads[below])})' if below in heads else ''
    if holder is None and above not in heads:
        raise Refused(
            f'{remote} holds no branch {above}, the branch above {name}: it must hold --at {short(sha)}'
            + (f', or {remote}/{below}, the branch below it' if below else '')
            + (f' (--at is not held by {remote}/{below})' if nor else '')
        )
    if holder is None:
        raise Refused(
            f'--at {short(sha)} is not held by {remote}/{above} ({short(heads[above])}){nor}: {name} is created '
            f'only at a commit the branch above it or the branch below it holds',
            [f'give a commit of {remote}/{above}' + (f' or of {remote}/{below}' if below else '')],
        )
    if name in heads:
        if heads[name] != sha:
            raise Refused(
                f'{remote}/{name} is at {short(heads[name])}, not at --at {short(sha)}: adopt never moves a branch',
                ['to move it, publish it with promote, fix or down'],
            )
        print(f'branch {name} present at {short(sha)}')
        for line in left_down(repo, flow, heads, name):
            print(f'pending: {line}')
        return 0
    after = dict(heads, **{name: sha})
    if args.dry_run:
        print(f'branch {name} would be created at {short(sha)}')
        for line in left_down(repo, flow, after, name):
            print(f'pending: {line}')
        follow_local(args, flow, [(name, '', sha, 'created')], [])
        print(f'dry run: would create {name} on {remote} by a plain push; nothing published')
        return 0
    if flow['local']:
        done = git(repo, 'update-ref', f'refs/heads/{name}', sha, '', ok=(0, 1, 128))
        flags = ['*']
    else:
        done = git_network(
            repo, args.timeout, 'push', '--porcelain', remote, f'{sha}:refs/heads/{name}', ok=(0, 1, 128)
        )
        flags = [line.split('\t')[0] for line in done.stdout.splitlines() if line.count('\t') == 2]
    if done.returncode or flags != ['*']:
        said = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
        raise Refused(
            f'{remote} did not take {name} as a new branch at {short(sha)}'
            + (': it was created meanwhile, and the push moved it' if not done.returncode else ''),
            ['  ' + line for line in said] + ['see the branch with the status command'],
        )
    logged(args, 'pushed', run, holder, name, sha)
    now, _tags = read_remote(repo, flow, args.timeout)
    if now.get(holder) != heads[holder]:
        raise Refused(
            f'{remote}/{holder} moved during the adoption ({short(heads[holder])} to '
            f'{short(now.get(holder, "gone"))}): {name} was created at {short(sha)}, held by the old tip',
            [f'check that {name} is where it should be (the status command), then adopt again'],
        )
    try:
        if not flow['local']:
            git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', remote, f'refs/heads/{name}')
    except Refused as err:
        raise Refused(
            f'{err}, after the push: {name} created, its remote-tracking ref not updated',
            [f'run git -C {shlex.quote(repo)} fetch {remote}'],
        ) from err
    # The remote-tracking ref fetched first, so it shows where the branch is now.
    if now.get(name) != sha:
        raise Refused(
            f'{remote}/{name} is at {short(now.get(name, "gone"))}, not at {short(sha)}: someone moved it meanwhile; '
            'nothing else changed',
            [f'{name} was created at {short(sha)}: see where it is with the status command'],
        )
    print(f'branch {name} created at {short(sha)}')
    for line in left_down(repo, flow, dict(now, **{name: sha}), name):
        print(f'pending: {line}')
    return closing(args, flow, [(name, '', sha, 'created')], [], False)


# ---------- Regularize ----------


def run_regularize(args, flow):
    """Ends a way down a person made by hand (a squash merge outside the flow): when <lower> holds the changes of
    <upper> already (their merge gives the tree of <lower>), the descent tag of the version <upper> carries is made on
    the tip of <lower> and pushed alone; a way down done already moves nothing; anything else is refused."""
    repo, chain, remote = args.repo, flow['branches'], flow['remote']
    if not flow.get('descent'):
        raise Usage('regularize needs a descent template in the flow ("descent": "down/{tag}")')
    upper, lower = args.upper, args.lower
    if upper not in chain or lower not in chain or chain.index(upper) != chain.index(lower) + 1:
        raise Usage(
            f'--upper {upper} --lower {lower}: two adjacent branches of the chain, --lower right below --upper '
            f'({", ".join(chain)})'
        )
    run = f'regularize {lower}'
    state = remote_state(repo, flow, not args.dry_run, args.timeout)
    heads = state['heads']
    top, low = heads[upper], heads[lower]
    if held_down(repo, flow, top, low):
        print(f'regularized already: {lower} holds {upper} ({top[:12]}); nothing moved')
        return 0
    order = order_take(args, 'bugfix', upper)
    versions = carried_versions(args, flow, state['tags'], top, None, (), None)
    if not versions:
        raise Refused(f'{remote}/{upper} ({top[:12]}) holds no version tag: there is no version to regularize')
    with Quarantine(repo, True) as env:
        done = merge_tree(repo, low, top, '--name-only', '--no-messages', env=env)
        tree = done.stdout.split('\n', 1)[0].strip()
        changed = (
            []
            if done.returncode
            else git(repo, 'diff', '--name-only', tree_of(repo, low, env), tree, env=env).stdout.split()
        )
    if done.returncode or changed:
        what = (
            'is a conflict'
            if done.returncode
            else f'would change {len(changed)} file'
            + ('' if len(changed) == 1 else 's')
            + ': '
            + ', '.join(changed[:10])
        )
        raise Refused(
            f'{lower} does not hold the changes of {upper}: the merge of {upper} ({top[:12]}) into {lower} '
            f'({low[:12]}) {what}; nothing moved',
            ['bring the way down with: ' + command(args, 'down')],
        )
    tags, present, reuse = descents(
        args,
        flow,
        state,
        [
            (lower, low, version, f', regularized (made outside the flow; its changes already in {lower})')
            for version in versions
        ],
    )
    publish(
        repo,
        flow,
        [],
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: [logged(args, 'tagged', run, upper, name, at) for name, at in tags],
        present=present,
        reuse=reuse,
    )
    name = ' '.join(descent_of(flow, version) for version in versions)
    if args.dry_run:
        print(f'dry run: would regularize: {name} on {lower} at {low[:12]}; nothing published')
        return 0
    print(f'regularized: {name} on {lower} at {low[:12]}')
    code = closing(args, flow, [(lower, low, low, '')], tags + present, False)
    return order_spend(args, order, code, order_by(args, [], tags))


# ---------- Local branches (--follow-local) ----------


def checked_out(repo):
    """{branch: worktree path} of the branches checked out in a worktree of repo (its own working tree among them)."""
    found, path = {}, None
    for line in git(repo, 'worktree', 'list', '--porcelain').stdout.splitlines():
        if line.startswith('worktree '):
            path = line[len('worktree ') :]
        elif line.startswith('branch refs/heads/') and path:
            found[line[len('branch refs/heads/') :]] = path
    return found


def attention(line, *next_lines):
    """An attention line and the commands for a person, on stderr: never fatal."""
    sys.stdout.flush()
    print(f'attention: {line}', file=sys.stderr)
    for text in next_lines:
        print(f'  {text}', file=sys.stderr)


def follow_branch(args, flow, name, new, worktrees):
    """Brings the local branch name to new, the commit published on the remote: created when absent, a fast-forward
    when it is an ancestor (merge --ff-only in the worktree that has it checked out, else update-ref with its old
    value); a branch holding commits the remote lacks, or a move that fails, is an attention line, left as it is."""
    repo, remote, dry = args.repo, flow['remote'], args.dry_run
    ref, quoted = f'refs/heads/{name}', shlex.quote(repo)
    local = git(repo, 'rev-parse', '--verify', '--quiet', ref, ok=(0, 1)).stdout.strip()
    if not has_commit(repo, new) and dry:
        print(f'local {name} would follow {remote}/{name} (its new commit is made at the push)')
        return
    if not has_commit(repo, new):
        attention(
            f'local {name}: {short(new)} is not in the repository; the local branch is left as it is',
            f'git -C {quoted} fetch {remote}',
        )
        return
    if local == new:
        print(f'local {name} {short(new)} (already there)')
        return
    if not local:
        if dry:
            print(f'local {name} would be created at {short(new)}')
            return
        done = git(repo, 'update-ref', ref, new, '', ok=(0, 1, 128))
        if done.returncode:
            attention(
                f'local {name} was not created at {short(new)}: {(done.stderr or done.stdout).strip()}',
                f'git -C {quoted} branch {shlex.quote(name)} {new}',
            )
            return
        print(f'local {name} created at {short(new)}')
        return
    if not ancestor(repo, local, new):
        number = count(repo, new, local)
        attention(
            f'local {name} ({short(local)}) holds {commits(number)} {remote}/{name} lacks: left as it is',
            f'see them: git -C {quoted} log --oneline {new}..{ref}',
            f'then merge {remote}/{name} into {name} where it is checked out, or move it by hand',
        )
        return
    path = worktrees.get(name)
    how = f'fast-forward, in {path}' if path else 'fast-forward'
    if dry:
        print(f'local {name} {short(local)}..{short(new)} would be moved ({how})')
        return
    if path:
        done = git(path, 'merge', '--ff-only', '--quiet', new, ok=(0, 1, 128))
        again = f'git -C {shlex.quote(path)} merge --ff-only {new}'
    else:
        done = git(repo, 'update-ref', ref, new, local, ok=(0, 1, 128))
        again = f'git -C {quoted} update-ref {ref} {new} {local}'
    if done.returncode:
        said = ' '.join(line.strip() for line in (done.stderr or done.stdout).strip().splitlines()[-3:])
        attention(
            f'local {name} ({short(local)}) was not moved to {short(new)}: {said or f"exit {done.returncode}"}',
            f'once it can move (its changes committed or put aside): {again}',
        )
        return
    print(f'local {name} {short(local)}..{short(new)} ({how})')


def follow_tag(args, flow, name, sha):
    """Writes the local tag name, published on sha, when absent (fetched from the remote, within --timeout); a local
    tag on another commit, or a fetch that fails, is an attention line."""
    repo, remote, quoted = args.repo, flow['remote'], shlex.quote(args.repo)
    ref = f'refs/tags/{name}'
    there = git(repo, 'rev-parse', '--verify', '--quiet', f'{ref}^{{commit}}', ok=(0, 1, 128)).stdout.strip()
    if there == sha:
        return
    if there:
        attention(
            f'local tag {name} is on {short(there)}, not on {short(sha)} where {remote} holds it: left as it is',
            f'git -C {quoted} tag -d {shlex.quote(name)}',
            f'git -C {quoted} fetch --no-tags {remote} {ref}:{ref}',
        )
        return
    if args.dry_run:
        print(f'local tag {name} would be written on {short(sha)}')
        return
    try:
        done = git_network(repo, args.timeout, 'fetch', '--quiet', '--no-tags', remote, f'{ref}:{ref}', ok=(0, 1, 128))
        said = (done.stderr or done.stdout).strip() if done.returncode else ''
    except (Refused, Usage) as err:
        said = str(err)
    if said:
        attention(f'local tag {name} was not written: {said}', f'git -C {quoted} fetch --no-tags {remote} {ref}:{ref}')
        return
    print(f'local tag {name} {short(sha)} (fetched)')


def follow_local(args, flow, updates, tags):
    """--follow-local: after a publication, each local branch it published brought to the commit the remote holds now
    and each of its tags written locally when absent; never fatal. With no remote there is nothing to follow: the
    publication moves the local branches itself."""
    if not getattr(args, 'follow_local', False) or flow['local']:
        return
    worktrees = checked_out(args.repo)
    last = {}
    for name, _old, new, _how in updates:
        last[name] = new
    for name, new in last.items():
        follow_branch(args, flow, name, new, worktrees)
    for name, sha in sorted(set(tags)):
        follow_tag(args, flow, name, sha)


# ---------- Closing check ----------


def has_commit(repo, sha, env=None):
    """True when the repository holds the commit sha; env: the objects of a Quarantine."""
    return git(repo, 'cat-file', '-e', f'{sha}^{{commit}}', env=env, ok=(0, 1, 128)).returncode == 0


def holds(repo, tip, sha):
    """True when the commit tip is sha or holds it; a tip the repository lacks holds nothing it can tell."""
    return tip == sha or (has_commit(repo, tip) and ancestor(repo, sha, tip))


def closing_check(repo, flow, timeout, want):
    """What is missing after a publication, read only: the pending lines, empty when all of it holds. want: branches
    and tags, a list of (name, commit) each; local, clean and down, booleans; gone and pr, lists of branch names. The
    remote is read once; a remote that cannot be read is its own line, and the checks of the remote are left out."""
    remote, found = flow['remote'], []
    remote_needed = want['branches'] or want['tags'] or want['down'] or want['gone'] or want['pr']
    heads, tags = None, None
    if remote_needed:
        try:
            heads, tags = read_remote(repo, flow, timeout)
        except (Refused, Usage) as err:
            found.append(f'the remote {remote} cannot be read: {err}')
    if heads is not None:
        for name, sha in want['branches']:
            if name not in heads:
                found.append(f'{short(sha)} is not on {remote}/{name}: {remote} holds no branch {name}')
            elif not has_commit(repo, heads[name]):
                found.append(
                    f'{short(sha)} is not known on {remote}/{name}: its tip {short(heads[name])} is not in '
                    f'the repository (fetch it)'
                )
            elif not holds(repo, heads[name], sha):
                found.append(f'{short(sha)} is not on {remote}/{name} ({short(heads[name])})')
        for name, sha in want['tags']:
            if name not in tags:
                found.append(f'tag {name} is not on {remote}')
            elif tags[name] != sha:
                found.append(f'tag {name} is on {short(tags[name])} on {remote}, not on {short(sha)}')
        if want['down']:
            chain = flow['branches']
            absent = [b for b in chain if b not in heads or not has_commit(repo, heads[b])]
            if absent:
                found += [f'a way down cannot be judged: {remote}/{b} is not in the repository' for b in absent]
            else:
                found += [f'a way down: {line}' for line in pending(repo, flow, {b: heads[b] for b in chain})]
        found += [f'branch {name} is still on {remote}' for name in want['gone'] if name in heads]
        found += [f'pull-request branch {name} is still on {remote}' for name in want['pr'] if name in heads]
    if want['local']:
        for name, sha in want['branches']:
            local = git(repo, 'rev-parse', '--verify', '--quiet', f'refs/heads/{name}', ok=(0, 1)).stdout.strip()
            if not local:
                found.append(f'{short(sha)} is not on the local branch {name}: there is no local branch {name}')
            elif not holds(repo, local, sha):
                found.append(f'{short(sha)} is not on the local branch {name} ({short(local)})')
    if want['clean']:
        found += [f'a change not committed: {line}' for line in uncommitted(repo)]
    return found


def uncommitted(repo):
    """The lines of git status (porcelain v1, every untracked file listed), sorted, that count against a clean working
    tree: a repository inside it that it does not track (an untracked "<path>/" holding a .git) is no change of it, nor
    is a commit moved in a submodule (submodules ignored)."""
    done = git(repo, 'status', '--porcelain=v1', '--untracked-files=all', '--ignore-submodules=all')
    found = []
    for line in sorted(done.stdout.splitlines()):
        path = line[3:]
        if not line.strip() or (line.startswith('?? ') and path.endswith('/') and os.path.lexists(
                os.path.join(repo, path, '.git'))):  # fmt: skip
            continue
        found.append(line)
    return found


def closing_report(found):
    """Prints the pending lines and the verdict; 0 when nothing is pending, 1 otherwise."""
    for line in found:
        print(f'pending: {line}')
    if found:
        print(f'closing check: failed ({len(found)} pending)')
        return 1
    print('closing check: passed')
    return 0


def closing(args, flow, updates, tags, down, pr=(), gone=()):
    """The closing check at the end of a publication: the branches and the tags it published, with down no way down
    pending, the side branches of pr and the branches of gone (the work branch fix --branch deleted) gone; nothing in a
    dry run or when nothing was published. With --follow-local, the local branches and tags follow what it published
    first (a dry run says what they would do)."""
    if not (updates or tags):
        return 0
    follow_local(args, flow, updates, tags)
    if args.dry_run:
        return 0
    want = {
        'branches': [(name, new) for name, _old, new, _how in updates],
        'tags': list(tags),
        'local': False,
        'clean': False,
        'down': down,
        'gone': list(gone),
        'pr': list(pr),
    }
    return closing_report(closing_check(args.repo, flow, args.timeout, want))


def pairs(repo, option, values, kind):
    """The <name>=<rev> values of a repeated option: each name a valid branch or tag name, each rev a commit of the
    repository, given as its full id."""
    found = []
    for value in values or []:
        name, sep, rev = value.partition('=')
        if not sep or not name or not rev or not ref_ok(repo, f'refs/{kind}/{name}'):
            raise Usage(f'{option}: not <name>=<sha>: {value!r}')
        found.append((name, resolve(repo, rev, option)))
    return found


def run_check(args, flow):
    """The closing check, read only: what is missing on the remote, the local branches and the working tree."""
    repo = args.repo
    for name in (args.gone or []) + (args.pr_branch or []):
        if not ref_ok(repo, f'refs/heads/{name}'):
            raise Usage(f'not a branch name: {name!r}')
    want = {
        'branches': pairs(repo, '--branch', args.branch, 'heads'),
        'tags': pairs(repo, '--tag', args.tag, 'tags'),
        'local': args.local,
        'clean': args.clean,
        'down': args.down,
        'gone': args.gone or [],
        'pr': args.pr_branch or [],
    }
    return closing_report(closing_check(repo, flow, args.timeout, want))


# ---------- The lock ----------


def lock_line(what, session):
    """The line of a lock this process takes: its pid, host, session, what it runs and since when (UTC)."""
    since = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return f'pid={os.getpid()} host={socket.gethostname()} session={session} what={what} since={since}\n'


def read_owner(lock):
    """The owner of the lock folder lock: its raw line and its fields, or None when it has no readable line (being
    taken, or broken)."""
    try:
        with open(os.path.join(lock, 'owner'), encoding='utf-8') as handle:
            raw = handle.read()
    except (OSError, UnicodeDecodeError):
        return None
    match = LOCK_LINE.match(raw.strip())
    if not match:
        return None
    pid, host, session, what, since = match.groups()
    return {'raw': raw, 'pid': int(pid), 'host': host, 'session': session, 'what': what, 'since': since}


def alive(owner):
    """True when the owner's process may still run: on this host, a pid that exists; on another host, always, since
    it cannot be told from here."""
    if owner['host'] != socket.gethostname():
        return True
    if owner['pid'] <= 0:
        return False
    try:
        os.kill(owner['pid'], 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def held_by(owner, place):
    """The refusal of a lock held by a live process."""
    return Refused(
        f'{owner["what"]} is running in {place} since {owner["since"]} (pid {owner["pid"]})',
        [
            f'it runs on {owner["host"]}'
            + (f', session {owner["session"]}' if owner['session'] else '')
            + ': wait for it to end, then run again'
        ],
    )


def take(folder, place, what, session, dry):
    """Takes the lock <folder>/lock for place (the repository, named in a refusal): a folder made with mkdir, atomic,
    holding the file owner with the lock line. Held by a live process: refused. Held by a process that is gone: moved
    aside atomically, removed, taken, with an attention line on stderr. A dry run only checks it and takes nothing.
    Returns the (lock, line) taken, or None."""
    lock = os.path.join(folder, 'lock')
    if not os.path.isdir(folder):
        raise Usage(f'--lock {folder}: not a folder')
    for _ in range(5):
        if dry:
            if not os.path.isdir(lock):
                return None
        else:
            try:
                os.mkdir(lock)
            except FileExistsError:
                pass
            except OSError as err:
                raise Usage(f'--lock {folder}: cannot make {lock}: {err}') from err
            else:
                line = lock_line(what, session)
                with open(os.path.join(lock, 'owner'), 'w', encoding='utf-8') as handle:
                    handle.write(line)
                return lock, line
        owner = read_owner(lock)
        if owner is None:
            raise Refused(
                f'the lock {lock} is held and has no owner line: a run is taking it, or one stopped while taking it',
                [f'when no run is going, remove it: rm -r {shlex.quote(lock)}'],
            )
        if alive(owner):
            raise held_by(owner, place)
        gone = (
            f'attention: the lock of {place} was held by {owner["what"]} since {owner["since"]} (pid '
            f'{owner["pid"]}), a process that is gone'
        )
        if dry:
            print(f'{gone}: a run would take it over', file=sys.stderr)
            return None
        aside = f'{lock}.gone.{os.getpid()}'
        try:
            os.rename(lock, aside)
        except OSError:
            continue
        if (read_owner(aside) or {}).get('raw') != owner['raw']:
            with contextlib.suppress(OSError):
                os.rename(aside, lock)
            continue
        shutil.rmtree(aside, ignore_errors=True)
        print(f'{gone}: taken over', file=sys.stderr)
    raise Refused(f'the lock {lock} kept changing while it was taken: run again')


def release(held):
    """Removes each lock taken, last first, only while it still holds this run's own line."""
    for lock, line in reversed(held):
        owner = read_owner(lock)
        if owner and owner['raw'] == line:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(lock, 'owner'))
                os.rmdir(lock)


class Stopped(Exception):
    """A signal that stops the run while it holds a lock: exit 1, the lock released on the way out."""


def stop(signum, _frame):
    """Turns SIGTERM and SIGHUP into Stopped, so the locks are released whatever ends the run."""
    raise Stopped(f'stopped by {signal.Signals(signum).name}')


@contextlib.contextmanager
def holding(locks, what, session, dry):
    """Holds a lock per repository for the body: locks, a list of (folder, place) pairs, all taken before anything
    moves, in their order; a lock refused releases those taken. Every lock is released at the end, whatever the exit.
    Any command that runs over one repository or several takes its locks through here."""
    held, saved = [], {}
    try:
        for name in ('SIGTERM', 'SIGHUP'):
            number = getattr(signal, name, None)
            if number is not None:
                saved[number] = signal.signal(number, stop)
        seen = set()
        for folder, place in locks:
            if folder in seen:
                continue
            seen.add(folder)
            got = take(folder, place, what, session, dry)
            if got:
                held.append(got)
        yield
    finally:
        release(held)
        for number, handler in saved.items():
            signal.signal(number, handler)


def locks_of(args):
    """The locks a run of args takes: one (folder, repository) pair per repository; adopt, over several, gives one
    per repository the same way."""
    return [(args.lock, args.repo)] if args.lock else []


def what_of(args):
    """What a run of args is, as the lock line and a refusal name it."""
    target = {
        'promote': args.to,
        'fix': args.on,
        'down': args.into,
        'prove': args.commit,
        'adopt': (args.branch or [None])[0],
        'regularize': args.lower,
    }.get(args.command)
    return f'publication {args.command}' + (f' {target}' if target else '')


def run_lock(args):
    """Runs the command under the lock of the folder; its exit code, or 1 when the lock is held."""
    if args.dry_run:
        with holding([(args.folder, args.folder)], args.what, args.session, True):
            print('dry run: would run under the lock of ' + args.folder + ': ' + shlex.join(args.argv))
        return 0
    with holding([(args.folder, args.folder)], args.what, args.session, False):
        try:
            return subprocess.run(args.argv, check=False).returncode
        except OSError as err:
            raise Usage(f'lock: {args.argv[0]} cannot run: {err}') from err


# ---------- The log ----------


def log_read(path):
    """The entries of the log, oldest first: its JSON lines that are objects; a missing log is empty."""
    try:
        with open(path, encoding='utf-8') as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as err:
        raise Usage(f'--log {path}: cannot be read: {err}') from err
    found = []
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            found.append(item)
    return found


def log_append(path, entry):
    """Appends one entry to the log, a JSON line with sorted keys, flushed to the disk."""
    try:
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(entry, sort_keys=True) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as err:
        raise Usage(f'--log {path}: cannot be written: {err}') from err


def logged(args, step, run, branch, target, sha):
    """Logs a step of this run, when there is a log and it is not a dry run."""
    if getattr(args, 'log', None) and not args.dry_run:
        log_append(
            args.log, {'branch': branch, 'repo': args.repo, 'run': run, 'sha': sha, 'step': step, 'target': target}
        )


def unfinished(args, flow, run, target):
    """The run's last push of target in the log with no tag after it, when target takes a tag (a template of the
    flow, or the caller's --tag): (that entry, the run's entries), or None."""
    if not args.log or not (flow['tags'].get(target) or args.tag):
        return None
    mine = [e for e in log_read(args.log) if e.get('repo') == args.repo and e.get('run') == run]
    pushes = [i for i, e in enumerate(mine) if e.get('step') == 'pushed' and e.get('target') == target]
    if not pushes or any(e.get('step') == 'tagged' for e in mine[pushes[-1] + 1 :]):
        return None
    return mine[pushes[-1]], mine


def pushed_unlogged(args, flow, state, run, target, sha):
    """fix whose --ref is the tip of --on on the remote already, its push not in the log (a stop right after the push,
    before its step was written, or the same commit pushed by hand): resumed as unfinished resumes a logged push, when
    the log holds the run's tested step of that commit and a tag of --tag is not on the remote at it. The pushed step
    is logged first (but in a dry run); returns (that entry, the run's entries), or None: then --ref at the tip is
    nothing to fix."""
    if not args.log or not args.tag or sha is None or state['heads'].get(target) != sha:
        return None
    if all(state['tags'].get(name) == sha for name in args.tag):
        return None
    mine = [e for e in log_read(args.log) if e.get('repo') == args.repo and e.get('run') == run]
    if not any(e.get('step') == 'tested' and e.get('sha') == sha for e in mine):
        return None
    logged(args, 'pushed', run, args.ref, target, sha)
    entry = {'branch': args.ref, 'repo': args.repo, 'run': run, 'sha': sha, 'step': 'pushed', 'target': target}
    return entry, [*mine, entry]


def finish(args, flow, state, run, left, down, order=None):
    """Resumes a run of the log stopped after its push and before its tag: the target must still be at the logged
    commit, a tested step of it logged; then only its tag is published (or logged, when the remote has it already).
    order: the line of the order of the run, spent when the tag is pushed and the closing check passes."""
    entry, mine = left
    repo, remote, target, sha = args.repo, flow['remote'], entry['target'], entry.get('sha', '')
    tip = state['heads'][target]
    if tip != sha:
        raise Refused(
            f'{remote}/{target} is at {short(tip)}, no longer at {short(sha)} that {run} pushed in the log '
            f'{args.log}: the run cannot resume',
            ['if that run is over, log its missing step with the log command, or give a new --log'],
        )
    if not any(e.get('step') == 'tested' and e.get('sha') == sha for e in mine):
        raise Refused(f'the log {args.log} has no tested step of {short(sha)} for {run}: the run cannot resume')
    if args.tag:
        return finish_tags(args, flow, state, run, entry, down, order)
    version = version_at(repo, flow, sha)
    print(f'resume {run}: {target} {short(sha)} pushed, its tag missing, version {dotted(version)}')
    head = re.escape(flow['tags'][target].replace('{version}', dotted(version))).replace(re.escape('{n}'), r'\d+')
    there = sorted(
        name
        for name, at in state['tags'].items()
        if at == sha and re.fullmatch(head, name) and not is_descent(flow, name)
    )
    if there:
        print(f'tag {there[-1]} {short(sha)} (already on {remote})')
        logged(args, 'tagged', run, entry.get('branch', ''), there[-1], sha)
        gone = delete_work(args, flow, run, target, sha)
        print(summary(flow, [], [], args.dry_run))
        return closing(args, flow, [(target, sha, sha, '')], [], down, gone=gone) if gone else 0
    tag = next_tag(flow, state['tags'], target, version)
    tags = [(tag, sha)]
    publish(
        repo,
        flow,
        [],
        tags,
        args.dry_run,
        args.timeout,
        pushed=lambda: logged(args, 'tagged', run, entry.get('branch', ''), tag, sha),
    )
    gone = delete_work(args, flow, run, target, sha)
    print(summary(flow, [], tags, args.dry_run))
    code = closing(args, flow, [(target, sha, sha, '')], tags, down, gone=gone)
    return order_spend(args, order, code, order_by(args, [], tags))


def finish_tags(args, flow, state, run, entry, down, order):
    """finish with the caller's --tag: each tag checked as a publication checks it; those the remote holds on the
    logged commit already are logged, not pushed again; the others pushed, in one atomic push."""
    target, sha, branch = entry['target'], entry.get('sha', ''), entry.get('branch', '')
    tags, present, reuse = caller_tags(args.repo, flow, state, args.tag, sha)
    print(f'resume {run}: {target} {short(sha)} pushed, its tag missing, tags {" ".join(args.tag)}')
    if not tags:
        for name, at in present:
            print(f'tag {name} {short(at)} (already on {flow["remote"]})')
            logged(args, 'tagged', run, branch, name, at)
        gone = delete_work(args, flow, run, target, sha)
        print(summary(flow, [], [], args.dry_run))
        return closing(args, flow, [(target, sha, sha, '')], [], down, gone=gone) if gone else 0
    publish(
        args.repo,
        flow,
        [],
        tags,
        args.dry_run,
        args.timeout,
        present=present,
        reuse=reuse,
        pushed=lambda: [logged(args, 'tagged', run, branch, name, at) for name, at in tags + present],
    )
    gone = delete_work(args, flow, run, target, sha)
    print(summary(flow, [], tags, args.dry_run))
    code = closing(args, flow, [(target, sha, sha, '')], tags + present, down, gone=gone)
    return order_spend(args, order, code, order_by(args, [], tags))


def logged_fix(args, flow, heads):
    """The last fix of the log whose way down is pending: a branch below its target lacks its commit. Its target
    must still hold the logged commit, or the run is refused. Found by the log alone, its fix branch may be gone."""
    if not args.log:
        return None
    chain = flow['branches']
    for entry in reversed([e for e in log_read(args.log) if e.get('repo') == args.repo]):
        target = entry.get('target')
        if entry.get('step') != 'pushed' or entry.get('run') != f'fix {target}' or target not in chain[1:]:
            continue
        sha, below = entry.get('sha', ''), chain[: chain.index(target)]
        if not has_commit(args.repo, sha) or not took(args.repo, sha, heads[target]):
            raise Refused(
                f'{flow["remote"]}/{target} ({short(heads[target])}) no longer holds {short(sha)}, the fix '
                f'of the log {args.log}: its way down cannot be found'
            )
        return entry if any(not took(args.repo, sha, heads[b]) for b in below) else None
    return None


def run_log(args):
    """Appends one step to the log."""
    entry = {
        'branch': args.branch,
        'repo': args.repo,
        'run': args.run,
        'sha': args.sha,
        'step': args.step,
        'target': args.target,
    }
    if args.dry_run:
        print(f'dry run: would log {args.step} {args.run} {args.target} {short(args.sha)}')
        return 0
    log_append(args.file, entry)
    print(f'logged: {args.step} {args.run} {args.target} {short(args.sha)}')
    return 0


# ---------- The order ----------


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


# ---------- Command line ----------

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


WHO = 'the person'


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


def main(argv):
    """Parse the arguments and run the command; the exit code says how it went."""
    head = argv[: argv.index('--')] if '--' in argv else argv
    if '-h' in head or '--help' in head:
        print(__doc__.strip())
        return 0
    if argv and argv[0] in ('lock', 'log', 'order-check'):
        try:
            if argv[0] == 'lock':
                return run_lock(parse_lock(argv[1:]))
            if argv[0] == 'order-check':
                return run_order_check(parse_order_check(argv[1:]))
            return run_log(parse_log(argv[1:]))
        except (Refused, Stopped) as err:
            return refusal(err)
        except Usage as err:
            sys.stdout.flush()
            print(f'publication: {err}\n{USAGE}', file=sys.stderr)
            return 2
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
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        print(f'publication: {USAGE}', file=sys.stderr)
        return 2
    try:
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

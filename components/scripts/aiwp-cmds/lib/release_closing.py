"""release_closing: the closing check of a promotion, a production, a fix or a way down once published, as the
commands of today close one: publication.py check of each branch at its commit on the remote and on the local branch,
the tags on the remote, no way down pending, the working tree clean; each pending line said, and the repositories with
something pending returned (promotion_closing, flow_closing) or refused (production_closing, session_closing).

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import release_closing

    repos = [('projects/billing-api', '/srv/ws/projects/billing-api', 'v1.2.0-rc.1', sha)]
    missing = release_closing.promotion_closing(ctx, repos, ('qa', 'developer'), True)  # [] when nothing is pending
"""

import sys

from release_basics import TIMEOUT, captured, fetch, git, refuse, remote_tip


def promotion_closing(ctx, repos, branches, named, more=()):
    """The closing check of a promotion, a fix or a way down once its publications (and its requests) are done, as
    today's commands close one (flow_close_check): for each (path, src, tag words, commit) of repos, publication check
    of each of branches (a name: at the commit; a (name, sha) pair: at that sha) on the remote and on the local branch,
    the tags on the remote on the commit, and the working tree of src clean (a repository inside it and a submodule's
    commit are no change); more, other words of check (--down, --gone <branch>). Each pending line said, with the path
    when named. Returns the paths with something pending."""
    missing = []
    for path, src, tags, commit in repos:
        pairs = [(name, commit) if isinstance(name, str) else name for name in branches]
        words = ['check', src, '--flow', ctx.flow(src), '--local', '--clean',
                 *[w for name, sha in pairs for w in ('--branch', f'{name}={sha}')],
                 *[w for tag in tags.split() for w in ('--tag', f'{tag}={commit}')], *more]  # fmt: skip
        code, out, err = captured(ctx.pub(*words))
        if code == 0:
            continue
        for line in out.splitlines():
            if line.startswith('pending: '):
                print(f'pending: {path}: {line[len("pending: ") :]}' if named else line)
        sys.stderr.write(err)
        missing.append(path)
    return missing


def flow_closing(ctx, repos, branches, named, down=False, tags=None):
    """The part of today's closing check (flow_close_check) the publication's own leaves out, once a production, a fix
    with its way down, or a direct promotion is published: for each (path, src) of repos, each of branches the
    repository has, on its local branch at the commit the remote holds (fetched first; a remote that cannot be read is
    a pending line of the check), with down no way down pending, and the working tree of src clean (promotion_closing);
    tags, {src: (tag words, commit)}: those tags on the remote on that commit too (today's --tag). Returns the paths
    with something pending."""
    missing = []
    for path, src in repos:
        if git(src, 'remote', 'get-url', ctx.remote).returncode == 0:
            git(src, 'fetch', '-q', ctx.remote, timeout=TIMEOUT)
        pairs = [(name, tip) for name in branches if (tip := remote_tip(src, ctx.remote, name))]
        words, commit = (tags or {}).get(src, ('', ''))
        missing += promotion_closing(ctx, [(path, src, words if commit else '', commit)], pairs, named,
                                     ('--down',) if down else ())  # fmt: skip
    return missing


def production_closing(ctx, publish, closes):
    """The closing check of each repository of a production, published (publish) or closed (closes), as today's
    cycle_check: main, qa and developer on the local branches too, no way down pending, the checkout clean
    (flow_closing; the publications checked the remote, the tags and the branches gone). Something pending: refused
    naming the repositories, the order kept, and the same production again goes on from there."""
    produced = [(path, src) for path, src, *_rest in publish] + [(path, src) for path, src, _tag, _sha in closes]
    missing = flow_closing(ctx, produced, ('main', 'qa', 'developer'), True, down=True)
    if missing:
        refuse(f'the production stands, but the closing check found what is pending (above) in {" ".join(missing)}: '
               'settle it, and the promotion to main again goes on from where it stopped')  # fmt: skip


def session_closing(ctx, work, target, tags, commit):
    """The closing check of today's flow_closing after a promotion of the root (the order spent already, as today's):
    qa, developer and their tags at the commit; main, main and its tags at the commit it published (the commit, or the
    tip of main that took it by a pull request), and developer as the remote holds it with no way down pending, the
    check today's down made at the cycle close this same push now makes; each on the local branch too, the checkout
    clean. Something pending: its lines, "closing check: failed" and the refusal that says it (exit 1, the promotion
    standing and its order spent, as today's)."""
    root, more = ctx.root, ()
    branches = ['developer', 'qa']
    if target == 'main':
        fetch(root, ctx.remote, tags=False)
        tip = remote_tip(root, ctx.remote, 'main')
        if tip and git(root, 'merge-base', '--is-ancestor', commit, tip).returncode != 0:
            commit = tip
        branches, more = ['main', ('developer', remote_tip(root, ctx.remote, 'developer'))], ('--down',)
    if not promotion_closing(ctx, [(work, root, tags, commit)], branches, False, more):
        return
    print('closing check: failed')
    refuse(f'the promotion to {target} stands, published and its order spent, but the closing check found what is '
           'pending (above): settle it there')  # fmt: skip

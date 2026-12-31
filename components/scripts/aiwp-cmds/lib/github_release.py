"""github_release: the release a production leaves on GitHub, one per final tag it published, its notes the changelog's
sections of that publication: the section of the tag and every older one down to the version of the previous final tag
of its series that the tag holds (a changelog numbered by /changelog-update has dated sections no tag ever released).
The tag is on the remote already and is never made here (gh's --verify-tag). A repository that is not on GitHub, or a
gh that fails, is an attention line with the command that makes the release later: the promotion stands.

The profile turns it on: caller.publication.github_release, {"run": <argv with gh's interface>, "changelogs": {<series,
the prefix of a tag before its number, "" for any>: <changelog>}}. A tag of no series there gets no release; the tag of
an item (<item>/vX.Y.Z) reads <item>/<changelog>.

Use alone, with the folder lib/ on sys.path; ctx is a release_context.CallContext (or release.Context):

    import github_release

    text = github_release.notes(changelog_text, 'v1.2.0', '1.1.5')  # the sections after 1.1.5, '' without 1.2.0
    github_release.releases(ctx, [('projects/billing-api', '/srv/ws/projects/billing-api', 'v1.2.0')])
"""

import os
import re
import shlex
import subprocess

from release_basics import TIMEOUT, git

VERSION = re.compile(r'\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$')
# A line that starts a block of its own, never the rest of the paragraph or item above it.
BLOCK = re.compile(r'\s*(?:[-*+]\s|\d+[.)]\s|#|>|\||```|~~~|$)')
SECTION = re.compile(r'^##\s+\[?(\d+\.\d+\.\d+[^\]\s]*)\]?')


def unwrapped(lines):
    """The lines with each wrapped paragraph or item joined into one: GitHub shows a line break of a release's notes as
    a break, which the changelog's wrapping is not. A fenced block stays as it is."""
    out, fenced, joins = [], False, False
    for line in lines:
        fence = line.lstrip().startswith(('```', '~~~'))
        if joins and not fenced and not BLOCK.match(line):
            out[-1] = f'{out[-1].rstrip()} {line.strip()}'
            continue
        out.append(line)
        fenced = fenced != fence
        joins = not fence and bool(line.strip()) and not line.lstrip().startswith(('#', '|'))
    return out


def base(version):
    """(X, Y, Z) of a version, its pre-release left out."""
    return tuple(int(part) for part in re.match(r'(\d+)\.(\d+)\.(\d+)', version).groups())


def notes(text, tag, since=None):
    """The sections of a changelog a publication released, their wrapped lines joined; '' when the changelog has no
    section of the tag's version. since, the version of the previous final tag of its series: the tag's section and
    every older one above that version ('' for none: every older one). With no since, the tag's section and those that
    say they were published within it."""
    number = VERSION.search(tag)
    sections, name = [], None
    for line in text.splitlines():
        found = SECTION.match(line)
        if found or line.startswith('## '):
            name = found.group(1) if found else None
            sections.append((name, []))
        if sections:
            sections[-1][1].append(line)
    names = [name for name, _lines in sections]
    if not number or number.group() not in names:
        return ''
    start = names.index(number.group())
    if since is None:
        older = [lines for name, lines in sections[start + 1 :] if name and f'Published within {tag}.' in lines]
    else:
        older = []
        for name, lines in sections[start + 1 :]:
            if name and since and base(name) <= base(since):
                break
            if name:
                older.append(lines)
    return '\n\n'.join('\n'.join(unwrapped(lines)).strip() for lines in [sections[start][1], *older])


def previous_final(src, tag):
    """The version of the newest final tag of the tag's series (an item's own) that the tag holds and that is older
    than it; '' when there is none."""
    item, _, name = tag.rpartition('/')
    number = VERSION.search(name)
    if not number:
        return ''
    prefix = f'{item}/{name[: number.start()]}' if item else name[: number.start()]
    form = re.compile(re.escape(prefix) + r'(\d+\.\d+\.\d+)$')
    listed = git(src, 'tag', '--merged', f'refs/tags/{tag}^{{commit}}', '--list', f'{prefix}*').stdout
    own = base(number.group())
    found = [m.group(1) for m in map(form.match, listed.split()) if m and base(m.group(1)) < own]
    return max(found, key=base, default='')


def changelog_of(changelogs, tag):
    """The changelog of a tag, by its series (what comes before its number; "" takes any other), relative to the
    repository; None for a tag of no series there."""
    item, _, name = tag.rpartition('/')
    number = VERSION.search(name)
    path = changelogs.get(name[: number.start()], changelogs.get('')) if number else None
    return f'{item}/{path}' if path and item else path


def asked(src, words):
    """Runs a command of the release program in a repository, with no input and a time limit; (exit code, its first
    line of error, or of output)."""
    try:
        done = subprocess.run(words, cwd=src, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False,
                              timeout=TIMEOUT)  # fmt: skip
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, str(error)
    said = (done.stderr.strip() or done.stdout.strip()).splitlines()
    return done.returncode, said[0] if said else ''


def release(ctx, path, src, tag, changelog, run):
    """The release of one tag: left as it is when GitHub has it, else created with its notes, kept beside the log of
    the repository so the command of a failed one can be run again. Never refuses."""
    if asked(src, [*run, 'release', 'view', tag])[0] == 0:
        print(f'release: {path}: {tag} is on GitHub already')
        return
    text = notes(git(src, 'show', f'refs/tags/{tag}:{changelog}').stdout, tag, previous_final(src, tag))
    if not text:
        text = f'{tag}: see {changelog}.'
    folder = ctx.lock_dir(src)
    os.makedirs(folder, exist_ok=True)
    file = os.path.join(folder, f'release-{tag.replace("/", "_")}.md')
    with open(file, 'w', encoding='utf-8') as handle:
        handle.write(text + '\n')
    words = [*run, 'release', 'create', tag, '--verify-tag', '--title', tag, '--notes-file', file]
    code, said = asked(src, words)
    if code == 0:
        print(f'release: {path}: {tag} on GitHub {said}'.rstrip())
        return
    print(f'attention: no GitHub release of {tag} in {path}: {said or f"exit {code}"}; the promotion stands. '
          f'To make it: cd {shlex.quote(src)} && {shlex.join(words)}')  # fmt: skip


def releases(ctx, repos):
    """The release of each final tag of (path, src, tag words) of repos, as the profile says; nothing with no
    github_release in it, nor in a dry run."""
    given = ctx.publication.get('github_release')
    if not given or ctx.dry_run:
        return
    for path, src, tags in repos:
        for tag in tags.split():
            changelog = changelog_of(given['changelogs'], tag)
            if changelog:
                release(ctx, path, src, tag, changelog, ctx.profile.argv(given['run']))

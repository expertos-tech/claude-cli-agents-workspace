"""The tags a caller gives a publication, and the annotated tag objects it makes.

caller_tags() checks the tags a caller gives (--tag) for a commit, here and on the remote, before anything moves: the
same name on another commit, a lightweight tag or a tag object of another name refuses; make_tag() makes an annotated
tag object with no ref, its message from state.MESSAGES; tag_message() reads the subject of a tag object; tag_fields()
and tag_right() read and judge a tag object's headers.

Alone:

    from publication.tags import make_tag, tag_message
    obj = make_tag('/srv/acme', 'v1.2.0', '3f2a9c1...')
    print(tag_message('/srv/acme', obj))   # v1.2.0
"""

from .common import Refused, git, short
from .state import MESSAGES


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

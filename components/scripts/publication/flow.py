"""The inputs of a publication: the repository that publishes and the flow file it follows.

load_flow() reads and checks the flow file (its remote, or null for a repository with no remote; the chain of branches;
the tag templates; the changelog path; the notes ref of the proofs; the optional descent template) and returns it as a
dict, with flow['local'] true for a repository with no remote; check_repo() checks the repository; plan_identity() is
the identity of a proof plan, the sha256 of its content; tag_name() fills a tag template.

Alone:

    from publication.flow import check_repo, load_flow, tag_name
    check_repo('/srv/acme')
    flow = load_flow('/srv/acme', '/srv/acme-flow.json')
    print(flow['branches'], tag_name(flow['tags']['qa'], '1.2.0', 1))   # ['developer', 'qa', 'main'] v1.2.0-rc.1
"""

import hashlib
import json
import os
import re

from .common import Usage, git, ref_ok

LOCAL = 'local'  # the name of a flow with no remote ("remote": null), in every line in place of the remote


FLOW_KEYS = ('branches', 'changelog', 'proofs', 'remote', 'tags')
FLOW_OPTIONAL = ('descent',)  # keys a flow may leave out; without descent, every judgment of a way down as before


def check_repo(repo):
    """repo is a git repository."""
    if not os.path.isdir(repo):
        raise Usage(f'<repo> is not a folder: {repo}')
    git(repo, 'rev-parse', '--git-dir')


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


def tag_name(template, version, number):
    """The tag a template makes for a version and a number."""
    return template.replace('{version}', version).replace('{n}', str(number))

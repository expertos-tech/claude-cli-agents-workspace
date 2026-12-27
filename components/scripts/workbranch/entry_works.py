"""The works of a profile and their paths, <works>/<work>/<repository name>: the folder of a work and the
checks of its name (work_folder, check_work_name, given_work, default_work), its work branch paths (work_paths,
work_path, works), the name and the place of a repository's path under the profile's bases (base_of, place_of,
path_name, path_in, check_source), the kind and the remote URL of a repository (kind_of, remote_url), the request a
work records (request_prefix, request_of), and the name of a request a command is given (request_name, given_request).

A mixin of entry.Entry, whose methods it calls through self. Used alone, with the folder above ./workbranch/ on
sys.path (nothing runs on import): build the Profile and the Entry, then call:

    import argparse

    from workbranch.entry import Entry
    from workbranch.profile import Profile

    entry = Entry(Profile('/srv/acme/flow.json'), session=None, dry_run=True)
    print(entry.works(), entry.work_path('invoice-total'), entry.request_name('request:invoice-total.md'))
"""

import os
import time

from . import common, link, record, requests
from .entry_shared import NAME


class Works:
    """The works, their paths and names, and the name of a request a command is given."""

    # The works: <works>/<work>/<repository name>.

    def work_folder(self, work):
        """The folder of a work; common.Usage for a name that is no work name."""
        if not NAME.fullmatch(work or ''):
            raise common.Usage(f'not a work name: {work!r}')
        return os.path.join(self.profile.works, work)

    def check_work_name(self, work):
        """common.Usage for a work name the profile's work_name pattern does not match (none: nothing checked). Only
        for a name a caller gives or open makes: a folder found in the works is listed whatever its name."""
        rule = self.profile.work_name
        if rule['pattern'] is not None and not rule['pattern'].fullmatch(work or ''):
            raise common.Usage(f'<work> must match {rule["source"]}: {work}')

    def given_work(self, args):
        """Checks the <work> a command is given against the profile's work_name pattern, before the command runs:
        the work part of <work>/<path name>, index --work, and the target of leave when it is no absolute path."""
        work = getattr(args, 'work', None)
        if args.command == 'leave' and not os.path.isabs(args.target):
            work = args.target
        if work and args.command != 'open':
            self.check_work_name(work.partition('/')[0])

    def default_work(self, branch):
        """The work name of open with no --work: the branch's slug ("/" written "-"), with the local date before it
        (<yyyy-mm-dd>-<slug>) when the profile's work_name default is date-slug."""
        slug = branch.split('/', 1)[-1].replace('/', '-')
        if self.profile.work_name['default'] == 'date-slug':
            return f'{time.strftime("%Y-%m-%d")}-{slug}'
        return slug

    def work_paths(self, work):
        """The work branch paths of a work, in name order: the folders of it holding a .git; common.Refused when it
        has none."""
        folder = self.work_folder(work)
        if not os.path.isdir(folder):
            raise common.Refused(f'no work {work} in {self.profile.works}')
        found = [os.path.join(folder, name) for name in sorted(os.listdir(folder))
                 if os.path.lexists(os.path.join(folder, name, '.git'))]  # fmt: skip
        if not found:
            raise common.Refused(f'{folder} holds 0 work branch paths, one is expected')
        return found

    def work_path(self, spec):
        """The one work branch path a command names: <work>, for a work of one path, or <work>/<path name>.
        common.Usage for <work> when the work holds several paths (naming them); common.Refused when the work or the
        path named is not there."""
        work, _, name = spec.partition('/')
        found = self.work_paths(work)
        if name:
            if not NAME.fullmatch(name):
                raise common.Usage(f'not a path name: {name!r}')
            path = os.path.join(self.work_folder(work), name)
            if path not in found:
                raise common.Refused(f'no path {name} in the work {work}')
            return path
        if len(found) > 1:
            names = ', '.join(os.path.basename(path) for path in found)
            raise common.Usage(f'the work {work} holds several paths ({names}): name one, {work}/<path name>')
        return found[0]

    def base_of(self, repo):
        """The first base folder of the profile holding the repository (the folder itself included), or None."""
        return self.place_of(repo)[0]

    def place_of(self, repo, itself=True):
        """Where a repository is under the profile's bases: (the first base folder holding it, its path relative to
        that folder), or (None, None). itself: a base folder holds itself, as "."; False: only what is inside. The
        place it was given at counts first (a symbolic link of a base folder is there, wherever it points), then its
        real path."""
        bases = self.profile.bases or []
        for given, resolve in ((os.path.abspath(repo), os.path.abspath), (os.path.realpath(repo), os.path.realpath)):
            for base in bases:
                rel = os.path.relpath(given, resolve(self.profile.path(base)))
                if rel == os.pardir or rel.startswith(os.pardir + os.sep) or (rel == os.curdir and not itself):
                    continue
                return base, rel
        return None, None

    def remote_url(self, repo):
        """The URL of the profile's remote in a repository, and the attention line of a repository with none: (url,
        line). With no remote of that name the remote is the repository itself, its physical path, so its branch is
        pushed to it and judged on its local branches; line None when it has the remote."""
        url = common.out(repo, 'remote', 'get-url', self.profile.remote, check=False)
        if url:
            return url, None
        return common.physical(repo), (f'attention: {repo} has no remote; the branch is pushed to {repo} itself, not '
                                       f'off the machine')  # fmt: skip

    def kind_of(self, repo):
        """The kind the git flow is given for a repository: the profile's kinds for the first base folder holding
        it, else the profile's kind."""
        kinds = self.profile.kinds or {}
        return kinds.get(self.base_of(repo), self.profile.kind) if kinds else self.profile.kind

    def path_name(self, repo):
        """The name of the work branch path of a repository. With no bases in the profile: the name of its real
        path. With bases: the root itself is named by the root's folder name; another repository by the place it was
        given at, relative to the first base folder that holds it (inside it, not the folder itself; place_of), each
        "/" written "--"; common.Refused when no base folder holds it."""
        real = os.path.realpath(repo)
        bases = self.profile.bases
        if bases is None or real == os.path.realpath(self.profile.root):
            return os.path.basename(real)
        rel = self.place_of(repo, itself=False)[1]
        if rel:
            return rel.replace(os.sep, '--')
        raise common.Refused(f'refused: {repo} is under no base folder of the profile ({", ".join(bases)})')

    def path_in(self, folder, repo):
        """The path of a repository in a work folder: the one there whose record names it as its source (a legacy
        record adopted first), whatever its folder name (the one of path_name first, when several do); with none, the
        path of path_name, which may not exist yet. common.Refused as path_name."""
        wanted = os.path.join(folder, self.path_name(repo))
        try:
            found = self.work_paths(os.path.basename(folder))
        except common.Refused:
            return wanted
        for path in sorted(found, key=lambda path: path != wanted):
            try:
                source = record.read(path).get('source')
            except common.Refused:
                continue
            if source and os.path.realpath(source) == os.path.realpath(repo):
                return path
        return wanted

    def check_source(self, path, repo):
        """With bases in the profile: common.Refused when the path exists and its record names another repository
        (its source) than repo; nothing is changed."""
        if self.profile.bases is None or not os.path.lexists(os.path.join(path, '.git')):
            return
        try:
            source = record.read(path).get('source')
        except common.Refused:
            return
        if source and os.path.realpath(source) != os.path.realpath(repo):
            raise common.Refused(f'refused: {os.path.basename(path)} is the path of {source}, not of {repo}')

    def works(self):
        """The work branch paths of the folder of the works, sorted by work, then by path name: [(work, path)]."""
        if not os.path.isdir(self.profile.works):
            return []
        found = []
        for name in sorted(os.listdir(self.profile.works)):
            if not NAME.fullmatch(name) or not os.path.isdir(os.path.join(self.profile.works, name)):
                continue
            try:
                found += [(name, path) for path in self.work_paths(name)]
            except common.Refused:
                continue
        return found

    def request_prefix(self):
        """The prefix a work records its request under (<data root name>/<requests>/<doing>), or None with no
        requests in the profile."""
        if self.profile.data_root is None or self.profile.statuses is None:
            return None
        statuses = self.profile.statuses
        return f'{os.path.basename(self.profile.data_root["abs"])}/{statuses.requests}/{statuses.doing}'

    def request_of(self, work):
        """The name of the request a work records, or None."""
        prefix = self.request_prefix()
        line = link.recorded(self.work_folder(work), prefix) if prefix else None
        return os.path.splitext(os.path.basename(line))[0] if line else None

    @staticmethod
    def request_name(text):
        """The name of a request given as <name>, <name>.md, request:<name> or request:<name>.md; common.Usage for
        anything else."""
        return requests.item_form(text)[1]

    def given_request(self, text):
        """The name of the request start and open --request are given: a form of request_name, or the path (absolute,
        or relative to the current folder) of its file in the to do or doing folder of the data root (where the index
        configuration places it). common.Usage for a path in neither; common.Refused when the request the index holds
        is in another status than the folder of the path."""
        if not requests.is_path(text):
            name = self.request_name(text)
            if name == requests.README.removesuffix(requests.SUFFIX):
                raise common.Usage(f'a request is given by its name, never {name}: {text!r}')
            return name
        data, statuses, index_py = self.profile.requests_layout()
        templates = requests.file_templates(statuses, self.profile.index_config)
        found = requests.request_at(os.path.abspath(text), data['abs'], templates)
        if found is None:
            folders = ', '.join(f'{os.path.dirname(t)}/' for _, t in sorted(templates.items()))
            raise common.Usage(f'not a request file of the data root ({folders}): {text!r}')
        name, status, folder = found
        if name == requests.README.removesuffix(requests.SUFFIX):
            raise common.Usage(f'a request is given by its name, never {name}: {text!r}')
        code, item, _ = requests.show(index_py, data['abs'], f'request:{name}', self.profile.index_args)
        if code == 0 and item.get('status') != status:
            raise common.Refused(f'request:{name} is {item.get("status")} ({item.get("path")}), not in {folder}/; '
                                 f'nothing was created')  # fmt: skip
        return name

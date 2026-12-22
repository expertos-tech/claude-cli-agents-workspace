"""What a fixture holds after a call: of every repository below its folder, HEAD, the refs (with the commits behind
them), its own configuration, its status, its hooks and the files of its work tree; and the files outside
every repository. Read only: git is asked with no lock and with no configuration but the repository's own."""

import os
import subprocess

FORMAT = '%(refname)%00%(objectname)%00%(objecttype)'
LOG = '%H%x00%P%x00%T%x00%B%x01'
# Bytecode, wherever it is kept: __pycache__, and the cache of the workspace's scripts below .work/.
SKIPPED = ('__pycache__', os.path.join('.work', 'cache', 'python'))


class Snapshot:
    """The reading of one fixture folder into a store."""

    def __init__(self, store, path=None):
        """Keeps the store and the PATH git is looked up on (the one the runner was started with: a scenario may run
        with a PATH that has no git)."""
        self.store = store
        self.env = {name: value for name, value in os.environ.items() if not name.startswith('GIT_')}
        self.env.update(GIT_OPTIONAL_LOCKS='0', GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', LC_ALL='C')
        if path:
            self.env['PATH'] = path

    def git(self, *words, data=None):
        """(exit code, output bytes) of a git command; the code is 127 when git cannot start."""
        try:
            done = subprocess.run(['git', *words], env=self.env, input=data, capture_output=True, check=False)
        except OSError:
            return 127, b''
        return done.returncode, done.stdout

    def take(self, top):
        """{"repositories": {<relative path>: ...}, "files": {<relative path>: <blob>}} of the folder."""
        found = {'repositories': {}, 'files': {}}
        self.folder(top, top, found, found['files'], top)
        return found

    def folder(self, top, folder, found, files, base):
        """Reads one folder: a repository of its own, or files of the owner it was reached from (below base)."""
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            files[os.path.relpath(folder, base) + '/'] = 'unreadable'
            return
        if '.git' in names:
            files, base = {}, folder
            found['repositories'][os.path.relpath(folder, top)] = self.repository(folder, files)
            names.remove('.git')
        elif {'HEAD', 'objects', 'refs'} <= set(names):
            found['repositories'][os.path.relpath(folder, top)] = self.repository(folder, None)
            return
        for name in names:
            path = os.path.join(folder, name)
            if os.path.isdir(path) and not os.path.islink(path):
                if name not in SKIPPED and not path.endswith(os.sep + SKIPPED[1]):
                    self.folder(top, path, found, files, base)
            else:
                files[os.path.relpath(path, base)] = self.store.file(path)

    def repository(self, folder, files):
        """One repository; files is the mapping its work tree fills later, None for a bare one."""
        gitdir = os.path.join(folder, '.git') if files is not None else folder
        words = [f'--git-dir={gitdir}'] + ([f'--work-tree={folder}'] if files is not None else [])
        entry = {'bare': files is None, 'head': '', 'refs': {}, 'config': [], 'hooks': {}, 'status': []}
        if files is not None:
            entry['files'] = files
        code, out = self.git(*words, 'for-each-ref', f'--format={FORMAT}')
        if code != 0:
            entry['broken'] = True
            return entry
        try:
            with open(os.path.join(gitdir, 'HEAD'), encoding='utf-8') as handle:
                entry['head'] = handle.read().strip()
        except OSError:
            entry['head'] = 'elsewhere'
        for line in out.decode('utf-8', 'replace').splitlines():
            ref, sha, kind = line.split('\0')
            entry['refs'][ref] = sha
            if kind == 'tag':
                self.tag(words, sha)
        code, out = self.git(*words, 'config', '--local', '--list')
        entry['config'] = out.decode('utf-8', 'replace').splitlines()
        if files is not None:
            code, out = self.git(*words, '-C', folder, 'status', '--porcelain', '--untracked-files=all')
            entry['status'] = out.decode('utf-8', 'replace').splitlines() if code == 0 else [f'exit {code}']
        hooks = os.path.join(gitdir, 'hooks')
        if os.path.isdir(hooks):
            entry['hooks'] = {name: self.store.file(os.path.join(hooks, name)) for name in sorted(os.listdir(hooks))
                              if not name.endswith('.sample')
                              and os.access(os.path.join(hooks, name), os.X_OK)}  # fmt: skip
        detached = entry['head'] if entry['head'] and not entry['head'].startswith('ref:') else ''
        self.commits(words, [*entry['refs'].values(), detached])
        return entry

    def tag(self, words, sha):
        """Keeps an annotated tag: its message and the object it names."""
        if self.store.has('tag', sha):
            return
        _, out = self.git(*words, 'cat-file', 'tag', sha)
        head, _, message = out.decode('utf-8', 'replace').partition('\n\n')
        self.store.put(
            'tag', sha, {'object': head.splitlines()[0].partition(' ')[2] if head else '', 'message': message}
        )

    def commits(self, words, tips):
        """Keeps every commit the tips reach, with its tree and the blobs of it."""
        tips = sorted({tip for tip in tips if tip and tip != 'elsewhere' and not self.store.has('commit', tip)})
        if not tips:
            return
        _, out = self.git(*words, 'log', f'--format={LOG}', *tips, '--')
        for record in out.decode('utf-8', 'replace').split('\x01'):
            fields = record.strip('\n').split('\0')
            if len(fields) != 4 or self.store.has('commit', fields[0]):
                continue
            sha, parents, tree, message = fields
            self.tree(words, tree)
            self.store.put('commit', sha, {'parents': parents.split(), 'tree': tree, 'message': message.strip()})

    def tree(self, words, tree):
        """Keeps a tree, {<path>: [<mode>, <blob>]}, and its blobs."""
        if self.store.has('tree', tree):
            return
        _, out = self.git(*words, 'ls-tree', '-r', '-z', tree)
        files = {}
        for line in out.decode('utf-8', 'replace').split('\0'):
            if line:
                facts, _, path = line.partition('\t')
                mode, _, blob = facts.split()
                files[path] = [mode, blob]
        self.blobs(words, sorted({blob for mode, blob in files.values() if mode != '160000'}))
        self.store.put('tree', tree, files)

    def blobs(self, words, names):
        """Keeps the content of blobs, asked at once."""
        missing = [name for name in names if not self.store.has('blob', name)]
        if not missing:
            return
        _, out = self.git(*words, 'cat-file', '--batch', data=''.join(f'{name}\n' for name in missing).encode())
        at = 0
        while at < len(out):
            end = out.index(b'\n', at)
            head = out[at:end].split()
            if len(head) != 3:
                at = end + 1
                continue
            size = int(head[2])
            self.store.write('blob', head[0].decode(), out[end + 1 : end + 1 + size])
            at = end + 2 + size

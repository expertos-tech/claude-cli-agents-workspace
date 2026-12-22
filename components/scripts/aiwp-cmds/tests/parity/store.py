"""The objects of a scenario's two runs, each kept once by its own name: blobs, trees, commits and tags of its
repositories, and the files of its folders (as git names a blob)."""

import hashlib
import json
import os

BIG = 1_000_000


class Store:
    """A folder of objects: <kind>-<name>."""

    def __init__(self, folder):
        """Keeps the folder, made when missing."""
        self.folder = folder
        os.makedirs(folder, exist_ok=True)

    def path(self, kind, name):
        """The file of an object."""
        return os.path.join(self.folder, f'{kind}-{name}')

    def has(self, kind, name):
        """Whether an object is kept."""
        return os.path.exists(self.path(kind, name))

    def write(self, kind, name, data):
        """Keeps the bytes of an object, whole or not at all."""
        target = self.path(kind, name)
        if os.path.exists(target):
            return
        temp = f'{target}.{os.getpid()}'
        with open(temp, 'wb') as handle:
            handle.write(data)
        os.replace(temp, target)

    def read(self, kind, name):
        """The bytes of an object."""
        with open(self.path(kind, name), 'rb') as handle:
            return handle.read()

    def put(self, kind, name, value):
        """Keeps a JSON value."""
        self.write(kind, name, json.dumps(value).encode())

    def get(self, kind, name):
        """A JSON value."""
        return json.loads(self.read(kind, name))

    def names(self, kind):
        """The names of the objects of a kind."""
        return [entry[len(kind) + 1 :] for entry in os.listdir(self.folder)
                if entry.startswith(kind + '-') and '.' not in entry]  # fmt: skip

    def file(self, path):
        """Keeps a file (its content, up to BIG) and returns its blob name: link:<target>, or unreadable."""
        try:
            if os.path.islink(path):
                return f'link:{os.readlink(path)}'
            if not os.path.isfile(path):
                return 'special'
            with open(path, 'rb') as handle:
                data = handle.read()
        except OSError:
            return 'unreadable'
        name = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
        if len(data) <= BIG:
            self.write('blob', name, data)
        return name

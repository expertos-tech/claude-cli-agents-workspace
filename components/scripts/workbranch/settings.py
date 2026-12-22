"""The Claude Code setting "language" carried from a settings file into a work branch path.

A person's preferred language lives in a settings file outside git (for example .claude/settings.local.json of a
folder). copy_language writes it into the same kind of file of a work branch path: keeping every other key there,
never replacing a language that file has, and only when git ignores that file in the path (a file git would commit is
never written). Every place comes as a parameter: the source file, the path and the file's place in it.
"""

import json
import os
import tempfile

from . import common

MAX_READ = 1_000_000


def read_object(path):
    """The JSON object of a file, or None when it cannot be read, is malformed or is not an object."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.loads(handle.read(MAX_READ))
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def has_language(data):
    """Whether a settings object holds "language" as a non-empty string."""
    value = data.get('language') if isinstance(data, dict) else None
    return isinstance(value, str) and value.strip() != ''


def language_of(path):
    """The "language" of a settings file, stripped, or '' when it has none (or is no JSON object)."""
    data = read_object(path)
    return data['language'].strip() if has_language(data) else ''


def write_atomically(target, data):
    """Writes the settings object to target through a temporary file of the same folder and a rename."""
    folder = os.path.dirname(target)
    handle_fd, temp = tempfile.mkstemp(dir=folder, prefix='.' + os.path.basename(target) + '.')
    try:
        with os.fdopen(handle_fd, 'w', encoding='utf-8') as handle:
            handle.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, target)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def copy_language(source, path, rel, label=None):
    """Copies the "language" of the settings file source into <path>/<rel> (rel: the settings file's place in the
    path, e.g. .claude/settings.local.json). Returns the line to show, or None when there was nothing to do (source
    with no language, or the path's file has a language already). Never raises for a file it cannot use: the line
    says what was left as it was. label: how the line names source (default: its path)."""
    root_data = read_object(source)
    if not has_language(root_data):
        return None
    language = root_data['language']
    shown = ''.join(c if c.isprintable() else '?' for c in language)
    target = os.path.join(path, rel)
    folder = os.path.dirname(target)
    where = f'{rel} of the clone'
    ignored = common.git(path, 'check-ignore', '-q', '--', rel, check=False).returncode == 0
    if not ignored:
        return f'attention: the preferred language was not copied: git does not ignore the {where}'
    if os.path.islink(folder) or (os.path.exists(folder) and not os.path.isdir(folder)):
        shown_folder = os.path.dirname(rel) or '.'
        return f'attention: the preferred language was not copied: {shown_folder} of the clone is not a folder'
    data = {}
    if os.path.lexists(target):
        data = read_object(target) if os.path.isfile(target) and not os.path.islink(target) else None
        if data is None:
            return f'attention: the {where} is not a JSON object: left as it is, without the preferred language'
        if has_language(data):
            return None
    data['language'] = language
    try:
        os.makedirs(folder, exist_ok=True)
        write_atomically(target, data)
    except OSError as error:
        return f'attention: the preferred language was not copied into the clone ({error})'
    return f'language: {shown} (from the root {label or source})'

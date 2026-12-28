"""The folder the tests of aiwp-cmds write their throwaway folders in: TMPDIR, which whoever runs them gives, required,
with no fallback, an existing folder outside the components' folder (the folder above ./aiwp-cmds/) and under no
.work/clones/ folder (the parity harness takes a commit there for one of a work's). Imported first by
every module of these tests that writes a folder; it holds no test, and its name does not start with test_, so
discovery never takes it for tests. Anything else stops the run with exit 2, naming TMPDIR. git stops at that folder
(GIT_CEILING_DIRECTORIES), so a folder of the tests is no repository even when TMPDIR lies in a git work tree."""

import os
import sys
import tempfile

COMPONENTS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def scratch(holder):
    """The folder the tests write their throwaway folders in: TMPDIR, required, with no fallback, an existing folder
    outside holder (the folder of these tests' code). Anything else stops the run with exit 2, naming TMPDIR."""
    given = os.environ.get('TMPDIR', '')
    if not given or not os.path.isdir(given):
        print(f'usage: TMPDIR={given}: set it to an existing folder outside {holder} (no fallback)', file=sys.stderr)
        sys.exit(2)
    real = os.path.realpath(given)
    if (real + os.sep).startswith(os.path.realpath(holder) + os.sep):
        print(f'usage: TMPDIR={given}: inside {holder}', file=sys.stderr)
        sys.exit(2)
    if f'{os.sep}.work{os.sep}clones{os.sep}' in real + os.sep:
        print(
            f'usage: TMPDIR={given}: under a .work/clones/ folder, where the parity harness takes every commit,'
            ' merge, push and rebase for one of a work (parity/suite.py, GIT)',
            file=sys.stderr,
        )
        sys.exit(2)
    tempfile.tempdir = real
    return real


FOLDER = scratch(COMPONENTS)
# git never walks up out of that folder: a git command in a folder of the tests that is no repository fails ("not a git
# repository") instead of reaching the repository holding TMPDIR. Absolute and real, as git compares it with the real
# current folder; added to the ceilings the caller set, never in their place.
os.environ['GIT_CEILING_DIRECTORIES'] = ':'.join(
    [FOLDER] + [p for p in os.environ.get('GIT_CEILING_DIRECTORIES', '').split(':') if p and p != FOLDER]
)

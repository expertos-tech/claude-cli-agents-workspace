"""Whether the recording of a scenario still says what a run would say now, so it is judged again and never run again:
the same static key (the base, the modules that record and repo-marks, the side's facts, and the closure of the
assembled suite from the run of the scenario), and every file of the new command and its components the new variant
read, and every folder it listed, as they were (reads.py). A recording whose reads are unknown ("all") depends on every
file. A failed recording that is fresh is judged again, not run (parity.py)."""

import json
import os

from . import closure, lab, reads, suite, trees


def recording_key(base, harness, marks):
    """What every recording depends on beside its own suite and reads: the base, the modules of the harness that record
    (lab.RECORDING, in harness) and the files of repo-marks (marks), which keeps the worlds."""
    pairs = [('base', base.encode())]
    pairs += [(f'harness/{name}', lab.read(os.path.join(harness, f'{name}.py'))) for name in lab.RECORDING]
    pairs += [(f'repo-marks/{name}', lab.read(os.path.join(marks, name))) for name in lab.files_below(marks)]
    return lab.digest(pairs)


def static_key(made_of, facts, entry, text, groups, folder):
    """The static key of a scenario: made_of (recording_key), the side's facts and the entry's marks, and the closure of
    its assembled suite (text, with groups/, the lab folder written alike) from the run of the scenario: the code
    outside every function and each function that run reaches by name. A helper no run of it reaches stales nothing."""
    said = json.dumps({'entry': {k: entry.get(k) for k in ('mirror', 'real_docker')}, 'side': facts}, sort_keys=True)
    digest, _words = closure.of(f'{text}\n{groups}'.replace(folder, '<lab>'), suite.TEST)
    return lab.digest([('lab', made_of.encode()), ('closure', digest.encode()), ('facts', said.encode())])


def dependencies(found, digests):
    """What done.json keeps of the reads of a run: "reads" (what reads.collect found, or "all") and "everything", the
    digest of the whole map, for a run whose reads are unknown."""
    return {'reads': found, 'everything': trees.everything(digests)}


def is_fresh(folder, key, digests):
    """Whether the recording in folder (done.json) is whole and still holds: made with key, no variant past its limit or
    without its world, and what it read as digests (trees.current) has it now."""
    done = lab.read_json(os.path.join(folder, 'done.json')) or {}
    if done.get('key') != key or 'reads' not in done:
        return False
    if any(run.get('timeout') or run.get('world') for run in done.get('runs', {}).values()):
        return False
    found = done['reads']
    if found == 'all':
        return done.get('everything') == trees.everything(digests)
    if any(digests.get(rel) != digest for rel, digest in found.get('files', {}).items()):
        return False
    return all(reads.names_of(digests, rel) == names for rel, names in found.get('folders', {}).items())

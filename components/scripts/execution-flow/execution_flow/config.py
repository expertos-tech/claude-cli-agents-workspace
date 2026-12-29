"""The lists and the limits of the program, from config.json beside this package: what a person may read and change with
no code. A key that is missing stops the program: nothing is assumed.

Example:
    section("tests")["folders"]                 # ["test", "tests", ...]
    any_of(section("tests")["files"]).search("a.spec.ts")
"""

import functools
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@functools.cache
def read(name):
    """A JSON file beside this package."""
    with open(os.path.join(HERE, name), encoding='utf-8') as file:
        return json.load(file)


def section(name):
    """A section of config.json."""
    return read('config.json')[name]


@functools.cache
def _compiled(patterns, before, after, flags):
    return re.compile(f'{before}(?:{"|".join(patterns)}){after}', flags)


def any_of(patterns, before='', after='', flags=0):
    """One pattern that is any of these, between before and after."""
    return _compiled(tuple(patterns), before, after, flags)

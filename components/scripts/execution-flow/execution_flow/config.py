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

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.json')


@functools.cache
def section(name):
    """A section of the file."""
    with open(PATH, encoding='utf-8') as file:
        return json.load(file)[name]


@functools.cache
def _compiled(patterns, before, after, flags):
    return re.compile(f'{before}(?:{"|".join(patterns)}){after}', flags)


def any_of(patterns, before='', after='', flags=0):
    """One pattern that is any of these, between before and after."""
    return _compiled(tuple(patterns), before, after, flags)

"""The tables of cases of the tests, from cases.json: each name is a test, each row a case of it."""

import json
import os


def cases(name):
    """The rows of a test."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cases.json'), encoding='utf-8') as file:
        return json.load(file)[name]

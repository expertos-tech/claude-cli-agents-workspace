"""The next request to run: of the same application as the work that ended, else of its group of projects, and never of
another subject.

The groups are the person's, in the custom layer: {"<group>": ["<project>", ...]}. A project in no group is its own.

Example:
    of(side, "billing-web")  # "add-export: the invoices as CSV (/request add-export)"
"""

import json
import os
import sys

from .side import SideError, said


def group_of(side, focus):
    """(the group of a project, its projects)."""
    path = side.path(side.config['custom'], 'project-groups.json')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as file:
            for group, projects in json.load(file).items():
                if focus in projects:
                    return group, projects
    return focus, [focus]


def of(side, focus):
    """The next one of the application, else of its group, in the order of the index, as a line for the person."""
    group, projects = group_of(side, focus)
    aliases = [part for project in projects if project != group for part in ('--group-alias', f'{project}={group}')]
    line = [sys.executable, '-I', '-B', side.path(side.config['index']), '--root', side.path(side.config['custom'])]
    done = side.run(*line, *aliases, 'next', group, '--all', '--json')
    if done.returncode:
        raise SideError(said(done))
    items = [item for entry in json.loads(done.stdout) for item in entry['items']]
    if not items:
        return f'no request ready in {group} ({", ".join(projects)})'
    item = next((one for one in items if one.get('focus') == focus), items[0])
    where = '' if item.get('focus') == focus else f', of {item.get("focus", group)}'
    return f'{item["name"]}{where}: {item.get("summary", "")} (/request {item["name"]})'

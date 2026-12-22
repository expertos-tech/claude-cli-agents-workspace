"""Tests of index/reached.py through the entry: reached, its output and exit codes."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures'))
import support
from support import git


class ReachedTest(support.Case):
    """The items of the status below whose recorded commits the repositories named hold."""

    def setUp(self):
        """The data root's repository (billing-api) with two commits, and a second repository, tax-api."""
        super().setUp()
        self.first = git(self.repo, 'rev-parse', 'HEAD')
        self.write('app.txt', 'one\n')
        self.second = self.commit('feat: one')
        self.tax = os.path.join(self.base, 'tax-api')
        os.makedirs(self.tax)
        git(self.tax, 'init', '-q', '-b', 'developer')
        git(self.tax, 'commit', '-q', '--allow-empty', '-m', 'chore: first commit')
        self.tax_sha = git(self.tax, 'rev-parse', 'HEAD')

    def repos(self, *pairs):
        """The repos field of (name, sha) pairs, as JSON."""
        return json.dumps([{'name': name, 'sha': sha} for name, sha in pairs])

    def test_reached(self):
        """Only the items of the status below (qa for main) whose every recorded commit the rev of its repository
        holds; the own repository by its name, another by its path."""
        self.place('request:a', 'qa', repos=self.repos(('billing-api', self.first)))
        self.place('request:b', 'qa', repos=self.repos(('billing-api', self.first), ('tax-api', self.tax_sha)))
        self.place('request:c', 'qa', repos=self.repos(('billing-api', self.second)))
        self.place('request:d', 'qa')
        self.place('request:e', 'dev', repos=self.repos(('billing-api', self.first)))
        self.commit('chore(requests): in qa')
        rev = self.first
        self.assertEqual(self.ok_more('reached', 'main', '--at', f'billing-api={rev}'), 'request:a\n')
        self.assertEqual(self.ok_more('reached', 'main', '--at', f'billing-api={rev},{self.tax}=developer'),
                         'request:a\nrequest:b\n')  # fmt: skip
        out = self.ok_more('reached', 'main', '--at', f'billing-api={self.second}')
        self.assertEqual(out, 'request:a\nrequest:c\n')
        self.assertEqual(self.ok_more('reached', 'qa', '--at', f'billing-api={rev}'), 'request:e\n')
        self.assertEqual(self.ok_more('reached', 'main', '--at', f'{self.repo}={rev}'), 'request:a\n')

    def test_json_and_repo_name(self):
        """--json: {"items": [...]} with the whole items; --repo-name: the own repository's name as its items record
        it."""
        self.place('request:a', 'qa', repos=self.repos(('billing', self.first)))
        self.commit('chore(requests): in qa')
        out = self.ok_more('--repo-name', 'billing', 'reached', 'main', '--at', f'billing={self.first}', '--json')
        got = json.loads(out)
        self.assertEqual([i['name'] for i in got['items']], ['a'])
        self.assertEqual(got['items'][0]['repos'], [{'name': 'billing', 'sha': self.first}])
        self.assertEqual(self.ok_more('reached', 'main', '--at', f'billing-api={self.first}', '--json'),
                         '{"items": []}\n')  # fmt: skip

    def test_left_and_why(self):
        """--left: after the items reached, each other item of the status below with why it stays, sorted; --json
        gives them as "left"; with no --left the output is as before."""
        self.place('request:a', 'qa', repos=self.repos(('billing-api', self.first)))
        self.place('request:b', 'qa', repos=self.repos(('billing-api', self.second)))
        self.place('request:c', 'qa', repos=self.repos(('tax-api', self.tax_sha)))
        self.place('request:d', 'qa')
        self.commit('chore(requests): in qa')
        at = f'billing-api={self.first}'
        self.assertEqual(self.ok_more('reached', 'main', '--at', at), 'request:a\n')
        self.assertEqual(
            self.ok_more('reached', 'main', '--at', at, '--left').splitlines(),
            [
                'request:a',
                f'request:b stays: billing-api at {self.first[:12]} does not hold its commit {self.second[:12]}',
                f'request:c stays: --at names no tax-api, where its commit {self.tax_sha[:12]} is',
                'request:d stays: it records no commit (repos)',
            ],
        )
        got = json.loads(self.ok_more('reached', 'main', '--at', at, '--left', '--json'))
        self.assertEqual([i['name'] for i in got['items']], ['a'])
        self.assertEqual([entry['item'] for entry in got['left']], ['request:b', 'request:c', 'request:d'])

    def test_in_a_commit(self):
        """--in <commit>: the index as that commit holds it, whatever the files on disk hold; a rev that is no
        commit: exit 2."""
        self.place('request:a', 'qa', repos=self.repos(('billing-api', self.first)))
        held = self.commit('chore(requests): in qa')
        self.ok_more('move', 'request:a', 'main')
        self.commit('chore(requests): promote 1 requests to main')
        at = f'billing-api={self.first}'
        self.assertEqual(self.ok_more('reached', 'main', '--at', at), '')
        self.assertEqual(self.ok_more('reached', 'main', '--at', at, '--in', held), 'request:a\n')
        self.assertEqual(self.ok_more('reached', 'main', '--at', at, '--in', 'HEAD^'), 'request:a\n')
        self.fails(2, '--in: not a commit: v9', 'reached', 'main', '--at', at, '--in', 'v9')

    def test_errors(self):
        """No --at, a malformed pair, a repository that is none, a rev it lacks, a name twice, a status with none
        below it or of no kind: exit 2."""
        self.fails(2, 'reached needs --at', 'reached', 'main')
        self.fails(2, '--at: not <repository>=<rev>: billing-api', 'reached', 'main', '--at', 'billing-api')
        self.fails(2, '--at: nowhere is neither billing-api nor a git repository', 'reached', 'main', '--at',
                   'nowhere=HEAD')  # fmt: skip
        self.fails(2, '--at: billing-api has no commit v9', 'reached', 'main', '--at', 'billing-api=v9')
        self.fails(2, '--at: billing-api is given twice', 'reached', 'main', '--at',
                   f'billing-api=HEAD,{self.repo}=HEAD')  # fmt: skip
        self.fails(2, 'to-do is no status after another of any kind', 'reached', 'to-do', '--at', 'billing-api=HEAD')
        self.fails(2, 'busy is no status after another', 'reached', 'busy', '--at', 'billing-api=HEAD')
        self.fails(2, 'wrong arguments for reached', 'reached', '--at', 'billing-api=HEAD')


if __name__ == '__main__':
    unittest.main()

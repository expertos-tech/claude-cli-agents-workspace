"""Unit tests of scripts/session-index.py, the SessionStart hook of the rules index and of the `@` pointers
(product-urgent-fixes BR-21, AC-23, AC-24), on throwaway workspaces with invented rules (acme, billing-api).
"""

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('session_index_under_test', SCRIPTS / 'session-index.py')
si = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(si)

CONVENTION = (
    'A line that holds only `@<path>`, in a rule or a skill,\n'
    'points at a file to read in full. An `@` inside a sentence or a code block is not a pointer.'
)
AGENTS = f"""# AGENTS.md

Prose with `@types/node` and @acme in a sentence.

## Pointers

{CONVENTION}

```text
@rules/inside-a-code-block.md
## Not a heading inside a code block
```

## Reference

Read one of these only when the task needs it.

| File | Read before |
| --- | --- |
| `rules/git.md` | a commit, the gate, or closing a wave |
| `rules/review.md` | the review of the gate |
| `rules/frontend.md`, `rules/billing.md` | a billing-api screen |

| File | Loads with |
| --- | --- |
| `rules/git.md` | `.git` hooks |
| `rules/quality.md` | code |
"""
LAYER = """@AGENTS.md

---

## Ignore from the product index

- `rules/frontend.md`: no UI here.
- `rules/quality.md`: not followed here.

## Mapping

- `the gate` → `/acme-merge`
- `, or closing a wave` → nothing

## Added rows

| File | Read before |
| --- | --- |
| `notes/acme.md` | a release of acme |
| `docs/rules/git.md` | a tag |

## Pointers

Here a pointer lives in `.acme/` only.
"""


class Workspace(unittest.TestCase):
    """A throwaway workspace root with an AGENTS.md and the core rules it names."""

    def setUp(self):
        """Builds the root."""
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = os.path.realpath(self.folder.name)
        self.write('AGENTS.md', AGENTS)
        for name in ('git', 'review', 'frontend', 'billing', 'quality'):
            self.write(f'rules/{name}.md', f'# {name}\n')
        self.write('rules/manifest.json', json.dumps({'rules': ['git.md'], 'skills': [], 'agents': []}))

    def write(self, rel, text):
        """Writes <text> to <rel> under the root, creating its folders."""
        path = Path(self.root, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def context(self, source='startup', profile=si.PROFILE):
        """Returns the context the hook gives for <source> at the root."""
        return si.context(self.root, source, profile)

    def run_main(self, argv, stdin='', **kwargs):
        """Runs main() with <argv> and <stdin>; returns (exit code, the additionalContext, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(si.sys, 'stdin', io.StringIO(stdin)):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = si.main(argv, **kwargs)
        data = json.loads(out.getvalue())
        self.assertEqual(data['hookSpecificOutput']['hookEventName'], 'SessionStart')
        return code, data['hookSpecificOutput']['additionalContext'], err.getvalue()


class TestIndex(Workspace):
    """The index from "Reference" and the convention from "Pointers" (product-urgent-fixes BR-21 / AC-23)."""

    def test_index_from_reference(self):
        """product-urgent-fixes BR-21 / AC-23: each file of "Reference" gets one line, its triggers merged, "before"
        first; a row naming several files stays one line."""
        text = self.context()
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith('Rules index of this session (scripts/session-index.py, from the section'))
        self.assertIn(
            '- `rules/git.md`: before a commit, the gate, or closing a wave; when touching `.git` hooks', lines
        )
        self.assertIn('- `rules/review.md`: before the review of the gate', lines)
        self.assertIn('- `rules/frontend.md`, `rules/billing.md`: before a billing-api screen', lines)
        self.assertIn('- `rules/quality.md`: when touching code', lines)
        self.assertEqual(sum(line.startswith('- `rules/git.md`') for line in lines), 1)

    def test_convention_line_present(self):
        """product-urgent-fixes BR-21 / AC-23: the session index names the convention, from AGENTS.md "Pointers" (its
        one source), the lines of a paragraph joined, before the index."""
        text = self.context()
        self.assertIn(
            'A line that holds only `@<path>`, in a rule or a skill, points at a file to read in full. An `@` inside a '
            'sentence or a code block is not a pointer.',
            text,
        )
        self.assertLess(text.index('A line that holds only'), text.index('- `rules/git.md`'))

    def test_at_in_a_sentence_or_code_block_is_no_pointer(self):
        """product-urgent-fixes BR-21 / AC-23: an `@` in a sentence is not taken as anything, and a code block of
        "Pointers" stays a code block: a "## " line inside it does not end the section."""
        text = self.context()
        self.assertNotIn('@acme', text)
        self.assertNotIn('@types/node', text.split('\n\n')[-1])
        self.assertIn('```text\n@rules/inside-a-code-block.md\n## Not a heading inside a code block\n```', text)
        self.assertIn('- `rules/git.md`', text)

    def test_convention_changes_in_agents_md_only(self):
        """product-urgent-fixes BR-21 / AC-23: a sentence added to "Pointers" reaches the index with no change to the
        hook; with no "Pointers" the index still comes, without a convention."""
        self.write('AGENTS.md', AGENTS.replace(CONVENTION, CONVENTION + '\nAn invented rule of billing-api.'))
        self.assertIn('An invented rule of billing-api.', self.context())
        self.write('AGENTS.md', AGENTS.replace('## Pointers', '## Other'))
        text = self.context()
        self.assertNotIn('A line that holds only', text)
        self.assertIn('- `rules/review.md`', text)

    def test_compact_line_first(self):
        """product-urgent-fixes BR-21 / AC-23: after a compaction the first line says the rules read are gone."""
        self.assertEqual(self.context('compact').splitlines()[0], si.COMPACTED)
        for source in ('startup', 'resume', 'clear', ''):
            self.assertNotIn(si.COMPACTED, self.context(source))


class TestCustomLayer(Workspace):
    """The person's own rules of custom/ (product-urgent-fixes BR-21 / AC-23)."""

    def test_own_rules_added(self):
        """product-urgent-fixes BR-21 / AC-23: an own rule of custom/my-rules/ is a line of the index, by path or in
        every session."""
        self.write('custom/my-rules/acme-style.md', '# acme style\n')
        self.write('custom/my-rules/acme-sql.md', '---\npaths:\n  - "**/*.sql"\n---\n# acme sql\n')
        lines = self.context().splitlines()
        self.assertIn('- `custom/my-rules/acme-style.md`: in every session (it loads by itself)', lines)
        self.assertIn('- `custom/my-rules/acme-sql.md`: when touching the files its `paths:` names', lines)

    def test_rules_config_applied(self):
        """product-urgent-fixes BR-21 / AC-23: a rule turned off by custom/rules-config.json leaves the index, and a
        replaced one names the own file."""
        self.write(
            'custom/rules-config.json',
            json.dumps({'core': {'rules': {'exclude': ['quality.md']}}, 'replace': {'review.md': 'acme-review.md'}}),
        )
        self.write('custom/my-rules/acme-review.md', '# acme review\n')
        text = self.context()
        self.assertNotIn('rules/quality.md', text)
        self.assertIn('- `custom/my-rules/acme-review.md`: before the review of the gate', text.splitlines())
        self.assertNotIn('- `rules/review.md`', text)

    def test_rules_config_failure_keeps_the_whole_index(self):
        """product-urgent-fixes BR-21 / AC-23: when rules-config.py cannot run, the whole index serves, no own rule."""
        self.write('custom/my-rules/acme-style.md', '# acme style\n')
        with mock.patch.object(si, 'load_rules_config', side_effect=ImportError('broken')):
            text = self.context()
        self.assertIn('- `rules/quality.md`: when touching code', text)
        self.assertNotIn('acme-style', text)


class TestLayer(Workspace):
    """A layer over the index given by a wrapper's profile (product-urgent-fixes BR-21 / AC-24)."""

    PROFILE = si.Profile(
        script='tests/acme-index.py',
        index='product/AGENTS.md',
        prefix='product/',
        configured=False,
        layer='.acme/session-index.md',
        layer_added='## Added rows',
        rule_layer='.acme/rules/{name}.md',
    )

    def setUp(self):
        """Puts the workspace under product/ of a repository with a layer and the layer of rules/git.md."""
        super().setUp()
        self.write('product/AGENTS.md', AGENTS)
        self.write('.acme/session-index.md', LAYER)
        self.write('.acme/rules/git.md', '@product/rules/git.md\n')

    def test_layer_applied(self):
        """product-urgent-fixes BR-21 / AC-24: rows left out, words replaced, rows added and merged, the layer's
        pointers after the product's, each product rule named with its layer when it exists."""
        text = self.context(profile=self.PROFILE)
        lines = text.splitlines()
        self.assertIn('with `.acme/session-index.md` applied', lines[0])
        self.assertIn('A product rule `product/rules/<name>.md` is followed with its layer', lines[0])
        self.assertIn(
            '- `product/rules/git.md` (then `.acme/rules/git.md` over it): before a commit, /acme-merge; when touching '
            '`.git` hooks',
            lines,
        )
        self.assertIn('- `product/rules/review.md`: before the review of /acme-merge', lines)
        self.assertIn('- `product/rules/billing.md`: before a billing-api screen', lines)
        self.assertNotIn('frontend', text)
        self.assertNotIn('quality', text)
        self.assertIn('- `notes/acme.md`: before a release of acme', lines)
        self.assertIn('- `docs/rules/git.md`: before a tag', lines)
        self.assertLess(text.index('A line that holds only'), text.index('Here a pointer lives in `.acme/` only.'))

    def test_layer_without_pointers(self):
        """product-urgent-fixes BR-21 / AC-24: the layer's "Pointers" is optional: the product's convention alone."""
        self.write('.acme/session-index.md', LAYER.split('## Pointers')[0])
        text = self.context(profile=self.PROFILE)
        self.assertIn('A line that holds only', text)
        self.assertNotIn('.acme/` only', text)

    def test_layer_errors_give_the_fallback(self):
        """product-urgent-fixes BR-21 / AC-24: a missing layer, a missing section or a malformed bullet gives the
        fallback naming both files, the layer of the rules and where the pointers are."""
        cases = (
            (LAYER.replace('## Mapping', '## Other'), '`.acme/session-index.md` has no section "## Mapping"'),
            (LAYER.replace('- `the gate` → `/acme-merge`', '- `a gate` → the gate'), 'a mapping bullet must be'),
            (LAYER.replace('- `rules/frontend.md`:', '- rules/frontend.md:'), 'an ignore bullet must start with'),
        )
        for layer, reason in cases:
            self.write('.acme/session-index.md', layer)
            text = self.context(profile=self.PROFILE)
            self.assertIn('The rules index of this session could not be built: ', text)
            self.assertIn(reason, text)
            self.assertIn('Read the section "Reference" of `product/AGENTS.md` and `.acme/session-index.md`', text)
            self.assertIn('with its layer `.acme/rules/<name>.md` over it', text)
            self.assertIn('The `@` pointers: the section "Pointers" of', text)
        os.remove(os.path.join(self.root, '.acme/session-index.md'))
        self.assertIn('`.acme/session-index.md` is missing', self.context(profile=self.PROFILE))


class TestFailures(Workspace):
    """A hook never breaks a session start (product-urgent-fixes BR-21 / AC-23)."""

    def test_missing_reference(self):
        """product-urgent-fixes BR-21 / AC-23: AGENTS.md with no "Reference" gives the fallback, nothing else."""
        self.write('AGENTS.md', AGENTS.replace('## Reference', '## Reading list'))
        text = self.context()
        self.assertTrue(text.startswith('The rules index of this session could not be built: `AGENTS.md` has no'))
        self.assertIn('Read the section "Reference" of `AGENTS.md` and follow it: read each file it names', text)
        self.assertNotIn('- `rules/', text)

    def test_reference_without_rows_and_missing_agents(self):
        """product-urgent-fixes BR-21 / AC-23: a "Reference" with no row, a malformed row and no AGENTS.md each give the
        fallback with their reason."""
        self.write('AGENTS.md', '# AGENTS.md\n\n## Reference\n\nNothing yet.\n')
        self.assertIn('the section "## Reference" of `AGENTS.md` has no table row', self.context())
        self.write('AGENTS.md', AGENTS.replace('| `rules/review.md` |', '| rules/review.md |'))
        self.assertIn('a row must be', self.context())
        self.write('AGENTS.md', '| `rules/git.md` | x |\n\n## Reference\n\n| `rules/git.md` | x |\n')
        self.assertIn('a table row outside', self.context())
        os.remove(os.path.join(self.root, 'AGENTS.md'))
        self.assertIn('`AGENTS.md` is missing', self.context())

    def test_unreadable_agents_and_no_stdin(self):
        """product-urgent-fixes BR-21 / AC-23: an AGENTS.md that cannot be read gives the fallback with the error type;
        no stdin, or a terminal, is a start with no source."""
        os.remove(os.path.join(self.root, 'AGENTS.md'))
        os.mkdir(os.path.join(self.root, 'AGENTS.md'))
        self.assertIn('`AGENTS.md` cannot be read (IsADirectoryError)', self.context())
        self.assertEqual(si.read_source(None), '')
        terminal = mock.Mock(isatty=mock.Mock(return_value=True))
        self.assertEqual(si.read_source(terminal), '')

    def test_paragraphs(self):
        """product-urgent-fixes BR-21 / AC-23: the lines of a paragraph are joined, a code block right after one is
        kept apart and as it is."""
        lines = list(enumerate(['One', 'two.', '```', '@x.md', '```', 'Three.'], 1))
        self.assertEqual(si.paragraphs(lines), 'One two.\n```\n@x.md\n```\nThree.')
        self.assertEqual(si.paragraphs(None), '')

    def test_index_too_long(self):
        """product-urgent-fixes BR-21 / AC-23: an index over the limit gives the fallback, under 10,000 characters."""
        rows = ''.join(
            f'| `rules/long-{n}.md` | a trigger long enough to make the index grow past its limit |\n'
            for n in range(200)
        )
        self.write('AGENTS.md', AGENTS.replace('| `rules/review.md` |', rows + '| `rules/review.md` |'))
        text = self.context('compact')
        self.assertIn('the index is ', text)
        self.assertLess(len(text), 10000)

    def test_unexpected_error(self):
        """product-urgent-fixes BR-21 / AC-23: an unexpected error gives the fallback with its type."""
        with mock.patch.object(si, 'build', side_effect=KeyError('x')):
            self.assertIn('unexpected error (KeyError)', self.context())


class TestMain(Workspace):
    """The command line and the hook JSON (product-urgent-fixes BR-21 / AC-23, AC-24)."""

    def test_hook_json_and_stdin_variants(self):
        """product-urgent-fixes BR-21 / AC-23: the SessionStart JSON for any stdin, exit 0."""
        for stdin in ('', 'not json', '[1]', '{"source": 5}', 'null', '{"source": "startup"}'):
            code, text, err = self.run_main(['--root', self.root], stdin)
            self.assertEqual((code, err), (0, ''))
            self.assertIn('- `rules/git.md`', text)
            self.assertNotIn('compacted', text)
        code, text, _ = self.run_main(['--root', self.root], '{"source": "compact"}')
        self.assertEqual(text.splitlines()[0], si.COMPACTED)

    def test_root_default_and_extra(self):
        """product-urgent-fixes BR-21 / AC-24: a wrapper gives its root and a line of its own; a failing extra adds
        nothing."""
        _, text, _ = self.run_main(
            [], root_default=self.root, extra=lambda root: f'Own line of {os.path.basename(root)}'
        )
        self.assertTrue(text.endswith(f'\n\nOwn line of {os.path.basename(self.root)}'))

        def broken(root):
            """Fails, as an extra may."""
            raise OSError(root)

        _, text, _ = self.run_main([], root_default=self.root, extra=broken)
        self.assertTrue(text.endswith('- `rules/quality.md`: when touching code'))

    def test_usage(self):
        """product-urgent-fixes BR-21 / AC-23: --help exits 0 with the exit codes; an unknown flag and a --root that
        is not a folder exit 2."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as done:
            si.main(['--help'])
        self.assertEqual(done.exception.code, 0)
        self.assertIn('usage: scripts/session-index.py', out.getvalue())
        self.assertIn('Exit codes', out.getvalue())
        for argv in (['--bogus'], ['--root', os.path.join(self.root, 'none')]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as done:
                si.main(argv)
            self.assertEqual(done.exception.code, 2)

    def test_default_root(self):
        """product-urgent-fixes BR-21 / AC-23: the default root is the folder that holds scripts/."""
        self.assertEqual(si.default_root(), str(SCRIPTS.parent))


if __name__ == '__main__':
    unittest.main()

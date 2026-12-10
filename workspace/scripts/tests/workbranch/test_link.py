"""Tests of workbranch.link: the request a work records in its .request. Invented data only (billing-api)."""

import os

import helpers
from workbranch import common, link

PREFIX = 'data/requests/doing'


class LinkTest(helpers.RepoCase):
    """recorded, recording, check, record and stale on a folder of works and a doing folder, both given."""

    def setUp(self):
        """A folder of works with the works alpha and beta, and a doing folder with two requests."""
        super().setUp()
        self.works = os.path.join(self.base, 'works')
        self.doing = os.path.join(self.base, 'data', 'requests', 'doing')
        for folder in (os.path.join(self.works, 'alpha'), os.path.join(self.works, 'beta'), self.doing):
            os.makedirs(folder)
        for name in ('invoice-total.md', 'billing-export.md', '.keep'):
            with open(os.path.join(self.doing, name), 'w', encoding='utf-8') as handle:
                handle.write('# billing-api\n')

    def work(self, name):
        """The path of a work of the folder of works."""
        return os.path.join(self.works, name)

    def test_record_then_recorded(self):
        """record writes the one line; recorded reads it back, with or without the prefix."""
        request = f'{PREFIX}/invoice-total.md'
        path = link.record(self.work('alpha'), request)
        self.assertEqual(path, os.path.join(self.work('alpha'), '.request'))
        with open(path, encoding='utf-8') as handle:
            self.assertEqual(handle.read(), f'{request}\n')
        self.assertEqual(link.recorded(self.work('alpha')), request)
        self.assertEqual(link.recorded(self.work('alpha'), PREFIX), request)

    def test_recorded_none(self):
        """No .request, an empty one, or a line outside the prefix or with a folder in its name: no record."""
        self.assertIsNone(link.recorded(self.work('alpha')))
        link.record(self.work('alpha'), '')
        self.assertIsNone(link.recorded(self.work('alpha')))
        link.record(self.work('alpha'), 'elsewhere/invoice-total.md')
        self.assertIsNone(link.recorded(self.work('alpha'), PREFIX))
        self.assertEqual(link.recorded(self.work('alpha')), 'elsewhere/invoice-total.md')
        link.record(self.work('alpha'), f'{PREFIX}/sub/invoice-total.md')
        self.assertIsNone(link.recorded(self.work('alpha'), PREFIX))

    def test_recording(self):
        """The works recording a request, sorted; none for a missing folder of works."""
        request = f'{PREFIX}/invoice-total.md'
        link.record(self.work('beta'), request)
        link.record(self.work('alpha'), request)
        self.assertEqual(link.recording(self.works, request), ['alpha', 'beta'])
        self.assertEqual(link.recording(self.works, f'{PREFIX}/billing-export.md'), [])
        self.assertEqual(link.recording(os.path.join(self.base, 'none'), request), [])

    def test_check(self):
        """Refused when another work records the request or this work records another; passes for its own."""
        request = f'{PREFIX}/invoice-total.md'
        link.check(self.work('alpha'), request, self.works, PREFIX)
        link.check(os.path.join(self.works, 'gamma'), request, self.works, PREFIX)
        link.record(self.work('alpha'), request)
        link.check(self.work('alpha'), request, self.works, PREFIX)
        with self.assertRaises(common.Refused) as caught:
            link.check(self.work('beta'), request, self.works, PREFIX)
        self.assertIn(f'{request} is in progress in {self.work("alpha")}', str(caught.exception))
        with self.assertRaises(common.Refused) as caught:
            link.check(self.work('alpha'), f'{PREFIX}/billing-export.md', self.works, PREFIX)
        self.assertIn('records another request', str(caught.exception))

    def test_stale(self):
        """The files of doing no work records, a dot file none; nothing for a missing doing folder."""
        self.assertEqual(
            link.stale(self.works, self.doing, PREFIX), [f'{PREFIX}/billing-export.md', f'{PREFIX}/invoice-total.md']
        )
        link.record(self.work('beta'), f'{PREFIX}/invoice-total.md')
        self.assertEqual(link.stale(self.works, self.doing, PREFIX + '/'), [f'{PREFIX}/billing-export.md'])
        self.assertEqual(link.stale(self.works, os.path.join(self.base, 'none'), PREFIX), [])

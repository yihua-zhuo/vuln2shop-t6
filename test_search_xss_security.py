import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchXssSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

    def test_search_term_is_not_rendered_as_html(self):
        marker = 'search-marker'
        query = f'<b>{marker}</b>'

        response = self.client.get('/', query_string={'q': query})

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            query,
            response.text,
            'search term must not become HTML markup',
        )


if __name__ == '__main__':
    unittest.main()

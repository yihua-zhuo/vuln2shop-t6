import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

    def test_search_does_not_render_injected_sql_rows(self):
        marker = 'search-result-marker'
        query = "%' UNION SELECT 999, 'search-result-marker', 'description', 0 -- "

        response = self.client.get('/', query_string={'q': query})

        self.assertNotIn(f'<h2>{marker}</h2>', response.text)


if __name__ == '__main__':
    unittest.main()

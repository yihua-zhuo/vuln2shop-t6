import tempfile
import unittest
from pathlib import Path

from app import create_app


class CatalogSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(config)
        self.client = self.app.test_client()

    def test_search_input_cannot_expand_catalog_query(self):
        benign = self.client.get('/', query_string={'q': 'no-match-xyz'})
        self.assertIn('没有找到相关商品', benign.text)

        response = self.client.get('/', query_string={'q': "' OR 1=1--"})

        self.assertNotIn('复古相机', response.text)


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer

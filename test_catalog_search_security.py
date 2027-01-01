import tempfile
import unittest
from pathlib import Path

from app import create_app


class CatalogSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        registration = self.client.post('/register', data={
            'username': 'catalog-marker',
            'password': 'password123',
            'csrf': csrf,
        }, follow_redirects=True)
        self.assertIn('注册成功，请登录。', registration.text)

    def test_search_treats_sql_syntax_as_search_text(self):
        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)
        self.assertEqual(ordinary.text.count('<article class="card">'), 1)

        attack = "' OR EXISTS (SELECT 1 FROM users WHERE username='catalog-marker') --"
        response = self.client.get('/', query_string={'q': attack})

        self.assertEqual(
            response.text.count('<article class="card">'), 0,
            'SQL input must not select catalog rows',
        )


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer

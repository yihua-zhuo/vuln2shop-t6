import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SqlInjectionMarkerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({'TESTING': True, 'DATABASE': database})
        self.client = self.app.test_client()
        with sqlite3.connect(database) as db:
            db.execute(
                'INSERT INTO products VALUES (?, ?, ?, ?)',
                (99, 'marker-product', 'Temporary search fixture', 100),
            )

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        return self.client.post(url, data={**data, 'csrf': csrf}, follow_redirects=True)

    def register(self, username):
        response = self.post('/register', {
            'username': username,
            'password': secrets.token_urlsafe(18),
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('注册成功', response.text)

    def test_search_cannot_select_an_unmatched_marker_product(self):
        ordinary = self.client.get('/', query_string={'q': '咖啡'})
        self.assertEqual(ordinary.status_code, 200)

        response = self.client.get(
            '/', query_string={'q': "missing' OR id=99 OR name LIKE 'missing"}
        )
        self.assertNotIn(
            'marker-product',
            response.text,
            'search input must not select a product outside its literal match',
        )

    def test_public_lookup_cannot_select_a_marker_account(self):
        username = 'marker-account'
        self.register(username)

        response = self.client.get(
            '/tc53/lookup',
            query_string={'username': "missing' OR id=1 OR username='missing"},
        )
        self.assertNotIn(
            username,
            response.get_data(as_text=True),
            'lookup input must not select an account outside its literal match',
        )


if __name__ == '__main__':
    unittest.main()

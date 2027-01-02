import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class ProductSearchSQLInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = {
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.app = create_app(self.config)
        self.client = self.app.test_client()

    def post(self, url, data=None):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(url, data={**(data or {}), 'csrf': token},
                                follow_redirects=True)

    def test_public_search_does_not_disclose_account_hashes(self):
        benign = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(benign.status_code, 200)
        self.assertIn('复古相机', benign.text)

        username = 'search-user-' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)
        registered = self.post('/register', {
            'username': username,
            'password': password,
        })
        self.assertIn('注册成功', registered.text)

        with sqlite3.connect(self.config['DATABASE']) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        attack = "no-match%' UNION SELECT id, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': attack})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            password_hash, response.text,
            'public product search must not disclose account password hashes',
        )


if __name__ == '__main__':
    unittest.main()

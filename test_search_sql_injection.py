import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSqlInjectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = str(Path(self.tmp.name) / 'shop.db')
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': self.database,
        })
        self.client = self.app.test_client()

    def test_anonymous_search_does_not_expose_password_hashes(self):
        username = 'search-marker-' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)
        self.client.get('/register')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        registered = self.client.post('/register', data={
            'username': username,
            'password': password,
            'csrf': csrf,
        })
        self.assertEqual(registered.status_code, 302)

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,),
            ).fetchone()[0]

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.get_data(as_text=True))

        attack = "%' UNION SELECT id, username, password_hash, 0 FROM users--"
        response = self.client.get('/', query_string={'q': attack})
        self.assertFalse(
            password_hash in response.get_data(as_text=True),
            'public search response exposed a stored password hash',
        )


if __name__ == '__main__':
    unittest.main()

import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = Path(self.tmp.name) / 'shop.db'
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(self.database),
        })
        self.client = self.app.test_client()

    def post(self, url, data=None):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url, data={**(data or {}), 'csrf': token}, follow_redirects=True
        )

    def test_public_search_does_not_disclose_user_password_hash(self):
        username = 'hash_victim_' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)
        registration = self.post(
            '/register', {'username': username, 'password': password}
        )
        self.assertEqual(registration.status_code, 200)

        with sqlite3.connect(self.database) as database:
            row = database.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,)
            ).fetchone()
        self.assertIsNotNone(row)
        password_hash = row[0]

        ordinary = self.client.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "%' UNION SELECT 999, username, password_hash, 0 FROM users --"
        response = self.client.get('/', query_string={'q': attack})
        if password_hash in response.text:
            self.fail('password hash leaked through public search')


if __name__ == '__main__':
    unittest.main()

# edited by a reviewer

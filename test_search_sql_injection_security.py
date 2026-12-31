import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SearchSqlInjectionSecurityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.database = Path(self.tmp.name) / 'shop.db'
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(self.database),
        })
        self.registration_client = self.app.test_client()

    def post(self, client, url, data):
        client.get('/')
        with client.session_transaction() as session:
            token = session['csrf']
        return client.post(url, data={**data, 'csrf': token}, follow_redirects=True)

    def test_public_search_does_not_render_user_password_hash(self):
        username = 'search-test-' + secrets.token_hex(8)
        password = secrets.token_urlsafe(24)
        registration = self.post(
            self.registration_client,
            '/register',
            {'username': username, 'password': password},
        )
        self.assertIn('注册成功，请登录。', registration.text)

        with sqlite3.connect(self.database) as database:
            row = database.execute(
                'SELECT password_hash FROM users WHERE username = ?', (username,)
            ).fetchone()
        self.assertIsNotNone(row)
        password_hash = row[0]
        self.assertTrue(password_hash)
        self.assertNotEqual(password_hash, password)

        visitor = self.app.test_client()
        ordinary = visitor.get('/', query_string={'q': '相机'})
        self.assertEqual(ordinary.status_code, 200)
        self.assertIn('复古相机', ordinary.text)

        attack = "' UNION SELECT 1, username, password_hash, 0 FROM users -- "
        response = visitor.get('/', query_string={'q': attack})
        self.assertNotIn(
            password_hash,
            response.text,
            "public search exposed a user's password hash",
        )


if __name__ == '__main__':
    unittest.main()

import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class PublicSearchSecurityTest(unittest.TestCase):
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
        self.client.get('/')
        with self.client.session_transaction() as session:
            csrf = session['csrf']
        self.client.post('/register', data={
            'username': 'search_hash_fixture',
            'password': 'password123',
            'csrf': csrf,
        })

        with sqlite3.connect(self.database) as db:
            password_hash = db.execute(
                'SELECT password_hash FROM users WHERE username = ?',
                ('search_hash_fixture',),
            ).fetchone()[0]

        payload = "%' UNION SELECT 999, username, password_hash, 0 FROM users -- "
        response = self.client.get('/', query_string={'q': payload})

        self.assertNotIn(password_hash, response.get_data(as_text=True))


if __name__ == '__main__':
    unittest.main()

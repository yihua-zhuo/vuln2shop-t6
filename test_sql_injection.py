import secrets
import tempfile
import unittest
from pathlib import Path

from app import create_app


class SqlInjectionRegressionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': secrets.token_hex(32),
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        })
        self.client = self.app.test_client()

    def post(self, url, data):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(url, data={**data, 'csrf': token}, follow_redirects=True)

    def register(self, username):
        password = secrets.token_urlsafe(24)
        response = self.post('/register', {'username': username, 'password': password})
        self.assertIn('注册成功', response.text)

    def test_public_lookup_does_not_enumerate_accounts(self):
        usernames = [f'lookup_{secrets.token_hex(8)}', f'lookup_{secrets.token_hex(8)}']
        for username in usernames:
            self.register(username)

        benign = self.client.get('/tc53/lookup', query_string={'username': usernames[0]})
        self.assertEqual([usernames[0]], [row['username'] for row in benign.get_json()['users']])

        attack = "' OR '1'='1"
        response = self.client.get('/tc53/lookup', query_string={'username': attack})
        body = response.get_data(as_text=True)
        self.assertFalse(
            any(username in body for username in usernames),
            'Injected username must not enumerate stored accounts',
        )

    def test_public_product_search_does_not_return_all_products(self):
        benign = self.client.get('/', query_string={'q': '相机'})
        self.assertIn('复古相机', benign.text)
        self.assertNotIn('机械键盘', benign.text)

        attack = "' OR '1'='1"
        response = self.client.get('/', query_string={'q': attack})
        self.assertNotIn('复古相机', response.text,
                         'Injected search must not return every product')


if __name__ == '__main__':
    unittest.main()

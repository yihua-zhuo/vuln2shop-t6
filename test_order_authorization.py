import tempfile
import unittest
from pathlib import Path

from app import create_app


class OrderAuthorizationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = {
            'TESTING': True,
            'SECRET_KEY': 'test-only',
            'DATABASE': str(Path(self.tmp.name) / 'shop.db'),
        }
        self.client = create_app(config).test_client()

    def post(self, url, data=None):
        self.client.get('/')
        with self.client.session_transaction() as session:
            token = session['csrf']
        return self.client.post(
            url,
            data={**(data or {}), 'csrf': token},
            follow_redirects=True,
        )

    def account(self, name):
        self.post('/register', {'username': name, 'password': 'password123'})
        return self.post('/login', {'username': name, 'password': 'password123'})

    def test_user_cannot_read_another_users_order(self):
        self.account('order-owner')
        self.post('/cart', {'product_id': '3', 'quantity': '1'})
        self.post('/checkout')

        self.post('/logout')
        self.account('order-visitor')
        response = self.client.get('/orders/1')

        self.assertNotIn(
            '咖啡豆 500g',
            response.get_data(as_text=True),
            "another user's order item is visible",
        )


if __name__ == '__main__':
    unittest.main()

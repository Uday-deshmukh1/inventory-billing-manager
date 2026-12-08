import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import app
import project

class ProjectTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = app.connect(Path(self.temp.name) / 'test.sqlite3')

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'unsupported'})

    def product(self):
        project.action(self.db, {'action': 'product', 'sku': 'NOTE-A', 'name': 'Notebook', 'price': '19.95', 'stock': 10})

    def test_sale_exact_total_and_retry(self):
        self.product()
        data = {'action': 'sale', 'product_id': 1, 'quantity': 3, 'customer': 'Walk-in', 'request_id': 'sale-1'}
        first = project.action(self.db, data)
        self.assertEqual(first, project.action(self.db, data))
        state = project.state(self.db)
        self.assertEqual(state['products'][0]['stock'], 7)
        self.assertEqual(state['sales'][0]['total_paise'], 5985)
        self.assertEqual(len(state['sales']), 1)

    def test_oversell_rejected(self):
        self.product()
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'sale', 'product_id': 1, 'quantity': 11, 'customer': 'A', 'request_id': 'over'})
        self.assertEqual(project.state(self.db)['products'][0]['stock'], 10)
        self.assertEqual(project.state(self.db)['sales'], [])

    def test_invalid_money(self):
        for price in ['NaN', 'Infinity', '1.999', '-1', '0']:
            with self.assertRaises(ValueError):
                project.action(self.db, {'action': 'product', 'sku': 'X', 'name': 'X', 'price': price, 'stock': 1})

class HTTPTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = app.create_server(Path(self.temp.name) / 'http.sqlite3')
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def test_home_and_state(self):
        with urlopen(self.url) as response:
            self.assertIn(b'<!doctype html>', response.read())
            self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        with urlopen(self.url + '/api/state') as response:
            self.assertTrue(json.load(response)['token'])

    def test_external_origin_rejected(self):
        request = Request(self.url + '/api/state', headers={'Origin': 'https://example.com'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_mutation_requires_token(self):
        request = Request(self.url + '/api/action', data=b'{}', headers={'Content-Type': 'application/json'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_malformed_json_returns_400(self):
        with urlopen(self.url + '/api/state') as response:
            token = json.load(response)['token']
        request = Request(self.url + '/api/action', data=b'{bad', headers={'Content-Type': 'application/json', 'X-App-Token': token})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)
if __name__ == '__main__':
    unittest.main()

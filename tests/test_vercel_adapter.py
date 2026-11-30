import gc
import importlib
import json
import os
import sys
import tempfile
import unittest
from http.cookies import SimpleCookie
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from store import initialize
from vercel_adapter import create_wsgi_app

class VercelAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / 'campus.sqlite'
        self.environment = patch.dict(os.environ, {'CAMPUS_MEET_STORAGE': 'sqlite'}, clear=False)
        self.environment.start()
        initialize(self.db)
        self.app = create_wsgi_app(self.db, secure_cookies=True, tile_cache_dir=Path(self.temp.name) / 'tiles')
    def tearDown(self):
        self.environment.stop()
        gc.collect()
        self.temp.cleanup()
    def request(self, method, path, body=None, headers=None):
        headers = headers or {}
        payload = body or b''
        environ = {
            'REQUEST_METHOD': method,
            'PATH_INFO': path,
            'QUERY_STRING': '',
            'CONTENT_LENGTH': str(len(payload)),
            'CONTENT_TYPE': 'application/json',
            'HTTP_HOST': 'campus.example',
            'wsgi.input': BytesIO(payload),
        }
        for name, value in headers.items():
            environ['HTTP_' + name.upper().replace('-', '_')] = value
        output = {}
        def start_response(status, response_headers):
            output['status'] = status
            output['headers'] = response_headers
        output['body'] = b''.join(self.app(environ, start_response))
        return output
    def test_guest_cookie_is_secure_and_session_persists_across_wsgi_requests(self):
        denied = self.request(
            'POST',
            '/api/guest',
            json.dumps({'name': 'WSGI guest'}).encode(),
            {'Origin': 'https://other.example'},
        )
        self.assertTrue(denied['status'].startswith('403 '))
        created = self.request(
            'POST',
            '/api/guest',
            json.dumps({'name': 'WSGI guest'}).encode(),
            {'Origin': 'https://campus.example'},
        )
        self.assertTrue(created['status'].startswith('201 '))
        cookie_header = next(value for name, value in created['headers'] if name.lower() == 'set-cookie')
        self.assertIn('Secure', cookie_header)
        self.assertIn('HttpOnly', cookie_header)
        cookie = SimpleCookie()
        cookie.load(cookie_header)
        guest_cookie = cookie['campus_guest'].value
        guest = json.loads(created['body'])['guest']
        resolved = self.request('GET', '/api/guest', headers={'Cookie': 'campus_guest=' + guest_cookie})
        self.assertTrue(resolved['status'].startswith('200 '))
        self.assertEqual(json.loads(resolved['body'])['guest']['id'], guest['id'])
    def test_frontend_asset_paths_are_served_by_the_same_wsgi_app(self):
        response = self.request('GET', '/app.js')
        self.assertTrue(response['status'].startswith('200 '))
        self.assertIn(b'function', response['body'])
    def test_vercel_flask_entrypoint_preserves_wsgi_routes(self):
        previous = sys.modules.pop('app', None)
        try:
            with patch.dict(os.environ, {'CAMPUS_MEET_STORAGE': 'postgres', 'DATABASE_URL': 'postgresql://unused'}):
                hosted = importlib.import_module('app')
                client = hosted.app.test_client()
                health = client.get('/api/health')
                asset = client.get('/app.js')
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.get_json(), {'ok': True})
            self.assertEqual(asset.status_code, 200)
            self.assertIn(b'function', asset.data)
        finally:
            sys.modules.pop('app', None)
            if previous is not None:
                sys.modules['app'] = previous

if __name__ == '__main__':
    unittest.main()

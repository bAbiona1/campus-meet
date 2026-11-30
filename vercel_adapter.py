import io
from email.message import Message
from http import HTTPStatus

from server import handler

def create_wsgi_app(db_path, secure_cookies=True, tile_cache_dir=None):
    base_handler = handler(db_path, secure_cookies, tile_cache_dir)
    class VercelHandler(base_handler):
        def send_response(self, status, message=None):
            self._status = status
        def send_header(self, name, value):
            self._response_headers.append((name, value))
        def end_headers(self):
            return None

    def app(environ, start_response):
        request_headers = Message()
        for key, value in environ.items():
            if key.startswith('HTTP_'):
                name = key[5:].replace('_', '-')
                request_headers.add_header(name, value)
        if environ.get('CONTENT_TYPE'):
            request_headers['Content-Type'] = environ['CONTENT_TYPE']
        if environ.get('CONTENT_LENGTH') is not None:
            request_headers['Content-Length'] = environ['CONTENT_LENGTH']

        try:
            length = int(environ.get('CONTENT_LENGTH') or 0)
        except ValueError:
            length = 0
        request_body = environ['wsgi.input'].read(length) if length else b''
        path = environ.get('PATH_INFO', '/') or '/'
        query = environ.get('QUERY_STRING', '')

        request = object.__new__(VercelHandler)
        request.headers = request_headers
        request.path = path + ('?' + query if query else '')
        request.rfile = io.BytesIO(request_body)
        request.wfile = io.BytesIO()
        request.connection = None
        request._response_headers = []
        request._status = 500

        method = environ.get('REQUEST_METHOD', 'GET').upper()
        dispatch = {
            'GET': request.do_GET,
            'POST': request.do_POST,
            'DELETE': request.do_DELETE,
        }.get(method)
        if dispatch is None:
            body = b'{"error":"Method not implemented"}'
            request._status = 501
            request._response_headers.extend([
                ('Content-Type', 'application/json; charset=utf-8'),
                ('Content-Length', str(len(body))),
            ])
        else:
            dispatch()
            body = request.wfile.getvalue()

        status = request._status
        status_line = str(status) + ' ' + HTTPStatus(status).phrase
        start_response(status_line, request._response_headers)
        return [body]

    return app

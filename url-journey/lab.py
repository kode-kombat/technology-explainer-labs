"""No-install request-to-page lab. Run python3 lab.py, then open printed URL."""
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

HTML = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Leia's report</title><link rel="stylesheet" href="/style.css">
<main><h1>Leia's report</h1><p id="report">{report}</p>
<p><a href="/api/status">Read raw status JSON</a></p>
<button id="refresh" hidden>Check latest status</button>
<p id="status" aria-live="polite">Initial HTML is readable without JavaScript.</p>
</main><script src="/app.js" defer></script></html>'''
CSS = 'body{background:#10141c;color:#eef2fa;font:20px system-ui;margin:2rem}main{max-width:42rem;margin:auto}button{font:inherit;padding:.6rem}a{color:#9acbff}'
JS = '''const button = document.querySelector('#refresh');
button.hidden = false;
button.addEventListener('click', async () => {
  const response = await fetch('/api/status');
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const data = await response.json();
  document.querySelector('#status').textContent = data.status;
});'''

def find_report(report_id):
    # Fresh in-memory fixture per query: intentionally tiny, not a production DB.
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE reports (id INTEGER, title TEXT)')
        db.execute('INSERT INTO reports VALUES (?, ?)', (42, 'The launch checklist is ready.'))
        return db.execute('SELECT title FROM reports WHERE id = ?', (report_id,)).fetchone()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        code, kind, cache, body = 200, 'text/plain', 'no-store', b''
        if path == '/report/42':
            kind = 'text/html'
            body = HTML.format(report=find_report(42)[0]).encode()
        elif path == '/style.css':
            kind, cache = 'text/css', 'public, max-age=3600'
            body = CSS.encode()
            if self.headers.get('If-None-Match') == '"style-v1"':
                code, body = 304, b''
        elif path == '/app.js':
            kind, body = 'text/javascript', JS.encode()
        elif path == '/api/status':
            kind = 'application/json'
            body = json.dumps({'status': 'Server says: the launch is ready.'}).encode()
        else:
            code, body = 404, b'No report at this URL.'
        self.send_response(code)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Cache-Control', cache)
        if path == '/style.css':
            self.send_header('ETag', '"style-v1"')
        if code != 304:
            self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 8000), Handler)
    print('Open http://127.0.0.1:8000/report/42', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()

#!/usr/bin/env python3
"""Original loopback-only HTTP-cache lab. Standard library, no external services."""
import argparse
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import time

VALUES = {1: b"milk\n", 2: b"milk\nbread\n"}
POLICIES = {"fresh": "private, max-age=6",
            "validate": "private, no-cache",
            "discard": "private, no-store",
            "versioned": "private, max-age=31536000, immutable"}
HTML = b'''<!doctype html><meta charset="utf-8"><title>One cached shopping list</title>
<style>body{font:20px system-ui;max-width:850px;margin:40px auto}button,select{font:inherit;margin:8px}pre{padding:20px;background:#eee;white-space:pre-wrap}</style>
<h1>One cached shopping list</h1><p>Origin starts with milk. Use ordinary Fetch, not reload. Freshness lasts six seconds.</p>
<select id="policy"><option>fresh</option><option>validate</option><option>discard</option><option>versioned</option></select>
<button onclick="writeVersion(1)">Origin: milk</button><button onclick="writeVersion(2)">Origin: milk + bread</button>
<button onclick="readFile()">Fetch file</button><button onclick="showLog()">Server log</button><pre id="out">Ready</pre>
<script>
async function writeVersion(version){await fetch('/control/version',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({version})});out.textContent='Origin now version '+version;}
async function readFile(){let p=policy.value;let url=p==='versioned'?'/versioned/shopping.v2.txt':'/'+p+'/shopping.txt';let r=await fetch(url,{cache:'default'});out.textContent='Fetch API status '+r.status+'\\nCache-Control: '+r.headers.get('cache-control')+'\\nETag: '+r.headers.get('etag')+'\\n\\n'+await r.text();}
async function showLog(){out.textContent=JSON.stringify(await(await fetch('/control/state',{cache:'no-store'})).json(),null,2);}
</script>'''


def serve(port=8000):
    with tempfile.TemporaryDirectory(prefix="browser-cache-lab-") as folder:
        shopping = Path(folder) / "shopping.txt"
        shopping.write_bytes(VALUES[1])
        lock, requests = threading.Lock(), []

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def reply(self, status, body=b"", policy="no-store", etag=None,
                      content_type="application/json"):
                self.send_response(status)
                self.send_header("Cache-Control", policy)
                if etag:
                    self.send_header("ETag", etag)
                if status != 304:
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if status != 304:
                    self.wfile.write(body)

            def do_POST(self):
                if self.path != "/control/version":
                    return self.reply(404)
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 100:
                    return self.reply(400)
                try:
                    value = json.loads(self.rfile.read(length))
                    version = value["version"]
                    if type(version) is not int or version not in VALUES:
                        raise ValueError("version must be 1 or 2")
                except (ValueError, KeyError, TypeError):
                    return self.reply(400)
                with lock:
                    shopping.write_bytes(VALUES[version])
                self.reply(200, json.dumps({"version": version}).encode())

            def do_GET(self):
                if self.path == "/":
                    return self.reply(200, HTML, content_type="text/html; charset=utf-8")
                if self.path == "/control/state":
                    with lock:
                        state = {"origin": shopping.read_text(), "requests": list(requests)}
                    return self.reply(200, json.dumps(state).encode())
                parts = self.path.split("/")
                if len(parts) != 3 or parts[1] not in POLICIES:
                    return self.reply(404)
                policy_name, name = parts[1:]
                with lock:
                    if policy_name == "versioned":
                        versions = {"shopping.v1.txt": VALUES[1], "shopping.v2.txt": VALUES[2]}
                        if name not in versions:
                            return self.reply(404)
                        body = versions[name]
                    else:
                        if name != "shopping.txt":
                            return self.reply(404)
                        body = shopping.read_bytes()
                    tag = '"' + hashlib.sha256(body).hexdigest()[:12] + '"'
                    condition = self.headers.get("If-None-Match")
                    # This fixture receives a single strong ETag from Chrome.
                    status = 304 if condition == tag else 200
                    requests.append({"sequence": len(requests) + 1,
                                     "path": self.path, "status": status,
                                     "if_none_match": condition, "etag": tag,
                                     "cache_control": POLICIES[policy_name],
                                     "request_cache_control": self.headers.get("Cache-Control"),
                                     "body_bytes": 0 if status == 304 else len(body),
                                     "representation_sha256": hashlib.sha256(body).hexdigest(),
                                     "monotonic": time.monotonic()})
                self.reply(status, body, POLICIES[policy_name], tag, "text/plain; charset=utf-8")

        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        print(json.dumps({"url": f"http://127.0.0.1:{server.server_port}",
                          "python": __import__("sys").version.split()[0]}), flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    serve(parser.parse_args().port)

# URL journey lab

Requires Python 3. No dependencies, account, API key or database installation.

```sh
python3 lab.py
```

Open `http://127.0.0.1:8000/report/42`. Stop with Control-C. The server binds only to the local computer. If port8000 is occupied, use a different port in the server constructor and matching URLs.

1. Disable JavaScript and reload. The report remains readable; the enhancement button stays hidden. The native JSON link still works.
2. Enable JavaScript, reload and open Network tools. Click the status button: a separate `/api/status` request changes the existing page's message without changing its document URL.
3. Request `/missing` and observe404.
4. Run the exact conditional cache experiment:

```sh
curl -i http://127.0.0.1:8000/style.css
curl -i -H 'If-None-Match: "style-v1"' \
  http://127.0.0.1:8000/style.css
```

The first returns CSS200. The matching validator returns304 without a replacement body. A normal browser revisit may instead reuse a fresh cached response without sending that conditional request; those are different cache mechanisms.

The SQLite fixture is intentionally recreated in memory per query to eliminate setup, not a production persistence or performance example. Its report title is fixed trusted text. Adapting to arbitrary HTML content requires appropriate output escaping in addition to SQL parameter binding.

This local plainHTTP demonstration does not capture Internet DNS, TLS, QUIC, CDN behavior, private authentication or production database load. The video illustrates those separately using standards. No framework or universal hydration assumption is needed.

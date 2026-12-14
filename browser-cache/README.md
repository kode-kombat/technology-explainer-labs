# One cached shopping list — original loopback experiment

Python 3.11+ standard library. No account, API, web service, real user files or pip package needed for the manual lab.

```sh
python3 cache_lab.py --port 8000
```

Open http://127.0.0.1:8000 in a fresh browser profile/context. Leave DevTools “Disable cache” off. Use the buttons (ordinary default Fetch), not Reload. The toy file lives in a newly created temporary directory and is removed after Ctrl-C. Only 127.0.0.1 is bound; controls accept version1/2, not arbitrary paths. Do not expose the teaching server publicly.

- **fresh:** set milk, fetch, set milk+bread, fetch again immediately. During the six-second freshness lifetime the stored milk can return with no new data request. Wait more than seven seconds, fetch again: updated body. If setup takes too long, start a fresh context and retry; freshness age matters.
- **validate:** set milk, fetch twice. Server log shows200 then304 (zero body bytes); Fetch displays200 and stored milk. Set milk+bread, fetch again: old tag in request, new200 body (11bytes).
- **discard:** two unchanged fetches produce two200 bodies (5bytes each) in the recorded Chrome run, no If-None-Match.
- **versioned:** the UI requests v2; the automated probe also checks v1 then v1 again then v2. These paths always serve their fixed respective bytes, independent of the mutable toy file.

“Server log” shows actual data requests only; control/UI requests are excluded. ETags are quoted short SHA-256 labels chosen for these two fixtures, not a universal ETag format. This tiny server handles a single validator, not the full conditional-request grammar.

Optional reproducible automation needs Node20+, installed Google Chrome, and Playwright. In a public labs checkout, first enter the folder containing these two scripts:

```sh
cd browser-cache
npm install playwright
node browser_probe.cjs /tmp/my-cache-proof.json
```

`CACHE_LAB_PYTHON` may select a Python executable. When run inside Tutorial Studio, the tester can fall back to its installed code/web Playwright dependency. That Studio-only fallback does not exist in a public labs checkout; install Playwright locally as shown above. It spawns its own ephemeral-port server, uses fresh contexts per policy, explicitly enables caching and blocks service workers; it never installs request routes. Output is written only after all assertions pass. Each run records its own timestamp/build/timings rather than claiming byte-identical JSON. Do not overwrite an approved frozen proof; select your own output path.

Observed author run: Chrome159.0.8154.58, Python3.11.15, macOS. See proof-results.json for exact requests, headers, bytes, body fingerprints and browser results. Independent rerun and actual film checks remain separate reviews.

Bounds: default Fetch only; no reload/hard reload/history/bfcache/CDN/proxy/offline/privacy-erasure claim. No-store does not retroactively clear older responses. Versioned URLs work only when callers update their references and each old URL retains its bytes.

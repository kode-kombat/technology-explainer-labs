# Kode Kombat: technology explainer labs

Small original, reproducible models for understanding how things work. Most labs
use the Python 3 standard library; the JPEG lab requires the pinned Pillow version
listed in its setup instructions. No paid services, accounts or private data are
required.

- [URL journey](url-journey/): a local HTTP/SQLite server distinguishes HTML,
  optional JavaScript, native navigation, a separate API request and cache validators.
  Run `python3 url-journey/lab.py`, then visit http://127.0.0.1:8000/report/42.
  This plain-HTTP lab does not capture Internet DNS, TLS, QUIC or a CDN.
- [Phone GPS](phone-gps/pseudorange_model.py): run
  `python3 phone-gps/pseudorange_model.py`. An explicitly synthetic, flat 2D model
  demonstrates why receiver clock bias must be estimated with position. It is
  not a radio receiver, real phone trace, accuracy benchmark or complete 3D GPS.

## Use AI to investigate, then verify

Give an assistant the actual source and output. Ask it to explain a single
observation, name model assumptions, predict a changed input, and propose a
check. Run that check. Expected answers in companion articles are authored
criteria, not invented model conversations. Never paste credentials or private
location records. Read code before running it.

Tutorials and written explanations: https://kodekombat.com/learn

These are educational fixtures with stated limits, not production servers or
navigation software. No third-party character artwork or narration is included.

Additional original labs:

- [C to machine instructions](code-to-machine/)
- [Node waiting and a blocked callback](node-runtime/)

- [Password verification](password-verification/): run
  `python3 password-verification/verifier_lab.py`. Public fictional scrypt fixtures
  show enrollment, per-account salts, candidate replay and the limits of copied
  verifiers. Fixed salts are for reproducibility, not real enrollment guidance.
  Sequential derivations use a memory-cost setting associated with about 128 MiB;
  see the lab README for actual tested versions, settings and boundaries.


## More original mechanism laboratories

- [JPEG explained](jpeg-explained/README.md): original pixel fixtures, controlled encoding and a separate educational transform model.
- [Randomness explained](randomness-explained/README.md): seeded replay, checkpoints, extra-call divergence and a tiny generator prediction.


## AI representations and model operations

- [Text tokens](ai-tokens/README.md): inspect an installed historical vocabulary and a separate original tiny frequency-trained byte-pair model. Not a current hosted-model tokenizer or billing estimate.
- [Training and inference](ai-training-inference/README.md): trace two numerical parameters through forward calculation, backward gradients, optimizer updates and changed inputs. Not an LLM or product memory/privacy test.

Each folder lists its actual tested Python dependencies and complete runnable source. Installing packages can download dependencies; the already-installed author controls used no hosted calls.


## More original standalone experiments

- [AI subtitles: exact-zero, speech and amplitude controls](ai-subtitles/README.md). Reproduce a bounded local Whisper experiment using free synthetic speech and already-cached checkpoints; no hosted model calls or universal filtering claim.
- [Deleted names and a still-open file](deleted-file/README.md). Follow two names, an ordinary temporary file and an open handle, then recreate the pathname. Not a secure-erasure experiment.


## Data lookup and exact reconstruction

- [Database indexes](database-indexes/README.md): run
  `python3 database-indexes/index_lab.py` from this repository root. Six original
  in-memory SQLite cases compare an email lookup, an expression mismatch and its
  matching repair, a missing key and a covering index. Progress callbacks are
  measured VM-instruction events, not disk reads, rows visited or latency.
- [Lossless compression](lossless-compression/README.md): run
  `python3 lossless-compression/compression_lab.py` from this repository root.
  The script creates its named fixtures in `lossless-compression/output/` and
  writes `lossless-compression/proof-results.json`; keep unrelated files elsewhere.
  Real ZIP/DEFLATE round trips and complete archive sizes are separate from the
  original tagged copying decoder and prefix-code teaching table. Overlap,
  malformed instructions, inputs that grow and an actual second ZIP are checked.

Both labs use the Python standard library and public toy data, with no server,
package installation, credentials or hosted service. Their READMEs record tested
versions and limits; other Python, SQLite or zlib builds can change plans or sizes.
No universal speed, compression ratio, entropy or secure-erasure claim follows.


- [QR codes: original local encode, cover and decode controls](qr-codes/README.md)
- [Browser caching: fresh, revalidated and discarded shopping lists](browser-cache/README.md)


- [HTTPS certificates: expected names and trusted issuers](https-certificates/README.md)
- [Database transactions: two updates and an abrupt writer exit](database-transactions/README.md)


- [CPU cache: an original read-only line-cache model](cpu-cache/README.md)
- [UTF-8: selected code points and actual file bytes](utf8-bytes/README.md)

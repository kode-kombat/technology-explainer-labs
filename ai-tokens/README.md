# AI tokens: actual local encoding and an original tiny byte-pair model

Run `token_lab.py` with Python3.11 and the pinned dependencies in `requirements.txt`.
The author actually ran Python3.11.15, tiktoken0.14.0 and openai-whisper20250625.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python token_lab.py
```

Installing packages can download their dependencies and has a larger footprint than
this small experiment, particularly Whisper's dependency stack. The already-installed
author execution made zero vocabulary downloads and zero hosted-model calls. The
program uses only the installed Whisper tokenizer, not speech-model inference or
speech-model weights. No API key is needed. It refuses HTTP tokenizer-table loads.

The actual encoding is Whisper's packaged historical GPT-2 base vocabulary plus
unused Whisper special tokens. Its exact local vocabulary asset SHA256 is recorded
in the generated `proof-results.json`. This does not identify a current ChatGPT
encoding or compute hosted usage, pricing, context limits or intelligence.

Actual checks include exact text/byte round trips, leading-space changes, word-count
counterexamples, UTF8 fragments that fail individual decoding, and distinct Unicode
byte sequences. Join token bytes before decoding the whole sequence.

The separate ORIGINAL toy uses the invented word-presegmented corpus
`clue, clue, clues, blue`. It learns three merges from corpus pair counts using an
explicit deterministic tie rule, then separately applies the fixed learned ranks
to `clue` and unseen `glue`. Its ranks, IDs, corpus and preprocessing are not GPT-2's
learned history or a full tokenizer. The toy accepts ASCII strings only.

The script prints results and writes `proof-results.json` beside itself. It performs
no network request, account operation or paid generation. Package/version changes
must be inspected rather than silently treated as the same recorded experiment.

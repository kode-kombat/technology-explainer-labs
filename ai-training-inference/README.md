# Original training versus inference laboratory

This is a tiny **numeric** PyTorch model, not an LLM, chatbot, attention mechanism, product-memory test or hosted-model benchmark. Its extra input is one numeric adjustment. One weight tensor contains two trainable numbers; there is no bias and there are no buffers in this model.

Tested with CPython 3.11.15, PyTorch 2.15.0 and NumPy 2.4.6 on macOS, using CPU/float64 and two Torch threads. Use an appropriate official PyTorch wheel for your platform; the script explicitly runs on CPU. No GPU, downloaded model, account, network request or API key is needed by the experiment. This file does not install anything automatically.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python training_lab.py
```

The script prints actual JSON and asserts:

- Nine invented examples teach the rule `2*x+c` approximately. These are controlled fixtures, not real-world measurements or a generalization benchmark.
- `backward()` creates gradients without updating parameter bytes. A repeated backward accumulates gradients; the script resets/recomputes them before its measured optimizer update.
- `optimizer.step()` changes parameters. Recorded checkpoints include loss measured **after** each displayed update.
- With trained parameters held byte-identical, inputs `[2,0]`, `[2,1]`, `[2,-1]` produce approximately `4`, `5`, `3`.
- Evaluation mode alone does not prevent a deliberately executed gradient/optimizer update.
- Loading the saved parameter tensor restores the earlier bytes exactly.

The SHA values cover contiguous parameter bytes in this controlled run, not every possible state category. A different module can have buffers or other side effects; `no_grad()` controls gradient tracking and is not an immutability or privacy promise. Different machines/versions can have small numeric differences. Compare semantic assertions and the exact hashes **within your own run**, rather than promising universal cross-platform hashes.

Try the follow-up: omit `optimizer.step()` in the deliberately changed-target test. Predict which parameter hash will remain unchanged. The assertion expecting an update should fail; explain why instead of deleting it without understanding the changed experiment.

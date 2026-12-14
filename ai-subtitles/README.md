# Local subtitle investigation

Run `python subtitle_lab.py` in this directory with macOS, Samantha available to `say`, FFmpeg in PATH, the listed Python packages and already cached `~/.cache/whisper/tiny.pt` and `base.pt`. This experiment synthesizes an original public sentence using free local speech; it does not use personal recordings, hosted inference or paid voice.

The recorded environment was CPython3.11.15/macOS26.0.1 arm64/openai-whisper20250625/Torch2.15.0/NumPy2.4.6. Package installation and model preparation are separate setup operations that can download substantial data; this lab refuses missing checkpoints and makes no model-download request. A different OS/voice version may synthesize different waveform bytes. The output logs all waveform/checkpoint hashes.

The script creates/replaces only its named experiment files in `output/` and `proof-results.json`. Keep unrelated files elsewhere. The matrix includes tiny/base, six synthetic fixtures, reference no-speech skip and explicitly disabled skip. It checks ordinary speech words, exact zeros, the3s/30s contrast and exact retention override. Outputs are not a population error rate, current hosted service test, human listening trial or proof of training cause. The RMS cutoff is a deliberately bad teaching rule, not recommended production speech detection.

Cleanup: remove this new experiment directory when finished, after preserving any desired results. No private recordings, external data writes, benchmark or VAD validation is involved.

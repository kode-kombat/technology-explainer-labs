# Lossless compression lab

Run `python compression_lab.py` from a new owned experiment directory. Only Python standard-library modules are used. The recorded version was CPython 3.11.15 on macOS 26.0.1 arm64, zlib1.2.12. No pip installation, network calls, credentials or personal files are needed. Other Python/zlib versions may produce different valid bytes/sizes.

The script writes its named three original fixtures and ZIP files to `output/` and writes `proof-results.json` beside the script. Keep unrelated data elsewhere. It uses ZIP_DEFLATED level6 and fixed shopping.txt metadata; reads members in memory rather than extracting external archives. Delete this new lab directory for cleanup after saving any desired results.

The original tagged literal/reference decoder and prefix-code table are teaching formats, not ZIP/DEFLATE implementations or an optimal encoder. Overlapping output, wrong snapshot copying, invalid instructions, exact ZIP round trips, container overhead and the second ZIP are executed. Three constructed inputs do not estimate universal ratios, speed, entropy or encryption quality.

#!/usr/bin/env python3
"""Original standard-library UTF-8 file measurement; only owned temporary files."""
import json
from pathlib import Path
import platform
import tempfile


def main():
    rows = []
    with tempfile.TemporaryDirectory(prefix="utf8-byte-lab-") as folder:
        owned = Path(folder)
        for label, text, name in [("ASCII A", "A", "ascii.txt"),
                                  ("U+00E9", "\u00e9", "accent.txt"),
                                  ("two U+00E9", "\u00e9\u00e9", "double.txt")]:
            encoded = text.encode("utf-8")
            file = owned / name
            file.write_bytes(encoded)  # Exact bytes: no BOM or added newline.
            observed = file.read_bytes()
            assert observed == encoded and observed.decode("utf-8") == text
            assert file.stat().st_size == len(observed)
            rows.append({"label": label, "text": text,
                         "code_points": [f"U+{ord(c):04X}" for c in text],
                         "code_point_count": len(text), "utf8_bytes": len(observed),
                         "hex": observed.hex(" ").upper(), "file_bytes": file.stat().st_size,
                         "roundtrip_exact": True})
    assert [(r["code_point_count"], r["utf8_bytes"], r["hex"]) for r in rows] == [
        (1, 1, "41"), (1, 2, "C3 A9"), (2, 4, "C3 A9 C3 A9")]
    assert not owned.exists()
    print(json.dumps({"python": platform.python_version(), "encoding": "UTF-8",
                      "cases": rows, "owned_temporary_directory_removed": True,
                      "no_BOM_or_newline_added": True, "network_calls": 0},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

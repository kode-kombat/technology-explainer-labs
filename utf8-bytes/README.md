# One selected letter, two UTF-8 bytes

Run the original Python 3.11+ standard-library lab:

```sh
python3 utf8_lab.py
```

It creates only three files in its own TemporaryDirectory, reads the actual bytes and lengths, decodes them, and removes that directory. It accepts no existing file path. No account, pip dependency, provider or network call is needed.

| Text selected by this lab | Code points | Actual file bytes | Hexadecimal |
| --- | --- | --- | --- |
| A | U+0041 |1|41|
| precomposed é | U+00E9 |2|C3 A9|
| two precomposed é | U+00E9 U+00E9 |4|C3 A9 C3 A9|

The output asserts exact byte equality and decode round trips. No BOM or newline is added; this measures file payload length, not disk allocation or filesystem metadata. The captured run uses Python 3.11.15. These fixed UTF-8 results should remain stable; a different Python-version field is an honest fresh observation.

A byte is eight bits; a code point is a text identifier. UTF-8's one-byte range is 0–127. The value 233 requires the selected two-byte form, not one byte for the visible letter. This does not mean every value above 127 takes exactly two bytes, or every visible symbol is one code point. No normalization, complex emoji or grapheme-count claim is tested.

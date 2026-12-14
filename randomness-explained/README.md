# Original randomness replay laboratory

Run `python3 random_lab.py` with the standard library. Tested with CPython3.11.15. Two seeded streams match, saved state restores a continuation, an extra draw shifts a row, and an original16-state toy cycles. The toy is not Python Random or a security generator. The secrets call checks bytes type/length only; no entropy or cryptographic-quality test is performed. No sample secret is printed. Exact randrange values are recorded for the tested runtime, not promised across all Python versions.

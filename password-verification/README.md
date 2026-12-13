# Password verification: an original local fixture

Run from the repository root:

```sh
python3 password-verification/verifier_lab.py
```

No packages, accounts, server or network requests. Actual tested interpreter:
Python 3.11.15 / OpenSSL 3.6.4. Other environments need hashlib.scrypt support
and sufficient memory. The sequential N=131072/r=8/p=1 derivation is associated
with approximately 128 MiB algorithm memory; maxmem is 256 MiB. Memory use and
attacker speed were not measured.

Harry and Leia use the same public invented password with different fixed 16-byte
salts. Their verifier prefixes are 4d3e74c9… and 1d99d524…. Both correct checks pass;
a wrong candidate and a wrong stored salt fail; repeating the same complete inputs
reproduces the record. Two known public-fixture guesses return false then true.
The full verifier bytes and every assertion are visible in the source/output.

Fixed public salts are deliberate reproduction fixtures, not enrollment advice.
Real password handling should use maintained libraries, securely generated fresh
salts, suitable parameters and complete authentication controls. The unsafe plain
SHA256 equality control is explicitly not a password-storage recipe. Current
OWASP guidance generally favors Argon2id and documents scrypt as an alternative.

This is neither a complete authentication backend nor a breach/cracking benchmark.
No real password, account record, GPU estimate, TLS capture, memory-erasure test,
rate limiter, reset service or zero-knowledge protocol is included. Stored
password-derived data still exists, and a conventional verifier processes the
submitted candidate. Never paste real credentials/records into an assistant.

## Use AI to investigate, then verify

Give an assistant the actual public source and output. Ask it to explain why
different salts permit different account verifiers, how login repeats the same
derivation, and why a copied verifier permits candidate checks. Expected answer
criteria are authored in the companion article, not a fabricated conversation.
Run the assertions; if it recommends a new random salt at login, point to the
wrong-stored-salt control. Do not infer speed or full-system security from a toy.

Primary mechanisms:
- https://pages.nist.gov/800-63-4/sp800-63b.html
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- https://www.rfc-editor.org/rfc/rfc7914.txt
- https://docs.python.org/3.11/library/hashlib.html

Written explanations and current releases: https://kodekombat.com/learn

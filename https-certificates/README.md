# Local TLS certificate lab

Run `python3 tls_lab.py proof-results.json` in a fresh directory. Python3.11+ with TLS1.3 support and existing openssl executable are required. No packages, sockets, external services or OS trust-store changes. Temporary private keys are automatically removed. All clients keep hostname verification and CERT_REQUIRED on. Expected stable outcomes: accepted exact35-byte list; wrong-name rejected; unrelated-issuer rejected, both with0applicationbytes. Certificate dates/signatures/fingerprints vary per run.

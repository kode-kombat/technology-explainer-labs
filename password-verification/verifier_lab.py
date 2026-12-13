#!/usr/bin/env python3
"""Original password-verification teaching lab using public invented fixtures only.

No live login endpoint, user database, network requests or third-party hashes.
Fixed salts make this exact example reproducible. A real enrollment path should
use a maintained password library and cryptographically generated unique salts.
This is not a complete authentication implementation or a cracking benchmark.
"""
from pathlib import Path
import hashlib
import hmac
import json
import platform
import secrets
import ssl

PUBLIC_EXAMPLE_PASSWORD = 'river-clock-47'  # Public fixture, never a real credential.
SALT_HARRY = bytes.fromhex('000102030405060708090a0b0c0d0e0f')
SALT_LEIA = bytes.fromhex('101112131415161718191a1b1c1d1e1f')
PARAMETERS = {'n': 2**17, 'r': 8, 'p': 1, 'dklen': 32}
MAXMEM = 256 * 1024 * 1024


def derive(password, salt, parameters):
    return hashlib.scrypt(password.encode('utf-8'), salt=salt,
                          maxmem=MAXMEM, **parameters)


def make_record(password, salt):
    return {'algorithm': 'scrypt', 'parameters': dict(PARAMETERS),
            'salt_hex': salt.hex(),
            'verifier_hex': derive(password, salt, PARAMETERS).hex()}


def verify(password, record):
    # Records in this lab are trusted fixtures, not untrusted request parameters.
    # A production implementation needs parameter validation and many other controls.
    assert record['algorithm'] == 'scrypt'
    candidate = derive(password, bytes.fromhex(record['salt_hex']), record['parameters'])
    return hmac.compare_digest(candidate, bytes.fromhex(record['verifier_hex']))


def main():
    # Deliberately unsafe control: fast unsalted SHA256 is not password storage guidance.
    raw_harry = hashlib.sha256(PUBLIC_EXAMPLE_PASSWORD.encode()).hexdigest()
    raw_leia = hashlib.sha256(PUBLIC_EXAMPLE_PASSWORD.encode()).hexdigest()
    assert raw_harry == raw_leia
    harry = make_record(PUBLIC_EXAMPLE_PASSWORD, SALT_HARRY)
    leia = make_record(PUBLIC_EXAMPLE_PASSWORD, SALT_LEIA)
    assert harry['verifier_hex'] != leia['verifier_hex']
    assert 'password' not in harry and 'password' not in leia
    correct = verify(PUBLIC_EXAMPLE_PASSWORD, harry)
    leia_correct = verify(PUBLIC_EXAMPLE_PASSWORD, leia)
    wrong = verify('not-the-password', harry)
    assert correct is True and leia_correct is True and wrong is False
    replay = make_record(PUBLIC_EXAMPLE_PASSWORD, SALT_HARRY)
    assert replay == harry
    wrong_salt = dict(harry, salt_hex=leia['salt_hex'])
    wrong_salt_matches = verify(PUBLIC_EXAMPLE_PASSWORD, wrong_salt)
    assert wrong_salt_matches is False
    # Offline guessing only against the public fixture authored in this file.
    # Salt/algorithm/parameters are available in the copied record; no live login is used.
    guesses = ['not-the-password', PUBLIC_EXAMPLE_PASSWORD]
    checked = []
    for guess in guesses:
        matches = verify(guess, harry)
        checked.append({'public_fixture_candidate': guess, 'matches': matches})
        if matches:
            break
    assert [row['matches'] for row in checked] == [False, True]
    # Demonstrate an appropriate API for fresh salt bytes without claiming an entropy test.
    fresh_salt_length = len(secrets.token_bytes(16))
    assert fresh_salt_length == 16
    output = {
        'checks_passed': True,
        'versions': {'python': platform.python_version(), 'openssl': ssl.OPENSSL_VERSION},
        'scope': 'Public fictional two-account lab; no real credentials, server or network traffic.',
        'public_fixture_password': PUBLIC_EXAMPLE_PASSWORD,
        'fixed_fixture_salts_are_not_enrollment_advice': True,
        'unsafe_unsalted_sha256_control': {'same_fixture_password_same_output': raw_harry == raw_leia},
        'records': {'harry': harry, 'leia': leia},
        'checks': {'same_password_different_fixture_salts_different_verifiers': True,
                   'same_password_and_salt_reproduce_same_record': True,
                   'correct_password_matches': correct,
                   'leia_correct_password_matches': leia_correct,
                   'wrong_password_matches': wrong,
                   'correct_password_with_wrong_stored_salt_matches': wrong_salt_matches,
                   'fresh_salt_api_output_length_bytes': fresh_salt_length},
        'public_fixture_offline_guesses': checked,
        'limits': ['Not a complete authentication system, deployment recommendation or security audit.',
                   'No timing benchmark, GPU estimate or password-strength guarantee.',
                   'Fixed public salts are deliberate reproducible fixtures; real salts should be securely generated.',
                   'No claimed zero-knowledge login: a conventional verifier processes the submitted password.',
                   'No real memory-erasure, TLS, login-rate-limiting, pepper, reset or passkey implementation tested.',
                   'Different outputs are observed for these fixtures, not a mathematical no-collision theorem.'],
        'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    print(json.dumps(output, indent=2))

if __name__ == '__main__':
    main()

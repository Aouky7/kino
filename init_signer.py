#!/usr/bin/env python3
"""Create one persistent private signer; retain an existing valid signer."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

ARCHIVE = Path('/root/archive/kore-own-stage1')
KEYSTORE = ARCHIVE / 'kore-own.keystore'
PASSWORD = ARCHIVE / 'keystore-password.txt'
CERT = ARCHIVE / 'signer.der'
META = ARCHIVE / 'signer-public.json'


def main():
    os.umask(0o077)
    ARCHIVE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if KEYSTORE.exists():
        assert PASSWORD.is_file(), 'Existing signer password is missing'
        key, cert, _ = pkcs12.load_key_and_certificates(KEYSTORE.read_bytes(), PASSWORD.read_bytes().strip())
        assert key and cert
        assert key.public_key().public_numbers() == cert.public_key().public_numbers()
        state = 'reused'
    else:
        assert not any(p.exists() for p in (PASSWORD, CERT, META)), 'Partial signer state; inspect before modifying'
        key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        subject = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, 'Kore Own Stage 1'),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, 'YG Personal Build'),
        ])
        now = datetime.now(timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(days=1))
                .not_valid_after(now + timedelta(days=365 * 25))
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .sign(key, hashes.SHA256()))
        password = secrets.token_urlsafe(32).encode()
        blob = pkcs12.serialize_key_and_certificates(b'kore-own', key, cert, None,
                    serialization.BestAvailableEncryption(password))
        with PASSWORD.open('xb') as f:
            f.write(password + b'\n')
        with KEYSTORE.open('xb') as f:
            f.write(blob)
        state = 'created'
    der = cert.public_bytes(serialization.Encoding.DER)
    fingerprint = hashlib.sha256(der).hexdigest()
    metadata = {'alias': 'kore-own', 'format': 'PKCS12', 'certificate_sha256': fingerprint,
                'subject': cert.subject.rfc4514_string(), 'package': 'com.koreplay.ownapp',
                'private_archive': str(ARCHIVE), 'private_material_in_deliverables': False}
    if CERT.exists():
        assert CERT.read_bytes() == der, 'Existing public certificate differs'
    else:
        CERT.write_bytes(der)
    if META.exists():
        assert json.loads(META.read_text()) == metadata, 'Existing signer metadata differs'
    else:
        META.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n')
    assert KEYSTORE.stat().st_mode & 0o077 == 0
    assert PASSWORD.stat().st_mode & 0o077 == 0
    print(json.dumps({'signer': state, **metadata}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Small synthetic checks: no archive keys, candidate packaging, or device access."""
import base64
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import warnings
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cryptography import x509
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.x509.oid import NameOID
from package_channel import member_table, packed_symbols, raw_json, unpacked_symbols, zip_members as pack_zip
from package_subtitles import (bump_version, dex_facts, preserved_declarations, seal, signature_check,
                               update_imports, verify_contracts, verify_unchanged)
from subtitle_candidate import (PACKAGE, authenticated, decrypt_payload, inspect_apk,
                                sha, verify_members, zip_members)


class IntegrityChecks(unittest.TestCase):
    def setUp(self):
        self.root = b'test-only-root-32-bytes..........'
        self.members = {'classes.dex': b'fixture-dex', 'lib/arm64-v8a/libfixture.so': b'original-native'}
        self.plain = pack_zip(self.members)
        self.table = member_table(self.members)
        self.cipher, self.payload = seal(self.root, self.plain, 'mpv', 'arm64-v8a', 'guard')

    def decrypt(self, cipher=None, payload=None, table=None, guard='guard'):
        return decrypt_payload(self.root, 'mpv', self.cipher if cipher is None else cipher,
                               self.payload if payload is None else payload, 'arm64-v8a',
                               self.table if table is None else table, guard)

    def test_aes_roundtrip_and_member_hashes(self):
        self.assertEqual(self.decrypt(), (self.plain, self.members))
        with self.assertRaises(ValueError):
            self.decrypt(cipher=self.cipher[:-1])
        changed = self.cipher[:-1] + bytes([self.cipher[-1] ^ 1])
        with self.assertRaises(InvalidTag):
            self.decrypt(cipher=changed, payload={**self.payload, 'sha256': sha(changed)})
        with self.assertRaises(InvalidTag):
            self.decrypt(guard='different-guard')
        broken = [{**row, 'sha256': '0' * 64} for row in self.table]
        with self.assertRaises(ValueError):
            self.decrypt(table=broken)

    def test_apk_signature_output_requires_both_schemes_and_same_signer(self):
        output = ('Verified using v1 scheme (JAR signing): false\n'
                  'Verified using v2 scheme (APK Signature Scheme v2): true\n'
                  'Verified using v3 scheme (APK Signature Scheme v3): true\n'
                  'Signer #1 certificate SHA-256 digest: ' + 'a' * 64 + '\n')
        with patch('package_subtitles.subprocess.run', return_value=SimpleNamespace(stdout=output)):
            self.assertEqual(signature_check(Path('fixture.apk'), 'a' * 64), output)
            with self.assertRaises(ValueError):
                signature_check(Path('fixture.apk'), 'b' * 64)
        with patch('package_subtitles.subprocess.run', return_value=SimpleNamespace(stdout=output.replace(': true', ': false', 1))):
            with self.assertRaises(ValueError):
                signature_check(Path('fixture.apk'), 'a' * 64)

    def test_core_payload_aad_has_no_guard(self):
        cipher, payload = seal(self.root, self.plain, 'core', 'core-payload')
        self.assertEqual(decrypt_payload(self.root, 'core', cipher, payload, 'core-payload', self.table)[0], self.plain)
        with self.assertRaises(InvalidTag):
            decrypt_payload(self.root, 'core', cipher, payload, 'core-payload', self.table, '')

    def test_zip_and_manifest_ambiguity_rejected(self):
        self.assertEqual(zip_members(self.plain), self.members)
        with self.assertRaises(ValueError):
            verify_members(self.members, self.table + [self.table[0]])
        with self.assertRaises(ValueError):
            verify_members({**self.members, 'unexpected': b'x'}, self.table)
        for names in (['same', 'same'], ['../escape.dex'], ['/absolute.dex'], ['bad\\path.dex']):
            stream = io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                with zipfile.ZipFile(stream, 'w') as archive:
                    for name in names:
                        archive.writestr(name, b'x')
            with self.assertRaises(ValueError):
                zip_members(stream.getvalue())

    def test_unchanged_members_and_baseline_identity(self):
        changed = {**self.members, 'classes.dex': b'new-dex'}
        self.assertEqual(verify_unchanged(self.members, changed, {'classes.dex'}, 'test'), ['classes.dex'])
        changed['lib/arm64-v8a/libfixture.so'] = b'changed-native'
        with self.assertRaises(ValueError):
            verify_unchanged(self.members, changed, {'classes.dex'}, 'test')
        with tempfile.TemporaryDirectory(prefix='subtitle-package-test-') as directory:
            path = Path(directory) / 'wrong.apk'
            path.write_bytes(self.plain)
            with self.assertRaisesRegex(ValueError, 'baseline identity'):
                inspect_apk(path, self.root, '0' * 64, '0' * 64)
        with self.assertRaisesRegex(ValueError, 'DEX header'):
            dex_facts(b'not-a-dex', 'negative')

    def test_signed_metadata_rejects_wrong_identity_and_tampering(self):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'package-self-check')])
        now = datetime.now(timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                .serial_number(1).not_valid_before(now - timedelta(minutes=1))
                .not_valid_after(now + timedelta(days=1)).sign(key, hashes.SHA256()))
        der = cert.public_bytes(Encoding.DER)
        meta = {'applicationId': PACKAGE, 'signingCertificate': base64.b64encode(der).decode(), 'signerSha256': sha(der)}
        raw = raw_json(meta)
        signature = key.sign(raw, padding.PKCS1v15(), hashes.SHA256())
        self.assertEqual(authenticated(raw, signature, sha(der)), meta)
        with self.assertRaises(ValueError):
            authenticated(raw, signature, '0' * 64)
        with self.assertRaises(InvalidSignature):
            authenticated(raw + b' ', signature, sha(der))
        with self.assertRaises(ValueError):
            authenticated(raw_json({**meta, 'applicationId': 'other'}), signature, sha(der))


class ContractChecks(unittest.TestCase):
    CLASS = 'C|Lbridge/Player;|1|Ljava/lang/Object;|'
    PUBLIC = 'M|Lbridge/Player;->getTracks()V|1'
    PRIVATE = 'M|Lbridge/Player;->lambda$old()V|2'
    ADDED = 'M|Lbridge/Player;->setSubtitleDelay(D)V|1'

    def test_mpv_public_abi_survives_private_compiler_churn(self):
        before = {self.CLASS, self.PUBLIC, self.PRIVATE}
        after = {self.CLASS, self.PUBLIC, self.ADDED}
        self.assertEqual(preserved_declarations('mpv', before, after), {self.ADDED})
        with self.assertRaises(ValueError):
            preserved_declarations('mpv', before, after - {self.PUBLIC})
        with self.assertRaises(ValueError):
            preserved_declarations('mpv', before, after - {self.CLASS})
        for label in ('core', 'ui'):
            with self.assertRaises(ValueError):
                preserved_declarations(label, before, after)

    def test_reference_derived_bridge_contracts_and_stale_import(self):
        contract = {'exports': packed_symbols([]), 'imports': {'mpv': packed_symbols({self.CLASS, self.PUBLIC})}}
        exports = {self.CLASS, self.PUBLIC, self.ADDED}
        added = update_imports(contract, 'mpv', exports, {'M|Lbridge/Player;->setSubtitleDelay(D)V'})
        self.assertEqual(added, {self.ADDED})
        self.assertEqual(unpacked_symbols(contract['imports']['mpv']), exports)
        host = {'pluginSystem': contract}
        plugins = {'mpv': {'compatibility': {'exports': packed_symbols(exports), 'imports': {}}}}
        verify_contracts(host, plugins)
        plugins['mpv']['compatibility']['exports'] = packed_symbols(exports - {self.ADDED})
        with self.assertRaises(ValueError):
            verify_contracts(host, plugins)
        with self.assertRaises(ValueError):
            update_imports(contract, 'mpv', exports - {self.PUBLIC}, set())

    def test_locally_defined_annotation_is_not_a_cross_plugin_dependency(self):
        annotation = 'C|Lcom/android/tools/r8/annotations/LambdaMethod;|13825|Ljava/lang/Object;|Ljava/lang/annotation/Annotation;'
        contract = {'exports': packed_symbols({annotation}), 'imports': {}}
        added = update_imports(contract, 'mpv', {annotation, self.ADDED},
                               {'C|Lcom/android/tools/r8/annotations/LambdaMethod;',
                                'M|Lbridge/Player;->setSubtitleDelay(D)V'})
        self.assertEqual(added, {self.ADDED})
        self.assertEqual(unpacked_symbols(contract['imports']['mpv']), {self.ADDED})

    def test_monotonic_versions(self):
        self.assertEqual(bump_version('1.0.18'), '1.0.19')
        self.assertEqual(bump_version('1.0.3'), '1.0.4')
        self.assertEqual(bump_version('1.0.18', '1.1.0'), '1.1.0')
        for value in ('1.0.18', '1.0.2', '1.0.x', '2'):
            with self.assertRaises(ValueError):
                bump_version('1.0.18', value)


if __name__ == '__main__':
    unittest.main(verbosity=2)

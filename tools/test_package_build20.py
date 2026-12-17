#!/usr/bin/env python3
"""Focused unit tests for build.20 package gates; no signing material used."""
import unittest
import sys
from pathlib import Path
from types import SimpleNamespace
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))

import package_build20 as release
from package_channel import packed_symbols


class PackageBuild20GateTests(unittest.TestCase):
    def test_own_build_feature_reflects_selected_phase_batches(self):
        self.assertEqual(release.own_build_feature(), 'build20-phase1')
        self.assertEqual(release.own_build_feature({'core': [], 'ui': []}), 'build20-phase1')
        self.assertEqual(release.own_build_feature({'core': ['S1-1'], 'ui': []}), 'build20-phase2-s1')
        self.assertEqual(release.own_build_feature({'core': [], 'ui': ['S1-3']}), 'build20-phase2-s1')

    def test_exports_are_derived_only_from_actual_symbols(self):
        actual = {'C|LExample;|1|Ljava/lang/Object;|', 'M|LExample;->run()V|9'}
        exports = release.actual_exports(actual)
        self.assertTrue(actual <= exports)
        self.assertNotIn('M|LExample;->stale()V|1', exports)

    def test_import_must_match_real_provider_member(self):
        facts = {'host': {'symbols': {'C|LHost;|1|Ljava/lang/Object;|'}},
                 'ui': {'symbols': set()}}
        contracts = {'ui': {'imports': {'host': packed_symbols(['C|LHost;|1|Ljava/lang/Object;|'])}}}
        result = release.verify_actual_imports(contracts, facts)
        self.assertEqual(result['importsChecked']['ui'], 1)
        contracts['ui']['imports']['host'] = packed_symbols(['M|LHost;->missing()V|1'])
        with self.assertRaisesRegex(ValueError, 'actual provider export'):
            release.verify_actual_imports(contracts, facts)

    def test_missing_provider_and_missing_owner_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'Missing actual DEX provider'):
            release.verify_actual_imports({'ui': {'imports': {'ghost': packed_symbols([])}}},
                                          {'ui': {'symbols': set()}})
        with self.assertRaisesRegex(ValueError, 'actual provider export'):
            release.verify_actual_imports(
                {'ui': {'imports': {'host': packed_symbols(['C|LAbsent;|1|Ljava/lang/Object;|'])}}},
                {'ui': {'symbols': set()}, 'host': {'symbols': set()}})

    def test_report_binding_uses_exact_bytes_and_rejects_stale_hash(self):
        blob = b'current build bytes'
        report = {'status': 'PASS', 'dexSha256': release.sha(blob)}
        self.assertEqual(release.verify_report_bytes('core', blob, report)['sha256'], release.sha(blob))
        report['dexSha256'] = release.sha(b'earlier build')
        with self.assertRaisesRegex(ValueError, 'does not bind'):
            release.verify_report_bytes('core', blob, report)

    def test_archive_preservation_rejects_removed_extra_or_unreviewed_members(self):
        original = {'classes.dex': b'a', 'resources.arsc': b'r'}
        self.assertEqual(release.check_member_preservation(
            original, {'classes.dex': b'b', 'resources.arsc': b'r'}, {'classes.dex'}), ['classes.dex'])
        for candidate in ({'classes.dex': b'b'},
                          {**original, 'extra': b'x'},
                          {'classes.dex': b'b', 'resources.arsc': b'changed'}):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                release.check_member_preservation(original, candidate, {'classes.dex'})

    def test_input_pin_hashes_file_bytes_and_rejects_changed_input(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-package20-test-') as directory:
            path = Path(directory) / 'input'
            path.write_bytes(b'authenticated input')
            ctx = SimpleNamespace(inputs={'input': path}, manifest={
                'inputs': {'input': {'sha256': release.sha(path.read_bytes())}}})
            self.assertEqual(release._manifest_input(ctx, 'input'), path)
            path.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'Pinned input differs'):
                release._manifest_input(ctx, 'input')

    def test_real_binary_manifest_rewrites_only_typed_version(self):
        path = release.ROOT / release.cfg.BUILD20['host']['path']
        self.assertTrue(path.is_file(), 'Pinned official build20 fixture is required')
        self.assertEqual(release.previous.driver.sha(path), release.cfg.BUILD20['host']['sha256'])
        with zipfile.ZipFile(path) as archive:
            original = archive.read('AndroidManifest.xml')
        changed = release.patch_version_code(original, 1006000, 1006001)
        self.assertEqual(len(changed), len(original))
        self.assertEqual(sum(a != b for a, b in zip(changed, original)), 1)
        self.assertEqual(release.android_identity(changed)['versionCode'], 1006001)
        with self.assertRaisesRegex(ValueError, 'encoding/value changed'):
            release.patch_version_code(original, 10009, 1006001)

    def test_signature_gate_rejects_missing_scheme_wrong_signer_and_duplicate_signer(self):
        valid = ('Verified using v2 scheme (APK Signature Scheme v2): true\n'
                 'Verified using v3 scheme (APK Signature Scheme v3): true\n'
                 'Signer #1 certificate SHA-256 digest: ' + release.SIGNER_SHA + '\n')
        release.verify_apk_signature_output(valid)
        for changed in (valid.replace('v3 scheme', 'v4 scheme'),
                        valid.replace(release.SIGNER_SHA, '0' * 64),
                        valid + 'Signer #2 certificate SHA-256 digest: ' + release.SIGNER_SHA):
            with self.subTest(output=changed), self.assertRaises(ValueError):
                release.verify_apk_signature_output(changed)

    def test_shared_class_gate_rejects_new_cross_payload_duplicate(self):
        def facts(*names):
            return {'symbols': {'C|L' + name + ';|1|Ljava/lang/Object;|' for name in names}}
        parts = {'primary': facts('Host', 'Shared'), 'secondary': facts('Other'),
                 'core': facts('Core', 'Shared')}
        self.assertEqual(release.verify_shared_classes(facts('Host', 'Shared'),
                                                      facts('Core', 'Shared'), parts), ['LShared;'])
        parts['core'] = facts('Core', 'Shared', 'Host')
        with self.assertRaisesRegex(ValueError, 'shared-class boundary'):
            release.verify_shared_classes(facts('Host', 'Shared'), facts('Core', 'Shared'), parts)

    def test_payload_authentication_rejects_cipher_and_member_tampering(self):
        from subtitle_candidate import decrypt_payload
        root = b'r' * 32
        members = {'classes.dex': b'test payload', 'res/value': b'fixed'}
        plain = release.zip_members(members)
        guard = 'a' * 64
        cipher, entry = release.seal(root, plain, 'media3', 'arm64-v8a', guard)
        _, actual = decrypt_payload(root, 'media3', cipher, entry, 'arm64-v8a',
                                     release.member_table(members), guard)
        self.assertEqual(actual, members)
        with self.assertRaises(ValueError):
            decrypt_payload(root, 'media3', cipher[:-1] + bytes([cipher[-1] ^ 1]),
                            entry, 'arm64-v8a', release.member_table(members), guard)
        changed = release.member_table({'classes.dex': b'other', 'res/value': b'fixed'})
        with self.assertRaises(ValueError):
            decrypt_payload(root, 'media3', cipher, entry, 'arm64-v8a', changed, guard)


if __name__ == '__main__':
    unittest.main()

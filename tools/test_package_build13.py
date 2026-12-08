#!/usr/bin/env python3
"""Focused checks for build.13 packaging boundaries, without private signing keys."""
from pathlib import Path
import tempfile
import unittest

import package_build13 as release
from package_channel import packed_symbols, unpacked_symbols


class PackageBuild13Tests(unittest.TestCase):
    def test_reflection_aliases_are_derived_from_actual_members(self):
        actual = {'C|LExample;|17|Ljava/lang/Object;|',
                  'M|LExample;-><init>()V|65537', 'M|LExample;->nativeMethod()V|257',
                  'F|LExample;->$r8$clinit:I|4121'}
        exports = release.actual_exports(actual)
        self.assertTrue(actual <= exports)
        self.assertIn('M|LExample;-><init>()V|1', exports)
        self.assertIn('M|LExample;->nativeMethod()V|1', exports)
        self.assertIn('F|LExample;->$r8$clinit:I|25', exports)
        self.assertFalse(any('missing' in row for row in exports))
        self.assertEqual(len({release.symbol_id(row) for row in exports}), 4)

    def test_mask_retains_access_static_final_and_abstract(self):
        for flag in (1, 2, 4, 8, 16, 1024):
            row = 'M|LExample;->run()V|' + str(flag)
            self.assertEqual(release.normalized_declaration(row), row)
        self.assertEqual(release.normalized_declaration('F|LExample;->field:I|16409'), 'F|LExample;->field:I|25')
        cls = 'C|LEnum;|16401|Ljava/lang/Enum;|'
        self.assertEqual(release.normalized_declaration(cls), cls)

    def test_providers_cannot_satisfy_a_missing_required_bridge(self):
        contract = {'exports': packed_symbols([]), 'imports': {'host': packed_symbols(['M|LH;->missing()V|9'])}}
        with self.assertRaisesRegex(ValueError, 'imports lost'):
            release.merge_imports(contract, {'host': {'C|LH;|1|Ljava/lang/Object;|'}}, set())

    def test_ui_metadata_keeps_new_imports_and_existing_mpv_bridge(self):
        old = {'category': 'ui', 'title': 'Own UI', 'description': 'UI', 'displayOrder': 10, 'requires': [], 'compatibility': {'imports': {'mpv': packed_symbols(['M|LMPV;->bridge()V|1'])}}}
        base = {'pluginId': 'ui', 'abis': ['arm64-v8a'], 'schema': 2,
                'compatibility': {'keyId': 'official', 'imports': {'host': packed_symbols(['new-host']), 'media3': packed_symbols(['new-cache'])}, 'exports': packed_symbols([])}}
        result = release.own_metadata(old, base, {'C|LUi;|1|Ljava/lang/Object;|'}, b'r' * 32, b'certificate', '1.0.27')
        self.assertEqual(unpacked_symbols(result['compatibility']['imports']['media3']), {'new-cache'})
        self.assertEqual(unpacked_symbols(result['compatibility']['imports']['mpv']), {'M|LMPV;->bridge()V|1'})
        self.assertEqual(result['builtWithHostVersion'], 10010)
        self.assertEqual(result['applicationId'], 'com.koreplay.ownapp')
        self.assertEqual(base['compatibility']['keyId'], 'official')
        self.assertEqual(result['category'], 'ui')

    def test_preservation_detects_removed_extra_and_unreviewed_resource(self):
        before = {'classes.dex': b'old', 'font': b'font'}
        self.assertEqual(release.check_member_preservation(before, dict(before, **{'classes.dex': b'new'}), {'classes.dex'}), ['classes.dex'])
        for after in ({'classes.dex': b'new'}, {**before, 'extra': b'extra'}, dict(before, font=b'bad')):
            with self.assertRaises(ValueError):
                release.check_member_preservation(before, after, {'classes.dex'})

    def test_class_uniqueness_catches_wrong_partition(self):
        facts = {'primary': {'symbols': {'C|LExample;|1|Ljava/lang/Object;|'}}, 'secondary': {'symbols': set()}}
        self.assertEqual(release.check_class_uniqueness(facts), {'primary': 1, 'secondary': 0})
        facts['secondary']['symbols'] = facts['primary']['symbols']
        with self.assertRaisesRegex(ValueError, 'Duplicate class'):
            release.check_class_uniqueness(facts)

    def test_actual_member_gate_detects_a_missing_bridge_even_with_no_import(self):
        providers = {'host': {'symbols': {'C|LHost;|1|Ljava/lang/Object;|'},
                              'references': {'M|LMpv;->bridge()V'}},
                     'mpv': {'symbols': {'C|LMpv;|1|Ljava/lang/Object;|', 'M|LMpv;->bridge()V|1'},
                             'references': set()}}
        self.assertEqual(release.check_reference_closure(providers)['actualCrossProviderMemberIdsChecked']['host'], 1)
        providers['mpv']['symbols'].remove('M|LMpv;->bridge()V|1')
        with self.assertRaisesRegex(ValueError, 'Unresolved actual'):
            release.check_reference_closure(providers)

    def test_actual_member_gate_resolves_real_inherited_members(self):
        providers = {'ui': {'symbols': set(), 'references': {'M|LChild;->play()V'}},
                     'host': {'symbols': {'C|LChild;|1|LParent;|', 'C|LParent;|1|Ljava/lang/Object;|',
                                          'M|LParent;->play()V|1'}, 'references': set()}}
        self.assertEqual(release.check_reference_closure(providers)['missingMembers'], [])

    def test_input_pin_fails_before_loading_unknown_bytes(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-package13-test-') as directory:
            path = Path(directory) / 'input'
            path.write_bytes(b'original')
            self.assertEqual(release.pinned(path, release.sha(b'original')), path)
            with self.assertRaisesRegex(ValueError, 'Pinned input differs'):
                release.pinned(path, release.sha(b'changed'))


if __name__ == '__main__':
    unittest.main()

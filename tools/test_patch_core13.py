#!/usr/bin/env python3
"""Focused core13 three-way merge tests; real DEX checks use the separate CLI."""
from pathlib import Path
import tempfile
import unittest

import patch_core13 as core


HEADER = '.class LExample;\n.super Ljava/lang/Object;\n.field public value:I\n'


def method(name, value):
    return '.method public static ' + name + '()I\n    .registers 1\n    const/4 v0, ' + str(value) + '\n    return v0\n.end method\n'


class CoreMigrationTests(unittest.TestCase):
    def setUp(self):
        self.original = HEADER + method('route', 1) + method('upstream', 2)
        self.own = HEADER + method('route', 3) + method('upstream', 2)

    def test_merge_preserves_upstream_new_member_and_edited_other_body(self):
        upstream = HEADER + method('route', 1) + method('upstream', 4) + method('added', 5)
        actual, changed = core.merge_class(self.original, self.own, upstream)
        self.assertEqual(actual, HEADER + method('route', 3) + method('upstream', 4) + method('added', 5))
        self.assertEqual(set(changed), {'route()I'})

    def test_merge_preserves_upstream_class_annotations(self):
        annotation = '.annotation system Ldalvik/annotation/Signature;\n    value = {"LNew;"}\n.end annotation\n'
        upstream = self.original.replace('.field', annotation + '.field')
        result, _ = core.merge_class(self.original, self.own, upstream)
        self.assertEqual(result, self.own.replace('.field', annotation + '.field'))

    def test_previously_applied_body_is_accepted(self):
        result, _ = core.merge_class(self.original, self.own, self.own)
        self.assertEqual(result, self.own)

    def test_conflict_and_removed_target_fail_closed(self):
        for upstream in (HEADER + method('route', 4) + method('upstream', 2), HEADER + method('upstream', 2)):
            with self.subTest(upstream=upstream), self.assertRaises(ValueError):
                core.merge_class(self.original, self.own, upstream)

    def test_own_field_class_and_declaration_drift_fail(self):
        for own in (self.own.replace('value:I', 'value:J'), self.own.replace('LExample;', 'LWrong;'),
                    self.own.replace('.method public static route', '.method private static route'),
                    self.own + method('surprise', 6), HEADER + method('route', 3)):
            with self.subTest(own=own), self.assertRaises(ValueError):
                core.merge_class(self.original, own, self.original)

    def test_duplicate_and_unterminated_method_fail(self):
        for body in (self.own + method('route', 4), self.own.replace('.end method', '', 1)):
            with self.subTest(body=body), self.assertRaises(ValueError):
                core.methods(body)

    def test_read_tree_checks_declared_owner_and_accepts_no_access_flags(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-core13-test-') as directory:
            root = Path(directory)
            path = root / 'Example.smali'
            path.write_text(self.original)
            self.assertEqual(core.read_tree(root), {'Example.smali': self.original})
            path.write_text(self.original.replace('LExample;', 'LWrong;'))
            with self.assertRaisesRegex(ValueError, 'class/path mismatch'):
                core.read_tree(root)

    def test_full_readback_detects_body_mutation_and_extra_or_missing_class(self):
        expected = {'Example.smali': self.own}
        core.verify_readback(expected, dict(expected))
        for actual in ({}, {'Example.smali': self.original}, {**expected, 'Other.smali': self.own}):
            with self.subTest(actual=actual), self.assertRaises(ValueError):
                core.verify_readback(expected, actual)

    def test_pinned_change_set_rejects_an_unreviewed_method(self):
        with self.assertRaisesRegex(ValueError, 'six reviewed methods'):
            core.merge_trees({'Example.smali': self.original}, {'Example.smali': self.own},
                             {'Example.smali': self.original})

    def test_identity_patch_changes_literals_without_renaming_descriptors(self):
        source = '.class public Lcom/koreplay/mobile/Example;\n.super Ljava/lang/Object;\n' + method('route', 1)
        source += '# "com.koreplay.mobile"\n'
        patched, counts = core.normalize_tree({'Example.smali': source}, 'd' * 64)
        self.assertIn('.class public Lcom/koreplay/mobile/Example;', patched['Example.smali'])
        self.assertIn('"com.koreplay.ownapp"', patched['Example.smali'])
        self.assertEqual(counts['package'], 1)


if __name__ == '__main__':
    unittest.main()

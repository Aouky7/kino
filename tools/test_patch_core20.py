#!/usr/bin/env python3
"""Focused build.20 Core merge tests; real DEX checks use the separate CLI."""
from unittest.mock import patch
import unittest

import build20_config as cfg
import patch_core20 as core


HEADER = '.class LExample;\n.super Ljava/lang/Object;\n'


def method(name, value):
    return ('.method public static ' + name + '()I\n'
            '    .registers 1\n'
            '    const/4 v0, ' + str(value) + '\n'
            '    return v0\n.end method\n')


class Core20ConfigTests(unittest.TestCase):
    def test_targets_are_nonempty_tuples_of_method_names(self):
        for owner, identities in cfg.PHASE1_CORE_METHODS.items():
            with self.subTest(owner=owner):
                self.assertIsInstance(identities, tuple)
                self.assertTrue(identities)
                self.assertTrue(all(isinstance(row, str) and row for row in identities))


class Core20MergeTests(unittest.TestCase):
    TARGETS = {'Example.smali': ('route()I',)}

    def setUp(self):
        self.original = HEADER + method('route', 1) + method('other', 2)
        self.own = HEADER + method('route', 3) + method('other', 2)
        self.upstream = (HEADER + '.field public added:I\n' + method('route', 1)
                         + method('other', 4) + method('extra', 5))

    def merge(self, own=None, upstream=None):
        with patch.dict(cfg.PHASE1_CORE_METHODS, self.TARGETS, clear=True):
            return core.merge({'Example.smali': self.original},
                              {'Example.smali': own or self.own},
                              {'Example.smali': upstream or self.upstream})

    def test_merge_replaces_only_reviewed_method_and_keeps_upstream_shell(self):
        merged, rows = self.merge()
        self.assertEqual(merged['Example.smali'],
                         HEADER + '.field public added:I\n' + method('route', 3)
                         + method('other', 4) + method('extra', 5))
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]['upstreamChanged'])

    def test_upstream_same_body_is_accepted_without_touching_other_methods(self):
        upstream = HEADER + method('route', 3) + method('other', 4)
        merged, rows = self.merge(upstream=upstream)
        self.assertEqual(merged['Example.smali'], upstream)
        self.assertEqual(len(rows), 1)

    def test_unreviewed_conflict_and_removed_target_fail_closed(self):
        for upstream in (HEADER + method('route', 4) + method('other', 2),
                         HEADER + method('other', 2)):
            with self.subTest(upstream=upstream), self.assertRaises(ValueError):
                self.merge(upstream=upstream)

    def test_own_extra_method_and_class_shell_change_fail_closed(self):
        for own in (self.own + method('extra', 6),
                    self.own.replace('LExample;', 'LWrong;'),
                    self.own.replace('public static route', 'private static route')):
            with self.subTest(own=own), self.assertRaises(ValueError):
                self.merge(own=own)

    def test_own_added_or_removed_non_target_class_is_rejected(self):
        original = {'Example.smali': self.original, 'Unchanged.smali': HEADER + method('other', 2)}
        own = {'Example.smali': self.own, 'Unchanged.smali': original['Unchanged.smali']}
        upstream = {'Example.smali': self.upstream, 'Unchanged.smali': original['Unchanged.smali']}
        for changed in ({**own, 'Unexpected.smali': HEADER}, {'Example.smali': self.own}):
            with self.subTest(classes=sorted(changed)), patch.dict(
                    cfg.PHASE1_CORE_METHODS, self.TARGETS, clear=True), self.assertRaisesRegex(
                    ValueError, 'class inventory changed'):
                core.merge(original, changed, upstream)


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Guards for the host ApiConfig B5c2 dual-DEX replay runner (pure functions)."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import host_apiconfig_live_check as runner  # noqa: E402

OWNER = 'com/github/tvbox/osc/api/ApiConfig'
HEADER = '.class public Lcom/github/tvbox/osc/api/ApiConfig;\n.super Ljava/lang/Object;\n'


def method(name):
    return ('.method public final ' + name + '\n    .registers 1\n    return-void\n'
            '.end method\n')


class SeamTests(unittest.TestCase):
    def test_planned_method_count_is_frozen(self):
        total = sum(len(methods) for methods in runner.B5C2_METHODS.values())
        self.assertEqual(total, 12)
        self.assertEqual(set(runner.B5C2_METHODS), {OWNER})

    def test_mutants_target_planned_methods(self):
        for kind, (owner, method_name, old, new) in runner.MUTANTS.items():
            self.assertEqual(owner, OWNER, kind)
            self.assertIn(method_name, runner.B5C2_METHODS[owner], kind)
            self.assertNotEqual(old, new, kind)

    def test_reference_sha_is_frozen(self):
        self.assertEqual(len(runner.REFERENCE_SHA), 64)
        self.assertEqual(runner.REFERENCE_SHA, runner.REFERENCE_SHA.lower())

    def test_harness_class_sets_are_disjoint(self):
        target = set(runner.TARGET_CLASSES)
        shadowed = set(runner.SHADOWED_CLASSES)
        library = set(runner.LIBRARY_CLASSES)
        self.assertFalse(target & shadowed)
        self.assertFalse(target & library)
        self.assertFalse(shadowed & library)

    def test_structural_binding_accepts_only_the_planned_methods(self):
        reference = {OWNER: HEADER + method('a()V') + method('b()V')}
        candidate = {OWNER: HEADER + method('a()V').replace(
            'return-void', 'const/4 v0, 0\n    return-void') + method('b()V')}
        rows = runner.structural_binding(reference, candidate, {OWNER: {'a()V'}})
        self.assertEqual(rows['changedOwners'], [OWNER])
        self.assertEqual(rows['changedMethodCount'], 1)

    def test_structural_binding_refuses_an_undeclared_method_change(self):
        reference = {OWNER: HEADER + method('a()V') + method('b()V')}
        candidate = {OWNER: HEADER + method('a()V') + method('b()V').replace(
            'return-void', 'const/4 v0, 0\n    return-void')}
        with self.assertRaisesRegex(ValueError, 'Changed methods differ'):
            runner.structural_binding(reference, candidate, {OWNER: {'a()V'}})

    def test_structural_binding_refuses_a_class_set_change(self):
        reference = {OWNER: HEADER + method('a()V')}
        candidate = {OWNER: HEADER + method('a()V'), 'com/example/Extra': HEADER}
        with self.assertRaisesRegex(ValueError, 'class set differs'):
            runner.structural_binding(reference, candidate, {OWNER: {'a()V'}})


if __name__ == '__main__':
    unittest.main()

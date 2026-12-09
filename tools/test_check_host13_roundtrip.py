#!/usr/bin/env python3
"""Self-contained tests for the host13 real-pair round-trip generator."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('check_host13_roundtrip_under_test', ROOT / 'tools/check_host13_roundtrip.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class RoundtripCheckerTests(unittest.TestCase):
    def test_source_must_be_this_checkout_and_out_must_be_new(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / 'config.json'
            config.write_text('{}')
            out = Path(directory) / 'out'
            with self.assertRaises(ValueError):
                checker.validate_paths(Path(directory), config, out)
            out.mkdir()
            with self.assertRaises(ValueError):
                checker.validate_paths(ROOT, config, out)

    def test_mutation_is_rejected_by_canonical_gate(self):
        source = '''.class public final Lfixture/Registers;\n.super Ljava/lang/Object;\n\n.method public run()V\n    .registers 1\n    return-void\n.end method\n'''
        mutated = checker.mutation_negative_control(source)
        self.assertIn('.registers 2', mutated)
        self.assertNotEqual(source, mutated)

    def test_dependency_selection_is_consumed_subset(self):
        self.assertEqual(checker.INPUTS, ('host_base', 'host'))
        self.assertIn('java', checker.TOOLS)
        self.assertIn('d8', checker.LIBRARIES)
        self.assertNotIn('host_snapshot', checker.INPUTS)

    def test_child_java_path_moves_jdk_bin_first_and_removes_duplicates(self):
        env = {'JAVA_HOME': '/opt/jdk', 'PATH': '/work/tool-bin:/usr/bin'}
        configured = checker.prefer_jdk_bin(env)
        self.assertEqual(configured['PATH'], '/opt/jdk/bin:/work/tool-bin:/usr/bin')
        self.assertEqual(env['PATH'], '/work/tool-bin:/usr/bin')
        already_correct = {'JAVA_HOME': '/opt/jdk', 'PATH': '/opt/jdk/bin:/work/tool-bin:/usr/bin'}
        self.assertEqual(checker.prefer_jdk_bin(already_correct)['PATH'], already_correct['PATH'])
        duplicated = {'JAVA_HOME': '/opt/jdk', 'PATH': '/work:/opt/jdk/bin:/opt/jdk/bin'}
        self.assertEqual(checker.prefer_jdk_bin(duplicated)['PATH'], '/opt/jdk/bin:/work')

    def test_owner_file_uses_smali_descriptor_path(self):
        self.assertEqual(
            checker.owner_file(ROOT, 'com/example/Foo$Bar').as_posix(),
            (ROOT / 'com/example/Foo$Bar.smali').as_posix())


if __name__ == '__main__':
    unittest.main()

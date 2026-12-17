#!/usr/bin/env python3
"""Focused build.20 phase B splice tests; real DEX replay uses the host checker."""
import unittest

import b_core20 as phase_b


HEADER = ('.class Lcom/example/Owner;\n.super Ljava/lang/Object;\n'
          '.field public static final A:I\n'
          '.field public this$0:Lcom/example/Owner;\n')


def method(name, value, declaration='public static'):
    return ('.method ' + declaration + ' ' + name + '()I\n'
            '    .registers 1\n'
            '    const/4 v0, ' + str(value) + '\n'
            '    return v0\n.end method\n')


class PhaseBStageTests(unittest.TestCase):
    OWNER = 'com/example/Owner.smali'

    def setUp(self):
        self.spec = {'owners': {self.OWNER: {'target()I'}}, 'sources': {self.OWNER: 'core-src/java/x.java'},
                     'compileExtra': (), 'model': ()}
        self.saved = phase_b.BATCHES.get('B1a')
        phase_b.BATCHES['B1a'] = self.spec

    def tearDown(self):
        if self.saved is None:
            phase_b.BATCHES.pop('B1a', None)
        else:
            phase_b.BATCHES['B1a'] = self.saved

    def stage(self, reference, compiled, other=None):
        tree = {self.OWNER: reference}
        if other is not None:
            tree.update(other)
        return phase_b.stage_batch(tree, {self.OWNER: compiled}, 'B1a')

    def test_splice_replaces_only_target_body_and_keeps_shell(self):
        reference = HEADER + method('target', 1) + method('other', 2)
        compiled = HEADER + method('target', 5) + method('other', 2)
        staged, rows = self.stage(reference, compiled)
        self.assertEqual(staged[self.OWNER], HEADER + method('target', 5) + method('other', 2))
        self.assertEqual(rows['migratedMethodsByOwner']['Lcom/example/Owner;'], ['target()I'])
        self.assertEqual(rows['preservedMethodCount'], 1)

    def test_compiled_extra_method_fails_closed(self):
        reference = HEADER + method('target', 1)
        compiled = HEADER + method('target', 5) + method('extra', 3)
        with self.assertRaisesRegex(ValueError, 'absent from the reference class'):
            self.stage(reference, compiled)

    def test_target_declaration_change_fails_closed(self):
        reference = HEADER + method('target', 1)
        compiled = HEADER + method('target', 5, declaration='public final')
        with self.assertRaisesRegex(ValueError, 'declaration differs'):
            self.stage(reference, compiled)

    def test_field_order_change_fails_closed(self):
        reference = HEADER + method('target', 1)
        compiled = ('.class Lcom/example/Owner;\n.super Ljava/lang/Object;\n'
                    '.field public this$0:Lcom/example/Owner;\n'
                    '.field public static final A:I\n' + method('target', 5))
        with self.assertRaisesRegex(ValueError, 'field order differs'):
            self.stage(reference, compiled)

    def test_compiled_owner_set_mismatch_is_rejected(self):
        reference = HEADER + method('target', 1)
        compiled = HEADER + method('target', 5)
        with self.assertRaisesRegex(ValueError, 'owner set differs'):
            phase_b.stage_batch({self.OWNER: reference, 'com/example/Other.smali': HEADER},
                                {self.OWNER: compiled, 'com/example/Other.smali': HEADER}, 'B1a')


class PhaseBBatchTests(unittest.TestCase):
    def test_batch_order_is_a_prefix_of_known_batches(self):
        self.assertTrue(phase_b.BATCH_ORDER)
        for batch in phase_b.BATCH_ORDER:
            with self.subTest(batch=batch):
                spec = phase_b.BATCHES[batch]
                self.assertTrue(set(spec['owners']) <= set(spec['sources']))
                self.assertTrue(set(spec['sources']) <= set(spec['owners']))

    def test_unknown_batch_and_order_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unknown phase B batch'):
            phase_b.apply(None, '/tmp', {}, ['B9z'])
        if len(phase_b.BATCH_ORDER) > 1:
            with self.assertRaisesRegex(ValueError, 'must follow order'):
                phase_b.apply(None, '/tmp', {}, list(reversed(phase_b.BATCH_ORDER)))


if __name__ == '__main__':
    unittest.main()

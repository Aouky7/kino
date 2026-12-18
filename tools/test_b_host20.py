#!/usr/bin/env python3
"""Focused build.20 phase B host splice tests; real DEX replay uses host_apiconfig_check."""
import unittest

import b_host20 as phase_b


HEADER = ('.class public Lcom/example/Owner;\n.super Ljava/lang/Object;\n'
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
        self.spec = {'owners': {self.OWNER: {'target()I'}}, 'sources': {self.OWNER: 'host-src/java/x.java'},
                     'stubs': (), 'extra': ()}
        self.saved = phase_b.BATCHES.get('B4')
        phase_b.BATCHES['B4'] = self.spec

    def tearDown(self):
        if self.saved is None:
            phase_b.BATCHES.pop('B4', None)
        else:
            phase_b.BATCHES['B4'] = self.saved

    def stage(self, reference, compiled, other=None):
        tree = {self.OWNER: reference}
        if other is not None:
            tree.update(other)
        return phase_b.stage_batch(tree, {self.OWNER: compiled}, 'B4')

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
        compiled = ('.class public Lcom/example/Owner;\n.super Ljava/lang/Object;\n'
                    '.field public this$0:Lcom/example/Owner;\n'
                    '.field public static final A:I\n' + method('target', 5))
        with self.assertRaisesRegex(ValueError, 'field order differs'):
            self.stage(reference, compiled)

    def test_compiled_owner_set_mismatch_is_rejected(self):
        reference = HEADER + method('target', 1)
        compiled = HEADER + method('target', 5)
        with self.assertRaisesRegex(ValueError, 'owner set differs'):
            phase_b.stage_batch({self.OWNER: reference, 'com/example/Other.smali': HEADER},
                                {self.OWNER: compiled, 'com/example/Other.smali': HEADER}, 'B4')

    def test_class_shell_change_fails_closed(self):
        reference = HEADER + method('target', 1)
        compiled = ('.class public final Lcom/example/Owner;\n.super Ljava/lang/Object;\n'
                    '.field public static final A:I\n'
                    '.field public this$0:Lcom/example/Owner;\n' + method('target', 5))
        with self.assertRaisesRegex(ValueError, 'class shell differs'):
            self.stage(reference, compiled)


class PhaseBBatchTests(unittest.TestCase):
    def test_batch_order_is_a_prefix_of_known_batches(self):
        self.assertTrue(phase_b.BATCH_ORDER)
        for batch in phase_b.BATCH_ORDER:
            with self.subTest(batch=batch):
                spec = phase_b.BATCHES[batch]
                self.assertTrue(set(spec['owners']) <= set(spec['sources']))
                self.assertTrue(set(spec['sources']) <= set(spec['owners']))

    def test_batches_take_the_planned_api_config_methods(self):
        self.assertEqual(phase_b.BATCH_ORDER, ('B4', 'B5a', 'B5b'))
        owner = 'com/github/tvbox/osc/api/ApiConfig.smali'
        for batch, count in (('B4', 16), ('B5a', 13), ('B5b', 2)):
            with self.subTest(batch=batch):
                self.assertEqual(set(phase_b.BATCHES[batch]['owners']), {owner})
                self.assertEqual(len(phase_b.BATCHES[batch]['owners'][owner]), count)

    def test_host_batches_do_not_share_methods(self):
        owner = 'com/github/tvbox/osc/api/ApiConfig.smali'
        seen = set()
        for batch in phase_b.BATCH_ORDER:
            methods = set(phase_b.BATCHES[batch]['owners'][owner])
            with self.subTest(batch=batch):
                self.assertFalse(methods & seen, batch)
            seen |= methods

    def test_every_batch_stub_exists(self):
        for batch in phase_b.BATCH_ORDER:
            for name in phase_b.BATCHES[batch]['stubs']:
                with self.subTest(batch=batch, stub=name):
                    self.assertTrue((phase_b.SRC_ROOT / name).is_file(), name)

    def test_unknown_batch_and_order_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unknown host batch'):
            phase_b.apply(None, '/tmp', {}, ['B9z'])
        if len(phase_b.BATCH_ORDER) > 1:
            with self.assertRaisesRegex(ValueError, 'must follow order'):
                phase_b.apply(None, '/tmp', {}, list(reversed(phase_b.BATCH_ORDER)))

    def test_empty_batch_selection_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'At least one host batch'):
            phase_b.apply(None, '/tmp', {}, [])


if __name__ == '__main__':
    unittest.main()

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
        self.assertEqual(phase_b.BATCH_ORDER, ('B4', 'B5a', 'B5b', 'B5c1', 'B5c2', 'B5d', 'B5e', 'B5f', 'B6a', 'B6b'))
        owner = 'com/github/tvbox/osc/api/ApiConfig.smali'
        for batch, count in (('B4', 16), ('B5a', 13), ('B5b', 2), ('B5c1', 5), ('B5c2', 12), ('B5d', 31), ('B5e', 8), ('B5f', 3), ('B6a', 6), ('B6b', 2)):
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


class PhaseBFidelityTests(unittest.TestCase):
    """The splice must refuse the class-set and call-graph drift that still assembles."""

    OWNER = 'com/example/Owner.smali'

    def setUp(self):
        self.spec = {'owners': {self.OWNER: {'target()I'}},
                     'sources': {self.OWNER: 'host-src/java/x.java'},
                     'stubs': (), 'extra': ()}
        self.saved = phase_b.BATCHES.get('B4')
        phase_b.BATCHES['B4'] = self.spec

    def tearDown(self):
        if self.saved is None:
            phase_b.BATCHES.pop('B4', None)
        else:
            phase_b.BATCHES['B4'] = self.saved

    def test_static_kind_drift_fails_closed(self):
        reference = HEADER + method('target', 1) + method('other', 2)
        compiled = HEADER + method('target', 5) + method('other', 2, declaration='public')
        with self.assertRaisesRegex(ValueError, 'wrong static kind'):
            phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')

    def calls(self, *names):
        body = ''.join('    invoke-static {v0}, Lcom/example/Calls;->' + name + '()I\n'
                       '    move-result v0\n' for name in names)
        return ('.method public static target()I\n    .registers 2\n' + body
                + '    return v0\n.end method\n')

    def test_call_operation_drift_fails_closed(self):
        reference = HEADER + self.calls('alpha', 'beta')
        compiled = HEADER + self.calls('alpha', 'gamma')
        with self.assertRaisesRegex(ValueError, 'call graph differs'):
            phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')

    def test_call_order_drift_is_recorded_not_refused(self):
        reference = HEADER + self.calls('alpha', 'beta')
        compiled = HEADER + self.calls('beta', 'alpha')
        staged, rows = phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')
        record = rows['callSequences']['Lcom/example/Owner;']['target()I']
        self.assertTrue(record['operationsMatched'])
        self.assertTrue(record['orderShiftRecorded'])
        self.assertGreater(record['orderDifferences'], 0)

    def test_dropped_call_fails_closed(self):
        reference = HEADER + self.calls('alpha', 'beta')
        compiled = HEADER + self.calls('alpha')
        with self.assertRaisesRegex(ValueError, 'call graph differs'):
            phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')

    def test_alias_lets_a_named_replacement_stand_in_for_an_anonymous_class(self):
        def calls(owner):
            return ('.method public static target()I\n'
                    '    .registers 2\n'
                    '    invoke-static {v0}, Lcom/example/Calls;->alpha()I\n'
                    '    move-result v0\n'
                    '    invoke-static {p0}, Lcom/example/' + owner + ';->complete(Z)V\n'
                    '    return v0\n.end method\n')

        self.spec['aliases'] = {'com/example/Calls$1': 'com/example/Calls$Bridge'}
        reference = HEADER + calls('Calls$1')
        compiled = HEADER + calls('Calls$Bridge')
        staged, rows = phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')
        self.assertIn('target()I', rows['callSequences']['Lcom/example/Owner;'])

    def test_added_class_is_staged_and_retired_class_is_dropped(self):
        self.spec['added'] = ('Owner$Bridge',)
        self.spec['retired'] = ('Owner$1',)
        reference = HEADER + method('target', 1)
        retired = '.class public Lcom/example/Owner$1;\n.super Ljava/lang/Object;\n'
        tree = {self.OWNER: reference, 'com/example/Owner$1.smali': retired}
        added = '.class public Lcom/example/Owner$Bridge;\n.super Ljava/lang/Object;\n'
        compiled = {self.OWNER: HEADER + method('target', 5),
                    'com/example/Owner$Bridge.smali': added}
        staged, rows = phase_b.stage_batch(tree, compiled, 'B4',
                                           (), ('Lcom/example/Owner$Bridge;',))
        self.assertNotIn('com/example/Owner$1.smali', staged)
        self.assertEqual(staged['com/example/Owner$Bridge.smali'], added)
        self.assertEqual(rows['addedClasses'], ['Lcom/example/Owner$Bridge;'])
        self.assertEqual(rows['retiredClasses'], ['Lcom/example/Owner$1;'])

    def test_undeclared_new_class_fails_closed(self):
        reference = HEADER + method('target', 1)
        compiled = {self.OWNER: HEADER + method('target', 5),
                    'com/example/Owner$Bridge.smali': '.class public Lcom/example/Owner$Bridge;\n'}
        with self.assertRaisesRegex(ValueError, 'owner set differs'):
            phase_b.stage_batch({self.OWNER: reference}, compiled, 'B4')

    def test_throws_metadata_the_reference_lacks_is_dropped(self):
        reference = HEADER + method('target', 1)
        compiled = (HEADER + '.method public static target()I\n'
                    '    .registers 1\n'
                    '    .annotation system Ldalvik/annotation/Throws;\n'
                    '        value = {\n            Ljava/io/IOException;\n        }\n'
                    '    .end annotation\n'
                    '    const/4 v0, 5\n'
                    '    return v0\n.end method\n')
        staged, rows = phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')
        self.assertNotIn('annotation', staged[self.OWNER])
        self.assertIn('target()I', rows['droppedCompiledMetadata']['Lcom/example/Owner;->target()I']
                      if 'Lcom/example/Owner;->target()I' in rows['droppedCompiledMetadata'] else
                      ''.join(rows['droppedCompiledMetadata']))


class PhaseBLiteralTests(unittest.TestCase):
    OWNER = 'com/example/Owner.smali'

    def setUp(self):
        self.spec = {'owners': {self.OWNER: {'target()I'}},
                     'sources': {self.OWNER: 'host-src/java/x.java'},
                     'stubs': (), 'extra': ()}
        self.saved = phase_b.BATCHES.get('B4')
        phase_b.BATCHES['B4'] = self.spec

    def tearDown(self):
        if self.saved is None:
            phase_b.BATCHES.pop('B4', None)
        else:
            phase_b.BATCHES['B4'] = self.saved

    @staticmethod
    def with_literal(value):
        return (HEADER + '.method public static target()I\n'
                '    .registers 2\n'
                '    const-string v0, "' + value + '"\n'
                '    invoke-static {v0}, Lcom/example/LOG;->i(Ljava/lang/String;)V\n'
                '    return v0\n.end method\n')

    def test_same_literals_pass_and_are_reported(self):
        reference = self.with_literal('echo-load jar refresh:')
        staged, rows = phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: reference}, 'B4')
        self.assertEqual(rows['stringLiterals']['Lcom/example/Owner;']['target()I']['literalsCompared'], 1)

    def test_changed_literal_fails_closed(self):
        reference = self.with_literal('echo-load jar refresh:')
        compiled = self.with_literal('echo-load jar refreshX:')
        with self.assertRaisesRegex(ValueError, 'string literals differ'):
            phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')

    def test_missing_literal_fails_closed(self):
        reference = self.with_literal('echo-load jar start:')
        compiled = (HEADER + '.method public static target()I\n'
                    '    .registers 1\n'
                    '    const/4 v0, 0\n'
                    '    return v0\n.end method\n')
        with self.assertRaisesRegex(ValueError, 'string literals differ'):
            phase_b.stage_batch({self.OWNER: reference}, {self.OWNER: compiled}, 'B4')

"""Fail-closed expectations and origin controls for the Build.20 manager adapter."""
import copy
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock
import zipfile

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'host/tests')]
from build20 import manager


class Manager20Controls(unittest.TestCase):
    def test_independent_expectations_reject_both_sides_equally_wrong(self):
        rows = [dict(name='case', actual={'loading': False}, expected={'loading': True})]
        for side in ('reference', 'candidate'):
            bad, count = manager.verify_cases(rows, side)
            self.assertEqual(count, 1)
            self.assertEqual(bad[0]['side'], side)

    def test_expectations_reject_missing_extra_empty_and_duplicate(self):
        good = dict(name='case', actual={'loading': True}, expected={'loading': True})
        self.assertEqual(manager.verify_cases([good], 'candidate'), ([], 1))
        for rows in ([], [good, good], [dict(good, expected={})],
                     [dict(good, actual={})], [dict(good, actual={'loading': True, 'extra': 1})]):
            with self.assertRaises(ValueError):
                manager.verify_cases(rows, 'candidate')

    def test_target_and_helper_shadows_in_jar_or_directory_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            name = manager.CANDIDATE_TARGETS[-2]
            target = root / (name + '.class')
            target.parent.mkdir(parents=True)
            target.write_bytes(b'compile-only-shadow')
            with self.assertRaisesRegex(ValueError, 'shadows actual DEX'):
                manager.reject_shadows([root], [name])
            jar = root / 'shadow.jar'
            with zipfile.ZipFile(jar, 'w') as archive:
                archive.writestr(name + '.class', b'not-needed-for-inventory-control')
            with self.assertRaisesRegex(ValueError, 'shadows actual DEX'):
                manager.reject_shadows([jar], [name])

    def test_origin_maps_are_exact_not_a_trusted_boolean(self):
        target, common, kotlin, coroutines = map(Path, ('/tmp/t.jar', '/tmp/c.jar', '/tmp/k.jar', '/tmp/co.jar'))
        value = dict(targetOriginsVerified=True, origins={'a.Target': str(target)}, commonOrigins={'a.Model': str(common)},
                     libraryOrigins={'kotlin.Unit': str(kotlin), 'kotlin.coroutines.jvm.internal.SuspendLambda': str(kotlin),
                                     'kotlinx.coroutines.Dispatchers': str(coroutines), 'kotlinx.coroutines.flow.MutableStateFlow': str(coroutines),
                                     'kotlinx.coroutines.CancellableContinuationImpl': str(coroutines)})
        manager.verify_origins(value, ['a/Target'], ['a/Model'], target, common, kotlin, coroutines)
        for key in ('origins', 'commonOrigins', 'libraryOrigins'):
            bad = copy.deepcopy(value)
            bad[key][next(iter(bad[key]))] = '/tmp/shadow.jar'
            with self.assertRaisesRegex(ValueError, '(?i)origin'):
                manager.verify_origins(bad, ['a/Target'], ['a/Model'], target, common, kotlin, coroutines)
        bad = copy.deepcopy(value)
        bad['origins'] = {}
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            manager.verify_origins(bad, ['a/Target'], ['a/Model'], target, common, kotlin, coroutines)

    def test_missing_and_duplicate_actual_class_definitions_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaisesRegex(ValueError, 'missing manager classes'):
                manager.select(Mock(), root / 'one.dex', root / 'two.dex', ['a/Target'], root / 'missing', 'missing')
            def disassemble(dex, owners, tree, label):
                source = tree / 'a/Target.smali'
                source.parent.mkdir(parents=True)
                source.write_text('.class La/Target;')
            runner = Mock()
            runner.disassemble.side_effect = disassemble
            with self.assertRaisesRegex(ValueError, 'duplicate manager definition'):
                manager.select(runner, root / 'one.dex', root / 'two.dex', ['a/Target'], root / 'duplicate', 'duplicate')

    def test_full_scenario_inventory_cannot_be_filtered_or_reordered(self):
        self.assertEqual(len(manager.scenario_names(manager.HERE / 'ManagerHarness20.java')), 61)
        self.assertEqual(len(manager.scenario_names(manager.HERE.parent / 'jvm/ManagerHarness.java')), 53)
        rows = [dict(name=n, actual={'ok': True}, expected={'ok': True}) for n in ('first', 'last')]
        self.assertEqual(manager.verify_cases(rows, 'candidate', ['first', 'last']), ([], 2))
        for bad in (rows[:1], list(reversed(rows))):
            with self.assertRaisesRegex(ValueError, 'inventory differs'):
                manager.verify_cases(bad, 'candidate', ['first', 'last'])

    def test_candidate_operation_guard_rejects_legacy_late_progress_observation(self):
        expected = {'active-progress': [5, 20], 'idle-progress': None, 'idle-state-identity': True}
        row = dict(name='progress-operation-guard', actual=dict(expected), expected=expected)
        self.assertEqual(manager.verify_cases([row], 'candidate'), ([], 3))
        row['actual']['idle-progress'] = [9, None]
        bad, assertions = manager.verify_cases([row], 'candidate')
        self.assertEqual(assertions, 3)
        self.assertEqual([v['field'] for v in bad], ['idle-progress'])

    def test_metadata_adapter_changes_only_three_exact_innerclass_flag_bytes(self):
        owner = manager.PREFIX + 'PluginManagerViewModel$installAll$2$WhenMappings'
        containers = (owner, manager.PREFIX + 'PluginManagerViewModel$installAll$2',
                      manager.PREFIX + 'PluginManagerViewModel')
        def classfile(container, inner=owner, flags=0x1419):
            def text(value):
                data = value.encode()
                return b'\x01' + struct.pack('>H', len(data)) + data
            pool = (text(container), b'\x07\x00\x01', text('java/lang/Object'), b'\x07\x00\x03',
                    text('InnerClasses'), text(inner), b'\x07\x00\x06', text('WhenMappings'))
            body = struct.pack('>8H', 0x31, 2, 4, 0, 0, 0, 1, 5)
            attribute = struct.pack('>I5H', 10, 1, 7, 2, 8, flags)
            return b'\xca\xfe\xba\xbe' + struct.pack('>3H', 0, 49, 9) + b''.join(pool) + body + attribute
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, target = root / 'raw.jar', root / 'legal.jar'
            with zipfile.ZipFile(source, 'w') as archive:
                for name in containers:
                    archive.writestr(name + '.class', classfile(name))
                archive.writestr('untouched.class', classfile('untouched', flags=0x1409))
            result = manager.adapt_metadata(source, target)
            self.assertEqual(len(result['changes']), 3)
            self.assertTrue(result['memberDeclarationsAndCodeBytesUnchanged'])
            self.assertFalse(result['candidateDexChanged'])
            for index, (inner, flags) in enumerate((('a/Wrong', 0x1419), (owner, 0x1411))):
                wrong = root / ('wrong-' + str(index) + '.jar')
                with zipfile.ZipFile(wrong, 'w') as archive:
                    for name in containers:
                        archive.writestr(name + '.class', classfile(name, inner, flags))
                with self.assertRaises((AssertionError, ValueError)):
                    manager.adapt_metadata(wrong, root / ('bad-' + str(index) + '.jar'))


if __name__ == '__main__':
    unittest.main()

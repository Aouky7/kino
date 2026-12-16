#!/usr/bin/env python3
"""Small negative controls for exact two-part identity and complete-class selection."""
import copy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'host/tests'), str(ROOT / 'tools')]
from build20 import partitioned as adapter
from compatibility_check import Runner, sha


def smali(owner):
    return ('.class public final L' + owner + ';\n.super Ljava/lang/Object;\n'
            '.field private value:I\n.method public constructor <init>()V\n'
            '    .registers 1\n    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n'
            '    return-void\n.end method\n')


class Partitioned20Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='rev-kore-partitioned20-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inputs, self.host = {}, dict(status='PASS', versionCode=1006001,
            applicationId='com.koreplay.ownapp', signerSha256=adapter.SIGNER, dex={})
        for member, split in adapter.MEMBERS.items():
            path = self.root / member
            path.write_bytes((member + '-actual-input').encode())
            self.inputs['candidate' + split] = path
            self.host['dex'][member] = dict(sha256=sha(path))
        self.parts = adapter.candidate_parts(self.inputs, self.host)
        self.owners = adapter.TARGETS['runtime']
        self.expected = dict(zip(self.owners, ('classes2.dex', 'classes.dex')))

    def selected(self, mapping):
        trees = {}
        for member, owners in mapping.items():
            tree = self.root / ('selected-' + member)
            tree.mkdir(parents=True)
            for owner in owners:
                path = tree / (owner + '.smali')
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(smali(owner))
            trees[member] = tree
        return trees

    def test_pair_binds_both_real_files_and_report(self):
        self.assertEqual(self.parts['classes2.dex']['sha256'], sha(self.inputs['candidateSecondary']))
        for member, split in adapter.MEMBERS.items():
            with self.subTest(member=member):
                wrong = copy.deepcopy(self.host)
                wrong['dex'][member]['sha256'] = '0' * 64
                with self.assertRaisesRegex(ValueError, 'does not bind'):
                    adapter.candidate_parts(self.inputs, wrong)
                path = self.inputs['candidate' + split]
                before = path.read_bytes()
                path.write_bytes(before + b'changed')
                with self.assertRaisesRegex(ValueError, 'does not bind'):
                    adapter.candidate_parts(self.inputs, self.host)
                path.write_bytes(before)
        for key, value in (('status', 'FAIL'), ('versionCode', 10010), ('signerSha256', '0' * 64)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'Wrong build.20'):
                adapter.candidate_parts(self.inputs, dict(self.host, **{key: value}))

    def test_complete_class_copy_retains_all_bytes_fields_and_methods(self):
        trees = self.selected({'classes.dex': [self.owners[1]], 'classes2.dex': [self.owners[0]]})
        output = self.root / 'combined'
        rows = adapter.copy_selection(trees, output, self.expected, self.parts)
        self.assertEqual(set(rows), set(self.owners))
        for owner, row in rows.items():
            self.assertEqual((output / (owner + '.smali')).read_text(), smali(owner))
            self.assertEqual(row['sourceSmaliSha256'], row['copiedSmaliSha256'])
            self.assertEqual(row['inputDexSha256'], self.parts[self.expected[owner]]['sha256'])
            self.assertEqual(row['methodCount'], 1)

    def test_missing_target_is_rejected_before_copy(self):
        trees = self.selected({'classes.dex': [self.owners[1]], 'classes2.dex': []})
        with self.assertRaisesRegex(ValueError, 'Missing complete'):
            adapter.copy_selection(trees, self.root / 'combined', self.expected, self.parts)
        self.assertFalse((self.root / 'combined').exists())

    def test_wrong_partition_is_rejected_before_copy(self):
        trees = self.selected({'classes.dex': [self.owners[0]], 'classes2.dex': [self.owners[1]]})
        with self.assertRaisesRegex(ValueError, 'Wrong target DEX placement'):
            adapter.copy_selection(trees, self.root / 'combined', self.expected, self.parts)

    def test_duplicate_across_partitions_is_rejected(self):
        trees = self.selected({'classes2.dex': [self.owners[0]], 'classes.dex': list(self.owners)})
        with self.assertRaisesRegex(ValueError, 'Duplicate target'):
            adapter.copy_selection(trees, self.root / 'combined', self.expected, self.parts)

    def test_unexpected_class_and_forged_declaration_are_rejected(self):
        trees = self.selected({'classes.dex': [self.owners[1]], 'classes2.dex': [self.owners[0], 'other/Target']})
        with self.assertRaisesRegex(ValueError, 'Unexpected selected'):
            adapter.copy_selection(trees, self.root / 'combined', self.expected, self.parts)
        extra = trees['classes2.dex'] / 'other/Target.smali'
        extra.unlink()
        target = trees['classes2.dex'] / (self.owners[0] + '.smali')
        target.write_text(smali('forged/Owner'))
        with self.assertRaisesRegex(ValueError, 'declaration differs'):
            adapter.copy_selection(trees, self.root / 'combined', self.expected, self.parts)

    def test_changed_source_or_copied_smali_cannot_reach_conversion(self):
        trees = self.selected({'classes.dex': [self.owners[1]], 'classes2.dex': [self.owners[0]]})
        output = self.root / 'combined'
        rows = adapter.copy_selection(trees, output, self.expected, self.parts)
        for field in ('sourceSmaliPath', 'copiedSmaliPath'):
            path = Path(rows[self.owners[0]][field])
            before = path.read_bytes()
            path.write_bytes(before.replace(b'return-void', b'throw p0'))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Smali changed'):
                adapter.verify_selection(output, rows)
            path.write_bytes(before)

    def test_production_source_hash_is_mandatory_and_exact(self):
        relative = 'host/src/' + adapter.TARGETS['installer'][0] + '.java'
        path = self.root / relative
        path.parent.mkdir(parents=True)
        path.write_text('original source')
        with patch.object(adapter, 'ROOT', self.root):
            for source_hashes in ({}, {relative: '0' * 64}):
                with self.subTest(source_hashes=source_hashes), self.assertRaisesRegex(ValueError, 'source hash differs'):
                    adapter.source_snapshot('installer', dict(sourceSha256=source_hashes))

    def test_legacy_module_runner_override_is_local(self):
        first = adapter.load_legacy('runtime')
        second = adapter.load_legacy('runtime')
        first.Runner = object
        self.assertIs(second.Runner, Runner)
        self.assertIs(adapter.runtime_check.Runner, Runner)

    def test_independent_installer_expectations_reject_equal_wrong_observations(self):
        fixtures = [dict(name='signature-rejection', expected=dict(accepted=False, exception='Rejected'))]
        valid = [dict(name='signature-rejection', accepted=False, exception='Rejected')]
        self.assertEqual(adapter.verify_expectations('installer', valid, valid, fixtures), 4)
        wrong = [dict(name='signature-rejection', accepted=True, exception='Rejected')]
        for before, after in ((wrong, wrong), (valid, wrong), (wrong, valid)):
            with self.subTest(before=before, after=after), self.assertRaisesRegex(ValueError, 'independent expectation failed'):
                adapter.verify_expectations('installer', before, after, fixtures)

    def test_runtime_expected_metadata_and_complete_fields_are_independent(self):
        valid = [dict(name='require-cache', expected=dict(required=['ui']), actual=dict(required=['ui']))]
        self.assertEqual(adapter.verify_expectations('runtime', valid, valid), 2)
        wrong = copy.deepcopy(valid)
        wrong[0]['actual']['required'] = []
        with self.assertRaisesRegex(ValueError, 'independent expectation failed'):
            adapter.verify_expectations('runtime', wrong, wrong)
        wrong[0]['expected']['required'] = []
        with self.assertRaisesRegex(ValueError, 'emitted expectations differ'):
            adapter.verify_expectations('runtime', valid, wrong)
        wrong = copy.deepcopy(valid)
        wrong[0]['actual'].clear()
        with self.assertRaisesRegex(ValueError, 'Incomplete runtime'):
            adapter.verify_expectations('runtime', valid, wrong)

    def test_missing_duplicate_and_reordered_cases_cannot_pass(self):
        valid = [dict(name=n, expected=dict(ok=True), actual=dict(ok=True)) for n in ('first', 'second')]
        for rows in (valid[:1], [valid[0], valid[0]], list(reversed(valid))):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                adapter.verify_expectations('runtime', valid, rows)

    def test_source_drift_is_persisted_even_when_legacy_main_fails(self):
        initial = dict(candidateDexParts=self.parts, referenceDexParts={}, sourceHashes={'frozen': 'before'},
                       inputsAndTools={}, buildReport={})
        changed = copy.deepcopy(initial)
        changed['sourceHashes']['frozen'] = 'after'
        with patch.object(adapter, 'run_state', side_effect=[initial, changed]), \
             patch.object(adapter, 'load_legacy', side_effect=RuntimeError('deliberate main setup failure')):
            result = adapter.run('runtime', {}, self.inputs, self.host, self.root / 'work', self.root / 'out')
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['candidateExpectationsMatch'])
        self.assertFalse(result['candidateExecution'])
        self.assertIn('state changed', result['error'])
        self.assertEqual(json.loads((self.root / 'out/runtime.json').read_text()), result)

    def test_adapter_routes_full_classes_and_uses_raw_observations_without_global_patch(self):
        self.inputs['referencePrimary'] = self.root / 'reference.dex'
        self.inputs['referencePrimary'].write_bytes(b'issued fixture')
        self.host['placement'] = {'L' + owner + ';': member for owner, member in self.expected.items()}
        issued = {'classes.dex': dict(path=str(self.inputs['referencePrimary']), sha256=sha(self.inputs['referencePrimary']))}
        initial = dict(candidateDexParts=self.parts, referenceDexParts=issued, sourceHashes={},
                       inputsAndTools={'pinned': 'fixture'}, buildReport={})
        calls = []
        module = SimpleNamespace(TARGETS=self.owners)
        test = self

        class FixtureRunner:
            def __init__(self, settings, work):
                self.commands = []

            def disassemble(self, dex, owners, output, label):
                calls.append((Path(dex), label))
                output.mkdir()
                wanted = set(owners) if Path(dex) == test.inputs['referencePrimary'] else {
                    owner for owner, member in test.expected.items() if test.parts[member]['path'] == str(dex)}
                for owner in wanted:
                    path = output / (owner + '.smali')
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(smali(owner))

            def convert(self, tree, destination, label):
                target = destination / 'actual.jar'
                with zipfile.ZipFile(target, 'w') as archive:
                    for path in tree.rglob('*.smali'):
                        archive.writestr(path.relative_to(tree).with_suffix('.class').as_posix(), b'test bytecode boundary')
                return target

        def fake_main(argv):
            args = dict(zip(argv[::2], argv[1::2]))
            work = Path(args['--work'])
            work.mkdir()
            runner = module.Runner({}, work)
            for side in ('reference', 'candidate'):
                destination = work / side
                destination.mkdir()
                runner.disassemble(test.inputs[side + 'Primary'], test.owners, destination / 'smali', side + '-select')
                jar = runner.convert(destination / 'smali', destination, side)
                runner.commands.append(dict(label=side + '-jvm', exitCode=0))
                value = dict(targetOriginsVerified=True,
                             origins={owner.replace('/', '.'): str(jar) for owner in test.owners},
                             cases=[dict(name='fixture-only', expected=dict(ok=True), actual=dict(ok=True))])
                (work / (side + '-results.json')).write_text(json.dumps(value))
            for name in ('common/actual.jar', 'kotlin-public.jar', 'json.jar'):
                path = work / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(path, 'w'):
                    pass
            (work / 'harness-classes').mkdir()
            raw = dict(status='PASS', inputsAndTools=initial['inputsAndTools'],
                       referenceDexSha256=adapter.REFERENCE['Primary'],
                       candidateDexSha256=test.parts['classes.dex']['sha256'],
                       caseCount=1, assertionCount=1, referenceExpectationsMatch=True,
                       differentialMatch=True, targetOriginsVerified=True, commands=runner.commands,
                       boundaries=['fixture-only boundary'])
            Path(args['--report']).write_text(json.dumps(raw))
            return 0

        module.Runner, module.main = FixtureRunner, fake_main
        work, out = self.root / 'work', self.root / 'out'
        with patch.object(adapter, 'run_state', return_value=initial), \
             patch.object(adapter, 'load_legacy', return_value=module), \
             patch.dict(adapter.CASE_COUNTS, runtime=1):
            result = adapter.run('runtime', {'inputs': {}, 'tools': {}, 'libraries': {'json': work / 'json.jar'},
                'archive': self.root, 'dex2jarLibraries': self.root}, self.inputs, self.host, work, out)
        self.assertEqual(result['status'], 'PASS', result.get('error'))
        self.assertEqual(result['candidateDexParts'], self.parts)
        self.assertEqual(result['candidateTargetPartitions'], self.expected)
        self.assertTrue(result['candidateExecution'])
        self.assertTrue(result['candidateExpectationsMatch'])
        self.assertTrue(result['fullClassSelectionVerified'])
        self.assertFalse(result['candidateDexPatched'])
        self.assertFalse(result['targetMethodsSliced'])
        self.assertEqual([path for path, label in calls if label.startswith('candidate-select')],
                         [self.inputs['candidatePrimary'], self.inputs['candidateSecondary']])
        self.assertIs(adapter.runtime_check.Runner, Runner)
        self.assertEqual(json.loads((out / 'runtime-partitioned-raw.json').read_text())['assertionCount'], 1)
        self.assertEqual(result['independentExpectationAssertionCount'], 2)


if __name__ == '__main__':
    unittest.main()

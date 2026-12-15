#!/usr/bin/env python3
"""Contract and oracle checks for core_vodinfo_check; real DEX replay is separate."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))
import core_vodinfo_check as core
import core_sourcebean_check as sourcebean


def observation(case):
    expected = core.expected_for(case)
    row = {'name': case['name']}
    row.update(expected)
    return row


def jar(path, owners):
    with zipfile.ZipFile(path, 'w') as archive:
        for owner in owners:
            archive.writestr(owner + '.class', b'fixture class')


def owner_smali():
    return ('.class public L' + core.OWNER + ';\n.super Ljava/lang/Object;\n'
            '.field public name:Ljava/lang/String;\n'
            '.method public final extractNumber(Ljava/lang/String;)I\n'
            '    .registers 2\n    const/4 p0, 0x0\n    return p0\n.end method\n'
            '.method public final isReverse(Ljava/util/List;)Z\n'
            '    .registers 2\n    const/4 p0, 0x0\n    return p0\n.end method\n'
            '.method public reverse()V\n    .registers 0\n    return-void\n.end method\n'
            '.method public setVideo(Lcom/github/tvbox/osc/bean/Movie$Video;)V\n'
            '    .registers 1\n    return-void\n.end method\n')


def mutable_smali():
    return ('.class public L' + core.OWNER + ';\n.super Ljava/lang/Object;\n'
            '.method public final extractNumber(Ljava/lang/String;)I\n'
            '    .registers 2\n    if-eqz p1, :cond_19\n'
            '    const/4 p0, 0x0\n    return p0\n.end method\n'
            '.method public final isReverse(Ljava/util/List;)Z\n'
            '    .registers 11\n    const/4 v2, 0x6\n    const/4 v8, 0x2\n'
            '    const/4 p0, 0x0\n    return p0\n.end method\n'
            '.method public reverse()V\n    .registers 4\n'
            '    invoke-static {v1}, Ljava/util/Collections;->reverse(Ljava/util/List;)V\n'
            '    return-void\n.end method\n'
            '.method public setVideo(Lcom/github/tvbox/osc/bean/Movie$Video;)V\n'
            '    .registers 9\n'
            '    iget v0, p1, Lcom/github/tvbox/osc/bean/Movie$Video;->year:I\n'
            '    const/4 v6, 0x5\n    if-lez v0, :cond_e0\n'
            '    return-void\n.end method\n')


class VodInfoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='rev-kore-vodinfo-unit-', dir='/tmp')
        self.root = Path(self.tmp.name)
        self.cases = core.fixtures()
        self.by_name = {case['name']: case for case in self.cases}

    def tearDown(self):
        self.tmp.cleanup()

    def test_fixture_inventory_negative_selection_and_method_coverage(self):
        self.assertEqual(len(self.cases), len(self.by_name))
        self.assertEqual(len(core.PROFILE_FIELDS), 14)
        self.assertEqual(len(core.SELECTED), 9)
        self.assertEqual(len(core.TARGET_CLASSES), 9)
        self.assertEqual(len(core.NEGATIVE_CASES), 7)
        self.assertEqual(len(core.NEGATIVES), len(core.NEGATIVE_CASES))
        covered = set()
        for kind, selected, old, new in core.NEGATIVE_CASES:
            self.assertTrue(selected, kind)
            self.assertTrue(set(selected) <= self.by_name.keys(), kind)
            self.assertTrue(old and new, kind)
            for name in selected:
                covered.add(self.by_name[name]['method'])
        self.assertEqual(covered, set(core.METHODS))
        self.assertTrue({'num-first-multidigit', 'num-overflow', 'num-null',
                         'rev-cap6-size7-desc2', 'rev-cap6-size8-ignores7th',
                         'rev-first-asc-wins', 'reverse-shared-list',
                         'reverse-null-value-partial', 'setvideo-full-14-fields-and-old-preserved',
                         'setvideo-null-urlbean-preserves-old', 'setvideo-5-flags-autosort',
                         'setvideo-6-flags-no-autosort', 'setvideo-duplicate-flags-reversed-once',
                         'setvideo-null-name-in-reverse-partial'} <= self.by_name.keys())

    def test_extract_number_oracle_first_ascii_overflow_and_null(self):
        values = {
            'num-first-multidigit': 12, 'num-first-alpha': 123, 'num-resolution': 1080,
            'num-leading-zero': 7, 'num-leading-minus': 5, 'num-max-int': 2147483647,
            'num-no-digit': 0, 'num-empty': 0, 'num-fullwidth': 0}
        for name, expected in values.items():
            row = core.expected_for(self.by_name[name])
            self.assertEqual(row['result'], expected, name)
            self.assertIsNone(row['exception'])
            self.assertIsNone(row['state'])
        for name, error in (('num-overflow', 'java.lang.NumberFormatException'),
                            ('num-huge-overflow', 'java.lang.NumberFormatException'),
                            ('num-null', 'java.lang.NullPointerException')):
            row = core.expected_for(self.by_name[name])
            self.assertEqual(row['exception'], error)
            self.assertIsNone(row['result'])

    def test_is_reverse_oracle_two_reaches_cap_and_exceptions(self):
        expected = {
            'rev-empty': False, 'rev-single': False, 'rev-two-desc': False,
            'rev-asc2': False, 'rev-desc2': True, 'rev-mixed-once': False,
            'rev-equal-gap-desc2': True, 'rev-first-asc-wins': False,
            'rev-first-desc-wins': True, 'rev-interleaved-desc-wins': True,
            'rev-cap6-size7-desc2': True, 'rev-cap6-size8-ignores7th': False,
            'rev-nonnumeric-equal': False}
        for name, wanted in expected.items():
            row = core.expected_for(self.by_name[name])
            self.assertEqual(row['result'], wanted, name)
            self.assertIsNone(row['exception'])
        for name, error in (
                ('rev-null-list', 'java.lang.NullPointerException'),
                ('rev-null-element', 'java.lang.NullPointerException'),
                ('rev-null-name', 'java.lang.NullPointerException'),
                ('rev-overflow-name', 'java.lang.NumberFormatException')):
            row = core.expected_for(self.by_name[name])
            self.assertEqual(row['exception'], error)
            self.assertIsNone(row['result'])

    def test_reverse_oracle_shared_list_null_map_and_partial_write(self):
        multi = core.expected_for(self.by_name['reverse-multi-keys'])['state']
        self.assertEqual(multi['fields']['playNote'], '')
        self.assertEqual(multi['fields']['playerCfg'], '')
        self.assertEqual(multi['fields']['watchedEpisodeName'], '')
        self.assertEqual(multi['fields']['watchedEpisodeIndex'], -1)
        self.assertEqual([row['key'] for row in multi['seriesMap']], ['a', 'b'])
        self.assertEqual([item['name'] for item in multi['seriesMap'][0]['items']], ['3', '2', '1'])
        self.assertEqual([item['name'] for item in multi['seriesMap'][1]['items']], ['5', '4'])
        self.assertEqual(multi['sharedGroups'], [])
        shared = core.expected_for(self.by_name['reverse-shared-list'])['state']
        self.assertEqual([row['key'] for row in shared['seriesMap']], ['a', 'b'])
        for row in shared['seriesMap']:
            self.assertEqual([item['name'] for item in row['items']], ['1', '2', '3'])
        self.assertEqual(shared['sharedGroups'], [['a', 'b']])
        null_map = core.expected_for(self.by_name['reverse-null-map'])
        self.assertEqual(null_map['exception'], 'java.lang.NullPointerException')
        self.assertIsNone(null_map['state']['seriesMap'])
        self.assertEqual(null_map['state']['fields']['playFlag'], 'keep')
        partial = core.expected_for(self.by_name['reverse-null-value-partial'])
        self.assertEqual(partial['exception'], 'java.lang.NullPointerException')
        rows = partial['state']['seriesMap']
        self.assertEqual([row['key'] for row in rows], ['first', 'bad', 'last'])
        self.assertEqual([item['name'] for item in rows[0]['items']], ['2', '1'])
        self.assertIsNone(rows[1]['items'])
        self.assertEqual([item['name'] for item in rows[2]['items']], ['3', '4'])
        self.assertEqual(partial['state']['sharedGroups'], [])

    def test_setvideo_oracle_14_fields_preserves_old_and_clears_rules(self):
        old = core.old_initial()
        full = core.expected_for(self.by_name['setvideo-full-14-fields-and-old-preserved'])
        self.assertIsNone(full['exception'])
        fields = full['state']['fields']
        for key, wanted in core.profile('V').items():
            self.assertEqual(fields[key], wanted, key)
        for key in ('dt', 'playFlag', 'playIndex', 'playNote', 'playPosition', 'playerCfg',
                    'reverseSort', 'sourceKey', 'watchedEpisodeCount', 'watchedEpisodeIndex',
                    'watchedEpisodeName'):
            self.assertEqual(fields[key], old[key], key)
        self.assertEqual(full['state']['seriesFlags'], [{'name': '线路A', 'selected': False}])
        self.assertEqual([row['key'] for row in full['state']['seriesMap']], ['线路A'])
        self.assertEqual([item['name'] for item in full['state']['seriesMap'][0]['items']],
                         ['第1集', '第2集'])
        self.assertEqual(full['state']['sharedGroups'], [])
        for name, prefix in (('setvideo-null-urlbean-preserves-old', 'N'),
                             ('setvideo-null-infolist-preserves-old', 'L'),
                             ('setvideo-empty-infolist-preserves-old', 'E')):
            state = core.expected_for(self.by_name[name])['state']
            self.assertEqual(state['fields']['name'], prefix + 'Name', name)
            self.assertEqual(state['fields']['sourceKey'], 'oldSourceKey', name)
            self.assertEqual(state['seriesFlags'], old['seriesFlags'], name)
            self.assertEqual(state['seriesMap'][0]['key'], 'old-line', name)
            self.assertEqual([item['name'] for item in state['seriesMap'][0]['items']],
                             ['old-1'], name)
        cleared = core.expected_for(self.by_name['setvideo-all-empty-beanlists-clears-old'])['state']
        self.assertEqual(cleared['seriesFlags'], [])
        self.assertEqual(cleared['seriesMap'], [])
        skipped = core.expected_for(self.by_name['setvideo-skip-empty-lines'])['state']
        self.assertEqual([flag['name'] for flag in skipped['seriesFlags']], ['valid'])
        self.assertEqual([row['key'] for row in skipped['seriesMap']], ['valid'])
        self.assertEqual([item['name'] for item in skipped['seriesMap'][0]['items']], ['1', '2'])

    def test_setvideo_oracle_duplicate_5_6_flags_and_partial_exceptions(self):
        dup = core.expected_for(self.by_name['setvideo-duplicate-flags-reversed-once'])['state']
        self.assertEqual([flag['name'] for flag in dup['seriesFlags']], ['dup', 'dup'])
        self.assertEqual([row['key'] for row in dup['seriesMap']], ['dup'])
        self.assertEqual([item['name'] for item in dup['seriesMap'][0]['items']], ['1', '2', '3'])
        self.assertEqual(dup['sharedGroups'], [])
        five = core.expected_for(self.by_name['setvideo-5-flags-autosort'])['state']
        self.assertEqual([row['key'] for row in five['seriesMap']], ['f1', 'f2', 'f3', 'f4', 'f5'])
        orders = {row['key']: [item['name'] for item in row['items']] for row in five['seriesMap']}
        self.assertEqual(orders['f1'], ['1', '2', '3'])
        self.assertEqual(orders['f2'], ['1', '2', '3'])
        self.assertEqual(orders['f3'], ['2', '1'])
        self.assertEqual(orders['f4'], ['1', '1', '1'])
        self.assertEqual(orders['f5'], ['2', '1', '2'])
        six = core.expected_for(self.by_name['setvideo-6-flags-no-autosort'])['state']
        self.assertEqual([row['key'] for row in six['seriesMap']],
                         ['g1', 'g2', 'g3', 'g4', 'g5', 'g6'])
        self.assertEqual([item['name'] for item in six['seriesMap'][0]['items']], ['3', '2', '1'])
        old = core.old_initial()
        for name, prefix in (('setvideo-null-urlentry-partial', 'P'),
                             ('setvideo-null-infobean-partial', 'Q')):
            row = core.expected_for(self.by_name[name])
            self.assertEqual(row['exception'], 'java.lang.NullPointerException', name)
            self.assertEqual(row['state']['fields']['name'], prefix + 'Name', name)
            self.assertEqual(row['state']['fields']['sourceKey'], 'oldSourceKey', name)
            self.assertEqual(row['state']['seriesFlags'], [{'name': 'first', 'selected': False}], name)
            self.assertEqual(row['state']['seriesMap'][0]['key'], 'old-line', name)
            self.assertEqual([item['name'] for item in row['state']['seriesMap'][0]['items']],
                             ['old-1'], name)
        partial = core.expected_for(self.by_name['setvideo-null-name-in-reverse-partial'])
        self.assertEqual(partial['exception'], 'java.lang.NullPointerException')
        self.assertEqual([flag['name'] for flag in partial['state']['seriesFlags']],
                         ['first', 'second'])
        self.assertEqual([row['key'] for row in partial['state']['seriesMap']], ['first'])
        self.assertEqual([item['name'] for item in partial['state']['seriesMap'][0]['items']],
                         ['1', '2'])
        null_video = core.expected_for(self.by_name['setvideo-null-video-arg'])
        self.assertEqual(null_video['exception'], 'java.lang.NullPointerException')
        self.assertEqual(null_video['state']['fields'], {name: old[name] for name, _ in core.SCALAR_FIELDS})
        self.assertEqual(null_video['state']['seriesFlags'], old['seriesFlags'])

    def test_compare_observations_strict_order_keys_types_and_state(self):
        good = [observation(case) for case in self.cases]
        failures, assertions = core.compare_observations(self.cases, good)
        self.assertEqual(failures, [])
        self.assertEqual(assertions, sum(core.count_leaves(core.expected_for(c)) for c in self.cases))
        with self.assertRaisesRegex(ValueError, 'count'):
            core.compare_observations(self.cases, good[:-1])
        failures, _ = core.compare_observations(self.cases, list(reversed(good)))
        self.assertTrue(failures)
        case = self.by_name['rev-desc2']
        bad = observation(case)
        bad['result'] = 1
        failures, _ = core.compare_observations([case], [bad])
        self.assertTrue(any(row['error'] == 'type' for row in failures))
        bad = observation(case)
        del bad['result']
        failures, _ = core.compare_observations([case], [bad])
        self.assertTrue(any(row['error'] == 'missing' for row in failures))
        bad = observation(case)
        bad['extra'] = True
        failures, _ = core.compare_observations([case], [bad])
        self.assertTrue(any(row['error'] == 'unexpected' for row in failures))
        case = self.by_name['setvideo-5-flags-autosort']
        bad = observation(case)
        bad['state']['fields']['name'] = 'drift'
        failures, _ = core.compare_observations([case], [bad])
        self.assertTrue(any('fields.name' in row['field'] for row in failures))
        bad = observation(case)
        bad['state']['seriesMap'] = list(reversed(bad['state']['seriesMap']))
        failures, _ = core.compare_observations([case], [bad])
        self.assertTrue(failures)
        case = self.by_name['reverse-shared-list']
        bad = observation(case)
        bad['state']['sharedGroups'] = []
        failures, _ = core.compare_observations([case], [bad])
        self.assertTrue(any('sharedGroups' in row['field'] for row in failures))

    def test_validate_origins_and_no_shadows(self):
        target, json_jar = self.root / 'actual.jar', self.root / 'json.jar'
        origins = {name: str(target) for name in core.TARGET_CLASSES}
        report = dict(targetOriginsVerified=True, isolatedPlatformParent=True,
                      expectedJar=str(target), origins=origins)
        self.assertTrue(core.validate_origins(report, target))
        for key, value in (('targetOriginsVerified', False),
                           ('isolatedPlatformParent', False),
                           ('expectedJar', str(self.root / 'other.jar'))):
            with self.subTest(key=key), self.assertRaises(ValueError):
                core.validate_origins(dict(report, **{key: value}), target)
        bad = dict(report, origins=dict(origins, **{core.TARGET_CLASSES[0]: str(json_jar)}))
        with self.assertRaisesRegex(ValueError, 'origin'):
            core.validate_origins(bad, target)
        bad = dict(report, origins={core.TARGET_CLASSES[0]: str(target)})
        with self.assertRaisesRegex(ValueError, 'origin set'):
            core.validate_origins(bad, target)
        harness = self.root / 'harness'
        harness.mkdir()
        jar(json_jar, ['javax/json/Json'])
        core.check_no_shadows(harness, json_jar)
        shadow = harness / (core.OWNER + '.class')
        shadow.parent.mkdir(parents=True)
        shadow.write_bytes(b'shadow')
        with self.assertRaisesRegex(ValueError, 'shadow'):
            core.check_no_shadows(harness, json_jar)
        shadow.unlink()
        jar(json_jar, [core.OWNER])
        with self.assertRaisesRegex(ValueError, 'shadow'):
            core.check_no_shadows(harness, json_jar)

    def test_static_gate_calibration_target_delta_abi_and_dependency(self):
        deps = {owner: '.class public L' + owner + ';\n.super Ljava/lang/Object;\n'
                for owner in core.DEPENDENCIES}
        ref = {core.OWNER: owner_smali(), **deps}
        changed = dict(ref, **{core.OWNER: ref[core.OWNER].replace('const/4 p0, 0x0', 'const/4 p0, 0x1')})
        ref_side, changed_side = {'allClasses': ref}, {'allClasses': changed}
        self.assertEqual(core.static_gate(ref_side, ref_side, calibration=True)['status'], 'PASS')
        with self.assertRaisesRegex(ValueError, 'Calibration'):
            core.static_gate(ref_side, changed_side, calibration=True)
        with self.assertRaisesRegex(ValueError, 'unchanged'):
            core.static_gate(ref_side, ref_side)
        result = core.static_gate(ref_side, changed_side)
        self.assertEqual(result['changedOwners'], [core.OWNER])
        self.assertTrue(result['targetChanged'])
        self.assertTrue(result['methodAbiPreserved'])
        self.assertTrue(result['dependencyClassesIdentical'])
        dep = core.DEPENDENCIES[0]
        with self.assertRaisesRegex(ValueError, 'dependency changed'):
            core.static_gate(ref_side, {'allClasses': dict(changed, **{dep: changed[dep] + '.field public x:I\n'})})
        abi = dict(changed, **{core.OWNER: changed[core.OWNER].replace(
            '.method public reverse()V', '.method public reverse(I)V')})
        with self.assertRaisesRegex(ValueError, 'ABI'):
            core.static_gate(ref_side, {'allClasses': abi})
        fields = {**changed, core.OWNER: changed[core.OWNER].replace('public name:', 'private name:')}
        with self.assertRaisesRegex(ValueError, 'declaration drift'):
            core.static_gate(ref_side, {'allClasses': fields})
        with self.assertRaisesRegex(ValueError, 'Non-target'):
            core.static_gate({'allClasses': {**ref, 'Other': 'before'}},
                             {'allClasses': {**changed, 'Other': 'after'}})

    def test_mutations_each_change_one_method_and_preserve_others(self):
        tree = {core.OWNER: mutable_smali(), 'Other': 'preserved'}
        untouched = copy.deepcopy(tree)
        for kind in core.NEGATIVES:
            changed = core.mutate(tree, kind)
            self.assertEqual(tree, untouched)
            self.assertEqual(changed['Other'], 'preserved')
            self.assertNotEqual(changed[core.OWNER], tree[core.OWNER])
            old = sourcebean.blocks(tree[core.OWNER])
            new = sourcebean.blocks(changed[core.OWNER])
            self.assertEqual(sum(old[key] != new[key] for key in old), 1, kind)
            self.assertEqual(core.method_declarations(tree[core.OWNER]),
                             core.method_declarations(changed[core.OWNER]))
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            core.mutate(tree, 'unknown')
        broken = {core.OWNER: tree[core.OWNER].replace('if-eqz p1, :cond_19', 'if-eq p1, :cond_19')}
        with self.assertRaisesRegex(ValueError, 'anchor'):
            core.mutate(broken, 'vodinfo-extract-number-inverted')

    def test_selective_actual_disassembles_full_dex_and_converts_only_selected(self):
        dex = self.root / 'input.dex'
        dex.write_bytes(b'exact complete dex bytes')
        tree = {owner: '.class public L' + owner + ';\n.super Ljava/lang/Object;\n'
                for owner in core.SELECTED}
        tree[core.OWNER] = mutable_smali()
        tree['Other'] = '.class public LOther;\n.super Ljava/lang/Object;\n'
        runner = Mock()
        runner.tools = {'smali': 'smali', 'bash': 'bash', 'dex2jar': 'dex2jar'}
        runner.expected = set(core.SELECTED)

        def disassemble(source, destination, label):
            destination.mkdir(parents=True, exist_ok=True)
            for owner, text in tree.items():
                path = destination / (owner + '.smali')
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            return dict(tree)

        def run(args, label):
            if label.endswith('-smali'):
                Path(args[args.index('-o') + 1]).write_bytes(b'selected dex')
            elif label.endswith('-dex2jar'):
                jar(Path(args[args.index('-o') + 1]), runner.expected)

        def frames(converted, out):
            shutil.copyfile(converted, out)
            return out

        runner.disassemble.side_effect = disassemble
        runner.run.side_effect = run
        runner.run_frame.side_effect = frames
        full = core.actual(runner, dex, self.root / 'full', 'reference')
        self.assertTrue(full['completeDexReplay'])
        self.assertEqual(full['fullDexSha256'], core.sha(dex))
        self.assertEqual(full['fullDexClassCount'], len(tree))
        self.assertEqual(full['convertedClassCount'], len(core.SELECTED))
        self.assertEqual(full['selectedDexSha256'], core.sha(self.root / 'full/selected.dex'))
        self.assertEqual(sorted(p.relative_to(self.root / 'full/all-smali').as_posix()
                                for p in (self.root / 'full/all-smali').rglob('*.smali')),
                         sorted(owner + '.smali' for owner in tree))
        selected_names = sorted(p.relative_to(self.root / 'full/selected-smali').as_posix()
                                for p in (self.root / 'full/selected-smali').rglob('*.smali'))
        self.assertEqual(selected_names, sorted(owner + '.smali' for owner in core.SELECTED))
        self.assertEqual(set(full['origin']), set(core.SELECTED))
        self.assertEqual(full['origin'][core.OWNER]['smaliSha256'],
                         core.sha(self.root / 'full/all-smali' / (core.OWNER + '.smali')))
        mutated = core.mutate(tree, 'vodinfo-extract-number-inverted')
        mutant = core.actual(runner, dex, self.root / 'mutant', 'mutant', mutated_tree=mutated)
        self.assertEqual(runner.disassemble.call_count, 1)
        self.assertFalse(mutant['completeDexReplay'])
        self.assertIsNone(mutant['fullDexSha256'])
        self.assertEqual(mutant['convertedClassCount'], len(core.SELECTED))
        self.assertIn('if-nez p1, :cond_19',
                      (self.root / 'mutant/mutated-smali' / (core.OWNER + '.smali')).read_text())
        self.assertEqual(dex.read_bytes(), b'exact complete dex bytes')

    def test_cli_missing_wrong_reference_report_and_output_scope(self):
        reference, candidate = self.root / 'reference.dex', self.root / 'candidate.dex'
        work, report = self.root / 'work', self.root / 'report.json'
        args = ['--reference-core', str(reference), '--candidate-core', str(candidate),
                '--work', str(work), '--report', str(report)]
        for missing in (True, False):
            if report.exists():
                report.unlink()
            if not missing:
                reference.write_bytes(b'wrong reference')
                candidate.write_bytes(b'candidate')
            with patch.object(core, 'ROOT', self.root), patch.object(core, 'load') as load:
                with self.assertRaisesRegex(ValueError,
                                            'Core inputs missing' if missing else 'Reference identity'):
                    core.main(args)
                load.assert_not_called()
            result = json.loads(report.read_text())
            self.assertEqual(result['status'], 'FAIL')
            self.assertFalse(result['calibrationOnly'])
            self.assertEqual(result['commands'], [])
            self.assertEqual(result['deviceTestsExecuted'], False)
            self.assertEqual(result['networkExecuted'], False)
            self.assertIn('error', result)
        report.write_text('existing evidence')
        with patch.object(core, 'ROOT', self.root), self.assertRaisesRegex(ValueError, 'must be new'):
            core.main(args)
        self.assertEqual(report.read_text(), 'existing evidence')
        report.unlink()
        outside = Path('/tmp/not-vodinfo-work-' + self.root.name)
        with self.assertRaisesRegex(ValueError, 'rev-kore-vodinfo'):
            core.main(['--reference-core', str(reference), '--candidate-core', str(candidate),
                       '--work', str(outside), '--report', str(report)])
        with self.assertRaisesRegex(ValueError, 'disjoint'):
            core.main(['--reference-core', str(reference), '--candidate-core', str(candidate),
                       '--work', str(self.root / 'nested'),
                       '--report', str(self.root / 'nested/report.json')])

    def test_runner_and_contract_constants(self):
        self.assertIs(core.Runner, sourcebean.Runner)
        self.assertEqual(core.REFERENCE_SHA,
                         '9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f')
        self.assertEqual([name for name, _ in core.PROFILE_FIELDS],
                         ['last', 'id', 'tid', 'name', 'type', 'pic', 'lang', 'area',
                          'year', 'state', 'note', 'actor', 'director', 'des'])
        self.assertIn(core.OWNER, core.SELECTED)
        self.assertIn(core.REGEX_UTILS, core.SELECTED)
        self.assertIn(core.MOVIE, core.SELECTED)
        self.assertTrue(all(name in core.TARGET_CLASSES for name in (
            'com.github.tvbox.osc.bean.VodInfo',
            'com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean',
            'com.github.tvbox.osc.util.RegexUtils')))


if __name__ == '__main__':
    unittest.main()

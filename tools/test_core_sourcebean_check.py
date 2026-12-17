#!/usr/bin/env python3
"""Runner contract checks; the separate CLI supplies actual DEX evidence."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))
import core_sourcebean_check as core


def bean_smali():
    types = {name: 'I' if name in core.INT_FIELDS else
             'Ljava/util/ArrayList;' if name == 'categories' else 'Ljava/lang/String;'
             for name in core.FIELDS}
    signatures = [('<init>()V', 'public constructor')]
    for name in core.GETTERS:
        result = 'Z' if name.startswith('is') else 'I' if name in (
            'getHide', 'getIndexs', 'getPlayTimeoutSeconds', 'getType') else (
            'Ljava/util/ArrayList;' if name == 'getCategories' else 'Ljava/lang/String;')
        signatures.append((name + '()' + result, 'public'))
    signatures.append(('safeString(Ljava/lang/String;)Ljava/lang/String;', 'public final'))
    signatures.extend(('set' + name[0].upper() + name[1:] + '(' + kind + ')V', 'public')
                      for name, kind in types.items())
    text = '.class public L' + core.OWNER + ';\n.super Ljava/lang/Object;\n'
    text += ''.join('.field public ' + name + ':' + kind + '\n' for name, kind in types.items())
    for signature, flags in signatures:
        body = '    return-void'
        if signature.startswith('safeString'):
            body = '    const-string p0, ""\n    return-object p0'
        elif signature.startswith('getPlayTimeoutSeconds'):
            body = ('    const/16 p0, 0xf\n'
                    '    invoke-static {v0, p0}, Ljava/lang/Math;->max(II)I\n'
                    '    invoke-static {v0, p0}, Ljava/lang/Math;->min(II)I\n    return p0')
        elif signature.startswith('isPush'):
            body = '    const-string v0, "push_agent"\n    return v0'
        elif signature.startswith('isSearchable'):
            body = '    if-eqz p0, :cond_6\n    :cond_6\n    return p0'
        text += '.method ' + flags + ' ' + signature + '\n    .registers 2\n' + body + '\n.end method\n'
    return text


def vodinfo_smali(bodies=None):
    owner = core.collect.VODINFO
    text = '.class public L' + owner + ';\n.super Ljava/lang/Object;\n.source "SourceFile"\n'
    text += '.field public id:Ljava/lang/String;\n.field public name:Ljava/lang/String;\n'
    text += '.field public pic:Ljava/lang/String;\n'
    methods = (
        ('<init>()V', 'public constructor', '    return-void'),
        ('extractNumber(Ljava/lang/String;)I', 'public final', '    const/4 v0, 0x0\n    return v0'),
        ('isReverse(Ljava/util/List;)Z', 'public final', '    const/4 v0, 0x0\n    return v0'),
        ('reverse()V', 'public', '    return-void'),
        ('setVideo(Lcom/github/tvbox/osc/bean/Movie$Video;)V', 'public', '    return-void'),
        ('getPlayPosition()J', 'public', '    const-wide/16 v0, 0x0\n    return-wide v0'),
    )
    bodies = bodies or {}
    for signature, flags, body in methods:
        text += ('.method ' + flags + ' ' + signature + '\n    .registers 2\n' +
                 bodies.get(signature, body) + '\n.end method\n')
    return text


def changed_vodinfo_bodies():
    return {
        'extractNumber(Ljava/lang/String;)I': '    const/4 v0, 0x1\n    return v0',
        'isReverse(Ljava/util/List;)Z': '    const/4 v0, 0x1\n    return v0',
        'reverse()V': '    nop\n    return-void',
        'setVideo(Lcom/github/tvbox/osc/bean/Movie$Video;)V': '    nop\n    return-void',
    }


def observation(case):
    expected = core.oracle(case)
    if 'exception' in expected:
        return dict(name=case['name'], exception=expected['exception'])
    return copy.deepcopy(dict(name=case['name'], exception=None,
        fields=expected['fields'], getter=expected['getter'],
        roundTripFields=expected['fields'], roundTripGetter=expected['getter'],
        serialized=json.dumps(expected['serialized'], ensure_ascii=False)))


def jar(path, owners):
    with zipfile.ZipFile(path, 'w') as archive:
        for owner in owners:
            archive.writestr(owner + '.class', b'fixture class')


class SourceBeanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='rev-kore-sourcebean-unit-')
        self.root = Path(self.tmp.name)
        self.cases = core.fixtures(self.root / 'fixtures')
        self.by_name = {case['name']: case for case in self.cases}

    def tearDown(self):
        self.tmp.cleanup()

    def test_fixture_inventory_and_exact_negative_selection(self):
        self.assertEqual(len(self.cases), len(self.by_name))
        self.assertEqual(len(core.NEGATIVES), 6)
        for kind, selected in core.NEGATIVE_CASES:
            self.assertTrue(selected, kind)
            self.assertTrue(set(selected) <= self.by_name.keys(), kind)
        self.assertTrue({'constructor-defaults', 'setter-values', 'setter-null',
                         'setter-null-categories', 'minimal-old', 'primitive-null-defaults'} <= self.by_name.keys())

    def test_constructor_and_json_primitive_null_defaults(self):
        for name in ('constructor-defaults', 'primitive-null-defaults'):
            result = core.oracle(self.by_name[name])
            self.assertEqual(result['fields']['changeable'], 1)
            self.assertIsNone(result['fields']['categories'])
            self.assertEqual(result['fields']['timeout'], 0)
            self.assertEqual(result['getter']['getPlayTimeoutSeconds'], 15)

    def test_setter_null_has_empty_raw_fields_not_nulls(self):
        for name in ('setter-null', 'setter-null-categories'):
            result = core.oracle(self.by_name[name])
            for key in core.STRING_FIELDS:
                self.assertEqual(result['fields'][key], '')
                self.assertIn(key, result['serialized'])
            self.assertIsNone(result['fields']['categories'])

    def test_timeout_push_searchable_and_gson_coercion_oracle(self):
        for value, expected in ((-2147483648,15),(-1,15),(0,15),(1,5),(4,5),(5,5),(30,30),(60,60),(61,60),(2147483647,60)):
            name = 'timeout-' + str(value).replace('-', 'neg')
            self.assertEqual(core.oracle(self.by_name[name])['getter']['getPlayTimeoutSeconds'], expected)
        self.assertTrue(core.oracle(self.by_name['push-2-push_agent'])['getter']['isPush'])
        self.assertFalse(core.oracle(self.by_name['push-2-fixture-source'])['getter']['isPush'])
        self.assertTrue(core.oracle(self.by_name['search-neg1'])['getter']['isSearchable'])
        self.assertFalse(core.oracle(self.by_name['search-0'])['getter']['isSearchable'])
        self.assertEqual(core.oracle(self.by_name['quoted-numeric-coercion'])['fields']['timeout'], 17)
        self.assertEqual(core.oracle(self.by_name['boolean-string-coercion'])['fields']['api'], 'true')
        self.assertEqual(core.oracle(self.by_name['boolean-int-rejected'])['exception'], 'com.google.gson.JsonSyntaxException')

    def test_observation_order_count_null_key_type_and_roundtrip_fail_closed(self):
        good = [observation(case) for case in self.cases]
        self.assertEqual(core.check_observations(self.cases, good), [])
        with self.assertRaisesRegex(ValueError, 'count'):
            core.check_observations(self.cases, good[:-1])
        with self.assertRaisesRegex(ValueError, 'order/name'):
            core.check_observations(self.cases, list(reversed(good)))
        case = self.by_name['constructor-defaults']
        for field, key, value in (('fields','api','MISSING'),('getter','getType',False),
                                   ('roundTripFields','changeable',0),('roundTripGetter','isPush',True)):
            bad = observation(case)
            if value == 'MISSING':
                del bad[field][key]
            else:
                bad[field][key] = value
            self.assertTrue(core.check_observations([case], [bad]))
        bad = observation(case)
        bad['serialized'] = '{broken'
        self.assertTrue(core.check_observations([case], [bad]))

    def test_behavior_differential_excludes_only_provenance(self):
        case = self.by_name['full']
        left, right = observation(case), observation(case)
        left.update(targetCodeSource='/reference.jar', classLoader='loader@1')
        right.update(targetCodeSource='/candidate.jar', classLoader='loader@2')
        self.assertEqual(core.behavior_view(left), core.behavior_view(right))
        right['fields']['name'] = 'drift'
        self.assertNotEqual(core.behavior_view(left), core.behavior_view(right))

    def test_provenance_independently_checks_target_gson_and_parent(self):
        target, gson = self.root/'actual.jar', self.root/'gson.jar'
        good = dict(targetCodeSource=str(target), gsonCodeSource=str(gson), isolatedPlatformParent=True)
        core.check_provenance({'jar':target}, [good], gson)
        for key, value in (('targetCodeSource','wrong'),('gsonCodeSource','wrong'),('isolatedPlatformParent',False)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'origin'):
                core.check_provenance({'jar':target}, [dict(good, **{key:value})], gson)
        with self.assertRaises(ValueError):
            core.check_provenance({'jar':target}, [], gson)

    def test_static_exact_single_owner_delta_and_abi(self):
        before = {core.OWNER:bean_smali()}
        before.update({'fixture/Owner'+str(index):'.class public Lfixture/Owner'+str(index)+';\n'
                       for index in range(511)})
        after = dict(before, **{core.OWNER:before[core.OWNER].replace('"push_agent"', '"fixture_delta"')})
        self.assertEqual(core.static_gate(before, before, calibration=True)['status'], 'PASS')
        self.assertEqual(core.static_gate(before, after)['changedExistingOwners'], [core.OWNER])
        for bad in (before, dict(after, Shadow='shadow'),
                    dict(after, **{'fixture/Owner0':'drift'}),
                    dict(after, **{core.OWNER:after[core.OWNER].replace('api:Ljava/lang/String;', 'api:I')})):
            with self.assertRaises(ValueError):
                core.static_gate(before, bad)

    def test_vodinfo_four_methods_allowed_without_changing_sourcebean_counts(self):
        before = {core.OWNER: bean_smali(), core.collect.VODINFO: vodinfo_smali()}
        before.update({'fixture/Owner' + str(index): '.class public Lfixture/Owner' + str(index) + ';\n'
                       for index in range(510)})
        after = dict(before, **{
            core.OWNER: before[core.OWNER].replace('"push_agent"', '"fixture_delta"'),
            core.collect.VODINFO: vodinfo_smali(changed_vodinfo_bodies()),
        })
        self.assertEqual(core.static_gate(before, before, calibration=True)['status'], 'PASS')
        result = core.static_gate(before, after)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['nonTargetOwnerCount'], 511)
        self.assertEqual(result['changedExistingOwners'], [core.OWNER])
        self.assertTrue(result['vodInfoOwnerChanged'])
        self.assertEqual(result['vodInfoChangedMethods'], sorted(core.collect.VODINFO_METHODS))
        self.assertTrue(result['vodInfoChangedMethodsWithinContract'])
        nl = chr(10)
        bad = [
            vodinfo_smali({'getPlayPosition()J': '    nop\n    return-wide v0'}),
            vodinfo_smali({'<init>()V': '    nop\n    return-void'}),
            vodinfo_smali().replace('public final extractNumber', 'public extractNumber', 1),
            vodinfo_smali().replace('.class public L', '.class final L', 1),
            vodinfo_smali().replace('.field public pic:Ljava/lang/String;',
                                    '.field private pic:Ljava/lang/String;', 1),
            vodinfo_smali().replace('.super Ljava/lang/Object;' + nl,
                                    '.super Ljava/lang/Object;' + nl +
                                    '.annotation runtime LDrift;' + nl + '.end annotation' + nl, 1),
            vodinfo_smali() + '.method public static extra()V\n    .registers 2\n    return-void\n.end method\n',
        ]
        for value in bad:
            with self.subTest(value=value[:80]), self.assertRaises(ValueError):
                core.static_gate(before, dict(after, **{core.collect.VODINFO: value}))

    def test_each_mutation_changes_one_method_without_mutating_input(self):
        before = {core.OWNER:bean_smali(), 'Other':'preserved'}
        untouched = copy.deepcopy(before)
        for kind in core.NEGATIVES:
            after = core.mutate(before, kind)
            self.assertEqual(before, untouched)
            self.assertEqual(after['Other'], 'preserved')
            self.assertNotEqual(after[core.OWNER], before[core.OWNER])
            old, new = core.blocks(before[core.OWNER]), core.blocks(after[core.OWNER])
            self.assertEqual(sum(old[key] != new[key] for key in old), 1)
            self.assertEqual(core.abi(before[core.OWNER]), core.abi(after[core.OWNER]))
        with self.assertRaises(ValueError):
            core.mutate(before, 'unknown')
        broken = {core.OWNER:before[core.OWNER].replace('"push_agent"', '"missing"')}
        with self.assertRaisesRegex(ValueError, 'anchor'):
            core.mutate(broken, 'sourcebean-push-agent-fallback')

    def test_only_frozen_empty_dex2jar_markers_may_be_renamed(self):
        tree = {core.OWNER:bean_smali()}
        tree.update({owner:'.class public abstract synthetic L'+owner+';\n.super Ljava/lang/Object;\n.source "SourceFile"\n'
                     for owner in core.DEX2JAR_MARKERS})
        expected, mapping = core.converted_inventory(tree)
        # build.20 adds the empty player/danmu/DanmuEffect marker (six total).
        self.assertEqual(len(mapping), len(core.DEX2JAR_MARKERS))
        self.assertEqual(len(mapping), 6)
        self.assertEqual(len(expected), len(tree))
        self.assertIn(core.OWNER, expected)
        self.assertNotIn(core.OWNER, mapping)
        for owner in core.DEX2JAR_MARKERS:
            self.assertEqual(mapping[owner], owner[:-3]+'_IA')
            with self.assertRaisesRegex(ValueError, 'Nonempty'):
                core.converted_inventory(dict(tree, **{owner:tree[owner]+'.field public drift:I\n'}))
            with self.assertRaisesRegex(ValueError, 'collision'):
                core.converted_inventory(dict(tree, **{mapping[owner]:'collision'}))
        unknown = 'fixture/Unknown-IA'
        expected, mapping = core.converted_inventory({unknown:'unknown'})
        self.assertEqual(expected, {unknown})
        self.assertEqual(mapping, {})

    def test_exact_empty_gson_package_marker_mapping_and_conversion(self):
        owners = tuple('com/google/gson/' + suffix + 'package-info' for suffix in (
            '', 'annotations/', 'internal/', 'reflect/', 'stream/'))
        tree = {'com/google/gson/Gson':'.class public Lcom/google/gson/Gson;\n'}
        tree.update({owner:'.class interface abstract synthetic L'+owner+';\n.super Ljava/lang/Object;\n.source "SourceFile"\n'
                     for owner in owners})
        expected, mapping = core.converted_inventory(tree)
        self.assertEqual(mapping, {owner:owner.replace('-', '_') for owner in owners})
        self.assertEqual(len(expected), len(tree))
        for owner in owners:
            with self.assertRaisesRegex(ValueError, 'Nonempty'):
                core.converted_inventory(dict(tree, **{owner:tree[owner]+'.field public drift:I\n'}))
            with self.assertRaisesRegex(ValueError, 'collision'):
                core.converted_inventory(dict(tree, **{mapping[owner]:'collision'}))
        unknown = 'fixture/package-info'
        self.assertEqual(core.converted_inventory({unknown:'unknown'}), ({unknown}, {}))
        source, destination = self.root/'gson-smali', self.root/'gson-converted'
        destination.mkdir()
        for owner in tree:
            core.copy_owner(tree, owner, source)
        runner = Mock()
        runner.tools = {'smali':'smali','bash':'bash','dex2jar':'dex2jar'}
        runner.expected = expected
        def run(args, label):
            if label == 'gson-dex2jar':
                jar(Path(args[args.index('-o')+1]), runner.expected)
        runner.run.side_effect = run
        def frames(source, destination):
            shutil.copyfile(source, destination)
            return destination
        runner.run_frame.side_effect = frames
        result = core.Runner.convert(runner, source, destination, 'gson')
        core.check_jar_classes(result, expected)
        runner.expected = expected - {'com/google/gson/Gson'}
        with self.assertRaisesRegex(ValueError, 'class set'):
            core.Runner.convert(runner, source, destination, 'gson')

    def test_converted_class_inventory_and_no_shadow(self):
        classes = self.root/'classes'
        classes.mkdir()
        gson, json_jar = self.root/'gson.jar', self.root/'json.jar'
        jar(gson, ['com/google/gson/Gson'])
        jar(json_jar, ['javax/json/Json'])
        core.check_jar_classes(gson, ['com/google/gson/Gson'])
        core.check_no_shadows(classes, gson, json_jar)
        with self.assertRaisesRegex(ValueError, 'class set'):
            core.check_jar_classes(gson, [core.OWNER])
        target = classes/(core.OWNER+'.class')
        target.parent.mkdir(parents=True)
        target.write_bytes(b'shadow')
        with self.assertRaisesRegex(ValueError, 'shadow'):
            core.check_no_shadows(classes, gson, json_jar)
        target.unlink()
        jar(gson, [core.OWNER, 'com/google/gson/Gson'])
        with self.assertRaisesRegex(ValueError, 'shadow'):
            core.check_no_shadows(classes, gson, json_jar)

    def test_actual_replays_full_dex_and_separates_mutants(self):
        dex = self.root/'input.dex'
        dex.write_bytes(b'exact complete dex bytes')
        tree = {core.OWNER:bean_smali(), 'Other':'.class public LOther;\n'}
        runner = Mock()
        runner.tools = {'smali':'smali','bash':'bash','dex2jar':'dex2jar'}
        def disassemble(source, destination, label):
            for owner in tree:
                core.copy_owner(tree, owner, destination)
            return tree
        runner.disassemble.side_effect = disassemble
        def run(args, label):
            if label == 'mutant-smali':
                Path(args[args.index('-o')+1]).write_bytes(b'mutated single-owner dex')
            elif label == 'full-dex2jar':
                jar(Path(args[args.index('-o')+1]), runner.expected)
        runner.run.side_effect = run
        def frames(source, destination):
            shutil.copyfile(source, destination)
            return destination
        runner.run_frame.side_effect = frames
        runner.expected = set(tree)
        side = core.actual(runner, dex, self.root/'full')
        self.assertTrue(side['completeDexReplay'])
        self.assertEqual(side['fullDexSha256'], core.sha(dex))
        self.assertEqual(side['selectedDexSha256'], core.sha(dex))
        self.assertEqual(side['convertedClassCount'], 2)
        self.assertIs(side['allClasses'], tree)
        runner.expected = {core.OWNER}
        mutant = core.actual(runner, dex, self.root/'mutant', core.mutate(tree, core.NEGATIVES[0]))
        self.assertFalse(mutant['completeDexReplay'])
        self.assertIsNone(mutant['fullDexSha256'])
        self.assertEqual(mutant['convertedOwners'], [core.OWNER])
        self.assertEqual(runner.disassemble.call_count, 1)
        self.assertEqual(dex.read_bytes(), b'exact complete dex bytes')

    def test_command_failure_timeout_and_resolved_java(self):
        (self.root/'logs').mkdir()
        runner = core.Runner({'tools':{'java':Path('/usr/bin/java')}}, self.root)
        process = Mock(returncode=0)
        process.communicate.return_value = ('ok', None)
        with patch.object(core.subprocess,'Popen',return_value=process) as launch:
            self.assertEqual(runner.run(['/usr/bin/java','-version'],'ok'), 'ok')
            self.assertEqual(launch.call_args.args[0][0], str(Path('/usr/bin/java').resolve()))
            self.assertTrue(launch.call_args.kwargs['start_new_session'])
        process = Mock(returncode=7)
        process.communicate.return_value = ('failure evidence', None)
        with patch.object(core.subprocess,'Popen',return_value=process), self.assertRaisesRegex(ValueError, 'Command failed'):
            runner.run(['bad'],'bad')
        self.assertEqual(runner.commands[-1]['exitCode'],7)
        self.assertIn('[exit code: 7]', Path(runner.commands[-1]['log']).read_text())
        process = Mock(returncode=-9, pid=3344)
        process.communicate.side_effect = [subprocess.TimeoutExpired('java',180),('timeout evidence',None)]
        with patch.object(core.subprocess,'Popen',return_value=process), patch.object(core.os,'killpg') as kill:
            with self.assertRaisesRegex(ValueError,'timeout'):
                runner.run(['/usr/bin/java'],'timeout')
            kill.assert_called_once_with(3344, core.signal.SIGKILL)
        self.assertTrue(runner.commands[-1]['timedOut'])

    def cli_args(self, reference, candidate, report):
        work = Path('/tmp')/(self.root.name+'-work')
        self.addCleanup(shutil.rmtree, work, True)
        return ['--reference-core',str(reference),'--candidate-core',str(candidate),
                '--work',str(work),'--report',str(report)]

    def test_missing_and_wrong_reference_keep_failure_report_before_tools(self):
        reference, candidate = self.root/'reference.dex', self.root/'candidate.dex'
        for missing in (True,False):
            report = self.root/'out'/('missing.json' if missing else 'wrong.json')
            if not missing:
                reference.write_bytes(b'wrong reference')
                candidate.write_bytes(b'candidate')
            with patch.object(core,'ROOT',self.root), patch.object(core,'load') as load:
                with self.assertRaisesRegex(ValueError,'Core inputs missing' if missing else 'Reference identity'):
                    core.main(self.cli_args(reference,candidate,report))
                load.assert_not_called()
            result = json.loads(report.read_text())
            self.assertEqual(result['status'],'FAIL')
            self.assertFalse(result['calibrationOnly'])
            self.assertEqual(result['commands'],[])
            self.assertIn('error',result)

    def test_existing_report_is_never_overwritten(self):
        report = self.root/'out/report.json'
        report.parent.mkdir()
        report.write_text('existing evidence')
        with patch.object(core,'ROOT',self.root), self.assertRaisesRegex(ValueError,'must be new'):
            core.main(self.cli_args(self.root/'ref',self.root/'can',report))
        self.assertEqual(report.read_text(),'existing evidence')


if __name__ == '__main__':
    unittest.main()

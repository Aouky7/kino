#!/usr/bin/env python3
"""Focused verifier checks; real DEX behavior is exercised by its separate CLI."""
import copy
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1] / 'host/tests'
sys.path.insert(0, str(HERE))
import core_collect_check as core
import core_collect_sqlite as sql
import core_history_contract as history_contract

SOURCE_FIELDS = [('api','Ljava/lang/String;'),('categories','Ljava/util/ArrayList;'),
 ('category','Ljava/lang/String;'),('changeable','I'),('clickSelector','Ljava/lang/String;'),
 ('ext','Ljava/lang/String;'),('filterable','I'),('genre','Ljava/lang/String;'),
 ('header','Ljava/lang/String;'),('hide','I'),('indexs','I'),('jar','Ljava/lang/String;'),
 ('key','Ljava/lang/String;'),('name','Ljava/lang/String;'),('playerType','I'),
 ('playerUrl','Ljava/lang/String;'),('push','I'),('quickSearch','I'),('searchable','I'),
 ('style','Ljava/lang/String;'),('timeout','I'),('type','I')]
SOURCE_GETTERS = [('getApi','()Ljava/lang/String;'),('getCategories','()Ljava/util/ArrayList;'),
 ('getCategory','()Ljava/lang/String;'),('getClickSelector','()Ljava/lang/String;'),
 ('getExt','()Ljava/lang/String;'),('getGenre','()Ljava/lang/String;'),('getHeader','()Ljava/lang/String;'),
 ('getHide','()I'),('getIndexs','()I'),('getJar','()Ljava/lang/String;'),
 ('getKey','()Ljava/lang/String;'),('getName','()Ljava/lang/String;'),('getPlayTimeoutSeconds','()I'),
 ('getPlayerUrl','()Ljava/lang/String;'),('getStyle','()Ljava/lang/String;'),('getType','()I'),
 ('isPush','()Z'),('isSearchable','()Z')]
SOURCE_SETTERS = [('setApi','Ljava/lang/String;'),('setCategories','Ljava/util/ArrayList;'),
 ('setCategory','Ljava/lang/String;'),('setChangeable','I'),('setClickSelector','Ljava/lang/String;'),
 ('setExt','Ljava/lang/String;'),('setFilterable','I'),('setGenre','Ljava/lang/String;'),
 ('setHeader','Ljava/lang/String;'),('setHide','I'),('setIndexs','I'),('setJar','Ljava/lang/String;'),
 ('setKey','Ljava/lang/String;'),('setName','Ljava/lang/String;'),('setPlayerType','I'),
 ('setPlayerUrl','Ljava/lang/String;'),('setPush','I'),('setQuickSearch','I'),('setSearchable','I'),
 ('setStyle','Ljava/lang/String;'),('setTimeout','I'),('setType','I')]


def sourcebean_smali(hide_value='0x0'):
 owner = core.SOURCE_BEAN
 text = '.class public L' + owner + ';\n.super Ljava/lang/Object;\n'
 text += ''.join('.field public ' + name + ':' + kind + '\n' for name,kind in SOURCE_FIELDS)
 methods = [('<init>()V','constructor','    return-void')]
 methods += [(name + descriptor,'public','    const/4 v0, 0x0\n    return-void') for name,descriptor in SOURCE_GETTERS]
 methods += [('safeString(Ljava/lang/String;)Ljava/lang/String;','public final','    const-string v0, ""\n    return-object v0')]
 methods += [(name + '(' + kind + ')V','public','    return-void') for name,kind in SOURCE_SETTERS]
 for signature,flags,body in methods:
  access = 'public constructor' if flags == 'constructor' else flags
  if signature == 'getHide()I': body = '    const/4 v0, ' + hide_value + '\n    return v0'
  text += '.method ' + access + ' ' + signature + '\n    .registers 1\n' + body + '\n.end method\n'
 return text


VODINFO_METHODS = (
 ('<init>()V', 'public constructor', '    return-void'),
 ('extractNumber(Ljava/lang/String;)I', 'public final', '    const/4 v0, 0x0\n    return v0'),
 ('isReverse(Ljava/util/List;)Z', 'public final', '    const/4 v0, 0x0\n    return v0'),
 ('reverse()V', 'public', '    return-void'),
 ('setVideo(Lcom/github/tvbox/osc/bean/Movie$Video;)V', 'public', '    return-void'),
 ('getPlayPosition()J', 'public', '    const-wide/16 v0, 0x0\n    return-wide v0'),
)


def vodinfo_smali(bodies=None):
 owner = core.VODINFO
 text = '.class public L' + owner + ';\n.super Ljava/lang/Object;\n.source "SourceFile"\n'
 text += '.field public id:Ljava/lang/String;\n.field public name:Ljava/lang/String;\n'
 text += '.field public pic:Ljava/lang/String;\n'
 bodies = bodies or {}
 for signature, flags, body in VODINFO_METHODS:
  text += ('.method ' + flags + ' ' + signature + '\n    .registers 2\n' +
           bodies.get(signature, body) + '\n.end method\n')
 return text


def changed_vodinfo_bodies():
 return {signature: ('    nop\n    return-void' if signature.endswith(')V')
                      else '    const/4 v0, 0x1\n    return v0')
         for signature, _, _ in VODINFO_METHODS if signature in core.VODINFO_METHODS}


DDL = [
 'CREATE TABLE IF NOT EXISTS `cache` (`key` TEXT NOT NULL, `data` BLOB, PRIMARY KEY(`key`))',
 'CREATE TABLE IF NOT EXISTS `vodRecord` (`id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, `vodId` TEXT, `updateTime` INTEGER NOT NULL, `sourceKey` TEXT, `dataJson` TEXT, `apiUrl` TEXT)',
 'CREATE UNIQUE INDEX IF NOT EXISTS `index_vodRecord_apiUrl_sourceKey_vodId` ON `vodRecord` (`apiUrl`, `sourceKey`, `vodId`)',
 'CREATE TABLE IF NOT EXISTS `vodCollect` (`id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, `vodId` TEXT, `updateTime` INTEGER NOT NULL, `sourceKey` TEXT, `name` TEXT, `pic` TEXT)',
 'CREATE TABLE IF NOT EXISTS room_master_table (id INTEGER PRIMARY KEY,identity_hash TEXT)',
 "INSERT OR REPLACE INTO room_master_table (id,identity_hash) VALUES(42, 'ba4eefe4bec99210a4f9ed7c2bbec73e')",
]


def fake_method(signature, flags='public static', body='    return-void'):
 return '.method ' + flags + ' ' + signature + '\n    .registers 2\n' + body + '\n.end method\n'


def static_trees():
 facade = '.class public abstract L' + core.FACADE + ';\n.super Ljava/lang/Object;\n'
 model = '.class public L' + core.MODEL + ';\n.super Ljava/lang/Object;\n.field private id:I\n' + fake_method('getId()I', 'public')
 old = facade + ''.join(fake_method(s) for s in sorted(core.WRAPPERS)) + fake_method('unchanged()V')
 wrappers = []
 for s in sorted(core.WRAPPERS):
  count = 0 if s.startswith('deleteVodCollectAll') else 1 if s.startswith('deleteVodCollect(I)') else 2
  registers = ', '.join('p' + str(i) for i in range(count))
  wrappers.append(fake_method(s, body='    invoke-static {' + registers + '}, L' + core.STORE + ';->' + s + '\n    return-void'))
 helper = '.class public final L' + core.STORE + ';\n.super Ljava/lang/Object;\n' + fake_method('<init>()V', 'private constructor')
 helper += ''.join(fake_method(s) for s in sorted(core.WRAPPERS))
 return {core.FACADE: old, core.MODEL: model, 'Other': '.class LOther;\n',
         core.SOURCE_BEAN: sourcebean_smali(), core.VODINFO: vodinfo_smali()}, {
     core.FACADE: facade + ''.join(wrappers) + fake_method('unchanged()V'), core.MODEL: model,
     core.STORE: helper, 'Other': '.class LOther;\n', core.SOURCE_BEAN: sourcebean_smali('0x1'),
     core.VODINFO: vodinfo_smali()}


def history_trees():
 before, history = static_trees()
 extra = ''.join(fake_method(signature) for signature in core.HISTORY_WRAPPERS)
 extra += ''.join(fake_method('fixed' + str(index) + '()V') for index in range(7))
 before[core.FACADE] += extra
 history[core.FACADE] += extra
 model = '.class public L' + core.HISTORY_MODEL + ';\n.super Ljava/lang/Object;\n.source "SourceFile"\n'
 model += '.implements Ljava/io/Serializable;\n.field private id:I\n'
 model += ''.join('.field public ' + name + ':Ljava/lang/String;\n' for name in ('apiUrl', 'dataJson', 'sourceKey', 'vodId'))
 model += '.field public updateTime:J\n'
 model += fake_method('<init>()V', 'public constructor')
 model += fake_method('getId()I', 'public', '    const/4 v0, 0x0\n    return v0')
 model += fake_method('setId(I)V', 'public')
 before[core.HISTORY_MODEL] = history[core.HISTORY_MODEL] = model
 history_helper = ('.class public abstract L' + core.HISTORYHELPER + ';\n.super Ljava/lang/Object;\n'
                   '.field public static final hisNumArray:[Ljava/lang/Integer;\n')
 for signature in sorted(core.HISTORYHELPER_MIGRATED[core.HISTORYHELPER]):
  body = ('    const/4 v0, 0x0\n    return-object v0'
          if signature.endswith(';') and not signature.endswith(')V') else '    return-void')
  history_helper += fake_method(signature, 'public static', body)
 before[core.HISTORYHELPER] = history[core.HISTORYHELPER] = history_helper
 for index in range(511 - len(history)):
  owner = 'Fixture' + str(index)
  before[owner] = history[owner] = '.class L' + owner + ';\n.super Ljava/lang/Object;\n'
 candidate = dict(history)
 helper = '.class public final L' + core.HISTORY_STORE + ';\n.super Ljava/lang/Object;\n'
 helper += fake_method('<init>()V', 'private constructor')
 wrappers = {}
 for signature, count in core.HISTORY_WRAPPERS.items():
  invoke = '    invoke-static {' + ', '.join('p' + str(index) for index in range(count)) + '}, L' + core.HISTORY_STORE + ';->' + signature
  result = '\n    return-void' if signature.endswith(')V') else '\n    move-result-object p0\n    return-object p0'
  wrappers[signature] = fake_method(signature, body=invoke + result).replace('.registers 2', '.registers ' + str(count)).rstrip('\n')
  helper += fake_method(signature, body='    return-void' if signature.endswith(')V') else '    const/4 v0, 0x0\n    return-object v0')
 candidate[core.FACADE] = core.compat.METHODS.sub(
  lambda match: wrappers.get(match.group().splitlines()[0].rsplit(' ', 1)[-1], match.group()), history[core.FACADE])
 candidate[core.HISTORY_MODEL] = model.replace('const/4 v0, 0x0', 'const/4 v0, 0x1')
 candidate[core.HISTORYHELPER] = history_helper.replace(
     fake_method('setSearchHistory(Ljava/lang/String;)V'),
     fake_method('setSearchHistory(Ljava/lang/String;)V', body='    nop\n    return-void'))
 candidate[core.HISTORY_STORE] = helper
 return before, history, candidate


class CoreCollectTests(unittest.TestCase):
 def setUp(self):
  self.tmp = tempfile.TemporaryDirectory(prefix='rev-kore-core-collect-test-')
  self.root = Path(self.tmp.name)
 def tearDown(self):
  self.tmp.cleanup()
 def test_fixture_version_identity_and_sentinels(self):
  path = self.root / 'v2.sqlite'
  sql.create_fixture(path, DDL)
  with sqlite3.connect(path) as db:
   db.row_factory = sqlite3.Row
   snap = sql.snapshot(db)
  self.assertEqual(snap['userVersion'], 2)
  self.assertEqual(snap['identity'], [{'id': 42, 'identity_hash': sql.IDENTITY}])
  self.assertEqual(snap['cache'][0]['dataHex'], b'cache-sentinel\0'.hex())
  self.assertEqual(snap['history'][0]['id'], 91)
  with self.assertRaisesRegex(ValueError, 'must be new'):
   sql.create_fixture(path, DDL)
 def test_incomplete_or_wrong_identity_ddl_fails_closed(self):
  for index, ddl in enumerate((DDL[:-1], DDL[:-1] + [DDL[-1].replace(sql.IDENTITY, 'wrong')])):
   with self.assertRaisesRegex(ValueError, 'identity contract mismatch'):
    sql.create_fixture(self.root / ('bad-' + str(index)), ddl)
 def test_sql_contract_probes_not_dao_bytecode(self):
  contract = dict(get=sql.GET, insert=sql.INSERT, delete=sql.DELETE, clear=sql.CLEAR, all=sql.ALL, saved=sql.SAVED)
  result = core.sql_probes(self.root, DDL, contract)
  self.assertEqual(result['status'], 'PASS')
  self.assertEqual(result['evidenceType'], 'SQLite SQL-contract probe')
  self.assertFalse(result['actualDaoImplExecuted'])
 def test_fixtures_are_unique_and_cover_required_nulls_failures(self):
  cases = core.fixtures()
  names = {c['name'] for c in cases}
  self.assertEqual(len(names), len(cases))
  self.assertTrue({'empty-insert','empty-set','old-duplicates-one-per-false','set-roundtrip'} <= names)
  self.assertTrue({'null-mask-' + str(i) for i in range(16)} <= names)
  self.assertTrue({'sqlite-failure-' + k for k in ('readonly','constraint','missing-column','missing-table')} <= names)
  self.assertEqual(sum(len(c['ops']) for c in cases), 104)
 def test_static_gate_exact_access_wrapper_and_preserved_code(self):
  before, after = static_trees()
  self.assertEqual(core.static_gate(before, after)['status'], 'PASS')
  mutations = [
   (core.STORE, after[core.STORE].replace('private constructor', 'public constructor')),
   (core.STORE, after[core.STORE].replace('.method public static', '.method public', 1)),
   (core.FACADE, after[core.FACADE].replace('    invoke-static', '    const/4 v0, 0x0\n    invoke-static', 1)),
   ('Other', '.class LOther;\n.field public drift:I\n'),
   (core.FACADE, after[core.FACADE].replace('unchanged()V', 'drift()V')),
  ]
  for owner, value in mutations:
   with self.subTest(owner=owner), self.assertRaises(ValueError):
    core.static_gate(before, dict(after, **{owner: value}))
 def test_sourcebean_body_delta_passes_but_abi_and_other_owner_drift_fail(self):
  before, after = static_trees()
  result = core.static_gate(before, after)
  self.assertIn(core.SOURCE_BEAN, result['changedExistingOwners'])
  self.assertEqual(core.sourcebean_abi(before[core.SOURCE_BEAN]), core.sourcebean_abi(after[core.SOURCE_BEAN]))
  source = after[core.SOURCE_BEAN]
  nl = chr(10)
  mutations = [source.replace('api:Ljava/lang/String;', 'api:I', 1),
               source.replace('getHide()I', 'getHide()J', 1),
               source.replace('.class public L', '.class final L', 1),
               source.replace('.super Ljava/lang/Object;' + nl, '.super Ljava/lang/Object;' + nl + '.annotation runtime LDrift;' + nl + '.end annotation' + nl, 1),
               source + '.field public extra:I' + nl, source + fake_method('extra()V')]
  for value in mutations:
   with self.subTest(value=value[:80]), self.assertRaises(ValueError):
    core.static_gate(before, dict(after, **{core.SOURCE_BEAN: value}))
  with self.assertRaisesRegex(ValueError, 'Non-target class changed'):
   core.static_gate(before, dict(after, Other=after['Other'] + '.field public drift:I' + nl))
  with self.assertRaisesRegex(ValueError, 'owner addition'):
   core.static_gate(before, dict(after, Unexpected='.class LUnexpected;' + nl))

 def test_history_contract_reports_sourcebean_body_delta_and_rejects_abi_drift(self):
  _, history_reference, candidate = history_trees()
  final = dict(candidate, **{core.SOURCE_BEAN: sourcebean_smali('0x2')})
  report = history_contract.static_gate(history_reference, final)
  self.assertTrue(report['sourceBeanOwnerChanged'])
  self.assertTrue(report['sourceBeanAbiPreserved'])
  broken = dict(final, **{core.SOURCE_BEAN: final[core.SOURCE_BEAN].replace('api:Ljava/lang/String;', 'api:I', 1)})
  with self.assertRaisesRegex(ValueError, 'SourceBean ABI/metadata changed'):
   history_contract.static_gate(history_reference, broken)

 def test_vodinfo_four_methods_are_allowed_but_abi_and_other_methods_rejected(self):
  before, after = static_trees()
  mutated = dict(after, **{core.VODINFO: vodinfo_smali(changed_vodinfo_bodies())})
  result = core.static_gate(before, mutated)
  self.assertEqual(result['status'], 'PASS')
  self.assertIn(core.VODINFO, result['changedExistingOwners'])
  self.assertTrue(result['vodInfoOwnerChanged'])
  self.assertEqual(result['vodInfoChangedMethods'], sorted(core.VODINFO_METHODS))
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
   vodinfo_smali() + fake_method('extra()V'),
  ]
  for value in bad:
   with self.subTest(value=value[:80]), self.assertRaises(ValueError):
    core.static_gate(before, dict(after, **{core.VODINFO: value}))

 def test_history_projection_allows_vodinfo_and_records_it_separately(self):
  before, history, candidate = history_trees()
  mutated = dict(candidate, **{core.VODINFO: vodinfo_smali(changed_vodinfo_bodies())})
  projected, result = core.history_static_projection(before, history, mutated)
  self.assertEqual(result['status'], 'PASS')
  self.assertEqual(result['comparedExistingClassCount'], 511)
  self.assertEqual(result['nonTargetOwnerCount'], 509)
  self.assertEqual(result['finalClassCount'], 512)
  self.assertTrue(result['vodInfoOwnerChanged'])
  self.assertEqual(result['vodInfoChangedMethods'], sorted(core.VODINFO_METHODS))
  self.assertTrue(result['vodInfoChangedMethodsWithinContract'])
  self.assertIn(core.VODINFO, result['changedExistingOwners'])
  self.assertEqual(projected[core.VODINFO], history[core.VODINFO])
  self.assertEqual(core.static_gate(before, projected)['status'], 'PASS')
  baseline = history_contract.static_gate(history, candidate)
  history_result = history_contract.static_gate(history, mutated)
  self.assertEqual(history_result['status'], 'PASS')
  self.assertEqual(history_result['nonTargetOwnerCount'], baseline['nonTargetOwnerCount'])
  self.assertNotIn(core.VODINFO, history_result['changedExistingOwners'])
  self.assertTrue(history_result['vodInfoOwnerChanged'])
  self.assertEqual(history_result['vodInfoChangedMethods'], sorted(core.VODINFO_METHODS))
  self.assertTrue(history_result['vodInfoChangedMethodsWithinContract'])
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
   vodinfo_smali() + fake_method('extra()V'),
  ]
  for value in bad:
   with self.subTest(value=value[:80]), self.assertRaises(ValueError):
    core.history_static_projection(before, history, dict(mutated, **{core.VODINFO: value}))
   with self.subTest(value=value[:80]), self.assertRaises(ValueError):
    history_contract.static_gate(history, dict(mutated, **{core.VODINFO: value}))

 def test_missing_helper_and_unexpected_owner_fail(self):

  before, after = static_trees()
  after.pop(core.STORE)
  with self.assertRaises(ValueError): core.static_gate(before, after)
  before, after = static_trees()
  after[core.STORE + '$Shadow'] = 'unexpected'
  with self.assertRaises(ValueError): core.static_gate(before, after)
 def test_clock_normalizes_only_observed_insertion_values(self):
  obs = dict(origins=['actual'], steps=[dict(window=[100, 110], stack=['raw stack'], exception=None,
      events=[dict(kind='dao.insert', fields=dict(updateTime=105))],
      snapshot=dict(rows=[dict(updateTime=105), dict(updateTime=17)]), sql=[])] )
  result = core.normalize(obs)
  self.assertEqual(result['steps'][0]['snapshot']['rows'], [dict(updateTime=core.NOW), dict(updateTime=17)])
  self.assertEqual(obs['steps'][0]['events'][0]['fields']['updateTime'], 105)
  obs['steps'][0]['events'][0]['fields']['updateTime'] = 99
  with self.assertRaisesRegex(ValueError, 'clock outside'): core.normalize(obs)
 def test_resolved_jvm_launch_and_deadline_cleanup(self):
  (self.root / 'logs').mkdir()
  runner = core.Runner({'tools': {'java': Path('/usr/bin/java')}}, self.root)
  process = Mock(returncode=0)
  process.communicate.return_value = ('ok', None)
  with patch.object(core.subprocess, 'Popen', return_value=process) as launch:
   self.assertEqual(runner.run(['/usr/bin/java', '-version'], 'launch'), 'ok')
   self.assertEqual(launch.call_args.args[0][0], str(Path('/usr/bin/java').resolve()))
   self.assertTrue(launch.call_args.kwargs['start_new_session'])
  process = Mock(returncode=-9, pid=3344)
  process.communicate.side_effect = [subprocess.TimeoutExpired('java', 180), ('timeout evidence', None)]
  with patch.object(core.subprocess, 'Popen', return_value=process), patch.object(core.os, 'killpg') as kill:
   with self.assertRaisesRegex(ValueError, 'timeout'): runner.run(['/usr/bin/java'], 'timeout')
   kill.assert_called_once_with(3344, core.signal.SIGKILL)
  self.assertTrue(runner.commands[-1]['timedOut'])
 def test_cli_bad_reference_keeps_failure_report(self):
  reference, candidate = self.root / 'reference.dex', self.root / 'candidate.dex'
  reference.write_bytes(b'not frozen')
  candidate.write_bytes(b'candidate')
  report = self.root / 'report.json'
  with self.assertRaisesRegex(ValueError, 'Reference core identity'):
   core.main(['--reference-core',str(reference),'--candidate-core',str(candidate),'--work',str(self.root / 'work'),'--report',str(report)])
  result = json.loads(report.read_text())
  self.assertEqual(result['status'], 'FAIL')
  self.assertIn('sha256', result['candidateCore'])
  self.assertNotIn('historySource', result)
  self.assertNotIn('historyReferenceDexSha256', result)
 def test_history_projection_preserves_default_gate_and_original_candidate(self):
  before, history, candidate = history_trees()
  untouched = copy.deepcopy(candidate)
  with self.assertRaises(ValueError): core.static_gate(before, candidate)
  mutated = dict(candidate, **{core.SOURCE_BEAN: sourcebean_smali('0x2')})
  mutated_projection, mutated_result = core.history_static_projection(before, history, mutated)
  self.assertEqual(mutated_projection[core.SOURCE_BEAN], mutated[core.SOURCE_BEAN])
  self.assertNotEqual(mutated_projection[core.SOURCE_BEAN], history[core.SOURCE_BEAN])
  self.assertTrue(mutated_result['sourceBeanOwnerChanged'])
  self.assertEqual(core.static_gate(before, mutated_projection)['status'], 'PASS')
  projected, result = core.history_static_projection(before, history, candidate)
  self.assertEqual(result['status'], 'PASS')
  self.assertEqual(result['comparedExistingClassCount'], 511)
  self.assertEqual(result['nonTargetOwnerCount'], 509)
  self.assertEqual(result['facadeUnchangedMethodCount'], 12)
  self.assertFalse(result['sourceBeanOwnerChanged'])
  self.assertTrue(result['sourceBeanAbiPreserved'])
  self.assertEqual(result['historyHelperChangedMethods'],
                   {core.HISTORYHELPER: ['setSearchHistory(Ljava/lang/String;)V']})
  self.assertTrue(result['historyHelperWithinContract'])
  self.assertNotIn(core.SOURCE_BEAN, result['changedExistingOwners'])
  self.assertEqual(projected, history)
  self.assertIsNot(projected, candidate)
  self.assertEqual(candidate, untouched)
  self.assertEqual(core.static_gate(before, projected)['status'], 'PASS')
  self.assertEqual(core.static_gate(before, before, calibration=True)['status'], 'PASS')
 def test_history_helper_migration_is_bounded_to_the_reviewed_method_set(self):
  before, history, candidate = history_trees()
  helper = candidate[core.HISTORYHELPER]
  allowed = helper.replace(fake_method('getApiLineName(Ljava/lang/String;)Ljava/lang/String;'),
                           fake_method('getApiLineName(Ljava/lang/String;)Ljava/lang/String;',
                                       body='    const/4 v0, 0x0\n    return-object v0\n    nop'))
  result = core.history_static_projection(before, history, dict(candidate, **{core.HISTORYHELPER: allowed}))
  self.assertTrue(result[1]['historyHelperWithinContract'])
  for value in (helper.replace('.field public static final', '.field private static final'),
                helper + fake_method('surprise()V', 'public static')):
   with self.subTest(value=value[:60]), self.assertRaises(ValueError):
    core.history_static_projection(before, history, dict(candidate, **{core.HISTORYHELPER: value}))
 def test_history_gate_rejects_non_target_and_facade_metadata_changes(self):
  before, history, candidate = history_trees()
  changes = [('Other', candidate['Other'] + '.field public drift:I\n'),
             (core.FACADE, candidate[core.FACADE].replace('fixed0()V', 'changed0()V')),
             (core.FACADE, candidate[core.FACADE].replace('public abstract', 'public final', 1)),
             (core.FACADE, candidate[core.FACADE].replace('unchanged()V\n', 'unchanged()V\n    const/4 v0, 0x1\n', 1)),
             (core.STORE, candidate[core.STORE].replace('return-void', 'throw p0', 1))]
  for owner, value in changes:
   with self.subTest(owner=owner), self.assertRaises(ValueError):
    core.history_static_projection(before, history, dict(candidate, **{owner: value}))
 def test_history_model_abi_source_annotations_and_duplicate_methods_fail(self):
  before, history, candidate = history_trees()
  original = candidate[core.HISTORY_MODEL]
  changes = [original.replace('private id:I', 'public id:I'), original.replace('updateTime:J', 'updateTime:I'),
             original.replace('.source "SourceFile"', '.source "Changed"'),
             original.replace('.method public getId()I', '.method private getId()I'),
             original.replace('Ljava/io/Serializable;', 'Ljava/lang/Cloneable;'),
             original.replace('getId()I\n', 'getId()I\n    .annotation runtime LAdded;\n    .end annotation\n', 1),
             original + fake_method('setId(I)V', 'public')]
  for value in changes:
   with self.subTest(value=value), self.assertRaises(ValueError):
    core.history_static_projection(before, history, dict(candidate, **{core.HISTORY_MODEL: value}))
 def test_history_store_exact_members_flags_and_single_added_owner(self):
  before, history, candidate = history_trees()
  helper = candidate[core.HISTORY_STORE]
  changes = [helper.replace('private constructor', 'public constructor'),
             helper.replace('.method public static', '.method public', 1),
             helper.replace('.super Ljava/lang/Object;', '.super LOther;'),
             helper + '.field public state:I\n', helper + '.implements LOther;\n',
             helper + '.annotation runtime LAdded;\n.end annotation\n',
             helper + fake_method('surprise()V')]
  for value in changes:
   with self.subTest(value=value), self.assertRaises(ValueError):
    core.history_static_projection(before, history, dict(candidate, **{core.HISTORY_STORE: value}))
  for changed in (dict(candidate, **{core.HISTORY_STORE + '$1': 'nested'}),
                  {owner: text for owner, text in candidate.items() if owner != core.HISTORY_STORE},
                  {owner: text for owner, text in candidate.items() if owner != 'Other'}):
   with self.assertRaises(ValueError): core.history_static_projection(before, history, changed)
 def test_history_object_and_void_wrapper_skeletons_are_strict(self):
  before, history, candidate = history_trees()
  facade = candidate[core.FACADE]
  changes = [facade.replace('move-result-object p0\n    return-object p0', 'return-void'),
             facade.replace('return-object p0', 'return-object p1'),
             facade.replace('move-result-object p0\n    return-object p0', 'move-result-object p99\n    return-object p99'),
             facade.replace('.registers 3', '.registers 2'),
             facade.replace('{p0, p1, p2}', '{p1, p0, p2}'),
             facade.replace('move-result-object p0', 'const/4 v0, 0x0\n    move-result-object p0')]
  for value in changes:
   with self.subTest(value=value), self.assertRaises(ValueError):
    core.history_static_projection(before, history, dict(candidate, **{core.FACADE: value}))
 def test_history_gate_checks_reference_as_collection_baseline_before_projection(self):
  before, history, candidate = history_trees()
  broken = dict(history, Other=history['Other'] + '.field public drift:I\n')
  with self.assertRaises(ValueError): core.history_static_projection(before, broken, candidate)
  with self.assertRaisesRegex(ValueError, 'reference owner set'):
   core.history_static_projection(before, {owner: text for owner, text in history.items() if owner != 'Other'}, candidate)
 def test_cli_bad_history_reference_fails_before_tools_and_keeps_report(self):
  reference, candidate, history = (self.root / (name + '.dex') for name in ('reference', 'candidate', 'history'))
  reference.write_bytes(b'old reference fixture')
  candidate.write_bytes(b'new final fixture')
  history.write_bytes(b'wrong history fixture')
  report = self.root / 'bad-history.json'
  with patch.object(core, 'REFERENCE_SHA', core.sha(reference)), patch.object(core, 'check_tools') as tools:
   with self.assertRaisesRegex(ValueError, 'History reference identity'):
    core.main(['--reference-core', str(reference), '--candidate-core', str(candidate),
               '--history-reference', str(history), '--work', str(self.root / 'bad-history-work'), '--report', str(report)])
   tools.assert_not_called()
  self.assertEqual(json.loads(report.read_text())['status'], 'FAIL')
 def test_cli_history_static_projection_never_replaces_dynamic_candidate_tree(self):
  before, history, candidate_tree = history_trees()
  original = copy.deepcopy(candidate_tree)
  reference, candidate, history_path = (self.root / (name + '.dex') for name in ('old', 'final', 'history'))
  for path in (reference, candidate, history_path): path.write_bytes(path.name.encode())
  report_path = self.root / 'original-tree.json'
  java = self.root / 'java'
  java.write_bytes(b'java fixture')
  fake = Mock()
  fake.java, fake.tools, fake.commands = java, {'javac': java, 'java': java}, []
  fake.all.side_effect = lambda path, *args: {reference: before, candidate: candidate_tree, history_path: history}[path]
  seen = []
  class StopReplay(Exception): pass
  def actual(tree, destination, label):
   seen.append((label, tree))
   if label == 'candidate': raise StopReplay('captured final candidate')
   return dict(jar=self.root / 'old.jar', owners=[], origin={})
  fake.actual.side_effect = actual
  settings = dict(dex2jarLibraries=self.root, libraries={'json': self.root / 'json.jar'})
  build = Mock()
  build.load_settings.return_value = settings
  with patch.object(core, 'REFERENCE_SHA', core.sha(reference)), patch.object(core, 'HISTORY_REFERENCE_SHA', core.sha(history_path)), \
       patch.object(core, 'load', return_value=build), patch.object(core, 'check_tools', return_value={}), \
       patch.object(core, 'Runner', return_value=fake), patch.object(core, 'storage_contract', return_value=(DDL, {})), \
       patch.object(core, 'sql_probes', return_value={'status':'PASS'}):
   with self.assertRaisesRegex(StopReplay, 'captured final candidate'):
    core.main(['--reference-core', str(reference), '--candidate-core', str(candidate), '--history-reference', str(history_path),
               '--work', str(self.root / 'replay-work'), '--report', str(report_path)])
  self.assertIs(seen[-1][1], candidate_tree)
  self.assertEqual(candidate_tree, original)
  report = json.loads(report_path.read_text())
  self.assertEqual(report['historyBaseline']['status'], 'PASS')
  self.assertEqual(report['historySource']['dynamicCandidateDexSha256'], core.sha(candidate))
  self.assertTrue(report['historySource']['staticProjectionOnly'])
  self.assertFalse(report['historySource']['dynamicCandidateUnmodified'])
 def test_cli_history_success_and_input_reread_keep_dynamic_claim_honest(self):
  before, history, candidate_tree = history_trees()
  for mutate in ('none', 'history', 'candidate'):
   with self.subTest(mutate=mutate):
    directory = self.root / mutate
    directory.mkdir()
    reference, candidate, history_path = (directory / (name + '.dex') for name in ('old', 'final', 'history'))
    for path in (reference, candidate, history_path): path.write_bytes(path.name.encode())
    candidate_sha, history_sha = core.sha(candidate), core.sha(history_path)
    java = directory / 'java'
    java.write_bytes(b'java fixture')
    fake = Mock()
    fake.java, fake.tools, fake.commands = java, {'javac': java, 'java': java}, []
    fake.all.side_effect = lambda path, *args: {reference: before, candidate: candidate_tree, history_path: history}[path]
    fake.actual.return_value = dict(jar=directory / 'actual.jar', owners=[], origin={},
                                   selectedDexSha256='fixture-selected', actualJarSha256='fixture-jar')
    build = Mock()
    build.load_settings.return_value = dict(dex2jarLibraries=directory, libraries={'json': directory / 'json.jar'})
    def execute(runner, actual, adapter, classes, cases, label, contract, fixtures_root):
     if label == 'candidate' and mutate != 'none':
      (history_path if mutate == 'history' else candidate).write_bytes(b'changed during replay')
     return dict(failures=[{'fixture':'negative-detected'}] if label.startswith('mutant-') else [],
                 normalized=[], observations='mock-observations')
    report_path = directory / 'report.json'
    with patch.object(core, 'REFERENCE_SHA', core.sha(reference)), patch.object(core, 'HISTORY_REFERENCE_SHA', history_sha), \
         patch.object(core, 'load', return_value=build), patch.object(core, 'check_tools', return_value={}), \
         patch.object(core, 'Runner', return_value=fake), patch.object(core, 'storage_contract', return_value=(DDL, {})), \
         patch.object(core, 'sql_probes', return_value={'status':'PASS'}), patch.object(core, 'mutation', return_value=before), \
         patch.object(core, 'prepare_fixtures', return_value=([{'name':'empty-insert','ops':[{}]}], [])), \
         patch.object(core, 'execute', side_effect=execute):
     args = ['--reference-core', str(reference), '--candidate-core', str(candidate), '--history-reference', str(history_path),
             '--work', str(directory / 'work'), '--report', str(report_path)]
     if mutate == 'none': self.assertEqual(core.main(args), 0)
     else:
      with self.assertRaisesRegex(ValueError, 'changed during replay'): core.main(args)
    report = json.loads(report_path.read_text())
    self.assertEqual(report['historyReferenceDexSha256'], history_sha)
    self.assertEqual(report['historySource']['dynamicCandidateDexSha256'], candidate_sha)
    self.assertTrue(report['historySource']['staticProjectionOnly'])
    self.assertEqual(report['historySource']['dynamicCandidateUnmodified'], mutate == 'none')
    self.assertEqual(report['status'], 'PASS' if mutate == 'none' else 'FAIL')
    self.assertEqual(len(report['negativeControls']), 5)
 def test_existing_cli_work_is_not_reused(self):
  work = self.root / 'work'
  work.mkdir()
  with self.assertRaisesRegex(ValueError, 'must be new'):
   core.main(['--reference-core','reference','--candidate-core','candidate','--work',str(work),'--report',str(self.root / 'report.json')])


if __name__ == '__main__':
 unittest.main()

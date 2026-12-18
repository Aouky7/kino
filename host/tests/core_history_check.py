#!/usr/bin/env python3
"""Independent history replay against complete classes selected from actual core DEX.

The SQL process is a disposable Room-v2-shaped contract probe; it is not Android
Room or a DAO_Impl. Target history classes are never compiled from Java.
"""
from __future__ import annotations
import argparse, copy, hashlib, importlib.util, json, os, re, shutil, signal, subprocess, sys, tempfile, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compatibility_check as compat
import core_history_adapters as adapters
import core_history_sqlite as sql
import core_history_contract as contract

require, sha = compat.require, compat.sha
P = 'com/github/tvbox/osc/cache/'
RDM = P + 'RoomDataManger'
RECORD = P + 'VodRecord'
DAO = P + 'VodRecordDao'
SYNTHETICS = (P + '$$ExternalSynthetic$kp$113ec91f8c0326b50903821e102e6c9f',
              P + '$$ExternalSynthetic$kp$c63fa0ff873f0af69e07720813413a61')
NESTED = tuple(P + 'RoomDataManger$' + str(i) for i in range(1, 5))
VODINFO = 'com/github/tvbox/osc/bean/VodInfo'
STORE = P + 'VodHistoryStore'
TARGETS = (RDM, RECORD, DAO, *NESTED, *SYNTHETICS, VODINFO)
WRAPPERS = {
    'getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/VodInfo;',
    'saveHistory(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'removeSameNameVodRecords(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
}
HISTORY_SOURCE = ['host/tests/core_history_check.py', 'host/tests/core_history_sqlite.py',
                  'host/tests/core_history_adapters.py', 'host/tests/core_history_jvm/HistoryBridge.java',
                  'host/tests/core_history_jvm/HistoryHarness.java']
NEGATIVE_NAMES = ['history-drop-playback-json-field', 'history-ignore-history-merge',
                  'history-collapse-api-source-vod-key', 'history-delete-same-name-across-source',
                  'history-propagate-caught-json-error', 'history-null-to-empty']


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


def blocks(text):
    return {x.splitlines()[0].rsplit(' ', 1)[-1]: x for x in compat.METHODS.findall(text)}


def decls(text): return [x.splitlines()[0] for x in compat.METHODS.findall(text)]


def read_tree(tree):
    return {p.relative_to(tree).with_suffix('').as_posix(): p.read_text() for p in tree.rglob('*.smali')}


def copy_owner(tree, owner, out):
    require(owner in tree, 'Missing actual target/dependency: ' + owner)
    path = out / (owner + '.smali'); path.parent.mkdir(parents=True, exist_ok=True); path.write_text(tree[owner])


def ddl():
    return [
        'CREATE TABLE IF NOT EXISTS `cache` (`key` TEXT NOT NULL, `data` BLOB, PRIMARY KEY(`key`))',
        'CREATE TABLE IF NOT EXISTS `vodRecord` (`id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, `vodId` TEXT, `updateTime` INTEGER NOT NULL, `sourceKey` TEXT, `dataJson` TEXT, `apiUrl` TEXT)',
        'CREATE UNIQUE INDEX IF NOT EXISTS `index_vodRecord_apiUrl_sourceKey_vodId` ON `vodRecord` (`apiUrl`, `sourceKey`, `vodId`)',
        'CREATE TABLE IF NOT EXISTS `vodCollect` (`id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, `vodId` TEXT, `updateTime` INTEGER NOT NULL, `sourceKey` TEXT, `name` TEXT, `pic` TEXT)',
        'CREATE TABLE IF NOT EXISTS room_master_table (id INTEGER PRIMARY KEY,identity_hash TEXT)',
        "INSERT OR REPLACE INTO room_master_table (id,identity_hash) VALUES(42, '" + sql.IDENTITY + "')",
    ]


def row(i=0, api='api', source='source', vod='vod', name='Name', position=17, duration=99,
        data='__default__', update=1):
    if data == '__default__':
        data = json.dumps({'id': vod, 'name': name, 'pic': 'pic', 'playPosition': position,
                           'totalDuration': duration, 'playFlag': 'flag', 'playIndex': 2,
                           'watchedEpisodeName': 'Ep', 'watchedEpisodeIndex': 1,
                           'watchedEpisodeCount': 3, 'playNote': 'note'}, ensure_ascii=False, separators=(',', ':'))
    return dict(id=i, vodId=vod, updateTime=update, sourceKey=source, dataJson=data, apiUrl=api)


def fixtures(root):
    root.mkdir(parents=True, exist_ok=False)
    cases = []
    def add(name, entry, initial=(), info=None, api='api', source='source', vod='vod', merge=False, **kw):
        defaults = dict(id=vod, name='Name', pic='pic', playPosition=17, totalDuration=99,
                        playFlag='flag', playIndex=2, watchedEpisodeName='Ep', watchedEpisodeIndex=1,
                        watchedEpisodeCount=3, playNote='note')
        info = dict(defaults, **(info or {}))
        path = root / (name + '.sqlite')
        sql.create_fixture(path, ddl(), initial)
        cases.append(dict(name=name, entry=entry, db=str(path), initial=list(initial), info=info,
                          apiUrl=api, sourceKey=source, vodId=vod, merge=merge, **kw))
    add('save-empty', 'save')
    add('save-refresh-preserves-id-api', 'save', [row(41, update=8)], api='api', source='source', vod='vod')
    add('save-null-keys', 'save', api=None, source=None, vod=None, info={'id': None, 'name': 'Null', 'pic': None,
        'playPosition': 0, 'totalDuration': 0, 'playFlag': None, 'playIndex': 0, 'watchedEpisodeName': None,
        'watchedEpisodeIndex': 0, 'watchedEpisodeCount': 0, 'playNote': None})
    add('save-merge-on', 'save', [row(3, source='other', vod='old', name='Name')], merge=True)
    add('get-playback-extremes', 'get', [row(4, position=9223372036854775807, duration=-9223372036854775808)])
    add('get-null-json', 'get', [row(5, data=None)], info={'id':'vod','name':'Name'})
    add('get-empty-json', 'get', [row(5, data='')], info={'id':'vod','name':'Name'})
    add('get-invalid-json', 'get', [row(5, data='{bad')], info={'id':'vod','name':'Name'})
    add('get-name-null', 'get', [row(5, data='{"id":"vod"}')], info={'id':'vod','name':'Name'})
    add('remove-same-name', 'remove', [row(1, source='other', vod='old', name=' Name '), row(2, source='source', vod='vod', name='Name'), row(3, source='other', vod='keep', name='Other')])
    add('remove-empty-name', 'remove', [row(1, source='other', vod='old', name='Name')], info={'id':'vod','name':'   '})
    add('remove-bad-row-continues', 'remove', [row(1, source='other', vod='bad', data='{bad'), row(2, source='other', vod='ok', name='Name'), row(3, source='other', vod='keep', name='Other')])
    add('save-merge-off', 'save', [row(3, source='other', vod='old')])
    add('save-api-source-isolation', 'save', [row(1, api='other'), row(2, source='other'), row(3, vod='other')])
    add('save-merge-api-isolation', 'save', [row(1, api='other'), row(2, source='other'), row(3, vod='other', name='Different')], merge=True)
    add('save-unicode-extreme', 'save', info=dict(name='剧集🧩Ω', playPosition=9223372036854775807,
                                               totalDuration=-9223372036854775808))
    add('get-missing', 'get')
    add('get-empty-name', 'get', [row(5, name='')])
    add('get-json-null', 'get', [row(5, data='null')])
    add('get-json-array', 'get', [row(5, data='[]')])
    add('remove-null-json', 'remove', [row(1, source='other', data=None), row(2, vod='other')])
    add('remove-null-name', 'remove', [row(1)], info={'name': None})
    add('save-null-info', 'save', nullInfo=True)
    add('remove-null-info', 'remove', [row(1)], nullInfo=True)
    for entry, stages in [('save', ('getDB', 'getDAO', 'hawk.get', 'dao.get', 'dao.insert')),
                          ('get', ('getDB', 'getDAO', 'dao.get')),
                          ('remove', ('dao.getAll', 'dao.delete.entity'))]:
        for stage in stages:
            add('failure-' + entry + '-' + stage, entry,
                [row(1, source='other', vod='one'), row(2, source='other', vod='two')], failStage=stage)
    for mask in range(1, 8):
        add('save-null-mask-' + str(mask), 'save', api=None if mask & 1 else 'api',
            source=None if mask & 2 else 'source', vod=None if mask & 4 else 'vod')
    import sqlite3
    for case in cases:
        with sqlite3.connect(case['db']) as db:
            db.row_factory = sqlite3.Row
            case['baseline'] = sql.snapshot(db)
    require(len({case['name'] for case in cases}) == len(cases), 'Duplicate history fixture name')
    return cases


class Runner:
    def __init__(self, settings, work):
        self.settings, self.work, self.commands = settings, work, []
        self.tools, self.env = settings['tools'], dict(os.environ)
        java = Path(self.tools['java']).resolve(); java_home = java.parent.parent
        self.java = java; self.env.update(JAVA_HOME=str(java_home), PATH=str(java.parent) + os.pathsep + os.environ.get('PATH', ''), TMPDIR=str(work / 'tmp'), PYTHONDONTWRITEBYTECODE='1', JAVA_TOOL_OPTIONS='-Djava.io.tmpdir="'+str(work/'tmp')+'"', LD_LIBRARY_PATH=str(java_home/'lib')+os.pathsep+str(java_home/'lib/server')+os.pathsep+os.environ.get('LD_LIBRARY_PATH',''))
        self.env.pop('_JAVA_OPTIONS', None); self.env.pop('JDK_JAVA_OPTIONS', None)
    def run(self, args, label, expected=0):
        args = list(map(str, args))
        label = str(len(self.commands)) + '-' + label
        process = subprocess.Popen(args, cwd=ROOT, env=self.env, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True,
                                   preexec_fn=compat.cpu_limit)
        timed_out = False
        try:
            output, _ = process.communicate(timeout=compat.COMMAND_SECONDS)
        except (subprocess.TimeoutExpired, BaseException) as error:
            os.killpg(process.pid, signal.SIGKILL)
            output, _ = process.communicate()
            if not isinstance(error, subprocess.TimeoutExpired):
                raise
            timed_out = True
        log = self.work / 'logs' / (label + '.log')
        log.write_text('$ ' + repr(args) + '\n' + output + '\n[exit code: ' + str(process.returncode) + ']\n')
        self.commands.append(dict(label=label, exitCode=process.returncode, log=str(log), timedOut=timed_out))
        print(label + ': exit ' + str(process.returncode), flush=True)
        require(not timed_out and process.returncode == expected, 'Command failed: ' + label + '; see ' + str(log))
        return output
    def disassemble(self, dex, out, label, classes=None):
        args=[self.tools['baksmali'],'disassemble',dex,'-o',out,'-j','2']
        if classes: args[2:2]=['--classes',','.join('L'+x+';' for x in classes)]
        self.run(args,label); return read_tree(Path(out))
    def convert(self, tree, out, label):
        dex=out/'selected.dex'; self.run([self.tools['smali'],'assemble',tree,'-o',dex,'-j','1'],label+'-smali')
        converted=out/'converted.jar'; self.run([self.tools['bash'],self.tools['dex2jar'],'--force','-o',converted,dex],label+'-dex2jar')
        frame=out/'actual.jar'; self.run([self.java,'-cp',self.frame_cp,'FrameFix',converted,frame],label+'-frames'); return frame


def extract_gson(runner, apk, out):
    out.mkdir(parents=True, exist_ok=False)
    dex = out / 'classes2.dex'
    with zipfile.ZipFile(apk) as archive:
        dex.write_bytes(archive.read('classes2.dex'))
    classes = [line.strip().rstrip(';').lstrip('L') for line in runner.run([runner.tools['baksmali'],'list','classes',str(dex)],'list-gson').splitlines() if line.startswith('Lcom/google/gson/')]
    require(classes, 'No actual Gson classes found in host classes2.dex')
    tree=out/'smali'; tree.mkdir(parents=True); runner.disassemble(str(dex),tree,'gson-all',classes)
    return runner.convert(tree,out,'gson')


def actual(runner, dex, out):
    out.mkdir(parents=True, exist_ok=False)
    if isinstance(dex, dict):
        all_classes = dex
    else:
        all_tree=out/'all-smali'; all_classes=runner.disassemble(dex,all_tree,'core-all')
    tree=out/'smali'; tree.mkdir(parents=True)
    selected = (*TARGETS, *(owner for owner in all_classes
                 if owner.startswith(VODINFO + '$') or owner.startswith('com/github/tvbox/osc/bean/Movie')),
                 *((STORE,) if STORE in all_classes else ()))
    for owner in selected: copy_owner(all_classes,owner,tree)
    jar=runner.convert(tree,out,'core')
    origins={owner:dict(smaliPath=str(tree/(owner+'.smali')),smaliSha256=sha(tree/(owner+'.smali')),methodDeclarations=decls(all_classes[owner]),fullClassUntrimmed=True) for owner in selected}
    with zipfile.ZipFile(jar) as z:
        for owner in selected: origins[owner]['classBytecodeSha256']=hashlib.sha256(z.read(owner+'.class')).hexdigest()
    return dict(jar=jar,owners=list(selected),origin=origins,actualJarSha256=sha(jar),selectedDexSha256=sha(out/'selected.dex'),allClasses=all_classes)


def compile_adapters(runner, actual_side, work, gson_jar, json_jar):
    src=work/'adapter-src'; src.mkdir()
    for name,text in adapters.SOURCES.items():
        path=src/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(text)
    out=work/'adapter-classes'; out.mkdir()
    cp=os.pathsep.join([str(actual_side['jar']),str(gson_jar),str(json_jar)])
    runner.run([runner.tools['javac'],'--release','8','-encoding','UTF-8','-cp',cp,'-d',out,*sorted(src.rglob('*.java')),HERE/'core_history_jvm/HistoryBridge.java'],'compile-adapters')
    jar=work/'adapters.jar'
    with zipfile.ZipFile(jar,'w') as z:
        for p in sorted(out.rglob('*.class')): z.write(p,p.relative_to(out).as_posix())
    return jar


def normalize(obs):
    out=copy.deepcopy(obs)
    for step in out:
        step.pop('stack',None); step.pop('window',None)
        for ev in step.get('events',[]):
            if ev.get('kind')=='dao.insert': ev.get('fields',{}).pop('updateTime',None)
    return out


def run_side(runner, side, adapters_jar, gson_jar, android_jar, json_jar, cases, work, python):
    work.mkdir(parents=True, exist_ok=False)
    isolated=[]
    for case in cases:
        current=dict(case); db=work/(case['name']+'.sqlite'); shutil.copyfile(case['db'],db); current['db']=str(db); isolated.append(current)
    fixtures=work/'fixtures.json'; fixtures.write_text(json.dumps(isolated,ensure_ascii=False)+'\n')
    owners=work/'owners.json'; owners.write_text(json.dumps(side['owners'])+'\n')
    out=work/'observations.json'; contract=json.dumps({'get':sql.GET,'all':sql.ALL,'insert':sql.INSERT,'deleteId':sql.DELETE_ID,'deleteKey':sql.DELETE_KEY,'deleteAll':sql.DELETE_ALL})
    cp=os.pathsep.join([str(runner.work/'harness-classes'),str(json_jar)])
    runner.run([runner.java,'-ea','-Xmx768m','-cp',cp,'HistoryHarness',side['jar'],adapters_jar,gson_jar,android_jar,json_jar,fixtures,out,owners,python,HERE/'core_history_sqlite.py',contract,''], 'history-jvm')
    return json.loads(out.read_text()), out


def sqlite_probe(work):
    path=work/'sqlite-contract.sqlite'; sql.create_fixture(path,ddl())
    db=__import__('sqlite3').connect(path, isolation_level=None); db.row_factory=__import__('sqlite3').Row
    before=sql.snapshot(db); checks=[]
    def ck(name,a,e): require(a==e,'SQLite history contract failed: '+name); checks.append(dict(name=name,actual=a,expected=e))
    db.execute(sql.INSERT,(0,'v',17,'s','{"id":"v"}','api')); ck('insert',len(db.execute(sql.GET,('api','s','v')).fetchall()),1)
    db.execute(sql.INSERT,(9,'v2',-1,'s','{"id":"old"}','api'))
    db.execute(sql.INSERT,(9,'v2',-1,'s','{"id":"v2"}','api')); ck('replace-id',db.execute('select dataJson from vodRecord where id=9').fetchone()[0],'{"id":"v2"}')
    ck('ordering',[r[0] for r in db.execute(sql.ALL,('api',2147483647))],[1,9])
    db.execute('BEGIN'); db.execute(sql.DELETE_ID,(9,)); db.execute('ROLLBACK'); ck('rollback',len(db.execute('select * from vodRecord').fetchall()),2)
    after=sql.snapshot(db); ck('version',after['userVersion'],2); ck('identity',after['identity'],before['identity']); ck('collection-sentinel',after['collection'],before['collection']); db.close()
    return dict(status='PASS',evidenceType='SQLite SQL-contract probe',actualDaoImplExecuted=False,sqliteVersion=__import__('sqlite3').sqlite_version,database=str(path),sha256=sha(path),checks=checks)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('reference-core', 'candidate-core', 'work', 'report'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--expected-reference-sha256',
                        help='Expected reference core SHA-256; overrides the frozen constants for phase-2 replay')
    args = parser.parse_args(argv)
    ref, can, work, report = (getattr(args, name).resolve()
                              for name in ('reference_core', 'candidate_core', 'work', 'report'))
    require(not work.exists() and not report.exists(), 'Work and report must be new')
    require(work != report and work not in report.parents and report not in work.parents,
            'Work/report must be disjoint')
    require(report not in (ref, can) and all(work != path and work not in path.parents for path in (ref, can)),
            'Outputs overlap history input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    result = dict(status='FAIL', deviceTestsExecuted=False, actualDaoImplExecuted=False,
                  AndroidRoomLiveDataFlowCompose=dict(status='NOT_RUN'),
                  finalContainerReadback=dict(status='NOT_RUN', owner='lead/release13'),
                  independentExpected=dict(status='NOT_RUN'), differential=dict(status='NOT_RUN'),
                  nonTargetPreservation=dict(status='NOT_RUN'), negativeControls=dict(status='NOT_RUN'),
                  negativeControlResults=[], boundaries=[
                      'Complete target classes and selected model dependencies come from actual input DEX; target Java is never compiled.',
                      'Gson is selected unmodified from the pinned host secondary DEX; JDK platform classes supply java.sql.',
                      'AppDataManager/AppDataBase/RoomDatabase/DAO implementation/Hawk/TextUtils are explicit adapters.',
                      'SQLite SQL-contract probes execute disposable Room-v2-shaped fixtures, not Android DAO_Impl or LiveData.',
                      'Raw observations retain clocks, stacks, SQL binds and class CodeSource; normalization verifies insertion clocks before replacing only observed values.',
                      'Six negative controls mutate only the frozen reference Smali; the candidate DEX remains unmodified.',
                      'Android ART, UI/Compose/Flow, real playback and user databases are not executed.'])
    r = None
    try:
        require(ref.is_file() and can.is_file(), 'Both core inputs must exist')
        result.update(referenceCore=dict(path=str(ref), sha256=sha(ref)),
                      candidateCore=dict(path=str(can), sha256=sha(can)))
        # The frozen artifact (bfcceff1…) was destroyed by the 2026-12-13 out/ cleanup; the relocated
        # tools/baselines/core-history-s1.dex rebuilds the same canonical rows (see
        # reports/source-s1-8-20261213/frozen-baseline-restore.json).
        reference_sha = sha(ref)
        require(reference_sha in ('6f871f27f1440c89310fd8789a72ada5c55960d527caaf69944058881f8a2524',
                                  'bfcceff1e375e4bb59495a303718ba5df75ef09613ab1a3fa34af5d70fff3e4b')
                or reference_sha == args.expected_reference_sha256,
                'History reference identity differs')
        result['referenceOrigin'] = ('original-frozen-artifact' if reference_sha.startswith('bfcceff1')
                                     else 'rebuilt-from-frozen-canonical-rows'
                                     if reference_sha in ('6f871f27f1440c89310fd8789a72ada5c55960d527caaf69944058881f8a2524',
                                                          'bfcceff1e375e4bb59495a303718ba5df75ef09613ab1a3fa34af5d70fff3e4b')
                                     else 'phase2-chain-prefix')
        calibration = sha(ref) == sha(can)
        result['calibrationOnly'] = calibration
        r = Runner(load(ROOT / 'tools/build.py', 'history_build').load_settings(args.config), work)
        source_names = [*HISTORY_SOURCE, 'host/tests/core_history_contract.py',
                        'host/tests/core_collect_check.py', 'host/tests/core_collect_sqlite.py',
                        'host/tests/core_collect_adapters.py', 'host/tests/compatibility_check.py',
                        'host/tests/jvm/FrameFix.java', 'tools/build.py']
        result['sourceHashes'] = {name: sha(ROOT / name) for name in source_names}
        result['inputsAndTools'] = contract.collect.check_tools(r.settings)
        for group, names in [('tools', ('android',)), ('inputs', ('host',))]:
            for name in names:
                path = r.settings[group][name]
                require(sha(path) == r.settings['manifest'][group][name]['sha256'],
                        'Pinned history dependency changed: ' + group + '/' + name)
                result['inputsAndTools'][group + '/' + name] = dict(path=str(path), sha256=sha(path))
        frame = work / 'frame'; frame.mkdir()
        asm = r.settings['dex2jarLibraries'] / 'asm-9.5.jar'
        r.run([r.tools['javac'], '--release', '8', '-cp', asm, '-d', frame, HERE / 'jvm/FrameFix.java'], 'frame')
        r.frame_cp = os.pathsep.join(map(str, (frame, asm)))
        ref_side = actual(r, ref, work / 'reference')
        can_side = actual(r, can, work / 'candidate')
        result['actualCoreOrigins'] = {
            name: {key: str(value) if isinstance(value, Path) else value
                   for key, value in side.items() if key != 'allClasses'}
            for name, side in [('reference', ref_side), ('candidate', can_side)]}
        result['nonTargetPreservation'] = contract.static_gate(ref_side['allClasses'], can_side['allClasses'], calibration)
        result['historyBaseline'] = dict(result['nonTargetPreservation'], frozenReference=sha(ref))
        result['storageContract'] = contract.storage_contract(ref_side['allClasses'], ddl())
        result['sqliteProbes'] = sqlite_probe(work)
        gson_jar = extract_gson(r, r.settings['inputs']['host'], work / 'gson')
        json_jar, android_jar = r.settings['libraries']['json'], r.settings['tools']['android']
        adapters_jar = compile_adapters(r, ref_side, work, gson_jar, json_jar)
        with zipfile.ZipFile(adapters_jar) as archive:
            shadows = {name[:-6] for name in archive.namelist() if name.endswith('.class')} & set(can_side['owners'])
            require(not shadows, 'Target owner shadow in adapters')
        result['dependencyAdapters'] = dict(path=str(adapters_jar), sha256=sha(adapters_jar), targetShadows=False)
        result['actualGson'] = dict(path=str(gson_jar), sha256=sha(gson_jar),
                                   sourceDexSha256=sha(work / 'gson/classes2.dex'))
        hc = work / 'harness-classes'; hc.mkdir()
        r.run([r.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', json_jar,
               '-d', hc, HERE / 'core_history_jvm/HistoryHarness.java'], 'harness')
        cases = fixtures(work / 'fixtures')
        result.update(caseCount=len(cases), stepCount=len(cases), fixtureInventory=[
            dict(name=case['name'], path=case['db'], sha256=sha(Path(case['db']))) for case in cases])
        normalized, failures, assertions = {}, [], 0
        result['behaviorObservations'] = {}
        for name, side in [('reference', ref_side), ('candidate', can_side)]:
            observations, path = run_side(r, side, adapters_jar, gson_jar, android_jar, json_jar,
                                          cases, work / ('replay-' + name), sys.executable)
            normalized[name] = contract.normalize(observations)
            errors, count = contract.evaluate(cases, normalized[name])
            failures.extend(dict(error, side=name) for error in errors)
            assertions += count
            result['behaviorObservations'][name] = dict(observations=str(path), observationsSha256=sha(path),
                                                       normalized=normalized[name])
        differences = [dict(case=a['name'], reference=a, candidate=b)
                       for a, b in zip(normalized['reference'], normalized['candidate']) if a != b]
        result['independentExpected'] = dict(status='PASS' if not failures else 'FAIL',
                                            assertionCount=assertions, failures=failures)
        result['differential'] = dict(status='PASS' if not differences else 'FAIL', differences=differences)
        result['assertionCount'] = assertions
        require(not failures and not differences, 'History expected/differential checks failed; see report')
        selections = [
            ('history-drop-playback-json-field', ['save-empty']),
            ('history-ignore-history-merge', ['save-merge-on']),
            ('history-collapse-api-source-vod-key', ['save-refresh-preserves-id-api']),
            ('history-delete-same-name-across-source', ['remove-same-name']),
            ('history-propagate-caught-json-error', ['get-invalid-json']),
            ('history-null-to-empty', ['save-null-keys'])]
        for kind, selected in selections:
            mutated_tree = contract.mutation(ref_side['allClasses'], kind)
            side = actual(r, mutated_tree, work / ('mutant-' + kind))
            chosen = [case for case in cases if case['name'] in selected]
            observations, path = run_side(r, side, adapters_jar, gson_jar, android_jar, json_jar,
                                          chosen, work / ('replay-' + kind), sys.executable)
            errors, count = contract.evaluate(chosen, contract.normalize(observations))
            negative = dict(name=kind, detected=bool(errors), failures=errors,
                            observations=str(path), observationsSha256=sha(path), assertionCount=count,
                            selectedDexSha256=side['selectedDexSha256'], actualJarSha256=side['actualJarSha256'],
                            sourceCoreSha256=sha(ref), evidenceType='actual-bytecode behavior')
            result['negativeControlResults'].append(negative)
            require(negative['detected'], 'History negative mutation escaped: ' + kind)
        negatives = result['negativeControlResults']
        result['negativeControls'] = dict(status='PASS', count=len(negatives),
                                         names=[row['name'] for row in negatives],
                                         allDetected=len(negatives) == 6 and all(row['detected'] for row in negatives))
        require(result['negativeControls']['allDetected'], 'History negative control set incomplete')
        require(result['sourceHashes'] == {name: sha(ROOT / name) for name in source_names},
                'History harness sources changed during replay')
        for row in result['inputsAndTools'].values():
            path = Path(row['path'])
            if path.is_file():
                require(sha(path) == row['sha256'], 'History tool/input changed during replay')
            else:
                jars = sorted(path.glob('*.jar'))
                digest = hashlib.sha256(b''.join(p.name.encode() + b'\0' + bytes.fromhex(sha(p)) for p in jars)).hexdigest()
                require(len(jars) == row['jarCount'] and digest == row['sha256'], 'History library inventory changed')
        require(sha(ref) == result['referenceCore']['sha256'] and sha(can) == result['candidateCore']['sha256'],
                'History input changed during replay')
        result['historySource'] = dict(dynamicCandidateDexSha256=sha(can), dynamicCandidateUnmodified=True,
                                       staticProjectionOnly=False)
        result['runtime'] = dict(python=sys.version, sqlite=__import__('sqlite3').sqlite_version,
                                 java=str(r.java), javaSha256=sha(r.java))
        result['status'] = 'CALIBRATION' if calibration else 'PASS'
    except Exception as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        result['commands'] = r.commands if r else []
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: result.get(key) for key in ('status', 'caseCount', 'stepCount', 'assertionCount')}, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('CORE_HISTORY_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)

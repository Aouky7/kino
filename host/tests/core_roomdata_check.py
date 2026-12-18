#!/usr/bin/env python3
"""Independent RoomDataManger replay against actual reference/candidate core DEX.

The spliced owner (RoomDataManger) is never compiled from the project's Java
sources: both sides are disassembled from real DEX bytes, converted to a jar and
replayed under isolated loaders with recording Hawk/Room/Gson/Store doubles.
Seventeen cases cover <clinit>, Gson construction and strategy selection,
currentHistoryApi keys/trim/types, record-name trimming, collection/history
delegation, transaction lambda dispatch, exception propagation and null DBs.

Eight negative controls mutate only the frozen reference Smali, so a passing run
proves the oracle still tells the frozen class from a behavioural change.
"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, re, signal, subprocess, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compatibility_check as compat

require, sha = compat.require, compat.sha
OWNER = 'com/github/tvbox/osc/cache/RoomDataManger'
TARGETS = (OWNER,)
CASES = (
    'static-init', 'gson-build', 'gson-alt-strategy',
    'current-api-default', 'current-api-trim', 'current-api-null', 'current-api-wrong-type',
    'vod-record-name', 'collect-delegation', 'history-delegation',
    'set-collect-true', 'set-collect-false', 'set-collect-failure',
    'insert-record', 'insert-record-failure',
    'null-database-set', 'null-database-record',
)
TX_113 = ('tx.begin:com.github.tvbox.osc.cache.'
          '$$ExternalSynthetic$kp$113ec91f8c0326b50903821e102e6c9f')
TX_C63 = ('tx.begin:com.github.tvbox.osc.cache.'
          '$$ExternalSynthetic$kp$c63fa0ff873f0af69e07720813413a61')
EXPECTED = {
    'static-init': {
        'strategyClass': 'com.github.tvbox.osc.cache.RoomDataManger$1',
        'fieldSkips': [True, True, False, False, False, False],
        'classSkips': [False, False],
        'events': [],
    },
    'gson-build': {
        'gsonClass': 'com.google.gson.Gson',
        'gsonStrategyClass': 'com.github.tvbox.osc.cache.RoomDataManger$1',
        'sameStrategy': True,
        'events': ['gson.new', 'gson.strategy:com.github.tvbox.osc.cache.RoomDataManger$1', 'gson.create'],
    },
    'gson-alt-strategy': {
        'gsonClass': 'com.google.gson.Gson',
        'gsonStrategyClass': 'fixture.AltStrategy',
        'sameStrategy': True,
        'events': ['gson.new', 'gson.strategy:fixture.AltStrategy', 'gson.create'],
    },
    'current-api-default': {'value': '', 'events': ['get:api_url:java.lang.String']},
    'current-api-trim': {
        'value': 'http://x.example/api',
        'events': ['get:api_url:java.lang.String'],
    },
    'current-api-null': {
        'exceptionClass': 'java.lang.NullPointerException',
        'events': ['get:api_url:java.lang.String'],
    },
    'current-api-wrong-type': {
        'exceptionClass': 'java.lang.ClassCastException',
        'events': ['get:api_url:java.lang.String'],
    },
    'vod-record-name': {
        'names': ['', '', '', 'Name', '', '剧集🧩'],
        'events': [],
    },
    'collect-delegation': {
        'events': [
            'collect.insert:src:v1:N:P',
            'collect.delete.id:7',
            'collect.delete.info:src2:v2:N2:P2',
            'collect.delete.all',
            'collect.insert:nullsrc:null:null:null',
        ],
    },
    'history-delegation': {
        'first': {'id': 'v3', 'name': 'N3', 'pic': 'P3'},
        'second': None,
        'events': [
            'history.get:api:src:vod',
            'history.get:api2:src2:vod2',
            'history.save:dao:api:src:v3:N3:P3',
            'history.remove:dao:api3:src3:v3:N3:P3',
        ],
    },
    'set-collect-true': {
        'events': [TX_113, 'collect.insert:src:v4:N4:P4', 'tx.end'],
    },
    'set-collect-false': {
        'events': [TX_113, 'collect.delete.info:src:v4:N4:P4', 'tx.end'],
    },
    'set-collect-failure': {
        'exceptionClass': 'java.lang.IllegalStateException',
        'events': [TX_113, 'collect.insert:src:v4:N4:P4'],
    },
    'insert-record': {
        'events': [TX_C63, 'db.getVodRecordDao', 'history.save:dao:api:src:v5:N5:P5', 'tx.end'],
    },
    'insert-record-failure': {
        'exceptionClass': 'java.lang.IllegalStateException',
        'events': [TX_C63, 'db.getVodRecordDao', 'history.save:dao:api:src:v5:N5:P5'],
    },
    'null-database-set': {
        'exceptionClass': 'java.lang.NullPointerException',
        'events': [],
    },
    'null-database-record': {
        'exceptionClass': 'java.lang.NullPointerException',
        'events': [],
    },
}
NEGATIVE_CASES = (
    ('roomdata-current-api-key', ('current-api-default', 'current-api-trim',
                                  'current-api-null', 'current-api-wrong-type'), OWNER,
     '    const-string v0, "api_url"\n\n    const-string v1, ""',
     '    const-string v0, "api_url_x"\n\n    const-string v1, ""'),
    ('roomdata-current-api-no-trim', ('current-api-trim',), OWNER,
     '    check-cast v0, Ljava/lang/String;\n\n'
     '    invoke-virtual {v0}, Ljava/lang/String;->trim()Ljava/lang/String;',
     '    check-cast v0, Ljava/lang/String;\n\n'
     '    invoke-virtual {v0}, Ljava/lang/String;->toString()Ljava/lang/String;'),
    ('roomdata-record-name-no-trim', ('vod-record-name',), OWNER,
     '    :cond_7\n    invoke-virtual {p0}, Ljava/lang/String;->trim()Ljava/lang/String;',
     '    :cond_7\n    invoke-virtual {p0}, Ljava/lang/String;->toString()Ljava/lang/String;'),
    ('roomdata-collect-delete-all-dropped', ('collect-delegation',), OWNER,
     '.method public static deleteVodCollectAll()V\n    .registers 0\n\n'
     '    invoke-static {}, Lcom/github/tvbox/osc/cache/VodCollectStore;->deleteVodCollectAll()V\n\n'
     '    return-void\n.end method',
     '.method public static deleteVodCollectAll()V\n    .registers 0\n\n'
     '    return-void\n.end method'),
    ('roomdata-history-lookup-dropped', ('history-delegation',), OWNER,
     '.method public static getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)'
     'Lcom/github/tvbox/osc/bean/VodInfo;\n    .registers 3\n\n'
     '    invoke-static {p0, p1, p2}, Lcom/github/tvbox/osc/cache/VodHistoryStore;->getVodInfo('
     'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/VodInfo;\n\n'
     '    move-result-object p0\n\n    return-object p0\n.end method',
     '.method public static getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)'
     'Lcom/github/tvbox/osc/bean/VodInfo;\n    .registers 3\n\n'
     '    const/4 p0, 0x0\n\n    return-object p0\n.end method'),
    ('roomdata-set-collect-inverted', ('set-collect-true', 'set-collect-false'), OWNER,
     '    if-eqz p0, :cond_6\n\n    .line 165',
     '    if-nez p0, :cond_6\n\n    .line 165'),
    ('roomdata-insert-record-skips-transaction', ('insert-record', 'insert-record-failure'), OWNER,
     '    invoke-direct {v1, v0, p0, p1, p2}, '
     'Lcom/github/tvbox/osc/cache/$$ExternalSynthetic$kp$c63fa0ff873f0af69e07720813413a61;-><init>('
     'Lcom/github/tvbox/osc/data/AppDataBase;Ljava/lang/String;Ljava/lang/String;'
     'Lcom/github/tvbox/osc/bean/VodInfo;)V\n\n'
     '    invoke-virtual {v0, v1}, Landroidx/room/RoomDatabase;->runInTransaction(Ljava/lang/Runnable;)V',
     '    invoke-direct {v1, v0, p0, p1, p2}, '
     'Lcom/github/tvbox/osc/cache/$$ExternalSynthetic$kp$c63fa0ff873f0af69e07720813413a61;-><init>('
     'Lcom/github/tvbox/osc/data/AppDataBase;Ljava/lang/String;Ljava/lang/String;'
     'Lcom/github/tvbox/osc/bean/VodInfo;)V\n\n    nop'),
    ('roomdata-gson-drops-field-strategy', ('gson-build', 'gson-alt-strategy'), OWNER,
     '    sget-object v1, Lcom/github/tvbox/osc/cache/RoomDataManger;->vodInfoStrategy:'
     'Lcom/google/gson/ExclusionStrategy;\n\n'
     '    invoke-virtual {v0, v1}, Lcom/google/gson/GsonBuilder;->'
     'addSerializationExclusionStrategy(Lcom/google/gson/ExclusionStrategy;)Lcom/google/gson/GsonBuilder;',
     '    const/4 v1, 0x0\n\n'
     '    invoke-virtual {v0, v1}, Lcom/google/gson/GsonBuilder;->'
     'addSerializationExclusionStrategy(Lcom/google/gson/ExclusionStrategy;)Lcom/google/gson/GsonBuilder;'),
)
NEGATIVES = tuple(row[0] for row in NEGATIVE_CASES)
RUNNER_SOURCES = ['host/tests/core_roomdata_check.py',
                  'host/tests/core_roomdata_jvm/RoomDataMangerHarness.java',
                  'host/tests/compatibility_check.py', 'host/tests/jvm/FrameFix.java',
                  'tools/build.py']
FIXTURE_SOURCES = [
    'host/tests/core_roomdata_jvm/fixtures/androidx/room/RoomDatabase.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/bean/VodInfo.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/FakeVodRecordDao.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodCollectDao.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodCollectStore.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodHistoryStore.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodRecordDao.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/data/AppDataBase.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/data/AppDataManager.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/ExclusionStrategy.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/FieldAttributes.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/Gson.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/GsonBuilder.java',
    'host/tests/core_roomdata_jvm/fixtures/com/orhanobut/hawk/Hawk.java',
    'host/tests/core_roomdata_jvm/fixtures/fixture/AltStrategy.java',
    'host/tests/core_roomdata_jvm/fixtures/fixture/Trace.java',
]
FIXTURE_CLASSES = sorted(
    ['androidx/room/RoomDatabase', 'com/github/tvbox/osc/bean/VodInfo',
     'com/github/tvbox/osc/cache/FakeVodRecordDao', 'com/github/tvbox/osc/cache/VodCollectDao',
     'com/github/tvbox/osc/cache/VodCollectStore', 'com/github/tvbox/osc/cache/VodHistoryStore',
     'com/github/tvbox/osc/cache/VodRecordDao', 'com/github/tvbox/osc/data/AppDataBase',
     'com/github/tvbox/osc/data/AppDataManager', 'com/google/gson/ExclusionStrategy',
     'com/google/gson/FieldAttributes', 'com/google/gson/Gson', 'com/google/gson/GsonBuilder',
     'com/orhanobut/hawk/Hawk', 'fixture/AltStrategy', 'fixture/Trace'])


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def decls(text):
    return [match.splitlines()[0] for match in compat.METHODS.findall(text)]


def read_tree(tree):
    return {path.relative_to(tree).with_suffix('').as_posix(): path.read_text()
            for path in tree.rglob('*.smali')}


def jar_classes(path):
    with zipfile.ZipFile(path) as archive:
        return {name[:-6] for name in archive.namelist() if name.endswith('.class')}


def count_leaves(value):
    if isinstance(value, dict):
        return sum(count_leaves(item) for item in value.values())
    if isinstance(value, list):
        return sum(count_leaves(item) for item in value)
    return 1


ASSERTIONS = sum(count_leaves(EXPECTED[name]) for name in CASES)


def evaluate(observations, names=None):
    """Compare observed cases with the independent expected table."""
    errors, count = [], 0
    seen = {row.get('name'): row for row in observations}
    for name in (names or CASES):
        expected = EXPECTED[name]
        require(name in seen, 'RoomDataManger replay is missing case: ' + name)
        observed = {key: value for key, value in seen[name].items() if key != 'name'}
        count += count_leaves(expected)
        for key in sorted(set(expected) | set(observed)):
            if key not in observed:
                errors.append(dict(case=name, field=key, error='missing', expected=expected[key]))
            elif key not in expected:
                errors.append(dict(case=name, field=key, error='unexpected', actual=observed[key]))
            elif observed[key] != expected[key]:
                errors.append(dict(case=name, field=key, actual=observed[key], expected=expected[key]))
    return errors, count


class Runner:
    def __init__(self, settings, work):
        self.settings, self.work, self.commands = settings, work, []
        self.tools, self.env = settings['tools'], dict(os.environ)
        java = Path(self.tools['java']).resolve()
        home = java.parent.parent
        self.java = java
        self.env.update(JAVA_HOME=str(home), PATH=str(java.parent) + os.pathsep + os.environ.get('PATH', ''),
                        TMPDIR=str(work / 'tmp'), PYTHONDONTWRITEBYTECODE='1',
                        JAVA_TOOL_OPTIONS='-Djava.io.tmpdir="' + str(work / 'tmp') + '"',
                        LD_LIBRARY_PATH=str(home / 'lib') + os.pathsep + str(home / 'lib/server')
                        + os.pathsep + os.environ.get('LD_LIBRARY_PATH', ''))
        self.env.pop('_JAVA_OPTIONS', None)
        self.env.pop('JDK_JAVA_OPTIONS', None)

    def run(self, args, label, expected=0):
        require(bool(re.fullmatch(r'[A-Za-z0-9_-]+', label)), 'Invalid log label')
        args = list(map(str, args))
        if args[0] == str(self.tools['java']):
            args[0] = str(self.java)
        process = subprocess.Popen(args, cwd=ROOT, env=self.env, text=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, start_new_session=True,
                                   preexec_fn=compat.cpu_limit)
        timed_out = False
        try:
            output, _ = process.communicate(timeout=compat.COMMAND_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            output, _ = process.communicate()
            timed_out = True
        log = self.work / 'logs' / (str(len(self.commands)) + '-' + label + '.log')
        log.write_text('$ ' + repr(args) + '\n' + output + '\n[exit code: ' + str(process.returncode) + ']\n')
        self.commands.append(dict(label=label, exitCode=process.returncode, log=str(log), timedOut=timed_out))
        require(not timed_out, 'Command timeout; process group terminated: ' + label + '; see ' + str(log))
        require(process.returncode == expected, 'Command failed: ' + label + '; see ' + str(log))
        require('There is already a label' not in output and not re.search(r'\[\d+,\d+\]', output),
                'Assembler diagnostic: ' + label + '; see ' + str(log))
        return output

    def disassemble(self, dex, out, label):
        self.run([self.tools['baksmali'], 'disassemble', dex, '-o', out, '-j', '2'], label)
        return read_tree(Path(out))

    def convert(self, tree, out, label):
        dex = out / 'selected.dex'
        self.run([self.tools['smali'], 'assemble', tree, '-o', dex, '-j', '1'], label + '-smali')
        converted = out / 'converted.jar'
        self.run([self.tools['bash'], self.tools['dex2jar'], '--force', '-o', converted, dex],
                 label + '-dex2jar')
        require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
        return self.frames(converted, out / 'actual.jar')

    def frames(self, converted, out):
        self.run([self.java, '-cp', self.frame_cp, 'FrameFix', converted, out], 'frames')
        return out

    def full(self, dex, out, label):
        """Convert the complete exact DEX bytes; the target owner is never recompiled."""
        converted = out / 'converted.jar'
        self.run([self.tools['bash'], self.tools['dex2jar'], '--force', '-o', converted, dex], label)
        require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
        jar = self.frames(converted, out / 'actual.jar')
        require(set(TARGETS) <= jar_classes(jar), 'Converted DEX lacks the RoomDataManger owner')
        return jar


def compile_fixtures(runner, work):
    """Compile the recording JVM doubles; no target class is compiled."""
    classes = work / 'fixture-classes'
    classes.mkdir()
    sources = sorted((HERE / 'core_roomdata_jvm/fixtures').rglob('*.java'))
    runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-d', classes, *sources],
               'fixtures')
    jar = work / 'fixture.jar'
    with zipfile.ZipFile(jar, 'w') as archive:
        for path in sorted(classes.rglob('*.class')):
            owner = path.relative_to(classes).with_suffix('').as_posix()
            archive.write(path, owner + '.class')
    owners = sorted(path.relative_to(classes).with_suffix('').as_posix()
                    for path in classes.rglob('*.class'))
    require(owners == FIXTURE_CLASSES, 'Fixture jar contains unexpected classes: ' + repr(owners))
    return jar, owners


def replay(runner, jar, fixture, work, label):
    work.mkdir(parents=True, exist_ok=False)
    output = work / 'observations.json'
    runner.run([runner.java, '-ea', '-Xmx512m', '-cp', runner.work / 'harness-classes',
                'RoomDataMangerHarness', jar, fixture, work, output], label + '-jvm')
    return json.loads(output.read_text()), output


def actual(runner, dex, out):
    out.mkdir(parents=True, exist_ok=False)
    tree = out / 'smali'
    all_classes = runner.disassemble(dex, tree, 'disassemble-all')
    for owner in TARGETS:
        require(owner in all_classes, 'Missing actual RoomDataManger owner: ' + owner)
    jar = runner.full(dex, out, 'core-dex2jar')
    with zipfile.ZipFile(jar) as archive:
        bytecode = {owner: hashlib.sha256(archive.read(owner + '.class')).hexdigest() for owner in TARGETS}
    origin = {owner: dict(smaliPath=str(tree / (owner + '.smali')),
                          smaliSha256=sha(tree / (owner + '.smali')),
                          methodDeclarations=decls(all_classes[owner]),
                          classBytecodeSha256=bytecode[owner]) for owner in TARGETS}
    return dict(jar=jar, owners=list(TARGETS), origin=origin, actualJarSha256=sha(jar),
                dexSha256=sha(dex), allClasses=all_classes)


def mutant(runner, side, kind, name, selected, owner, find, replace, out):
    require(side['allClasses'][owner].count(find) == 1,
            'Mutation anchor is not unique: ' + kind + ' @ ' + owner)
    tree = dict(side['allClasses'])
    tree[owner] = tree[owner].replace(find, replace, 1)
    out.mkdir(parents=True, exist_ok=False)
    source = out / 'mutated-smali'
    for target in TARGETS:
        path = source / (target + '.smali')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(tree[target])
    small = runner.convert(source, out, 'mutant-' + kind)
    jar = out / 'mutant.jar'
    with zipfile.ZipFile(side['jar']) as base, zipfile.ZipFile(small) as patch, zipfile.ZipFile(jar, 'w') as merged:
        for item in base.infolist():
            if item.filename[:-6] not in TARGETS:
                merged.writestr(item, base.read(item.filename))
        for target in TARGETS:
            merged.writestr(target + '.class', patch.read(target + '.class'))
    require(jar_classes(jar) == jar_classes(side['jar']), 'Mutant jar class set differs from the reference jar')
    return dict(jar=jar, kind=kind, owner=owner, cases=list(selected),
                smaliSha256={target: hashlib.sha256(tree[target].encode()).hexdigest() for target in TARGETS})


def target_probe(side, name):
    return {owner: side['origin'][owner][name] for owner in TARGETS}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('reference-core', 'candidate-core', 'work', 'report'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    ref, can, work, report = (getattr(args, name).resolve()
                              for name in ('reference_core', 'candidate_core', 'work', 'report'))
    require(not work.exists() and not report.exists(), 'Work and report must be new')
    require(work != report and work not in report.parents and report not in work.parents,
            'Work/report must be disjoint')
    require(all(work != path and work not in path.parents for path in (ref, can)), 'Outputs overlap input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    result = dict(status='FAIL', deviceTestsExecuted=False, androidArtExecuted=False, networkExecuted=False,
                  caseCount=len(CASES), stepCount=len(CASES),
                  assertionCount=ASSERTIONS, independentExpected=dict(status='NOT_RUN'),
                  differential=dict(status='NOT_RUN'), negativeControls=dict(status='NOT_RUN'),
                  negativeControlResults=[], boundaries=[
                      'The RoomDataManger owner is disassembled from the exact input DEX and never compiled from core-src Java.',
                      'RoomDatabase, Gson/GsonBuilder, Hawk, AppDataBase/AppDataManager and the Stores are recording JVM doubles; no Android code or real DB/Gson/Hawk runs.',
                      'Eight negative controls mutate only the frozen reference Smali; the candidate DEX is never modified.',
                      'Android ART, Room/SQLite, real Gson serialization, Hawk disk persistence and UI/Compose consumers are outside this replay.'])
    r = None
    try:
        require(ref.is_file() and can.is_file(), 'Both core inputs must exist')
        result.update(referenceCore=dict(path=str(ref), sha256=sha(ref)),
                      candidateCore=dict(path=str(can), sha256=sha(can)))
        calibration = sha(ref) == sha(can)
        result['calibrationOnly'] = calibration
        r = Runner(load(ROOT / 'tools/build.py', 'roomdata_build').load_settings(args.config), work)
        source_names = [*RUNNER_SOURCES, *FIXTURE_SOURCES]
        result['sourceHashes'] = {name: sha(ROOT / name) for name in source_names}
        result['inputsAndTools'] = {name: dict(path=str(Path(r.tools[name]).resolve()),
                                               sha256=sha(Path(r.tools[name]).resolve()))
                                    for name in ('java', 'javac', 'baksmali', 'smali', 'dex2jar')}
        asm = Path(r.settings['dex2jarLibraries']) / 'asm-9.5.jar'
        result['inputsAndTools']['asm-9.5.jar'] = dict(path=str(asm), sha256=sha(asm))
        frame = work / 'frame'
        frame.mkdir()
        r.run([r.tools['javac'], '--release', '8', '-cp', asm, '-d', frame, HERE / 'jvm/FrameFix.java'], 'frame')
        r.frame_cp = os.pathsep.join(map(str, (frame, asm)))
        fixture, fixture_classes = compile_fixtures(r, work)
        result['fixtureSet'] = dict(path=str(fixture), sha256=sha(fixture), classes=fixture_classes,
                                    count=len(fixture_classes))
        harness = work / 'harness-classes'
        harness.mkdir()
        r.run([r.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-d', harness,
               HERE / 'core_roomdata_jvm/RoomDataMangerHarness.java'], 'harness')
        ref_side, can_side = actual(r, ref, work / 'reference'), actual(r, can, work / 'candidate')
        result['actualCoreOrigins'] = {
            name: dict(jar=str(side['jar']), jarSha256=side['actualJarSha256'], dexSha256=side['dexSha256'],
                       origin={owner: dict(row, smaliPath=str(row['smaliPath']))
                               for owner, row in side['origin'].items()})
            for name, side in (('reference', ref_side), ('candidate', can_side))}
        result['targetBytecode'] = {name: dict(classes=target_probe(side, 'classBytecodeSha256'),
                                              smali=target_probe(side, 'smaliSha256'))
                                    for name, side in (('reference', ref_side), ('candidate', can_side))}
        result['sourceOwned'] = {owner: (target_probe(ref_side, 'smaliSha256')[owner]
                                         != target_probe(can_side, 'smaliSha256')[owner])
                                 for owner in TARGETS}
        if calibration:
            require(not any(result['sourceOwned'].values()), 'Calibration run must not differ at any owner')
        else:
            require(all(result['sourceOwned'].values()),
                    'The RoomDataManger owner is unchanged, so source ownership did not take effect')
        result['convertedBytecodeIdentical'] = {
            owner: (target_probe(ref_side, 'classBytecodeSha256')[owner]
                    == target_probe(can_side, 'classBytecodeSha256')[owner]) for owner in TARGETS}
        normalized, failures = {}, []
        result['behaviorObservations'] = {}
        for name, side in (('reference', ref_side), ('candidate', can_side)):
            observations, path = replay(r, side['jar'], fixture, work / ('replay-' + name), name)
            normalized[name] = observations
            errors, _ = evaluate(observations)
            failures.extend(dict(row, side=name) for row in errors)
            result['behaviorObservations'][name] = dict(observations=str(path), observationsSha256=sha(path),
                                                       caseCount=len(observations), normalized=observations)
        require(len(normalized['reference']) == len(CASES) == len(normalized['candidate']),
                'RoomDataManger replay did not return every case')
        differences = [dict(case=a.get('name'), reference=a, candidate=b)
                       for a, b in zip(normalized['reference'], normalized['candidate']) if a != b]
        result['independentExpected'] = dict(status='PASS' if not failures else 'FAIL',
                                            assertionCount=ASSERTIONS, failures=failures)
        result['differential'] = dict(status='PASS' if not differences else 'FAIL', differences=differences)
        require(not failures and not differences, 'RoomDataManger expected/differential checks failed; see report')
        for kind, selected, owner, find, replace in NEGATIVE_CASES:
            mutated = mutant(r, ref_side, kind, kind, selected, owner, find, replace,
                             work / ('mutant-' + kind))
            observations, path = replay(r, mutated['jar'], fixture, work / ('replay-' + kind), kind)
            errors, count = evaluate(observations, selected)
            row = dict(name=kind, detected=bool(errors), failures=errors, cases=list(selected),
                       owner=owner, assertionCount=count, observations=str(path), observationsSha256=sha(path),
                       mutantJarSha256=sha(mutated['jar']), mutantSmaliSha256=mutated['smaliSha256'],
                       candidateCoreSha256=sha(can), candidateDexMutated=False,
                       sourceCoreSha256=sha(ref), evidenceType='actual-bytecode behavior')
            result['negativeControlResults'].append(row)
            require(row['detected'], 'RoomDataManger negative mutation escaped: ' + kind)
        rows = result['negativeControlResults']
        result['negativeControls'] = dict(
            status='PASS', count=len(rows), names=[row['name'] for row in rows],
            allDetected=len(rows) == len(NEGATIVES) and all(row['detected'] for row in rows))
        require(result['negativeControls']['allDetected'], 'RoomDataManger negative control set incomplete')
        require(result['sourceHashes'] == {name: sha(ROOT / name) for name in source_names},
                'RoomDataManger harness sources changed during replay')
        for name, row in result['inputsAndTools'].items():
            require(Path(row['path']).is_file() and sha(Path(row['path'])) == row['sha256'],
                    'RoomDataManger tool changed during replay: ' + name)
        require(sha(ref) == result['referenceCore']['sha256'] and sha(can) == result['candidateCore']['sha256'],
                'RoomDataManger input changed during replay')
        result['roomDataSource'] = dict(dynamicCandidateDexSha256=sha(can), dynamicCandidateUnmodified=True,
                                        completeDexReplay=True, staticProjectionOnly=False)
        result['runtime'] = dict(python=sys.version, java=str(r.java), javaSha256=sha(r.java))
        result['status'] = 'CALIBRATION' if calibration else 'PASS'
    except Exception as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        result['commands'] = r.commands if r else []
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: result.get(key) for key in ('status', 'caseCount', 'assertionCount',
                                                       'negativeControls')}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('RoomDataManger replay failed: ' + str(error), file=sys.stderr)
        raise SystemExit(1)

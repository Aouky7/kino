#!/usr/bin/env python3
"""Independent AppData lifecycle replay against actual reference/candidate core DEX.

The three spliced owners (AppDataManager and its two nested owners) are never compiled
from the project's Java sources: both sides are disassembled from real DEX bytes, rebuilt
into a jar and replayed under an isolated loader with recording platform doubles. The
twelve cases cover the database name, the singleton guard, one-shot builder wiring, the
1->2 migration statements, the pass-through callback, and backup/restore against a
missing, open, existing, directory-shaped and parent-less database file.

Seven negative controls mutate only the frozen reference Smali, so a passing run proves
the oracle can still tell the frozen class from a behavioural change.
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
OWNER = 'com/github/tvbox/osc/data/AppDataManager'
TARGETS = (OWNER, OWNER + '$1', OWNER + '$2')
CASES = ('dbpath', 'get-before-init', 'get-builds-once', 'migration', 'callback',
         'backup-missing', 'backup-copies', 'backup-open', 'restore-existing',
         'restore-directory', 'restore-missing-parent', 'restore-open')
DB = 'koreplay.v3.db'
BUILD_EVENTS = ['app.getInstance', 'room.builder:' + DB + ':com.github.tvbox.osc.data.AppDataBase',
                'builder.journal:TRUNCATE', 'builder.migrations:1:1->2',
                'builder.callback:com.github.tvbox.osc.data.AppDataManager$2', 'builder.mainThread', 'builder.build']
BACKUP_EVENTS = [*BUILD_EVENTS, 'db.isOpen:true', 'db.close', 'app.getInstance',
                 'context.getDatabasePath:' + DB, 'fileutils.copy:' + DB + '->copy.bin']
RESTORE_EVENTS = [*BUILD_EVENTS, 'db.isOpen:true', 'db.close', 'app.getInstance',
                  'context.getDatabasePath:' + DB, 'fileutils.copy:source.bin->' + DB]
EXPECTED = {
    'dbpath': {'return': DB, 'events': []},
    'get-before-init': {'exception': 'java.lang.RuntimeException: AppDataManager is no init', 'events': []},
    'get-builds-once': {'instanceClass': 'com.github.tvbox.osc.data.FakeAppDataBase',
                        'sameInstance': True, 'events': BUILD_EVENTS},
    'migration': {'startVersion': 1, 'endVersion': 2, 'events': [
        'db.execSQL:ALTER TABLE `vodRecord` ADD COLUMN `apiUrl` TEXT',
        'db.execSQL:CREATE UNIQUE INDEX `index_vodRecord_apiUrl_sourceKey_vodId` ON `vodRecord` '
        '(`apiUrl`, `sourceKey`, `vodId`)']},
    'callback': {'events': ['callback.super.onCreate', 'callback.super.onOpen']},
    'backup-missing': {'return': False, 'targetExists': False,
                       'events': ['app.getInstance', 'context.getDatabasePath:' + DB]},
    'backup-copies': {'return': True, 'targetText': 'db-bytes',
                      'events': ['app.getInstance', 'context.getDatabasePath:' + DB,
                                 'fileutils.copy:' + DB + '->copy.bin']},
    'backup-open': {'return': True, 'targetText': 'db-bytes', 'events': BACKUP_EVENTS},
    'restore-existing': {'return': True, 'rootExists': True, 'databaseIsFile': True,
                         'databaseText': 'restore-bytes',
                         'events': ['app.getInstance', 'context.getDatabasePath:' + DB,
                                    'fileutils.copy:source.bin->' + DB]},
    'restore-directory': {'return': True, 'rootExists': True, 'databaseIsFile': True,
                          'databaseText': 'restore-bytes',
                          'events': ['app.getInstance', 'context.getDatabasePath:' + DB,
                                     'fileutils.copy:source.bin->' + DB]},
    'restore-missing-parent': {'return': True, 'rootExists': True, 'databaseIsFile': True,
                               'databaseText': 'restore-bytes',
                               'events': ['app.getInstance', 'context.getDatabasePath:' + DB,
                                          'fileutils.copy:source.bin->' + DB]},
    'restore-open': {'return': True, 'rootExists': True, 'databaseIsFile': True,
                     'databaseText': 'restore-bytes', 'events': RESTORE_EVENTS},
}
NEGATIVE_CASES = (
    ('appdata-db-path-suffix', ('dbpath',), OWNER,
     '    const-string v0, "' + DB + '"', '    const-string v0, "koreplay.v3x.db"'),
    ('appdata-allow-uninitialized', ('get-before-init',), OWNER,
     '    const-string v0, "AppDataManager is no init"\n\n'
     '    invoke-static {v0}, Lorg/xwalk/core/$$ExternalSynthetic$kp$247fdc3553c8fbcc43585ba6542494ad;->'
     'm(Ljava/lang/String;)V', '    nop\n\n    nop'),
    ('appdata-rebuild-each-get', ('get-builds-once',), OWNER,
     '    .line 57\n    sget-object v0, Lcom/github/tvbox/osc/data/AppDataManager;->dbInstance:'
     'Lcom/github/tvbox/osc/data/AppDataBase;\n\n    if-nez v0, :cond_3b',
     '    .line 57\n    const/4 v0, 0x0\n\n    if-nez v0, :cond_3b'),
    ('appdata-skip-migration', ('migration',), OWNER + '$1',
     '    const-string p0, "ALTER TABLE `vodRecord` ADD COLUMN `apiUrl` TEXT"\n\n'
     '    invoke-interface {p1, p0}, Landroidx/sqlite/db/SupportSQLiteDatabase;->execSQL(Ljava/lang/String;)V',
     '    const-string p0, "ALTER TABLE `vodRecord` ADD COLUMN `apiUrl` TEXT"\n\n    nop'),
    ('appdata-backup-ignore-missing', ('backup-missing',), OWNER,
     '    :cond_26\n    const/4 p0, 0x0\n\n    return p0',
     '    :cond_26\n    const/4 p0, 0x1\n\n    return p0'),
    ('appdata-restore-skip-copy', ('restore-existing',), OWNER,
     '    invoke-static {p0, v0}, Lcom/github/tvbox/osc/util/FileUtils;'
     '->copyFile(Ljava/io/File;Ljava/io/File;)V\n\n    const/4 p0, 0x1',
     '    nop\n\n    const/4 p0, 0x1'),
    ('appdata-callback-drops-super', ('callback',), OWNER + '$2',
     '    invoke-super {p0, p1}, Landroidx/room/RoomDatabase$Callback;'
     '->onOpen(Landroidx/sqlite/db/SupportSQLiteDatabase;)V', '    nop'),
)
NEGATIVES = tuple(row[0] for row in NEGATIVE_CASES)
SHAPES = {
    'com/github/tvbox/osc/cache/CacheDao', 'com/github/tvbox/osc/cache/VodCollectDao',
    'com/github/tvbox/osc/cache/VodRecordDao', 'com/github/tvbox/osc/data/AppDataBase'}
RUNNER_SOURCES = ['host/tests/core_appdata_check.py', 'host/tests/core_appdata_jvm/AppDataHarness.java',
                  'host/tests/compatibility_check.py', 'host/tests/jvm/FrameFix.java', 'tools/build.py']
FIXTURE_SOURCES = sorted(['host/tests/core_appdata_jvm/fixtures/' + name for name in (
    'android/content/Context.java', 'androidx/room/Room.java', 'androidx/room/RoomDatabase.java',
    'androidx/room/migration/Migration.java', 'androidx/sqlite/db/SupportSQLiteDatabase.java',
    'com/github/tvbox/osc/base/App.java', 'com/github/tvbox/osc/data/FakeAppDataBase.java',
    'com/github/tvbox/osc/util/FileUtils.java', 'fixture/FakeDb.java', 'fixture/Trace.java')]
    + ['host/tests/core_appdata_jvm/shapes/' + name for name in (
        'com/github/tvbox/osc/cache/CacheDao.java', 'com/github/tvbox/osc/cache/VodCollectDao.java',
        'com/github/tvbox/osc/cache/VodRecordDao.java', 'com/github/tvbox/osc/data/AppDataBase.java')])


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
        require(name in seen, 'AppData replay is missing case: ' + name)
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
        self.run([self.tools['smali'], 'assemble', tree, '-o', dex, '-j', '2'], label + '-smali')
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
        require(set(TARGETS) <= jar_classes(jar), 'Converted DEX lacks an AppData owner')
        return jar


def compile_fixtures(runner, work):
    """Shapes and doubles reference each other, so both sets compile in one pass.

    The four compile-only DAO/database shapes are dropped afterwards: at runtime the
    released AppDataBase comes from the target DEX, never from a shape.
    """
    classes = work / 'fixture-classes'
    classes.mkdir()
    sources = sorted((HERE / 'core_appdata_jvm/fixtures').rglob('*.java')) \
        + sorted((HERE / 'core_appdata_jvm/shapes').rglob('*.java'))
    runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-d', classes, *sources],
               'fixtures')
    jarset = jar_classes_of_dir(classes)
    packed = jarset - SHAPES
    require(packed, 'Fixture compile produced no runtime classes')
    require('com/github/tvbox/osc/data/AppDataBase' not in packed,
            'Compile-only shape leaked into the runtime fixture set')
    jar = work / 'fixture.jar'
    with zipfile.ZipFile(jar, 'w') as archive:
        for path in sorted(classes.rglob('*.class')):
            owner = path.relative_to(classes).with_suffix('').as_posix()
            if owner in packed:
                archive.write(path, owner + '.class')
    require(jar_classes(jar) == packed, 'Fixture jar differs from the packaged class set')
    return jar, sorted(packed)


def jar_classes_of_dir(directory):
    return {path.relative_to(directory).with_suffix('').as_posix() for path in directory.rglob('*.class')}


def replay(runner, jar, fixture, work, label):
    work.mkdir(parents=True, exist_ok=False)
    output = work / 'observations.json'
    runner.run([runner.java, '-ea', '-Xmx512m', '-cp', runner.work / 'harness-classes', 'AppDataHarness',
                jar, fixture, '-', work, output], label + '-jvm')
    return json.loads(output.read_text()), output


def actual(runner, dex, out):
    out.mkdir(parents=True, exist_ok=False)
    tree = out / 'smali'
    all_classes = runner.disassemble(dex, tree, 'disassemble-all')
    for owner in TARGETS:
        require(owner in all_classes, 'Missing actual AppData owner: ' + owner)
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
                  actualDaoImplExecuted=False, caseCount=len(CASES), stepCount=len(CASES),
                  assertionCount=ASSERTIONS, independentExpected=dict(status='NOT_RUN'),
                  differential=dict(status='NOT_RUN'), negativeControls=dict(status='NOT_RUN'),
                  negativeControlResults=[], boundaries=[
                      'The three AppData owners are disassembled from the exact input DEX and never compiled from core-src Java.',
                      'AndroidX Room, Context, App, FileUtils, the DAO shapes and the crashed-log seam are recording doubles; no Android code runs.',
                      'get-before-init observes the double that throws on the frozen log seam, so the frozen null return and its message stay visible.',
                      'Seven negative controls mutate only the frozen reference Smali; the candidate DEX is never modified.',
                      'Android ART, Room DAO_Impl, LiveData/Compose and real user databases are outside this replay.'])
    r = None
    try:
        require(ref.is_file() and can.is_file(), 'Both core inputs must exist')
        result.update(referenceCore=dict(path=str(ref), sha256=sha(ref)),
                      candidateCore=dict(path=str(can), sha256=sha(can)))
        calibration = sha(ref) == sha(can)
        result['calibrationOnly'] = calibration
        r = Runner(load(ROOT / 'tools/build.py', 'appdata_build').load_settings(args.config), work)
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
               HERE / 'core_appdata_jvm/AppDataHarness.java'], 'harness')
        ref_side, can_side = actual(r, ref, work / 'reference'), actual(r, can, work / 'candidate')
        result['actualCoreOrigins'] = {
            name: dict(jar=str(side['jar']), jarSha256=side['actualJarSha256'], dexSha256=side['dexSha256'],
                       origin={owner: dict(row, smaliPath=str(row['smaliPath']))
                               for owner, row in side['origin'].items()})
            for name, side in (('reference', ref_side), ('candidate', can_side))}
        result['targetBytecode'] = {name: dict(classes=target_probe(side, 'classBytecodeSha256'),
                                              smali=target_probe(side, 'smaliSha256'))
                                    for name, side in (('reference', ref_side), ('candidate', can_side))}
        # Smali is the spliced artifact, so ownership is decided there. The converted
        # bytecode is secondary: dex2jar drops line tables, so a reviewed nested owner can
        # keep identical instructions while its source-derived debug lines differ.
        result['sourceOwned'] = {owner: (target_probe(ref_side, 'smaliSha256')[owner]
                                         != target_probe(can_side, 'smaliSha256')[owner])
                                 for owner in TARGETS}
        if calibration:
            require(not any(result['sourceOwned'].values()), 'Calibration run must not differ at any owner')
        else:
            require(all(result['sourceOwned'].values()),
                    'An AppData owner is unchanged, so source ownership did not take effect: '
                    + repr(sorted(owner for owner, changed in result['sourceOwned'].items() if not changed)))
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
                'AppData replay did not return every case')
        differences = [dict(case=a.get('name'), reference=a, candidate=b)
                       for a, b in zip(normalized['reference'], normalized['candidate']) if a != b]
        result['independentExpected'] = dict(status='PASS' if not failures else 'FAIL',
                                            assertionCount=ASSERTIONS, failures=failures)
        result['differential'] = dict(status='PASS' if not differences else 'FAIL', differences=differences)
        require(not failures and not differences, 'AppData expected/differential checks failed; see report')
        for kind, selected, owner, find, replace in NEGATIVE_CASES:
            side = actual_mutant = mutant(r, ref_side, kind, kind, selected, owner, find, replace,
                                          work / ('mutant-' + kind))
            observations, path = replay(r, actual_mutant['jar'], fixture, work / ('replay-' + kind), kind)
            errors, count = evaluate(observations, selected)
            row = dict(name=kind, detected=bool(errors), failures=errors, cases=list(selected),
                       owner=owner, assertionCount=count, observations=str(path), observationsSha256=sha(path),
                       mutantJarSha256=sha(side['jar']), mutantSmaliSha256=side['smaliSha256'],
                       candidateCoreSha256=sha(can), candidateDexMutated=False,
                       sourceCoreSha256=sha(ref), evidenceType='actual-bytecode behavior')
            result['negativeControlResults'].append(row)
            require(row['detected'], 'AppData negative mutation escaped: ' + kind)
        rows = result['negativeControlResults']
        result['negativeControls'] = dict(
            status='PASS', count=len(rows), names=[row['name'] for row in rows],
            allDetected=len(rows) == len(NEGATIVES) and all(row['detected'] for row in rows))
        require(result['negativeControls']['allDetected'], 'AppData negative control set incomplete')
        require(result['sourceHashes'] == {name: sha(ROOT / name) for name in source_names},
                'AppData harness sources changed during replay')
        for name, row in result['inputsAndTools'].items():
            require(Path(row['path']).is_file() and sha(Path(row['path'])) == row['sha256'],
                    'AppData tool changed during replay: ' + name)
        require(sha(ref) == result['referenceCore']['sha256'] and sha(can) == result['candidateCore']['sha256'],
                'AppData input changed during replay')
        result['appDataSource'] = dict(dynamicCandidateDexSha256=sha(can), dynamicCandidateUnmodified=True,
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
        print('AppData replay failed: ' + str(error), file=sys.stderr)
        raise SystemExit(1)

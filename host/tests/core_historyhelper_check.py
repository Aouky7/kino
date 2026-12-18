#!/usr/bin/env python3
"""Independent HistoryHelper replay against actual reference/candidate core DEX.

The single spliced owner (HistoryHelper) is never compiled from the project's Java
sources: both sides are disassembled from real DEX bytes, converted to a jar and
replayed under isolated loaders with a recording Hawk double. Sixteen cases cover
the static array, API-line parsing/building/merging, search/API/live-API history
updates and caps, the clear methods and the wrong-storage-type cast.

Eleven negative controls mutate only the frozen reference Smali, so a passing run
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
OWNER = 'com/github/tvbox/osc/util/HistoryHelper'
TARGETS = (OWNER,)
CASES = (
    'static-init', 'build-api-line', 'parse-api-line', 'merge-api-lines',
    'search-history-default', 'search-history-move-front', 'search-history-cap',
    'search-history-null', 'clear-search-history', 'api-history',
    'api-history-existing-no-move', 'api-history-cap', 'live-api-history',
    'live-api-history-cap', 'clear-api-line-list', 'hawk-wrong-type',
)
GET = lambda key: 'get:' + key + ':java.util.ArrayList'
EXPECTED = {
    'static-init': {'array': [30, 50, 100], 'events': []},
    'build-api-line': {
        'lines': ['\t', 'http://b\thttp://b', 'name\t', 'url\turl', 'a\tb\tu', '\t'],
        'events': [],
    },
    'parse-api-line': {
        'names': ['', '', 'name', 'name', 'name', 'a', '', 'name', ''],
        'urls': ['', '', 'name', 'url', 'url', 'b\tc', 'url', '', ''],
        'events': [],
    },
    'merge-api-lines': {
        'merged': [' A \thttp://a ', 'B\thttp://b', 'E\thttp://c', 'G\t  http://d  '],
        'events': [],
    },
    'search-history-default': {
        'stored': ['alpha'], 'storedClass': 'java.util.ArrayList',
        'events': [GET('search_history'), 'put:search_history'],
    },
    'search-history-move-front': {
        'stored': ['alpha', 'old1', 'old2'], 'storedClass': 'java.util.ArrayList',
        'events': [GET('search_history'), 'put:search_history'],
    },
    'search-history-cap': {
        'stored': ['new'] + ['v' + str(i) for i in range(29)],
        'storedClass': 'java.util.ArrayList',
        'events': [GET('search_history'), 'put:search_history'],
    },
    'search-history-null': {
        'stored': [None], 'storedClass': 'java.util.ArrayList',
        'events': [GET('search_history'), 'put:search_history'],
    },
    'clear-search-history': {
        'stored': [], 'storedClass': 'java.util.ArrayList',
        'events': ['put:search_history'],
    },
    'api-history': {
        'storedAfterA': ['a'], 'storedAfterAClass': 'java.util.ArrayList',
        'stored': ['b', 'a'], 'storedClass': 'java.util.ArrayList',
        'events': [GET('api_history'), 'put:api_history',
                   GET('api_history'), 'put:api_history'],
    },
    'api-history-existing-no-move': {
        'stored': ['a', 'b'], 'storedClass': 'java.util.ArrayList',
        'events': [GET('api_history'), 'put:api_history'],
    },
    'api-history-cap': {
        'stored': ['new'] + ['v' + str(i) for i in range(29)],
        'storedClass': 'java.util.ArrayList',
        'events': [GET('api_history'), 'put:api_history'],
    },
    'live-api-history': {
        'stored': ['b', 'a'], 'storedClass': 'java.util.ArrayList',
        'events': [GET('live_api_history'), 'put:live_api_history',
                   GET('live_api_history'), 'put:live_api_history',
                   GET('live_api_history'), 'put:live_api_history'],
    },
    'live-api-history-cap': {
        'stored': ['new'] + ['v' + str(i) for i in range(29)],
        'storedClass': 'java.util.ArrayList',
        'events': [GET('live_api_history'), 'put:live_api_history'],
    },
    'clear-api-line-list': {
        'stored': [], 'storedClass': 'java.util.ArrayList', 'apiLineSource': '',
        'events': ['put:api_line_list', 'put:api_line_source'],
    },
    'hawk-wrong-type': {
        'exceptionClass': 'java.lang.ClassCastException',
        'events': [GET('search_history')],
    },
}
NEGATIVE_CASES = (
    ('historyhelper-clinit-limits', ('static-init',), OWNER,
     '.method static constructor <clinit>()V\n    .registers 3\n\n    const/16 v0, 0x1e',
     '.method static constructor <clinit>()V\n    .registers 3\n\n    const/16 v0, 0x1f'),
    ('historyhelper-build-separator', ('build-api-line',), OWNER,
     '    const-string p0, "\\t"\n\n'
     '    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;',
     '    const-string p0, ":"\n\n'
     '    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;'),
    ('historyhelper-parse-name-chop', ('parse-api-line',), OWNER,
     '    const/4 v1, 0x0\n\n    .line 77\n'
     '    invoke-virtual {p0, v1, v0}, Ljava/lang/String;->substring(II)Ljava/lang/String;',
     '    const/4 v1, 0x1\n\n    .line 77\n'
     '    invoke-virtual {p0, v1, v0}, Ljava/lang/String;->substring(II)Ljava/lang/String;'),
    ('historyhelper-parse-url-no-trim', ('parse-api-line',), OWNER,
     '    :cond_13\n    invoke-virtual {p0}, Ljava/lang/String;->trim()Ljava/lang/String;',
     '    :cond_13\n    invoke-virtual {p0}, Ljava/lang/String;->toString()Ljava/lang/String;'),
    ('historyhelper-merge-overwrites-duplicates', ('merge-api-lines',), OWNER,
     '    invoke-virtual {v0, v2}, Ljava/util/AbstractMap;->containsKey(Ljava/lang/Object;)Z\n\n'
     '    move-result v3\n\n    if-nez v3, :cond_26',
     '    nop\n\n    nop\n\n    nop'),
    ('historyhelper-search-history-append', ('search-history-move-front', 'search-history-cap'), OWNER,
     '    const/4 v2, 0x0\n\n    .line 31\n'
     '    invoke-virtual {v0, v2, p0}, Ljava/util/ArrayList;->add(ILjava/lang/Object;)V',
     '    .line 31\n    invoke-virtual {v0, p0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)V'),
    ('historyhelper-search-history-cap-threshold', ('search-history-cap',), OWNER,
     '    const/16 v2, 0x1e\n\n    if-le p0, v2, :cond_25',
     '    const/16 v2, 0x1f\n\n    if-le p0, v2, :cond_25'),
    ('historyhelper-api-history-key', ('api-history', 'api-history-existing-no-move', 'api-history-cap'), OWNER,
     '    const-string v1, "api_history"', '    const-string v1, "api_history_x"'),
    ('historyhelper-live-api-history-key', ('live-api-history', 'live-api-history-cap'), OWNER,
     '    const-string v1, "live_api_history"', '    const-string v1, "live_api_history_x"'),
    ('historyhelper-clear-search-key', ('clear-search-history',), OWNER,
     '    .line 40\n    new-instance v0, Ljava/util/ArrayList;\n\n'
     '    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V\n\n'
     '    const-string v1, "search_history"',
     '    .line 40\n    new-instance v0, Ljava/util/ArrayList;\n\n'
     '    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V\n\n'
     '    const-string v1, "search_history_x"'),
    ('historyhelper-clear-api-line-source', ('clear-api-line-list',), OWNER,
     '    .line 124\n    const-string v0, "api_line_source"\n\n    const-string v1, ""',
     '    .line 124\n    const-string v0, "api_line_source"\n\n    const-string v1, "x"'),
)
NEGATIVES = tuple(row[0] for row in NEGATIVE_CASES)
RUNNER_SOURCES = ['host/tests/core_historyhelper_check.py',
                  'host/tests/core_historyhelper_jvm/HistoryHelperHarness.java',
                  'host/tests/compatibility_check.py', 'host/tests/jvm/FrameFix.java',
                  'tools/build.py']
FIXTURE_SOURCES = ['host/tests/core_historyhelper_jvm/fixtures/com/orhanobut/hawk/Hawk.java']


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
        require(name in seen, 'HistoryHelper replay is missing case: ' + name)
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
        require(set(TARGETS) <= jar_classes(jar), 'Converted DEX lacks the HistoryHelper owner')
        return jar


def compile_fixtures(runner, work):
    """Compile the recording Hawk double; no target class is compiled."""
    classes = work / 'fixture-classes'
    classes.mkdir()
    sources = sorted((HERE / 'core_historyhelper_jvm/fixtures').rglob('*.java'))
    runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-d', classes, *sources],
               'fixtures')
    jar = work / 'fixture.jar'
    with zipfile.ZipFile(jar, 'w') as archive:
        for path in sorted(classes.rglob('*.class')):
            owner = path.relative_to(classes).with_suffix('').as_posix()
            archive.write(path, owner + '.class')
    classes = sorted(path.relative_to(classes).with_suffix('').as_posix()
                     for path in classes.rglob('*.class'))
    require(classes == ['com/orhanobut/hawk/Hawk'], 'Fixture jar contains unexpected classes')
    return jar, classes


def replay(runner, jar, fixture, work, label):
    work.mkdir(parents=True, exist_ok=False)
    output = work / 'observations.json'
    runner.run([runner.java, '-ea', '-Xmx512m', '-cp', runner.work / 'harness-classes', 'HistoryHelperHarness',
                jar, fixture, '-', work, output], label + '-jvm')
    return json.loads(output.read_text()), output


def actual(runner, dex, out):
    out.mkdir(parents=True, exist_ok=False)
    tree = out / 'smali'
    all_classes = runner.disassemble(dex, tree, 'disassemble-all')
    for owner in TARGETS:
        require(owner in all_classes, 'Missing actual HistoryHelper owner: ' + owner)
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
                      'The HistoryHelper owner is disassembled from the exact input DEX and never compiled from core-src Java.',
                      'Hawk is a recording JVM double; no Android code, real Hawk storage or preferences run.',
                      'Eleven negative controls mutate only the frozen reference Smali; the candidate DEX is never modified.',
                      'Android ART, Hawk disk persistence and UI/Compose consumers are outside this replay.'])
    r = None
    try:
        require(ref.is_file() and can.is_file(), 'Both core inputs must exist')
        result.update(referenceCore=dict(path=str(ref), sha256=sha(ref)),
                      candidateCore=dict(path=str(can), sha256=sha(can)))
        calibration = sha(ref) == sha(can)
        result['calibrationOnly'] = calibration
        r = Runner(load(ROOT / 'tools/build.py', 'historyhelper_build').load_settings(args.config), work)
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
               HERE / 'core_historyhelper_jvm/HistoryHelperHarness.java'], 'harness')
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
                    'The HistoryHelper owner is unchanged, so source ownership did not take effect')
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
                'HistoryHelper replay did not return every case')
        differences = [dict(case=a.get('name'), reference=a, candidate=b)
                       for a, b in zip(normalized['reference'], normalized['candidate']) if a != b]
        result['independentExpected'] = dict(status='PASS' if not failures else 'FAIL',
                                            assertionCount=ASSERTIONS, failures=failures)
        result['differential'] = dict(status='PASS' if not differences else 'FAIL', differences=differences)
        require(not failures and not differences, 'HistoryHelper expected/differential checks failed; see report')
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
            require(row['detected'], 'HistoryHelper negative mutation escaped: ' + kind)
        rows = result['negativeControlResults']
        result['negativeControls'] = dict(
            status='PASS', count=len(rows), names=[row['name'] for row in rows],
            allDetected=len(rows) == len(NEGATIVES) and all(row['detected'] for row in rows))
        require(result['negativeControls']['allDetected'], 'HistoryHelper negative control set incomplete')
        require(result['sourceHashes'] == {name: sha(ROOT / name) for name in source_names},
                'HistoryHelper harness sources changed during replay')
        for name, row in result['inputsAndTools'].items():
            require(Path(row['path']).is_file() and sha(Path(row['path'])) == row['sha256'],
                    'HistoryHelper tool changed during replay: ' + name)
        require(sha(ref) == result['referenceCore']['sha256'] and sha(can) == result['candidateCore']['sha256'],
                'HistoryHelper input changed during replay')
        result['historyHelperSource'] = dict(dynamicCandidateDexSha256=sha(can), dynamicCandidateUnmodified=True,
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
        print('HistoryHelper replay failed: ' + str(error), file=sys.stderr)
        raise SystemExit(1)

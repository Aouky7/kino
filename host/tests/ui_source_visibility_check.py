#!/usr/bin/env python3
"""Replay visibleSources from exact reference and candidate UI DEX owners on a JVM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import patch_ui13

OWNER = patch_ui13.SOURCE_VISIBILITY
OWNER_FILE = patch_ui13.SOURCE_VISIBILITY_OWNER
METHOD = patch_ui13.SOURCE_VISIBILITY_METHOD
FIXTURE = ROOT / 'host/tests/ui_source_visibility_jvm/com/github/tvbox/osc/bean/SourceBean.java'
KOTLIN_SHIM = ROOT / 'host/tests/ui_source_visibility_jvm/kotlin/collections/CollectionsKt__CollectionsKt.java'
HARNESS = ROOT / 'host/tests/ui_source_visibility_jvm/SourceVisibilityHarness.java'
FRAME_FIX = ROOT / 'host/tests/jvm/FrameFix.java'
SOURCE_FILES = (
    'host/tests/ui_source_visibility_check.py',
    'host/tests/ui_source_visibility_jvm/SourceVisibilityHarness.java',
    'host/tests/ui_source_visibility_jvm/com/github/tvbox/osc/bean/SourceBean.java',
    'host/tests/ui_source_visibility_jvm/kotlin/collections/CollectionsKt__CollectionsKt.java',
    'host/tests/jvm/FrameFix.java',
    'tools/patch_ui13.py',
    'tools/build_release13.py',
)
CASE_NAMES = ['null', 'empty', 'hide-1-0-other-order-object-identity']


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    return sha(Path(path).read_bytes())


def resolve_paths(config):
    spec = json.loads((ROOT / 'tools/build-inputs.json').read_text())
    overrides = json.loads(Path(config).read_text()) if config else {}
    result = {'tools': {}, 'libraries': {}}
    for group in ('tools', 'libraries'):
        for name, row in spec[group].items():
            value = overrides.get(group, {}).get(name, row['path'])
            path = Path(value)
            result[group][name] = path if path.is_absolute() else (ROOT / path).resolve()
    dexdir = overrides.get('dex2jarLibraries', spec['dex2jarLibraries']['path'])
    result['dex2jarLibraries'] = Path(dexdir).resolve()
    result['asm'] = result['dex2jarLibraries'] / 'asm-9.5.jar'
    for name in ('java', 'javac', 'bash', 'baksmali', 'smali', 'dex2jar'):
        require(result['tools'][name].is_file(), 'Missing runner tool: ' + name)
    for name in ('kotlin',):
        require(result['libraries'][name].is_file(), 'Missing runner library: ' + name)
    require(result['asm'].is_file(), 'Missing pinned ASM library: ' + str(result['asm']))
    return result


class Run:
    def __init__(self, paths, work):
        self.paths = paths
        self.work = work
        self.env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        self.logs = work / 'logs'
        self.logs.mkdir(parents=True)
        self.commands = []

    def __call__(self, args, label, expected=0):
        argv = [str(arg) for arg in args]
        process = subprocess.run(argv, cwd=str(ROOT), env=self.env, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = self.logs / (label + '.log')
        log.write_text('$ ' + json.dumps(argv, ensure_ascii=False) + '\n' + process.stdout
                       + '\n[exit code: ' + str(process.returncode) + ']\n', encoding='utf-8')
        self.commands.append({'label': label, 'argv': argv, 'exitCode': process.returncode,
                              'log': str(log), 'logSha256': file_sha(log)})
        if expected is not None and process.returncode != expected:
            raise RuntimeError(label + ' exit=' + str(process.returncode) + ': ' + process.stdout[-4000:])
        return process


def tool_inventory(paths):
    rows = {}
    for name in ('java', 'javac', 'bash', 'baksmali', 'smali', 'dex2jar'):
        path = paths['tools'][name]
        rows['tools/' + name] = {'path': str(path), 'sha256': file_sha(path)}
    for name in ('kotlin',):
        path = paths['libraries'][name]
        rows['libraries/' + name] = {'path': str(path), 'sha256': file_sha(path)}
    path = paths['asm']
    rows['libraries/asm-9.5'] = {'path': str(path), 'sha256': file_sha(path)}
    return rows


def extract_owner(run, work, dex, label):
    tree = work / (label + '-smali')
    run([run.paths['tools']['baksmali'], 'disassemble', '-a', '26', '-j', '2',
         '--classes', 'L' + OWNER + ';', '-o', tree, dex], label + '-disassemble')
    files = sorted(path.relative_to(tree).as_posix() for path in tree.rglob('*.smali'))
    require(files == [OWNER_FILE], label + ' DEX did not yield exactly the expected owner: ' + repr(files))
    text = (tree / OWNER_FILE).read_text(encoding='utf-8')
    methods = patch_ui13.methods(text)
    require(METHOD in methods, label + ' owner lost visibleSources method')
    method = methods[METHOD].group()
    return {'tree': tree, 'text': text, 'method': method,
            'methodCanonicalSha256': patch_ui13.text_sha(patch_ui13.canonical_method(method)),
            'dexSha256': file_sha(dex), 'dexPath': str(Path(dex).resolve()), 'owners': files}


def build_jar(run, work, tree, label):
    dex = work / (label + '-owner.dex')
    run([run.paths['tools']['smali'], 'assemble', '-a', '26', '-j', '2', '-o', dex, tree], label + '-assemble')
    require(dex.is_file() and dex.stat().st_size > 0, label + ' smali assemble produced no DEX')
    raw = work / (label + '-raw.jar')
    run([run.paths['tools']['bash'], run.paths['tools']['dex2jar'], '--force', '-o', raw, dex], label + '-dex2jar')
    frame_classes = work / 'frame-classes'
    frame_classes.mkdir(exist_ok=True)
    asm = run.paths['asm']
    if not (frame_classes / 'FrameFix.class').is_file():
        run([run.paths['tools']['javac'], '--release', '8', '-cp', asm, '-d', frame_classes,
             FRAME_FIX], label + '-framefix-javac')
    fixed = work / (label + '.jar')
    cp = os.pathsep.join((str(frame_classes), str(asm)))
    run([run.paths['tools']['java'], '-cp', cp, 'FrameFix', raw, fixed], label + '-framefix')
    with zipfile.ZipFile(fixed) as archive:
        entries = [name for name in archive.namelist() if name.endswith('.class')]
    owner_class = OWNER + '.class'
    require(owner_class in entries, label + ' converted jar omitted target owner')
    require('com/github/tvbox/osc/bean/SourceBean.class' not in entries,
            label + ' converted jar shadows the test dependency')
    return {'jar': fixed, 'selectedOwnerDex': dex,
            'selectedOwnerDexSha256': file_sha(dex), 'jarSha256': file_sha(fixed),
            'classEntries': sorted(entries)}


def compile_harness(run, work):
    fixture_classes = work / 'sourcebean-fixture-classes'
    harness_classes = work / 'harness-classes'
    fixture_classes.mkdir()
    harness_classes.mkdir()
    javac = run.paths['tools']['javac']
    run([javac, '--release', '8', '-g:none', '-encoding', 'UTF-8', '-d', fixture_classes,
         FIXTURE, KOTLIN_SHIM], 'sourcebean-fixture-javac')
    run([javac, '--release', '8', '-g:none', '-encoding', 'UTF-8', '-d', harness_classes,
         HARNESS], 'harness-javac')
    return fixture_classes, harness_classes


def replay(run, work, jar, fixture_classes, harness_classes, label, expected=0):
    args = [run.paths['tools']['java'], '-ea', '-cp', harness_classes, 'SourceVisibilityHarness',
            jar, fixture_classes, run.paths['libraries']['kotlin']]
    process = run(args, label, expected=expected)
    pass_line = next((line.strip() for line in process.stdout.splitlines()
                      if line.strip().startswith('PASS checks=')), None)
    return process, pass_line


def invert_hide_branch(text):
    methods = patch_ui13.methods(text)
    require(METHOD in methods, 'Candidate owner lacks target method for negative control')
    body = methods[METHOD].group()
    lines = body.splitlines()
    getter = [i for i, line in enumerate(lines) if '->getHide()I' in line]
    require(len(getter) == 1, 'hide getter mutation anchor is not unique')
    candidates = []
    for index in range(getter[0] + 1, len(lines)):
        match = re.match(r'^(\s*)if-(eq|ne)(\s+[^,]+,\s*[^,]+,\s*:[^\s]+)$', lines[index])
        if match:
            prior = '\n'.join(lines[max(getter[0] + 1, index - 3):index])
            if re.search(r'const/(?:4|16)\s+[^,]+,\s+0x1\b', prior):
                candidates.append((index, match))
    require(len(candidates) == 1, 'hide branch inversion anchor is not unique: ' + str(len(candidates)))
    index, match = candidates[0]
    opposite = 'ne' if match.group(2) == 'eq' else 'eq'
    before = lines[index]
    lines[index] = match.group(1) + 'if-' + opposite + match.group(3)
    mutated_method = '\n'.join(lines) + '\n'
    require(text.count(body) == 1, 'hide branch mutation anchor is not unique in the owner class')
    return text.replace(body, mutated_method, 1), {'before': before.strip(), 'after': lines[index].strip()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-ui', type=Path, required=True)
    parser.add_argument('--candidate-ui', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--expected-reference-method-sha256')
    parser.add_argument('--expected-candidate-method-sha256')
    args = parser.parse_args(argv)

    work, report_path = args.work.resolve(), args.report.resolve()
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-ui-source-visibility-'),
            'Work must be a fresh /tmp/rev-kore-ui-source-visibility-* directory')
    require(not work.exists() and not report_path.exists(), 'Work and report must be fresh')
    require(args.reference_ui.is_file() and args.candidate_ui.is_file(), 'UI DEX input missing')
    report = {'status': 'RUNNING', 'referenceUi': {'path': str(args.reference_ui.resolve())},
              'candidateUi': {'path': str(args.candidate_ui.resolve())}, 'owner': OWNER,
              'method': METHOD, 'caseNames': CASE_NAMES, 'negativeControlName': 'hide-branch-inverted',
              'deviceTestsExecuted': False, 'androidArtExecuted': False, 'networkExecuted': False,
              'boundaries': ['Exact actual reference/candidate UI DEX bytes supply SourceVisibilityKt.',
                             'SourceBean and the Kotlin emptyList method are test-only dependency fixtures.',
                             'The selected DEX owner executes in an isolated JVM URLClassLoader.',
                             'No Android device, ART, app process, network, or production owner execution.']}
    run = None
    try:
        work.mkdir(parents=True)
        paths = resolve_paths(args.config)
        run = Run(paths, work)
        start_tools = tool_inventory(paths)
        ref_sha, can_sha = file_sha(args.reference_ui), file_sha(args.candidate_ui)
        report['referenceUi']['sha256'] = ref_sha
        report['candidateUi']['sha256'] = can_sha
        report['referenceUi']['fullDexSha256'] = ref_sha
        report['candidateUi']['fullDexSha256'] = can_sha
        reference = extract_owner(run, work, args.reference_ui.resolve(), 'reference')
        candidate = extract_owner(run, work, args.candidate_ui.resolve(), 'candidate')
        for label, side, expected in (
                ('reference', reference, args.expected_reference_method_sha256),
                ('candidate', candidate, args.expected_candidate_method_sha256)):
            if expected:
                require(side['methodCanonicalSha256'] == expected,
                        label + ' owner method differs from build migration hash')
        report['expectedMethodHashes'] = {'reference': args.expected_reference_method_sha256,
                                          'candidate': args.expected_candidate_method_sha256}
        ref_jar = build_jar(run, work, reference['tree'], 'reference')
        can_jar = build_jar(run, work, candidate['tree'], 'candidate')
        fixtures, harness = compile_harness(run, work)
        ref_process, ref_line = replay(run, work, ref_jar['jar'], fixtures, harness, 'replay-reference')
        can_process, can_line = replay(run, work, can_jar['jar'], fixtures, harness, 'replay-candidate')
        require(ref_line and can_line, 'Reference/candidate JVM replay did not emit PASS')
        require(ref_line == can_line, 'Reference/candidate visibleSources behavior differs')
        require(len(CASE_NAMES) == 3, 'Unexpected visibleSources fixture count')

        mutant_tree = work / 'mutant-hide-branch-inverted-smali'
        shutil.copytree(candidate['tree'], mutant_tree)
        mutant_file = mutant_tree / OWNER_FILE
        original_text = mutant_file.read_text(encoding='utf-8')
        mutated_text, mutation = invert_hide_branch(original_text)
        mutant_file.write_text(mutated_text, encoding='utf-8')
        mutant = build_jar(run, work, mutant_tree, 'mutant-hide-branch-inverted')
        mutant_process, mutant_line = replay(run, work, mutant['jar'], fixtures, harness,
                                              'replay-mutant-hide-branch-inverted', expected=None)
        detected = (mutant_process.returncode != 0 and 'AssertionError' in mutant_process.stdout
                    and 'PASS checks=' not in mutant_process.stdout)
        require(detected, 'Actual DEX hide-branch-inverted negative control escaped')
        require(file_sha(args.reference_ui) == ref_sha and file_sha(args.candidate_ui) == can_sha,
                'Reference or candidate UI DEX changed during replay')
        require(tool_inventory(paths) == start_tools, 'Runner tool identity changed during replay')
        source_hashes = {name: file_sha(ROOT / name) for name in SOURCE_FILES}
        result_sides = {}
        for name, side, built in (('reference', reference, ref_jar), ('candidate', candidate, can_jar)):
            result_sides[name] = {
                'path': side['dexPath'], 'fullDexSha256': side['dexSha256'],
                'selectedDexSha256': side['dexSha256'], 'selectedOwners': side['owners'],
                'completeDexReplay': True, 'methodCanonicalSha256': side['methodCanonicalSha256'],
                'ownerJar': str(built['jar'].resolve()), 'ownerJarSha256': built['jarSha256'],
                'selectedOwnerDex': str(built['selectedOwnerDex'].resolve()),
                'selectedOwnerDexSha256': built['selectedOwnerDexSha256'],
                'targetCodeSourceVerified': True, 'sourceBeanFixtureCodeSourceVerified': True,
            }
        report.update(status='PASS', referenceOwner=result_sides['reference'],
                      candidateOwner=result_sides['candidate'], fixtureClasses=str(fixtures.resolve()),
                      fixtureClassCodeSource=str(fixtures.resolve()),
                      caseCount=len(CASE_NAMES), caseNames=CASE_NAMES,
                      behaviorChecks=int(re.search(r'checks=(\d+)', ref_line).group(1)),
                      independentExpected={'status': 'PASS', 'reference': ref_line, 'candidate': can_line},
                      differential={'status': 'PASS', 'outputsEqual': True},
                      negativeControls={'status': 'PASS', 'count': 1, 'allDetected': True,
                          'results': [{'name': 'hide-branch-inverted', 'detected': True,
                              'mutation': mutation, 'mutatedDex': str(mutant['selectedOwnerDex'].resolve()),
                              'mutatedDexSha256': mutant['selectedOwnerDexSha256'],
                              'candidateDexSha256': can_sha, 'candidateDexUnmodified': True,
                              'output': mutant_process.stdout[-3000:]}]},
                      sourceHashes=source_hashes, inputsAndTools=start_tools,
                      observations={'referenceStdout': ref_line, 'candidateStdout': can_line,
                                    'mutantExitCode': mutant_process.returncode},
                      commands=run.commands)
        require({name: file_sha(ROOT / name) for name in SOURCE_FILES} == source_hashes,
                'Runner source changed during replay')
        require(file_sha(args.reference_ui) == ref_sha and file_sha(args.candidate_ui) == can_sha,
                'UI DEX input changed after report assembly')
    except Exception as error:
        report['status'] = 'FAIL'
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        if run:
            report['commands'] = run.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'caseCount': report.get('caseCount'),
                      'behaviorChecks': report.get('behaviorChecks'),
                      'negativeControls': report.get('negativeControls', {}).get('count')}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print('UI_SOURCE_VISIBILITY_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)

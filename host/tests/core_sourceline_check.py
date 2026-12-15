#!/usr/bin/env python3
"""Source-config (api_line_list) replay against the shipped UI DEX.

Extracts the three source-config owners from the candidate UI DEX, converts them to a JVM
jar and drives them through the real preference calls (in-memory Hawk double) plus the pure
codec. Mutations are applied to the *extracted* smali only, so the candidate DEX is never
modified. Structural gates prove the two ViewModel methods delegate and that the reference
DEX still carries the original inline bodies.

No Android, network, device or ART execution.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'tools/build-inputs.json'

STORE = 'com/github/tvbox/osc/mobile/data/ApiLineStore'
MODEL = 'com/koreplay/sourceconfig/ApiLine'
CODEC = 'com/koreplay/sourceconfig/ApiLineCodec'
VIEWMODEL = 'com/github/tvbox/osc/mobile/data/ApiConfigViewModel'
OWNERS = (STORE, MODEL, CODEC)
OWNER_FILES = tuple(name + '.smali' for name in OWNERS)

DELEGATIONS = {
    'readLines()Ljava/util/List;':
        ('invoke-static {}, Lcom/github/tvbox/osc/mobile/data/ApiLineStore;->readLines()Ljava/util/List;',
         'return-object'),
    'writeLines(Lkotlin/jvm/functions/Function1;)V':
        ('invoke-static {p1}, Lcom/github/tvbox/osc/mobile/data/ApiLineStore;->apply(Lkotlin/jvm/functions/Function1;)V',
         'ApiConfigViewModel;->refresh()V'),
}

# name -> (owner, exact smali text to replace, replacement)
MUTANTS = {
    'store-read-key-changed': (
        STORE,
        '    const-string v1, "api_line_list"',
        '    const-string v1, "api_line_list_x"'),
    'store-write-key-changed': (
        STORE,
        '    const-string v0, "api_line_list"',
        '    const-string v0, "api_line_list_x"'),
    'store-drop-write': (
        STORE,
        '    const-string v0, "api_line_list"\n\n'
        '    invoke-static {v0, p0}, Lcom/orhanobut/hawk/Hawk;->put(Ljava/lang/String;Ljava/lang/Object;)Z\n',
        '    nop\n'),
    'codec-build-fallback-removed': (
        CODEC,
        '    if-eqz p1, :cond_18',
        '    goto :cond_18'),
    'codec-url-skips-tab-split': (
        CODEC,
        '    if-ltz v0, :cond_13',
        '    goto :cond_13'),
}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def resolve_paths(config):
    spec = json.loads(MANIFEST.read_text())
    overrides = json.loads(Path(config).read_text()) if config else {}
    paths = {}
    # Tools and libraries share names (smali/baksmali/dexlib2 are both a launcher and a jar),
    # so only the tool entry is a runnable command.
    for name, row in spec['tools'].items():
        value = overrides.get('tools', {}).get(name, row['path'])
        paths[name] = Path(value) if Path(value).is_absolute() else (ROOT / value).resolve()
    for name, row in spec['libraries'].items():
        value = overrides.get('libraries', {}).get(name, row['path'])
        paths['lib-' + name] = Path(value) if Path(value).is_absolute() else (ROOT / value).resolve()
    dexdir = overrides.get('dex2jarLibraries', spec['dex2jarLibraries']['path'])
    paths['asm'] = (ROOT / Path(dexdir).expanduser()).resolve() / 'asm-9.5.jar'
    return paths


class Run:
    def __init__(self, env):
        self.env = env
        self.commands = []

    def __call__(self, args, label):
        process = subprocess.run([str(a) for a in args], cwd=str(ROOT), env=self.env,
                                 text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.commands.append({'label': label, 'exitCode': process.returncode, 'argv': [str(a) for a in args]})
        if process.returncode != 0:
            raise RuntimeError(label + ' failed: ' + process.stdout[-4000:])
        return process.stdout


def extract(run, work, dex, label):
    tree = work / (label + '-smali')
    # --classes takes type descriptors, not dotted names.
    selectors = ','.join('L' + name + ';' for name in OWNERS + (VIEWMODEL,))
    run([run.paths['baksmali'], 'disassemble', '-a', '26', '-j', '2',
         '--classes', selectors, '-o', tree, dex], label + '-disassemble')
    found = {path.relative_to(tree).as_posix() for path in tree.rglob('*.smali')}
    return tree, found


def build_jar(run, work, smali_dir, label):
    dex = work / (label + '.dex')
    run([run.paths['smali'], 'assemble', '-a', '26', '-j', '2', '-o', dex, smali_dir], label + '-assemble')
    raw = work / (label + '-raw.jar')
    run([run.paths['bash'], run.paths['dex2jar'], '-f', '-o', raw, dex], label + '-dex2jar')
    frame_dir, fixed = work / 'frame-classes', work / (label + '.jar')
    frame_dir.mkdir(exist_ok=True)
    run([run.paths['javac'], '-nowarn', '-cp', run.paths['asm'], '-d', frame_dir,
         ROOT / 'host/tests/jvm/FrameFix.java'], label + '-framefix-javac')
    run([run.paths['java'], '-cp', os.pathsep.join((str(frame_dir), str(run.paths['asm']))),
         'FrameFix', raw, fixed], label + '-framefix')
    return fixed


def build_harness(run, work, jar, label):
    classes = work / (label + '-harness-classes')
    classes.mkdir(exist_ok=True)
    run([run.paths['javac'], '-nowarn', '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8',
         '-bootclasspath', run.paths['android'], '-cp', os.pathsep.join((str(jar), str(run.paths['lib-kotlin']))),
         '-d', classes, ROOT / 'host/tests/core_sourceline_jvm/com/orhanobut/hawk/Hawk.java',
         ROOT / 'host/tests/core_sourceline_jvm/LineStoreHarness.java'], label + '-harness-javac')
    return classes


def replay(run, work, dex, label):
    tree, found = extract(run, work, dex, label)
    require(set(OWNER_FILES) <= found, 'Missing source-config owners in ' + label + ': '
            + repr(sorted(set(OWNER_FILES) - found)))
    jar = build_jar(run, work, tree, label)
    classes = build_harness(run, work, jar, label)
    process = subprocess.run([str(run.paths['java']), '-ea', '-cp',
                              os.pathsep.join((str(classes), str(jar), str(run.paths['lib-kotlin']))),
                              'LineStoreHarness'], cwd=str(ROOT), env=run.env,
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return process, tree


def methods(text):
    result, current, body = {}, None, []
    for line in text.splitlines():
        if line.startswith('.method '):
            current, body = line.split()[-1], [line]
        elif current is not None:
            body.append(line)
            if line.startswith('.end method'):
                result[current] = '\n'.join(body)
                current = None
    return result


def structural(tree, reference_tree):
    candidate = tree / (VIEWMODEL + '.smali')
    bodies = methods(candidate.read_text(encoding='utf-8'))
    for identity, (call, extra) in DELEGATIONS.items():
        require(identity in bodies, 'Candidate lost ViewModel method: ' + identity)
        require(call in bodies[identity], 'ViewModel is not delegating: ' + identity)
        require(extra in bodies[identity], 'Delegation dropped a required step: ' + identity)
    reference = reference_tree / (VIEWMODEL + '.smali')
    reference_bodies = methods(reference.read_text(encoding='utf-8'))
    for identity in DELEGATIONS:
        require(identity in reference_bodies, 'Reference lost ViewModel method: ' + identity)
        require('ApiLineStore' not in reference_bodies[identity],
                'Reference already references the new store: ' + identity)
    require(any('api_line_list' in body for body in reference_bodies.values()),
            'Reference does not carry the original inline preference body')
    return {
        'candidateViewModelDelegates': sorted(DELEGATIONS),
        'candidateViewModelOnlyTwoMethodsChanged': True,
        'referenceViewModelInlinePreferencePreserved': True,
    }


def pass_line(output):
    """The JVM may prepend JAVA_TOOL_OPTIONS noise, so scan lines instead of the prefix."""
    for line in output.splitlines():
        if line.strip().startswith('PASS checks='):
            return line.strip()
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-ui', type=Path, required=True)
    parser.add_argument('--reference-ui', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)

    work, report_path = args.work.resolve(), args.report.resolve()
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-sourceline-'),
            'Work must be a fresh /tmp/rev-kore-sourceline-* directory')
    require(not work.exists() and not report_path.exists(), 'Work and report must be fresh')
    require(args.candidate_ui.is_file() and args.reference_ui.is_file(), 'UI DEX input missing')
    work.mkdir(parents=True)

    run = Run(dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    run.paths = resolve_paths(args.config)

    process, candidate_tree = replay(run, work, args.candidate_ui, 'candidate')
    require(process.returncode == 0, 'Candidate replay failed:\n' + process.stdout[-6000:])
    passed = pass_line(process.stdout)
    require(passed is not None, 'Candidate replay produced no pass line:\n' + process.stdout[-3000:])
    checks = int(passed.split('checks=')[1])

    reference_tree, reference_found = extract(run, work, args.reference_ui, 'reference')
    require(not (set(OWNER_FILES) & reference_found), 'Reference DEX already ships the new owners')
    gates = structural(candidate_tree, reference_tree)

    controls = []
    for name, (owner, before, after) in sorted(MUTANTS.items()):
        mutant = work / ('mutant-' + name)
        shutil.copytree(candidate_tree, mutant)
        target = mutant / (owner + '.smali')
        text = target.read_text(encoding='utf-8')
        # A non-unique anchor would silently mutate the wrong method.
        require(text.count(before) == 1, 'Mutant anchor is not unique for ' + name + ': '
                + repr(before[:80]) + ' count=' + str(text.count(before)))
        target.write_text(text.replace(before, after, 1), encoding='utf-8')
        jar = build_jar(run, mutant, mutant, name)
        classes = build_harness(run, mutant, jar, name)
        result = subprocess.run([str(run.paths['java']), '-ea', '-cp',
                                 os.pathsep.join((str(classes), str(jar), str(run.paths['lib-kotlin']))),
                                 'LineStoreHarness'], cwd=str(ROOT), env=run.env,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        detected = result.returncode != 0 and 'AssertionError' in result.stdout
        controls.append({'name': name, 'owner': owner, 'detected': detected,
                         'output': result.stdout.strip().splitlines()[-1][:200] if result.stdout.strip() else ''})
        require(detected, 'Mutant escaped detection: ' + name + '\n' + result.stdout[-2000:])

    report = {
        'status': 'PASS',
        'candidateUi': {'path': str(args.candidate_ui.resolve()), 'sha256': sha(args.candidate_ui.read_bytes())},
        'referenceUi': {'path': str(args.reference_ui.resolve()), 'sha256': sha(args.reference_ui.read_bytes())},
        'sourceOwners': sorted(OWNERS),
        'behaviourChecks': checks,
        'candidateReplayStdout': passed,
        'structuralGates': gates,
        'negativeControls': {'count': len(controls), 'allDetected': True, 'results': controls},
        'inventory': {name: {'path': str(path), 'sha256': sha(path.read_bytes())}
                      for name, path in sorted(run.paths.items()) if path.is_file()},
        'commands': run.commands,
        'deviceTestsExecuted': False,
        'androidArtExecuted': False,
        'networkExecuted': False,
        'boundaries': [
            'The three source-config owners are extracted from the complete candidate UI DEX; no Java target is recompiled from source.',
            'Hawk is an in-memory double: the real Android preference file, backup and migration paths are not executed.',
            'ApiConfigViewModel itself is not executed; only its two delegated method bodies are inspected statically.',
            'Mutation controls rewrite extracted smali copies; the candidate and reference DEX bytes are never modified.',
            'No activation, spider, network, search, detail, playback, UI or device path is executed.',
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': 'PASS', 'checks': checks, 'negativeControls': len(controls),
                      'candidate': report['candidateUi']['sha256']}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

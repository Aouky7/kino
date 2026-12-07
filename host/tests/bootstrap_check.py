#!/usr/bin/env python3
"""Compare complete actual Bootstrap DEX targets on a bounded, controlled JVM."""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compatibility_check import ROOT, HOST_SHA, METHODS, Runner, dependencies, require, sha
from runtime_check import class_names, compare

REFERENCE_SHA = '0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d'
OWNER = 'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap'
TARGETS = (OWNER,) + tuple(OWNER + '$' + x for x in ('CountingStream', 'Entry', 'PackWriter', 'Staged'))
COMMON = tuple('com/github/tvbox/osc/mobile/bootstrap/$$ExternalSynthetic$kp$' + x for x in (
    '0c7d9850bd04538cfa9cb4fa17a771ac', '39a33da5001c7f1dd415e38bef3aaa4f',
    '4b62fd5d966245a9f59c5875ae2768ac', '65ed3ef2413b9148d116cd62e6764946',
    'a03ed2522adbe7ffacee9efd8480b2a5', 'a5a8d27ac5607ae2f1fa55d59b19112c',
    'ab4609ad870c9a1a3537f9fc4f3a0317', 'ebb615b5756e1e3591c267039ac2dd98',
    'fe8636a158f98ff779230f7c9d67ab02')) + (
    OWNER + '-IA', 'okhttp3/$$ExternalSynthetic$kp$1b807f214c1ef1a7cd968b6762c096d2')


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'candidate-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    settings = load(ROOT / 'tools/build.py', 'bootstrap_settings').load_settings(args.config)
    reference, candidate, work, report_path = (getattr(args, name).resolve() for name in
                                             ('reference_dex', 'candidate_dex', 'work', 'report'))
    require(reference.is_file() and candidate.is_file(), 'Both input DEX files must exist')
    require(sha(reference) == REFERENCE_SHA, 'Reference must be issued Hotfix2 primary DEX')
    require(not work.exists() and not report_path.exists(), 'Work and report paths must be new')
    require(report_path not in (reference, candidate), 'Report overlaps an input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
                  referenceApkSha256=HOST_SHA, inputsAndTools=checked, deviceTestsExecuted=False,
                  testSources={str(p.relative_to(ROOT)): sha(p) for p in sorted((
                      Path(__file__).resolve(), HERE / 'jvm/BootstrapHarness.java',
                      HERE / 'bootstrap-fixtures/boundaries.py', HERE / 'bootstrap-fixtures/RestoreMarker.java',
                      HERE / 'jvm/FrameFix.java', HERE / 'compatibility_check.py', HERE / 'runtime_check.py',
                      *sorted((HERE / 'jvm/org/json').glob('*.java'))))},
                  boundaries=[
                      'All five complete actual input DEX classes execute after smali/dex2jar/ASM conversion. Production Java is never compiled.',
                      'Issued synthetic forwarding, IA marker and IOException throw helper remain fixed separate actual bytecode. A test-only ASM pass restores the renamed empty IA marker from dex2jar to the original CapabilityBootstrap-IA name after asserting it has no fields or methods; executable target bodies are not patched.',
                      'Every case has a fresh parentless URLClassLoader; exact canonical CodeSource is checked for every target and fixed helper. Harness and dependency target shadowing is rejected.',
                      'File I/O, ZIP content/CRC/alignment, JCA hashes and issued public-certificate signature verification, Java reflection and exception chains use real JVM implementations.',
                      'Android Context/AssetManager/clock/log/process/looper and dalvik loaders are explicit programmable JVM boundaries. Process.killProcess only records a fixture call.',
                      'NativeIdentity authentication/key/token/decrypt and OpenPluginLoader/PluginCompatibility/OptionalFfmpegPreloader are controlled boundaries, not production implementations.',
                      'Synthetic encrypted bytes and a deterministic synthetic plaintext ZIP cross the decrypt boundary. All ten JNI arguments are independently checked; real target hash/classification/ZIP packing/native-file validation/cache publication then execute. This does not exercise actual payload decryption.',
                      'Install scenarios cover the installed fast return and listed authentication/manifest/signature/package/key rejection paths; successful post-authentication core loading/native preload and Android installation remain unexecuted.',
                      'Token wipe assertions inspect the actual returned fixture array; the cache HMAC/token algorithm itself is not under test.',
                      'JSON uses the existing read-only JSR-353 boundary adapter; this is not Android org.json conformance.',
                      'No private signing key or user plugin is read. Authentic issued manifest/signature bytes are copied unchanged solely for public signature-verification branches.',
                      'No Android/ART hidden-API enforcement, actual DEX injection, JNI/native crypto, real encrypted plugin, native preload or device behavior is validated.',
                      'directMethods records explicit target reflection entrypoints; it is not instruction/branch coverage. Unexecuted methods and significant boundaries remain listed.',
                  ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        frames = work / 'frame-classes'
        frames.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frames,
                    HERE / 'jvm/FrameFix.java', HERE / 'bootstrap-fixtures/RestoreMarker.java'], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frames, asm)))
        common = work / 'common'
        common.mkdir()
        found = set()
        with zipfile.ZipFile(settings['inputs']['host']) as issued:
            for member in ('classes.dex', 'classes2.dex'):
                dex = common / member
                dex.write_bytes(issued.read(member))
                selected = common / (member + '-selected')
                runner.disassemble(dex, COMMON, selected, 'common-' + member.replace('.', '-'))
                for source in selected.rglob('*.smali'):
                    relative = source.relative_to(selected)
                    require(relative.as_posix() not in found, 'Duplicate fixed issued common class')
                    found.add(relative.as_posix())
                    target = common / 'smali' / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(source.read_text())
                dex.unlink()
        require(found == {x + '.smali' for x in COMMON}, 'Missing fixed issued common class')
        # dex2jar normalizes the empty marker's '-' to '_'; no executable target body is changed.
        marker = common / 'smali' / (OWNER + '-IA.smali')
        marker.rename(marker.with_name('CapabilityBootstrap_IA.smali'))
        normalized_common = runner.convert(common / 'smali', common, 'common')
        common_jar = common / 'marker-restored.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'RestoreMarker',
                    normalized_common, common_jar], 'restore-empty-ia-marker')
        require(class_names(common_jar) == {x + '.class' for x in COMMON}, 'Restored common class set differs')
        actual, counts, methods = {}, {}, {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            destination = work / label
            destination.mkdir()
            tree = destination / 'smali'
            runner.disassemble(dex, TARGETS, tree, label + '-select')
            files = sorted(tree.rglob('*.smali'))
            require({p.relative_to(tree).with_suffix('').as_posix() for p in files} == set(TARGETS),
                    label + ' lacks exact Bootstrap classes')
            methods[label] = {p.relative_to(tree).as_posix(): [b.splitlines()[0].split('(')[0].split()[-1]
                              for b in METHODS.findall(p.read_text())] for p in files}
            counts[label] = {name: len(items) for name, items in methods[label].items()}
            actual[label] = runner.convert(tree, destination, label)
        boundary = load(HERE / 'bootstrap-fixtures/boundaries.py', 'bootstrap_boundaries')
        sources = work / 'boundary-src'
        for name, text in boundary.STUBS.items():
            path = sources / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + '\n')
        fixtures = work / 'fixtures'
        fixtures.mkdir()
        with zipfile.ZipFile(settings['inputs']['host']) as issued:
            manifest = issued.read('assets/koreplay/protection.json')
            signature = issued.read('assets/koreplay/protection.sig')
        with zipfile.ZipFile(fixtures / 'signed-host.apk', 'w') as output:
            output.writestr('assets/koreplay/protection.json', manifest)
            output.writestr('assets/koreplay/protection.sig', signature)
        (fixtures / 'key-id.txt').write_text(json.loads(manifest)['pluginSystem']['keyId'])
        classes = work / 'harness-classes'
        classes.mkdir()
        json_jar = settings['libraries']['json']
        cp = os.pathsep.join(map(str, (actual['reference'], common_jar, json_jar)))
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', cp, '-d', classes,
                    *sorted(sources.rglob('*.java')), *sorted((HERE / 'jvm/org/json').glob('*.java')),
                    HERE / 'jvm/BootstrapHarness.java'], 'javac-harness')
        forbidden = {x + '.class' for x in TARGETS}
        require(not any((classes / x).exists() for x in forbidden), 'Harness shadows a target')
        require(not any((classes / (x + '.class')).exists() for x in COMMON), 'Harness shadows fixed common bytecode')
        for path in (common_jar, json_jar, settings['libraries']['kotlin']):
            require(not class_names(path) & forbidden, 'Dependency shadows target: ' + str(path))
        values = {}
        for label in ('reference', 'candidate'):
            output = work / (label + '-results.json')
            runtime_cp = os.pathsep.join(map(str, (classes, actual[label], common_jar, json_jar)))
            cases_root = work / (label + '-files')
            runner.run([runner.tools['java'], '-ea', '-Xmx192m', '-cp', runtime_cp, 'BootstrapHarness',
                        output, actual[label], common_jar, fixtures, cases_root], label + '-jvm')
            values[label] = json.loads(output.read_text())
            require(values[label]['targetOriginsVerified'] is True, 'Target origin verification failed')
        before, after = (values[x]['cases'] for x in ('reference', 'candidate'))
        failures, assertions = compare(before, after)
        names = methods['reference'][OWNER + '.smali']
        called = sorted(set(values['reference']['directMethods']))
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(before), assertionCount=assertions,
                      differentialMatch=before == after, referenceExpectationsMatch=not any(
                          x['kind'] == 'reference-expectation' for x in failures), targetOriginsVerified=True,
                      targetClassOrigins={x: values[x]['origins'] for x in values},
                      commonClassOrigins={x: values[x]['commonOrigins'] for x in values},
                      targetMethodCounts=counts, directMethods=called,
                      methodsNotDirectlyInvoked=sorted(set(names) - set(called)),
                      failures=failures, cases=[dict(row, candidate=after[i]['actual']) for i, row in enumerate(before)])
        require(not failures, 'Bootstrap regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['commands'] = runner.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('status', 'caseCount', 'assertionCount', 'differentialMatch',
                                                'referenceExpectationsMatch', 'targetOriginsVerified')}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)

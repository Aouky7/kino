#!/usr/bin/env python3
"""Replay frozen Hotfix2 host suites against the unmodified build.13 Own DEX pair.

Screen's legacy primary argument carries its singleton's actual secondary DEX.
Bootstrap retains the raw old-fixture result, then uses a signed 10010 input
fixture and an explicit four-case version probe. No candidate DEX is patched.
"""
from __future__ import annotations
import argparse
import ast
import copy
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / 'host/tests'
BASE = ROOT / 'out/upstream-build13-20261207'
CANDIDATE = BASE / 'host13/second-build'
OUT = BASE / 'regression'
sys.path[:0] = [str(TESTS), str(ROOT / 'tools')]
from compatibility_check import HOST_SHA, Runner, dependencies, require, sha
import build as settings_module

SUITES = ('compatibility', 'plugin_system', 'installer', 'runtime', 'bootstrap',
          'manager', 'downloader', 'models', 'screen')
PRIMARY = {'installer', 'runtime', 'bootstrap'}
PINS = {
    'referencePrimary': '0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d',
    'referenceSecondary': '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc',
    'candidatePrimary': '2379b8a8744ef24d77c971bd7746845f035b7f1d97df4a3749ea4263c35295de',
    'candidateSecondary': '5cacd926722bc0260ba60a75f57bd732699184aa46f9199f444be23cbcb56537',
}


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def source_hashes():
    paths = [p for p in TESTS.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    paths += [ROOT / 'tools/build.py', Path(__file__).resolve(),
              ROOT / 'tools/test_regress_host13.py']
    return {str(p.relative_to(ROOT)): sha(p) for p in paths if p.is_file()}


def dependency_snapshot(settings):
    """Freeze only consumed configuration, allowing independent release targets."""
    names = dict(inputs=('host',), tools=('java', 'javac', 'bash', 'smali', 'baksmali', 'dex2jar', 'android'),
                 libraries=('json', 'kotlin', 'smali', 'baksmali', 'dexlib2', 'coroutines'))
    spec = settings['manifest']
    result = {group: {name: dict({key: value for key, value in spec[group][name].items() if key != 'targets'},
                                path=str(settings[group][name]))
                      for name in selected} for group, selected in names.items()}
    result.update(archive=str(settings['archive']), signerSha256=spec['signerSha256'],
                  dex2jarLibraries=dict(spec['dex2jarLibraries'], path=str(settings['dex2jarLibraries'])))
    return result


def regression_dependencies(settings):
    checked = dependencies(settings)
    for group, name in (('tools', 'android'), ('libraries', 'coroutines')):
        path = settings[group][name]
        require(path.is_file(), 'Missing ' + group + '/' + name + ': ' + str(path))
        digest = sha(path)
        require(digest == settings['manifest'][group][name]['sha256'], 'SHA-256 mismatch: ' + group + '/' + name)
        checked[group + '/' + name] = dict(path=str(path), sha256=digest)
    return checked


def candidate_pins(candidate, build_report):
    require(build_report['status'] == 'PASS' and build_report['versionCode'] == 10010 and
            build_report['applicationId'] == 'com.koreplay.ownapp', 'Wrong migration build report')
    pins = dict(PINS)
    for member, key in (('classes.dex', 'candidatePrimary'), ('classes2.dex', 'candidateSecondary')):
        digest = build_report['dex'][member]['sha256']
        require(isinstance(digest, str) and len(digest) == 64 and
                all(char in '0123456789abcdef' for char in digest), 'Invalid candidate SHA: ' + member)
        if candidate.resolve() == CANDIDATE.resolve():
            require(digest == PINS[key], 'Build report candidate SHA differs')
        pins[key] = digest
    return pins


def verify_inputs(inputs, pins=PINS):
    for name, path in inputs.items():
        require(path.is_file() and sha(path) == pins[name], 'Frozen DEX input changed: ' + name)


def verify_checkpoint(previous, report):
    require(previous['sourceHashes'] == report['sourceHashes'],
            'Frozen runner/source drift prevents reuse of prior results')
    require(all(previous[key] == report[key] for key in ('inputs', 'tools', 'buildReport')),
            'Checkpoint input/tool/build identity differs')
    require(previous['dependencySnapshot'] == report['dependencySnapshot'],
            'Consumed dependency configuration changed')


def read_java_command(work, label):
    line = (work / 'logs' / (label + '-jvm.log')).read_text().splitlines()[0]
    require(line.startswith('$ '), 'Missing original JVM command')
    command = ast.literal_eval(line[2:])
    require(isinstance(command, list) and '-cp' in command, 'Invalid original JVM command')
    return command


def result_gate(name, exit_code, result, expected_sha):
    require(exit_code == 0 and result.get('status') == 'PASS', name + ': original runner did not pass')
    require(result.get('referenceExpectationsMatch') is True and result.get('differentialMatch') is True,
            name + ': independent expectations or differential mismatch')
    require(result.get('candidateDexSha256') == expected_sha, name + ': wrong candidate DEX report')
    require(result.get('caseCount', 0) > 0 and result.get('assertionCount', 0) > 0, name + ': empty result')
    if name != 'compatibility':
        require(result.get('targetOriginsVerified') is True, name + ': target origins not verified')


def verify_suite_dependencies(result, checked):
    require(bool(result.get('inputsAndTools')) and all(
        checked.get(key) == value for key, value in result['inputsAndTools'].items()),
        'Suite consumed different dependency paths or bytes')


def legacy_bootstrap_difference(before, after):
    expected = copy.deepcopy(before)
    rows = [row for row in expected if row['name'] == 'install-key-mismatch']
    require(len(rows) == 1 and rows[0]['actual']['capabilities'] == ['host'], 'Old Bootstrap version sentinel changed')
    rows[0]['actual']['capabilities'] = []
    require(after == expected, 'Raw Bootstrap drift exceeds the one explicit old-version fixture difference')


def expected_version(side, fixture_version):
    accepted = fixture_version == (10009 if side == 'reference' else 10010)
    return dict(error='java.lang.SecurityException',
                message='Plugin key version unavailable' if accepted else 'Wrong capability version',
                capabilities=['host'] if accepted else [], keyWiped=True)


def verify_version_rows(rows):
    require(len(rows) == 4, 'Expected four explicit Bootstrap version observations')
    seen = set()
    assertions = 0
    for row in rows:
        identity = (row['side'], row['fixtureVersion'])
        require(identity not in seen and identity[0] in ('reference', 'candidate') and identity[1] in (10009, 10010),
                'Invalid or repeated Bootstrap version observation')
        seen.add(identity)
        expected = expected_version(*identity)
        require(row['actual'] == expected, 'Bootstrap explicit version expectation failed: ' + repr(identity))
        assertions += len(expected)
    return assertions


VERSION_PROBE = r'''import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;
public final class Host13VersionProbe {
 public static void main(String[] a)throws Exception {
  String[] cp=a[0].split(java.util.regex.Pattern.quote(File.pathSeparator));URL[] urls=new URL[cp.length];
  for(int i=0;i<cp.length;i++)urls[i]=new File(cp[i]).toURI().toURL();
  JsonArrayBuilder rows=Json.createArrayBuilder();
  for(int v:new int[]{10009,10010})try(URLClassLoader loader=new URLClassLoader(urls,null)){
   Class<?> context=Class.forName("android.content.Context",true,loader);
   File root=new File(a[3],"v"+v);if(!root.mkdirs())throw new AssertionError(root);
   Object ctx=context.getConstructor(File.class,String.class).newInstance(root,new File(a[2],"v"+v+".apk").toString());
   Class<?> nativeIdentity=Class.forName("com.github.tvbox.osc.mobile.security.NativeIdentity",true,loader);
   byte[] key=new byte[32];Arrays.fill(key,(byte)0x5a);nativeIdentity.getField("key").set(null,key);
   Class<?> target=Class.forName("com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap",true,loader);
   File origin=new File(target.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();
   if(!origin.equals(new File(a[1]).getCanonicalFile()))throw new AssertionError("Wrong target origin "+origin);
   String error="none",message="none";
   try{target.getDeclaredMethod("install",context).invoke(null,ctx);}
   catch(InvocationTargetException e){Throwable cause=e.getCause();error=cause.getClass().getName();message=String.valueOf(cause.getMessage());}
   Method caps=target.getDeclaredMethod("installedCapabilities");caps.setAccessible(true);
   JsonArrayBuilder capabilities=Json.createArrayBuilder();for(Object cap:(Iterable<?>)caps.invoke(null))capabilities.add(String.valueOf(cap));
   boolean wiped=true;for(byte b:key)wiped&=b==0;
   rows.add(Json.createObjectBuilder().add("side",a[4]).add("fixtureVersion",v).add("origin",origin.toString())
     .add("actual",Json.createObjectBuilder().add("error",error).add("message",message).add("capabilities",capabilities).add("keyWiped",wiped)));
  }
  Files.write(Paths.get(a[5]),rows.build().toString().getBytes(StandardCharsets.UTF_8));
 }
}'''

ORIGIN_PROBE = r'''import java.io.*;import java.net.*;
public final class Host13Origins {
 public static void main(String[] a)throws Exception {
  String[] cp=a[0].split(java.util.regex.Pattern.quote(File.pathSeparator));URL[] urls=new URL[cp.length];
  for(int i=0;i<cp.length;i++)urls[i]=new File(cp[i]).toURI().toURL();
  try(URLClassLoader loader=new URLClassLoader(urls,null)){
   File wanted=new File(a[1]).getCanonicalFile();
   for(int i=2;i<a.length;i++){
    Class<?> cls=Class.forName(a[i],false,loader);File origin=new File(cls.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();
    if(!origin.equals(wanted))throw new AssertionError("Shadowed "+a[i]+" at "+origin);System.out.println(a[i]+"="+origin);
   }
  }
 }
}'''


def signed_version_fixtures(settings, destination):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import Encoding, pkcs12
    with zipfile.ZipFile(settings['inputs']['host']) as archive:
        raw = archive.read('assets/koreplay/protection.json')
        signature = archive.read('assets/koreplay/protection.sig')
    metadata = json.loads(raw)
    require(metadata['versionCode'] == 10009, 'Old signed fixture version drift')
    key, cert, _ = pkcs12.load_key_and_certificates(
        (settings['archive'] / 'kore-own.keystore').read_bytes(),
        (settings['archive'] / 'keystore-password.txt').read_bytes().strip())
    require(hashlib.sha256(cert.public_bytes(Encoding.DER)).hexdigest() == settings['manifest']['signerSha256'],
            'Synthetic fixture signer differs from the pinned Own identity')
    destination.mkdir()
    records = {}
    for version_code in (10009, 10010):
        if version_code == 10009:
            manifest, sig = raw, signature
        else:
            updated = dict(metadata, versionCode=version_code)
            manifest = json.dumps(updated, ensure_ascii=False, separators=(',', ':')).encode()
            sig = key.sign(manifest, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(sig, manifest, padding.PKCS1v15(), hashes.SHA256())
        target = destination / ('v' + str(version_code) + '.apk')
        with zipfile.ZipFile(target, 'x') as archive:
            archive.writestr('assets/koreplay/protection.json', manifest)
            archive.writestr('assets/koreplay/protection.sig', sig)
        records[str(version_code)] = dict(manifestSha256=hashlib.sha256(manifest).hexdigest(),
                                         signatureSha256=hashlib.sha256(sig).hexdigest(), rsaVerified=True)
    return records


def bootstrap_version_aware(settings, work, out, raw_report, exit_code):
    require(exit_code == 1 and raw_report.get('status') == 'FAIL' and raw_report.get('referenceExpectationsMatch') is True,
            'Expected recorded old-fixture Bootstrap failure')
    require(raw_report.get('targetOriginsVerified') is True, 'Bootstrap origin gate missing')
    before = json.loads((work / 'reference-results.json').read_text())
    after = json.loads((work / 'candidate-results.json').read_text())
    legacy_bootstrap_difference(before['cases'], after['cases'])
    runner = Runner(settings, work)
    fixtures = work / 'version-fixtures'
    fixture_records = signed_version_fixtures(settings, fixtures)
    fixture10010 = work / 'fixtures-10010'
    fixture10010.mkdir()
    shutil.copy2(fixtures / 'v10010.apk', fixture10010 / 'signed-host.apk')
    shutil.copy2(work / 'fixtures/key-id.txt', fixture10010 / 'key-id.txt')
    command = read_java_command(work, 'candidate')
    cp = command[command.index('-cp') + 1]
    observed_path = work / 'candidate-10010-results.json'
    command[-5] = str(observed_path)
    command[-2] = str(fixture10010)
    command[-1] = str(work / 'candidate-10010-files')
    runner.run(command, 'candidate-10010-jvm')
    observed = json.loads(observed_path.read_text())
    from runtime_check import compare
    failures, assertion_count = compare(before['cases'], observed['cases'])
    require(not failures and observed['targetOriginsVerified'] is True, 'Bootstrap 10010 full replay failed: ' + repr(failures[:4]))
    probe = work / 'Host13VersionProbe.java'
    probe.write_text(VERSION_PROBE)
    classes = work / 'version-probe-classes'
    classes.mkdir()
    json_jar = settings['libraries']['json']
    runner.run([settings['tools']['javac'], '--release', '8', '-cp', json_jar, '-d', classes, probe], 'version-probe-javac')
    rows = []
    for side in ('reference', 'candidate'):
        actual_command = read_java_command(work, side)
        runtime_cp = actual_command[actual_command.index('-cp') + 1]
        result = work / ('version-' + side + '.json')
        runner.run([settings['tools']['java'], '-ea', '-cp', os.pathsep.join(map(str, (classes, json_jar))),
                    'Host13VersionProbe', runtime_cp, work / side / 'actual.jar', fixtures,
                    work / ('version-' + side + '-files'), side, result], 'version-probe-' + side)
        rows.extend(json.loads(result.read_text()))
    version_assertions = verify_version_rows(rows)
    result = dict(status='PASS', caseCount=len(before['cases']) + len(rows),
                  assertionCount=assertion_count + version_assertions,
                  validationMode='Actual candidate DEX; full replay with signed 10010 fixture plus four explicit version acceptance/rejection probes',
                  rawLegacyStatus=raw_report['status'], rawDifferentialMatch=False,
                  versionAwareDifferentialMatch=True, referenceExpectationsMatch=True,
                  targetOriginsVerified=True, targetClassOrigins=dict(reference=before['origins'], candidate=observed['origins']),
                  rawLegacyFailures=raw_report['failures'], versionObservations=rows,
                  fixtureSigning=dict(ownKeyUsedForSyntheticInputOnly=True, privateMaterialWritten=False, versions=fixture_records),
                  candidateDexPatched=False, boundaries=raw_report['boundaries'], commands=runner.commands)
    save(out / 'bootstrap-version-aware.json', result)
    return result


def compatibility_origins(settings, work, result):
    runner = Runner(settings, work)
    source = work / 'Host13Origins.java'
    source.write_text(ORIGIN_PROBE)
    classes = work / 'origin-probe-classes'
    classes.mkdir()
    runner.run([settings['tools']['javac'], '--release', '8', '-d', classes, source], 'origin-probe-javac')
    targets = importlib.import_module('compatibility_check').TARGETS
    origins = {}
    for side in ('reference', 'candidate'):
        command = read_java_command(work, side)
        cp = command[command.index('-cp') + 1]
        text = runner.run([settings['tools']['java'], '-ea', '-cp', classes, 'Host13Origins', cp,
                           work / side / 'actual.jar', *(n.replace('/', '.') for n in targets)], 'origin-probe-' + side)
        origins[side] = {n.replace('/', '.'): str(work / side / 'actual.jar') for n in targets}
        require(all(n + '=' + p in text for n, p in origins[side].items()), 'Compatibility origin probe output differs')
    return dict(targetOriginsVerified=True, origins=origins, commands=runner.commands)


def archive_work(work, out, name):
    if not work.exists():
        return None
    target = out / (name + '-work.tar.gz')
    require(not target.exists(), 'Work archive exists')
    with tarfile.open(target, 'w:gz') as archive:
        archive.add(work, arcname=name)
    # Resolve and verify the exact owned target immediately before removing it.
    actual = work.resolve()
    require(actual.parent.name.startswith('rev-kore-host13-regression-') and actual.name == name,
            'Cleanup is outside the owned suite work directory')
    shutil.rmtree(actual)
    return dict(path=str(target), sha256=sha(target), bytes=target.stat().st_size)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-dir', type=Path, default=CANDIDATE)
    parser.add_argument('--config', type=Path, help='Local path-only overrides; hashes remain pinned')
    parser.add_argument('--work', type=Path, default=Path('/tmp/rev-kore-host13-regression-run1'))
    parser.add_argument('--out', type=Path, default=OUT / 'run1')
    parser.add_argument('--resume', action='store_true', help='Verify and reuse completed results after an interrupted run')
    args = parser.parse_args(argv)
    work, out, candidate = args.work.resolve(), args.out.resolve(), args.candidate_dir.resolve()
    require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-host13-regression-'), 'Use an owned /tmp regression directory')
    require(out.is_relative_to(OUT.resolve()) and out != OUT.resolve(), 'Use a run subdirectory under regression/')
    require((work.is_dir() and (out / 'summary.json').is_file()) if args.resume else (not work.exists() and not out.exists()),
            'Resume needs an existing checkpoint; a new run needs fresh directories')
    config = args.config.resolve() if args.config else None
    settings = settings_module.load_settings(config)
    tools_checked = regression_dependencies(settings)
    require(sha(settings['inputs']['host']) == HOST_SHA, 'Reference dependency APK changed')
    build_report_path = candidate / 'host13-build.json'
    build_report = json.loads(build_report_path.read_text())
    pins = candidate_pins(candidate, build_report)
    snapshot = source_hashes()
    consumed = dependency_snapshot(settings)
    if not args.resume:
        work.mkdir(mode=0o700)
        out.mkdir(parents=True)
    inputs = dict(candidatePrimary=candidate / 'classes.dex', candidateSecondary=candidate / 'classes2.dex')
    with zipfile.ZipFile(settings['inputs']['host']) as apk:
        for member, key in (('classes.dex', 'referencePrimary'), ('classes2.dex', 'referenceSecondary')):
            path = work / ('reference-' + member)
            if not args.resume:
                path.write_bytes(apk.read(member))
            inputs[key] = path
    verify_inputs(inputs, pins)
    report = dict(status='RUNNING', inputs={k: dict(path=str(p), sha256=sha(p)) for k, p in inputs.items()},
                  buildReport=dict(path=str(build_report_path), sha256=sha(build_report_path)),
                  pathConfig=dict(path=str(config), sha256=sha(config)) if config else None,
                  referenceApk=dict(path=str(settings['inputs']['host']), sha256=HOST_SHA),
                  sourceHashes=snapshot, dependencySnapshot=consumed, tools=tools_checked, suites={}, candidateDexPatched=False,
                  manifestObservations=[dict(path=str(settings['manifestPath']), sha256=sha(settings['manifestPath']))],
                  deviceTestsExecuted=False, boundaries=[
                      'Common dependency bytecode remains the pinned Hotfix2 input; these are module comparisons, not a test of the complete new host dependency graph.',
                      'Both actual candidate DEX files are read unchanged. Existing DEX-to-JVM metadata/access repairs remain as documented by each frozen suite.',
                      'Screen singleton/coroutines are full-class origin/reflection checks; the fixture exercises headless skip paths, not Compose rendering.',
                      'Bootstrap version fixtures exercise RSA/version/key-rejection branches; real JNI, payload loading and Android/ART are outside these observations.',
                      'Installer and synthetic Bootstrap version fixtures use the known archived Own signing identity in memory; no private signing material is written.',
                  ])
    if args.resume:
        previous = json.loads((out / 'summary.json').read_text())
        verify_checkpoint(previous, report)
        history = previous.get('resumeHistory', [])
        checkpoint = out / ('summary-before-resume-' + str(len(history) + 1) + '.json')
        require(not checkpoint.exists(), 'Resume checkpoint already exists')
        save(checkpoint, previous)
        history.append(dict(checkpoint=str(checkpoint), sha256=sha(checkpoint),
                            reason='Previous managed job/process ended before completing all suites',
                            previousSourceHashes=previous['sourceHashes']))
        report.update(suites=previous['suites'], resumeHistory=history,
                      manifestObservations=previous.get('manifestObservations', []) + report['manifestObservations'])
    save(out / 'summary.json', report)
    try:
        adapter_spec = importlib.util.spec_from_file_location('host13_screen_adapter', TESTS / 'screen-fixtures/jvm_adapter.py')
        adapter = importlib.util.module_from_spec(adapter_spec)
        adapter_spec.loader.exec_module(adapter)
        modules = {name: importlib.import_module(name + '_check') for name in SUITES}
        placement = {}
        for side in ('reference', 'candidate'):
            names = {}
            for split in ('Primary', 'Secondary'):
                path = inputs[side + split]
                input_digest = sha(path)
                for owner in adapter.dex_hierarchy((path,)):
                    require(owner not in names, 'Duplicate actual class across DEX: ' + owner)
                    names[owner] = dict(member='classes.dex' if split == 'Primary' else 'classes2.dex', sha256=input_digest)
            placement[side] = names
        all_targets = set().union(*(set(module.TARGETS) for module in modules.values()))
        require(len(all_targets) == 45, 'Frozen nine-suite target count drift')
        report['targetPlacement'] = {side: {owner: placement[side][owner] for owner in sorted(all_targets)} for side in placement}
        require(all(build_report['placement']['L' + owner + ';'] == placement['candidate'][owner]['member'] for owner in all_targets), 'Actual target placement differs from build report')
        save(out / 'summary.json', report)
        for name, module in modules.items():
            suite_work, path = work / name, out / (name + '.json')
            prior = report['suites'].get(name, {})
            if args.resume and prior.get('status') == 'PASS':
                archived = prior['archive']
                require(sha(Path(archived['path'])) == archived['sha256'], 'Prior work archive changed: ' + name)
                raw = json.loads(path.read_text())
                verify_suite_dependencies(raw, tools_checked)
                expected = pins['candidatePrimary' if name in PRIMARY else 'candidateSecondary']
                if name == 'bootstrap':
                    adapted = json.loads((out / 'bootstrap-version-aware.json').read_text())
                    require(adapted['status'] == 'PASS', 'Prior version-aware Bootstrap did not pass')
                    verify_version_rows(adapted['versionObservations'])
                else:
                    result_gate(name, prior['exitCode'], raw, expected)
                require(prior.get('targetOriginsVerified') is True, 'Prior origin validation missing')
                print(json.dumps(dict(suite=name, status='REUSED_VERIFIED_PASS')), flush=True)
                continue
            if args.resume and (suite_work.exists() or path.exists() or (out / (name + '.log')).exists()):
                suffix = '-interrupted-' + str(len(report['resumeHistory']))
                if suite_work.exists():
                    moved = work / (name + suffix)
                    require(suite_work.resolve().parent == work and moved.resolve().parent == work and not moved.exists(),
                            'Interrupted work move target differs from the owned path')
                    suite_work.rename(moved)
                    report.setdefault('interruptedArchives', []).append(archive_work(moved, out, name + suffix))
                for existing in (path, out / (name + '.log'), out / (name + '-version-aware.json')):
                    if existing.exists():
                        target = out / (existing.stem + suffix + existing.suffix)
                        require(existing.resolve().parent == out and target.resolve().parent == out and not target.exists(),
                                'Interrupted report move target differs from the owned path')
                        existing.rename(target)
            split = 'Primary' if name in PRIMARY else 'Secondary'
            reference, actual = inputs['reference' + split], inputs['candidate' + split]
            require(all(placement['reference'][o]['member'] == ('classes.dex' if split == 'Primary' else 'classes2.dex') for o in module.TARGETS if name != 'screen'), 'Reference suite target split drift')
            command = [sys.executable, '-B', TESTS / (name + '_check.py'), '--reference-dex', reference,
                       '--candidate-dex', actual, '--work', suite_work, '--report', path]
            if config:
                command += ['--config', config]
            if name == 'screen':
                singleton = module.PRIMARY[0]
                member = placement['candidate'][singleton]['member']
                command += ['--reference-primary-dex', inputs['referencePrimary'],
                            '--candidate-primary-dex', inputs['candidatePrimary' if member == 'classes.dex' else 'candidateSecondary']]
            log_path = out / (name + '.log')
            row = dict(status='RUNNING', command=list(map(str, command)), log=str(log_path))
            report['suites'][name] = row
            save(out / 'summary.json', report)
            print(json.dumps(dict(suite=name, status='STARTED')), flush=True)
            try:
                with log_path.open('x') as stream:
                    process = subprocess.run(list(map(str, command)), cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
                    stream.write('\n[exit code: ' + str(process.returncode) + ']\n')
                row['exitCode'] = process.returncode
                raw = json.loads(path.read_text()) if path.exists() else {}
                require(raw.get('referenceDexSha256') == sha(reference) and raw.get('candidateDexSha256') == sha(actual), 'Runner report does not bind actual input SHA')
                verify_suite_dependencies(raw, tools_checked)
                if name == 'bootstrap':
                    result = bootstrap_version_aware(settings, suite_work, out, raw, process.returncode)
                    row['legacyReportStatus'] = raw.get('status')
                else:
                    result_gate(name, process.returncode, raw, sha(actual))
                    result = raw
                if name == 'compatibility':
                    row['originProbe'] = compatibility_origins(settings, suite_work, raw)
                if name == 'screen':
                    require(raw.get('fullClassSelectionVerified') is True and raw.get('targetMethodsSliced') is False and
                            raw['targetMethodCounts'] == dict(reference=173, candidate=173), 'Screen full five-class gate missing')
                    require(raw['candidatePrimaryDexSha256'] == pins['candidateSecondary'], 'Screen singleton not from actual secondary container')
                    row['legacyArgumentMemberMapping'] = {'candidate-primary-dex': 'classes2.dex', 'candidate-dex': 'classes2.dex',
                                                          'reference-primary-dex': 'classes.dex', 'reference-dex': 'classes2.dex'}
                row.update(status='PASS', caseCount=result['caseCount'], assertionCount=result['assertionCount'],
                           targetOriginsVerified=True, boundaries=result.get('boundaries', []))
                if 'targetClassOrigins' in result:
                    row['targetClassOrigins'] = result['targetClassOrigins']
            except Exception as error:
                row.update(status='FAIL', error=dict(type=type(error).__name__, message=str(error)))
                if path.exists():
                    failed = json.loads(path.read_text())
                    row.update(rawFailureReasons=failed.get('failures', []), runnerError=failed.get('error'))
            finally:
                row['archive'] = archive_work(suite_work, out, name)
                verify_inputs(inputs, pins)
                require(source_hashes() == snapshot, 'Regression sources changed while running')
                current_settings = settings_module.load_settings(config)
                require(dependency_snapshot(current_settings) == consumed, 'Consumed dependency configuration changed while running')
                require(regression_dependencies(current_settings) == tools_checked, 'Pinned dependency files changed while running')
                save(out / 'summary.json', report)
            print(json.dumps({k: row[k] for k in ('status', 'caseCount', 'assertionCount', 'error') if k in row} | {'suite': name}), flush=True)
        passed = [name for name, row in report['suites'].items() if row['status'] == 'PASS']
        report.update(status='PASS' if len(passed) == len(SUITES) else 'FAIL', passedSuiteCount=len(passed),
                      failedSuiteCount=len(SUITES) - len(passed), targetCount=len(all_targets),
                      caseCount=sum(row.get('caseCount', 0) for row in report['suites'].values() if row['status'] == 'PASS'),
                      assertionCount=sum(row.get('assertionCount', 0) for row in report['suites'].values() if row['status'] == 'PASS'),
                      inputsUnchanged=True, frozenSourcesUnchanged=True)
        report['manifestObservations'].append(dict(path=str(settings['manifestPath']), sha256=sha(settings['manifestPath'])))
        for key in ('referencePrimary', 'referenceSecondary'):
            path = inputs[key].resolve()
            require(path.parent == work and path.name in ('reference-classes.dex', 'reference-classes2.dex') and sha(path) == pins[key],
                    'Reference cleanup target differs from owned input copy')
            path.unlink()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-host13-regression-'), 'Work cleanup scope mismatch')
        work.rmdir()
        report['workCleaned'] = True
    except Exception as error:
        report.update(status='FAIL', error=dict(type=type(error).__name__, message=str(error)))
    finally:
        save(out / 'summary.json', report)
    print(json.dumps({k: report[k] for k in ('status', 'passedSuiteCount', 'failedSuiteCount', 'caseCount', 'assertionCount', 'error') if k in report}), flush=True)
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

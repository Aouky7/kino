"""Full actual Bootstrap replay with signed build.20 input version fixtures."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import zipfile

from compatibility_check import Runner, require, sha
from runtime_check import compare
import regress_host20 as gate

VERSIONS = (10009, 10010, 1006001)


def expected_version(side, version):
    require(side in ('reference', 'candidate') and version in VERSIONS, 'Invalid version probe identity')
    accepted = version == (10009 if side == 'reference' else 1006001)
    return dict(error='java.lang.SecurityException',
                message='Plugin key version unavailable' if accepted else 'Wrong capability version',
                capabilities=['host'] if accepted else [], keyWiped=True)


def verify_version_rows(rows):
    require(len(rows) == 2 * len(VERSIONS), 'Incomplete version probe observations')
    seen = set()
    for row in rows:
        identity = (row['side'], row['fixtureVersion'])
        require(identity not in seen, 'Duplicate version probe observation')
        seen.add(identity)
        require(row['actual'] == expected_version(*identity),
                'Bootstrap explicit version expectation failed: ' + repr(identity))
    require(seen == {(side, v) for side in ('reference', 'candidate') for v in VERSIONS},
            'Wrong version probe scope')
    return len(rows) * 4


def signed_fixtures(settings, destination):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import Encoding, pkcs12
    with zipfile.ZipFile(settings['inputs']['host']) as archive:
        raw = archive.read('assets/koreplay/protection.json')
        signature = archive.read('assets/koreplay/protection.sig')
    metadata = json.loads(raw)
    require(metadata['versionCode'] == 10009, 'Reference signed version changed')
    key, cert, _ = pkcs12.load_key_and_certificates(
        (settings['archive'] / 'kore-own.keystore').read_bytes(),
        (settings['archive'] / 'keystore-password.txt').read_bytes().strip())
    require(hashlib.sha256(cert.public_bytes(Encoding.DER)).hexdigest() == gate.SIGNER,
            'Version fixture signer differs from Own identity')
    destination.mkdir()
    records = {}
    for version in VERSIONS:
        manifest, sig = raw, signature
        if version != 10009:
            manifest = json.dumps(dict(metadata, versionCode=version), ensure_ascii=False,
                                  separators=(',', ':')).encode()
            sig = key.sign(manifest, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(sig, manifest, padding.PKCS1v15(), hashes.SHA256())
        target = destination / ('v' + str(version) + '.apk')
        with zipfile.ZipFile(target, 'x') as archive:
            archive.writestr('assets/koreplay/protection.json', manifest)
            archive.writestr('assets/koreplay/protection.sig', sig)
        records[str(version)] = dict(manifestSha256=hashlib.sha256(manifest).hexdigest(),
                                     signatureSha256=hashlib.sha256(sig).hexdigest(),
                                     apkSha256=sha(target), rsaVerified=True)
    return records


def run(settings, inputs, host_report, work, out):
    raw = gate.run_legacy(settings, 'bootstrap', inputs['referencePrimary'],
                          inputs['candidatePrimary'], work, out, allow_failure=True)
    require(raw['runnerExitCode'] == 1 and raw.get('status') == 'FAIL' and
            raw.get('referenceExpectationsMatch') is True and raw.get('targetOriginsVerified') is True,
            'Bootstrap raw old-version failure/origin gate differs')
    before = json.loads((work / 'reference-results.json').read_text())
    old_candidate = json.loads((work / 'candidate-results.json').read_text())
    gate.legacy.legacy_bootstrap_difference(before['cases'], old_candidate['cases'])
    runner = Runner(settings, work)
    fixtures = work / 'version-fixtures'
    signing = signed_fixtures(settings, fixtures)
    current = work / 'fixtures-1006001'
    current.mkdir()
    shutil.copy2(fixtures / 'v1006001.apk', current / 'signed-host.apk')
    shutil.copy2(work / 'fixtures/key-id.txt', current / 'key-id.txt')
    command = gate.legacy.read_java_command(work, 'candidate')
    observed_path = work / 'candidate-1006001-results.json'
    command[-5] = str(observed_path)
    command[-2] = str(current)
    command[-1] = str(work / 'candidate-1006001-files')
    runner.run(command, 'candidate-1006001-jvm')
    observed = json.loads(observed_path.read_text())
    failures, assertions = compare(before['cases'], observed['cases'])
    require(not failures and observed['targetOriginsVerified'] is True,
            'Bootstrap full signed1006001 replay failed: ' + repr(failures[:4]))
    classes = work / 'version-probe-classes'
    classes.mkdir()
    json_jar = settings['libraries']['json']
    source = Path(__file__).with_name('BootstrapHarness20.java')
    runner.run([settings['tools']['javac'], '--release', '8', '-cp', json_jar,
                '-d', classes, source], 'version-probe-javac')
    rows = []
    for side in ('reference', 'candidate'):
        original = gate.legacy.read_java_command(work, side)
        cp = original[original.index('-cp') + 1]
        result_path = work / ('version-' + side + '.json')
        runner.run([settings['tools']['java'], '-ea', '-cp', os.pathsep.join(map(str, (classes, json_jar))),
                    'BootstrapHarness20', cp, work / side / 'actual.jar', fixtures,
                    work / ('version-' + side + '-files'), side, result_path], 'version-probe-' + side)
        rows.extend(json.loads(result_path.read_text()))
    assertions += verify_version_rows(rows)
    result = dict(raw, status='PASS', caseCount=len(before['cases']) + len(rows),
                  assertionCount=assertions, candidateExpectationsMatch=True,
                  differentialMatch=False, rawDifferentialMatch=raw['differentialMatch'],
                  versionAwareDifferentialMatch=True, failures=[],
                  targetOriginsVerified=True, referenceExpectationsMatch=True,
                  targetClassOrigins=dict(reference=before['origins'], candidate=observed['origins']),
                  rawLegacyStatus=raw['status'], rawLegacyFailures=raw['failures'],
                  versionObservations=rows, candidateDexPatched=False,
                  cases=[dict(row, candidate=observed['cases'][i]['actual'])
                         for i, row in enumerate(before['cases'])],
                  fixtureSigning=dict(ownKeyUsedForSyntheticInputOnly=True, privateMaterialWritten=False,
                                      versions=signing), commands=raw['commands'] + runner.commands)
    result['boundaries'] = [b for b in raw['boundaries'] if not b.startswith('No private signing key')]
    result['boundaries'] += ['Archived Own identity signs synthetic version inputs in memory; private signing material is never written or reported.',
                             'Full replay uses signed1006001; separate signed10009,10010,1006001 probes verify exact version acceptance/rejection on each side.']
    result.pop('error', None)
    result['rawRunnerExitCode'] = result.pop('runnerExitCode')
    gate.save(out / 'bootstrap.json', result)
    return result

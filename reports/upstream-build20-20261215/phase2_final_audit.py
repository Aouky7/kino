#!/usr/bin/env python3
"""Read-only phase-2 final audit; never build, replay JVM suites, or sign."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FINAL = ROOT / 'out/upstream-build20-20261217/phase2-final1'
RELEASE = FINAL / 'release20'
CHAIN = ROOT / 'out/upstream-build20-20261217/phase2-reference-chain'
REPLAY = ROOT / 'out/upstream-build20-20261217/phase2-replay'
AUDIT = ROOT / 'out/upstream-build20-20261217/phase2-audit'
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'host/tests'), str(HERE)]
import build
import build20_config as cfg
import build_release20 as release
import package_build20 as package
import prepare_build20
import regress_host20 as regress
from build20 import partitioned
import phase2_chain_canonical as canonical

require = package.require


def load(path):
    return json.loads(Path(path).read_text())


def file_row(path):
    path = Path(path).resolve()
    require(path.is_file(), 'Missing file: ' + str(path))
    return dict(path=str(path), sha256=build.sha(path), bytes=path.stat().st_size)


def sums(text):
    rows = {}
    for line in text.splitlines():
        digest, name = line.split('  ', 1)
        require(len(digest) == 64 and all(c in '0123456789abcdef' for c in digest), 'Invalid SHA256SUMS hash')
        require(name == Path(name).name and name not in rows, 'Invalid/repeated SHA256SUMS name')
        rows[name] = digest
    require(bool(rows), 'Empty SHA256SUMS')
    return rows


def dependencies(settings):
    """Public-byte equivalent of preflight; deliberately never call preflight."""
    spec, checked = settings['manifest'], {}
    target = spec['targets']['release20']
    for group, names in (('inputs', target['inputs']), ('tools', target['tools']),
                         ('libraries', [n for n, r in spec['libraries'].items() if 'release20' in r['targets']])):
        checked[group] = {}
        for name in sorted(names):
            row = file_row(settings[group][name])
            require(row['sha256'] == spec[group][name]['sha256'], 'Pinned dependency differs: ' + group + '/' + name)
            checked[group][name] = row
    jars = sorted(settings['dex2jarLibraries'].glob('*.jar'))
    digest = hashlib.sha256()
    for path in jars:
        digest.update(path.name.encode() + b'\0' + bytes.fromhex(build.sha(path)))
    checked['dex2jarLibraries'] = dict(path=str(settings['dex2jarLibraries']), jarCount=len(jars), sha256=digest.hexdigest())
    require(all(checked['dex2jarLibraries'][k] == spec['dex2jarLibraries'][k] for k in ('jarCount', 'sha256')),
            'Pinned dex2jar library set differs')
    checked['python'] = dict(version=sys.version.split()[0], packages={n: version(n) for n in spec['pythonPackages']})
    require(checked['python'] == dict(version=spec['pythonVersion'], packages=spec['pythonPackages']), 'Python environment differs')
    checked['signerSha256'] = cfg.IDENTITY['signerSha256']
    require(spec['signerSha256'] == checked['signerSha256'], 'Pinned signer differs')
    return checked


def check_partitioned(name, row, host):
    expected = set(partitioned.TARGETS[name])
    require(row['caseCount'] == partitioned.CASE_COUNTS[name] and row['independentExpectationAssertionCount'] > 0,
            name + ': incomplete independent case scope')
    report_path = RELEASE / 'components/host20/host20-build.json'
    require(row['buildReport'] == dict(path=str(report_path), sha256=build.sha(report_path)), name + ': wrong build report')
    require(row['sourceHashes'] == partitioned.source_snapshot(name, host), name + ': source snapshot differs')
    require(row['manifestSha256'] == build.sha(ROOT / 'tools/build-inputs20.json'), name + ': manifest differs')
    require(all(row.get(k) is True for k in ('inputsUnchanged', 'testSourcesUnchanged', 'buildReportUnchanged',
                                           'dependenciesUnchanged')), name + ': final-state gate missing')
    raw = row['rawLegacyReport']
    require(file_row(raw['path'])['sha256'] == raw['sha256'], name + ': raw report changed')
    raw_report = load(raw['path'])
    require(raw_report['status'] == row['rawLegacyStatus'] == 'PASS', name + ': raw report did not pass')
    require(all(row.get(k) == raw_report.get(k) for k in ('cases', 'targetClassOrigins', 'inputsAndTools')),
            name + ': preserved raw observations differ')
    wanted = {name + '/' + side + suffix for side in ('reference', 'candidate')
              for suffix in ('-results.json', '/actual.jar')}
    for side, sources in row['targetSmaliSources'].items():
        for owner, source in sources.items():
            wanted.update({name + '/' + side + '/smali/' + owner + '.smali',
                           name + '/' + side + '/selected-' + source['member'] + '/' + owner + '.smali'})
    with tarfile.open(row['archive']['path'], 'r|gz') as archive:
        members = {}
        for member in archive:
            if member.name in wanted:
                require(member.isfile() and member.name not in members, name + ': invalid/repeated archived evidence')
                members[member.name] = archive.extractfile(member).read()
        require(set(members) == wanted, name + ': archived evidence is incomplete')

        def data(relative):
            return members[name + '/' + relative]

        observations = {side: json.loads(data(side + '-results.json')) for side in ('reference', 'candidate')}
        if name == 'runtime':
            count = partitioned.verify_expectations(name, observations['reference']['cases'], observations['candidate']['cases'])
            require(count == row['independentExpectationAssertionCount'], 'Runtime independent expectation count differs')
        for side, value in observations.items():
            require(value['targetOriginsVerified'] is True, name + ': archived origins not verified')
            origins = {(('com/github/tvbox/osc/mobile/plugins/' + owner) if name == 'installer' else owner.replace('.', '/')):
                       path for owner, path in value['origins'].items()}
            require(set(origins) == expected and all(Path(p).parts[-3:] == (name, side, 'actual.jar') for p in origins.values()),
                    name + ': actual target CodeSource differs')
            require(row['targetClassOrigins'][side] == value['origins'], name + ': origin report differs')
            jar = data(side + '/actual.jar')
            with zipfile.ZipFile(io.BytesIO(jar)) as classes:
                names = [n for n in classes.namelist() if n.endswith('.class')]
                require(len(names) == len(set(names)) and set(names) == {o + '.class' for o in expected}, name + ': target JAR differs')
            require(set(row['targetSmaliSources'][side]) == expected, name + ': complete class source evidence differs')
            for owner, source in row['targetSmaliSources'][side].items():
                member = source['member']
                digest = row[side + 'DexParts'][member]['sha256']
                require(source['inputDexSha256'] == digest and source['methodCount'] > 0, name + ': source partition differs')
                require(source['sourceSmaliSha256'] == source['copiedSmaliSha256'] ==
                        package.sha(data(side + '/smali/' + owner + '.smali')), name + ': copied Smali changed')
                require(package.sha(data(side + '/selected-' + member + '/' + owner + '.smali')) == source['sourceSmaliSha256'],
                        name + ': selected Smali changed')
        for side in ('reference', 'candidate'):
            require(sum(c['label'] == side + '-jvm' and c['exitCode'] == 0 for c in row['commands']) == 1,
                    name + ': missing preserved full execution')
    return dict(caseCount=row['caseCount'], independentExpectationAssertionCount=row['independentExpectationAssertionCount'],
                candidateTargetPartitions=row['candidateTargetPartitions'], archivedOriginsAndCompleteClassesVerified=True)


def audit():
    AUDIT.mkdir(parents=True, exist_ok=True)
    settings = build.load_settings(manifest=ROOT / 'tools/build-inputs20.json')
    source_snapshot = build.source_inventory(ROOT)
    top, target = load(FINAL / 'build-record.json'), load(RELEASE / 'build-record.json')
    gates, packaged = load(RELEASE / 'release20-gates.json'), load(RELEASE / 'package-record.json')
    require(top['status'] == target['status'] == 'passed' and gates['status'] == packaged['status'] == 'PASS', 'Final records did not all pass')
    require(set(top['targets']) == {'release20'} and top['targets']['release20'] == target, 'Top/target record differs')
    require(Path(top['outputDirectory']).resolve() == FINAL and Path(gates['packageReport']).resolve() == RELEASE / 'package-record.json',
            'Wrong phase-2 output binding')
    require(all(target.get(k) == v and gates.get(k) == v for k, v in
                (('phase1Only', False), ('s1SourcesUsed', True), ('s1Batches', release.S1_ALL_BATCHES))),
            'Wrong phase-two flags')
    require(top.get('phase1Only') is False and top.get('s1SourcesUsed') is True and
            top.get('s1Batches') == release.S1_ALL_BATCHES, 'Wrong top-level phase-two flags')
    require(packaged.get('phase1Only') is False and packaged.get('s1SourcesUsed') is True and
            packaged.get('ownBuildFeature') == 'build20-phase2-s1' and
            packaged.get('s1Batches') == release.S1_ALL_BATCHES, 'Wrong package phase-two flags')
    require(all(r.get('deviceTestsExecuted') is False for r in (top, target, gates, packaged)) and
            top['installedAutomatically'] is False and gates['installedAutomatically'] is False, 'Unexpected device/install claim')
    require(len(source_snapshot) > 690 and top['sourceSha256'] == gates['sourceSha256'] == source_snapshot,
            'Current frozen source inventory differs')
    require(top['manifestSha256'] == gates['manifestSha256'] == build.sha(settings['manifestPath']), 'Current manifest differs')
    checked = dependencies(settings)
    require(top['inputsAndTools'] == gates['inputsAndTools'] == checked, 'Build dependency evidence differs from current bytes')
    preparation = load(RELEASE / 'reports/preparation20.json')
    require(preparation['inputs'] == prepare_build20.verify_inputs(), 'Current preparation input bytes differ')
    components = {n: load(RELEASE / 'components' / n / (n + '-build.json')) for n in ('host20', 'core20', 'ui20')}
    dex_paths = {n: RELEASE / 'components' / c / f for n, c, f in (
        ('primary', 'host20', 'classes.dex'), ('secondary', 'host20', 'classes2.dex'),
        ('core', 'core20', 'classes.dex'), ('ui', 'ui20', 'classes.dex'))}
    dex = {n: p.read_bytes() for n, p in dex_paths.items()}
    ctx = SimpleNamespace(root=ROOT, out=RELEASE)
    for part, batches in (('core', release.S1_CORE_BATCHES), ('ui', release.S1_UI_BATCHES)):
        report = components[part + '20']
        require(report.get('s1Batches') == list(batches) and
                set(report['s1']['stages']) == set(batches), part + ' S1 stage set differs')
        for batch in batches:
            require(report['s1']['stages'][batch]['status'] == 'PASS', part + ' S1 stage failed: ' + batch)
    dex_rows = release.verify_components(ctx, dex, components, release.S1_ALL_BATCHES)
    require(gates['dex'] == dex_rows and packaged['dexSha256'] == {n: r['sha256'] for n, r in dex_rows.items()} and
            packaged['dexBytes'] == {n: r['bytes'] for n, r in dex_rows.items()}, 'Four DEX identities differ')
    for name in components:
        path = RELEASE / 'components' / name / (name + '-build.json')
        expected = dict(report=str(path), sha256=build.sha(path))
        require(gates['components'][name] == target['componentReports'][name] == expected, 'Component report binding differs: ' + name)
    require(set(gates['components']) == set(components), 'Component set differs')
    summary = gates['regression']
    require(summary == target['regression'], 'Regression summary binding differs')
    regression = load(summary['report'])
    release.verify_regression(ctx, dex, regression, summary, components['host20'])
    require(regression['buildReport'] == dict(path=str(RELEASE / 'components/host20/host20-build.json'),
                                             sha256=build.sha(RELEASE / 'components/host20/host20-build.json')),
            'Regression is not bound to the phase-2 host report')
    require(regression['sourceHashes'] == regress.source_hashes() and
            regression['dependencySnapshot'] == regress.dependency_snapshot(settings) and
            regression['tools'] == regress.regression_dependencies(settings), 'Regression sources/dependencies differ')
    suites = {}
    for name, row in regression['suites'].items():
        regress.legacy.verify_suite_dependencies(row, regression['tools'])
        require(row.get('candidateDexPatched', False) is False and not row.get('calibrationOnly', False), name + ': calibration/patch evidence')
        archive = file_row(row['archive']['path'])
        require(archive == row['archive'], name + ': preserved work archive changed')
        standalone = load(Path(summary['report']).parent / (name + '.json'))
        recorded = {k: v for k, v in row.items() if k != 'archive'}
        if 'runnerExitCode' not in standalone:
            recorded.pop('runnerExitCode', None)
        if name in regress.PARTITIONED:
            require(standalone.get('archive') == str(settings['archive']),
                    name + ': standalone signing archive binding differs')
            standalone = {k: v for k, v in standalone.items() if k != 'archive'}
        require(standalone == recorded, name + ': standalone suite report differs')
        suites[name] = dict(caseCount=row['caseCount'], assertionCount=row['assertionCount'], archive=archive)
        if name in regress.PARTITIONED:
            suites[name].update(check_partitioned(name, row, components['host20']))
    require(regression['caseCount'] == sum(r['caseCount'] for r in suites.values()) and
            regression['assertionCount'] == sum(r['assertionCount'] for r in suites.values()), 'Regression totals differ')
    require(all(target[k] == v for k, v in packaged.items() if k != 'status'), 'Target/package fields differ')
    artifacts = {name: file_row(RELEASE / name) for name in packaged['artifacts']}
    require(len(artifacts) == 11 and artifacts == packaged['artifacts'], 'Artifact SHA/size/path differs')
    require({p.name for p in RELEASE.glob('*.apk')} | {p.name for p in RELEASE.glob('*.koreplugin')} == set(artifacts), 'Unexpected final artifact set')
    require(sums((RELEASE / 'SHA256SUMS').read_text()) == {n: r['sha256'] for n, r in artifacts.items()}, 'SHA256SUMS differs')
    require(packaged['apkSignaturesVerified'] == [2, 3] and packaged['zipalignVerified'] is True and
            packaged['bundledPlugins'] == 0 and packaged['startupSeeding'] is False and
            packaged['privateSigningMaterialInArtifacts'] is False, 'Package acceptance gates differ')
    require(packaged['actualContracts']['status'] == 'PASS' and
            packaged['actualCrossProviderReferences']['missingMembers'] == [], 'Contract gate failed')
    for label in ('release20-verify-signature', 'release20-verify-alignment'):
        rows = [r for r in target['commands'] if r['label'] == label]
        require(len(rows) == 1 and rows[0]['exitCode'] == 0, 'Missing build verification command: ' + label)
        text = Path(rows[0]['log']).read_text()
        require(text.rstrip().endswith('[exit code: 0]'), 'Build verification log did not pass: ' + label)
        if label.endswith('signature'):
            package.verify_apk_signature_output(text)
    root_key = (Path('/root/archive/kore-own-stage1') / 'payload-root.key').read_bytes()
    require(len(root_key) == 32 and package.sha(root_key) == cfg.IDENTITY['keyId'], 'Payload verification key identity differs')
    apk = RELEASE / 'Kore-Own-build20-arm64.apk'
    blobs, host, core = package.pack.verify_host(apk.read_bytes(), root_key, cfg.IDENTITY['signerSha256'])
    require(package.android_identity(blobs['AndroidManifest.xml']) == dict(applicationId=package.PACKAGE,
            versionCode=cfg.OWN_VERSION_CODE, versionName='1.6.0'), 'Binary APK identity differs')
    require(host['applicationId'] == package.PACKAGE and host['versionCode'] == cfg.OWN_VERSION_CODE and
            host['signerSha256'] == cfg.IDENTITY['signerSha256'] and host['pluginSystem']['keyId'] == cfg.IDENTITY['keyId'] and
            host['ownBuild']['feature'] == 'build20-phase2-s1' and host['ownBuild']['upstream'] == cfg.TAG and
            host['ownBuild']['bundledPlugins'] is False, 'Authenticated host identity/phase differs')
    require(blobs['classes.dex'] == dex['primary'] and blobs['classes2.dex'] == dex['secondary'] and core['classes.dex'] == dex['core'],
            'Authenticated host/Core DEX differs from gated components')
    require(package.compiled_resources(blobs['resources.arsc'], package.PACKAGE) ==
            package.unpacked_symbols(host['pluginSystem']['resources']), 'Compiled resource identity differs')
    guard = package.sha(blobs['lib/arm64-v8a/libmobile_guard.so'])
    versions = dict(ui=cfg.UI_VERSION, media3=cfg.MEDIA3_VERSION, zhuiju=cfg.ZHUIJU_VERSION,
                    mpv='1.0.9', ijk='1.0.3', java='1.0.2', node='1.0.2', nodeprojects='1.0.2', python='1.0.3', quickjs='1.0.2')
    providers, plugin_rows = {}, {}
    for plugin_id, expected_version in versions.items():
        path = RELEASE / f'{plugin_id}-arm64-v8a-own-{expected_version}.koreplugin'
        meta, members = package.pack.verify_plugin(path.read_bytes(), root_key, cfg.IDENTITY['signerSha256'])
        require(meta['pluginId'] == plugin_id and meta['pluginVersion'] == expected_version and
                meta['applicationId'] == package.PACKAGE and meta['signerSha256'] == cfg.IDENTITY['signerSha256'] and
                meta['guardSha256'] == guard, 'Authenticated plugin identity/guard differs: ' + plugin_id)
        if plugin_id in ('ui', 'media3', 'zhuiju'):
            require(meta['builtWithHostVersion'] == cfg.OWN_VERSION_CODE, 'Changed plugin host version differs')
        else:
            input_id = 'mpv' if plugin_id == 'mpv' else 'provider_' + plugin_id
            require(build.sha(path) == settings['manifest']['inputs'][input_id]['sha256'], 'Pinned plugin bytes differ: ' + plugin_id)
        require('classes.dex' in members, 'Missing authenticated plugin DEX')
        if plugin_id == 'ui':
            require(members['classes.dex'] == dex['ui'], 'Authenticated UI DEX differs')
        package.pack.validate_metadata(meta)
        providers[plugin_id] = meta
        plugin_rows[plugin_id] = dict(version=expected_version, members=len(members), dexSha256=package.sha(members['classes.dex']))
    del root_key
    require(set(providers) == package.PLUGIN_IDS, 'Authenticated plugin set differs')
    package.verify_contracts(host, providers)
    env = dict(os.environ, JAVA_HOME=str(settings['tools']['java'].resolve().parent.parent),
               PATH=str(settings['tools']['java'].resolve().parent) + os.pathsep + os.environ.get('PATH', ''),
               JAVA_TOOL_OPTIONS='-XX:-UsePerfData -Djava.io.tmpdir=' + str(AUDIT), TMPDIR=str(AUDIT), PYTHONDONTWRITEBYTECODE='1')
    for name in ('_JAVA_OPTIONS', 'JDK_JAVA_OPTIONS'):
        env.pop(name, None)
    commands = []
    for name, args in (('apksigner', ['verify', '--verbose', '--print-certs', str(apk)]),
                       ('zipalign', ['-c', '-p', '4', str(apk)])):
        proc = subprocess.run([str(settings['tools'][name]), *args], cwd=ROOT, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = AUDIT / (name + '-readonly.log')
        log.write_text(proc.stdout + '\n[exit code: ' + str(proc.returncode) + ']\n')
        require(proc.returncode == 0, 'Independent read-only tool failed: ' + name)
        if name == 'apksigner':
            package.verify_apk_signature_output(proc.stdout)
        commands.append(dict(tool=name, arguments=args, exitCode=proc.returncode, log=file_row(log)))
    canonical_rows = {}
    for kind, part, index in (('core', 'core', 10), ('ui', 'ui', 7)):
        chain_dex = CHAIN / kind / ('prefix-%02d.dex' % index)
        cache_path = CHAIN / 'reports/canonical-prefix-final' / (kind + '-prefix-%02d.json' % index)
        chain_report = load(CHAIN / 'reports' / (kind + '-chain-canonical.json'))
        entry = [row for row in chain_report['prefixes'] if row['name'] == 'prefix-%02d' % index][0]
        require(build.sha(chain_dex) == entry['dexSha256'], kind + ' chain prefix DEX differs')
        cache = load(cache_path)
        require(cache[1] == entry['canonicalAggregateSha256'] and len(cache[0]) == entry['owners'],
                kind + ' chain canonical cache differs')
        with tempfile.TemporaryDirectory(prefix='rev-kore-p2-audit-smali-') as temporary:
            tree = Path(temporary) / ('final-' + kind)
            canonical.disassemble(dex_paths[part], tree)
            rows, aggregate = canonical.canonical_map(tree)
        cache_sha = {owner: value['s'] for owner, value in cache[0].items()}
        changed = sorted(owner for owner in set(rows) | set(cache_sha)
                         if rows.get(owner, {}).get('sha') != cache_sha.get(owner))
        require(aggregate == cache[1] and not changed and len(rows) == len(cache_sha),
                kind + ' final DEX canonical content differs from the replayed chain: ' + ', '.join(changed[:5]))
        canonical_rows[kind] = dict(
            finalDexSha256=dex_rows[part]['sha256'], owners=len(rows),
            canonicalAggregateSha256=aggregate, differsFromChain=changed,
            chainPrefix='prefix-%02d' % index, chainDexSha256=entry['dexSha256'],
            chainCanonicalCache=file_row(cache_path))
    require(build.source_inventory(ROOT) == source_snapshot, 'Sources changed during audit')
    require(artifacts == {n: file_row(RELEASE / n) for n in artifacts}, 'Artifacts changed during audit')
    evidence = [FINAL / 'build-record.json', RELEASE / 'build-record.json', RELEASE / 'release20-gates.json',
                RELEASE / 'package-record.json', RELEASE / 'SHA256SUMS', Path(summary['report']),
                REPLAY / 'summary.json', REPLAY / 'README.md',
                CHAIN / 'README.md', CHAIN / 'reports/reference-chain-verification.json']
    return dict(status='PASS', timelineTree='tree-241daafa4ba0e470', timelineTask='p2-release-binding',
                outputDirectory=str(FINAL), phase1Only=False, s1SourcesUsed=True,
                s1Batches=release.S1_ALL_BATCHES, sourceCount=len(source_snapshot),
                sourceInventorySha256=package.sha(json.dumps(source_snapshot, sort_keys=True).encode()),
                inputsAndTools=checked, evidence=[file_row(p) for p in evidence], dex=dex_rows, artifacts=artifacts,
                suites=suites, caseCount=regression['caseCount'], assertionCount=regression['assertionCount'],
                authenticatedHostAndCore=True, authenticatedPlugins=plugin_rows, guardSha256=guard,
                canonicalChainComparison=canonical_rows,
                independentReadOnlyTools=commands, privateSigningKeyOrPasswordRead=False,
                deviceTestsExecuted=False, artAcceptanceEstablished=False, realPlaybackEstablished=False,
                limits=['Preserved static/JVM evidence and authenticated archives only; no new build or JVM replay.',
                        'Installer independent expectation flags/counts are bound to current fixture sources; fixture signing was not repeated.',
                        'Canonical DEX equivalence compares normalized Smali content against the replayed phase-2 reference chain; raw DEX byte order is not asserted.',
                        'No device installation, ART execution, UI behavior or real playback acceptance.'])


def self_check():
    assert sums('a' * 64 + '  sample.apk\n') == {'sample.apk': 'a' * 64}
    for invalid in ('a  sample.apk\n', 'a' * 64 + '  ../sample.apk\n', ('a' * 64 + '  sample.apk\n') * 2):
        try:
            sums(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('SHA256SUMS negative self-check failed')
    assert ROOT == Path('/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel')
    print('Verifier self-check PASS; no final artifacts inspected')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-check', action='store_true')
    args = parser.parse_args()
    if args.self_check:
        self_check()
        return 0
    path = AUDIT / 'phase2-independent-audit.json'
    require(not path.exists(), 'Audit result already exists; preserve historical evidence')
    result = dict(status='FAIL')
    try:
        result = audit()
    except Exception as error:
        result['error'] = dict(type=type(error).__name__, message=str(error))
    result.update(checkedAt=datetime.now(timezone.utc).isoformat(), verifier=file_row(__file__))
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    digest = build.sha(path)
    (AUDIT / 'phase2-independent-audit.sha256').write_text(digest + '  ' + path.name + '\n')
    print(json.dumps(dict(status=result['status'], report=str(path), sha256=digest, error=result.get('error'))))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

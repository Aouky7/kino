#!/usr/bin/env python3
"""Prepare authenticated build.13 ARM64 Media3 members; never sign or install.

Only this fixed GitHub release asset is downloaded. Existing Own 1.0.6 remains
unchanged. The lead consumes candidate/plain.zip and performs final rekey/sign.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'native-recovery'), str(ROOT / 'mpv-channel'),
                 str(ROOT / 'mpv-channel/open-plugins')]
import recover_kore as official
import package_split as own
from build13_static_gate import decode_symbols, INPUTS
from package_channel import member_table, zip_members
from package_subtitles import dex_facts, symbol_id
from rewrite_dex import patch_smali

BASE = ROOT / 'out/upstream-build13-20261207'
OUT = BASE / 'media3'
ASSET = 'media3-arm64-v8a-v1.0.6.koreplugin'
ASSET_SHA = 'faa976fcbd2733acc01fc407b858491c9bbacafeba88707d2974bae269649190'
OLD = ROOT / 'mpv-channel/out/open-plugins/plugins/media3-arm64-v8a-own-1.0.6.koreplugin'
OLD_SHA = '2fa0506378207b8d27d27140b4c0dbe33e3190aede6e6be89de27caf4ad7d6ff'
SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'
require = own.require
sha = official.sha


def file_sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def download():
    release = json.loads((BASE / 'release.json').read_text())
    require(release['tag_name'] == 'v1.6.0-build.13' and not release['draft'], 'Unexpected release')
    selected = [a for a in release['assets'] if a['name'] == ASSET]
    require(len(selected) == 1, 'Expected one ARM64 Media3 asset')
    asset = selected[0]
    require(asset['id'] == 839389012 and asset['size'] == 13830959 and
            asset['digest'] == 'sha256:' + ASSET_SHA and asset['state'] == 'uploaded', 'Release asset pin mismatch')
    require(asset['url'] == 'https://api.github.com/repos/ingriddaleusag-dotcom/Koreplay-site/releases/assets/839389012', 'Asset API changed')
    sums = {}
    for line in (BASE / 'SHA256SUMS').read_text().splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            require(name.lstrip('*') not in sums, 'Duplicate checksum name')
            sums[name.lstrip('*')] = digest
    require(file_sha(BASE / 'SHA256SUMS') == '3f0f4fd214f8521901d72aa195e39fae347aed269624f478f168ede01c77287c' and
            sums[ASSET] == ASSET_SHA, 'SHA256SUMS pin mismatch')
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / ASSET
    fetched = False
    if not target.exists():
        request = urllib.request.Request(asset['url'], headers={
            'User-Agent': 'kore-own-media3-build13', 'Accept': 'application/octet-stream',
            'X-GitHub-Api-Version': '2022-11-28'})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read(asset['size'] + 1)
        require(len(data) == asset['size'] and sha(data) == ASSET_SHA, 'Downloaded asset size/digest mismatch')
        with target.open('xb') as stream:
            stream.write(data)
        fetched = True
    require(target.stat().st_size == asset['size'] and file_sha(target) == ASSET_SHA, 'Existing asset pin mismatch')
    return target, dict(path=str(target), sha256=ASSET_SHA, bytes=asset['size'], assetApi=asset['url'],
                        releaseTag=release['tag_name'], githubDigestVerified=True,
                        sha256sumsVerified=True, downloadedThisRun=fetched)


def authenticate_official(path):
    with zipfile.ZipFile(path) as archive:
        require(len(archive.namelist()) == 3 and set(archive.namelist()) == {'plugin.json', 'plugin.sig', 'payload.kpg'}, 'Official container members changed')
        meta, auth = official.verify_manifest(archive.read('plugin.json'), archive.read('plugin.sig'))
        require(meta['pluginId'] == 'media3' and meta['pluginVersion'] == '1.0.6' and meta['abis'] == ['arm64-v8a'], 'Official Media3 identity changed')
        require(meta['guardSha256'] == official.GUARD_SHA256 and meta['compatibility']['keyId'] == official.ORIGINAL_KEY_ID, 'Official Media3 binding changed')
        entry = meta['payload']
        aad = '|'.join([meta['applicationId'], 'plugin-v2', 'media3', 'arm64-v8a', official.ORIGINAL_KEY_ID, meta['guardSha256']])
        plain = official.decrypt(archive.read(entry['path']), entry,
                                 official.plugin_key(official.root_key(), 'media3', 'arm64-v8a', entry['plainSha256']), aad)
        rows = official.verify_members(plain, meta['files'])
        # Official releases keep contentSha256 as a content identity distinct
        # from the encrypted payload's plainSha256; verify both fields independently.
        require(meta['contentSha256'] != sha(plain) and meta['contentSha256'] ==
                'a6ea3b9f48597b59349449a613922106b4c26ca4a2b3d3a6cb11527235132237',
                'Unexpected official Media3 content identity semantics')
    return meta, plain, own.read_zip(plain), dict(auth, aesGcmVerified=True, filesVerified=len(rows), plainSha256=sha(plain))


def save_members(destination, plain, members, metadata):
    destination.mkdir(parents=True, exist_ok=False)
    (destination / 'plain.zip').write_bytes(plain)
    write_json(destination / 'metadata.json', metadata)
    for name, data in members.items():
        path = destination / name
        require(path.resolve().is_relative_to(destination.resolve()), 'Member escapes work directory')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(data)


def run_command(args, work, label, commands):
    result = subprocess.run(list(map(str, args)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log = work / (label + '.log')
    log.write_text(result.stdout + '\n[exit code: ' + str(result.returncode) + ']\n')
    commands.append(dict(label=label, exitCode=result.returncode, log=str(log)))
    require(result.returncode == 0, 'Command failed; see ' + str(log))


def identity_rewrite(data, work, commands):
    source = work / 'upstream/classes.dex'
    tree = work / 'identity-smali'
    run_command(['baksmali', 'disassemble', '-a', '26', '-j', '2', '-o', tree, source], work, 'disassemble', commands)
    counts, changed = Counter(), []
    for path in sorted(tree.rglob('*.smali')):
        before = path.read_text()
        after, edits = patch_smali(before, SIGNER)
        if edits:
            counts.update(edits)
            changed.append(dict(path=str(path.relative_to(tree)), counts=edits, beforeSha256=sha(before.encode()), afterSha256=sha(after.encode())))
            path.write_text(after)
    if not counts:
        return data, dict(counts={}, classesChanged=[], reassembled=False)
    result = work / 'identity.dex'
    run_command(['smali', 'assemble', '-a', '26', '-j', '1', '-o', result, tree], work, 'assemble', commands)
    updated = result.read_bytes()
    return updated, dict(counts=dict(counts), classesChanged=changed, reassembled=True)


def prepare(work, report):
    require(not work.exists() and work.parent == Path('/tmp') and work.name.startswith('rev-kore-media3-13-'), 'Use a fresh /tmp/rev-kore-media3-13-* work directory')
    require(file_sha(OLD) == OLD_SHA, 'Old Own Media3 identity changed')
    # Authenticate the old Own payload with the existing root; no private signing key is read.
    root = (Path('/root/archive/kore-own-stage1') / 'payload-root.key').read_bytes()
    old_meta, old_members = own.verify_plugin(OLD.read_bytes(), root, SIGNER)
    require(old_meta['pluginVersion'] == '1.0.6' and old_meta['pluginId'] == 'media3', 'Wrong old Media3')
    require(old_meta['player'] == dict(engineId=2, factoryClass='com.github.tvbox.osc.player.ExoMediaPlayerFactory'), 'Own engine registration changed')
    old_exports = decode_symbols(old_meta['compatibility']['exports'])
    new_ui_path, new_ui_pin = INPUTS['upstreamUi']
    old_ui_path, old_ui_pin = INPUTS['currentUi']
    require(file_sha(new_ui_path) == new_ui_pin and file_sha(old_ui_path) == old_ui_pin, 'Pinned UI changed')
    with zipfile.ZipFile(new_ui_path) as archive:
        new_ui, _ = official.verify_manifest(archive.read('plugin.json'), archive.read('plugin.sig'))
    old_ui, _ = own.verify_plugin(old_ui_path.read_bytes(), root, SIGNER)
    required = decode_symbols(new_ui['compatibility']['imports']['media3'])
    added = required - decode_symbols(old_ui['compatibility']['imports']['media3'])
    require(len(required) == 35 and len(added) == 8, 'UI Media3 import delta changed')
    report['old'] = dict(path=str(OLD), sha256=OLD_SHA, version='1.0.6', rsaSignatureVerified=True,
                         aesGcmVerified=True, memberCount=len(old_members), missingNewUiDeclarations=sorted(required - old_exports),
                         missingEightDeclarations=sorted(added - old_exports))
    missing = added - old_exports
    # hasRenderedFirstFrame() is already present in Own 1.0.6; seven trailer-cache
    # declarations are absent from the old actual DEX and export set.
    require(len(missing) == 7, 'Expected seven old Media3 declaration gaps')
    write_json(OUT / 'old-dependency-check.json', dict(status='PASS', old=report['old'], newUiAddedImports=sorted(added), missingOldDeclarations=sorted(missing)))
    asset, report['download'] = download()
    print(json.dumps(dict(stage='download', **report['download'])), flush=True)
    meta, plain, members, authentication = authenticate_official(asset)
    report['authentication'] = authentication
    work.mkdir(mode=0o700)
    save_members(work / 'upstream', plain, members, meta)
    old_facts = dex_facts(old_members['classes.dex'], 'old-own-media3')
    new_facts = dex_facts(members['classes.dex'], 'upstream-media3')
    actual_index = {symbol_id(row): row for row in new_facts['symbols']}
    missing_actual = sorted(symbol_id(row) for row in required if symbol_id(row) not in actual_index)
    require(not missing_actual, 'New official Media3 lacks an actual UI member: ' + repr(missing_actual))
    flag_differences = [dict(contract=row, actual=actual_index[symbol_id(row)])
                        for row in sorted(required) if row != actual_index[symbol_id(row)]]
    known_r8_fields = {
        'F|Landroidx/media3/exoplayer/video/VideoDecoderGLSurfaceView;->$r8$clinit:I|25',
        'F|Landroidx/media3/exoplayer/video/spherical/SphericalGLSurfaceView;->$r8$clinit:I|25',
    }
    require({row['contract'] for row in flag_differences} == known_r8_fields and
            all(int(row['actual'].rsplit('|', 1)[1]) & 0x1f == 25 for row in flag_differences),
            'Unexpected UI-to-Media3 flag representation difference')
    report['knownFlagRepresentationDifferences'] = flag_differences
    report['eightImports'] = [dict(declaration=row, oldDeclared=row in old_exports,
                                  oldActual=row in old_facts['symbols'], upstreamDeclared=row in decode_symbols(meta['compatibility']['exports']),
                                  upstreamActual=row in new_facts['symbols']) for row in sorted(added)]
    first_frame = 'M|Lxyz/doikki/videoplayer/exo/ExoMediaPlayer;->hasRenderedFirstFrame()Z|17'
    require(first_frame in added and any(row['declaration'] == first_frame and row['oldActual'] for row in report['eightImports']),
            'Expected old Media3 to already implement hasRenderedFirstFrame')
    require(all(r['upstreamActual'] and r['upstreamDeclared'] and
                (r['declaration'] == first_frame or not r['oldActual']) for r in report['eightImports']),
            'Actual Media3 interface result differs')
    candidate_dex, report['identityRewrite'] = identity_rewrite(members['classes.dex'], work, report['commands'])
    candidate_facts = dex_facts(candidate_dex, 'own-media3-candidate')
    require(candidate_facts['symbols'] == new_facts['symbols'], 'Identity rewrite changed actual declarations')
    candidate = dict(members, **{'classes.dex': candidate_dex})
    require(all(candidate[n] == data for n, data in members.items() if n != 'classes.dex'), 'Identity rewrite changed non-DEX members')
    candidate_plain = zip_members(candidate)
    candidate_meta = dict(source='authenticated-upstream-media3', unsigned=True, sourceMetadata=str(work / 'upstream/metadata.json'),
                          suggestedOwnPluginVersion='1.0.7', applicationId='com.koreplay.ownapp', builtWithHostVersion=10010,
                          player=old_meta['player'], category=old_meta['category'], files=member_table(candidate),
                          plainSha256=sha(candidate_plain), dexSha256=sha(candidate_dex))
    save_members(work / 'candidate', candidate_plain, candidate, candidate_meta)
    new_exports = decode_symbols(meta['compatibility']['exports'])
    old_host_imports = decode_symbols(old_meta['compatibility']['imports'].get('host'))
    new_host_imports = decode_symbols(meta['compatibility']['imports'].get('host'))
    report['contractDelta'] = dict(oldExportCount=len(old_exports), upstreamExportCount=len(new_exports),
        addedExports=sorted(new_exports - old_exports), removedExports=sorted(old_exports - new_exports),
        oldHostImportCount=len(old_host_imports), upstreamHostImportCount=len(new_host_imports),
        addedHostImports=sorted(new_host_imports - old_host_imports), removedHostImports=sorted(old_host_imports - new_host_imports),
        newUiAll35ActualSatisfied={symbol_id(row) for row in required} <= {symbol_id(row) for row in candidate_facts['symbols']},
        missingDeclaredMemberIdsInActual=sorted({symbol_id(row) for row in new_exports} -
                                               {symbol_id(row) for row in candidate_facts['symbols']}))
    report['members'] = dict(current=member_table(old_members), upstream=member_table(members), candidate=member_table(candidate),
        nativeChangedFromOld=sorted(n for n in set(old_members)|set(members) if n.endswith('.so') and old_members.get(n) != members.get(n)),
        nonDexCandidateBytesPreserved=True)
    report['outputs'] = dict(work=str(work), upstreamPlain=str(work / 'upstream/plain.zip'),
        candidatePlain=str(work / 'candidate/plain.zip'), candidateDex=str(work / 'candidate/classes.dex'),
        candidateDexSha256=sha(candidate_dex), candidatePlainSha256=sha(candidate_plain),
        candidateMetadata=str(work / 'candidate/metadata.json'), suggestedOwnVersion='1.0.7')
    require(file_sha(OLD) == OLD_SHA, 'Old plugin changed during preparation')
    report.update(status='PASS', privateSigningKeysRead=False, signedPluginCreated=False, deviceTestsExecuted=False)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=Path('/tmp/rev-kore-media3-13-work'))
    parser.add_argument('--report', type=Path, default=OUT / 'preparation.json')
    args = parser.parse_args()
    report_path = args.report.resolve()
    require(report_path.is_relative_to(OUT.resolve()) and not report_path.exists(), 'Use a new report under the Media3 evidence directory')
    OUT.mkdir(parents=True, exist_ok=True)
    report = dict(status='FAIL', commands=[], sourceSha256=file_sha(Path(__file__)), scope='Static authenticated payload preparation; no Android/ART/playback execution')
    try:
        prepare(args.work.resolve(), report)
    except Exception as error:
        report['error'] = dict(type=type(error).__name__, message=str(error))
    write_json(report_path, report)
    print(json.dumps({k:report[k] for k in ('status','outputs','error') if k in report}, ensure_ascii=False, indent=2))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

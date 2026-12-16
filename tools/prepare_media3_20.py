#!/usr/bin/env python3
"""Prepare authenticated build.20 Media3 1.0.8 candidate; never sign or install."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'native-recovery'),
                str(ROOT / 'mpv-channel'), str(ROOT / 'mpv-channel/open-plugins')]
import build20_config as cfg
import prepare_media3_13 as base
import recover_kore as official
import package_split as own
from build13_static_gate import decode_symbols
from package_channel import member_table, zip_members
from package_subtitles import dex_facts, symbol_id

require = own.require
sha = official.sha
ASSET = 'media3-arm64-v8a-v1.0.8.koreplugin'
ASSET_SHA = cfg.BUILD20['media3']['sha256']
OWN_107 = ROOT / 'out/source-s1-14-20261215/release13-s1-14d/release13/media3-arm64-v8a-own-1.0.7.koreplugin'
OWN_107_SHA = '19ad03908c6a8ee71e86bf665c15719acd7f3d1bc5b0695d95837342f4dc8229'


def authenticate_official(path):
    with zipfile.ZipFile(path) as archive:
        require(len(archive.namelist()) == 3 and
                set(archive.namelist()) == {'plugin.json', 'plugin.sig', 'payload.kpg'},
                'Official container members changed')
        meta, auth = official.verify_manifest(archive.read('plugin.json'), archive.read('plugin.sig'))
        require(meta['pluginId'] == 'media3' and meta['pluginVersion'] == '1.0.8'
                and meta['abis'] == ['arm64-v8a'], 'Official Media3 identity changed')
        require(meta['guardSha256'] == official.GUARD_SHA256
                and meta['compatibility']['keyId'] == official.ORIGINAL_KEY_ID,
                'Official Media3 binding changed')
        entry = meta['payload']
        aad = '|'.join([meta['applicationId'], 'plugin-v2', 'media3', 'arm64-v8a',
                        official.ORIGINAL_KEY_ID, meta['guardSha256']])
        plain = official.decrypt(archive.read(entry['path']), entry,
                                 official.plugin_key(official.root_key(), 'media3', 'arm64-v8a',
                                                     entry['plainSha256']), aad)
        rows = official.verify_members(plain, meta['files'])
    return meta, plain, own.read_zip(plain), dict(
        auth, aesGcmVerified=True, filesVerified=len(rows), plainSha256=sha(plain))


def ui_media3_imports():
    path = ROOT / cfg.BUILD20['ui']['path']
    require(base.file_sha(path) == cfg.BUILD20['ui']['sha256'], 'Pinned build.20 UI changed')
    with zipfile.ZipFile(path) as archive:
        meta, _ = official.verify_manifest(archive.read('plugin.json'), archive.read('plugin.sig'))
    require(meta['pluginVersion'] == '1.0.19', 'Unexpected build.20 UI version')
    return decode_symbols(meta['compatibility']['imports']['media3'])


def prepare(work, report):
    work = Path(work).resolve()
    require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-media3-20-'),
            'Use a fresh /tmp/rev-kore-media3-20-* work directory')
    require(not work.exists(), 'Work directory already exists')
    require(base.file_sha(OWN_107) == OWN_107_SHA, 'Own Media3 1.0.7 identity changed')
    root = (Path('/root/archive/kore-own-stage1') / 'payload-root.key').read_bytes()
    old_meta, old_members = own.verify_plugin(OWN_107.read_bytes(), root, base.SIGNER)
    require(old_meta['pluginId'] == 'media3' and old_meta['pluginVersion'] == '1.0.7',
            'Wrong old Own Media3')
    require(old_meta['player'] == dict(engineId=2,
            factoryClass='com.github.tvbox.osc.player.ExoMediaPlayerFactory'),
            'Own engine registration changed')
    report['old'] = dict(path=str(OWN_107), sha256=OWN_107_SHA, version='1.0.7',
                         rsaSignatureVerified=True, aesGcmVerified=True,
                         memberCount=len(old_members))

    path = ROOT / cfg.BUILD20['media3']['path']
    require(base.file_sha(path) == ASSET_SHA, 'Pinned build.20 Media3 changed')
    meta, plain, members, authentication = authenticate_official(path)
    report['download'] = dict(path=str(path), sha256=ASSET_SHA, bytes=path.stat().st_size,
                              releaseTag=cfg.TAG, downloadedThisRun=False)
    report['authentication'] = authentication
    work.mkdir(mode=0o700)
    base.save_members(work / 'upstream', plain, members, meta)

    required = ui_media3_imports()
    new_facts = dex_facts(members['classes.dex'], 'upstream-media3-1.0.8')
    actual_index = {symbol_id(row): row for row in new_facts['symbols']}
    missing = sorted(symbol_id(row) for row in required if symbol_id(row) not in actual_index)
    require(not missing, 'Build.20 UI Media3 import missing from 1.0.8: ' + repr(missing))
    report['uiImportCheck'] = dict(count=len(required), missingActual=missing)

    candidate_dex, report['identityRewrite'] = base.identity_rewrite(
        members['classes.dex'], work, report.setdefault('commands', []))
    candidate_facts = dex_facts(candidate_dex, 'own-media3-candidate')
    require(candidate_facts['symbols'] == new_facts['symbols'],
            'Identity rewrite changed actual declarations')
    candidate = dict(members, **{'classes.dex': candidate_dex})
    require(all(candidate[n] == data for n, data in members.items() if n != 'classes.dex'),
            'Identity rewrite changed non-DEX members')
    candidate_plain = zip_members(candidate)
    candidate_meta = dict(source='authenticated-upstream-media3', unsigned=True,
                          sourceMetadata=str(work / 'upstream/metadata.json'),
                          suggestedOwnPluginVersion=cfg.MEDIA3_VERSION,
                          applicationId='com.koreplay.ownapp',
                          builtWithHostVersion=cfg.OWN_VERSION_CODE,
                          player=old_meta['player'], category=old_meta['category'],
                          files=member_table(candidate), plainSha256=sha(candidate_plain),
                          dexSha256=sha(candidate_dex))
    base.save_members(work / 'candidate', candidate_plain, candidate, candidate_meta)
    report['contract'] = dict(
        upstreamExportCount=len(decode_symbols(meta['compatibility']['exports'])),
        uiImportCount=len(required),
        candidateDeclarationsUnchanged=True,
        nonDexCandidateBytesPreserved=True)
    report['members'] = dict(
        old=member_table(old_members), upstream=member_table(members),
        candidate=member_table(candidate),
        nativeChangedFromOld=sorted(n for n in set(old_members) | set(members)
                                    if n.endswith('.so') and old_members.get(n) != members.get(n)))
    report['outputs'] = dict(
        work=str(work), upstreamPlain=str(work / 'upstream/plain.zip'),
        candidatePlain=str(work / 'candidate/plain.zip'),
        candidateDex=str(work / 'candidate/classes.dex'),
        candidateDexSha256=sha(candidate_dex),
        candidatePlainSha256=sha(candidate_plain),
        candidateMetadata=str(work / 'candidate/metadata.json'),
        suggestedOwnVersion=cfg.MEDIA3_VERSION)
    require(base.file_sha(OWN_107) == OWN_107_SHA, 'Old plugin changed during preparation')
    report.update(status='PASS', privateSigningKeysRead=False, signedPluginCreated=False,
                  deviceTestsExecuted=False)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    require(not args.report.exists(), 'Report already exists')
    report = {'schemaVersion': 1, 'status': 'preparing'}
    try:
        prepare(args.work, report)
    except Exception as error:
        report.update(status='FAIL', error=type(error).__name__ + ': ' + str(error))
        raise
    finally:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'outputs': report.get('outputs')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

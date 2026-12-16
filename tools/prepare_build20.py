#!/usr/bin/env python3
"""Authenticate and unpack the build.20 migration inputs.

Phase 1 needs five decrypted views that the build.13 preparation never produced
together: the official build.13 baseline ("previous"), the own release13 payloads
("own"), and the official build.20 payloads ("new"), plus the build.20 provider
plugins (media3 / zhuiju / node).

Everything is pinned by SHA-256; every decrypted member is verified by the same
AES-GCM + RSA path that tools/prepare_build13.py uses. No private signing key is
read, nothing is installed, and no device is touched.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel'),
                str(ROOT / 'mpv-channel/open-plugins'), str(ROOT / 'native-recovery')]
import recover_kore as official
import package_split as own
from prepare_build13 import ORIGINAL, ORIGINAL_SHA, official_payload, original_inputs, save_payload
import build20_config as cfg

require = own.require
sha = official.sha

BRANCHES = {
    # branch name -> (host source, ui source)
    'previous': ('previous', 'previous'),
    'own': ('own', 'own'),
    'new': ('new', 'new'),
}


def source_path(name, kind):
    table = {'previous': cfg.PREVIOUS, 'own': cfg.OWN, 'new': cfg.BUILD20}[name]
    return ROOT / table[kind]['path']


def verify_inputs():
    rows = {}
    for group, table in (('previous', cfg.PREVIOUS), ('own', cfg.OWN), ('new', cfg.BUILD20)):
        for kind, row in table.items():
            path = ROOT / row['path']
            require(path.is_file(), 'Missing pinned input: ' + row['path'])
            digest = sha(path.read_bytes())
            require(digest == row['sha256'], 'Pinned input changed: ' + row['path'])
            rows[group + '-' + kind] = {'path': row['path'], 'sha256': digest, 'bytes': path.stat().st_size}
    return rows


def read_plugin_dex(path, label):
    meta, plain, members, auth = official_payload(path, label)
    require('classes.dex' in members, 'Plugin payload has no classes.dex: ' + label)
    return meta, members, auth


def prepare(work):
    work = Path(work).resolve()
    temporary = Path('/tmp').resolve()
    require(work.is_relative_to(temporary) and work.relative_to(temporary).parts[0].startswith('rev-kore-'),
            'Preparation belongs inside an owned /tmp/rev-kore-* directory')
    require(not work.exists(), 'Preparation directory already exists')
    inputs = verify_inputs()
    work.mkdir(mode=0o700)
    report = {'schemaVersion': 1, 'status': 'PASS', 'tag': cfg.TAG, 'workDirectory': str(work),
              'inputs': inputs, 'payloads': {}, 'nodeTestsExecuted': False,
              'privateSigningKeysRead': False}
    root_key = (Path('/root/archive/kore-own-stage1') / 'payload-root.key').read_bytes()
    signer = json.loads((Path('/root/archive/kore-own-stage1') / 'signer-public.json')
                        .read_text())['certificate_sha256']

    # Official build.13 and build.20 host cores / UI payloads.
    for branch, table_key in (('previous', 'previous'), ('new', 'new')):
        host = source_path(table_key, 'host')
        ui = source_path(table_key, 'ui')
        for label, path in (('core', host), ('ui', ui)):
            meta, plain, members, auth = official_payload(path, label)
            name = branch + '-' + label
            save_payload(work, name, meta, plain, members)
            report['payloads'][name] = dict(source=str(path), **auth)
        with zipfile.ZipFile(host) as archive:
            dest = work / (branch + '-host')
            dest.mkdir()
            for member in ('classes.dex', 'classes2.dex'):
                (dest / member).write_bytes(archive.read(member))

    # Own release13 host core and UI payloads (own signature, own key material).
    own_host = source_path('own', 'host')
    own_ui = source_path('own', 'ui')
    blobs, meta, core = own.verify_host(own_host.read_bytes(), root_key, signer)
    save_payload(work, 'own-core', meta, own.zip_members(core), core)
    report['payloads']['own-core'] = {'source': str(own_host), 'dexSha256': sha(core['classes.dex']),
                                      'memberCount': len(core), 'rsaSignatureVerified': True,
                                      'aesGcmVerified': True}
    ui_meta, members = own.verify_plugin(own_ui.read_bytes(), root_key, signer)
    save_payload(work, 'own-ui', ui_meta, own.zip_members(members), members)
    report['payloads']['own-ui'] = {'source': str(own_ui), 'dexSha256': sha(members['classes.dex']),
                                    'memberCount': len(members), 'rsaSignatureVerified': True,
                                    'aesGcmVerified': True}

    # Provider plugins: build.13 media3 (previous), build.20 media3 / zhuiju / node.
    providers = {
        'previous-media3': (source_path('previous', 'media3'), 'media3'),
        'new-media3': (source_path('new', 'media3'), 'media3'),
        'new-zhuiju': (source_path('new', 'zhuiju'), 'zhuiju'),
        'new-node': (source_path('new', 'node'), 'node'),
    }
    for name, (path, label) in providers.items():
        meta, members, auth = read_plugin_dex(path, label)
        dest = work / name
        dest.mkdir()
        (dest / 'metadata.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
        (dest / 'classes.dex').write_bytes(members['classes.dex'])
        report['payloads'][name] = dict(source=str(path), **auth)

    # The v11 original host core is the base that the Own delta is measured against:
    # tools/patch_core13.py keeps the Own Hotfix2 core on that original, so the
    # Own-only delta is (own-core vs original-core), not (own-core vs build.13).
    originals = original_inputs(work, Path('/root/archive/kore-own-stage1/originals/KORE-1201.rar'))
    meta, plain, members, auth = official_payload(originals['host'], 'core')
    save_payload(work, 'original-core', meta, plain, members)
    report['payloads']['original-core'] = dict(source=str(originals['host']), **auth)
    report['originalRarSha256'] = ORIGINAL_SHA
    require(set(report['payloads']) == {
        'original-core', 'previous-core', 'previous-ui', 'new-core', 'new-ui', 'own-core', 'own-ui',
        'previous-media3', 'new-media3', 'new-zhuiju', 'new-node'}, 'Preparation payload set changed')
    (work / 'input-record.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                                            encoding='utf-8')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(argv)
    result = prepare(args.work)
    text = json.dumps({key: result[key] for key in ('status', 'tag', 'workDirectory')}, ensure_ascii=False, indent=2)
    if args.report:
        require(not args.report.exists(), 'Report already exists')
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(text)
    print(json.dumps({name: row.get('dexSha256') for name, row in result['payloads'].items()},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

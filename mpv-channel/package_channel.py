#!/usr/bin/env python3
"""Seal MPV and the two routed payloads using Kore Own's existing v2 mechanism."""
import argparse
import base64
import copy
from datetime import datetime, timezone
import gzip
import hashlib
import hmac
import io
import json
from pathlib import Path
import re
import subprocess
import shutil
import sys
import zipfile
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12
import os

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT.parent))
from binary_patch import valid_dex
from verify_dex_order import violations
TEMP = Path('/tmp/rev-kore-mpv-channel')
BUILD = TEMP/'build'
ARCHIVE = Path('/root/archive/kore-own-stage1')
BASE = Path('/sdcard/Download/DSH-Go/kore-own-stage1/out/Kore-Own-stage1-arm64-20261203-105344.apk')
BASE_SHA = 'a2768dbb3645f97cb2af6934088d458233ed0c00737a37eb3b8c5a0ef535207a'
TRACKS_BASE = PROJECT/'out/Kore-Own-MPV-arm64-20261203-162015.apk'
TRACKS_BASE_SHA = '7b58cf083986e0fd0af15c5b05f485df650709504e84f76389f3f8d7d1a16b7f'
OUT = PROJECT/'out'
REPORTS = PROJECT/'reports'
UI_VERSION = '1.0.12'
MPV_VERSION = '1.0.0'
TRACKS_CANDIDATE = False
DECODER_CANDIDATE = False
DECODER_UI_SHA256 = '8c1c06dcbc66f9900d7b8eea0b8f0a56bf3b1d81c5202c5b22f73c8a3060eb3c'
DELIVERY = Path('/sdcard/Download/DSH-Go/kore-own-mpv')
PACKAGE = 'com.koreplay.ownapp'
MANIFEST = 'assets/koreplay/protection.json'
SIGNATURE = 'assets/koreplay/protection.sig'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def raw_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def packed_symbols(rows):
    return base64.b64encode(gzip.compress(('\n'.join(sorted(set(rows)))+'\n' if rows else '').encode(), mtime=0)).decode()


def unpacked_symbols(value):
    return set(gzip.decompress(base64.b64decode(value)).decode().splitlines())


def dex_symbols(data):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    symbols = set()
    for cls in DEX(data).get_classes():
        owner = cls.get_name()
        symbols.add(f"C|{owner}|{cls.get_access_flags()}|{cls.get_superclassname()}|{','.join(sorted(cls.get_interfaces()))}")
        for method in cls.get_methods():
            symbols.add(f"M|{owner}->{method.get_name()}{method.get_descriptor().replace(' ', '')}|{method.get_access_flags()}")
        for field in cls.get_fields():
            symbols.add(f"F|{owner}->{field.get_name()}:{field.get_descriptor()}|{field.get_access_flags()}")
    return symbols


def zip_members(members):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as package:
        for name, data in sorted(members.items()):
            assert not name.startswith('/') and '..' not in Path(name).parts
            package.writestr(name, data)
    return stream.getvalue()


def member_table(members):
    return [{'path': name, 'size': len(data), 'sha256': sha(data)} for name,data in sorted(members.items())]


def replace_dex(label, dex):
    with zipfile.ZipFile(TEMP/'input'/label/'plain.zip') as package:
        members = {i.filename: package.read(i) for i in package.infolist() if not i.is_dir()}
    assert 'classes.dex' in members
    before = dex_symbols(members['classes.dex'])
    after = dex_symbols(dex)
    assert before <= after, f'Existing declarations changed/removed: {label}: {sorted(before-after)[:8]}'
    members['classes.dex'] = dex
    return zip_members(members), member_table(members), sorted(after-before)


def excluded(name):
    return (name.endswith('/') or name in [MANIFEST, SIGNATURE, 'META-INF/MANIFEST.MF']
            or bool(re.match(r'^META-INF/.*\.(SF|RSA|DSA|EC)$', name, re.I)))


def cleanup_build_apks():
    build_root = BUILD.parent if TRACKS_CANDIDATE or DECODER_CANDIDATE else TEMP
    subprocess.run(['keep-latest','build','*.apk','2'],cwd=build_root,check=True)


def main():
    global BUILD, OUT, REPORTS, UI_VERSION, MPV_VERSION, TRACKS_CANDIDATE, DECODER_CANDIDATE, BASE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tracks-candidate', action='store_true')
    parser.add_argument('--decoder-candidate', action='store_true')
    args = parser.parse_args()
    assert not (args.tracks_candidate and args.decoder_candidate)
    TRACKS_CANDIDATE, DECODER_CANDIDATE = args.tracks_candidate, args.decoder_candidate
    if TRACKS_CANDIDATE:
        BASE = TRACKS_BASE
        BUILD = TEMP/'tracks/build'
        OUT = PROJECT/'out/tracks-candidate'
        REPORTS = PROJECT/'reports/tracks'
        UI_VERSION, MPV_VERSION = '1.0.13', '1.0.1'
    elif DECODER_CANDIDATE:
        BASE = TRACKS_BASE
        BUILD = TEMP/'decoder/build'
        OUT = PROJECT/'out/decoder-candidate'
        REPORTS = PROJECT/'reports/decoder'
        UI_VERSION, MPV_VERSION = '1.0.16', '1.0.3'
    REPORTS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'plugins').mkdir(exist_ok=True)
    (DELIVERY/'out/plugins').mkdir(parents=True, exist_ok=True)
    signer = json.loads((ARCHIVE/'signer-public.json').read_text())
    key, cert, _ = pkcs12.load_key_and_certificates((ARCHIVE/'kore-own.keystore').read_bytes(),
                                                  (ARCHIVE/'keystore-password.txt').read_bytes().strip())
    certificate = cert.public_bytes(Encoding.DER)
    assert sha(certificate) == signer['certificate_sha256']
    root_key = (ARCHIVE/'payload-root.key').read_bytes()
    key_id = sha(root_key)
    def sign(data):
        signature = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
        cert.public_key().verify(signature, data, padding.PKCS1v15(), hashes.SHA256())
        return signature
    def seal(plain, plugin_id, abi, guard=None):
        material = f'{PACKAGE}|own-plugin-v1|{plugin_id}|{abi}|{sha(plain)}'.encode()
        aes_key = hmac.digest(root_key, material, 'sha256')
        aad = f'{PACKAGE}|plugin-v2|{plugin_id}|{abi}|{key_id}'
        if guard is not None:
            aad += '|'+guard
        iv = os.urandom(12)
        encrypted = AESGCM(aes_key).encrypt(iv, plain, aad.encode())
        assert AESGCM(aes_key).decrypt(iv, encrypted, aad.encode()) == plain
        return encrypted, {'size':len(encrypted), 'sha256':sha(encrypted), 'plainSha256':sha(plain),
                           'iv':base64.b64encode(iv).decode()}
    def plugin_package(meta, plain, files):
        abi, = meta['abis']
        meta = copy.deepcopy(meta)
        meta['files'] = files
        meta['contentSha256'] = sha(plain)
        encrypted, info = seal(plain, meta['pluginId'], abi, meta['guardSha256'])
        meta['payload'].update(info)
        raw = raw_json(meta)
        container = zip_members({'plugin.json':raw, 'plugin.sig':sign(raw), 'payload.kpg':encrypted})
        with zipfile.ZipFile(io.BytesIO(container)) as package:
            assert sorted(package.namelist()) == ['payload.kpg','plugin.json','plugin.sig']
            assert package.testzip() is None
        return container, meta
    package_base_sha = sha(BASE.read_bytes())
    expected_base_sha = TRACKS_BASE_SHA if TRACKS_CANDIDATE or DECODER_CANDIDATE else BASE_SHA
    assert package_base_sha == expected_base_sha, f'Unexpected package base APK: {package_base_sha}'
    dex = {label:(BUILD/label/'classes.dex').read_bytes() for label in ['host','host2','core','ui','mpv']}
    for label,data in dex.items():
        assert valid_dex(data) and violations(data)['violations'] == 0, label
    if DECODER_CANDIDATE:
        assert sha(dex['ui']) == DECODER_UI_SHA256, 'Decoder UI DEX does not match the tested candidate'
    mpv_exports = dex_symbols(dex['mpv'])
    player_owner = 'Lcom/koreplay/player/mpv/MpvPlayer;'
    track_methods = {'getTrackInfo()Lcom/github/tvbox/osc/player/TrackInfo;',
                     'selectTrack(II)V', 'setOnTracksChangedListener(Ljava/lang/Runnable;)V'}
    track_imports = {row for row in mpv_exports if row.startswith('C|'+player_owner+'|') or
                     any(row.startswith('M|'+player_owner+'->'+method+'|') for method in track_methods)} if TRACKS_CANDIDATE or DECODER_CANDIDATE else set()
    decoder_methods = {'getVideoDecodeMode(Landroid/content/Context;)I',
                       'setVideoDecodeMode(Landroid/content/Context;I)V',
                       'getDecoderInfo()Ljava/lang/String;'}
    decoder_imports = {row for row in mpv_exports if any(row.startswith('M|'+player_owner+'->'+method+'|')
                                                          for method in decoder_methods)} if DECODER_CANDIDATE else set()
    ui_mpv_imports = track_imports | decoder_imports
    if TRACKS_CANDIDATE or DECODER_CANDIDATE:
        assert len(track_imports) == 4, 'Missing MPV track ABI'
    if DECODER_CANDIDATE:
        assert len(decoder_imports) == 3, 'Missing MPV decoder ABI'
        assert len(ui_mpv_imports) == 7, 'Unexpected UI-to-MPV ABI'
    with zipfile.ZipFile(BASE) as base:
        blobs = {i.filename:base.read(i) for i in base.infolist() if not excluded(i.filename)}
        host = json.loads(base.read(MANIFEST))
        cert.public_key().verify(base.read(SIGNATURE), base.read(MANIFEST), padding.PKCS1v15(), hashes.SHA256())
    assert host['pluginSystem']['keyId'] == key_id
    assert host['signerSha256'] == sha(certificate)
    for name,data in blobs.items():
        if name.startswith('assets/kore-own/plugins/') and name.endswith('.koreplugin'):
            with zipfile.ZipFile(io.BytesIO(data)) as container:
                original_meta = json.loads(container.read('plugin.json'))
            if original_meta['pluginId'] != 'ui':
                filename = original_meta['pluginId']+'-arm64-v8a-own-'+original_meta['pluginVersion']+'.koreplugin'
                (OUT/'plugins'/filename).write_bytes(data)
    report = {'package':PACKAGE,'baselineSha256':BASE_SHA,'packageBaseSha256':package_base_sha,
              'packageBase':str(BASE),'signerSha256':sha(certificate),'payloads':{}}
    assert dex_symbols(blobs['classes.dex']) == dex_symbols(dex['host']), 'Host declarations changed'
    report['hostDex'] = {'beforeSha256':sha(blobs['classes.dex']),'sha256':sha(dex['host']),
                         'existingDeclarationsPreserved':True,'scope':'CapabilityBootstrap.rejectOptionalPlayer adds mpv beside ijk'}
    blobs['classes.dex'] = dex['host']
    assert dex_symbols(blobs['classes2.dex']) == dex_symbols(dex['host2']), 'Host2 declarations changed'
    report['seedMigrationDex'] = {'beforeSha256':sha(blobs['classes2.dex']),'sha256':sha(dex['host2']),
                                 'existingDeclarationsPreserved':True,'scope':'NativeIdentity.seedBundled/brokenTrial known baseline migration'}
    blobs['classes2.dex'] = dex['host2']
    host_exports = unpacked_symbols(host['pluginSystem']['exports'])
    for label in ['core','ui']:
        plain, files, added = replace_dex(label, dex[label])
        report['payloads'][label] = {'plainSha256':sha(plain),'files':len(files),'addedDeclarations':added}
        if label == 'core':
            host_exports.update(added)
            encrypted, info = seal(plain, 'core', 'core-payload')
            host['corePayload'].update(info)
            host['corePayload']['files'] = files
            blobs[host['corePayload']['path']] = encrypted
        else:
            meta = json.loads((TEMP/'input/ui/plugin.json').read_text())
            meta['pluginVersion'] = UI_VERSION
            meta['compatibility']['exports'] = packed_symbols(unpacked_symbols(meta['compatibility']['exports']) | set(added))
            if TRACKS_CANDIDATE or DECODER_CANDIDATE:
                meta['compatibility']['imports']['mpv'] = packed_symbols(ui_mpv_imports)
            container, updated = plugin_package(meta, plain, files)
            blobs['assets/kore-own/plugins/ui-arm64-v8a.koreplugin'] = container
            output = OUT/'plugins'/f'ui-arm64-v8a-own-{UI_VERSION}.koreplugin'
            output.write_bytes(container)
            report['payloads']['ui'].update({'containerSha256':sha(container),'version':updated['pluginVersion'],
                                             'dexSha256':sha(dex['ui'])})
    host['pluginSystem']['exports'] = packed_symbols(host_exports)
    host['pluginSystem']['apis']['mpv'] = 1
    factory = 'Lcom/koreplay/player/mpv/MpvPlayerFactory;'
    factory_imports = {s for s in mpv_exports if s.startswith('C|'+factory+'|') or s.startswith('M|'+factory+'->create()')}
    assert len(factory_imports) == 2, factory_imports
    host['pluginSystem']['imports']['mpv'] = packed_symbols(factory_imports | ui_mpv_imports)
    host_owners = ['Lxyz/doikki/videoplayer/player/AbstractPlayer;',
                   'Lxyz/doikki/videoplayer/player/AbstractPlayer$PlayerEventListener;',
                   'Lxyz/doikki/videoplayer/player/PlayerFactory;']
    if TRACKS_CANDIDATE or DECODER_CANDIDATE:
        host_owners += ['Lcom/github/tvbox/osc/player/TrackInfo;', 'Lcom/github/tvbox/osc/player/TrackInfoBean;']
    mpv_imports = {s for s in host_exports if any(s.startswith(kind+'|'+owner+suffix)
                  for owner in host_owners for kind,suffix in [('C','|'),('M','->'),('F','->')])}
    assert mpv_imports and mpv_imports <= host_exports
    native_report = 'reports/decoder/native-aliases.json' if DECODER_CANDIDATE else 'reports/native-aliases.json'
    native_record = json.loads((PROJECT/native_report).read_text())
    members = {'classes.dex':dex['mpv']}
    for name,info in native_record['libraries'].items():
        data = (BUILD/'native/arm64-v8a'/name).read_bytes()
        assert sha(data) == info['sha256']
        members['lib/arm64-v8a/'+name] = data
    plain = zip_members(members)
    template = json.loads((TEMP/'input/ijk/plugin.json').read_text())
    template.update({'pluginId':'mpv','pluginVersion':MPV_VERSION,'title':'MPV 播放引擎',
                     'description':'Kore Own MPV 第三播放通道，ARM64，沿用现有播放器插件合同。'})
    template['compatibility'].update({'exports':packed_symbols(mpv_exports),
                                      'imports':{'host':packed_symbols(mpv_imports)},'resources':packed_symbols([])})
    container, meta = plugin_package(template, plain, member_table(members))
    assert unpacked_symbols(host['pluginSystem']['imports']['mpv']) <= unpacked_symbols(meta['compatibility']['exports'])
    blobs['assets/kore-own/plugins/mpv-arm64-v8a.koreplugin'] = container
    output = OUT/'plugins'/f'mpv-arm64-v8a-own-{MPV_VERSION}.koreplugin'
    output.write_bytes(container)
    report['payloads']['mpv'] = {'plainSha256':sha(plain),'containerSha256':sha(container),'files':len(members),
                                 'version':MPV_VERSION, 'trackImports':sorted(track_imports),
                                 'decoderImports':sorted(decoder_imports),
                                 'exports':len(mpv_exports),'importsHost':len(mpv_imports),'factoryImports':sorted(factory_imports)}
    if TRACKS_CANDIDATE:
        assert set(track_imports) <= unpacked_symbols(meta['compatibility']['exports'])
    host['ownBuild'].update({'stage':2,
                             'feature':'mpv-decoder-candidate' if DECODER_CANDIDATE else ('mpv-tracks-candidate' if TRACKS_CANDIDATE else 'mpv-channel'),
                             'pluginSeed':'own-mpv-decoder-v4' if DECODER_CANDIDATE else ('own-mpv-tracks-v1' if TRACKS_CANDIDATE else 'own-mpv-channel-v1')})
    old_groups = {row['path']:row.get('capability','host') for row in host['files']}
    host['files'] = [{**row,'capability':old_groups.get(row['path'],'host')} for row in member_table(blobs)]
    raw = raw_json(host)
    blobs[MANIFEST],blobs[SIGNATURE] = raw,sign(raw)
    staging = BUILD/'staging'
    staging.mkdir(exist_ok=True)
    unsigned, aligned = staging/'unsigned.apk',staging/'aligned.apk'
    with zipfile.ZipFile(unsigned,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as package:
        for name,data in blobs.items():
            package.writestr(name,data,compress_type=zipfile.ZIP_STORED if name.startswith('assets/kore-own/plugins/') else zipfile.ZIP_DEFLATED)
    subprocess.run(['zipalign','-f','-p','4',str(unsigned),str(aligned)],check=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    apk = OUT/f'Kore-Own-MPV-arm64-{stamp}.apk'
    subprocess.run(['apksigner','sign','--ks',str(ARCHIVE/'kore-own.keystore'),'--ks-type','PKCS12',
                    '--ks-pass','file:'+str(ARCHIVE/'keystore-password.txt'),'--ks-key-alias','kore-own',
                    '--v1-signing-enabled','true','--v2-signing-enabled','true','--v3-signing-enabled','true',
                    '--v4-signing-enabled','false','--out',str(apk),str(aligned)],check=True)
    signature = subprocess.run(['apksigner','verify','--verbose','--print-certs',str(apk)],check=True,text=True,capture_output=True).stdout
    assert 'Verified using v2 scheme (APK Signature Scheme v2): true' in signature
    assert 'Verified using v3 scheme (APK Signature Scheme v3): true' in signature
    (REPORTS/'apk-signature.txt').write_text(signature)
    report.update({'apk':str(apk),'apkSha256':sha(apk.read_bytes()),'bytes':apk.stat().st_size,'hostFileCount':len(host['files']),
                   'tracksCandidate':TRACKS_CANDIDATE,'decoderCandidate':DECODER_CANDIDATE,'deviceTestsExecuted':False,
                   'coreAndUiExistingDeclarationsPreserved':True,'privateSigningMaterialInArtifacts':False})
    (REPORTS/'build-record.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    shutil.copy2(apk,BUILD/apk.name)
    (BUILD/'current-apk.txt').write_text(str(apk)+'\n')
    cleanup_build_apks()
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Sync the MPV plugin native closure to the official runtime-mpv 1.2.0.

Inputs (downloaded from FongMi/Release):
  runtime-mpv-1.2.0-arm64-v8a.apk  (module release, 2026-12-19)
  mobile-arm64_v8a.apk 5.9.7       (FFmpeg + libc++ closure)

Steps: verify digests, extract the four libraries, apply the equal-length
SONAME/NEEDED aliases, check the JNI contract, rebuild the adapter DEX with
MPVLib.resolveCencKey, seal the mpv 1.0.10 plugin and read it back.

Usage:
  python3 -B native-d/upgrade_mpv120.py [--work DIR] [--out DIR] [--dex PATH]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'mpv-channel' / 'open-plugins'), str(ROOT / 'mpv-channel'), str(ROOT)]
import prepare_native as native  # noqa: E402
from package_split import validate_metadata, verify_plugin  # noqa: E402
from package_channel import member_table, raw_json, unpacked_symbols, zip_members  # noqa: E402
from package_subtitles import bump_version, dex_facts, seal  # noqa: E402
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, pkcs12  # noqa: E402

ARCHIVE = Path('/root/archive/kore-own-stage1')
DEFAULT_WORK = Path('/tmp/rev-kore-mpv120')
DEFAULT_OUT = ROOT / 'out' / 'upstream-build20-20261217' / 'mpv120'
BASELINE_PLUGIN = ROOT / 'out' / 'upstream-build20-20261217' / 'phaseB-release' / 'mpv-arm64-v8a-own-1.0.9.koreplugin'
BASELINE_PLUGIN_SHA = '853eb5075f8d4cb4db211e2e4ef73110ad092eaf96d04f785f9fbbfd51f78401'
FACADE = ROOT / 'mpv-channel' / 'src' / 'is' / 'xyz' / 'mpv' / 'MPVLib.java'
SYSROOT = Path('/root/android-sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/aarch64-linux-android')
ANDROID_LIBS = {'libc.so', 'libm.so', 'libdl.so', 'liblog.so', 'libjnigraphics.so', 'libz.so',
                'libandroid.so', 'libEGL.so', 'libGLESv2.so', 'libOpenSLES.so', 'libmediandk.so', 'libvulkan.so'}
PLUGIN_NAMES = {'libmpv.so', 'libmpvffm.so', 'libmpv_cxx_rt.so', 'libmpvjni.so'}
TARGET_MEMBERS = {'lib/arm64-v8a/' + name for name in PLUGIN_NAMES} | {'classes.dex'}
CALLBACKS = {
    'eventProperty': ['(Ljava/lang/String;)V', '(Ljava/lang/String;Z)V', '(Ljava/lang/String;J)V',
                      '(Ljava/lang/String;D)V', '(Ljava/lang/String;Ljava/lang/String;)V'],
    'event': ['(I)V'], 'eventCommandReply': ['(JIJ)V'],
    'eventEndFile': ['(IILjava/lang/String;)V'], 'logMessage': ['(Ljava/lang/String;ILjava/lang/String;)V'],
}
STREAM_METHODS = ['read', 'seek', 'size', 'cancel', 'close']
STREAM_DESCRIPTORS = ['(Ljava/nio/ByteBuffer;)I', '(J)J', '()J', '()V']
INPUTS = {
    'runtime': {'name': 'runtime-mpv-1.2.0-arm64-v8a.apk',
                'sha256': '2bcdbc6d9da9d67f377a94884ce8a8b0493eef98de44224464adbf3fd9e1eb76',
                'bytes': 18508156, 'versionName': '1.2.0'},
    'tv': {'name': 'mobile-5.9.7-arm64.apk',
           'sha256': '122de8d38de4cd43e6c4ef79a7e5acb7f699a82b8f63eba2c8f50f939ecc75b4',
           'bytes': 57761703, 'versionName': '5.9.7'},
}
LIBRARIES = {  # original (unaliased) member -> (bytes, sha256)
    'libmpv.so': (18403976, '090e999589de260390318c2c46088e4b4fe528339e7cb8f61ccd81212a6c421b'),
    'libplayer.so': (66864, '61b9cda064cd7b0ddfd81ba033e65acaff3f2121882b55077d523afa59f56863'),
    'libffmpeg.so': (24773688, '8affd797e83f733116a6028c22b0ae310d42e955266888f48e991ce1a880e7a6'),
    'libc++_shared.so': (1423696, 'b5d97c38a728afe28d341cda3369f512d35eaf9c680c1b0563cd6a63e395230f'),
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(cmd):
    result = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError('command failed: %s: %s' % (cmd[0], result.stderr[-400:]))
    return result.stdout


def alias_bytes(original: bytes, source_name: str) -> bytes:
    names, _, _ = native.elf(original)
    data = bytearray(original)
    for item in names:
        replacement = native.ALIASES.get(item['value'])
        if not replacement or replacement == item['value']:
            continue
        if len(replacement) != len(item['value']):
            raise ValueError('alias length differs: ' + item['value'])
        offset = item['offset']
        data[offset:offset + len(replacement)] = replacement.encode('ascii')
    return bytes(data)


def load_libraries(work: Path) -> dict:
    sources = {}
    for kind, spec in INPUTS.items():
        path = work / spec['name']
        raw = path.read_bytes()
        if sha(raw) != spec['sha256'] or len(raw) != spec['bytes']:
            raise SystemExit('input APK digest mismatch: ' + path.name)
        with zipfile.ZipFile(path) as archive:
            if kind == 'runtime':
                meta = json.loads(archive.read('assets/runtime.json'))
                if (meta['module'], meta['packageName'], meta['versionName']) != ('mpv', 'com.fongmi.runtime.mpv', '1.2.0'):
                    raise SystemExit('unexpected runtime metadata: %r' % meta)
            for name, (size, digest) in LIBRARIES.items():
                member = 'lib/arm64-v8a/' + name
                if member not in archive.namelist():
                    continue
                data = archive.read(member)
                if len(data) != size or sha(data) != digest:
                    raise SystemExit('library digest mismatch: ' + name)
                if name in sources:
                    raise SystemExit('duplicate library in inputs: ' + name)
                sources[name] = {'data': data, 'apk': path.name, 'apkSha256': spec['sha256']}
    if set(sources) != set(LIBRARIES):
        raise SystemExit('missing libraries: ' + repr(set(LIBRARIES) - set(sources)))
    return sources


def build_aliased(sources: dict) -> dict:
    libraries = {}
    for source_name, info in sources.items():
        target = native.ALIASES[source_name]
        patched = alias_bytes(info['data'], source_name)
        edits, dynamic, _ = native.check_alias_bytes(info['data'], patched, source_name)
        libraries[target] = {'data': patched, 'sourceName': source_name,
                             'sourceSha256': info['sourceSha256'] if 'sourceSha256' in info else sha(info['data']),
                             'sha256': sha(patched), 'bytes': len(patched),
                             'edits': [{'tag': e['tag'], 'offset': e['offset'], 'value': e['value'],
                                        'replacement': e['replacement']} for e in edits],
                             'dynamicNames': dynamic}
    names = set(libraries)
    graph = {}
    for name, info in libraries.items():
        dynamic = info['dynamicNames']
        if [item['value'] for item in dynamic if item['tag'] == 'SONAME'] != [name]:
            raise ValueError('closure SONAME mismatch: ' + name)
        needed = [item['value'] for item in dynamic if item['tag'] == 'NEEDED']
        if not set(needed) <= names | ANDROID_LIBS:
            raise ValueError('unresolved native dependency: %s: %s' % (name, needed))
        graph[name] = {'private': [item for item in needed if item in names],
                       'android': [item for item in needed if item in ANDROID_LIBS]}
    return {'libraries': libraries, 'graph': graph}


def elf_facts(path: Path) -> dict:
    data = path.read_bytes()
    if data[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<H', data, 18)[0] != 183:
        raise ValueError('not ELF64 AArch64: ' + str(path))
    phoff = struct.unpack_from('<Q', data, 32)[0]
    phentsize, phnum = struct.unpack_from('<HH', data, 54)
    aligns = set()
    for index in range(phnum):
        tag, flags, offset, vaddr, paddr, filesz, memsz, align = struct.unpack_from('<IIQQQQQQ', data, phoff + index * phentsize)
        if tag == 1:
            aligns.add(align)
    dynamic = run(['readelf', '-d', '-W', str(path)])
    exports = {line.split()[-1].split('@')[0] for line in run(['nm', '-D', '--defined-only', str(path)]).splitlines() if line.split()}
    undefined = {line.split()[-1].split('@')[0] for line in run(['nm', '-D', '--undefined-only', str(path)]).splitlines() if line.split()}
    return {'aligns': aligns, 'needed': re.findall(r'\(NEEDED\).*\[(.*?)\]', dynamic),
            'soname': (re.search(r'\(SONAME\).*\[(.*?)\]', dynamic) or [None, None])[1],
            'exports': exports, 'undefined': undefined, 'sha256': sha(data), 'bytes': len(data)}


def closure_defined(paths) -> set:
    defined = set()
    for path in paths:
        defined |= {line.split()[-1].split('@')[0] for line in run(['nm', '-D', '--defined-only', str(path)]).splitlines() if line.split()}
    return defined


def check_contract(out: Path, facts: dict, shipped_jni: set, facade: str, lib_path: Path = None) -> list:
    checks = []
    declared = re.findall(r'public static native [\w\[\]]+ (\w+)\(', facade)
    if len(declared) != 18:
        raise ValueError('facade native count changed: %d' % len(declared))
    missing = [n for n in declared if 'Java_is_xyz_mpv_MPVLib_' + n not in facts['exports']]
    if missing:
        raise ValueError('facade natives missing: ' + ', '.join(missing))
    checks.append('18 facade natives exported')
    jni = {e for e in facts['exports'] if e.startswith('Java_is_xyz_mpv_MPVLib_')}
    if jni != shipped_jni or len(jni) != 28:
        raise ValueError('JNI export set differs from runtime-mpv 1.2.0: %d' % len(jni))
    if 'Java_is_xyz_mpv_MPVLib_getBitmapSubtitleFrame' not in jni:
        raise ValueError('1.2.0 getBitmapSubtitleFrame export missing')
    checks.append('28 JNI exports equal runtime-mpv 1.2.0 (incl. getBitmapSubtitleFrame)')
    if 'public static byte[] resolveCencKey(String request, byte[] keyId)' not in facade:
        raise ValueError('facade lacks resolveCencKey(String, byte[])')
    checks.append('resolveCencKey static method present for the 1.2.0 CENC callback lookup')
    blob = (lib_path or (out / 'libmpvjni.so')).read_bytes()
    strings = {m.group(0) for m in re.finditer(rb'[\x20-\x7e]{3,}', blob)}
    for name, descriptors in CALLBACKS.items():
        if name.encode() not in strings:
            raise ValueError('callback name missing: ' + name)
        for descriptor in descriptors:
            if descriptor.encode() not in strings:
                raise ValueError('callback descriptor missing: ' + name + descriptor)
    checks.append('9 callback names/descriptors present')
    if b'is/xyz/mpv/MPVLib$Stream' not in strings:
        raise ValueError('Stream class missing')
    for method in STREAM_METHODS:
        if method.encode() not in strings:
            raise ValueError('Stream method missing: ' + method)
    for descriptor in STREAM_DESCRIPTORS:
        if descriptor.encode() not in strings:
            raise ValueError('Stream descriptor missing: ' + descriptor)
    checks.append('5 Stream methods and descriptors present')
    order = re.search(r'new String\[\]\{([^}]*)\}', facade)
    if not order or re.findall(r'"([^"]+)"', order.group(1)) != ['mpv_cxx_rt', 'mpvffm', 'mpv', 'mpvjni']:
        raise ValueError('load order changed')
    checks.append('four-library load order unchanged')
    for name in PLUGIN_NAMES:
        info = facts if name == 'libmpvjni.so' else elf_facts(out / name)
        if info['soname'] != name:
            raise ValueError('SONAME mismatch: ' + name)
        if info['aligns'] != {0x4000}:
            raise ValueError('LOAD alignment: %s %s' % (name, info['aligns']))
        if set(info['needed']) - (PLUGIN_NAMES | ANDROID_LIBS):
            raise ValueError('unexpected NEEDED: %s %s' % (name, set(info['needed']) - PLUGIN_NAMES - ANDROID_LIBS))
        if info['soname'] in info['needed']:
            raise ValueError('self dependency: ' + name)
    if 'libjnigraphics.so' not in facts['needed']:
        raise ValueError('1.2.0 bridge should depend on libjnigraphics.so')
    checks.append('4-library closure SONAME/NEEDED, 16 KB alignment, libjnigraphics dependency')
    providers = closure_defined([out / name for name in ('libmpv.so', 'libmpvffm.so', 'libmpv_cxx_rt.so')])
    providers |= closure_defined([SYSROOT / '24' / name for name in ('libc.so', 'libm.so', 'libdl.so', 'liblog.so', 'libjnigraphics.so')])
    unresolved = sorted(facts['undefined'] - providers - {'memfd_create'})
    if unresolved:
        raise ValueError('unresolved symbols: ' + ', '.join(unresolved[:10]))
    checks.append('all undefined symbols resolve inside the plugin closure')
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', default=str(DEFAULT_WORK))
    parser.add_argument('--out', default=str(DEFAULT_OUT))
    parser.add_argument('--dex', default=str(DEFAULT_WORK / 'adapter' / 'dex' / 'classes.dex'))
    args = parser.parse_args(argv)
    work, out, dex_path = Path(args.work), Path(args.out), Path(args.dex)
    out.mkdir(parents=True, exist_ok=True)
    root = (ARCHIVE / 'payload-root.key').read_bytes()
    signer = json.loads((ARCHIVE / 'signer-public.json').read_text())['certificate_sha256']

    sources = load_libraries(work)
    aliased = build_aliased(sources)
    for name, info in aliased['libraries'].items():
        (out / name).write_bytes(info['data'])

    # The runtime-mpv 1.2.0 original libplayer.so is the reference export set.
    original_jni = sources['libplayer.so']['data']
    original_path = work / 'reference-libplayer-1.2.0.so'
    original_path.write_bytes(original_jni)
    shipped_jni = {e for e in elf_facts(original_path)['exports'] if e.startswith('Java_is_xyz_mpv_MPVLib_')}
    facts = elf_facts(out / 'libmpvjni.so')
    facade = FACADE.read_text()
    checks = check_contract(out, facts, shipped_jni, facade)

    # Negative controls: a real byte mutation of the aliased bridge must be rejected.
    negatives = {}
    blob = (out / 'libmpvjni.so').read_bytes()
    mutations = {
        'jni-export-renamed': lambda d: d.replace(b'Java_is_xyz_mpv_MPVLib_create', b'Java_is_xyz_mpv_MPVLib_creatX'),
        'callback-descriptor-removed': lambda d: d.replace(b'(JIJ)V', b'\x00' * 6),
        'soname-changed': lambda d: d.replace(b'libmpvjni.so\x00', b'libmpvjnX.so\x00'),
        'cenc-method-removed': None,
    }
    for name, mutate in mutations.items():
        if name == 'cenc-method-removed':
            try:
                check_contract(out, facts, shipped_jni, facade.replace(
                    'public static byte[] resolveCencKey(String request, byte[] keyId)', 'private static void disabled()'))
            except ValueError:
                negatives[name] = 'rejected'
            else:
                raise ValueError('negative control accepted: ' + name)
            continue
        mutated = mutate(blob)
        if mutated == blob:
            raise ValueError('negative control did not change bytes: ' + name)
        path = out / ('mutated-' + name + '.so')
        path.write_bytes(mutated)
        try:
            check_contract(out, elf_facts(path), shipped_jni, facade, path)
        except ValueError:
            negatives[name] = 'rejected'
        else:
            raise ValueError('negative control accepted: ' + name)
        finally:
            path.unlink()

    # Rebuild the MPV plugin: 1.0.9 baseline + new closure + new adapter DEX.
    baseline = BASELINE_PLUGIN.read_bytes()
    if sha(baseline) != BASELINE_PLUGIN_SHA:
        raise SystemExit('baseline plugin digest mismatch')
    meta, members = verify_plugin(baseline, root, signer)
    if (meta['pluginId'], meta['pluginVersion']) != ('mpv', '1.0.9'):
        raise SystemExit('expected mpv 1.0.9 baseline')
    dex = dex_path.read_bytes()
    rebuilt = dict(members)
    for name in PLUGIN_NAMES:
        rebuilt['lib/arm64-v8a/' + name] = (out / name).read_bytes()
    rebuilt['classes.dex'] = dex
    changed = sorted(k for k in rebuilt if members.get(k) != rebuilt[k])
    required = {'classes.dex', 'lib/arm64-v8a/libmpv.so', 'lib/arm64-v8a/libmpvffm.so', 'lib/arm64-v8a/libmpvjni.so'}
    if not set(changed) <= TARGET_MEMBERS or not required <= set(changed):
        raise SystemExit('unexpected member changes: ' + repr(changed))
    dex_data = dex_facts(dex, 'mpv-1.0.10')
    if not unpacked_symbols(meta['compatibility']['exports']) <= dex_data['symbols']:
        raise SystemExit('plugin exports are no longer satisfied by the rebuilt DEX')

    key, cert, _ = pkcs12.load_key_and_certificates(
        (ARCHIVE / 'kore-own.keystore').read_bytes(),
        (ARCHIVE / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != signer:
        raise SystemExit('signing certificate differs')
    plain = zip_members(rebuilt)
    info = copy.deepcopy(meta)
    info.update(pluginVersion=bump_version(meta['pluginVersion'], '1.1.0'),
                contentSha256=sha(plain), files=member_table(rebuilt))
    cipher, payload = seal(root, plain, 'mpv', 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({'plugin.json': raw_meta,
                       'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
                       'payload.kpg': cipher})
    verified, decoded = verify_plugin(raw, root, signer)
    if verified != info or decoded != rebuilt:
        raise SystemExit('sealed plugin read-back differs')
    target = out / ('mpv-arm64-v8a-own-%s.koreplugin' % info['pluginVersion'])
    target.write_bytes(raw)

    record = {
        'schemaVersion': 1,
        'phase': 'D follow-up: MPV runtime sync',
        'inputs': INPUTS,
        'libraries': {name: {'sourceName': i['sourceName'], 'sourceSha256': i['sourceSha256'],
                             'sha256': i['sha256'], 'bytes': i['bytes'], 'edits': i['edits']}
                      for name, i in aliased['libraries'].items()},
        'closure': aliased['graph'],
        'checks': checks,
        'negativeControls': negatives,
        'adapterDex': {'sha256': sha(dex), 'bytes': len(dex)},
        'plugin': {'file': target.name, 'sha256': sha(raw), 'bytes': len(raw),
                   'pluginVersion': info['pluginVersion'], 'contentSha256': info['contentSha256'],
                   'payloadSha256': info['payload']['sha256'], 'changedMembers': changed},
        'deviceTestsExecuted': False,
    }
    (out / 'sync-record.json').write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n')
    print('MPV120_SYNC_PASS checks=%d negatives=%d jni=%d plugin=%s sha256=%s bytes=%d' % (
        len(checks), len(negatives), len(shipped_jni), target.name, sha(raw), len(raw)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

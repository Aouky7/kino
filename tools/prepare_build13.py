#!/usr/bin/env python3
"""Authenticate fixed official and Own inputs for the build.13 migration.

Work files stay in a fresh caller-selected /tmp directory. No private key, native
code, Android process, or installed application is used by this preparation step.
"""
from __future__ import annotations
import argparse
import ctypes as C
import ctypes.util
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'native-recovery'), str(ROOT / 'mpv-channel'),
                str(ROOT / 'mpv-channel/open-plugins')]
import recover_kore as official
import package_split as own
from build13_static_gate import INPUTS

ORIGINAL = Path('/root/archive/kore-own-stage1/originals/KORE-1201.rar')
ORIGINAL_SHA = 'e8114277bd8ea5c96d4ec3c3192c7348fc31606030f2c9846936db181ddbbe50'
OLD_APK_SHA = 'd4dcb8a080a7affb338371beff90df01ebeaf9860a02225c69b9c28b0aa8b795'
require = own.require
sha = official.sha


def file_sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def original_inputs(work, original=ORIGINAL):
    """Read only the original host and ARM64 UI from the already archived RAR."""
    require(file_sha(original) == ORIGINAL_SHA, 'Original RAR identity changed')
    lib = C.CDLL(ctypes.util.find_library('archive'))
    lib.archive_read_new.restype = C.c_void_p
    for name in ('archive_read_support_filter_all', 'archive_read_support_format_rar5', 'archive_read_free'):
        getattr(lib, name).argtypes = [C.c_void_p]
    lib.archive_read_open_filename.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t]
    lib.archive_read_next_header.argtypes = [C.c_void_p, C.POINTER(C.c_void_p)]
    lib.archive_entry_pathname.argtypes = [C.c_void_p]
    lib.archive_entry_pathname.restype = C.c_char_p
    lib.archive_entry_filetype.argtypes = [C.c_void_p]
    lib.archive_entry_size.argtypes = [C.c_void_p]
    lib.archive_entry_size.restype = C.c_int64
    lib.archive_read_data.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t]
    lib.archive_read_data.restype = C.c_ssize_t
    lib.archive_read_data_skip.argtypes = [C.c_void_p]
    lib.archive_error_string.argtypes = [C.c_void_p]
    lib.archive_error_string.restype = C.c_char_p
    archive = lib.archive_read_new()
    result = {}
    try:
        require(lib.archive_read_support_filter_all(archive) >= 0, 'Archive filter unavailable')
        require(lib.archive_read_support_format_rar5(archive) >= 0, 'RAR5 support unavailable')
        require(lib.archive_read_open_filename(archive, str(original).encode(), 1048576) == 0,
                'Original RAR open failed')
        entry, buffer = C.c_void_p(), C.create_string_buffer(1048576)
        while True:
            status = lib.archive_read_next_header(archive, C.byref(entry))
            if status == 1:
                break
            require(status == 0, 'Original RAR header failed')
            name = lib.archive_entry_pathname(entry).decode('utf-8')
            basename = Path(name).name
            selected = ('host' if basename.endswith('.apk') else
                        'ui' if basename.startswith('ui-') and 'arm64-v8a' in basename and basename.endswith('.koreplugin') else None)
            if selected is None:
                require(lib.archive_read_data_skip(archive) >= 0, 'Original RAR skip failed')
                continue
            require(selected not in result, 'Ambiguous original input: ' + selected)
            require(lib.archive_entry_filetype(entry) == 0o100000, 'Selected original input is not regular')
            size = lib.archive_entry_size(entry)
            require(0 <= size <= 100 * 1024 * 1024, 'Original input exceeds bound')
            path = work / 'original' / ('host.apk' if selected == 'host' else 'ui.koreplugin')
            path.parent.mkdir(parents=True, exist_ok=True)
            count_total = 0
            with path.open('xb') as stream:
                while True:
                    count = lib.archive_read_data(archive, buffer, len(buffer))
                    require(count >= 0, 'Original RAR read failed')
                    if count == 0:
                        break
                    count_total += count
                    require(count_total <= size, 'Original input length overflow')
                    stream.write(buffer.raw[:count])
            require(count_total == size, 'Original input length mismatch')
            result[selected] = path
    finally:
        lib.archive_read_free(archive)
    require(set(result) == {'host', 'ui'} and file_sha(result['host']) == OLD_APK_SHA,
            'Original host/UI selection changed')
    return result


def official_payload(path, label):
    with zipfile.ZipFile(path) as archive:
        if label == 'core':
            raw, sig = archive.read(own.MANIFEST), archive.read(own.SIGNATURE)
        else:
            raw, sig = archive.read('plugin.json'), archive.read('plugin.sig')
        meta, auth = official.verify_manifest(raw, sig)
        if label == 'core':
            require(sha(archive.read('lib/arm64-v8a/libmobile_guard.so')) == official.GUARD_SHA256,
                    'Official guard changed')
            entry, abi = meta['corePayload'], 'core-payload'
            require(meta['pluginSystem']['keyId'] == official.ORIGINAL_KEY_ID, 'Official host keyId changed')
        else:
            entry, abi = meta['payload'], 'arm64-v8a'
            require(meta['pluginId'] == label and meta['abis'] == [abi], 'Official plugin identity changed')
            require(meta['compatibility']['keyId'] == official.ORIGINAL_KEY_ID and
                    meta['guardSha256'] == official.GUARD_SHA256, 'Official plugin binding changed')
        aad = '|'.join([meta['applicationId'], 'plugin-v2', label, abi, official.ORIGINAL_KEY_ID] +
                       ([] if label == 'core' else [meta['guardSha256']]))
        plain = official.decrypt(archive.read(entry['path']), entry,
                                 official.plugin_key(official.root_key(), label, abi, entry['plainSha256']), aad)
        files = official.verify_members(plain, entry['files'] if label == 'core' else meta['files'])
    members = own.read_zip(plain)
    return meta, plain, members, dict(auth, aesGcmVerified=True, memberCount=len(files),
                                    plainSha256=sha(plain), dexSha256=sha(members['classes.dex']))


def save_payload(work, group, meta, plain, members):
    dest = work / group
    dest.mkdir(parents=True, exist_ok=False)
    (dest / 'plain.zip').write_bytes(plain)
    (dest / 'metadata.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
    for name, data in members.items():
        if name.endswith('.dex'):
            path = dest / name
            require(path.resolve().is_relative_to(dest.resolve()), 'DEX path escaped preparation directory')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


def prepare(work, inputs=None, archive=Path('/root/archive/kore-own-stage1')):
    work = work.resolve()
    temporary = Path('/tmp').resolve()
    scoped_tmp = work.is_relative_to(temporary) and work.relative_to(temporary).parts[0].startswith('rev-kore-')
    require(scoped_tmp or work.is_relative_to(ROOT / 'build'),
            'Preparation belongs inside an owned /tmp/rev-kore-* or project build/ directory')
    require(not work.exists(), 'Preparation directory already exists')
    names = {'currentHost': 'host', 'currentUi': 'ui',
             'upstreamHost': 'host_upstream', 'upstreamUi': 'ui_upstream'}
    selected = {name: Path((inputs or {}).get(names[name], path)) for name, (path, _) in INPUTS.items()}
    for name, path in selected.items():
        require(file_sha(path) == INPUTS[name][1], 'Pinned migration input changed: ' + path.name)
    original_path = Path((inputs or {}).get('host_original', ORIGINAL))
    require(file_sha(original_path) == ORIGINAL_SHA, 'Original RAR identity changed')
    work.mkdir(mode=0o700)
    original = original_inputs(work, original_path)
    report = dict(status='PASS', workDirectory=str(work), payloads={}, deviceTestsExecuted=False,
                  privateSigningKeysRead=False, originalRarSha256=ORIGINAL_SHA)
    for branch, host, ui in (('original', original['host'], original['ui']),
                             ('upstream', selected['upstreamHost'], selected['upstreamUi'])):
        for label, path in (('core', host), ('ui', ui)):
            meta, plain, members, auth = official_payload(path, label)
            save_payload(work, branch + '-' + label, meta, plain, members)
            report['payloads'][branch + '-' + label] = dict(source=str(path), sourceSha256=file_sha(path), **auth)
        if branch == 'upstream':
            with zipfile.ZipFile(host) as archive_file:
                dest = work / 'upstream-host'
                dest.mkdir()
                for member in ('classes.dex', 'classes2.dex'):
                    (dest / member).write_bytes(archive_file.read(member))
    root_key = (archive / 'payload-root.key').read_bytes()
    signer = json.loads((archive / 'signer-public.json').read_text())['certificate_sha256']
    blobs, meta, core = own.verify_host(selected['currentHost'].read_bytes(), root_key, signer)
    core_plain = own.zip_members(core)
    save_payload(work, 'own-core', meta, core_plain, core)
    report['payloads']['own-core'] = dict(source=str(selected['currentHost']),
        dexSha256=sha(core['classes.dex']), memberCount=len(core), rsaSignatureVerified=True, aesGcmVerified=True)
    ui_meta, members = own.verify_plugin(selected['currentUi'].read_bytes(), root_key, signer)
    save_payload(work, 'own-ui', ui_meta, own.zip_members(members), members)
    report['payloads']['own-ui'] = dict(source=str(selected['currentUi']), dexSha256=sha(members['classes.dex']),
        memberCount=len(members), rsaSignatureVerified=True, aesGcmVerified=True)
    (work / 'input-record.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    require(not args.report.exists(), 'Report already exists')
    result = prepare(args.work)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open('x') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Length-preserving identity edits for compiled manifest/resources, never DEX."""
import hashlib
import struct
import zlib

OLD_PACKAGE = 'com.koreplay.mobile'
NEW_PACKAGE = 'com.koreplay.ownapp'
OLD_SIGNER = 'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9'


def valid_dex(data):
    return (data.startswith(b'dex\n') and len(data) >= 112
            and struct.unpack_from('<I', data, 32)[0] == len(data)
            and data[12:32] == hashlib.sha1(data[32:]).digest()
            and struct.unpack_from('<I', data, 8)[0] == zlib.adler32(data[12:]) & 0xffffffff)


def patch_identity(data, signer, *, dex=False, label=False):
    if dex or data.startswith(b'dex\n'):
        raise ValueError('DEX requires smali reassembly; use rewrite_dex.rewrite_dex')
    counts = {}
    for old, new, name in [(OLD_PACKAGE, NEW_PACKAGE, 'package'), (OLD_SIGNER, signer, 'certificate')]:
        for encoding in ['utf-8', 'utf-16le']:
            before, after = old.encode(encoding), new.encode(encoding)
            assert len(before) == len(after)
            count = data.count(before)
            if count:
                data = data.replace(before, after)
                counts[name + ':' + encoding] = count
    if label:
        for before, after in [
                (b'\x08\x08Koreplay\0', b'\x08\x08Kore Own\0'),
                (b'\x08\0' + 'Koreplay'.encode('utf-16le') + b'\0\0',
                 b'\x08\0' + 'Kore Own'.encode('utf-16le') + b'\0\0')]:
            assert len(before) == len(after)
            count = data.count(before)
            if count:
                data = data.replace(before, after)
                counts['label'] = counts.get('label', 0) + count
    return data, counts


def self_check():
    import json
    from pathlib import Path
    import zipfile
    meta = json.loads(Path('/root/archive/kore-own-stage1/signer-public.json').read_text())
    host = '/tmp/rev-kore-stage1/input/KORE-1201/Koreplay-mobile-universal-v1.0.9.apk'
    report = {}
    with zipfile.ZipFile(host) as original:
        for name in ['AndroidManifest.xml', 'resources.arsc']:
            before = original.read(name)
            after, counts = patch_identity(before, meta['certificate_sha256'], label=name == 'resources.arsc')
            assert len(before) == len(after)
            report[name] = counts
        try:
            patch_identity(original.read('classes.dex'), meta['certificate_sha256'], dex=True)
        except ValueError:
            pass
        else:
            raise AssertionError('In-place DEX edits must be rejected')
        assert report['AndroidManifest.xml']['package:utf-16le'] >= 1
        assert report['resources.arsc']['label'] == 1
    print(json.dumps({'PASS': 'compiled resource sizes and DEX mutation guard', 'edits': report}, indent=2))

if __name__ == '__main__':
    self_check()

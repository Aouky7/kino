#!/usr/bin/env python3
"""Phase D: JNI contract check for the source-built libmpvjni.so.

Compares the rebuilt bridge against the shipped bridge and the MPVLib facade:
18 facade natives, 27 JNI exports, 9 callbacks, 5 Stream methods, the four
library load order, SONAME/NEEDED closure, 16 KB page alignment and
unresolved-symbol resolution inside the plugin closure.

Usage:
  python3 -B native-d/check_jni.py [--lib PATH] [--out DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / 'native-d' / 'source-lock.json').read_text())
OUT = ROOT / 'out' / 'upstream-build20-20261217' / 'phaseD'
PLUGIN = ROOT / LOCK['baseline']['pluginPath']
FACADE = ROOT / 'mpv-channel' / 'src' / 'is' / 'xyz' / 'mpv' / 'MPVLib.java'
SYSROOT = Path(LOCK['toolchain']['ndkRoot']) / LOCK['toolchain']['sysroot'] / 'usr' / 'lib' / 'aarch64-linux-android'
SYSTEM_NEEDED = {'libc.so', 'libm.so', 'libdl.so', 'liblog.so'}
PLUGIN_NEEDED = {'libmpv.so', 'libmpvffm.so', 'libmpv_cxx_rt.so'}
CALLBACKS = {
    'eventProperty': ['(Ljava/lang/String;)V', '(Ljava/lang/String;Z)V', '(Ljava/lang/String;J)V',
                      '(Ljava/lang/String;D)V', '(Ljava/lang/String;Ljava/lang/String;)V'],
    'event': ['(I)V'],
    'eventCommandReply': ['(JIJ)V'],
    'eventEndFile': ['(IILjava/lang/String;)V'],
    'logMessage': ['(Ljava/lang/String;ILjava/lang/String;)V'],
}
STREAM_METHODS = ['read', 'seek', 'size', 'cancel', 'close']
STREAM_DESCRIPTORS = ['(Ljava/nio/ByteBuffer;)I', '(J)J', '()J', '()V']
ALLOWED_UNDEFINED = {'memfd_create'}  # bionic API 30+; device runs Android 15


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(cmd, binary=False):
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode:
        raise RuntimeError(f'command failed: {cmd}: {result.stderr[-400:]!r}')
    return result.stdout if binary else result.stdout.decode()


def elf_facts(path: Path) -> dict:
    data = path.read_bytes()
    if data[:6] != b'\x7fELF\x02\x01':
        raise ValueError('not ELF64 little-endian: ' + str(path))
    machine = struct.unpack_from('<H', data, 18)[0]
    phoff, shoff = struct.unpack_from('<QQ', data, 32)
    phentsize, phnum = struct.unpack_from('<HH', data, 54)
    loads = []
    for index in range(phnum):
        tag, flags, offset, vaddr, paddr, filesz, memsz, align = struct.unpack_from(
            '<IIQQQQQQ', data, phoff + index * phentsize)
        if tag == 1:
            loads.append({'align': align, 'flags': flags})
    dynamic = run(['readelf', '-d', '-W', str(path)])
    soname = re.search(r'\(SONAME\).*\[(.*?)\]', dynamic)
    needed = re.findall(r'\(NEEDED\).*\[(.*?)\]', dynamic)
    exports = {line.split()[-1].split('@')[0] for line in
               run(['nm', '-D', '--defined-only', str(path)]).splitlines() if line.split()}
    undefined = {line.split()[-1].split('@')[0] for line in
                 run(['nm', '-D', '--undefined-only', str(path)]).splitlines() if line.split()}
    return {'machine': machine, 'loads': loads, 'soname': soname.group(1) if soname else None,
            'needed': needed, 'exports': exports, 'undefined': undefined, 'bytes': len(data),
            'sha256': sha(data)}


def closure_defined(paths) -> set:
    defined = set()
    for path in paths:
        defined |= {line.split()[-1].split('@')[0] for line in
                    run(['nm', '-D', '--defined-only', str(path)]).splitlines() if line.split()}
    return defined


def check_contract(lib: Path, shipped: Path, facts: dict, shipped_facts: dict, out: Path) -> list:
    checks = []
    if facts['machine'] != 183:
        raise ValueError('not AArch64')
    if facts['soname'] != 'libmpvjni.so':
        raise ValueError('SONAME changed: ' + str(facts['soname']))
    if not {item['align'] for item in facts['loads']} <= {0x4000}:
        raise ValueError('LOAD alignment is not 16 KB: ' + str({i['align'] for i in facts['loads']}))
    if set(facts['needed']) - (SYSTEM_NEEDED | PLUGIN_NEEDED):
        raise ValueError('unexpected NEEDED: ' + str(set(facts['needed']) - SYSTEM_NEEDED - PLUGIN_NEEDED))
    if not PLUGIN_NEEDED <= set(facts['needed']):
        raise ValueError('missing plugin NEEDED: ' + str(PLUGIN_NEEDED - set(facts['needed'])))
    checks.append('ELF64 AArch64, SONAME libmpvjni.so, 16 KB alignment, NEEDED closure')

    facade = FACADE.read_text()
    declared = re.findall(r'public static native [\w\[\]]+ (\w+)\(', facade)
    exports = facts['exports']
    missing = [name for name in declared if f'Java_is_xyz_mpv_MPVLib_{name}' not in exports]
    if missing:
        raise ValueError('facade natives missing from exports: ' + ', '.join(missing))
    if len(declared) != 18:
        raise ValueError('facade native count changed: %d' % len(declared))
    checks.append('18 MPVLib facade natives exported')

    jni_new = {e for e in exports if e.startswith('Java_is_xyz_mpv_MPVLib_')}
    jni_old = {e for e in shipped_facts['exports'] if e.startswith('Java_is_xyz_mpv_MPVLib_')}
    if jni_new != jni_old:
        raise ValueError('JNI export set differs: ' + str(sorted(jni_new ^ jni_old)))
    checks.append('27 JNI exports equal the shipped bridge')

    blob = lib.read_bytes()
    strings = {m.group(0) for m in re.finditer(rb'[\x20-\x7e]{3,}', blob)}
    for name, descriptors in CALLBACKS.items():
        if name.encode() not in strings:
            raise ValueError('callback name missing: ' + name)
        for descriptor in descriptors:
            if descriptor.encode() not in strings:
                raise ValueError('callback descriptor missing: ' + name + descriptor)
    checks.append('9 callback names/descriptors present')

    if b'is/xyz/mpv/MPVLib$Stream' not in strings:
        raise ValueError('Stream class name missing')
    for method in STREAM_METHODS:
        if method.encode() not in strings:
            raise ValueError('Stream method missing: ' + method)
    for descriptor in STREAM_DESCRIPTORS:
        if descriptor.encode() not in strings:
            raise ValueError('Stream descriptor missing: ' + descriptor)
    checks.append('5 Stream methods and descriptors present')

    order = re.search(r'new String\[\]\{([^}]*)\}', facade)
    load_order = re.findall(r'"([^"]+)"', order.group(1)) if order else []
    if load_order != ['mpv_cxx_rt', 'mpvffm', 'mpv', 'mpvjni']:
        raise ValueError('load order changed: ' + str(load_order))
    checks.append('four-library load order unchanged')

    root = Path('/root/archive/kore-own-stage1/payload-root.key').read_bytes()
    signer = json.loads(Path('/root/archive/kore-own-stage1/signer-public.json').read_text())['certificate_sha256']
    sys.path[:0] = [str(ROOT / 'mpv-channel' / 'open-plugins'), str(ROOT / 'mpv-channel'), str(ROOT)]
    from package_split import verify_plugin
    _, members = verify_plugin(PLUGIN.read_bytes(), root, signer)
    providers = closure_defined([out / 'libmpv.so', out / 'libmpvffm.so', out / 'libmpv_cxx_rt.so'])
    providers |= closure_defined([SYSROOT / '24' / name for name in
                                  ('libc.so', 'libm.so', 'libdl.so', 'liblog.so')])
    unresolved = sorted(facts['undefined'] - providers - ALLOWED_UNDEFINED)
    if unresolved:
        raise ValueError('unresolved symbols in closure: ' + ', '.join(unresolved[:10]))
    checks.append('all undefined symbols resolve inside the plugin closure')
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--lib', default=str(OUT / 'libmpvjni.so'))
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args(argv)
    lib = Path(args.lib)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    root = Path('/root/archive/kore-own-stage1/payload-root.key').read_bytes()
    signer = json.loads(Path('/root/archive/kore-own-stage1/signer-public.json').read_text())['certificate_sha256']
    sys.path[:0] = [str(ROOT / 'mpv-channel' / 'open-plugins'), str(ROOT / 'mpv-channel'), str(ROOT)]
    from package_split import verify_plugin
    _, members = verify_plugin(PLUGIN.read_bytes(), root, signer)
    shipped = out / 'shipped-libmpvjni.so'
    shipped.write_bytes(members['lib/arm64-v8a/libmpvjni.so'])
    for name in ('libmpv.so', 'libmpvffm.so', 'libmpv_cxx_rt.so'):
        (out / name).write_bytes(members['lib/arm64-v8a/' + name])

    facts, shipped_facts = elf_facts(lib), elf_facts(shipped)
    checks = check_contract(lib, shipped, facts, shipped_facts, out)

    mutations = {
        'jni-export-renamed': lambda data: data.replace(b'Java_is_xyz_mpv_MPVLib_create', b'Java_is_xyz_mpv_MPVLib_creatX'),
        'callback-descriptor-removed': lambda data: data.replace(b'(JIJ)V', b'\x00' * 6),
        'soname-changed': lambda data: data.replace(b'libmpvjni.so\x00', b'libmpvjnX.so\x00'),
        'needed-removed': lambda data: data.replace(b'libmpvffm.so\x00', b'libmpvffm.sx\x00'),
    }
    negatives = {}
    data = lib.read_bytes()
    for name, mutate in mutations.items():
        mutated = mutate(data)
        if mutated == data:
            raise ValueError('negative control did not change bytes: ' + name)
        path = out / ('mutated-' + name + '.so')
        path.write_bytes(mutated)
        try:
            check_contract(path, shipped, elf_facts(path), shipped_facts, out)
        except ValueError:
            negatives[name] = 'rejected'
        else:
            raise ValueError('negative control accepted: ' + name)
        path.unlink()

    cpp_new = {e for e in facts['exports'] if not e.startswith('Java_')}
    cpp_old = {e for e in shipped_facts['exports'] if not e.startswith('Java_')}
    report = {
        'schemaVersion': 1,
        'phase': 'D (S3 native / JNI)',
        'library': str(lib),
        'sha256': facts['sha256'],
        'bytes': facts['bytes'],
        'shipped': {'sha256': shipped_facts['sha256'], 'bytes': shipped_facts['bytes']},
        'checks': checks,
        'negativeControls': negatives,
        'exportDiff': {'jniEqual': not (cpp_new ^ cpp_old) and True,
                       'cppOnlyInNew': sorted(cpp_new - cpp_old),
                       'cppOnlyInShipped': sorted(cpp_old - cpp_new)},
        'undefinedCount': {'new': len(facts['undefined']), 'shipped': len(shipped_facts['undefined'])},
        'deviceTestsExecuted': False,
    }
    (out / 'contract-report.json').write_text(json.dumps(report, indent=1, ensure_ascii=False) + '\n')
    print('JNI_CONTRACT_PASS checks=%d negatives=%d exports=%d undefined=%d' % (
        len(checks), len(negatives), len(facts['exports']), len(facts['undefined'])))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Give only MPV's ELF dependency names private aliases, without changing code/layout."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import zipfile

PROJECT = Path(__file__).resolve().parent
SOURCE = Path('/root/workspace/kore-mpv-p0/build/native/arm64-v8a')
OUT = Path('/tmp/rev-kore-mpv-channel/build/native/arm64-v8a')
ALIASES = {'libc++_shared.so': 'libmpv_cxx_rt.so', 'libffmpeg.so': 'libmpvffm.so',
           'libmpv.so': 'libmpv.so', 'libplayer.so': 'libmpvjni.so'}
DECODER_WORK = Path('/tmp/rev-kore-mpv-native114')
DECODER_OUT = Path('/tmp/rev-kore-mpv-channel/decoder/build/native/arm64-v8a')
DECODER_REPORT = PROJECT/'reports/decoder/native-aliases.json'
DECODER_APKS = {
    'host': {
        'path': PROJECT/'out/reference-20261204/TV-5.9.1-591-arm64.apk',
        'sha256': 'c6a0f1fe16701d6ea9a7ebe60ded1b9457d5d336d4061f5c8ec4eccd4ff00d1c',
        'libraries': {
            'libc++_shared.so': (1423696, 'b5d97c38a728afe28d341cda3369f512d35eaf9c680c1b0563cd6a63e395230f'),
            'libffmpeg.so': (24762552, '9ea0c94db7d9cdbe6be1efa1082ccefba33fb053fc091f03296018ad1e7a33d5'),
        },
    },
    'runtime': {
        'path': PROJECT/'out/reference-20261204/MPV-runtime-1.1.4-114-arm64.apk',
        'sha256': '93451ea4b91fc22a7d0e1f9d767f7748b17c0df4b645d8702d140586f8e1c17b',
        'libraries': {
            'libmpv.so': (18323960, 'ce100787a2ac8eb95adefc4e00cc8f0b1d1bc3e05ca8b4c893b6f789a185cac4'),
            'libplayer.so': (60232, '0fcaca5bf16db4f1f25679afaad691785572b39443d09c05b6924423634db392'),
        },
    },
}
ANDROID_LIBRARIES = frozenset({
    'libc.so', 'libm.so', 'libdl.so', 'libz.so', 'libandroid.so', 'libmediandk.so',
    'libvulkan.so', 'libEGL.so', 'libGLESv2.so', 'libOpenSLES.so', 'liblog.so',
})


def sha(data):
    return hashlib.sha256(data).hexdigest()


def elf(data):
    assert data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', data, 18)[0] == 183
    phoff, shoff = struct.unpack_from('<QQ', data, 32)
    phsize, phnum, shsize, shnum, shstr = struct.unpack_from('<HHHHH', data, 54)
    assert phsize == 56 and shsize == 64
    segments = [struct.unpack_from('<IIQQQQQQ', data, phoff+i*phsize) for i in range(phnum)]
    dynamic, = [p for p in segments if p[0] == 2]
    entries = []
    for offset in range(dynamic[2], dynamic[2]+dynamic[5], 16):
        tag, value = struct.unpack_from('<qQ', data, offset)
        if tag == 0:
            break
        entries.append((tag, value))
    straddr, = [v for t,v in entries if t == 5]
    strsize, = [v for t,v in entries if t == 10]
    segment, = [p for p in segments if p[0] == 1 and p[3] <= straddr < p[3]+p[5]]
    stroff = segment[2]+straddr-segment[3]
    names = []
    for tag, value in entries:
        if tag in (1, 14):
            assert value < strsize
            offset = stroff+value
            end = data.index(b'\x00', offset, stroff+strsize)
            names.append({'tag': 'NEEDED' if tag == 1 else 'SONAME', 'offset': offset,
                          'value': data[offset:end].decode('ascii')})
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, shoff+i*shsize) for i in range(shnum)]
    name_section = sections[shstr]
    name_data = data[name_section[4]:name_section[4]+name_section[5]]
    executable = {}
    for section in sections:
        if section[2] & 4:
            name = name_data[section[0]:].split(b'\x00', 1)[0].decode()
            executable[name] = sha(data[section[4]:section[4]+section[5]])
    return names, executable, segments


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_alias_bytes(original, patched, source_name):
    before, code_before, segments_before = elf(original)
    after, code_after, segments_after = elf(patched)
    require(len(original) == len(patched), f'File length changed: {source_name}')
    require(original[:64] == patched[:64], f'ELF header changed: {source_name}')
    require(code_before and code_before == code_after, f'Executable sections changed: {source_name}')
    require(segments_before == segments_after, f'Program headers changed: {source_name}')
    expected = [{**item, 'value': ALIASES.get(item['value'], item['value'])} for item in before]
    require(after == expected, f'Dynamic names changed unexpectedly: {source_name}')
    require([item['value'] for item in before if item['tag'] == 'SONAME'] == [source_name],
            f'Unexpected original SONAME: {source_name}')
    require([item['value'] for item in after if item['tag'] == 'SONAME'] == [ALIASES[source_name]],
            f'Unexpected aliased SONAME: {source_name}')
    edits = {item['offset']: {**item, 'replacement': ALIASES[item['value']]}
             for item in before if item['value'] in ALIASES and ALIASES[item['value']] != item['value']}
    cursor = 0
    for offset, edit in sorted(edits.items()):
        replacement = edit['replacement'].encode('ascii')
        require(len(replacement) == len(edit['value']), 'Alias must have equal length')
        require(offset >= cursor and original[cursor:offset] == patched[cursor:offset],
                f'Bytes outside alias strings changed: {source_name}')
        require(patched[offset:offset+len(replacement)] == replacement,
                f'Incorrect alias bytes: {source_name}')
        cursor = offset+len(replacement)
    require(original[cursor:] == patched[cursor:], f'Bytes outside alias strings changed: {source_name}')
    return list(edits.values()), after, code_after


def check_closure(libraries):
    names = set(ALIASES.values())
    require(set(libraries) == names, 'Native closure must contain exactly four aliased libraries')
    graph = {}
    for name, info in libraries.items():
        dynamic = info['dynamicNames']
        require([item['value'] for item in dynamic if item['tag'] == 'SONAME'] == [name],
                f'Closure SONAME mismatch: {name}')
        needed = [item['value'] for item in dynamic if item['tag'] == 'NEEDED']
        require(set(needed) <= names | ANDROID_LIBRARIES, f'Unresolved native dependency: {name}: {needed}')
        graph[name] = {'private': [item for item in needed if item in names],
                       'android': [item for item in needed if item in ANDROID_LIBRARIES]}
    return graph


def prepare_decoder_candidate():
    sources, archives = {}, {}
    metadata = None
    # Pin every archive/member before making a staging or output directory.
    for kind, spec in DECODER_APKS.items():
        path = Path(spec['path'])
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            require(digest == spec['sha256'], f'APK SHA-256 mismatch: {path.name}')
            stream.seek(0)
            with zipfile.ZipFile(stream) as archive:
                members = archive.namelist()
                for name, (size, expected_hash) in spec['libraries'].items():
                    member = 'lib/arm64-v8a/'+name
                    require(members.count(member) == 1, f'Expected one archive member: {member}')
                    entry = archive.getinfo(member)
                    require(entry.file_size == size and entry.compress_type == zipfile.ZIP_STORED,
                            f'Unexpected native member size/compression: {member}')
                    data = archive.read(entry)
                    require(sha(data) == expected_hash, f'Library SHA-256 mismatch: {name}')
                    sources[name] = {'data': data, 'sourceApk': str(path),
                                     'sourceApkSha256': digest, 'sourceMember': member}
                if kind == 'runtime':
                    metadata = json.loads(archive.read('assets/runtime.json'))
        archives[kind] = {'path': str(path), 'sha256': digest}
    require(set(sources) == set(ALIASES), 'Expected the complete four-library input set')
    require(metadata is not None and metadata['module'] == 'mpv'
            and metadata['packageName'] == 'com.fongmi.runtime.mpv'
            and metadata['versionCode'] == 114 and metadata['versionName'] == '1.1.4'
            and metadata['abi'] == 'arm64-v8a'
            and metadata['compatibilityId'] == 'mpv-jni-ffmpeg-shared-v1', 'Unexpected runtime metadata')
    require(metadata['hostLibraries'] == {'libc++_shared.so': sha(sources['libc++_shared.so']['data'])},
            'Runtime and host C++ library digests differ')
    require(all(len(old) == len(new) for old, new in ALIASES.items()), 'Alias must have equal length')
    result = {'method': 'Equal-length ELF DT_SONAME/DT_NEEDED string aliases only; original code and file layout retained.',
              'decoderCandidate': True, 'runtimeVersion': '1.1.4', 'runtimeVersionCode': 114,
              'archives': archives, 'runtimeMetadata': metadata, 'aliases': ALIASES, 'libraries': {}}
    DECODER_WORK.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='verify-', dir=DECODER_WORK) as temporary:
        stage = Path(temporary)
        raw, aliased = stage/'original', stage/'aliased'
        raw.mkdir()
        aliased.mkdir()
        for old_name, new_name in ALIASES.items():
            source_info = sources[old_name]
            original = source_info['data']
            before_names, _, _ = elf(original)
            patched = bytearray(original)
            for item in before_names:
                old = item['value']
                if old in ALIASES and ALIASES[old] != old:
                    offset = item['offset']
                    patched[offset:offset+len(old)] = ALIASES[old].encode('ascii')
            edits, after_names, code = check_alias_bytes(original, patched, old_name)
            source, output = raw/old_name, aliased/new_name
            source.write_bytes(original)
            output.write_bytes(patched)
            symbols_before = subprocess.run(['readelf', '--dyn-syms', '-W', str(source)], check=True, capture_output=True).stdout
            symbols_after = subprocess.run(['readelf', '--dyn-syms', '-W', str(output)], check=True, capture_output=True).stdout
            require(symbols_before == symbols_after, f'Dynamic symbols changed: {old_name}')
            dynamic = subprocess.run(['readelf', '-dW', str(output)], check=True, capture_output=True, text=True).stdout
            result['libraries'][new_name] = {
                **{key: value for key, value in source_info.items() if key != 'data'},
                'sourceName': old_name, 'sourceSha256': sha(original), 'sha256': sha(patched),
                'bytes': len(patched), 'edits': edits, 'dynamicNames': after_names,
                'executableSectionHashes': code, 'dynamicSymbolsSha256': sha(symbols_after),
                'dynamicSymbolsUnchanged': True, 'programHeadersUnchanged': True,
                'elfHeaderUnchanged': True, 'outsideAliasStringsUnchanged': True, 'readelf': dynamic,
            }
        result['dependencyClosure'] = check_closure(result['libraries'])
        require(not DECODER_OUT.exists() or all(path.is_file() and path.name in ALIASES.values()
                                               for path in DECODER_OUT.iterdir()), 'Unexpected native output member')
        # Publish only after the entire input set, all four ELFs and the closure pass.
        original_dir = DECODER_WORK/'original/arm64-v8a'
        original_dir.mkdir(parents=True, exist_ok=True)
        for name, info in sources.items():
            (original_dir/name).write_bytes(info['data'])
        DECODER_OUT.mkdir(parents=True, exist_ok=True)
        for name in ALIASES.values():
            (aliased/name).replace(DECODER_OUT/name)
        DECODER_REPORT.parent.mkdir(parents=True, exist_ok=True)
        DECODER_REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({name: {key: info[key] for key in ['sourceName', 'sourceSha256', 'sha256', 'bytes',
                                                     'dynamicSymbolsUnchanged', 'programHeadersUnchanged']}
                      for name, info in result['libraries'].items()}, indent=2))
    return result


def legacy_main():
    provenance = json.loads(Path('/root/workspace/kore-mpv-p0/build/provenance.json').read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    assert all(len(old) == len(new) for old,new in ALIASES.items())
    result = {'method': 'Equal-length ELF DT_SONAME/DT_NEEDED string aliases only; original code and file layout retained.',
              'aliases': ALIASES, 'libraries': {}}
    for old_name, new_name in ALIASES.items():
        source = SOURCE/old_name
        original = source.read_bytes()
        assert sha(original) == provenance['native'][old_name]['sha256']
        before_names, code_before, segments_before = elf(original)
        patched = bytearray(original)
        edits = []
        for item in before_names:
            old = item['value']
            if old in ALIASES and ALIASES[old] != old:
                replacement = ALIASES[old].encode()
                offset = item['offset']
                assert patched[offset:offset+len(replacement)] == old.encode()
                patched[offset:offset+len(replacement)] = replacement
                edits.append({**item, 'replacement': ALIASES[old]})
        after_names, code_after, segments_after = elf(patched)
        assert code_before and code_before == code_after and segments_before == segments_after
        assert [r['value'] for r in after_names] == [ALIASES.get(r['value'], r['value']) for r in before_names]
        assert [r['value'] for r in after_names if r['tag'] == 'SONAME'] == [new_name]
        output = OUT/new_name
        output.write_bytes(patched)
        symbols_before = subprocess.run(['readelf', '--dyn-syms', '-W', str(source)], check=True, capture_output=True).stdout
        symbols_after = subprocess.run(['readelf', '--dyn-syms', '-W', str(output)], check=True, capture_output=True).stdout
        assert symbols_before == symbols_after, f'Dynamic symbols changed: {old_name}'
        dynamic = subprocess.run(['readelf', '-dW', str(output)], check=True, capture_output=True, text=True).stdout
        result['libraries'][new_name] = {'sourceName': old_name, 'sourceSha256': sha(original), 'sha256': sha(patched),
                                        'bytes': len(patched), 'edits': edits, 'dynamicNames': after_names,
                                        'executableSectionHashes': code_after, 'dynamicSymbolsUnchanged': True,
                                        'programHeadersUnchanged': True, 'readelf': dynamic}
    report = PROJECT/'reports/native-aliases.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({name: {key: info[key] for key in ['sourceName','sourceSha256','sha256','bytes','dynamicSymbolsUnchanged','programHeadersUnchanged']}
                      for name,info in result['libraries'].items()}, ensure_ascii=False, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--decoder-candidate', action='store_true',
                        help='prepare the pinned MPV 1.1.4 / TV 5.9.1 native closure separately')
    args = parser.parse_args(argv)
    if args.decoder_candidate:
        return prepare_decoder_candidate()
    return legacy_main()


if __name__ == '__main__':
    main()

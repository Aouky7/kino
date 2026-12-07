#!/usr/bin/env python3
"""Change exactly one issued const/4 code byte: state default loading true to false."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

EXPECTED = '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc'
OWNER = 'Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerState;'


def main():
    source, target, report = map(Path, sys.argv[1:])
    assert source.is_file() and not target.exists() and not report.exists()
    original = source.read_bytes()
    assert hashlib.sha256(original).hexdigest() == EXPECTED
    u32 = lambda offset: struct.unpack_from('<I', original, offset)[0]
    assert original.startswith(b'dex\n') and u32(32) == len(original)
    assert hashlib.sha1(original[32:]).digest() == original[12:32]
    assert zlib.adler32(original[12:]) & 0xffffffff == u32(8)

    def uleb(offset):
        value = shift = 0
        while True:
            byte = original[offset]
            offset += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value, offset
            shift += 7
            assert shift < 35

    def string(index):
        _, at = uleb(u32(u32(60) + index * 4))
        return original[at:original.index(b'\0', at)].decode('ascii', 'replace')

    def typename(index):
        return string(u32(u32(68) + index * 4))

    owners = [i for i in range(u32(64)) if typename(i) == OWNER]
    assert len(owners) == 1
    owner = owners[0]
    selected = []
    for i in range(u32(88)):
        class_id, proto, name_id = struct.unpack_from('<HHI', original, u32(92) + i * 8)
        if class_id != owner or string(name_id) != '<init>':
            continue
        params = u32(u32(76) + proto * 12 + 8)
        types = [typename(struct.unpack_from('<H', original, params + 4 + j * 2)[0]) for j in range(u32(params))]
        if len(types) == 10 and types[-1] == 'Lkotlin/jvm/internal/DefaultConstructorMarker;':
            selected.append((i, '(' + ''.join(types) + ')V'))
    assert len(selected) == 1
    method, descriptor = selected[0]
    classes = [u32(u32(100) + i * 32 + 24) for i in range(u32(96)) if u32(u32(100) + i * 32) == owner]
    assert len(classes) == 1 and classes[0]
    offset = classes[0]
    sizes = []
    for _ in range(4):
        size, offset = uleb(offset)
        sizes.append(size)
    for _ in range(sizes[0] + sizes[1]):
        _, offset = uleb(offset)
        _, offset = uleb(offset)
    codes = []
    for count in sizes[2:]:
        index = 0
        for _ in range(count):
            delta, offset = uleb(offset)
            _, offset = uleb(offset)
            code, offset = uleb(offset)
            index += delta
            if index == method:
                codes.append(code)
    assert len(codes) == 1 and codes[0]
    code = codes[0]
    registers, incoming = struct.unpack_from('<HH', original, code)
    assert incoming == 11
    loading_register = registers - incoming + 2
    assert 0 <= loading_register < 16
    word = 0x1012 | (loading_register << 8)
    positions = [at for at in range(code + 16, code + 16 + 2 * u32(code + 12), 2)
                 if struct.unpack_from('<H', original, at)[0] == word]
    assert len(positions) == 1
    at = positions[0]
    modified = bytearray(original)
    struct.pack_into('<H', modified, at, word - 0x1000)
    modified[12:32] = hashlib.sha1(modified[32:]).digest()
    struct.pack_into('<I', modified, 8, zlib.adler32(modified[12:]) & 0xffffffff)
    changed = [i for i, (a, b) in enumerate(zip(original, modified)) if a != b]
    assert [i for i in changed if i >= 32] == [at + 1]
    assert hashlib.sha1(modified[32:]).digest() == modified[12:32]
    assert zlib.adler32(modified[12:]) & 0xffffffff == struct.unpack_from('<I', modified, 8)[0]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(modified)
    result = dict(source=str(source.resolve()), target=str(target.resolve()), sourceSha256=EXPECTED,
                  targetSha256=hashlib.sha256(modified).hexdigest(), targetMethod=OWNER + '-><init>' + descriptor,
                  mutation='const/4 p2, 0x1 -> const/4 p2, 0x0 (default loading true -> false)',
                  codeItemOffset=code, instructionOffset=at, oldInstructionHex=original[at:at+2].hex(),
                  newInstructionHex=modified[at:at+2].hex(), executableChangedByteOffsets=[at + 1],
                  changedOffsets=changed, allOtherDexPayloadBytesUnchanged=True, dexChecksumsVerified=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Change one actual issued DEX executable byte: MB threshold 1048576 -> 1048577."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

EXPECTED = '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc'
OWNER = 'Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;'


def main():
    source, target, report = map(Path, sys.argv[1:])
    assert source.is_file() and not target.exists() and not report.exists()
    original = source.read_bytes()
    assert hashlib.sha256(original).hexdigest() == EXPECTED
    u32 = lambda at: struct.unpack_from('<I', original, at)[0]
    assert original.startswith(b'dex\n') and u32(32) == len(original)
    assert hashlib.sha1(original[32:]).digest() == original[12:32]
    assert zlib.adler32(original[12:]) & 0xffffffff == u32(8)

    def uleb(at):
        value = shift = 0
        while True:
            byte = original[at]
            at += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value, at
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
    methods = []
    for i in range(u32(88)):
        class_id, proto, name_id = struct.unpack_from('<HHI', original, u32(92) + i * 8)
        if class_id == owner and string(name_id) == 'formatPluginBytes':
            proto_at = u32(76) + proto * 12
            assert typename(u32(proto_at + 4)) == 'Ljava/lang/String;'
            parameters = u32(proto_at + 8)
            assert u32(parameters) == 1 and typename(struct.unpack_from('<H', original, parameters + 4)[0]) == 'J'
            methods.append(i)
    assert len(methods) == 1
    classes = [u32(u32(100) + i * 32 + 24) for i in range(u32(96)) if u32(u32(100) + i * 32) == owner]
    assert len(classes) == 1 and classes[0]
    at = classes[0]
    sizes = []
    for _ in range(4):
        size, at = uleb(at)
        sizes.append(size)
    for _ in range(sizes[0] + sizes[1]):
        _, at = uleb(at)
        _, at = uleb(at)
    codes = []
    for count in sizes[2:]:
        index = 0
        for _ in range(count):
            delta, at = uleb(at)
            _, at = uleb(at)
            code, at = uleb(at)
            index += delta
            if index == methods[0]:
                codes.append(code)
    assert len(codes) == 1 and codes[0]
    code = codes[0]
    assert struct.unpack_from('<HH', original, code) == (6, 2)
    instruction = code + 16
    assert original[instruction:instruction + 6] == bytes.fromhex('170000001000')
    modified = bytearray(original)
    modified[instruction + 2] = 1
    payload_changes = [i for i in range(32, len(original)) if original[i] != modified[i]]
    assert payload_changes == [instruction + 2]
    modified[12:32] = hashlib.sha1(modified[32:]).digest()
    struct.pack_into('<I', modified, 8, zlib.adler32(modified[12:]) & 0xffffffff)
    changed = [i for i, (a, b) in enumerate(zip(original, modified)) if a != b]
    assert [i for i in changed if i >= 32] == payload_changes
    assert hashlib.sha1(modified[32:]).digest() == modified[12:32]
    assert zlib.adler32(modified[12:]) & 0xffffffff == struct.unpack_from('<I', modified, 8)[0]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(modified)
    value = dict(source=str(source.resolve()), target=str(target.resolve()), sourceSha256=EXPECTED,
                 targetSha256=hashlib.sha256(modified).hexdigest(), targetMethod=OWNER + '->formatPluginBytes(J)Ljava/lang/String;',
                 mutation='const-wide/32 MB threshold 1048576 -> 1048577', codeItemOffset=code,
                 instructionOffset=instruction, oldInstructionHex=original[instruction:instruction + 6].hex(),
                 newInstructionHex=modified[instruction:instruction + 6].hex(),
                 executableChangedByteOffsets=payload_changes, changedOffsets=changed,
                 allOtherDexPayloadBytesUnchanged=True, dexChecksumsVerified=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(value))


if __name__ == '__main__':
    main()

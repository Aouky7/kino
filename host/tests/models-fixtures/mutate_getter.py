#!/usr/bin/env python3
"""One actual DEX payload byte: PluginSpec.getId reads description instead of id."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

EXPECTED = '9acf693b318dce9a5f499a38c3d969b02351fa7ff1db306d297d6484bc9ddbbc'
OWNER = 'Lcom/github/tvbox/osc/mobile/plugins/manager/PluginSpec;'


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
            byte = original[at]; at += 1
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
    fields = {}
    for i in range(u32(80)):
        class_id, field_type, name_id = struct.unpack_from('<HHI', original, u32(84) + i * 8)
        if class_id == owner and typename(field_type) == 'Ljava/lang/String;':
            fields[string(name_id)] = i
    assert set(fields) == {'id', 'description'}
    methods = []
    for i in range(u32(88)):
        class_id, proto, name_id = struct.unpack_from('<HHI', original, u32(92) + i * 8)
        if class_id == owner and string(name_id) == 'getId':
            assert u32(u32(76) + proto * 12 + 8) == 0
            assert typename(u32(u32(76) + proto * 12 + 4)) == 'Ljava/lang/String;'
            methods.append(i)
    assert len(methods) == 1
    classes = [u32(u32(100) + i * 32 + 24) for i in range(u32(96)) if u32(u32(100) + i * 32) == owner]
    assert len(classes) == 1 and classes[0]
    at = classes[0]; sizes = []
    for _ in range(4):
        size, at = uleb(at); sizes.append(size)
    for _ in range(sizes[0] + sizes[1]):
        _, at = uleb(at); _, at = uleb(at)
    codes = []
    for count in sizes[2:]:
        index = 0
        for _ in range(count):
            delta, at = uleb(at); _, at = uleb(at); code, at = uleb(at)
            index += delta
            if index == methods[0]:
                codes.append(code)
    assert len(codes) == 1 and codes[0]
    code = codes[0]
    assert struct.unpack_from('<HH', original, code) == (1, 1)
    assert u32(code + 12) == 3
    instruction = code + 16
    assert original[instruction:instruction+2] == bytes([0x54, 0])
    assert struct.unpack_from('<H', original, instruction+2)[0] == fields['id']
    assert original[instruction+4:instruction+6] == bytes([0x11, 0])
    modified = bytearray(original)
    struct.pack_into('<H', modified, instruction+2, fields['description'])
    payload_changes = [i for i in range(32, len(original)) if original[i] != modified[i]]
    assert len(payload_changes) == 1 and payload_changes[0] in (instruction+2, instruction+3)
    modified[12:32] = hashlib.sha1(modified[32:]).digest()
    struct.pack_into('<I', modified, 8, zlib.adler32(modified[12:]) & 0xffffffff)
    changed = [i for i, (a, b) in enumerate(zip(original, modified)) if a != b]
    assert [i for i in changed if i >= 32] == payload_changes
    assert hashlib.sha1(modified[32:]).digest() == modified[12:32]
    assert zlib.adler32(modified[12:]) & 0xffffffff == struct.unpack_from('<I', modified, 8)[0]
    target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(modified)
    value = dict(source=str(source.resolve()), target=str(target.resolve()), sourceSha256=EXPECTED,
                 targetSha256=hashlib.sha256(modified).hexdigest(), targetMethod=OWNER+'->getId()Ljava/lang/String;',
                 mutation='iget-object field reference id -> description', codeItemOffset=code,
                 instructionOffset=instruction, oldInstructionHex=original[instruction:instruction+4].hex(),
                 newInstructionHex=modified[instruction:instruction+4].hex(), fieldIndexes=fields,
                 executableChangedByteOffsets=payload_changes, changedOffsets=changed,
                 allOtherDexPayloadBytesUnchanged=True, dexChecksumsVerified=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(value, indent=2)+'\n'); print(json.dumps(value))


if __name__ == '__main__':
    main()

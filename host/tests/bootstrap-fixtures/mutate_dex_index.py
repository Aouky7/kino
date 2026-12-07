#!/usr/bin/env python3
"""Negative-control fixture: change one const/4 in the fixed issued full DEX."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

EXPECTED = '0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d'
OWNER = 'Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;'


def main():
    source, target, record = map(Path, sys.argv[1:])
    assert source.is_file() and not target.exists() and not record.exists()
    original = source.read_bytes()
    assert hashlib.sha256(original).hexdigest() == EXPECTED
    assert original.startswith(b'dex\n')
    assert struct.unpack_from('<I', original, 32)[0] == len(original)
    assert hashlib.sha1(original[32:]).digest() == original[12:32]
    assert zlib.adler32(original[12:]) & 0xffffffff == struct.unpack_from('<I', original, 8)[0]
    u32 = lambda offset: struct.unpack_from('<I', original, offset)[0]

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

    string_ids, type_ids, method_ids = u32(60), u32(68), u32(92)

    def string(index):
        _, offset = uleb(u32(string_ids + index * 4))
        return original[offset:original.index(b'\0', offset)].decode('ascii', 'replace')

    owners = [i for i in range(u32(64)) if string(u32(type_ids + i * 4)) == OWNER]
    assert len(owners) == 1
    owner = owners[0]
    methods = []
    for i in range(u32(88)):
        class_id, _, name_id = struct.unpack_from('<HHI', original, method_ids + i * 8)
        if class_id == owner and string(name_id) == 'dexIndex':
            methods.append(i)
    assert len(methods) == 1
    classes = [u32(u32(100) + i * 32 + 24) for i in range(u32(96))
               if u32(u32(100) + i * 32) == owner]
    assert len(classes) == 1 and classes[0]
    offset = classes[0]
    sizes = []
    for _ in range(4):
        value, offset = uleb(offset)
        sizes.append(value)
    for _ in range(sizes[0] + sizes[1]):
        _, offset = uleb(offset)
        _, offset = uleb(offset)
    code_offsets = []
    for count in sizes[2:]:
        index = 0
        for _ in range(count):
            delta, offset = uleb(offset)
            _, offset = uleb(offset)
            code, offset = uleb(offset)
            index += delta
            if index == methods[0]:
                code_offsets.append(code)
    assert len(code_offsets) == 1 and code_offsets[0]
    code = code_offsets[0]
    registers, incoming = struct.unpack_from('<HH', original, code)
    assert incoming == 1
    parameter_register = registers - incoming
    assert 0 <= parameter_register < 16
    start, end = code + 16, code + 16 + 2 * u32(code + 12)
    old_word = 0x1012 | parameter_register << 8
    positions = [i for i in range(start, end, 2)
                 if struct.unpack_from('<H', original, i)[0] == old_word]
    assert len(positions) == 1
    instruction = positions[0]
    modified = bytearray(original)
    struct.pack_into('<H', modified, instruction, old_word + 0x1000)
    modified[12:32] = hashlib.sha1(modified[32:]).digest()
    struct.pack_into('<I', modified, 8, zlib.adler32(modified[12:]) & 0xffffffff)
    changed = [i for i, pair in enumerate(zip(original, modified)) if pair[0] != pair[1]]
    assert [i for i in changed if i >= 32] == [instruction + 1]
    assert hashlib.sha1(modified[32:]).digest() == modified[12:32]
    assert zlib.adler32(modified[12:]) & 0xffffffff == struct.unpack_from('<I', modified, 8)[0]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(modified)
    result = dict(source=str(source.resolve()), target=str(target.resolve()),
                  sourceSha256=EXPECTED, targetSha256=hashlib.sha256(modified).hexdigest(),
                  targetMethod=OWNER + '->dexIndex(Ljava/lang/String;)I',
                  codeItemOffset=code, instructionOffset=instruction,
                  mutation='const/4 p0, 0x1 -> const/4 p0, 0x2',
                  oldInstructionHex=original[instruction:instruction + 2].hex(),
                  newInstructionHex=modified[instruction:instruction + 2].hex(),
                  changedOffsets=changed, executableChangedByteOffsets=[instruction + 1],
                  allOtherDexPayloadBytesUnchanged=True, dexChecksumsVerified=True)
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()

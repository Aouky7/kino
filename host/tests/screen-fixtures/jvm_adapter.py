"""Explicit JVM-only metadata repair and non-executable type hierarchy boundaries."""
import re
import struct
import zipfile


def dex_hierarchy(paths):
    result = {}
    for path in paths:
        data = path.read_bytes()
        u32 = lambda p: struct.unpack_from('<I', data, p)[0]
        assert data.startswith(b'dex\n') and u32(32) == len(data)
        strings, types = {}, {}

        def string(index):
            if index not in strings:
                at = u32(u32(60) + index * 4)
                while data[at] & 128:
                    at += 1
                at += 1
                strings[index] = data[at:data.index(b'\0', at)].decode('utf-8', 'replace')
            return strings[index]

        def typename(index):
            if index not in types:
                types[index] = string(u32(u32(68) + index * 4))[1:-1]
            return types[index]

        for i in range(u32(96)):
            at = u32(100) + i * 32
            owner, flags, parent, interfaces = struct.unpack_from('<4I', data, at)
            row = dict(kind='interface' if flags & 512 else 'class',
                       parent=typename(parent) if parent != 0xffffffff else 'java/lang/Object',
                       interfaces=[typename(struct.unpack_from('<H', data, interfaces + 4 + j * 2)[0])
                                   for j in range(u32(interfaces))] if interfaces else [])
            name = typename(owner)
            assert name not in result or result[name] == row
            result[name] = row
    return result


def write_shapes(trees, hierarchy, excluded, output):
    names, texts = set(), []
    for tree in trees:
        for path in tree.rglob('*.smali'):
            text = path.read_text()
            texts.append(text)
            names.update(re.findall(r'L([A-Za-z0-9_/$-]+);', text))
    external = ('java/', 'javax/', 'android/', 'dalvik/', 'kotlin/', 'kotlinx/',
                'org/json/', 'org/jetbrains/annotations/')
    shapes = {}
    pending = list(names)
    while pending:
        name = pending.pop()
        if name in excluded or name.startswith(external) or name in shapes:
            continue
        if name in hierarchy:
            row = hierarchy[name]
        else:
            uses = [line.strip() for text in texts for line in text.splitlines()
                    if 'L' + name + ';' in line]
            assert uses and all(line.startswith('invoke-static') for line in uses), 'Missing type hierarchy: ' + name
            row = dict(kind='class', parent='java/lang/Object', interfaces=[], staticOnlyOpaqueOwner=True)
        shapes[name] = row
        pending.extend([row['parent'], *row['interfaces']])
    output.write_text(''.join(name + '\t' + row['kind'] + '\t' + row['parent'] + '\t' +
                              ','.join(row['interfaces']) + '\n' for name, row in sorted(shapes.items())))
    return shapes


def expose_kotlin_strings(source, target):
    """Make one external stdlib owner public; preserve its method code and all targets."""
    owner = 'kotlin/text/StringsKt__StringsKt.class'
    changes = []
    with zipfile.ZipFile(source) as incoming, zipfile.ZipFile(target, 'w') as outgoing:
        for item in incoming.infolist():
            original = incoming.read(item)
            data = bytearray(original)
            if item.filename == owner:
                at, index = 10, 1
                count = struct.unpack_from('>H', data, 8)[0]
                while index < count:
                    tag = data[at]
                    at += 1
                    size = (2 + struct.unpack_from('>H', data, at)[0] if tag == 1 else
                            {3: 4, 4: 4, 5: 8, 6: 8, 7: 2, 8: 2, 9: 4, 10: 4,
                             11: 4, 12: 4, 15: 3, 16: 2, 17: 4, 18: 4, 19: 2, 20: 2}[tag])
                    at += size
                    index += 2 if tag in (5, 6) else 1
                flags = struct.unpack_from('>H', data, at)[0]
                assert flags == 0x20, hex(flags)
                data[at:at + 2] = struct.pack('>H', flags | 1)
                assert [i for i, (a, b) in enumerate(zip(original, data)) if a != b] == [at + 1]
                changes.append(dict(owner=owner, offset=at, oldFlags=flags, newFlags=flags | 1))
            outgoing.writestr(item, data)
    assert len(changes) == 1
    return dict(changes=changes, allOtherLibraryBytesUnchanged=True, methodBodiesUnchanged=True,
                targetBytesChanged=False)


def repair_inner_metadata(source, target, when_mappings):
    """Change only the contradictory WhenMappings InnerClasses access flag bytes."""
    rows = []
    u2 = lambda b, p: struct.unpack_from('>H', b, p)[0]
    u4 = lambda b, p: struct.unpack_from('>I', b, p)[0]
    with zipfile.ZipFile(source) as incoming, zipfile.ZipFile(target, 'w') as outgoing:
        for item in incoming.infolist():
            original = incoming.read(item)
            data = bytearray(original)
            allowed = set()
            if item.filename.endswith('.class'):
                assert data[:4] == b'\xca\xfe\xba\xbe'
                at, index, pool = 10, 1, {}
                while index < u2(data, 8):
                    tag = data[at]
                    at += 1
                    if tag == 1:
                        size = 2 + u2(data, at)
                        pool[index] = bytes(data[at + 2:at + size]).decode('utf-8', 'replace')
                    else:
                        size = {3: 4, 4: 4, 5: 8, 6: 8, 7: 2, 8: 2, 9: 4, 10: 4,
                                11: 4, 12: 4, 15: 3, 16: 2, 17: 4, 18: 4, 19: 2, 20: 2}[tag]
                        if tag == 7:
                            pool[index] = ('class', u2(data, at))
                    at += size
                    index += 2 if tag in (5, 6) else 1
                at += 6
                at += 2 + u2(data, at) * 2
                for _ in range(2):
                    count = u2(data, at)
                    at += 2
                    for _ in range(count):
                        at += 6
                        attributes = u2(data, at)
                        at += 2
                        for _ in range(attributes):
                            at += 6 + u4(data, at + 2)
                count = u2(data, at)
                at += 2
                for _ in range(count):
                    name, size, content = pool[u2(data, at)], u4(data, at + 2), at + 6
                    if name == 'InnerClasses':
                        for j in range(u2(data, content)):
                            entry = content + 2 + j * 8
                            owner = pool[pool[u2(data, entry)][1]]
                            flags = u2(data, entry + 6)
                            if flags & 1024 and flags & 16:
                                assert owner == when_mappings and flags == 0x1419, (owner, hex(flags))
                                new = 0x1409
                                data[entry + 6:entry + 8] = struct.pack('>H', new)
                                allowed.update((entry + 6, entry + 7))
                                rows.append(dict(container=item.filename, innerClass=owner,
                                                 offset=entry + 6, oldFlags=flags, newFlags=new))
                    at += 6 + size
                assert at == len(data)
            changed = [i for i, (a, b) in enumerate(zip(original, data)) if a != b]
            assert len(data) == len(original) and set(changed) <= allowed
            outgoing.writestr(item, data)
    return dict(changes=rows, allOtherClassBytesUnchanged=True,
                methodBodiesUnchanged=True, verifierDisabled=False)

"""Minimal AXML reader/writer for appending simple elements to AndroidManifest.xml."""
import struct

def parse_pool(data, off):
    t, hs, sz = struct.unpack_from('<HHI', data, off)
    assert t == 1, 'not string pool'
    sc, stc, flags, ss, sts = struct.unpack_from('<IIIII', data, off + 8)
    assert stc == 0, 'styles unsupported'
    utf8 = bool(flags & 0x100)
    offsets = struct.unpack_from('<%dI' % sc, data, off + hs)
    base = off + ss
    out = []
    for o in offsets:
        p = base + o
        if utf8:
            x = p
            l1 = data[x]; x += 1
            if l1 & 0x80: x += 1
            l2 = data[x]; x += 1
            if l2 & 0x80:
                l2 = ((l2 & 0x7f) << 8) | data[x]; x += 1
            out.append(data[x:x + l2].decode('utf-8'))
        else:
            l = struct.unpack_from('<H', data, p)[0]; p += 2
            if l & 0x8000:
                l = ((l & 0x7fff) << 16) | struct.unpack_from('<H', data, p)[0]; p += 2
            out.append(data[p:p + l * 2].decode('utf-16-le'))
    return out

def build_pool(strings, utf8=False):
    offsets = []
    body = bytearray()
    for s in strings:
        offsets.append(len(body))
        if utf8:
            b = s.encode('utf-8')
            n = len(s.encode('utf-16-le')) // 2
            for v in (n, len(b)):
                if v > 0x7f:
                    body.append(0x80 | ((v >> 8) & 0x7f)); body.append(v & 0xff)
                else:
                    body.append(v)
            body += b + b'\x00'
        else:
            b = s.encode('utf-16-le')
            n = len(b) // 2
            if n > 0x7fff:
                struct.pack_into('<H', body, len(body), 0) if False else None
                body += struct.pack('<HH', 0x8000 | (n >> 16), n & 0xffff)
            else:
                body += struct.pack('<H', n)
            body += b + b'\x00\x00'
    while len(body) % 4:
        body.append(0)
    header_size = 28
    strings_start = header_size + 4 * len(strings)
    size = strings_start + len(body)
    hdr = struct.pack('<HHIIIIII', 1, header_size, size, len(strings), 0, 0x100 if utf8 else 0, strings_start, 0)
    return hdr + struct.pack('<%dI' % len(strings), *offsets) + bytes(body)

def iter_chunks(data):
    off = struct.unpack_from('<H', data, 2)[0]
    while off < len(data):
        t, hs, sz = struct.unpack_from('<HHI', data, off)
        yield off, t, hs, sz
        off += sz

def string_index(data, off, idx):
    t, hs, sz = struct.unpack_from('<HHI', data, off)
    sc, stc, flags, ss, sts = struct.unpack_from('<IIIII', data, off + 8)
    utf8 = bool(flags & 0x100)
    o = struct.unpack_from('<I', data, off + hs + 4 * idx)[0]
    p = off + ss + o
    if utf8:
        l1 = data[p]; p += 1
        if l1 & 0x80: p += 1
        l2 = data[p]; p += 1
        if l2 & 0x80:
            l2 = ((l2 & 0x7f) << 8) | data[p]; p += 1
        return data[p:p + l2].decode('utf-8')
    l = struct.unpack_from('<H', data, p)[0]; p += 2
    if l & 0x8000:
        l = ((l & 0x7fff) << 16) | struct.unpack_from('<H', data, p)[0]; p += 2
    return data[p:p + l * 2].decode('utf-16-le')

def element_info(data, off, strings):
    t, hs, sz = struct.unpack_from('<HHI', data, off)
    ns, name, astart, asize, acount, ididx, classidx, styleidx = struct.unpack_from('<IIHHHHHH', data, off + 16)
    attrs = []
    for i in range(acount):
        p = off + 16 + astart + i * asize
        ans, aname, raw, vsize, res0, dtype, dval = struct.unpack_from('<IIIHBBI', data, p)
        attrs.append((strings[ans] if ans != 0xFFFFFFFF else None,
                      strings[aname] if aname != 0xFFFFFFFF else None,
                      strings[raw] if raw != 0xFFFFFFFF else None, dtype, dval))
    return strings[name] if name != 0xFFFFFFFF else None, attrs

if __name__ == '__main__':
    import zipfile
    d = zipfile.ZipFile('/root/workspace/kore-dl/inputs/Kore-Own-build20-arm64.apk').read('AndroidManifest.xml')
    pool_off = next(off for off, t, hs, sz in iter_chunks(d) if t == 1)
    strings = parse_pool(d, pool_off)
    for off, t, hs, sz in iter_chunks(d):
        if t == 0x102:
            name, attrs = element_info(d, off, strings)
            if name in ('service', 'activity') and off < 18400:
                print(off, name, [(a[1], a[2], hex(a[3]), a[4]) for a in attrs])

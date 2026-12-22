#!/usr/bin/env python3
"""Insert a service/activity/permission into a compiled AndroidManifest.xml and bump version."""
import struct
import sys

sys.path.insert(0, '/root/workspace/kore-dl/tools')
import axml

ANDROID_NS = 'http://schemas.android.com/apk/res/android'


def chunk_list(data):
    return list(axml.iter_chunks(data))


def start_element(data, off, strings):
    t, hs, sz = struct.unpack_from('<HHI', data, off)
    ns, name, astart, asize, acount, ididx, classidx, styleidx = struct.unpack_from('<IIHHHHHH', data, off + 16)
    attrs = []
    for i in range(acount):
        p = off + 16 + astart + i * asize
        ans, aname, raw, vsize, res0, dtype, dval = struct.unpack_from('<IIIHBBI', data, p)
        attrs.append({'pos': p, 'ns': ans, 'name': aname, 'raw': raw, 'type': dtype, 'data': dval})
    return {'type': t, 'header': hs, 'size': sz, 'ns': ns, 'name': name, 'attrs': attrs,
            'attributeStart': astart, 'attributeSize': asize}


def make_start(name_idx, attrs, line=0):
    """attrs: list of (ns_idx, name_idx, raw_idx, dtype, data)."""
    count = len(attrs)
    size = 16 + 20 + count * 20
    out = bytearray()
    out += struct.pack('<HHIII', 0x0102, 16, size, line, 0xFFFFFFFF)
    out += struct.pack('<IIHHHHHH', 0xFFFFFFFF, name_idx, 20, 20, count, 0, 0, 0)
    for ns, name, raw, dtype, data in attrs:
        out += struct.pack('<IIIHBBI', ns, name, raw, 8, 0, dtype, data)
    return bytes(out)


def make_end(name_idx, line=0):
    return struct.pack('<HHIII', 0x0103, 16, 24, line, 0xFFFFFFFF) + struct.pack('<II', 0xFFFFFFFF, name_idx)


def attr_string(ns_idx, name_idx, s_idx):
    return (ns_idx, name_idx, s_idx, 0x03, s_idx)


def attr_bool(ns_idx, name_idx, value):
    return (ns_idx, name_idx, 0xFFFFFFFF, 0x12, 0xFFFFFFFF if value else 0)


def attr_int(ns_idx, name_idx, value, dtype=0x11):
    return (ns_idx, name_idx, 0xFFFFFFFF, dtype, value)


def patch(manifest, version_code, version_name, service_class, activity_class, permission=None):
    chunks = chunk_list(manifest)
    pool_off = next(o for o, t, h, s in chunks if t == 0x0001)
    strings = axml.parse_pool(manifest, pool_off)
    index = {s: i for i, s in enumerate(strings)}

    def add(s):
        if s not in index:
            index[s] = len(strings)
            strings.append(s)
        return index[s]

    new_strings = [version_name, service_class, activity_class]
    if permission:
        new_strings.append(permission)
    for s in new_strings:
        add(s)
    new_pool = axml.build_pool(strings)

    ns_android = index[ANDROID_NS]
    # attributes by name index
    n_name = index['name']
    n_exported = index['exported']
    n_fgtype = index['foregroundServiceType']
    n_service = index['service']
    n_activity = index['activity']
    n_app = index['application']
    n_uses_perm = index['uses-permission']

    # collect chunk raw bytes keyed by offset; we will rebuild
    body = bytearray()
    root_header = manifest[:8]
    # build map chunk -> (type, raw)
    items = []
    for off, t, hs, sz in chunks:
        items.append((off, t, manifest[off:off + sz]))

    # find manifest start and patch versionCode/versionName
    out = bytearray()
    out += root_header
    for off, t, raw in items:
        if t == 0x0001:
            out += new_pool
            continue
        if t == 0x0102:
            info = start_element(manifest, off, axml.parse_pool(manifest, pool_off))
            if info['name'] == index['manifest']:
                raw = bytearray(raw)
                for a in info['attrs']:
                    an = strings[a['name']]
                    rel = a['pos'] - off
                    if an == 'versionCode':
                        struct.pack_into('<I', raw, rel + 16, version_code)
                    elif an == 'versionName':
                        struct.pack_into('<I', raw, rel + 8, index[version_name])
                        struct.pack_into('<I', raw, rel + 16, index[version_name])
                raw = bytes(raw)
        if t == 0x0102:
            info = start_element(manifest, off, axml.parse_pool(manifest, pool_off))
            if info['name'] == n_app:
                # insert uses-permission before application
                if permission:
                    pe = make_start(n_uses_perm, [attr_string(ns_android, n_name, index[permission])])
                    pe += make_end(n_uses_perm)
                    out += pe
        out += raw
        if t == 0x0103:
            # end element: ns, name
            _, _, _, _, _, _ns, name_idx = struct.unpack_from('<HHIIIII', manifest, off)
            if name_idx == n_app:
                # insert service + activity before </application>
                svc = make_start(n_service, [
                    attr_string(ns_android, n_name, index[service_class]),
                    attr_bool(ns_android, n_exported, False),
                    attr_int(ns_android, n_fgtype, 1, 0x11),
                ])
                svc += make_end(n_service)
                act = make_start(n_activity, [
                    attr_string(ns_android, n_name, index[activity_class]),
                    attr_bool(ns_android, n_exported, False),
                ])
                act += make_end(n_activity)
                out += svc + act
    result = bytearray(out)
    struct.pack_into('<I', result, 4, len(result))
    return bytes(result)


if __name__ == '__main__':
    import zipfile
    src = zipfile.ZipFile(sys.argv[1]).read('AndroidManifest.xml')
    out = patch(src, 1006002, '1.6.1',
                'com.github.tvbox.osc.mobile.download.DownloadService',
                'com.github.tvbox.osc.mobile.ext.download.DownloadActivity',
                'android.permission.FOREGROUND_SERVICE_DATA_SYNC')
    open(sys.argv[2], 'wb').write(out)
    print('manifest', len(src), '->', len(out))

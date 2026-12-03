#!/usr/bin/env python3
"""Recover the fixed Kore input with libarchive; never execute sample code."""
import ctypes as C
import ctypes.util
import hashlib
import json
from pathlib import Path
import zipfile

SOURCE = Path('/root/.dsh/attachments/v1/files/e8/e8114277bd8ea5c96d4ec3c3192c7348fc31606030f2c9846936db181ddbbe50/KORE-1201.rar')
ROOT = Path('/tmp/rev-kore-stage1')
EXPECTED = 'e8114277bd8ea5c96d4ec3c3192c7348fc31606030f2c9846936db181ddbbe50'
HOST_SHA = 'd4dcb8a080a7affb338371beff90df01ebeaf9860a02225c69b9c28b0aa8b795'

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    assert sha(SOURCE) == EXPECTED, 'Input RAR digest changed'
    dest = ROOT / 'input'
    dest.mkdir(parents=True, exist_ok=True)
    lib = C.CDLL(ctypes.util.find_library('archive'))
    for name in ['archive_read_new']:
        getattr(lib, name).restype = C.c_void_p
    for name in ['archive_read_support_filter_all', 'archive_read_support_format_rar5', 'archive_read_free']:
        getattr(lib, name).argtypes = [C.c_void_p]
    lib.archive_read_open_filename.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t]
    lib.archive_read_next_header.argtypes = [C.c_void_p, C.POINTER(C.c_void_p)]
    lib.archive_entry_pathname.argtypes = [C.c_void_p]
    lib.archive_entry_pathname.restype = C.c_char_p
    lib.archive_entry_filetype.argtypes = [C.c_void_p]
    lib.archive_entry_size.argtypes = [C.c_void_p]
    lib.archive_entry_size.restype = C.c_int64
    lib.archive_read_data.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t]
    lib.archive_read_data.restype = C.c_ssize_t
    lib.archive_error_string.argtypes = [C.c_void_p]
    lib.archive_error_string.restype = C.c_char_p
    a = lib.archive_read_new()
    records = []
    try:
        assert lib.archive_read_support_filter_all(a) >= 0
        assert lib.archive_read_support_format_rar5(a) >= 0
        assert lib.archive_read_open_filename(a, str(SOURCE).encode(), 1024 * 1024) == 0
        entry, buf, total = C.c_void_p(), C.create_string_buffer(1024 * 1024), 0
        while True:
            status = lib.archive_read_next_header(a, C.byref(entry))
            if status == 1:
                break
            if status < 0:
                raise RuntimeError(lib.archive_error_string(a))
            name = lib.archive_entry_pathname(entry).decode('utf-8')
            path = (dest / name).resolve()
            assert path.is_relative_to(dest.resolve()), 'Archive path escape'
            kind = lib.archive_entry_filetype(entry)
            if kind == 0o040000:
                path.mkdir(parents=True, exist_ok=True)
                continue
            assert kind == 0o100000, 'Unexpected archive entry type'
            size = lib.archive_entry_size(entry)
            assert 0 <= size <= 100 * 1024 * 1024
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('wb') as f:
                while True:
                    count = lib.archive_read_data(a, buf, len(buf))
                    if count == 0:
                        break
                    if count < 0:
                        raise RuntimeError(lib.archive_error_string(a))
                    f.write(buf.raw[:count])
                    total += count
                    assert total <= 300 * 1024 * 1024
            assert path.stat().st_size == size
            records.append({'path': str(path), 'size': size, 'sha256': sha(path)})
    finally:
        lib.archive_read_free(a)
    hosts = [Path(r['path']) for r in records if r['path'].endswith('.apk')]
    assert len(hosts) == 1 and sha(hosts[0]) == HOST_SHA
    selected = ROOT / 'host-selected'
    selected.mkdir(exist_ok=True)
    with zipfile.ZipFile(hosts[0]) as z:
        for name in z.namelist():
            if name.startswith(('lib/', 'assets/')) or name == 'AndroidManifest.xml' or name.endswith('.dex'):
                if name.endswith('/'):
                    continue
                path = selected / name
                assert path.resolve().is_relative_to(selected.resolve())
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(z.read(name))
    (ROOT / 'input-hashes.json').write_text(json.dumps(records, ensure_ascii=False, indent=2))
    print(json.dumps({'files': len(records), 'host': str(hosts[0]), 'host_sha256': HOST_SHA, 'selected': str(selected)}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

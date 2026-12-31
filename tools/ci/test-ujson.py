"""Offline checks for the Android wheel builder. No compiler, network or installed ujson needed."""

import base64
import csv
import hashlib
import importlib.util
import tempfile
import unittest
import zipfile
from email.parser import BytesParser
from pathlib import Path
from unittest.mock import patch


script = Path(__file__).resolve().parents[2] / 'pyramid/build_ujson.py'
spec = importlib.util.spec_from_file_location('build_ujson', script)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class UjsonWheelTests(unittest.TestCase):
    def test_checks_all_inputs_before_unpacking(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp, name) for name in builder.SHA256]
            for file in files:
                file.write_bytes(file.name.encode())
            pins = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
            with patch.object(builder, 'SHA256', pins):
                self.assertEqual(set(builder.verify_inputs(files).values()), set(files))
                for incomplete in (files[:-1], [*files, files[0]]):
                    with self.assertRaisesRegex(ValueError, 'Unexpected ujson inputs'):
                        builder.verify_inputs(incomplete)
                for file in files:
                    file.write_bytes(b'wrong archive')
                    with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                        builder.verify_inputs(files)
                    file.write_bytes(file.name.encode())

    def test_elf_checks_each_abi_and_python_export(self):
        report = ('  LOAD 0x000000 0x000000 R E 0x4000\n'
                  '  0x00000001 (NEEDED) Shared library: [libpython3.11.so]\n'
                  '  0x00000001 (NEEDED) Shared library: [libc.so]\n'
                  '  7: 00000001 8 FUNC GLOBAL DEFAULT 12 PyInit_ujson\n')
        for abi, elf_class, machine in [('armeabi-v7a', 1, 40), ('arm64-v8a', 2, 183)]:
            elf = b'\x7fELF' + bytes([elf_class, 1]) + bytes(12) + machine.to_bytes(2, 'little')
            builder.check_elf(abi, elf, report)
            with self.assertRaisesRegex(ValueError, 'architecture'):
                builder.check_elf(abi, elf[:18] + b'\x3e\x00', report)
            for old, new in [('libpython3.11', 'libpython3.10'), ('libc.so', 'libc++_shared.so'),
                             ('PyInit_ujson', 'PyInit_json'), ('0x4000', '0x1000')]:
                with self.subTest(abi=abi, change=new), self.assertRaises(ValueError):
                    builder.check_elf(abi, elf, report.replace(old, new))

    def test_wheel_is_reproducible_and_records_both_licenses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('LICENSE.txt', 'src/ujson/deps/double-conversion/LICENSE', 'ujson-stubs/__init__.pyi'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(name.encode())
            (root / 'PKG-INFO').write_bytes(b'Metadata-Version: 2.4\nName: ujson\nVersion: 5.11.0\n'
                                            b'License-File: LICENSE.txt\n\nDescription')
            for abi in ('armeabi-v7a', 'arm64-v8a'):
                tag = 'cp311-cp311-android_24_' + abi.replace('-', '_')
                wheel = builder.write_wheel(root, root, abi, abi.encode())
                self.assertEqual(wheel.name, f'ujson-5.11.0-0-{tag}.whl')
                first = wheel.read_bytes()
                self.assertEqual(first, builder.write_wheel(root, root, abi, abi.encode()).read_bytes())
                with zipfile.ZipFile(wheel) as archive:
                    info = 'ujson-5.11.0.dist-info'
                    self.assertEqual(archive.read('ujson.so'), abi.encode())
                    metadata = BytesParser().parsebytes(archive.read(f'{info}/METADATA'))
                    licenses = metadata.get_all('License-File')
                    self.assertEqual(len(licenses), 2)
                    for name in licenses:
                        self.assertEqual(archive.read(f'{info}/licenses/{name}'), name.encode())
                    wheel_info = BytesParser().parsebytes(archive.read(f'{info}/WHEEL'))
                    self.assertEqual(wheel_info['Tag'], tag)
                    self.assertEqual(wheel_info['Root-Is-Purelib'], 'false')
                    rows = list(csv.reader(archive.read(f'{info}/RECORD').decode().splitlines()))
                    self.assertCountEqual([row[0] for row in rows], archive.namelist())
                    self.assertEqual(rows[-1], [f'{info}/RECORD', '', ''])
                    for name, digest, size in rows[:-1]:
                        content = archive.read(name)
                        self.assertEqual(int(size), len(content))
                        self.assertTrue(digest.startswith('sha256='))
                        self.assertEqual(base64.urlsafe_b64decode(digest[7:] + '='), hashlib.sha256(content).digest())


if __name__ == '__main__':
    unittest.main()

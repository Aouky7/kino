#!/usr/bin/env python3
"""Every smali assemble call runs serially, because parallel assembly is not reproducible.

Measured on the build.20 Core tree (8,385,08-byte DEX, 1,209 classes): assembling the same
smali tree three times with `-j 2` produced three different SHA-256 values
(`9cc29011…`, `89b782a9…`, `2eb773ab…`) while the disassembled text stayed identical, so
the bodies were the same and only the DEX layout ordering differed.  The same tree with
`-j 1` produced `e8bce446…` four times, including from a copy at another path.

A gate report that binds a DEX SHA is therefore only meaningful while assembly is serial:
with parallel assembly the SHA is one arbitrary sample and no rebuild can reproduce it.
These tests keep that invariant: no assemble call may pass a parallelism above one, and a
serial double assembly of a small tree must be byte-identical.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN = [ROOT / 'tools', ROOT / 'host' / 'tests']
SINGLE_FILES = [ROOT / 'rewrite_dex.py']
SMALI = Path('/usr/bin/smali')
PARALLEL = re.compile(r"""['"]-j['"]\s*,\s*['"]?(\d+)['"]?""")
CALL = re.compile(r"""['"]assemble['"]""")
CLASS = ('.class public L{sample}/Sample;\n.super Ljava/lang/Object;\n\n'
         '.method public static value()I\n    .registers 1\n'
         '    const/4 v0, {value}\n    return v0\n.end method\n')


def balance(text):
    return text.count('[') + text.count('(') - text.count(']') - text.count(')')


def statements(path):
    """Yield each command that names 'assemble', from that token to its closing bracket.

    Counting brackets from the token itself (not from the start of the line) keeps a
    neighbouring disassemble command in the same tuple or for-loop out of the block.
    """
    lines = path.read_text(encoding='utf-8').split('\n')
    for index, line in enumerate(lines):
        match = CALL.search(line)
        if not match:
            continue
        block = [line[match.start():]]
        depth = balance(block[0])
        follow = index
        while depth > 0 and follow + 1 < len(lines):
            follow += 1
            block.append(lines[follow])
            depth += balance(lines[follow])
        yield index + 1, '\n'.join(block)


def python_files():
    # This file quotes the offending shapes on purpose, so it does not scan itself.
    for root in SCAN:
        for path in sorted(root.rglob('*.py')):
            if path != Path(__file__).resolve():
                yield path
    for path in SINGLE_FILES:
        if path.exists():
            yield path


class AssembleSerialTests(unittest.TestCase):
    def test_no_parallel_assembly_anywhere(self):
        offenders = []
        for path in python_files():
            for line, block in statements(path):
                for value in PARALLEL.findall(block):
                    if value != '1':
                        offenders.append('%s:%d -j %s' % (path.relative_to(ROOT), line, value))
        self.assertEqual(offenders, [],
                         'parallel smali assembly is not reproducible; use -j 1: ' + repr(offenders))

    def test_parallel_flag_regex_matches_the_shapes_in_use(self):
        self.assertEqual(PARALLEL.findall("['smali', 'assemble', '-a', '26', '-j', '2']"), ['2'])
        self.assertEqual(PARALLEL.findall('[smali, "assemble", "-j", 4]'), ['4'])
        self.assertEqual(PARALLEL.findall("['smali', 'assemble', '-o', out, '-j', '1']"), ['1'])

    def test_serial_assembly_of_one_tree_is_byte_identical(self):
        if not SMALI.exists():
            self.skipTest('smali missing at ' + str(SMALI))
        with tempfile.TemporaryDirectory(prefix='rev-kore-assemble-serial-') as temp:
            root = Path(temp)
            tree = root / 'tree'
            (tree / 'com' / 'example').mkdir(parents=True)
            (tree / 'com' / 'example' / 'A.smali').write_text(
                CLASS.format(sample='example', value=1), encoding='utf-8')
            (tree / 'com' / 'example' / 'B.smali').write_text(
                CLASS.format(sample='example', value=2).replace('Sample', 'Sample2'), encoding='utf-8')
            digests = []
            for label in ('first', 'second'):
                out = root / (label + '.dex')
                result = subprocess.run([str(SMALI), 'assemble', '-a', '26', '-j', '1',
                                         '-o', str(out), str(tree)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(out.read_bytes()[:4], b'dex\n')
                digests.append(out.read_bytes())
            self.assertEqual(digests[0], digests[1],
                             'serial assembly of one tree produced two different DEX files')

            copied = root / 'copied'
            shutil.copytree(tree, copied)
            out = root / 'copied.dex'
            result = subprocess.run([str(SMALI), 'assemble', '-a', '26', '-j', '1',
                                     '-o', str(out), str(copied)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(out.read_bytes(), digests[0],
                             'assembly depends on the input path, so it is not reproducible')


if __name__ == '__main__':
    unittest.main()
#!/usr/bin/env python3
"""Focused checks for the recovered source-config codec.

Compiles the editable Java sources with the host JDK and runs an assert-based self-check.
Every negative control mutates a real source file, recompiles and requires the self-check
to fail; the candidate sources are never edited in place. No Android, preference, network
or device access.
"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA_ROOT = ROOT / 'source-config/java'
CHECK_ROOT = ROOT / 'source-config/test'


def tool(name, *fallbacks):
    found = shutil.which(name)
    if found:
        return found
    for candidate in fallbacks:
        if Path(candidate).is_file():
            return candidate
    raise unittest.SkipTest('JDK tool unavailable: ' + name)


JAVAC = tool('javac', '/usr/bin/javac')
JAVA = tool('java', '/usr/bin/java')

CODEC = 'com/koreplay/sourceconfig/ApiLineCodec.java'
SELF_CHECK = 'com/koreplay/sourceconfig/ApiLineCodecSelfCheck.java'

# name -> (file, exact source text to replace, replacement)
NEGATIVE_CONTROLS = {
    'build-name-fallback-removed': (
        CODEC,
        '        if (resolvedName.isEmpty()) {\n            resolvedName = resolvedUrl;\n        }\n        return resolvedName',
        '        return resolvedName'),
    'url-uses-last-tab': (
        CODEC,
        "            raw = raw.substring(tab + 1);",
        "            raw = raw.substring(raw.lastIndexOf('\\t') + 1);"),
    'read-keeps-blank-lines': (
        CODEC,
        '            if (raw == null || raw.trim().isEmpty()) {\n                continue;\n            }\n',
        '            if (raw == null) {\n                continue;\n            }\n'),
    'upsert-always-appends': (
        CODEC,
        '        for (int i = 0; i < lines.size(); i++) {\n'
        '            if (target.equals(url(lines.get(i)))) {\n'
        '                lines.set(i, entry);\n'
        '                return lines;\n'
        '            }\n'
        '        }\n',
        ''),
    'delete-removes-nothing': (
        CODEC,
        '            if (!target.equals(url(raw))) {\n                kept.add(raw);\n            }',
        '            kept.add(raw);'),
    'move-appends-instead-of-inserting': (
        CODEC,
        '        lines.add(to, lines.remove(from));',
        '        lines.add(lines.remove(from));'),
    'merge-last-wins': (
        CODEC,
        '                if (resolved.isEmpty() || byUrl.containsKey(resolved)) {\n                    continue;\n                }\n',
        '                if (resolved.isEmpty()) {\n                    continue;\n                }\n'),
}


class ApiLineCodecTests(unittest.TestCase):
    def build(self, java_root, work, label):
        classes = work / ('classes-' + label)
        classes.mkdir()
        sources = sorted(str(path) for path in java_root.rglob('*.java'))
        sources.extend(str(path) for path in CHECK_ROOT.rglob('*.java'))
        result = subprocess.run([JAVAC, '-encoding', 'UTF-8', '-d', str(classes)] + sources,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, 'javac failed: ' + result.stdout)
        # A missing package declaration would silently emit the harness outside its package
        # and every negative control would then "fail" for the wrong reason.
        self.assertTrue((classes / 'com/koreplay/sourceconfig/ApiLineCodecSelfCheck.class').is_file(),
                        'self-check was not compiled into its package')
        return classes

    def run_check(self, classes):
        return subprocess.run([JAVA, '-ea', '-cp', str(classes),
                               'com.koreplay.sourceconfig.ApiLineCodecSelfCheck'],
                              text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def test_recovered_codec_passes_self_check(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-sourceconfig-') as directory:
            work = Path(directory)
            classes = self.build(JAVA_ROOT, work, 'candidate')
            result = self.run_check(classes)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn('PASS checks=', result.stdout)
            checks = int(result.stdout.split('checks=')[1].strip())
            self.assertGreaterEqual(checks, 40)

    def test_every_negative_control_is_detected(self):
        for name, (relative, before, after) in sorted(NEGATIVE_CONTROLS.items()):
            with self.subTest(control=name), \
                    tempfile.TemporaryDirectory(prefix='rev-kore-sourceconfig-mutant-') as directory:
                work = Path(directory)
                copy = work / 'java'
                shutil.copytree(JAVA_ROOT, copy)
                target = copy / relative
                text = target.read_text(encoding='utf-8')
                self.assertIn(before, text, name + ' anchor missing')
                target.write_text(text.replace(before, after, 1), encoding='utf-8')
                classes = self.build(copy, work, name)
                result = self.run_check(classes)
                # Require a real assertion failure, not a loader error or a crash.
                self.assertNotEqual(result.returncode, 0, name + ' escaped: ' + result.stdout)
                self.assertIn('AssertionError', result.stdout, name + ' failed without an assertion')

    def test_candidate_sources_are_not_mutated_by_the_controls(self):
        before = {path: path.read_bytes() for path in JAVA_ROOT.rglob('*.java')}
        self.test_every_negative_control_is_detected()
        after = {path: path.read_bytes() for path in JAVA_ROOT.rglob('*.java')}
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()

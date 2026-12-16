#!/usr/bin/env python3
"""Focused checks for pinning, fail-fast behavior and build isolation."""
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='kore-build-test-')
        self.root = Path(self.tmp.name)
        self.settings = build.load_settings()
        self.settings['root'] = self.root

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_input_fails_before_creating_directories(self):
        self.settings['inputs']['host_base'] = self.root / 'missing.apk'
        with self.assertRaisesRegex(ValueError, 'Missing inputs/host_base'):
            build.execute(self.settings, ['host'], self.root / 'build/work', self.root / 'out/artifacts')
        self.assertFalse((self.root / 'build/work').exists())
        self.assertFalse((self.root / 'out/artifacts').exists())

    def test_modified_fixed_input_is_rejected(self):
        wrong = self.root / 'wrong.apk'
        wrong.write_bytes(b'wrong fixed artifact')
        self.settings['inputs']['host_base'] = wrong
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch for inputs/host_base'):
            build.preflight(self.settings, ['host'])

    def test_config_changes_paths_but_preserves_hashes(self):
        config = self.root / 'local.json'
        config.write_text(json.dumps({'inputs': {'ui': '/elsewhere/ui.koreplugin'}}))
        result = build.load_settings(config)
        self.assertEqual(result['inputs']['ui'], Path('/elsewhere/ui.koreplugin'))
        self.assertEqual(result['manifest']['inputs']['ui']['sha256'], self.settings['manifest']['inputs']['ui']['sha256'])

    def test_unknown_or_hash_override_is_rejected(self):
        config = self.root / 'local.json'
        for value in [{'signerSha256': 'other'}, {'inputs': {'typo': '/tmp/elsewhere'}}]:
            config.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                build.load_settings(config)

    def test_existing_output_is_not_reused(self):
        out = self.root / 'out/existing'
        out.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'must both be new'):
            build.validate_destinations(self.root, self.root / 'build/work', out, self.settings)

    def test_work_and_output_must_be_disjoint(self):
        work = self.root / 'build/new'
        with self.assertRaisesRegex(ValueError, 'must be separate'):
            build.validate_destinations(self.root, work, work / 'out', self.settings)

    def test_archive_and_source_locations_are_protected(self):
        for work in [self.settings['archive'] / 'new', self.root / 'mpv-channel/work']:
            with self.assertRaises(ValueError):
                build.validate_destinations(self.root, work, self.root / 'out/new', self.settings)

    def test_inventory_tracks_sources_and_ignores_generated_reports(self):
        source = self.root / 'mpv-channel/src/Player.java'
        source.parent.mkdir(parents=True)
        source.write_text('old')
        report = self.root / 'mpv-channel/reports/old.json'
        report.parent.mkdir()
        report.write_text('{}')
        first = build.source_inventory(self.root)
        self.assertEqual(list(first), ['mpv-channel/src/Player.java'])
        source.write_text('new')
        self.assertNotEqual(first, build.source_inventory(self.root))

    def test_inventory_includes_host_java_smali_and_compile_stubs(self):
        paths = ['host/src/Compatibility.java', 'host/smali/Cache.smali',
                 'host/compile-stubs/Boundary.java', 'host/tests/check.py',
                 'core-src/java/com/github/tvbox/osc/cache/VodCollect.java',
                 'native-recovery/recover_kore.py']
        for name in paths:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('source')
        expected = build.source_inventory(self.root)
        self.assertEqual(set(expected), set(paths))
        (self.root / paths[1]).write_text('changed cache behavior')
        self.assertNotEqual(build.source_inventory(self.root), expected)

    def test_host_dex2jar_library_set_is_pinned(self):
        self.settings['dex2jarLibraries'] = self.root / 'missing-dex2jar-libraries'
        with self.assertRaisesRegex(ValueError, 'dex2jar library set changed'):
            build.preflight(self.settings, ['host'])

    def test_inventory_ignores_local_raw_evidence(self):
        source = self.root / 'tools/check.py'
        source.parent.mkdir()
        source.write_text('pass')
        expected = build.source_inventory(self.root)
        evidence = self.root / 'mpv-channel/evidence/session/events.json'
        evidence.parent.mkdir(parents=True)
        evidence.write_text('{"local": "not source"}')
        self.assertEqual(build.source_inventory(self.root), expected)

    def test_subprocess_failure_keeps_log_and_exit_code(self):
        work, out = self.root / 'work', self.root / 'out'
        self.settings['tools'] = {'java': Path('/usr/bin/java')}
        ctx = build.Context(self.settings, work, out)
        with self.assertRaisesRegex(RuntimeError, 'Command failed'):
            ctx.run([sys.executable, '-c', 'print("failure evidence"); raise SystemExit(7)'], 'failure')
        self.assertEqual(ctx.commands[-1]['exitCode'], 7)
        self.assertIn('failure evidence', (work / 'logs/failure.log').read_text())
        self.assertIn('[exit code: 7]', (work / 'logs/failure.log').read_text())

    def test_failed_target_keeps_record_and_logs_outside_temporary_work(self):
        self.settings['tools'] = {'java': Path('/usr/bin/java')}
        work, out = self.root / 'build/work', self.root / 'out/result'

        def failing_backend(ctx):
            ctx.run([sys.executable, '-c', 'print("backend failed"); raise SystemExit(9)'], 'backend')

        with patch.object(build, 'preflight', return_value={}), patch.object(
                build.importlib, 'import_module', return_value=SimpleNamespace(build=failing_backend)):
            with self.assertRaisesRegex(RuntimeError, 'Command failed'):
                build.execute(self.settings, ['mpv'], work, out)
        record = json.loads((out / 'build-record.json').read_text())
        target = json.loads((out / 'mpv/build-record.json').read_text())
        self.assertEqual(record['status'], 'failed')
        self.assertEqual(target['status'], 'failed')
        command = target['commands'][0]
        self.assertEqual(command['exitCode'], 9)
        self.assertEqual(Path(command['log']), out / 'mpv/logs/backend.log')
        self.assertIn('backend failed', Path(command['log']).read_text())

    def test_release13_entry_and_version_record(self):
        with patch.object(build, 'load_settings', return_value=self.settings), patch.object(
                build, 'preflight', return_value={}) as preflight, patch('builtins.print'):
            self.assertEqual(build.main(['check', 'release13']), 0)
            preflight.assert_called_once_with(self.settings, ['release13'])
        self.settings['tools'] = {'java': Path('/usr/bin/java')}
        backend = SimpleNamespace(build=lambda ctx: {'versionsChangedFromPinnedOwnInputs': True})
        with patch.object(build, 'preflight', return_value={}), patch.object(
                build.importlib, 'import_module', return_value=backend):
            record = build.execute(self.settings, ['release13'], self.root / 'build/work', self.root / 'out/result')
        self.assertEqual(record['status'], 'passed')
        self.assertTrue(record['versionsIncremented'])
        self.assertFalse(record['installedAutomatically'])
        self.assertFalse(record['deviceTestsExecuted'])

    def test_release20_selects_its_pinned_manifest(self):
        with patch.object(build, 'load_settings', return_value=self.settings) as load, patch.object(
                build, 'preflight', return_value={}) as preflight, patch('builtins.print'):
            self.assertEqual(build.main(['check', 'release20']), 0)
            load.assert_called_once_with(None, manifest=build.MANIFEST.with_name('build-inputs20.json').resolve())
            preflight.assert_called_once_with(self.settings, ['release20'])

    def test_target_manifest_defaults_preserve_legacy_and_explicit_override(self):
        explicit = self.root / 'selected-inputs.json'
        for arguments, expected in ((['check', 'release13'], build.MANIFEST),
                                    (['check', 'host'], build.MANIFEST),
                                    (['check', 'release20', '--manifest', str(explicit)], explicit)):
            with self.subTest(arguments=arguments), patch.object(
                    build, 'load_settings', return_value=self.settings) as load, patch.object(
                    build, 'preflight', return_value={}), patch('builtins.print'):
                self.assertEqual(build.main(arguments), 0)
                load.assert_called_once_with(None, manifest=expected.resolve())

    def test_context_prefers_jdk_bin_before_tool_bin_and_inherited_path(self):
        self.settings['tools'] = {'java': Path('/usr/bin/java')}
        work = self.root / 'work'
        ctx = build.Context(self.settings, work, self.root / 'out')
        java_bin = Path('/usr/bin/java').resolve().parent.parent / 'bin'
        entries = ctx.env['PATH'].split(__import__('os').pathsep)
        self.assertEqual(entries[0], str(java_bin))
        self.assertEqual(entries[1], str(work / 'tool-bin'))
        self.assertEqual(entries[2:], __import__('os').environ.get('PATH', '').split(__import__('os').pathsep))
        self.assertEqual(__import__('shutil').which('java', path=ctx.env['PATH']), str(java_bin / 'java'))

    def test_command_log_labels_cannot_escape_work(self):
        self.settings['tools'] = {'java': Path('/usr/bin/java')}
        ctx = build.Context(self.settings, self.root / 'work', self.root / 'out')
        with self.assertRaises(ValueError):
            ctx.run([sys.executable, '-V'], '../escape')


if __name__ == '__main__':
    unittest.main()

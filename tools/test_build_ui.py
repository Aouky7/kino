"""Check UI orchestration isolates legacy paths and rejects incomplete validation."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build
import build_ui


class UiBuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='kore-ui-build-test-')
        self.directory = Path(self.tmp.name)
        settings = build.load_settings()
        inputs = dict(settings['inputs'])
        inputs['ui'] = self.directory / 'reference.koreplugin'
        inputs['ui'].write_bytes(b'UI orchestration fixture')
        archive = self.directory / 'archive'
        archive.mkdir()
        (archive / 'payload-root.key').write_bytes(b'fixture root')
        (archive / 'signer-public.json').write_text(json.dumps({'certificate_sha256': 'fixture signer'}))
        self.ctx = SimpleNamespace(root=settings['root'], inputs=inputs,
                                   archive=archive, tools=settings['tools'],
                                   work=self.directory / 'work', out=self.directory / 'out')
        # Orchestration tests use fixtures; real payload authentication belongs to the build.
        verifier = SimpleNamespace(verify_plugin=lambda *args: (
            {'pluginId': 'ui', 'pluginVersion': '1.0.26', 'compatibility': {}},
            {'classes.dex': b'fixture dex', 'resource': b'fixture resource'}))
        modules = patch.dict('sys.modules', {'package_split': verifier})
        modules.start()
        self.addCleanup(modules.stop)
        self.calls = []
        self.omit_sealed = False
        self.delivery = None
        self.ctx.out.mkdir()
        self.ctx.work.mkdir()
        self.ctx.run = self.run_phase

    def tearDown(self):
        self.tmp.cleanup()

    def run_phase(self, arguments, label, expected=0, env=None):
        self.calls.append((arguments, label, expected, env))
        if label != 'ui-package':
            return ''
        reports = Path(env['KORE_PROGRESS_REPORTS'])
        reports.mkdir(parents=True)
        records = {
            'inputs': {}, 'patch': {}, 'isolation': {'unchangedMethods': 7},
            'path-red': {'exitCode': 1, 'output': 'checks=84 failures=2'},
            'path-green': {'exitCode': 0, 'output': 'VISIBILITY_PASS checks=84 failures=0'},
            'path-sealed': {'exitCode': 0, 'output': 'VISIBILITY_PASS checks=84 failures=0'},
            'build-record': {'deliveryPath': self.delivery, 'changedMethodCount': 2},
        }
        if self.omit_sealed:
            del records['path-sealed']
        for name, value in records.items():
            (reports / (name + '.json')).write_text(json.dumps(value))
        (self.ctx.out / 'ui-arm64-v8a-own-1.0.26.koreplugin').write_bytes(
            self.ctx.inputs['ui'].read_bytes())
        return ''

    def test_all_phases_share_isolated_paths_and_delivery_is_disabled(self):
        result = build_ui.build(self.ctx)
        self.assertEqual([call[1] for call in self.calls], [
            'ui-prepare', 'ui-red', 'ui-patch', 'ui-isolation', 'ui-green', 'ui-package'])
        self.assertEqual(self.calls[1][2], 1)
        for _, _, _, env in self.calls:
            self.assertEqual(env['KORE_PROGRESS_NO_DELIVERY'], '1')
            self.assertEqual(Path(env['KORE_PROGRESS_WORK']), self.ctx.work / 'progress')
            self.assertEqual(Path(env['KORE_PROGRESS_REPORTS']), self.ctx.work / 'reports')
            self.assertEqual(Path(env['KORE_PROGRESS_OUT']), self.ctx.out)
            self.assertEqual(Path(env['KORE_PROGRESS_BASE']), self.ctx.inputs['ui_base'])
            self.assertEqual(Path(env['KORE_PROGRESS_ARCHIVE']), self.ctx.archive)
        self.assertTrue(result['checks']['referenceDexCanonicalIdentical'])
        self.assertTrue(result['checks']['referenceNonDexMembersIdentical'])
        self.assertTrue((self.ctx.out / 'reports/path-sealed.json').is_file())

    def test_missing_final_replay_is_rejected(self):
        self.omit_sealed = True
        with self.assertRaisesRegex(ValueError, 'records are incomplete'):
            build_ui.build(self.ctx)

    def test_unexpected_delivery_record_is_rejected(self):
        self.delivery = str(self.directory / 'unexpected-delivery')
        with self.assertRaisesRegex(ValueError, 'unexpected delivery or edit'):
            build_ui.build(self.ctx)

    def disassemble_fixture(self, arguments, label):
        tree = Path(arguments[-1])
        tree.mkdir(parents=True)
        value = 'changed instructions' if self.canonical_change and label.endswith('rebuilt') else 'same canonical class'
        (tree / 'Example.smali').write_text(value)

    def test_dex_layout_difference_is_accepted_only_after_canonical_comparison(self):
        self.canonical_change = False
        self.ctx.run = self.disassemble_fixture
        result = build_ui.compare_reference_dex(self.ctx, b'reference layout', b'new layout')
        self.assertFalse(result['dexByteIdentical'])
        self.assertTrue(result['canonicalComparisonExecuted'])
        self.assertTrue(result['canonicalSmaliEqual'])
        self.assertEqual(result['canonicalSmaliFiles'], 1)

    def test_canonical_instruction_change_is_rejected(self):
        self.canonical_change = True
        self.ctx.run = self.disassemble_fixture
        with self.assertRaisesRegex(ValueError, 'canonical DEX differs'):
            build_ui.compare_reference_dex(self.ctx, b'reference layout', b'changed code')


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Check audio routing and isolation with tiny fixtures; no real signing or device access."""
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audio_candidate
import package_audio
import package_subtitles as pack
from package_channel import packed_symbols


class AudioPackageChecks(unittest.TestCase):
    def test_audio_entry_pins_v9_and_separate_destinations(self):
        with patch('package_audio.package_main') as call:
            package_audio.main()
        call.assert_called_once()
        args = call.call_args.kwargs
        self.assertEqual(args['base'], audio_candidate.BASE)
        self.assertEqual(args['baseline_sha'], '941dffce469b9019fe6bb393c9640ea6873349149410eaf9146957ac21d913db')
        self.assertEqual(args['work'], Path('/tmp/rev-kore-audio'))
        self.assertEqual(args['out'], audio_candidate.PROJECT / 'out/audio-candidate')
        self.assertEqual(args['delivery'], Path('/sdcard/Download/DSH-Go/kore-own-mpv-audio/out'))
        self.assertEqual(args['seed_marker'], 'kore-own-v11-mpv-audio')
        self.assertEqual(args['feature'], 'mpv-audio-candidate')
        self.assertEqual(args['artifact_prefix'], 'Kore-Own-MPV-Audio-arm64-')

    def test_main_keeps_subtitle_defaults_and_isolates_locks(self):
        with tempfile.TemporaryDirectory(prefix='audio-package-test-') as directory:
            root = Path(directory)
            with patch.object(sys, 'argv', ['package_subtitles.py', '--check-only']), \
                    patch.object(pack, 'build', return_value={'checkOnly': True}) as build, \
                    patch('sys.stdout', new_callable=io.StringIO):
                pack.main(work=root / 'subtitle')
            subtitle_args = build.call_args.args[0]
            self.assertEqual(subtitle_args.base, pack.BASE)
            self.assertEqual(subtitle_args.baseline_sha, pack.BASE_SHA)
            self.assertEqual(subtitle_args.out, pack.OUT)
            self.assertEqual(subtitle_args.delivery, pack.DELIVERY)
            self.assertEqual(subtitle_args.seed_marker, pack.SEED_MARKER)
            self.assertEqual(subtitle_args.feature, 'mpv-subtitles-candidate')
            self.assertEqual(subtitle_args.artifact_prefix, 'Kore-Own-MPV-Subtitles-arm64-')
            self.assertTrue(subtitle_args.check_only)
            with patch.object(sys, 'argv', ['package_audio.py', '--check-only']), \
                    patch.object(package_audio, 'WORK', root / 'audio'), \
                    patch.object(pack, 'build', return_value={'checkOnly': True}) as build, \
                    patch('sys.stdout', new_callable=io.StringIO):
                package_audio.main()
            audio_args = build.call_args.args[0]
            self.assertEqual(audio_args.base, audio_candidate.BASE)
            self.assertEqual(audio_args.work, root / 'audio')
            self.assertEqual(audio_args.feature, 'mpv-audio-candidate')
            self.assertTrue(audio_args.check_only)
            self.assertEqual(sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()),
                             ['audio/packaging/.lock', 'subtitle/packaging/.lock'])

    def fixture(self, root):
        work = root / 'audio'
        args = SimpleNamespace(base=root / 'accepted-v9.apk', baseline_sha='a' * 64,
                               work=work, out=root / 'out', delivery=root / 'delivery',
                               ui_version=audio_candidate.UI_VERSION,
                               mpv_version=audio_candidate.MPV_VERSION, check_only=True,
                               seed_marker=audio_candidate.SEED_MARKER,
                               feature='mpv-audio-candidate', artifact_prefix='Kore-Own-MPV-Audio-arm64-')
        baseline = {'members': {}, 'plugins': {},
                    'blobs': {'classes.dex': b'host', 'classes2.dex': b'original-host2'},
                    'host': {'pluginSystem': {'exports': packed_symbols([]),
                                              'imports': {'mpv': packed_symbols([])}}}}
        for label in ('core', 'ui', 'mpv'):
            baseline['members'][label] = {'classes.dex': ('old-' + label).encode()}
            path = work / 'build' / label / 'classes.dex'
            path.parent.mkdir(parents=True)
            path.write_bytes(('new-' + label).encode())
        for label, version in (('ui', '1.0.19'), ('mpv', '1.0.4')):
            baseline['plugins'][label] = {'pluginVersion': version, 'compatibility': {
                'exports': packed_symbols([]), 'imports': {}}}
        host2 = work / 'build/host2/classes.dex'
        host2.parent.mkdir(parents=True)
        host2.write_bytes(args.seed_marker.encode() + b'\0')
        return baseline, args

    @staticmethod
    def facts(data, label):
        return {'symbols': set(), 'references': set(), 'strings': 0}

    def test_ready_inputs_use_audio_work_and_bump_versions(self):
        with tempfile.TemporaryDirectory(prefix='audio-package-test-') as directory:
            baseline, args = self.fixture(Path(directory))
            with patch.object(pack, 'dex_facts', side_effect=self.facts):
                dex, _, _, versions = pack.ready_inputs(baseline, args)
            self.assertEqual(versions, {'ui': '1.0.21', 'mpv': '1.0.6'})
            self.assertEqual(dex['host'], b'host')
            self.assertEqual(dex['host2'], audio_candidate.SEED_MARKER.encode() + b'\0')
            for label in ('core', 'ui', 'mpv'):
                self.assertEqual(dex[label], ('new-' + label).encode())
            (args.work / 'build/host2/classes.dex').write_bytes(b'kore-own-v9-mpv-subtitles\0')
            with patch.object(pack, 'dex_facts', side_effect=self.facts), \
                    self.assertRaisesRegex(ValueError, 'Host2 seed marker missing'):
                pack.ready_inputs(baseline, args)

    def test_check_only_authenticates_selected_baseline_without_signing(self):
        with tempfile.TemporaryDirectory(prefix='audio-package-test-') as directory:
            root = Path(directory)
            baseline, args = self.fixture(root)
            archive = root / 'archive'
            archive.mkdir()
            (archive / 'payload-root.key').write_bytes(b'fixture-root')
            (archive / 'signer-public.json').write_text(json.dumps({'certificate_sha256': 'b' * 64}))
            with patch.object(pack, 'ARCHIVE', archive), \
                    patch.object(pack, 'inspect_apk', return_value=baseline) as inspect, \
                    patch.object(pack, 'verify_prepared') as verify, \
                    patch.object(pack, 'signature_check') as signature, \
                    patch.object(pack, 'dex_facts', side_effect=self.facts):
                report = pack.build(args)
            inspect.assert_called_once_with(args.base, b'fixture-root', 'b' * 64, args.baseline_sha)
            verify.assert_called_once_with(baseline, args.work)
            signature.assert_called_once_with(args.base, 'b' * 64)
            self.assertTrue(report['checkOnly'])
            self.assertFalse(report['deviceTestsExecuted'])
            self.assertEqual(report['baseline'], str(args.base))
            self.assertEqual(report['baselineSha256'], args.baseline_sha)
            self.assertEqual(report['seedMarker'], audio_candidate.SEED_MARKER)
            self.assertEqual(report['versions'], {'ui': '1.0.21', 'mpv': '1.0.6'})
            self.assertFalse(args.out.exists())
            self.assertFalse(args.delivery.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)

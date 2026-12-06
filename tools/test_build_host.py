#!/usr/bin/env python3
"""Focused host-backend checks that write only into temporary directories."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

import build_host

ANDROID = Path(os.environ.get('KORE_ANDROID_JAR', '/root/android-sdk/platforms/android-37.0/android.jar'))


class HostBackendTests(unittest.TestCase):
    def test_stub_files_end_with_real_newline(self):
        with tempfile.TemporaryDirectory(prefix='p2d-host-stubs-') as temporary:
            files = build_host._write_stubs(Path(temporary))
            self.assertTrue(files)
            for path in files:
                data = path.read_bytes()
                self.assertTrue(data.endswith(b'\n'), path)
                self.assertFalse(data.endswith(b'\\n'), path)

    def test_android_context_stub_is_abstract(self):
        self.assertIn('public abstract class App extends android.content.Context',
                      build_host.JAVA_STUBS['com/github/tvbox/osc/base/App.java'])

    def test_stubs_compile_against_pinned_android_jar(self):
        javac = shutil.which('javac')
        self.assertTrue(javac, 'javac is required for the host source build')
        self.assertTrue(ANDROID.is_file(), ANDROID)
        with tempfile.TemporaryDirectory(prefix='p2d-host-javac-') as temporary:
            root = Path(temporary)
            sources = build_host._write_stubs(root / 'src')
            classes = root / 'classes'
            classes.mkdir()
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-classpath', str(ANDROID), '-d', str(classes), *map(str, sources)],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertTrue((classes / 'com/github/tvbox/osc/base/App.class').is_file())
            self.assertTrue((classes / 'com/koreplay/plugins/open/OpenPluginLoader.class').is_file())

    def test_current_source_has_the_context_guard(self):
        source = Path(__file__).resolve().parents[1] / 'mpv-channel/open-plugins/player-src/com/koreplay/plugins/open/OpenPlayers.java'
        self.assertTrue(build_host._has_context_guard(source.read_text(encoding='utf-8')))

    def test_bridge_scope_includes_nested_classes_only(self):
        self.assertTrue(build_host._bridge_owner(build_host.OWNER))
        self.assertTrue(build_host._bridge_owner('Lcom/koreplay/plugins/open/OpenPlayers$Registration;'))
        self.assertFalse(build_host._bridge_owner('Lcom/koreplay/plugins/open/OpenPlayersExtra;'))
        symbols = {
            'C|Lcom/koreplay/plugins/open/OpenPlayers;|1|Ljava/lang/Object;|',
            'M|Lcom/koreplay/plugins/open/OpenPlayers;->installed()Ljava/util/List;|2',
            'C|Lcom/koreplay/plugins/open/OpenPluginLoader;|1|Ljava/lang/Object;|',
        }
        self.assertEqual(len(build_host._non_bridge_symbols(symbols)), 1)

    def test_inherited_export_flags_are_compared_to_actual_reference(self):
        exported = {'F|LExample;->value:I|17'}
        actual = {'F|LExample;->value:I|4113'}
        result = build_host._verify_export_declarations(exported, actual, actual)
        self.assertEqual(result['inheritedMetadataDeclarationDifferenceCount'], 1)
        self.assertTrue(result['exportedDeclarationsMatchIssuedReference'])

    def test_inherited_missing_private_exports_are_reported(self):
        exported = {'M|LExample;->legacy()V|18'}
        result = build_host._verify_export_declarations(exported, set(), set())
        self.assertEqual(result['inheritedMissingPrivateExports'], sorted(exported))

    def test_missing_public_reference_export_is_rejected(self):
        with self.assertRaises(ValueError):
            build_host._verify_export_declarations({'M|LExample;->run()V|1'}, set(), set())

    def test_new_export_loss_or_flag_change_is_rejected(self):
        exported = {'F|LExample;->value:I|17'}
        reference = {'F|LExample;->value:I|4113'}
        for candidate in (set(), {'F|LExample;->value:I|17'}, {'F|LExample;->value:J|4113'}):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                build_host._verify_export_declarations(exported, reference, candidate)

    def test_exported_class_parent_change_is_rejected(self):
        original = {'C|LExample;|1|Ljava/lang/Object;|'}
        changed = {'C|LExample;|1|LOther;|'}
        with self.assertRaises(ValueError):
            build_host._verify_export_declarations(original, original, changed)

    def test_snapshot_reader_rejects_unsafe_entries(self):
        with tempfile.TemporaryDirectory(prefix='p2d-host-zip-') as temporary:
            snapshot = Path(temporary) / 'snapshot.zip'
            with zipfile.ZipFile(snapshot, 'w') as archive:
                archive.writestr('../outside', b'x')
            with self.assertRaisesRegex(ValueError, 'Unsafe host snapshot entry'):
                build_host._snapshot_members(snapshot, {'missing'})


if __name__ == '__main__':
    unittest.main()

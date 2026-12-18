#!/usr/bin/env python3
"""Focused host-backend checks that write only into temporary directories."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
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
            build_host._write_stubs(root / 'src')
            checkout = Path(__file__).resolve().parents[1]
            shutil.copytree(checkout / 'host/compile-stubs', root / 'src', dirs_exist_ok=True)
            sources = sorted((root / 'src').rglob('*.java'))
            classes = root / 'classes'
            classes.mkdir()
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-classpath', str(ANDROID), '-d', str(classes), *map(str, sources)],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertTrue((classes / 'com/github/tvbox/osc/base/App.class').is_file())
            self.assertTrue((classes / 'com/koreplay/plugins/open/OpenPluginLoader.class').is_file())
            stub_jar = root / 'stubs.jar'
            with zipfile.ZipFile(stub_jar, 'w') as archive:
                for path in classes.rglob('*.class'):
                    archive.write(path, path.relative_to(classes).as_posix())
            production = root / 'production'
            production.mkdir()
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-bootclasspath', os.pathsep.join(map(str, (stub_jar, ANDROID))),
                 '-classpath', str(stub_jar), '-d', str(production),
                 *(str(checkout / source) for source in build_host.MODELS_SOURCES.values())],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-bootclasspath', os.pathsep.join(map(str, (stub_jar, ANDROID))),
                 '-classpath', str(stub_jar), '-d', str(production),
                 str(checkout / 'mpv-channel/open-plugins/player-src/com/koreplay/plugins/open/OpenPlayers.java'),
                 str(checkout / build_host.COMPAT_SOURCE)],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-bootclasspath', os.pathsep.join(map(str, (stub_jar, ANDROID))),
                 '-classpath', os.pathsep.join(map(str, (production, stub_jar))), '-d', str(production),
                 *(str(checkout / build_host.SOURCE_MODULES[name])
                   for name in ('pluginDiscovery', 'pluginCatalog'))],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual({'L' + path.relative_to(production).as_posix()[:-6] + ';'
                              for path in production.rglob('*.class')}, build_host.COMPILED_OWNERS | build_host.MODELS_OWNERS)
            downloader = root / 'downloader-production'
            downloader.mkdir()
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-bootclasspath', os.pathsep.join(map(str, (stub_jar, ANDROID))),
                 '-classpath', os.pathsep.join(map(str, (production, stub_jar))),
                 '-d', str(downloader),
                 *(str(checkout / source) for source in build_host.DOWNLOADER_SOURCES.values())],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual({'L' + path.relative_to(downloader).as_posix()[:-6] + ';'
                              for path in downloader.rglob('*.class')}, build_host.DOWNLOADER_OWNERS)
            manager = root / 'manager-production'
            manager.mkdir()
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-bootclasspath', os.pathsep.join(map(str, (stub_jar, ANDROID))),
                 '-classpath', os.pathsep.join(map(str, (production, stub_jar))),
                 '-d', str(manager),
                 *(str(checkout / source) for source in build_host.MANAGER_SOURCES.values())],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual({'L' + path.relative_to(manager).as_posix()[:-6] + ';'
                              for path in manager.rglob('*.class')}, build_host.MANAGER_OWNERS)
            primary = root / 'primary-production'
            primary.mkdir()
            result = subprocess.run(
                [javac, '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-bootclasspath', os.pathsep.join(map(str, (stub_jar, ANDROID))),
                 '-classpath', os.pathsep.join(map(str, (production, stub_jar))),
                 '-d', str(primary),
                 *(str(checkout / source) for source in build_host.PRIMARY_SOURCES.values())],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual({'L' + path.relative_to(primary).as_posix()[:-6] + ';'
                              for path in primary.rglob('*.class')}, build_host.PRIMARY_OWNERS)

    def test_regression_gate_requires_actual_differential_and_expectation_checks(self):
        with tempfile.TemporaryDirectory(prefix='p2e-compat-gate-') as temporary:
            root = Path(temporary)
            reports = root / 'reports'
            reports.mkdir()
            ctx = SimpleNamespace(work=root, root=root, inputs={}, tools={}, libraries={},
                                  archive=root / 'archive', dex2jarLibraries=root / 'jars')
            valid = dict(status='PASS', differentialMatch=True, referenceExpectationsMatch=True,
                         caseCount=1, assertionCount=1, targetOriginsVerified=True)
            for name in ('compatibility', 'plugin-system', 'installer', 'runtime', 'bootstrap', 'manager', 'downloader', 'models'):
                for field, value in [('status', 'FAIL'), ('differentialMatch', False),
                                     ('referenceExpectationsMatch', False), ('caseCount', 0), ('assertionCount', 0)] + (
                                         [('targetOriginsVerified', False)] if name != 'compatibility' else []):
                    with self.subTest(module=name, field=field):
                        (reports / (name + '.json')).write_text(json.dumps(dict(valid, **{field: value})))
                        with patch.object(build_host, '_run', return_value=''), self.assertRaises(ValueError):
                            build_host._module_regression(ctx, b'reference', b'candidate', reports, name)

    def test_module_regression_persists_module_specific_command_logs(self):
        with tempfile.TemporaryDirectory(prefix='kore-plugin-gate-') as temporary:
            root = Path(temporary)
            reports = root / 'reports'
            reports.mkdir()
            ctx = SimpleNamespace(work=root, root=root, inputs={}, tools={}, libraries={},
                                  archive=root / 'archive', dex2jarLibraries=root / 'jars')
            for name in ('compatibility', 'plugin-system', 'installer', 'runtime', 'bootstrap', 'manager', 'downloader', 'models'):
                logs = root / (name + '-regression/logs')
                logs.mkdir(parents=True)
                (logs / 'fixture.log').write_text('PASS\n')
                result = dict(status='PASS', differentialMatch=True, referenceExpectationsMatch=True,
                              caseCount=1, assertionCount=1, targetOriginsVerified=True, commands=[{'log': str(logs / 'fixture.log')}])
                (reports / (name + '.json')).write_text(json.dumps(result))
                with patch.object(build_host, '_run', return_value='') as run:
                    saved = build_host._module_regression(ctx, b'reference', b'candidate', reports, name)
                persisted = reports / (name + '-logs/fixture.log')
                self.assertEqual(saved['commands'][0]['log'], str(persisted))
                self.assertEqual(persisted.read_text(), 'PASS\n')
                self.assertIn(name.replace('-', '_') + '_check.py', str(run.call_args.args[1][2]))
                self.assertEqual(json.loads((reports / (name + '.json')).read_text()), saved)

    def test_installer_scope_is_three_primary_classes_only(self):
        owner = build_host.INSTALLER_OWNER
        self.assertEqual(build_host.INSTALLER_OWNERS,
                         {owner, owner[:-1] + '$Validated;', owner[:-1] + '$InstalledPlugin;'})
        self.assertFalse(build_host._source_owner(owner))
        self.assertNotIn(owner[:-1] + '$Unexpected;', build_host.INSTALLER_OWNERS)

    def test_runtime_scope_is_two_primary_classes_only(self):
        self.assertEqual(build_host.RUNTIME_OWNERS, {
            'Lcom/github/tvbox/osc/mobile/plugins/MobileUiPlugins;',
            'Lcom/github/tvbox/osc/mobile/extension/MobileExtensions;',
        })
        self.assertEqual(build_host.PRIMARY_OWNERS,
                         build_host.INSTALLER_OWNERS | build_host.RUNTIME_OWNERS | build_host.BOOTSTRAP_OWNERS)
        self.assertEqual(len(build_host.PRIMARY_OWNERS), 10)
        self.assertEqual(set(build_host.PRIMARY_SOURCES),
                         {'pluginInstaller', 'uiRuntimeEntry', 'extensionRuntimeEntry', 'capabilityBootstrap'})
        for owner in build_host.RUNTIME_OWNERS:
            self.assertFalse(build_host._source_owner(owner))
        self.assertNotIn(build_host.BOOTSTRAP_OWNER, build_host.RUNTIME_OWNERS)

    def test_bootstrap_scope_is_five_complete_classes(self):
        owner = build_host.BOOTSTRAP_OWNER
        self.assertEqual(build_host.BOOTSTRAP_OWNERS, {owner} | {
            owner[:-1] + '$' + name + ';' for name in ('CountingStream', 'Entry', 'PackWriter', 'Staged')})
        self.assertNotIn(owner[:-1] + '-IA;', build_host.PRIMARY_OWNERS)
        self.assertNotIn(owner[:-1] + '$Unexpected;', build_host.PRIMARY_OWNERS)
        self.assertTrue(all(not build_host._source_owner(item) for item in build_host.BOOTSTRAP_OWNERS))

    def test_manager_scope_is_fifteen_complete_secondary_classes(self):
        self.assertEqual(len(build_host.MANAGER_COROUTINES), 12)
        self.assertEqual(len(build_host.MANAGER_OWNERS), 15)
        self.assertEqual(len(build_host.HOST2_JAVA_OWNERS), 32)
        self.assertEqual(len(build_host.MANAGER_SOURCES), 15)
        for owner in build_host.MANAGER_OWNERS:
            self.assertTrue(build_host._source_owner(owner), owner)
            self.assertNotIn(owner, build_host.PRIMARY_OWNERS)
            self.assertIn('host/src/' + owner[1:-1] + '.java', build_host.MANAGER_SOURCES.values())
        for name in ('PluginManagerScreenKt', 'PluginOperation',
                     'PluginManagerViewModel$Unexpected', 'PluginManagerViewModel$download$1$$ExternalSyntheticLambda0'):
            self.assertFalse(build_host._source_owner(build_host.MANAGER_PREFIX + name + ';'), name)

    def test_models_scope_excludes_enums_screen_and_generated_helpers(self):
        expected = {build_host.MANAGER_PREFIX + name + ';' for name in ('PluginGroup', 'PluginSpec')}
        self.assertEqual(build_host.MODELS_OWNERS, expected)
        self.assertEqual(len(build_host.MODELS_SOURCES), 2)
        self.assertTrue(expected <= build_host.METADATA_OWNERS)
        self.assertTrue(expected.isdisjoint(build_host.COMPILED_OWNERS | build_host.MANAGER_OWNERS |
                                           build_host.DOWNLOADER_OWNERS | build_host.PRIMARY_OWNERS))
        for owner in expected:
            self.assertTrue(build_host._source_owner(owner))
            self.assertIn('host/src/' + owner[1:-1] + '.java', build_host.MODELS_SOURCES.values())
        for name in ('PluginOperation', 'PluginStatus', 'PluginManagerScreenKt',
                     'PluginManagerScreenKt$WhenMappings', 'PluginGroup$Unexpected'):
            self.assertFalse(build_host._source_owner(build_host.MANAGER_PREFIX + name + ';'))

    def test_model_metadata_does_not_mask_changed_method_targets_or_fields(self):
        owner = build_host.MANAGER_PREFIX + 'PluginSpec;'
        header = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        reference = (header + '.field private final id:Ljava/lang/String;\n'
                     '.method public final getId()Ljava/lang/String;\n'
                     '    invoke-virtual {p0}, Ljava/lang/Object;->toString()Ljava/lang/String;\n'
                     '    return-object p0\n.end method\n')
        unchanged, record = build_host._restore_manager_smali(reference, reference, owner)
        self.assertIn('Ljava/lang/Object;->toString()', unchanged)
        self.assertTrue(record['methodInvocationIdentitiesUnchanged'])
        for candidate in (reference.replace('toString()', 'getClass()'),
                          reference.replace('private final id:', 'private id:'),
                          reference.replace('id:Ljava/lang/String;', 'description:Ljava/lang/String;')):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                build_host._restore_manager_smali(candidate, reference, owner)

    def test_downloader_scope_is_six_complete_secondary_classes(self):
        names = ('PluginDownloader', 'PluginDownloadProgress', 'PluginDownloader$download$1',
                 'PluginDownloader$download$4$1', 'PluginDownloader$download$4$2',
                 'PluginDownloader$download$5')
        expected = {build_host.MANAGER_PREFIX + name + ';' for name in names}
        self.assertEqual(build_host.DOWNLOADER_OWNERS, expected)
        self.assertEqual(len(build_host.DOWNLOADER_SOURCES), 6)
        self.assertTrue(expected.isdisjoint(build_host.MANAGER_OWNERS | build_host.PRIMARY_OWNERS))
        for owner in expected:
            self.assertTrue(build_host._source_owner(owner))
            self.assertIn('host/src/' + owner[1:-1] + '.java', build_host.DOWNLOADER_SOURCES.values())
        self.assertFalse(build_host._source_owner(build_host.MANAGER_PREFIX + 'PluginDownloader$Unexpected;'))

    def test_downloader_metadata_restores_markers_and_preserves_compiled_body(self):
        owner = build_host.MANAGER_PREFIX + 'PluginDownloader$download$4$1;'
        header = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        reference = header + '.field final synthetic value:I\n.method public bridge synthetic invoke()I\n    const/4 v0, 0x1\n.end method\n'
        candidate = reference.replace(' synthetic', '').replace(' bridge', '').replace('0x1', '0x2')
        result, record = build_host._restore_manager_smali(candidate, reference, owner)
        self.assertIn('const/4 v0, 0x2', result)
        self.assertNotIn('const/4 v0, 0x1', result)
        self.assertIn('.field final synthetic value:I', result)
        self.assertIn('.method public bridge synthetic invoke()I', result)
        self.assertEqual(record['generatedMethodMarkers'], 1)
        self.assertEqual(record['generatedFieldMarkers'], 1)
        for before, after in [('value:I', 'value:J'), ('final synthetic value', 'synthetic value'),
                              ('public bridge synthetic invoke', 'private bridge synthetic invoke'),
                              ('Ljava/lang/Object;', 'LForeign;')]:
            with self.subTest(change=(before, after)), self.assertRaises(ValueError):
                build_host._restore_manager_smali(candidate.replace(before.replace(' synthetic', '').replace(' bridge', ''),
                                                                     after.replace(' synthetic', '').replace(' bridge', '')),
                                                  reference, owner)

    def test_downloader_result_alias_restores_only_exact_owned_invocations(self):
        owner = build_host.MANAGER_PREFIX + 'PluginDownloader$download$4$2;'
        header = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        issued = 'Lkotlin/Result;->constructor-impl(Ljava/lang/Object;)Ljava/lang/Object;'
        alias = issued.replace('constructor-impl', 'constructor_impl')
        reference = header + '.method public call()V\n    return-void\n.end method\n'
        body = ('    invoke-static {v0}, ' + alias + '\n'
                '    invoke-static/range {v0 .. v0}, ' + alias + '\n'
                '    invoke-static {v0}, LForeign;->constructor_impl(Ljava/lang/Object;)Ljava/lang/Object;\n'
                '    invoke-static {v0}, Lkotlin/Result;->constructor_impl()V\n'
                '    const-string v0, "' + alias + '"\n')
        candidate = reference.replace('    return-void', body + '    return-void')
        reference = candidate.replace('invoke-static {v0}, ' + alias, 'invoke-static {v0}, ' + issued).replace(
            'invoke-static/range {v0 .. v0}, ' + alias, 'invoke-static/range {v0 .. v0}, ' + issued)
        result, record = build_host._restore_manager_smali(candidate, reference, owner)
        self.assertIn('invoke-static {v0}, ' + issued + '\n', result)
        self.assertIn('invoke-static/range {v0 .. v0}, ' + issued + '\n', result)
        self.assertIn('LForeign;->constructor_impl(Ljava/lang/Object;)Ljava/lang/Object;', result)
        self.assertIn('Lkotlin/Result;->constructor_impl()V', result)
        self.assertIn('const-string v0, "' + alias + '"', result)
        self.assertEqual(record['resultConstructorInvocationsRestored'], 2)
        manager = build_host.MANAGER_PREFIX + 'PluginManagerState;'
        untouched, _ = build_host._restore_manager_smali(candidate.replace(owner, manager),
                                                        reference.replace(owner, manager), manager)
        self.assertIn('invoke-static {v0}, ' + alias + '\n', untouched)

    def test_downloader_invocation_gate_detects_owner_and_cross_method_drift(self):
        owner = build_host.MANAGER_PREFIX + 'PluginDownloader;'
        header = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        first = ('.method public first()V\n    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;\n'
                 '    return-void\n.end method\n')
        second = '.method public second()V\n    return-void\n.end method\n'
        reference = header + first + second
        preserved, record = build_host._restore_manager_smali(reference, reference, owner)
        self.assertIn(first, preserved)
        drift = reference.replace('Ljava/lang/Object;->toString', 'Ljava/lang/CharSequence;->toString')
        moved = header + first.replace('first()', 'second()') + second.replace('second()', 'first()')
        for candidate in (drift, moved):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                build_host._restore_manager_smali(candidate, reference, owner)
        self.assertTrue(record['methodInvocationIdentitiesUnchanged'])

    def test_downloader_method_metadata_discards_compile_only_signature_and_throws(self):
        owner = build_host.MANAGER_PREFIX + 'PluginDownloader;'
        header = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        original = ('    .annotation system Ldalvik/annotation/Signature;\n'
                    '        value = {"issued"}\n    .end annotation\n')
        compiled = (original.replace('issued', 'compile-only') +
                    '    .annotation system Ldalvik/annotation/Throws;\n'
                    '        value = {Ljava/lang/Throwable;}\n    .end annotation\n')
        method = '.method public final download()Ljava/lang/Object;\n'
        reference = header + method + original + '    const/4 v0, 0x0\n    return-object v0\n.end method\n'
        candidate = header + method + compiled + '    throw v0\n.end method\n'
        result, _ = build_host._restore_manager_smali(candidate, reference, owner)
        self.assertIn(original, result)
        self.assertNotIn('compile-only', result)
        self.assertNotIn('Ldalvik/annotation/Throws;', result)
        self.assertIn('    throw v0\n', result)
        self.assertNotIn('return-object', result)

    def test_manager_metadata_restoration_keeps_candidate_instructions(self):
        owner = build_host.MANAGER_PREFIX + 'PluginManagerState;'
        header = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        annotation = ('.annotation system Ldalvik/annotation/Signature;\n'
                      '    value = {"issued"}\n.end annotation\n')
        member = '    ' + annotation.replace('\n', '\n    ').rstrip() + '\n'
        reference = (header + annotation + '.field final synthetic value:Ljava/util/List;\n' +
                     member + '.end field\n.method public static synthetic call()I\n' +
                     member + '    const/4 v0, 0x1\n    return v0\n.end method\n')
        candidate = (header + annotation.replace('issued', 'compiled') +
                     '.field final value:Ljava/util/List;\n' + member.replace('issued', 'compiled') +
                     '.end field\n.method public static call()I\n' +
                     member.replace('issued', 'compiled') +
                     '    const/4 v0, 0x2\n    return v0\n.end method\n')
        result, record = build_host._restore_manager_smali(candidate, reference, owner)
        self.assertEqual(result.count('"issued"'), 3)
        self.assertNotIn('"compiled"', result)
        self.assertIn('.field final synthetic value:Ljava/util/List;', result)
        self.assertIn('.method public static synthetic call()I', result)
        self.assertIn('const/4 v0, 0x2', result)
        self.assertNotIn('const/4 v0, 0x1', result)
        self.assertEqual(record['generatedMethodMarkers'], 1)
        self.assertEqual(record['generatedFieldMarkers'], 1)
        self.assertEqual(record['memberAnnotationsRestored'], 2)
        self.assertEqual(record['classAnnotationsRestored'], 1)

    def test_manager_download_alias_uses_complete_identity(self):
        owner = build_host.MANAGER_DOWNLOAD_OWNER
        header = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        alias, issued = build_host.MANAGER_DOWNLOAD_ALIAS, build_host.MANAGER_DOWNLOAD_METHOD
        reference = header + '.method public static ' + issued + '\n.end method\n'
        body = ('    invoke-static {}, ' + owner + '->' + alias + '\n'
                '    invoke-static {}, LForeign;->' + alias + '\n'
                '    invoke-static {}, ' + owner + '->' + alias.split('(', 1)[0] + '()V\n'
                '    const-string v0, "' + alias + '"\n')
        candidate = header + '.method public static ' + alias + '\n' + body + '.end method\n'
        result, record = build_host._restore_manager_smali(candidate, reference, owner)
        self.assertIn('.method public static ' + issued + '\n', result)
        self.assertIn(owner + '->' + issued + '\n', result)
        self.assertIn('LForeign;->' + alias + '\n', result)
        self.assertIn(owner + '->' + alias.split('(', 1)[0] + '()V\n', result)
        self.assertIn('const-string v0, "' + alias + '"', result)
        self.assertEqual(record['methodAliasDeclarations'], 1)
        for bad in (candidate.replace(alias, issued), candidate + candidate,
                    candidate.replace('PluginDownloadProgress;', 'Foreign;'),
                    candidate.replace(alias.split('(', 1)[0], 'other')):
            with self.subTest(candidate=bad), self.assertRaises(ValueError):
                build_host._restore_manager_smali(bad, reference, owner)

    def test_manager_titles_removes_only_pure_implicit_constructor(self):
        owner = build_host.MANAGER_TITLES_OWNER
        header = '.class public abstract ' + owner + '\n.super Ljava/lang/Object;\n'
        method = '.method public static title()V\n    return-void\n.end method\n'
        constructor = ('.method public constructor <init>()V\n    .registers 1\n'
                       '    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n'
                       '    return-void\n.end method\n')
        reference, candidate = header + method, header + constructor + method
        result, record = build_host._restore_manager_smali(candidate, reference, owner)
        self.assertNotIn('<init>', result)
        self.assertIn(method, result)
        self.assertTrue(record['implicitConstructorRemoved'])
        for bad in (reference, candidate + constructor,
                    candidate.replace('    return-void\n.end method\n',
                                      '    const/4 v0, 0x1\n    return-void\n.end method\n', 1),
                    candidate.replace('<init>()V\n    .registers', '<init>(I)V\n    .registers')):
            with self.subTest(candidate=bad), self.assertRaises(ValueError):
                build_host._restore_manager_smali(bad, reference, owner)
        with self.assertRaises(ValueError):
            build_host._restore_manager_smali(candidate, candidate, owner)

    def test_manager_metadata_rejects_non_generated_declaration_drift(self):
        owner = build_host.MANAGER_PREFIX + 'PluginManagerState;'
        reference = ('.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
                     '.field private final value:I = 0x1\n'
                     '.method public final call()I\n    const/4 v0, 0x1\n.end method\n')
        changes = (('private final value', 'public final value'), ('value:I', 'value:J'),
                   ('= 0x1', '= 0x2'), ('public final call', 'public static call'),
                   ('Ljava/lang/Object;', 'LForeign;'), ('call()', 'other()'))
        for old, new in changes:
            with self.subTest(change=(old, new)), self.assertRaises(ValueError):
                build_host._restore_manager_smali(reference.replace(old, new), reference, owner)
        with self.assertRaises(ValueError):
            build_host._restore_manager_smali(reference, reference, 'LForeign;')
        unexpected = ('.annotation runtime LForeign;\n.end annotation\n' + reference)
        with self.assertRaises(ValueError):
            build_host._restore_manager_smali(reference, unexpected, owner)

    def test_bootstrap_names_restore_full_identities_and_owned_calls_only(self):
        aliases = build_host.BOOTSTRAP_METHOD_NAMES
        self.assertEqual(len(aliases), 4)
        self.assertTrue(all(alias.split('(', 1)[0] == issued.split('(', 1)[0].replace('-', '_')
                            and alias.split('(', 1)[1] == issued.split('(', 1)[1]
                            for alias, issued in aliases.items()))
        alias, issued = next(iter(aliases.items()))
        declarations = ''.join('.method public static ' + name + '\n.end method\n' for name in aliases)
        overload = alias.split('(', 1)[0] + '()V'
        body = ('    invoke-static {}, ' + build_host.BOOTSTRAP_OWNER + '->' + alias + '\n'
                '    invoke-static {}, LForeign;->' + alias + '\n'
                '    invoke-static {}, ' + build_host.BOOTSTRAP_OWNER + '->' + overload + '\n'
                '    const-string v0, "' + build_host.BOOTSTRAP_OWNER + '->' + alias + '"\n')
        result, count = build_host._restore_bootstrap_names(declarations + body, build_host.BOOTSTRAP_OWNER)
        self.assertEqual(count, 5)
        for original in aliases.values():
            self.assertIn('.method public static ' + original + '\n', result)
        self.assertIn(build_host.BOOTSTRAP_OWNER + '->' + issued + '\n', result)
        self.assertIn('LForeign;->' + alias + '\n', result)
        self.assertIn(build_host.BOOTSTRAP_OWNER + '->' + overload + '\n', result)
        self.assertIn('const-string v0, "' + build_host.BOOTSTRAP_OWNER + '->' + alias + '"', result)
        nested, count = build_host._restore_bootstrap_names(body, build_host.BOOTSTRAP_OWNER[:-1] + '$Entry;')
        self.assertEqual(count, 1)
        self.assertIn(build_host.BOOTSTRAP_OWNER + '->' + issued + '\n', nested)

    def test_bootstrap_names_reject_missing_duplicate_bad_descriptor_and_foreign_scope(self):
        declarations = ''.join('.method public static ' + name + '\n.end method\n'
                               for name in build_host.BOOTSTRAP_METHOD_NAMES)
        for text in ('', declarations + declarations, declarations.replace('(Ljava/io/File;', '(Ljava/lang/Object;')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                build_host._restore_bootstrap_names(text, build_host.BOOTSTRAP_OWNER)
        for owner in ('LForeign;', build_host.INSTALLER_OWNER, build_host.BOOTSTRAP_IA_OWNER):
            with self.subTest(owner=owner), self.assertRaises(ValueError):
                build_host._restore_bootstrap_names(declarations, owner)

    def test_bootstrap_ia_restores_staged_constructor_descriptor_only(self):
        alias = '<init>(' + build_host.BOOTSTRAP_IA_ALIAS + ')V'
        issued = '<init>(' + build_host.BOOTSTRAP_IA_OWNER + ')V'
        declaration = '.method public constructor ' + alias + '\n.end method\n'
        body = ('    invoke-direct {v0, v1}, ' + build_host.BOOTSTRAP_STAGED_OWNER + '->' + alias + '\n'
                '    invoke-direct {v0, v1}, LForeign;->' + alias + '\n'
                '    const-string v0, "' + alias + '"\n')
        result, count = build_host._restore_bootstrap_names(declaration + body, build_host.BOOTSTRAP_STAGED_OWNER)
        self.assertEqual(count, 2)
        self.assertIn('.method public constructor ' + issued + '\n', result)
        self.assertIn(build_host.BOOTSTRAP_STAGED_OWNER + '->' + issued + '\n', result)
        self.assertIn('LForeign;->' + alias + '\n', result)
        self.assertIn('const-string v0, "' + alias + '"', result)
        with self.assertRaises(ValueError):
            build_host._restore_bootstrap_names(declaration + declaration, build_host.BOOTSTRAP_STAGED_OWNER)

    def test_bootstrap_null_check_cast_restores_exact_marker_type(self):
        alias, issued = build_host.BOOTSTRAP_IA_ALIAS, build_host.BOOTSTRAP_IA_OWNER
        declarations = ''.join('.method public static ' + name + '\n.end method\n'
                               for name in build_host.BOOTSTRAP_METHOD_NAMES)
        body = ('    const/4 v2, 0x0\n'
                '    check-cast v2, ' + alias + '\n'
                '    check-cast p1, ' + alias + '  # marker\n'
                '    check-cast v3, ' + alias[:-1] + '$Other;\n'
                '    const-string v0, "' + alias + '"\n'
                '    # check-cast v2, ' + alias + '\n')
        result, count = build_host._restore_bootstrap_names(declarations + body, build_host.BOOTSTRAP_OWNER)
        self.assertEqual(count, 6)
        self.assertIn('    check-cast v2, ' + issued + '\n', result)
        self.assertIn('    check-cast p1, ' + issued + '  # marker\n', result)
        for line in body.splitlines()[3:]:
            self.assertIn(line + '\n', result)
        with self.assertRaises(ValueError):
            build_host._restore_bootstrap_names(body, 'LForeign;')

    def test_bootstrap_type_gate_checks_both_actual_dex_reference_tables(self):
        alias, issued = build_host.BOOTSTRAP_IA_ALIAS, build_host.BOOTSTRAP_IA_OWNER
        primary = {'symbols': {'C|' + issued + '|0|Ljava/lang/Object;|'},
                   'references': {'C|' + issued}, 'strings': [alias]}
        secondary = {'symbols': set(), 'references': set(), 'strings': []}
        record = build_host._verify_bootstrap_type_references(primary, secondary)
        self.assertTrue(record['temporaryAliasAbsent'])
        self.assertTrue(record['originalMarkerDefinedInPrimary'])
        for table in ('primary', 'secondary'):
            before = dict(primary, references=primary['references'] | {'C|' + alias}) if table == 'primary' else primary
            after = dict(secondary, references={'C|' + alias}) if table == 'secondary' else secondary
            with self.subTest(table=table), self.assertRaises(ValueError):
                build_host._verify_bootstrap_type_references(before, after)
        with self.assertRaises(ValueError):
            build_host._verify_bootstrap_type_references(dict(primary, symbols=set()), secondary)
        with self.assertRaises(ValueError):
            build_host._verify_bootstrap_type_references(primary, dict(secondary, symbols=primary['symbols']))

    def test_bootstrap_inner_metadata_restores_only_original_public_marker(self):
        owner = build_host.BOOTSTRAP_STAGED_OWNER
        declaration = '.class final ' + owner + '\n'
        annotation = ('.annotation system Ldalvik/annotation/InnerClass;\n'
                      '    accessFlags = 0x19\n    name = "Staged"\n.end annotation')
        reference = declaration + annotation
        candidate = declaration + annotation.replace('0x19', '0x18')
        self.assertEqual(build_host._restore_bootstrap_inner_flags(candidate, reference, owner), reference)
        for bad in (candidate.replace('0x18', '0x1a'), candidate.replace('"Staged"', '"Other"'), declaration):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build_host._restore_bootstrap_inner_flags(bad, reference, owner)

    def test_generated_markers_preserve_candidate_instructions(self):
        reference = '.method public static synthetic call()I\n    const/4 v0, 0x1\n.end method\n'
        candidate = '.method public static call()I\n    const/4 v0, 0x2\n.end method\n'
        result, count = build_host._restore_generated_flags(candidate, reference)
        self.assertEqual(count, 1)
        self.assertIn('.method public static synthetic call()I', result)
        self.assertIn('const/4 v0, 0x2', result)
        self.assertNotIn('const/4 v0, 0x1', result)

    def test_generated_marker_repair_rejects_access_or_identity_drift(self):
        reference = '.method public static synthetic call()I\n.end method\n'
        for candidate in (reference.replace('public', 'private'),
                          reference.replace('call()', 'other()'), reference + reference):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                build_host._restore_generated_flags(candidate, reference)

    def test_installer_gate_requires_target_origins(self):
        with tempfile.TemporaryDirectory(prefix='kore-installer-gate-') as temporary:
            root = Path(temporary)
            reports = root / 'reports'
            reports.mkdir()
            ctx = SimpleNamespace(work=root, root=root, inputs={}, tools={}, libraries={},
                                  archive=root / 'archive', dex2jarLibraries=root / 'jars')
            result = dict(status='PASS', differentialMatch=True, referenceExpectationsMatch=True,
                          caseCount=1, assertionCount=1, targetOriginsVerified=False)
            (reports / 'installer.json').write_text(json.dumps(result))
            with patch.object(build_host, '_run', return_value=''), self.assertRaises(ValueError):
                build_host._module_regression(ctx, b'reference', b'candidate', reports, 'installer')

    def test_runtime_bootstrap_and_manager_gates_require_target_origins(self):
        with tempfile.TemporaryDirectory(prefix='kore-runtime-gate-') as temporary:
            root = Path(temporary)
            reports = root / 'reports'
            reports.mkdir()
            ctx = SimpleNamespace(work=root, root=root, inputs={}, tools={}, libraries={},
                                  archive=root / 'archive', dex2jarLibraries=root / 'jars')
            result = dict(status='PASS', differentialMatch=True, referenceExpectationsMatch=True,
                          caseCount=1, assertionCount=1, targetOriginsVerified=False)
            for name in ('runtime', 'bootstrap', 'manager'):
                (reports / (name + '.json')).write_text(json.dumps(result))
                with self.subTest(module=name), patch.object(build_host, '_run', return_value=''), self.assertRaises(ValueError):
                    build_host._module_regression(ctx, b'reference', b'candidate', reports, name)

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
            'C|Lcom/koreplay/plugins/open/Unrelated;|1|Ljava/lang/Object;|',
        }
        self.assertEqual(len(build_host._non_source_symbols(symbols)), 1)

    def test_compatibility_scope_is_exact_and_keeps_primary_guard_helper(self):
        self.assertTrue(build_host._source_owner(build_host.COMPAT_OWNER))
        self.assertTrue(build_host._source_owner(build_host.CACHE_OWNER))
        for owner in ('Lcom/github/tvbox/osc/mobile/plugins/manager/PluginCompatibilityExtra;',
                      'Lcom/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility$checkGuard$guard$1;',
                      'Ljava/io/BufferedReader;'):
            with self.subTest(owner=owner):
                self.assertFalse(build_host._source_owner(owner))
        symbols = {
            'C|' + build_host.COMPAT_OWNER + '|17|Ljava/lang/Object;|',
            'C|' + build_host.CACHE_OWNER + '|17|Ljava/util/LinkedHashMap;|',
            'M|LUnrelated;->mustStay()V|1',
        }
        self.assertEqual(build_host._non_source_symbols(symbols), {'M|LUnrelated;->mustStay()V|1'})

    def test_open_plugin_scope_is_exact(self):
        for owner in build_host.COMPILED_OWNERS | {build_host.CACHE_OWNER}:
            self.assertTrue(build_host._source_owner(owner), owner)
        for owner in (build_host.LOADER_OWNER[:-1] + '$Unexpected;',
                      build_host.CATALOG_OWNER[:-1] + '$Unexpected;',
                      'Lcom/koreplay/plugins/open/OpenPluginCatalogExtra;'):
            self.assertFalse(build_host._source_owner(owner), owner)
        self.assertEqual(len(build_host.COMPILED_OWNERS), 9)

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


class ScreenBackendTests(unittest.TestCase):
    def _fixture(self, root, omit=None):
        checkout = Path(__file__).resolve().parents[1]
        groups = {'primary': build_host.SCREEN_PRIMARY_OWNERS,
                  'secondary': build_host.SCREEN_SECONDARY_OWNERS}
        for group, owners in groups.items():
            for owner in owners:
                relative = Path(group) / (owner[1:-1] + '.smali')
                source = checkout / 'host/smali-screen' / relative
                target = root / 'trees' / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                if owner != omit:
                    current = root / 'host/smali-screen' / relative
                    current.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, current)
            other = root / 'trees' / group / 'Unrelated.smali'
            other.write_text('.class public LUnrelated;\n.super Ljava/lang/Object;\n')
        return groups

    def test_screen_inventory_keeps_original_one_plus_four_partitions(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-screen-unit-') as temporary:
            root = Path(temporary)
            groups = self._fixture(root)
            found = build_host._screen_source_files(root)
            self.assertEqual({name: set(files) for name, files in found.items()}, groups)
            self.assertEqual([len(found[name]) for name in ('primary', 'secondary')], [1, 4])
            self.assertEqual(len(build_host.SCREEN_SOURCES), 5)
            self.assertFalse((groups['primary'] | groups['secondary']) & build_host.HOST2_JAVA_OWNERS)

    def test_screen_inventory_rejects_missing_extra_and_wrong_partition_files(self):
        owner = sorted(build_host.SCREEN_SECONDARY_OWNERS)[0]
        with tempfile.TemporaryDirectory(prefix='rev-kore-screen-unit-') as temporary:
            base = Path(temporary)
            for mode in ('missing', 'extra', 'wrong-partition'):
                with self.subTest(mode=mode):
                    root = base / mode
                    self._fixture(root, omit=owner if mode != 'extra' else None)
                    if mode != 'missing':
                        source = root / 'trees/secondary' / (owner[1:-1] + '.smali')
                        target = root / 'host/smali-screen/primary' / (owner[1:-1] + '.smali')
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(source, target)
                    with self.assertRaisesRegex(ValueError, 'file set differs'):
                        build_host._screen_source_files(root)

    def test_screen_inventory_rejects_wrong_owner_and_duplicate_class(self):
        owner = sorted(build_host.SCREEN_PRIMARY_OWNERS)[0]
        with tempfile.TemporaryDirectory(prefix='rev-kore-screen-unit-') as temporary:
            root = Path(temporary)
            self._fixture(root)
            source = root / 'host/smali-screen/primary' / (owner[1:-1] + '.smali')
            original = source.read_text()
            for changed in (original.replace(owner, 'LWrong;', 1), original + '\n.class public LOther;\n'):
                with self.subTest(duplicate=changed.endswith('LOther;\n')):
                    source.write_text(changed)
                    with self.assertRaisesRegex(ValueError, 'wrong or duplicate class'):
                        build_host._screen_source_files(root)

    def test_screen_staging_rejects_declaration_and_annotation_drift(self):
        owner = build_host.MANAGER_PREFIX + 'PluginManagerScreenKt;'
        with tempfile.TemporaryDirectory(prefix='rev-kore-screen-unit-') as temporary:
            root = Path(temporary)
            self._fixture(root)
            source = root / 'host/smali-screen/secondary' / (owner[1:-1] + '.smali')
            original = source.read_text()
            variants = (original.replace('.field private static allPlugins:', '.field public static allPlugins:', 1),
                        original.replace('.super Ljava/lang/Object;', '.super Ljava/lang/Object;\n.annotation runtime LChanged;\n.end annotation', 1))
            for changed in variants:
                self.assertNotEqual(changed, original)
                source.write_text(changed)
                with self.assertRaisesRegex(ValueError, 'declaration or annotation differs'):
                    build_host._stage_screen_sources(root, root / 'trees/secondary', 'secondary')

    def test_screen_staging_rejects_target_classes_in_wrong_dex(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-screen-unit-') as temporary:
            root = Path(temporary)
            self._fixture(root)
            with self.assertRaisesRegex(ValueError, 'wrong DEX'):
                build_host._stage_screen_sources(root, root / 'trees/secondary', 'primary')

    def test_screen_current_method_body_is_assembled_and_read_back(self):
        import build
        settings = build.load_settings()
        owner = build_host.MANAGER_PREFIX + 'PluginManagerScreenKt;'
        with tempfile.TemporaryDirectory(prefix='rev-kore-screen-unit-') as temporary:
            root = Path(temporary)
            groups = self._fixture(root)
            source = root / 'host/smali-screen/secondary' / (owner[1:-1] + '.smali')
            original = source.read_text()
            instruction = 'const-wide/32 v0, 0x100000'
            self.assertEqual(original.count(instruction), 1)
            changed = original.replace(instruction, 'const-wide/32 v0, 0x100001', 1)
            source.write_text(changed)
            for group, owners in groups.items():
                tree = root / 'trees' / group
                other_before = (tree / 'Unrelated.smali').read_bytes()
                record = build_host._stage_screen_sources(root, tree, group)
                self.assertTrue(record['currentSourceBytesStaged'] and record['otherSmaliUnchanged'])
                self.assertEqual((tree / 'Unrelated.smali').read_bytes(), other_before)
                dex, readback = root / (group + '.dex'), root / (group + '-readback')
                for command in ([str(settings['tools']['smali']), 'assemble', str(tree), '-o', str(dex), '-j', '1'],
                                [str(settings['tools']['baksmali']), 'disassemble', str(dex), '-o', str(readback), '-j', '2']):
                    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                    self.assertEqual(result.returncode, 0, result.stdout)
                for target_owner in owners:
                    path = target_owner[1:-1] + '.smali'
                    self.assertEqual(build_host._screen_contract((tree / path).read_text(), target_owner),
                                     build_host._screen_contract((readback / path).read_text(), target_owner))
                if group == 'secondary':
                    actual = (readback / (owner[1:-1] + '.smali')).read_text()
                    self.assertIn('const-wide/32 v0, 0x100001', actual)
                    self.assertNotIn(instruction, actual)
                    self.assertEqual(record['sources'][source.relative_to(root).as_posix()]['sha256'], build_host._file_sha(source))

    def test_screen_actual_dex_declaration_gate_rejects_partition_and_member_drift(self):
        groups = (build_host.SCREEN_PRIMARY_OWNERS, build_host.SCREEN_SECONDARY_OWNERS)
        before = [{'symbols': {'C|' + owner + '|1|Ljava/lang/Object;|' for owner in owners} |
                              {'M|' + owner + '->call()V|2' for owner in owners}} for owners in groups]
        result = build_host._verify_screen_declarations(before[0], before[0], before[1], before[1])
        self.assertTrue(result['allDeclarationsUnchanged'] and result['originalDexPartitionsPreserved'])
        moved = next(iter(groups[1]))
        with self.assertRaisesRegex(ValueError, 'partition differs'):
            build_host._verify_screen_declarations(before[0], {'symbols': before[0]['symbols'] | {'C|' + moved + '|1|Ljava/lang/Object;|'}}, before[1], before[1])
        removed = next(row for row in before[1]['symbols'] if row.startswith('M|'))
        with self.assertRaisesRegex(ValueError, 'declarations differ'):
            build_host._verify_screen_declarations(before[0], before[0], before[1], {'symbols': before[1]['symbols'] - {removed}})

    def test_screen_regression_gate_checks_both_dex_inputs_and_complete_selection(self):
        blobs = (b'reference-secondary', b'candidate-secondary', b'reference-primary', b'candidate-primary')
        report = dict(status='PASS', differentialMatch=True, referenceExpectationsMatch=True,
                      caseCount=127, assertionCount=514, targetOriginsVerified=True,
                      fullClassSelectionVerified=True, targetMethodsSliced=False,
                      targetMethodCounts={'reference': 173, 'candidate': 173},
                      targetFieldCounts={'reference': 28, 'candidate': 28},
                      targetClassOrigins={side: {str(n): 'actual.jar' for n in range(5)} for side in ('reference', 'candidate')},
                      commands=[])
        keys = ('referenceDexSha256', 'candidateDexSha256', 'referencePrimaryDexSha256', 'candidatePrimaryDexSha256')
        report.update({key: build_host._sha(data) for key, data in zip(keys, blobs)})
        variants = [('valid', {}), ('origins', {'targetOriginsVerified': False}),
                    ('sliced', {'targetMethodsSliced': True}), ('selection', {'fullClassSelectionVerified': False}),
                    ('methods', {'targetMethodCounts': {'reference': 173, 'candidate': 172}}),
                    ('fields', {'targetFieldCounts': {'reference': 28, 'candidate': 27}})]
        variants.extend((key, {key: 'wrong'}) for key in keys)
        with tempfile.TemporaryDirectory(prefix='rev-kore-screen-unit-') as temporary:
            for mode, changes in variants:
                with self.subTest(mode=mode):
                    work = Path(temporary) / mode
                    reports = work / 'reports'
                    (work / 'screen-regression/logs').mkdir(parents=True)
                    reports.mkdir()
                    current = dict(report, **changes)
                    (reports / 'screen.json').write_text(json.dumps(current))
                    ctx = SimpleNamespace(work=work, root=work, inputs={}, tools={}, libraries={},
                                          archive=work / 'archive', dex2jarLibraries=work / 'jars')
                    with patch.object(build_host, '_run', return_value='') as run:
                        if changes:
                            with self.assertRaises(ValueError):
                                build_host._module_regression(ctx, blobs[0], blobs[1], reports, 'screen',
                                                             reference_primary_dex=blobs[2], candidate_primary_dex=blobs[3])
                        else:
                            build_host._module_regression(ctx, blobs[0], blobs[1], reports, 'screen',
                                                         reference_primary_dex=blobs[2], candidate_primary_dex=blobs[3])
                            args = run.call_args.args[1]
                            for flag, data in zip(('--reference-primary-dex', '--candidate-primary-dex'), blobs[2:]):
                                self.assertEqual(Path(args[args.index(flag) + 1]).read_bytes(), data)
                            self.assertTrue((reports / 'screen-logs').is_dir())
                    with self.assertRaisesRegex(ValueError, 'both primary DEX'):
                        build_host._module_regression(ctx, blobs[0], blobs[1], reports, 'screen')


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Version migration must produce an encodable instruction, not only a new value."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch
import importlib.util

from tools import build_host20 as host20


class BootstrapVersionTests(unittest.TestCase):
    SOURCE = '''.class public Lfixture/Bootstrap;
.super Ljava/lang/Object;
.method public static install(Landroid/content/Context;)V
    .registers 3
    const-wide/16 v0, 0x2719
    const-string v2, ":10009"
    return-void
.end method
'''

    def test_promotes_short_version_operand(self):
        patched, changes = host20.patch_bootstrap_version(self.SOURCE)
        self.assertIn('const-wide/32 v0, 0xf59b1', patched)
        self.assertIn('":1006001"', patched)
        self.assertEqual(changes, {'versionCheck': 1, 'hostStamp': 1})
        self.assertEqual(patched.replace('const-wide/32 v0, 0xf59b1', 'const-wide/16 v0, 0x2719')
                         .replace('":1006001"', '":10009"'), self.SOURCE)

    def test_real_assembler_emits_promoted_version(self):
        patched, _ = host20.patch_bootstrap_version(self.SOURCE)
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-version-test-') as temp:
            root = Path(temp)
            source, output = root / 'Bootstrap.smali', root / 'classes.dex'
            source.write_text(patched)
            run = subprocess.run(['/usr/bin/smali', 'assemble', str(source), '-o', str(output), '-j', '1'],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertTrue(output.is_file(), run.stdout + run.stderr)
            self.assertEqual(output.read_bytes()[:4], b'dex\n')

    def test_missing_or_ambiguous_version_is_rejected(self):
        with self.assertRaises(ValueError):
            host20.patch_bootstrap_version(self.SOURCE.replace('0x2719', '0x271a'))
        with self.assertRaises(ValueError):
            host20.patch_bootstrap_version(self.SOURCE.replace('    return-void',
                                           '    const-wide/16 v0, 0x2719\n    return-void'))


class PublicAbiTests(unittest.TestCase):
    def test_reference_gate_rejects_stale_manager_constructor(self):
        owner = host20.host.MANAGER_PREFIX + 'PluginManagerState;'
        old, new = 'M|' + owner + '-><init>()V', 'M|' + owner + '-><init>(Z)V'
        before = {'classes.dex': {'symbols': {new + '|65537'}, 'references': {new}}}
        after = {'classes.dex': {'symbols': {new + '|65537'}, 'references': {new, old}}}
        with self.assertRaises(ValueError):
            host20.check_migrated_references(before, after)
        after['classes.dex']['references'].remove(old)
        self.assertTrue(host20.check_migrated_references(before, after)['noNewUnresolvedManagerReferences'])

    def test_semantic_comparison_normalizes_offsets_but_retains_flow_and_literals(self):
        source = '''.class public Lfixture/Flow;
.super Ljava/lang/Object;
.method public static flow()V
    .registers 2
    const/4 v0, 0x0
    :try_start_2
    const-string v1, ":literal"
    if-eqz v0, :cond_10
    :try_end_8
    .catch Ljava/lang/Exception; {:try_start_2 .. :try_end_8} :catch_b
    goto :cond_10
    :catch_b
    move-exception v1
    :cond_10
    return-void
.end method
'''
        renamed = source.replace('try_start_2', 'try_start_4').replace('try_end_8', 'try_end_a').replace(
            'catch_b', 'catch_d').replace('cond_10', 'cond_12')
        self.assertTrue(host20.smali_semantics_equal(source, renamed))
        self.assertFalse(host20.smali_semantics_equal(source, source.replace('if-eqz v0, :cond_10',
                                                                            'if-eqz v0, :catch_b')))
        self.assertFalse(host20.smali_semantics_equal(source, source.replace('} :catch_b', '} :cond_10')))
        self.assertFalse(host20.smali_semantics_equal(source, source.replace('":literal"', '":changed"')))
        self.assertFalse(host20.smali_semantics_equal(source, source.replace('.registers 2', '.registers 3')))

    def test_full_delta_is_retained_and_missing_method_rejected(self):
        before = {'C|Lfixture/Manager;|1', 'M|Lfixture/Manager;->open(Z)V|9', 'M|Lfixture/Manager;->close()V|1'}
        after = {'C|Lfixture/Manager;|1', 'M|Lfixture/Manager;->close()V|1', 'M|Lfixture/Manager;->open()V|9'}
        delta = host20.public_abi_delta(before, after)
        self.assertEqual(delta['missing'], ['M|Lfixture/Manager;->open(Z)V|9'])
        self.assertEqual(delta['added'], ['M|Lfixture/Manager;->open()V|9'])
        with self.assertRaises(ValueError):
            host20.validate_public_abi(before, after)

    def test_additions_do_not_hide_an_access_flag_change(self):
        before = {'C|Lfixture/Manager;|1', 'M|Lfixture/Manager;->open()V|9'}
        after = {'C|Lfixture/Manager;|1', 'M|Lfixture/Manager;->open()V|1', 'M|Lfixture/Manager;->extra()V|9'}
        with self.assertRaises(ValueError):
            host20.validate_public_abi(before, after)


class Phase1SourceTests(unittest.TestCase):
    def test_refresh_hook_changes_only_failure_argument_and_default_mask(self):
        source = ('.class public Lfixture/Manager;\n.super Ljava/lang/Object;\n'
                  '.method public final refreshInstalled(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;\n'
                  '    .registers 22\n    const/16 v15, 0x1fc\n'
                  '    move-object v2, v6\n    const/4 v11, 0x0\n'
                  '    invoke-static/range {v2 .. v16}, ' + host20.host.MANAGER_PREFIX + 'PluginManagerState;->copy$default()V\n'
                  '    const/4 v11, 0x0\n'
                  '    return-object v2\n.end method\n')
        result = host20.patch_manager_refresh(source)
        self.assertIn('const/16 v15, 0xfc', result)
        self.assertLess(result.index('move-object v2, v6'), result.index('->getFailures()'))
        self.assertEqual(result.count('->failures(Ljava/util/Map;)Ljava/util/Map;'), 1)
        self.assertEqual(result.count('    const/4 v11, 0x0\n'), 1)
        with self.assertRaises(ValueError):
            host20.patch_manager_refresh(result)
        with self.assertRaises(ValueError):
            host20.patch_manager_refresh(source.replace('v15, 0x1fc', 'v15, 0xfff'))

    def test_downloader_adoption_retains_official_body_and_declarations(self):
        owner = 'Lfixture/Downloader;'
        source = '.class public final ' + owner + '\n.super Ljava/lang/Object;\n'
        old, new = source + '# old callback\n', source + '# async callback\n'
        symbols = {'C|' + owner + '|17', 'M|' + owner + '->cancel()V|1', 'M|Lfixture/Other;->own()V|1'}
        official_symbols = {'C|' + owner + '|17', 'M|' + owner + '->cancel(Z)V|1'}
        overlay = {owner: old, 'Lfixture/Other;': 'unchanged'}
        with patch.object(host20.host, 'DOWNLOADER_OWNERS', {owner}):
            actual, hashes = host20.preserve_official_downloaders(overlay, symbols, {owner: new}, official_symbols)
            self.assertEqual(overlay, {owner: new, 'Lfixture/Other;': 'unchanged'})
            self.assertEqual(actual, official_symbols | {'M|Lfixture/Other;->own()V|1'})
            self.assertEqual(hashes, {owner: host20.probe.digest(new.encode())})
            with self.assertRaises(ValueError):
                host20.preserve_official_downloaders(overlay, symbols, {}, official_symbols)
            with self.assertRaises(ValueError):
                host20.preserve_official_downloaders(overlay, symbols, {owner: new.replace('final ', '')}, official_symbols)

    def test_staged_sources_compile_and_execute_normalization(self):
        settings = host20.driver.load_settings(manifest=host20.ROOT / 'tools/build-inputs20.json')
        sources = host20.probe.source_inventory()
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-source-test-') as temp:
            root = Path(temp)
            staged = root / 'source'
            changes = host20.stage_host20_sources(staged, sources)
            self.assertEqual(set(changes), {host20.host.INSTALLER_SOURCE, host20.host.COMPAT_SOURCE,
                                           host20.host.SOURCE_MODULES['pluginCatalog']})
            self.assertTrue(all(row['inputSha256'] != row['stagedSha256'] for row in changes.values()))
            self.assertEqual(host20.probe.source_inventory(), sources)
            stubs = root / 'stubs'
            host20.host._write_stubs(stubs)
            shutil.copytree(staged / 'host/compile-stubs', stubs, dirs_exist_ok=True)

            def run(args):
                result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            stub_classes, classes = root / 'stub-classes', root / 'classes'
            run([settings['tools']['javac'], '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-cp', settings['tools']['android'], '-d', stub_classes, *sorted(stubs.rglob('*.java'))])
            stub_jar = root / 'stubs.jar'
            with zipfile.ZipFile(stub_jar, 'w') as archive:
                for path in sorted(stub_classes.rglob('*.class')):
                    archive.write(path, path.relative_to(stub_classes).as_posix())
            run([settings['tools']['javac'], '-source', '8', '-target', '8', '-encoding', 'UTF-8',
                 '-bootclasspath', os.pathsep.join(map(str, (stub_jar, settings['tools']['android']))),
                 '-cp', stub_jar, '-d', classes,
                 staged / host20.host.INSTALLER_SOURCE, staged / host20.host.COMPAT_SOURCE,
                 staged / host20.host.SOURCE_MODULES['playerBridge']])
            module = root / 'production.jar'
            with zipfile.ZipFile(module, 'w') as archive:
                for path in sorted(classes.rglob('*.class')):
                    archive.write(path, path.relative_to(classes).as_posix())
            dex_dir = root / 'dex'
            dex_dir.mkdir()
            run([settings['tools']['d8'], '--min-api', '26', '--lib', settings['tools']['android'],
                 '--classpath', stub_jar, '--output', dex_dir, module])
            from loguru import logger
            logger.remove()
            from androguard.core.dex import DEX
            installer = DEX((dex_dir / 'classes.dex').read_bytes()).get_class(host20.host.INSTALLER_OWNER)
            for method in installer.get_methods():
                if method.get_name() in {'install', 'uninstall'}:
                    self.assertEqual(method.get_access_flags(), 0x20011)
                    opcodes = [row.get_name() for row in method.get_instructions()]
                    self.assertEqual(opcodes.count('monitor-enter'), 1)
                    self.assertGreaterEqual(opcodes.count('monitor-exit'), 2)
            # decode() has no cache dependency; supply only a benign constructor for class initialization.
            cache = root / 'PluginCompatibility$decoded$1.java'
            cache.write_text('package com.github.tvbox.osc.mobile.plugins.manager;\n'
                             'public class PluginCompatibility$decoded$1 extends java.util.LinkedHashMap {}\n')
            harness = root / 'Host20Harness.java'
            harness.write_text('''import com.github.tvbox.osc.mobile.plugins.manager.PluginCompatibility;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import java.lang.reflect.Modifier;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.zip.GZIPOutputStream;
import java.io.ByteArrayOutputStream;
public class Host20Harness {
    public static void main(String[] args) throws Exception {
        PluginCompatibility checker = PluginCompatibility.INSTANCE;
        String[][] cases = {
            {"M|Lx;->f()V|25", "M|Lx;->f()V|9"},
            {"M|Lx;->f()V|57", "M|Lx;->f()V|41"},
            {"M|Lx;->f()V|+025", "M|Lx;->f()V|9"},
            {"M|Lx;->f()V|-1", "M|Lx;->f()V|-17"},
            {"M|Lx;->f()V|٢٥", "M|Lx;->f()V|9"}
        };
        for (String[] row : cases) assert checker.canonicalSymbol(row[0]).equals(row[1]) : row[0];
        String[] unchanged = {"", "M|", "M|25", "M|Lx;->f()V", "M|Lx;->f()V|", "M|Lx;->f()V|17",
            "M|Lx;->f()V|9", "M|Lx;->f()V| 25", "M|Lx;->f()V|0x19", "M|Lx;->f()V|2147483648",
            "M|Lx;->f()V|-2147483649", "M|Lx;->f()V|+", "C|Lx;|25", "F|Lx;->f:I|25", "R|25"};
        for (String symbol : unchanged) assert checker.canonicalSymbol(symbol).equals(symbol) : symbol;
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (GZIPOutputStream gzip = new GZIPOutputStream(bytes)) {
            gzip.write("M|Lx;->f()V|25\\nM|Lx;->f()V|9\\n\\nF|Lx;->f:I|25\\n".getBytes(StandardCharsets.UTF_8));
        }
        String packed = Base64.getEncoder().encodeToString(bytes.toByteArray());
        Set expected = new HashSet(Arrays.asList("M|Lx;->f()V|9", "F|Lx;->f:I|25"));
        assert checker.decode(packed).equals(expected);
        assert Modifier.isSynchronized(PluginPackageInstaller.class.getMethod("install",
            android.content.Context.class, android.net.Uri.class).getModifiers());
        assert Modifier.isSynchronized(PluginPackageInstaller.class.getMethod("uninstall",
            android.content.Context.class, String.class).getModifiers());
    }
}
''')
            classpath = os.pathsep.join(map(str, (classes, settings['libraries']['kotlin'], stub_jar,
                                                  settings['tools']['android'])))
            run([settings['tools']['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', classpath,
                 '-d', classes, cache, harness])
            run([settings['tools']['java'], '-ea', '-cp', classpath, 'Host20Harness'])

    def test_staged_catalog_preserves_metadata_groups_order_and_failures(self):
        import patch_catalog
        fixture_path = host20.ROOT / 'mpv-channel/open-plugins/tests/catalog_check.py'
        spec = importlib.util.spec_from_file_location('host20_catalog_fixture', fixture_path)
        fixtures = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixtures)
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-catalog-test-') as temp:
            root = Path(temp)
            staged = root / 'source'
            host20.stage_host20_sources(staged, host20.probe.source_inventory())
            build = root / 'catalog'
            with patch.object(patch_catalog, 'HERE', staged / 'mpv-channel/open-plugins'):
                emitted = patch_catalog.compile_bridge(build)
            expected = {owner[1:-1] + '.smali' for owner in host20.host.COMPILED_OWNERS
                        if owner.startswith(host20.host.CATALOG_OWNER[:-1])}
            self.assertEqual(set(emitted), expected)
            anchor = '            // Stable path stats normally hit cache; refresh explicitly invalidates even same-stamp replacement.'
            checks = '''            eq(OpenPluginCatalog.group("mpv"), "播放引擎", "build20 metadata group");
            eq(OpenPluginCatalog.group("rt"), "运行环境", "build20 custom runtime group");
            eq(OpenPluginCatalog.group("unknown"), "其他插件", "build20 unknown category");
            eq(OpenPluginCatalog.group("unseen"), "其他插件", "build20 failure-only category");
            eq(OpenPluginCatalog.groupTitles(), Arrays.asList("界面","运行环境","播放引擎","扩展功能","其他插件"), "build20 group inventory");
            check(OpenPluginCatalog.orderKey("media3").compareTo(OpenPluginCatalog.orderKey("mpv")) < 0, "build20 displayOrder");
            check(OpenPluginCatalog.orderKey("aa").compareTo(OpenPluginCatalog.orderKey("bb")) < 0, "build20 tie by id");
            File low = archive(dir, "low", "{\\"pluginId\\":\\"low\\",\\"category\\":\\"player\\",\\"displayOrder\\":-2147483648}");
            File high = archive(dir, "high", "{\\"pluginId\\":\\"high\\",\\"category\\":\\"player\\",\\"displayOrder\\":2147483647}");
            OpenPluginCatalog.remember(Arrays.asList(plugin("low",false,"low","",low),plugin("high",false,"high","",high)));
            check(OpenPluginCatalog.orderKey("low").compareTo(OpenPluginCatalog.orderKey("mpv")) < 0, "build20 minimum order");
            check(OpenPluginCatalog.orderKey("high").compareTo(OpenPluginCatalog.orderKey("mpv")) > 0, "build20 maximum order");
'''
            self.assertEqual(fixtures.FIXTURE.count(anchor), 1)
            harness = root / 'CatalogCheck.java'
            harness.write_text(fixtures.FIXTURE.replace(anchor, checks + anchor, 1))
            classes = root / 'harness'
            compile_cp = os.pathsep.join(map(str, (build / 'stubs.jar', build / 'classes', patch_catalog.ANDROID)))
            result = subprocess.run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', compile_cp,
                                     '-d', str(classes), str(harness)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            json_source = Path('/root/.m2/repository/org/robolectric/android-all-instrumented/7.0.0_r1-robolectric-r1-i7/android-all-instrumented-7.0.0_r1-robolectric-r1-i7.jar')
            runtime_json = root / 'json.jar'
            with zipfile.ZipFile(json_source) as original, zipfile.ZipFile(runtime_json, 'w') as archive:
                for name in original.namelist():
                    if name.startswith('org/json/') and name.endswith('.class'):
                        data = original.read(name)
                        self.assertNotIn(b'robolectric', data)
                        archive.writestr(name, data)
            runtime_cp = os.pathsep.join(map(str, (classes, build / 'classes', build / 'stub-classes', runtime_json)))
            result = subprocess.run(['java', '-cp', runtime_cp, 'CatalogCheck'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('PASS', result.stdout)


if __name__ == '__main__':
    unittest.main()

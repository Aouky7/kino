#!/usr/bin/env python3
"""Replay issued and candidate Loader/Catalog DEX with explicit JVM boundaries.

No production Java is compiled here. Installer authentication, Android state,
Compose icons and presentation models are deterministic test boundaries, not
signature/native/device tests. Both target jars are loaded and checked separately.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compatibility_check import ROOT, HOST_SHA, REFERENCE_SHA, METHODS, Runner, dependencies, require, sha

PREFIX = 'com/koreplay/plugins/open/'
TARGETS = tuple(PREFIX + name for name in (
    'OpenPluginLoader', 'OpenPluginCatalog', 'OpenPluginCatalog$1',
    'OpenPluginCatalog$Cached', 'OpenPluginCatalog$Entry'))

# These boundaries expose only the descriptors used by the five actual DEX classes.
# Their mutable controls belong exclusively to the harness, never the host build.
STUBS = {
    'android/content/Context.java': '''package android.content;
import java.io.File;
public final class Context {
    private final File root;
    public Context(File root) { this.root = root; }
    public File getNoBackupFilesDir() { return root; }
}''',
    'android/os/Process.java': '''package android.os;
public final class Process {
    public static boolean bit64 = true;
    public static boolean is64Bit() { return bit64; }
}''',
    'android/os/Build.java': '''package android.os;
public final class Build {
    public static String[] SUPPORTED_64_BIT_ABIS = {"arm64-v8a"};
    public static String[] SUPPORTED_32_BIT_ABIS = {"armeabi-v7a"};
}''',
    'com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java': '''package com.github.tvbox.osc.mobile.plugins;
import android.content.Context;
import java.io.File;
import java.util.*;
import org.json.JSONObject;
public final class PluginPackageInstaller {
    public static final Map<String, Validated> packages = new HashMap<>();
    public static final Map<String, Throwable> errors = new HashMap<>();
    public static final List<String> calls = new ArrayList<>();
    public static Validated validate(Context context, File file) throws Exception {
        calls.add(file.getName());
        Throwable error = errors.get(file.getName());
        if (error instanceof LinkageError) throw (LinkageError) error;
        if (error instanceof Exception) throw (Exception) error;
        if (error != null) throw new AssertionError(error);
        Validated result = packages.get(file.getName());
        if (result == null) throw new IllegalArgumentException("unregistered fixture");
        return result;
    }
    public static final class Validated {
        private final JSONObject manifest;
        private final byte[] payloadKey, manifestBytes, signature;
        public Validated(JSONObject manifest, byte[] key, byte[] raw, byte[] sig) {
            this.manifest = manifest; payloadKey = key; manifestBytes = raw; signature = sig;
        }
        public JSONObject getManifest() { return manifest; }
        public byte[] getPayloadKey() { return payloadKey; }
        public byte[] getManifestBytes() { return manifestBytes; }
        public byte[] getSignature() { return signature; }
    }
    public static final class InstalledPlugin {
        private final String id, version, title, description;
        private final File file;
        private final boolean extension;
        public InstalledPlugin(String id, String abi, String version, File file,
                boolean extension, String title, String description) {
            this.id = id; this.version = version; this.file = file;
            this.extension = extension; this.title = title; this.description = description;
        }
        public String getId() { return id; }
        public String getVersion() { return version; }
        public String getTitle() { return title; }
        public String getDescription() { return description; }
        public boolean getExtension() { return extension; }
    }
}''',
    'com/koreplay/plugins/open/OpenPlayers.java': '''package com.koreplay.plugins.open;
import java.util.*;
import org.json.JSONObject;
public final class OpenPlayers {
    public static final Map<String,String> failures = new LinkedHashMap<>();
    public static int registrations;
    public static void validateRegistration(JSONObject plugin) {
        registrations++;
        if (plugin.has("registrationError")) throw new IllegalArgumentException("fixture registration rejected");
    }
    public static Map<String,String> getFailures() { return failures; }
}''',
    'com/github/tvbox/osc/mobile/extension/MobileExtensions.java': '''package com.github.tvbox.osc.mobile.extension;
import java.util.*;
public final class MobileExtensions {
    public static final MobileExtensions INSTANCE = new MobileExtensions();
    public final Map<String,String> failures = new LinkedHashMap<>();
    public Map<String,String> getFailures() { return failures; }
}''',
    'com/github/tvbox/osc/mobile/plugins/manager/PluginSpec.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import androidx.compose.ui.graphics.vector.ImageVector;
public final class PluginSpec {
    private final String id, description;
    private final ImageVector icon;
    public PluginSpec(String id, String description, ImageVector icon) {
        this.id = id; this.description = description; this.icon = icon;
    }
    public String getId() { return id; }
    public String getDescription() { return description; }
    public ImageVector getIcon() { return icon; }
}''',
    'com/github/tvbox/osc/mobile/plugins/manager/PluginGroup.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import java.util.List;
public final class PluginGroup {
    private final String title, hint;
    private final List<PluginSpec> plugins;
    public PluginGroup(String title, String hint, List<PluginSpec> plugins) {
        this.title = title; this.hint = hint; this.plugins = plugins;
    }
    public String getTitle() { return title; }
    public String getHint() { return hint; }
    public List<PluginSpec> getPlugins() { return plugins; }
}''',
    'com/github/tvbox/osc/mobile/plugins/manager/PluginManagerState.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import java.util.*;
public final class PluginManagerState {
    private final List<com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin> installed;
    private final Map<String,String> failures;
    private final boolean loading;
    public PluginManagerState(List<com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin> installed,
            Map<String,String> failures, boolean loading) {
        this.installed = installed; this.failures = failures; this.loading = loading;
    }
    public List<com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin> getInstalled() { return installed; }
    public Map<String,String> getFailures() { return failures; }
    public boolean getLoading() { return loading; }
}''',
    'androidx/compose/ui/graphics/vector/ImageVector.java': '''package androidx.compose.ui.graphics.vector;
public final class ImageVector {
    public final String label;
    public ImageVector(String label) { this.label = label; }
}''',
    'androidx/compose/material/icons/Icons.java': '''package androidx.compose.material.icons;
public final class Icons {
    public static final class Rounded { public static final Rounded INSTANCE = new Rounded(); }
}''',
}
for _name in ('Dashboard', 'Extension', 'PlayCircle', 'Terminal'):
    STUBS['androidx/compose/material/icons/rounded/' + _name + 'Kt.java'] = (
        'package androidx.compose.material.icons.rounded;\n'
        'import androidx.compose.material.icons.Icons;\n'
        'import androidx.compose.ui.graphics.vector.ImageVector;\n'
        'public final class ' + _name + 'Kt {\n'
        ' public static ImageVector get' + _name + '(Icons.Rounded icons) { return new ImageVector("' + _name + '"); }\n'
        '}')


def compare(before, after):
    require(isinstance(before, list) and before and len(before) == len(after), 'JVM case count differs')
    failures, count = [], 0
    for reference, candidate in zip(before, after):
        require(reference['name'] == candidate['name'], 'JVM case order differs')
        count += 2
        if reference['actual'] != reference['expected']:
            failures.append(dict(case=reference['name'], kind='reference-expectation',
                                 expected=reference['expected'], actual=reference['actual']))
        if reference != candidate:
            failures.append(dict(case=reference['name'], kind='differential',
                                 reference=reference, candidate=candidate))
    return failures, count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'candidate-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('plugin_system_settings', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference, candidate, work, report_path = (getattr(args, name).resolve() for name in
                                               ('reference_dex', 'candidate_dex', 'work', 'report'))
    require(reference.is_file() and candidate.is_file(), 'Both input DEX files must exist')
    require(sha(reference) == REFERENCE_SHA, 'Reference DEX is not issued Hotfix2 classes2.dex')
    require(not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    require(report_path not in (reference, candidate), 'Report overlaps an input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
                  referenceApkSha256=HOST_SHA, inputsAndTools=checked, deviceTestsExecuted=False,
                  boundaries=[
                      'Loader and all four Catalog classes are selected from each input DEX; no production Java is compiled by this test.',
                      'Every target class CodeSource must be the matching actual.jar; harness and boundary class sets are checked for shadowing.',
                      'Installer.validate is a programmable boundary with call recording, validated metadata/byte arrays and controlled Exception/LinkageError; no real authentication, signatures or payload decryption is exercised.',
                      'Android Context, Process and Build are controlled JVM boundaries, not Android device execution.',
                      'InstalledPlugin file field/getters, PluginGroup/Spec/ManagerState accessors, Compose icons and MobileExtensions failures are explicit presentation boundaries.',
                      'OpenPlayers registration and failures are programmable boundaries; this suite tests Loader delegation, not actual player registration semantics.',
                      'org.json is the shared JSR-353 adapter, not Android org.json; explicit validation messages are compared exactly.',
                      'dex2jar uses ASM COMPUTE_MAXS and Java 5 class format with JVM verification enabled.',
                      'Cache invalidation and returned collection identity are sequential JVM observations; no device startup, native execution or concurrency scheduling is claimed.',
                  ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frame_classes,
                    HERE / 'jvm/FrameFix.java'], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm)))
        actual, method_counts = {}, {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            destination = work / label
            destination.mkdir()
            tree = destination / 'smali'
            runner.disassemble(dex, TARGETS, tree, label + '-select')
            files = sorted(tree.rglob('*.smali'))
            require({p.relative_to(tree).as_posix() for p in files} == {owner + '.smali' for owner in TARGETS},
                    label + ' DEX lacks target classes')
            method_counts[label] = {p.relative_to(tree).as_posix(): len(METHODS.findall(p.read_text())) for p in files}
            actual[label] = runner.convert(tree, destination, label)
        sources = work / 'boundary-src'
        for name, text in STUBS.items():
            path = sources / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + '\n')
        classes = work / 'harness-classes'
        classes.mkdir()
        classpath = os.pathsep.join(map(str, (actual['reference'], settings['libraries']['json'])))
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', classpath,
                    '-d', classes, *sorted(sources.rglob('*.java')), *sorted((HERE / 'jvm/org/json').glob('*.java')),
                    HERE / 'jvm/PluginSystemHarness.java'], 'javac-harness')
        require(not any((classes / (owner + '.class')).exists() for owner in TARGETS), 'Harness shadows a target class')
        observations, origins = {}, {}
        for label in ('reference', 'candidate'):
            output = work / (label + '-results.json')
            fixtures = work / (label + '-fixtures')
            fixtures.mkdir()
            runner.run([runner.tools['java'], '-ea', '-Xmx192m', '-cp',
                        os.pathsep.join(map(str, (classes, actual[label], settings['libraries']['json']))),
                        'PluginSystemHarness', fixtures, output, actual[label]], label + '-jvm')
            result = json.loads(output.read_text())
            require(result['targetOriginsVerified'] is True, 'Target class origin check failed')
            observations[label] = result['cases']
            origins[label] = result['origins']
        failures, assertions = compare(observations['reference'], observations['candidate'])
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(observations['reference']),
                      assertionCount=assertions, differentialMatch=observations['reference'] == observations['candidate'],
                      referenceExpectationsMatch=not any(x['kind'] == 'reference-expectation' for x in failures),
                      targetOriginsVerified=True, targetClassOrigins=origins, targetMethodCounts=method_counts,
                      failures=failures, cases=[dict(row, candidate=observations['candidate'][i]['actual'])
                                               for i, row in enumerate(observations['reference'])])
        require(not failures, 'Plugin system regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['commands'] = runner.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], caseCount=report['caseCount'],
                          assertionCount=report['assertionCount'], report=str(report_path)), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('PLUGIN_SYSTEM_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)

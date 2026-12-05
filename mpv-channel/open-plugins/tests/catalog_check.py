#!/usr/bin/env python3
"""Compile the catalog bridge and exercise metadata grouping/cache/failure behavior."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patch_catalog import HERE, SCRATCH, compile_bridge, prepare, method, sha

FIXTURE = r'''import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
import com.github.tvbox.osc.mobile.plugins.manager.PluginGroup;
import com.github.tvbox.osc.mobile.plugins.manager.PluginManagerState;
import com.github.tvbox.osc.mobile.plugins.manager.PluginSpec;
import com.github.tvbox.osc.mobile.extension.MobileExtensions;
import com.koreplay.plugins.open.OpenPluginCatalog;
import com.koreplay.plugins.open.OpenPlayers;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

public final class CatalogCheck {
    static InstalledPlugin plugin(String id, boolean extension, String title, String description, File file) {
        return new InstalledPlugin(id, "arm64-v8a", "1.0.0", file, extension, title, description);
    }
    static File archive(Path dir, String name, String json) throws Exception {
        File file = dir.resolve(name+"-arm64-v8a.koreplugin").toFile();
        try (ZipOutputStream out = new ZipOutputStream(new FileOutputStream(file))) {
            out.putNextEntry(new ZipEntry("plugin.json"));
            out.write(json.getBytes(StandardCharsets.UTF_8)); out.closeEntry();
        }
        return file;
    }
    static PluginManagerState state(List<InstalledPlugin> installed, Map<String,String> failures) {
        return new PluginManagerState(installed, failures, false);
    }
    static PluginGroup group(List<PluginGroup> groups, String name) {
        for (PluginGroup group : groups) if (group.getTitle().equals(name)) return group;
        return null;
    }
    static List<String> ids(PluginGroup group) {
        List<String> ids = new ArrayList<String>();
        if (group != null) for (PluginSpec spec : group.getPlugins()) ids.add(spec.getId());
        return ids;
    }
    static int assertions;
    static void eq(Object actual, Object expected, String label) {
        assertions++;
        if (!Objects.equals(actual, expected)) throw new AssertionError(label+": expected="+expected+" actual="+actual);
    }
    static void check(boolean value, String label) { assertions++; if (!value) throw new AssertionError(label); }

    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("catalog-check");
        try {
            File ui = archive(dir, "ui", "{\"pluginId\":\"ui\",\"category\":\"ui\",\"displayOrder\":10,\"title\":\"Custom UI\",\"description\":\"Home panel\"}");
            File mpv = archive(dir, "mpv", "{\"pluginId\":\"mpv\",\"category\":\"player\",\"displayOrder\":30,\"title\":\"MPV\",\"description\":\"Third player\"}");
            File media3 = archive(dir, "media3", "{\"pluginId\":\"media3\",\"category\":\"player\",\"displayOrder\":10,\"title\":\"Media3\",\"description\":\"Player\"}");
            File runtime = archive(dir, "rt", "{\"pluginId\":\"rt\",\"category\":\"runtime\",\"displayOrder\":20,\"title\":\"Runtime\",\"description\":\"Node host\"}");
            File unknown = archive(dir, "unknown", "{\"pluginId\":\"unknown\",\"category\":\"gameplay\",\"displayOrder\":1,\"title\":\"Game\",\"description\":\"Other\"}");
            File legacyExt = archive(dir, "legacyext", "{\"pluginId\":\"legacyext\",\"kind\":\"extension\",\"title\":\"Legacy extension\",\"description\":\"Old package\"}");
            File legacyBuiltIn = archive(dir, "java", "{\"pluginId\":\"java\",\"title\":\"Java runtime\",\"description\":\"Old package\"}");
            File corrupt = dir.resolve("corrupt-arm64-v8a.koreplugin").toFile();
            try (FileOutputStream output = new FileOutputStream(corrupt)) { output.write(new byte[]{1,2,3}); }
            List<InstalledPlugin> installed = Arrays.asList(
                plugin("mpv",false,"MPV","Fallback",mpv), plugin("ui",false,"ui","Fallback",ui),
                plugin("media3",false,"Media3","Fallback",media3), plugin("rt",false,"rt","Fallback",runtime),
                plugin("unknown",false,"unknown","Fallback",unknown), plugin("legacyext",true,"legacyext","Fallback",legacyExt),
                plugin("java",false,"java","Fallback",legacyBuiltIn), plugin("corrupt",false,"Corrupt label","Safe fallback",corrupt));
            Map<String,String> failures = new LinkedHashMap<String,String>();
            failures.put("badfactory", "factory initialization failed");
            failures.put("mpv", "stale duplicate failure");
            PluginManagerState state = state(installed, failures);
            List<PluginGroup> groups = OpenPluginCatalog.groups(state);
            eq(ids(group(groups,"界面")), Arrays.asList("ui"), "ui category");
            eq(ids(group(groups,"运行环境")), Arrays.asList("java","rt"), "legacy and runtime category");
            eq(ids(group(groups,"播放引擎")), Arrays.asList("media3","mpv"), "player displayOrder");
            eq(ids(group(groups,"扩展功能")), Arrays.asList("legacyext"), "legacy extension fallback");
            eq(ids(group(groups,"其他插件")), Arrays.asList("unknown","badfactory","corrupt"), "unknown/failure/corrupt visible");
            eq(group(groups,"其他插件").getPlugins().get(2).getDescription(), "Safe fallback", "corrupt package fallback");
            eq(OpenPluginCatalog.category(plugin("mpv",false,"mpv","",mpv)), "player", "category metadata");
            eq(OpenPluginCatalog.order(plugin("mpv",false,"mpv","",mpv)), 30, "order metadata");
            check(Math.abs(OpenPluginCatalog.progress(0,0)) < 0.00001f, "zero catalog progress is finite zero");
            eq(OpenPluginCatalog.progress(8,4), 1f, "progress upper clamp");
            eq(OpenPluginCatalog.progress(-1,4), 0f, "progress lower clamp");

            // Stable path stats normally hit cache; refresh explicitly invalidates even same-stamp replacement.
            long stamp = runtime.lastModified();
            String previous = new String(Files.readAllBytes(runtime.toPath()), StandardCharsets.UTF_8);
            File runtimeReplacement = archive(dir, "rt", "{\"pluginId\":\"rt\",\"category\":\"player\",\"displayOrder\":5,\"title\":\"Runtime\",\"description\":\"Moved\"}");
            Files.copy(runtimeReplacement.toPath(), runtime.toPath(), StandardCopyOption.REPLACE_EXISTING);
            runtime.setLastModified(stamp);
            OpenPluginCatalog.remember(installed);
            eq(OpenPluginCatalog.category(plugin("rt",false,"rt","",runtime)), "player", "refresh invalidates same path cache");

            MobileExtensions.failures.put("extfail", "extension register error");
            OpenPlayers.failures.put("playerfail", "factory error");
            Map<String,String> combined = OpenPluginCatalog.failures(Collections.<String,String>emptyMap());
            eq(combined.get("extfail"), "extension register error", "extension failures included");
            eq(combined.get("playerfail"), "播放器工厂加载失败", "player failures included");
            OpenPlayers.failures.clear();
            combined = OpenPluginCatalog.failures(combined);
            check(!combined.containsKey("playerfail"), "recovered player failure removed on refresh");
            PluginManagerState empty = state(Collections.<InstalledPlugin>emptyList(), Collections.<String,String>emptyMap());
            eq(OpenPluginCatalog.groups(empty).size(), 0, "empty host groups");
            eq(OpenPluginCatalog.specs(empty).size(), 0, "empty host specs");
            check(OpenPluginCatalog.needsUi(empty), "empty host requests UI import");
            File uiAddonFile = archive(dir, "uiaddon", "{\"pluginId\":\"uiaddon\",\"category\":\"ui\",\"displayOrder\":20,\"title\":\"UI add-on\"}");
            check(OpenPluginCatalog.needsUi(state(Arrays.asList(plugin("uiaddon",false,"UI add-on","",uiAddonFile)), Collections.<String,String>emptyMap())), "UI category add-on does not replace root UI");
            eq(OpenPluginCatalog.title("rt"), "Runtime", "new ID manifest title");
            check(!OpenPluginCatalog.needsUi(state), "category UI satisfies overview");
            File newExtension = archive(dir, "newext", "{\"pluginId\":\"newext\",\"category\":\"extension\",\"title\":\"New feature\"}");
            InstalledPlugin feature = plugin("newext",false,"newext","Fallback",newExtension);
            eq(OpenPluginCatalog.category(feature), "extension", "category independent of old kind");
            eq(ids(group(OpenPluginCatalog.groups(state(Arrays.asList(feature), Collections.<String,String>emptyMap())), "扩展功能")), Arrays.asList("newext"), "new extension ID visible");
            System.out.println("catalog assertions="+assertions+" PASS");
        } finally {
            try (java.util.stream.Stream<Path> paths = Files.walk(dir)) {
                paths.sorted(Comparator.reverseOrder()).forEach(path -> { try { Files.deleteIfExists(path); } catch (IOException ignored) {} });
            }
        }
    }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bridge-build', type=Path, default=SCRATCH/'bridge')
    parser.add_argument('--report', type=Path, default=HERE/'reports/catalog-tests.json')
    args = parser.parse_args()
    args.bridge_build.mkdir(parents=True, exist_ok=True)
    compile_bridge(args.bridge_build)
    with tempfile.TemporaryDirectory(prefix='catalog-jvm-') as temporary:
        temp = Path(temporary)
        source = temp/'CatalogCheck.java'
        source.write_text(FIXTURE)
        classes = temp/'test-classes'
        classes.mkdir()
        classpath = str(args.bridge_build/'stubs.jar')+':'+str(args.bridge_build/'classes')+':/root/android-sdk/platforms/android-37.0/android.jar'
        command = ['javac','--release','8','-encoding','UTF-8','-cp',classpath,'-d',classes,source]
        subprocess.run(command,check=True)
        runtime_json = temp/'android-json.jar'
        json_source = Path('/root/.m2/repository/org/robolectric/android-all-instrumented/7.0.0_r1-robolectric-r1-i7/android-all-instrumented-7.0.0_r1-robolectric-r1-i7.jar')
        with zipfile.ZipFile(json_source) as original, zipfile.ZipFile(runtime_json, 'w') as extracted:
            for name in original.namelist():
                if name.startswith('org/json/') and name.endswith('.class'):
                    body = original.read(name)
                    assert b'robolectric' not in body, 'Runtime JSON class instrumented'
                    extracted.writestr(name, body)
        runtime_classpath = str(classes)+':'+str(args.bridge_build/'classes')+':'+str(args.bridge_build/'stub-classes')+':'+str(runtime_json)
        completed = subprocess.run(['java','-cp',runtime_classpath,'CatalogCheck'],text=True,capture_output=True)
        if completed.returncode:
            raise AssertionError(completed.stdout + completed.stderr)
        result = {'tests':'PASS','output':completed.stdout.strip(),'stderr':completed.stderr.strip(),
                  'jsonRuntime':'Android org.json bytecode, uninstrumented, extracted from existing local jar'}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__': main()

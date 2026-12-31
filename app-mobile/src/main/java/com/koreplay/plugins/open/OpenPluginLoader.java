package com.koreplay.plugins.open;

import android.content.Context;
import android.os.Build;
import android.os.Process;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.Validated;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/** Discovery and protocol checks; package authentication stays in the existing installer. */
public final class OpenPluginLoader {
    private OpenPluginLoader() {}

    public static void checkApi(JSONObject plugin, JSONObject system) throws Exception {
        String id = plugin.getString("pluginId");
        if (!id.matches("[a-z][a-z0-9-]{0,39}")) fail("插件编号无效");
        Object categoryValue = plugin.opt("category");
        String category = categoryValue instanceof String ? (String) categoryValue : "";
        int expected;
        if (categoryValue != null) {
            if (!(categoryValue instanceof String) || !(category.equals("ui") || category.equals("runtime")
                    || category.equals("player") || category.equals("extension"))) fail("不支持的插件分类");
            JSONObject categories = system.optJSONObject("categoryApis");
            expected = categories == null ? -1 : categories.optInt(category, -1);
            if (category.equals("extension") && expected < 1) expected = system.optInt("extensionApi", -1);
            // Chaquopy's extension modules link the CPython minor ABI in the APK, not the
            // generic runtime API. Old hosts reject API 2 via their runtime category check.
            if ("python".equals(id)) {
                if (!"runtime".equals(category) || expected < 1) fail("Python 运行时分类不匹配");
                expected = system.getJSONObject("apis").optInt(id, -1);
            }
        } else if ("extension".equals(plugin.optString("kind"))) {
            // Existing extension packages did not have a category field.
            category = "extension";
            expected = system.optInt("extensionApi", -1);
        } else {
            expected = system.getJSONObject("apis").optInt(id, -1);
        }
        int api = plugin.getJSONObject("compatibility").getInt("pluginApi");
        if ("python".equals(id) && api != expected) fail("Python 解释器版本不匹配，请先更新本体再安装配套 Python 插件");
        if (expected < 1 || api != expected) fail("此插件分类接口版本不受本体支持");
        if (plugin.has("displayOrder")) integer(plugin.get("displayOrder"), "displayOrder");
        if (isExtension(plugin) && !id.matches("[a-z][a-z0-9]{0,39}")) fail("扩展入口编号无效");
        if (plugin.has("requires")) {
            Object dependencies = plugin.get("requires");
            if (!(dependencies instanceof JSONArray)) fail("插件依赖清单无效");
            JSONArray requires = (JSONArray) dependencies;
            for (int i = 0; i < requires.length(); i++) {
                Object dependency = requires.get(i);
                if (!(dependency instanceof String) || !((String) dependency).matches("[a-z][a-z0-9-]{0,39}"))
                    fail("插件依赖编号无效");
            }
        }
        if (category.equals("player") || id.equals("ijk") || id.equals("media3") || id.equals("mpv"))
            OpenPlayers.validateRegistration(plugin);
    }

    private static void integer(Object value, String name) {
        if (!(value instanceof Integer) && !(value instanceof Long)) fail(name + " 必须为整数");
        long number = ((Number) value).longValue();
        if (number < Integer.MIN_VALUE || number > Integer.MAX_VALUE) fail(name + " 超出范围");
    }

    private static boolean isExtension(JSONObject plugin) {
        return "extension".equals(plugin.optString("kind"));
    }

    private static void fail(String message) { throw new IllegalArgumentException(message); }

    private static Map<String, Validated> discover(Context context, String abi, Map<String, String> failures) {
        Map<String, Validated> result = new LinkedHashMap<>();
        File[] files = new File(context.getNoBackupFilesDir(), "plugins").listFiles();
        if (files == null) return result;
        Arrays.sort(files);
        String suffix = "-" + abi + ".koreplugin";
        for (File file : files) {
            String name = file.getName();
            if (!file.isFile() || !name.endsWith(suffix)) continue;
            String id = name.substring(0, name.length() - suffix.length());
            if (!id.matches("[a-z][a-z0-9-]{0,39}")) continue;
            try {
                Validated validated = PluginPackageInstaller.validate(context, file);
                JSONObject plugin = validated.getManifest();
                if (!id.equals(plugin.getString("pluginId")) || plugin.getJSONArray("abis").length() != 1
                        || !abi.equals(plugin.getJSONArray("abis").getString(0))) fail("已安装插件身份不匹配");
                result.put(id, validated);
            } catch (Exception | LinkageError error) {
                failures.put(id, message(error));
            }
        }
        return result;
    }

    public static Map<String, JSONObject> installedManifests(Context context) {
        String[] abis = Process.is64Bit() ? Build.SUPPORTED_64_BIT_ABIS : Build.SUPPORTED_32_BIT_ABIS;
        Map<String, JSONObject> result = new LinkedHashMap<>();
        if (abis.length == 0) return result;
        for (Map.Entry<String, Validated> row : discover(context, abis[0], new HashMap<String, String>()).entrySet())
            result.put(row.getKey(), row.getValue().getManifest());
        return result;
    }

    public static void scan(Context context, String abi, Map<String, JSONObject> manifests,
            Map<String, byte[]> keys, Map<String, byte[]> raw, Map<String, byte[]> signatures,
            Map<String, File> files, Set<String> extensions, Map<String, String> failures) {
        Map<String, Validated> discovered = discover(context, abi, failures);
        Set<String> conflicts = new HashSet<>();
        Map<String, Set<String>> nativeOwners = new HashMap<>();
        Map<String, String> nativeContents = new HashMap<>();
        Set<String> conflictingLibraries = new HashSet<>();
        for (Map.Entry<String, Validated> row : discovered.entrySet()) {
            String id = row.getKey();
            JSONObject plugin = row.getValue().getManifest();
            try {
                JSONArray members = plugin.getJSONArray("files");
                for (int i = 0; i < members.length(); i++) {
                    String path = members.getJSONObject(i).getString("path");
                    String prefix = "lib/" + abi + "/";
                    if (!path.startsWith(prefix) || !path.endsWith(".so")) continue;
                    String library = path.substring(prefix.length());
                    JSONObject member = members.getJSONObject(i);
                    String content = member.getString("sha256") + ":" + member.getLong("size");
                    Set<String> owners = nativeOwners.get(library);
                    if (owners == null) {
                        owners = new HashSet<>();
                        nativeOwners.put(library, owners);
                        nativeContents.put(library, content);
                    }
                    owners.add(id);
                    if (!content.equals(nativeContents.get(library))) conflictingLibraries.add(library);
                    if (conflictingLibraries.contains(library)) {
                        conflicts.addAll(owners);
                        for (String owner : owners) failures.put(owner, "原生库内容冲突：" + library);
                    }
                }
            } catch (Exception error) {
                conflicts.add(id);
                failures.put(id, message(error));
            }
        }
        for (Map.Entry<String, Validated> row : discovered.entrySet()) {
            String id = row.getKey();
            if (conflicts.contains(id)) continue;
            Validated value = row.getValue();
            JSONObject plugin = value.getManifest();
            manifests.put(id, plugin);
            keys.put(id, value.getPayloadKey());
            raw.put(id, value.getManifestBytes());
            signatures.put(id, value.getSignature());
            files.put(id, new File(context.getNoBackupFilesDir(), "plugins/" + id + "-" + abi + ".koreplugin"));
            if (isExtension(plugin)) extensions.add(id);
        }
    }

    /** Only requires is a hard dependency; imports are checked against providers that are present. */
    public static void prune(Map<String, JSONObject> manifests, Map<String, String> failures) {
        boolean changed;
        do {
            changed = false;
            for (String id : new ArrayList<>(manifests.keySet())) {
                try {
                    JSONArray requires = manifests.get(id).optJSONArray("requires");
                    if (requires == null) continue;
                    for (int i = 0; i < requires.length(); i++) {
                        String dependency = requires.getString(i);
                        if (!dependency.equals("host") && !manifests.containsKey(dependency)) {
                            manifests.remove(id);
                            failures.put(id, "需要先安装 " + dependency + " 插件");
                            changed = true;
                            break;
                        }
                    }
                } catch (Exception error) {
                    manifests.remove(id);
                    failures.put(id, message(error));
                    changed = true;
                }
            }
        } while (changed);
    }

    private static String message(Throwable error) {
        String message = error.getMessage();
        return message == null || message.length() == 0 ? error.getClass().getSimpleName() : message;
    }
}

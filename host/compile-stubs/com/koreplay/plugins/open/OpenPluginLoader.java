// Compile-only ABI fixture; never include in a runtime artifact.
package com.koreplay.plugins.open;
public class OpenPluginLoader {
    public static java.util.Map<String, org.json.JSONObject> installedManifests(android.content.Context context) {
        throw new AssertionError();
    }
    public static void prune(java.util.Map manifests, java.util.Map failures) { throw new AssertionError(); }
    public static void scan(android.content.Context context, String abi, java.util.Map manifests,
            java.util.Map unused, java.util.Map manifestBytes, java.util.Map signatures, java.util.Map plugins,
            java.util.Set extensions, java.util.Map failures) { throw new AssertionError(); }
    public static void checkApi(org.json.JSONObject plugin, org.json.JSONObject system) {
        throw new AssertionError();
    }
}

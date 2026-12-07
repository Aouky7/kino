// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.plugins.manager;
public final class PluginCompatibility {
    public static final PluginCompatibility INSTANCE = null;
    public java.util.Set<String> symbols(String value) { throw new AssertionError(); }
    public static final void check(org.json.JSONObject plugin, org.json.JSONObject host) { throw new AssertionError(); }
    public static final void checkPair(org.json.JSONObject first, org.json.JSONObject second) { throw new AssertionError(); }
    public final void checkGuard$app_mobile(org.json.JSONObject plugin, org.json.JSONObject host,
            String abi) { throw new AssertionError(); }
}

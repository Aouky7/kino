// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler;

public class JarLoader {
    public boolean load(String path) { throw new AssertionError("compile-only"); }
    public void clear() { throw new AssertionError("compile-only"); }
    public void loadLiveJar(String path) { throw new AssertionError("compile-only"); }
    public void setRecentJarKey(String key) { throw new AssertionError("compile-only"); }
    public Spider getSpider(String key, String api, String ext, String jar) { throw new AssertionError("compile-only"); }
    public org.json.JSONObject jsonExt(String url, java.util.LinkedHashMap headers, String flag) { throw new AssertionError("compile-only"); }
    public org.json.JSONObject jsonExtMix(String url, String a, String b, java.util.LinkedHashMap headers, String flag) { throw new AssertionError("compile-only"); }
    public Object[] proxyInvoke(java.util.Map map) { throw new AssertionError("compile-only"); }
}

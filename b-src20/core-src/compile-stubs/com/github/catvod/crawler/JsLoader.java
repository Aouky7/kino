// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler;

public class JsLoader {
    public Spider getSpider(String key, String api, String ext, String jar) { throw new AssertionError("compile-only"); }

    public Object[] proxyInvoke(java.util.Map map) { throw new AssertionError("compile-only"); }

    public void clear() { throw new AssertionError("compile-only"); }
}

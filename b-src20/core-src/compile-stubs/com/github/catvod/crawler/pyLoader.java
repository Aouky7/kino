// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler;

import com.github.catvod.crawler.python.IPyLoader;

public class pyLoader implements IPyLoader {
    public Spider getSpider(String key, String api, String ext) { throw new AssertionError("compile-only"); }

    public void setRecentPyKey(String key) { throw new AssertionError("compile-only"); }

    public Object[] proxyInvoke(java.util.Map map, String key) { throw new AssertionError("compile-only"); }

    public void clear() { throw new AssertionError("compile-only"); }
}

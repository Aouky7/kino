// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler;

public class Spider {
    public String searchContent(String key, boolean quick) { throw new AssertionError("compile-only"); }
}

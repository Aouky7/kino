// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler;

import java.util.HashMap;

public class Spider {
    public String searchContent(String key, boolean quick) { throw new AssertionError("compile-only"); }
    public String homeContent(boolean filter) { throw new AssertionError("compile-only"); }
    public String homeVideoContent() { throw new AssertionError("compile-only"); }
    public String categoryContent(String tid, String pg, boolean filter, HashMap extend)
            { throw new AssertionError("compile-only"); }
    public String detailContent(java.util.List<String> ids) { throw new AssertionError("compile-only"); }
    public String playerContent(String flag, String id, java.util.List<String> vipFlags)
            { throw new AssertionError("compile-only"); }
    public Object[] proxy(java.util.Map map) { throw new AssertionError("compile-only"); }
}

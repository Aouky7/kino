// B5d harness double: loader lookups return no spider.
package com.github.catvod.crawler;

public class Spider {
    public static final java.util.List<String> calls = new java.util.ArrayList<String>();
    public static Object[] proxyResult = null;

    public static void reset() {
        calls.clear();
        proxyResult = null;
    }

    public Object[] proxy(java.util.Map map) {
        calls.add("proxy:" + map.get("url"));
        return proxyResult;
    }
}

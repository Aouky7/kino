// B5d harness double: records the python spider lookups pyLoader()/setLiveJar() issue.
package com.github.catvod.crawler;

import com.github.catvod.crawler.python.IPyLoader;
import java.util.ArrayList;
import java.util.List;

public class pyLoader implements IPyLoader {
    public static final List<String> calls = new ArrayList<String>();
    public static int constructed = 0;
    public static Object[] proxyResult = null;

    public pyLoader() {
        constructed++;
    }

    public static void reset() {
        calls.clear();
        constructed = 0;
        proxyResult = null;
    }

    public Spider getSpider(String key, String api, String ext) {
        calls.add("getSpider:" + key + "|" + api + "|" + ext);
        return null;
    }

    public Object[] proxyInvoke(java.util.Map map, String key) {
        calls.add("proxyInvoke:" + map.get("url") + "|" + key);
        return proxyResult;
    }

    public void setRecentPyKey(String key) {
        calls.add("setRecentPyKey:" + key);
    }

    public void clear() {
        calls.add("clear");
    }
}

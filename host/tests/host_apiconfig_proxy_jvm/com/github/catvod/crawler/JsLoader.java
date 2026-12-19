// B5d harness double: records the quickjs spider lookups jsLoader()/setLiveJar() issue.
package com.github.catvod.crawler;

import java.util.ArrayList;
import java.util.List;

public class JsLoader {
    public static final List<String> calls = new ArrayList<String>();
    public static int constructed = 0;
    public static Object[] proxyResult = null;

    public JsLoader() {
        constructed++;
    }

    public static void reset() {
        calls.clear();
        constructed = 0;
        proxyResult = null;
    }

    public Spider getSpider(String key, String api, String ext, String jar) {
        calls.add("getSpider:" + key + "|" + api + "|" + ext + "|" + jar);
        return null;
    }

    public Object[] proxyInvoke(java.util.Map map) {
        calls.add("proxyInvoke:" + map.get("url"));
        return proxyResult;
    }

    public void clear() {
        calls.add("clear");
    }
}

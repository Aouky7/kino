// B5d harness double: records jar loader calls and answers jsonExt/jsonExtMix.
package com.github.catvod.crawler;

import java.util.ArrayList;
import java.util.List;

public class JarLoader {
    public static final List<String> calls = new ArrayList<String>();
    public static boolean result = true;
    public static boolean fail = false;
    public static Object[] proxyResult = null;
    public static Spider spider = null;
    public static int constructed = 0;

    public JarLoader() {
        constructed++;
    }

    public static void reset(boolean loadResult) {
        calls.clear();
        result = loadResult;
        fail = false;
        proxyResult = null;
        spider = null;
        constructed = 0;
    }

    public boolean load(String path) {
        calls.add("load:" + path);
        if (fail) {
            throw new IllegalStateException("jar-load-boom");
        }
        return result;
    }

    public Object[] proxyInvoke(java.util.Map map) {
        calls.add("proxyInvoke:" + map.get("url"));
        return proxyResult;
    }

    public void clear() {
        calls.add("clear");
    }

    public void loadLiveJar(String path) {
        calls.add("loadLiveJar:" + path);
    }

    public void setRecentJarKey(String key) {
        calls.add("setRecentJarKey:" + key);
    }

    public Spider getSpider(String key, String api, String ext, String jar) {
        calls.add("getSpider:" + key + "|" + api + "|" + ext + "|" + jar);
        return spider;
    }

    public org.json.JSONObject jsonExt(String url, java.util.LinkedHashMap headers, String flag) {
        calls.add("jsonExt:" + url + "|" + headers + "|" + flag);
        return new org.json.JSONObject("ext:" + url);
    }

    public org.json.JSONObject jsonExtMix(String url, String a, String b,
                                          java.util.LinkedHashMap headers, String flag) {
        calls.add("jsonExtMix:" + url + "|" + a + "|" + b + "|" + headers + "|" + flag);
        return new org.json.JSONObject("mix:" + url);
    }
}

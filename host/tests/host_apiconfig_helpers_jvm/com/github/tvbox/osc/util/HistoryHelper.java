// B5a harness double: mirrors the shipped Core HistoryHelper contract over the Hawk double.
package com.github.tvbox.osc.util;

import com.orhanobut.hawk.Hawk;
import java.util.AbstractMap;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;

public abstract class HistoryHelper {
    public static final List<String> calls = new ArrayList<String>();

    private HistoryHelper() { }

    public static void reset() { calls.clear(); }

    public static String buildApiLine(String name, String url) {
        calls.add("buildApiLine:" + name + ":" + url);
        String n = name == null ? "" : name.trim();
        String u = url == null ? "" : url.trim();
        if (n.isEmpty()) n = u;
        return n + "\t" + u;
    }

    public static String getApiLineName(String line) {
        if (line == null) return "";
        int index = line.indexOf("\t");
        if (index >= 0) line = line.substring(0, index);
        return line.trim();
    }

    public static String getApiLineUrl(String line) {
        calls.add("getApiLineUrl:" + line);
        if (line == null) return "";
        int index = line.indexOf("\t");
        if (index >= 0) line = line.substring(index + 1);
        return line.trim();
    }

    public static ArrayList mergeApiLines(List first, List second) {
        calls.add("mergeApiLines:" + first.size() + ":" + second.size());
        LinkedHashMap map = new LinkedHashMap();
        for (Object groupObj : java.util.Arrays.asList(first, second)) {
            List group = (List) groupObj;
            for (Object item : group) {
                String line = (String) item;
                String url = getApiLineUrl(line);
                if (!url.isEmpty() && !((AbstractMap) map).containsKey(url)) {
                    ((AbstractMap) map).put(url, line);
                }
            }
        }
        return new ArrayList(((LinkedHashMap) map).values());
    }

    public static void clearApiLineList() {
        calls.add("clearApiLineList");
        Hawk.put("api_line_list", new ArrayList());
        Hawk.put("api_line_source", "");
    }

    public static void setApiHistory(String url) {
        calls.add("setApiHistory:" + url);
        Hawk.put("api_history", url);
    }

    public static void setLiveApiHistory(String url) {
        calls.add("setLiveApiHistory:" + url);
        Hawk.put("live_api_history", url);
    }
}

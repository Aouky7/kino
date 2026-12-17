package com.github.tvbox.osc.util;

import com.orhanobut.hawk.Hawk;
import java.util.AbstractMap;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;

/** Search/API history and API-line helpers backed by Hawk. */
public abstract class HistoryHelper {
    public static final Integer[] hisNumArray = new Integer[]{30, 50, 100};

    private HistoryHelper() {
    }

    public static void setSearchHistory(String name) {
        ArrayList list = (ArrayList) Hawk.get("search_history", new ArrayList());
        list.remove(name);
        list.add(0, name);
        if (list.size() > 30) {
            list.remove(list.size() - 1);
        }
        Hawk.put("search_history", list);
    }

    public static void clearSearchHistory() {
        Hawk.put("search_history", new ArrayList());
    }

    public static void setLiveApiHistory(String name) {
        ArrayList list = (ArrayList) Hawk.get("live_api_history", new ArrayList());
        if (!list.contains(name)) {
            list.add(0, name);
        }
        if (list.size() > 30) {
            list.remove(30);
        }
        Hawk.put("live_api_history", list);
    }

    public static void setApiHistory(String name) {
        ArrayList list = (ArrayList) Hawk.get("api_history", new ArrayList());
        if (!list.contains(name)) {
            list.add(0, name);
        }
        if (list.size() > 30) {
            list.remove(30);
        }
        Hawk.put("api_history", list);
    }

    public static String buildApiLine(String name, String url) {
        String n = "";
        if (name != null) {
            n = name.trim();
        }
        String u = "";
        if (url != null) {
            u = url.trim();
        }
        if (n.isEmpty()) {
            n = u;
        }
        return n + "\t" + u;
    }

    public static String getApiLineName(String line) {
        if (line == null) {
            return "";
        }
        int index = line.indexOf("\t");
        if (index >= 0) {
            line = line.substring(0, index);
        }
        return line.trim();
    }

    public static String getApiLineUrl(String line) {
        if (line == null) {
            return "";
        }
        int index = line.indexOf("\t");
        if (index >= 0) {
            line = line.substring(index + 1);
        }
        return line.trim();
    }

    public static ArrayList mergeApiLines(List first, List second) {
        LinkedHashMap map = new LinkedHashMap();
        for (Object groupObj : Arrays.asList(first, second)) {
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
        Hawk.put("api_line_list", new ArrayList());
        Hawk.put("api_line_source", "");
    }
}

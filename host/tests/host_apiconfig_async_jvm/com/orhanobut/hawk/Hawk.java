// B5a harness double: in-memory Hawk store with a deterministic call log.
package com.orhanobut.hawk;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;

public final class Hawk {
    public static final LinkedHashMap store = new LinkedHashMap();
    public static final List<String> calls = new ArrayList<String>();

    private Hawk() { }

    public static void reset() {
        store.clear();
        calls.clear();
    }

    public static Object get(String key, Object defaultValue) {
        calls.add("get:" + key);
        if (store.containsKey(key)) {
            Object value = store.get(key);
            return value == null ? defaultValue : value;
        }
        return defaultValue;
    }

    public static boolean put(String key, Object value) {
        store.put(key, value);
        calls.add("put:" + key);
        return true;
    }
}

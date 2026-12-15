package com.orhanobut.hawk;

import fixture.Trace;
import java.util.LinkedHashMap;
import java.util.Map;

/** Recording JVM double for the currentHistoryApi storage seam. */
public final class Hawk {
    private static final Map<String, Object> STORE = new LinkedHashMap<String, Object>();

    private Hawk() { }

    public static void seed(String key, Object value) {
        STORE.put(key, value);
    }

    public static void clear() {
        STORE.clear();
    }

    public static Object get(String key, Object defaultValue) {
        Trace.add("get:" + key + ":" + (defaultValue == null ? "null" : defaultValue.getClass().getName()));
        if (STORE.containsKey(key)) {
            return STORE.get(key);
        }
        return defaultValue;
    }
}

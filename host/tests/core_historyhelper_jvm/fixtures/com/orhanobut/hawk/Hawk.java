package com.orhanobut.hawk;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Recording JVM double for the frozen HistoryHelper storage seam. */
public final class Hawk {
    private static final Map<String, Object> STORE = new LinkedHashMap<String, Object>();
    private static final List<String> EVENTS = new ArrayList<String>();

    private Hawk() { }

    public static void reset() {
        STORE.clear();
        EVENTS.clear();
    }

    public static void seed(String key, Object value) {
        STORE.put(key, value);
    }

    public static Object stored(String key) {
        return STORE.get(key);
    }

    public static List<String> events() {
        return new ArrayList<String>(EVENTS);
    }

    public static Object get(String key, Object defaultValue) {
        EVENTS.add("get:" + key + ":" + (defaultValue == null ? "null" : defaultValue.getClass().getName()));
        if (STORE.containsKey(key)) {
            return STORE.get(key);
        }
        return defaultValue;
    }

    public static boolean put(String key, Object value) {
        STORE.put(key, value);
        EVENTS.add("put:" + key);
        return true;
    }
}

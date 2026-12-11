package com.orhanobut.hawk;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Test double for Hawk: the preference layer is the only thing the source-config seam touches,
 * so an in-memory map reproduces it without Android.
 */
public final class Hawk {

    private static final Map<String, Object> STORE = new LinkedHashMap<String, Object>();
    private static String lastGetKey;
    private static String lastPutKey;

    private Hawk() {
    }

    public static synchronized void reset() {
        STORE.clear();
        lastGetKey = null;
        lastPutKey = null;
    }

    /** Clears only the recorded key probes, keeping the stored preferences. */
    public static synchronized void clearProbes() {
        lastGetKey = null;
        lastPutKey = null;
    }

    public static synchronized <T> T get(String key, T defaultValue) {
        lastGetKey = key;
        Object value = STORE.get(key);
        return value == null ? defaultValue : (T) value;
    }

    public static synchronized <T> boolean put(String key, T value) {
        lastPutKey = key;
        STORE.put(key, value);
        return true;
    }

    public static synchronized Object raw(String key) {
        return STORE.get(key);
    }

    public static synchronized String lastGetKey() {
        return lastGetKey;
    }

    public static synchronized String lastPutKey() {
        return lastPutKey;
    }
}

package com.orhanobut.hawk;

import java.util.HashMap;
import java.util.Map;

/** In-memory Hawk double so the search path can read and write its persisted keys. */
public final class Hawk {
    public static final Map<String, Object> STORE = new HashMap<String, Object>();

    private Hawk() {
    }

    @SuppressWarnings("unchecked")
    public static <T> T get(String key, T defaultValue) {
        Object value = STORE.get(key);
        return value == null ? defaultValue : (T) value;
    }

    public static <T> boolean put(String key, T value) {
        STORE.put(key, value);
        return true;
    }

    public static <T> boolean delete(String key) {
        return STORE.remove(key) != null;
    }

    public static void reset() {
        STORE.clear();
    }
}

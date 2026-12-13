package com.orhanobut.hawk;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Test double of the key/value store the frozen class reads search history from.
 *
 * <p>Only the two shipped call shapes are modelled: a typed get with a default and a put that
 * always succeeds. Every call is recorded so the replay can compare store traffic, not just the
 * resulting value.
 */
public final class Hawk {

    public static final Map<String, Object> STORE = new LinkedHashMap<String, Object>();
    public static final List<String> CALLS = new ArrayList<String>();

    private Hawk() {
    }

    @SuppressWarnings("unchecked")
    public static <T> T get(String key, T defaultValue) {
        CALLS.add("get:" + key + (STORE.containsKey(key) ? ":hit" : ":miss"));
        Object value = STORE.get(key);
        return value == null ? defaultValue : (T) value;
    }

    public static <T> boolean put(String key, T value) {
        CALLS.add("put:" + key);
        STORE.put(key, value);
        return true;
    }

    public static void reset() {
        STORE.clear();
        CALLS.clear();
    }
}

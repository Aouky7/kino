package com.orhanobut.hawk;

public class Hawk {
    @SuppressWarnings("unchecked")
    public static <T> T get(String key) { return (T) core.sourcelist.fixture.ListBridge.HAWK.get(key); }

    @SuppressWarnings("unchecked")
    public static <T> T get(String key, T fallback) {
        Object value = core.sourcelist.fixture.ListBridge.HAWK.get(key);
        return value == null ? fallback : (T) value;
    }

    public static <T> boolean put(String key, T value) {
        core.sourcelist.fixture.ListBridge.HAWK.put(key, value);
        return true;
    }
}

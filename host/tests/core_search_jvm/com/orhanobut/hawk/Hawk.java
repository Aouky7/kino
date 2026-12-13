package com.orhanobut.hawk;

public class Hawk {
    public static <T> T get(String key) { return null; }
    public static <T> T get(String key, T fallback) { return fallback; }
    public static <T> boolean put(String key, T value) { return true; }
}

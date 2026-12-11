package com.orhanobut.hawk;

/** Compile-only stub: the real Hawk signature used by the shipped adapter. */
public final class Hawk {

    private Hawk() {
    }

    public static <T> T get(String key, T defaultValue) {
        throw new AssertionError("compile stub");
    }

    public static <T> boolean put(String key, T value) {
        throw new AssertionError("compile stub");
    }
}

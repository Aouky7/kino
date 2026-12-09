// Compile-only declaration; never include in a runtime artifact.
package com.orhanobut.hawk;

public final class Hawk {
    public static Object get(String key, Object defaultValue) { throw new AssertionError("compile-only"); }
}

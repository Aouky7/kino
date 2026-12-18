// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

public abstract class OkGoHelper {
    public static void setDnsList() { throw new AssertionError("compile-only"); }
}

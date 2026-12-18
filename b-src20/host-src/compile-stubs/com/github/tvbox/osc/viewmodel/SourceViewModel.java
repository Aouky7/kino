// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.viewmodel;

public class SourceViewModel {
    public static void clearRuntimeCache() { throw new AssertionError("compile-only"); }
}

// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.security;

public final class ExecutionGuard {
    private ExecutionGuard() { }

    public static void require(String capability) { throw new AssertionError("compile-only"); }
}

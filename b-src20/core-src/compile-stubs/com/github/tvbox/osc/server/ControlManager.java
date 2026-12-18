// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.server;

public class ControlManager {
    public static ControlManager get() { throw new AssertionError("compile-only"); }
    public String getAddress(boolean local) { throw new AssertionError("compile-only"); }
}

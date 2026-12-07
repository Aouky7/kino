// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.security;
public final class ReleaseIntegrity {
    public static final ReleaseIntegrity INSTANCE = null;
    public static void requireCapability(String id) { throw new AssertionError(); }
    public final String uiEntry() { throw new AssertionError(); }
}

// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.bootstrap;
public final class CapabilityBootstrap {
    public static boolean hasCapability(String id) { throw new AssertionError(); }
    public static synchronized java.util.Set<String> extensionIds() { throw new AssertionError(); }
    public static synchronized java.util.Map<String,String> pluginFailures() { throw new AssertionError(); }
}

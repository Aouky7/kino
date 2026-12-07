// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.plugins.manager;
public final class PluginGroup {
    public PluginGroup(String title, String description, java.util.List<PluginSpec> plugins) {
        throw new AssertionError();
    }
}

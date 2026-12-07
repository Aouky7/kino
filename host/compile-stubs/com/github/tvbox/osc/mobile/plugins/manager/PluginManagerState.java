// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.plugins.manager;
public final class PluginManagerState {
    public java.util.List<com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin> getInstalled() {
        throw new AssertionError();
    }
    public java.util.Map<String, String> getFailures() { throw new AssertionError(); }
    public boolean getLoading() { throw new AssertionError(); }
}

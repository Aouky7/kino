// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.plugins.manager;
public final class PluginSpec {
    public PluginSpec(String id, String description, androidx.compose.ui.graphics.vector.ImageVector icon) {
        throw new AssertionError();
    }
}

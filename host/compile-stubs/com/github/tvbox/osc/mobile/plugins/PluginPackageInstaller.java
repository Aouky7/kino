// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.plugins;
public final class PluginPackageInstaller {
    private PluginPackageInstaller() {}
    public static final PluginPackageInstaller INSTANCE = null;
    public final InstalledPlugin install(android.content.Context context, android.net.Uri uri) { throw new AssertionError(); }
    public final java.util.List<InstalledPlugin> installedPlugins(android.content.Context context) { throw new AssertionError(); }
    public final boolean uninstall(android.content.Context context, String id) { throw new AssertionError(); }
    public static Validated validate(android.content.Context context, java.io.File file) {
        throw new AssertionError();
    }
    public static final class Validated {
        public org.json.JSONObject getManifest() { throw new AssertionError(); }
        public byte[] getManifestBytes() { throw new AssertionError(); }
        public byte[] getSignature() { throw new AssertionError(); }
        public byte[] getPayloadKey() { throw new AssertionError(); }
    }
    public static final class InstalledPlugin {
        public String getId() { throw new AssertionError(); }
        public String getVersion() { throw new AssertionError(); }
        public String getTitle() { throw new AssertionError(); }
        public String getDescription() { throw new AssertionError(); }
        public boolean getExtension() { throw new AssertionError(); }
    }
}

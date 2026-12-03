package android.content;

import android.content.res.AssetManager;
import java.io.File;

/** Only environment data is stubbed; NativeIdentity.class is the real compiled class. */
public class Context {
    private final File root;
    private final AssetManager assets;
    public Context(File root, AssetManager assets) { this.root = root; this.assets = assets; }
    public File getNoBackupFilesDir() { return root; }
    public AssetManager getAssets() { return assets; }
    public String getPackageName() { throw new AssertionError("Unexpected signing path"); }
    public android.content.pm.PackageManager getPackageManager() { throw new AssertionError("Unexpected signing path"); }
    public android.content.pm.ApplicationInfo getApplicationInfo() { throw new AssertionError("Unexpected signing path"); }
}

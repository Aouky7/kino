package android.content;

import java.io.File;

public class Context {
    public File getCacheDir() { return new File("/tmp/rev-kore-search-cache"); }
    public SharedPreferences getSharedPreferences(String name, int mode) { return new SharedPreferences(); }
}

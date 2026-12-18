// B5c1 harness double: App supplies the files directory the loader caches into.
package com.github.tvbox.osc.base;

import android.content.Context;
import java.io.File;

public class App extends Context {
    private static final App INSTANCE = new App();

    public static App getInstance() {
        return INSTANCE;
    }

    public static void setFilesDir(File dir) {
        Context.filesDir = dir;
    }
}

// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.base;

import android.app.Application;

public class App extends Application {
    public static App getInstance() { throw new AssertionError("compile-only"); }
}

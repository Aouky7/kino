package com.github.tvbox.osc.base;

import android.content.Context;

public class App extends Context {
    private static final App INSTANCE = new App();
    public static App getInstance() { return INSTANCE; }
}

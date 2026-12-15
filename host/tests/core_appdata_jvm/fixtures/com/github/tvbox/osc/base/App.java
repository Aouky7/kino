package com.github.tvbox.osc.base;

import android.content.Context;

import fixture.Trace;

/** Application stand-in; {@code getInstance} is the only entry the owner uses. */
public class App extends Context {
    private static final App INSTANCE = new App();

    public static App getInstance() {
        Trace.event("app.getInstance");
        return INSTANCE;
    }
}

package com.github.catvod.crawler;

import core.ui.fixture.SchedulerBridge;

public final class JsLoader {
    private JsLoader() {
    }

    public static void stopSearch() {
        SchedulerBridge.network("JsLoader.stopSearch");
    }
}

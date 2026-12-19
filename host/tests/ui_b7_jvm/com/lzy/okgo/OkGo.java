package com.lzy.okgo;

import core.ui.fixture.SchedulerBridge;

public final class OkGo {
    private static final OkGo INSTANCE = new OkGo();

    private OkGo() {
    }

    public static OkGo getInstance() {
        return INSTANCE;
    }

    public void cancelTag(Object tag) {
        SchedulerBridge.network("cancelTag:" + String.valueOf(tag));
    }
}

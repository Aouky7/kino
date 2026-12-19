package com.github.tvbox.osc.mobile.data.live;

import core.ui.fixture.SchedulerBridge;

/** Live configuration store double: the activation only resyncs it. */
public final class LiveConfigStore {

    public static final LiveConfigStore INSTANCE = new LiveConfigStore();

    private LiveConfigStore() {
    }

    public void syncFromApiConfig() {
        SchedulerBridge.event("live.syncFromApiConfig");
    }
}

package com.github.tvbox.osc.mobile.data;

import java.util.List;

import core.ui.fixture.SchedulerBridge;

/** Scripted visibility seam: hands the input back, or throws when a case asks it to. */
public final class SourceVisibilityKt {
    private SourceVisibilityKt() {
    }

    public static List visibleSources(List source) {
        SchedulerBridge.event("visibleSources:" + (source == null ? "null" : source.size()));
        if (SchedulerBridge.visibilityThrows) {
            throw new IllegalStateException("visibility failure");
        }
        if (SchedulerBridge.visibilityEmpty) {
            return new java.util.ArrayList();
        }
        return source;
    }
}

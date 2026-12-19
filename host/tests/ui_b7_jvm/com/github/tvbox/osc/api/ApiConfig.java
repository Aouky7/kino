package com.github.tvbox.osc.api;

import java.util.ArrayList;
import java.util.List;

import com.github.tvbox.osc.bean.SourceBean;

/** Scripted ApiConfig double: the source list and the home source the fan-out reads. */
public final class ApiConfig {
    private static final ApiConfig INSTANCE = new ApiConfig();
    public static List<SourceBean> sources = new ArrayList<SourceBean>();
    public static SourceBean home;

    private ApiConfig() {
    }

    public static ApiConfig get() {
        return INSTANCE;
    }

    public List<SourceBean> getSourceBeanList() {
        return sources;
    }

    public SourceBean getHomeSourceBean() {
        return home;
    }

    public void clearNodeSites() {
        core.ui.fixture.SchedulerBridge.event("apiconfig.clearNodeSites");
    }

    public void setSourceBean(SourceBean source) {
        core.ui.fixture.SchedulerBridge.event("apiconfig.setSourceBean:"
                + (source == null ? "null" : source.getKey()));
    }

    public static void script(List<SourceBean> list, SourceBean homeBean) {
        sources = list;
        home = homeBean;
    }
}

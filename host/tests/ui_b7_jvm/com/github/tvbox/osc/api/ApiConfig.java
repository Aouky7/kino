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

    /** Scripted host config load: success or an error string. */
    public static boolean configOk = true;

    public static boolean jarOk = true;

    public static String spider = "";

    public void loadConfig(boolean sync, ApiConfig$LoadConfigCallback callback,
            android.app.Activity activity) {
        core.ui.fixture.SchedulerBridge.event("apiconfig.loadConfig:" + sync);
        if (configOk) {
            callback.success();
        } else {
            callback.error("config failed");
        }
    }

    public void loadJar(boolean sync, String spiderName, ApiConfig$LoadConfigCallback callback) {
        core.ui.fixture.SchedulerBridge.event("apiconfig.loadJar:" + sync + ":" + spiderName);
        if (jarOk) {
            callback.success();
        } else {
            callback.error("jar failed");
        }
    }

    public String getSpider() {
        core.ui.fixture.SchedulerBridge.event("apiconfig.getSpider:" + spider);
        return spider;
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

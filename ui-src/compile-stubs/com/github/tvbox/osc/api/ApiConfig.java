package com.github.tvbox.osc.api;

import com.github.tvbox.osc.bean.SourceBean;
import java.util.List;

/** Compile-only stub: the two ApiConfig members the source-blocking seam enumerates sources from. */
public final class ApiConfig {

    private ApiConfig() {
    }

    public static ApiConfig get() {
        throw new AssertionError("compile stub");
    }

    public List<SourceBean> getSourceBeanList() {
        throw new AssertionError("compile stub");
    }

    public SourceBean getHomeSourceBean() {
        throw new AssertionError("compile stub");
    }

    public void clearNodeSites() {
        throw new AssertionError("compile stub");
    }

    public void setSourceBean(SourceBean source) {
        throw new AssertionError("compile stub");
    }

    public void loadConfig(boolean sync, ApiConfig$LoadConfigCallback callback,
            android.app.Activity activity) {
        throw new AssertionError("compile stub");
    }

    public void loadJar(boolean sync, String spider, ApiConfig$LoadConfigCallback callback) {
        throw new AssertionError("compile stub");
    }

    public String getSpider() {
        throw new AssertionError("compile stub");
    }
}

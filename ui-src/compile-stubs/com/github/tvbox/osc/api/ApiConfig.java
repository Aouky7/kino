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
}

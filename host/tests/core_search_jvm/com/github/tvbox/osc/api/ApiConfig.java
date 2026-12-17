package com.github.tvbox.osc.api;

import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.bean.SourceBean;
import core.search.fixture.SearchBridge;
import java.util.ArrayList;
import java.util.List;

public class ApiConfig {
    private static final ApiConfig INSTANCE = new ApiConfig();

    public static ApiConfig get() { return INSTANCE; }

    public SourceBean getSource(String key) {
        SearchBridge.event("apiConfig.getSource:" + key);
        return SearchBridge.SOURCES.get(key);
    }

    public List<SourceBean> getSourceBeanList() {
        return new ArrayList<SourceBean>(SearchBridge.SOURCES.values());
    }

    public Spider getCSP(SourceBean source) {
        SearchBridge.event("apiConfig.getCSP:" + (source == null ? "null" : source.getKey()));
        return new core.search.fixture.SpiderDouble();
    }

    /** build.20: a nodejs source is addressed by its /spider/ API path, never by a URL. */
    public static boolean isNodeJsSource(SourceBean source) {
        String api = source == null ? "" : source.getApi();
        return api.startsWith("/spider/") && !api.contains("://");
    }
}

package com.github.tvbox.osc.api;

import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.bean.SourceBean;
import core.sourcelist.fixture.ListBridge;
import java.util.ArrayList;
import java.util.List;

public class ApiConfig {
    private static final ApiConfig INSTANCE = new ApiConfig();

    public static ApiConfig get() { return INSTANCE; }

    public SourceBean getSource(String key) {
        ListBridge.event("apiConfig.getSource:" + key);
        return ListBridge.SOURCES.get(key);
    }

    public List<SourceBean> getSourceBeanList() {
        return new ArrayList<SourceBean>(ListBridge.SOURCES.values());
    }

    public SourceBean getHomeSourceBean() {
        ListBridge.event("apiConfig.getHomeSourceBean:" + ListBridge.homeSourceKey);
        return ListBridge.SOURCES.get(ListBridge.homeSourceKey);
    }

    /** B2: the configured push provider the detail/push chain falls back to. */
    public SourceBean getPushSourceBean() {
        ListBridge.event("apiConfig.getPushSourceBean:" + ListBridge.pushSourceKey);
        return ListBridge.SOURCES.get(ListBridge.pushSourceKey);
    }

    public Spider getCSP(SourceBean source) {
        ListBridge.event("apiConfig.getCSP:" + (source == null ? "null" : source.getKey()));
        return new core.sourcelist.fixture.SpiderDouble(source == null ? null : source.getKey());
    }

    /** B3: the vip parse flags handed to {@code Spider.playerContent}. */
    public List<String> getVipParseFlags() {
        List<String> flags = new ArrayList<String>();
        for (String flag : ListBridge.vipParseFlags.split(",")) {
            if (!flag.isEmpty()) flags.add(flag);
        }
        return flags;
    }

    /** build.20: a nodejs source is addressed by its /spider/ API path, never by a URL. */
    public static boolean isNodeJsSource(SourceBean source) {
        String api = source == null ? "" : source.getApi();
        return api.startsWith("/spider/") && !api.contains("://");
    }
}

// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.api;

import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.bean.SourceBean;
import java.util.List;

public class ApiConfig {
    public static ApiConfig get() { throw new AssertionError("compile-only"); }
    public SourceBean getSource(String key) { throw new AssertionError("compile-only"); }
    public SourceBean getHomeSourceBean() { throw new AssertionError("compile-only"); }
    public SourceBean getPushSourceBean() { throw new AssertionError("compile-only"); }
    public List<SourceBean> getSourceBeanList() { throw new AssertionError("compile-only"); }
    public Spider getCSP(SourceBean bean) { throw new AssertionError("compile-only"); }
    public List<String> getVipParseFlags() { throw new AssertionError("compile-only"); }
    public static boolean isNodeJsSource(SourceBean bean) { throw new AssertionError("compile-only"); }
}

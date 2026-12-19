// Compile-only declaration; never include in a runtime artifact.
package com.github.catvod.crawler.python;

import com.github.catvod.crawler.Spider;

public interface IPyLoader {
    Spider getSpider(String key, String api, String ext);

    void setRecentPyKey(String key);

    Object[] proxyInvoke(java.util.Map map, String key);

    void clear();
}

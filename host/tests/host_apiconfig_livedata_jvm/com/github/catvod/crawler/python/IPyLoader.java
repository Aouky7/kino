// B5d harness double: the python loader surface ApiConfig calls.
package com.github.catvod.crawler.python;

import com.github.catvod.crawler.Spider;

public interface IPyLoader {
    Spider getSpider(String key, String api, String ext);

    Object[] proxyInvoke(java.util.Map map, String key);

    void setRecentPyKey(String key);

    void clear();
}

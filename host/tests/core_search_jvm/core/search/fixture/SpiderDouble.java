package core.search.fixture;

import com.github.catvod.crawler.Spider;

/** Test double for the plugin provider boundary; never loads a real plugin. */
public class SpiderDouble extends Spider {
    public SpiderDouble() { }

    @Override
    public String searchContent(String key, boolean quick) {
        SearchBridge.event("spider.searchContent:" + key + ":" + quick);
        if (SearchBridge.spiderThrows) throw new IllegalStateException("fixture-spider-failure");
        return SearchBridge.spiderResult;
    }
}

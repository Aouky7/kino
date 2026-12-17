package core.sourcelist.fixture;

import com.github.catvod.crawler.Spider;
import java.util.HashMap;

/** Test double for the plugin provider boundary; never loads a real plugin. */
public class SpiderDouble extends Spider {
    private final String key;

    public SpiderDouble() { this(""); }

    public SpiderDouble(String key) { this.key = key == null ? "" : key; }

    @Override
    public String homeContent(boolean filter) {
        ListBridge.event("spider.homeContent:" + key + ":" + filter);
        if (ListBridge.spiderHomeContentThrows) {
            throw new IllegalStateException("fixture-homeContent-failure");
        }
        return ListBridge.spiderHomeContent;
    }

    @Override
    public String homeVideoContent() {
        ListBridge.event("spider.homeVideoContent:" + key);
        if (ListBridge.spiderHomeVideoThrows) {
            throw new IllegalStateException("fixture-homeVideoContent-failure");
        }
        return ListBridge.spiderHomeVideo;
    }

    @Override
    public String categoryContent(String tid, String page, boolean filter, HashMap extend) {
        ListBridge.event("spider.categoryContent:" + key + ":" + tid + ":" + page + ":"
                + filter + ":" + ListBridge.describeMap(extend));
        if (ListBridge.spiderCategoryThrows) {
            throw new IllegalStateException("fixture-categoryContent-failure");
        }
        return ListBridge.spiderCategory;
    }
}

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

    @Override
    public String detailContent(java.util.List<String> ids) {
        StringBuilder summary = new StringBuilder();
        if (ids != null) {
            for (String id : ids) {
                if (summary.length() > 0) summary.append(',');
                summary.append(id);
            }
        }
        ListBridge.event("spider.detailContent:" + key + ":" + summary);
        if (ListBridge.spiderDetailThrows) {
            throw new IllegalStateException("fixture-detailContent-failure");
        }
        return ListBridge.spiderDetail;
    }

    @Override
    public String playerContent(String flag, String id, java.util.List<String> vipFlags) {
        ListBridge.event("spider.playerContent:" + key + ":" + flag + ":" + id + ":"
                + (vipFlags == null ? "null" : String.valueOf(vipFlags)));
        if (ListBridge.spiderPlayThrows) {
            throw new IllegalStateException("fixture-playerContent-failure");
        }
        return ListBridge.spiderPlay;
    }
}

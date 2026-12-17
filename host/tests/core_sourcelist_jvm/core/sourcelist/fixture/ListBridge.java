package core.sourcelist.fixture;

import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.SourceBean;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;

/** Shared state for the B1a list/sort replay: configured sources and recorded traffic. */
public final class ListBridge {
    private ListBridge() { }

    public static final Map<String, SourceBean> SOURCES = new LinkedHashMap<String, SourceBean>();
    public static final List<String> EVENTS = new CopyOnWriteArrayList<String>();
    public static final List<String> REQUESTS = new CopyOnWriteArrayList<String>();
    public static final Map<String, Object> HAWK = new LinkedHashMap<String, Object>();

    public static String homeSourceKey;

    /** HTTP reply for OkGo.execute; null means "no body" (Response.body() == null). */
    public static String httpBody;
    public static int httpCode = 200;
    public static boolean httpThrows;

    public static String spiderHomeContent;
    public static boolean spiderHomeContentThrows;
    public static String spiderHomeVideo;
    public static boolean spiderHomeVideoThrows;
    public static String spiderCategory;
    public static boolean spiderCategoryThrows;

    /** Last AbsXml handed to a LiveData or RefreshEvent, whichever channel fired. */
    public static AbsXml lastResult;

    public static void reset() {
        SOURCES.clear();
        EVENTS.clear();
        REQUESTS.clear();
        HAWK.clear();
        homeSourceKey = null;
        httpBody = null;
        httpCode = 200;
        httpThrows = false;
        spiderHomeContent = null;
        spiderHomeContentThrows = false;
        spiderHomeVideo = null;
        spiderHomeVideoThrows = false;
        spiderCategory = null;
        spiderCategoryThrows = false;
        lastResult = null;
    }

    public static void event(String name) { EVENTS.add(name); }
    public static void request(String name) { REQUESTS.add(name); }

    /** Stable description of a parameter map, independent of HashMap iteration order. */
    public static String describeMap(Map map) {
        if (map == null) return "null";
        List<String> keys = new ArrayList<String>();
        for (Object key : map.keySet()) keys.add(String.valueOf(key));
        java.util.Collections.sort(keys);
        StringBuilder builder = new StringBuilder("{");
        boolean first = true;
        for (String key : keys) {
            if (!first) builder.append(",");
            first = false;
            builder.append(key).append("=").append(String.valueOf(map.get(key)));
        }
        return builder.append("}").toString();
    }
}

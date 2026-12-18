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
    /** Flat arrival order, kept for the B1a/B1b list harnesses that already assert on it. */
    public static final List<String> EVENTS = new CopyOnWriteArrayList<String>();
    /**
     * Arrival order split by thread role: the replay driver thread's own sequence and the
     * sequence of every other thread the bodies hand work to (spThreadPool, checkPush's
     * per-call single thread executor, ...).  Per-thread sequences are deterministic; the
     * interleaving of two threads is not (a pool task may run before or after the driver
     * continues), so observations compare the groups instead of the flat arrival order.
     */
    public static final List<String> EVENTS_MAIN = new CopyOnWriteArrayList<String>();
    public static final List<String> EVENTS_POOL = new CopyOnWriteArrayList<String>();
    public static final List<String> REQUESTS = new CopyOnWriteArrayList<String>();
    /**
     * HTTP traffic split the same way as the events: {@code getDetail}'s OkGo call runs on the
     * driver, while {@code resolvePushDetail} is entered from {@code spThreadPool}, so a single
     * flat list would mix two threads whose interleaving is a race.  Each group's own order is
     * deterministic and is asserted exactly.
     */
    public static final List<String> REQUESTS_MAIN = new CopyOnWriteArrayList<String>();
    public static final List<String> REQUESTS_POOL = new CopyOnWriteArrayList<String>();
    public static final Map<String, Object> HAWK = new LinkedHashMap<String, Object>();

    public static String homeSourceKey;

    /** Thread that drives the current replay case; the first event fixes it when unset. */
    public static volatile Thread driver;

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

    // ---- B2 detail / push / Thunder seam ----

    /** Key ApiConfig.getPushSourceBean() resolves in SOURCES; null means "no push source". */
    public static String pushSourceKey;

    /** Spider.detailContent reply, and the switch that makes it throw instead. */
    public static String spiderDetail;
    public static boolean spiderDetailThrows;

    /** B3: Spider.playerContent reply, its failure switch and the vip parse flags handed over. */
    public static String spiderPlay;
    public static boolean spiderPlayThrows;
    public static String vipParseFlags = "";

    /** Thunder double switches; null or false makes Thunder.isSupportUrl() report false. */
    public static Boolean thunderSupport;
    public static boolean thunderParseThrows;

    /**
     * What the shadowed Thunder double does with the callback it is handed:
     * "none" (an asynchronous player would answer later), "list" or "status".
     */
    public static String thunderCallback = "none";

    /** callback.list payload: comma separated index=urls entries, in map iteration order. */
    public static String thunderListSpec;
    public static int thunderStatusCode;
    public static String thunderStatusMessage;

    /**
     * com.github.catvod.net.OkHttp double: reply body, artificial latency and failure switch.
     *
     * <p>The latency is an <em>absolute</em> deadline armed at case start, not a sleep measured
     * from whenever the pool worker picks the task up. {@code SourceViewModel.getDetail} submits
     * the extension prefetch to {@code spThreadPool} and then waits on the future, so a relative
     * sleep makes the case's verdict depend on how fast the pool thread was scheduled: a start
     * delayed by a few seconds turned a fetch that should resolve into a timeout. With an
     * absolute deadline a late task answers immediately, so the verdict depends only on the
     * timeout the exercised code itself applies.
     */
    public static String okHttpBody;
    public static long okHttpHoldMs;
    public static long okHttpHoldUntilNanos;
    public static boolean okHttpThrows;

    /** Fixes the absolute release deadline for this case; 0 ms means "answer immediately". */
    public static void armOkHttpHold() {
        okHttpHoldUntilNanos = okHttpHoldMs > 0L
                ? System.nanoTime() + okHttpHoldMs * 1000000L : 0L;
    }

    /** Last AbsXml handed to a LiveData or RefreshEvent, whichever channel fired. */
    public static AbsXml lastResult;

    public static void reset() {
        SOURCES.clear();
        EVENTS.clear();
        EVENTS_MAIN.clear();
        EVENTS_POOL.clear();
        REQUESTS.clear();
        REQUESTS_MAIN.clear();
        REQUESTS_POOL.clear();
        HAWK.clear();
        driver = null;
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
        pushSourceKey = null;
        spiderDetail = null;
        spiderDetailThrows = false;
        spiderPlay = null;
        spiderPlayThrows = false;
        vipParseFlags = "";
        thunderSupport = null;
        thunderParseThrows = false;
        thunderCallback = "none";
        thunderListSpec = null;
        thunderStatusCode = 0;
        thunderStatusMessage = null;
        okHttpBody = null;
        okHttpHoldMs = 0L;
        okHttpHoldUntilNanos = 0L;
        okHttpThrows = false;
        lastResult = null;
    }

    /** Marks the calling thread as the case's driver; every other thread is reported as pool. */
    public static void beginCase() { driver = Thread.currentThread(); }

    public static void event(String name) {
        Thread current = Thread.currentThread();
        Thread owner = driver;
        if (owner == null) {
            owner = current;
            driver = current;
        }
        EVENTS.add(name);
        (current == owner ? EVENTS_MAIN : EVENTS_POOL).add(name);
    }
    public static void request(String name) {
        Thread owner = driver;
        boolean pool = owner != null && Thread.currentThread() != owner;
        REQUESTS.add(name);
        (pool ? REQUESTS_POOL : REQUESTS_MAIN).add(name);
    }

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

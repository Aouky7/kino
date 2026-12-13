package core.search.fixture;

import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.SourceBean;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Shared state for the search replay: configured sources and recorded traffic. */
public final class SearchBridge {
    private SearchBridge() { }

    public static final Map<String, SourceBean> SOURCES = new LinkedHashMap<String, SourceBean>();
    public static final List<String> EVENTS = new ArrayList<String>();
    public static final List<String> REQUESTS = new ArrayList<String>();
    public static final List<String> RESPONSES = new ArrayList<String>();
    public static final List<String> RESULTS = new ArrayList<String>();

    /** Last AbsXml handed to a LiveData or RefreshEvent, whichever channel fired. */
    public static AbsXml lastResult;

    /** Next canned HTTP body; null means "no body" (Response.body() == null). */
    public static String httpBody;
    public static int httpCode = 200;
    public static boolean httpThrows;
    /** Next canned Spider result; null means the provider returned null. */
    public static String spiderResult;
    public static boolean spiderThrows;

    public static void reset() {
        SOURCES.clear();
        EVENTS.clear();
        REQUESTS.clear();
        RESPONSES.clear();
        RESULTS.clear();
        lastResult = null;
        httpBody = null;
        httpCode = 200;
        httpThrows = false;
        spiderResult = null;
        spiderThrows = false;
    }

    public static void event(String name) { EVENTS.add(name); }
    public static void request(String name) { REQUESTS.add(name); }
}
